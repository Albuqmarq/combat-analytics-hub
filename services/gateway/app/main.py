from fastapi import FastAPI, Request, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import httpx
import os
import json
import logging
from typing import Literal
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

from app.catalog import DATA_DIR, Catalog
from app.core.logging import StructuredLoggingMiddleware
from app.matchup import build_features, translate_factors

# Configurando Rate Limiter
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Combat Analytics Hub - API Gateway",
    description="Gateway central com Rate Limiting, Logs Estruturados e Proxy resiliente",
    version="1.0.0"
)

# Adicionando o middleware de telemetria
app.add_middleware(StructuredLoggingMiddleware)

# Registrando o limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Configurando CORS seguro (em producao, restrinja os origens permitidos)
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# Endpoints internos
INFERENCE_URL = os.getenv("INFERENCE_URL", "http://localhost:8001").rstrip("/")
MLOPS_URL = os.getenv("MLOPS_URL", "http://localhost:8002")
# Segredos sem default fraco: devem vir do ambiente (.env / secrets do orquestrador).
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY")

if not INTERNAL_API_KEY:
    logger.warning("INTERNAL_API_KEY nao definido no ambiente; chamadas internas irao falhar.")

def verify_admin_key(x_admin_api_key: str = Header(default=None)):
    """Protege rotas administrativas (ex.: disparo de treino). Exige o header
    x-admin-api-key igual a ADMIN_API_KEY. Se a chave nao estiver configurada,
    a rota fica indisponivel (fail-closed) em vez de aberta."""
    if not ADMIN_API_KEY:
        raise HTTPException(status_code=503, detail="Rota administrativa desabilitada (ADMIN_API_KEY nao configurada)")
    if not x_admin_api_key or x_admin_api_key != ADMIN_API_KEY:
        raise HTTPException(status_code=403, detail="Acesso negado: chave de administrador invalida ou ausente")

class PredictPayload(BaseModel):
    features: dict


class MatchupPayload(BaseModel):
    red: str
    blue: str
    mode: Literal["absoluto", "p4p"] = "absoluto"

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "gateway"}

@app.post("/api/v1/predict")
@limiter.limit("30/minute")
async def proxy_predict(request: Request, payload: PredictPayload):
    """
    Repassa a predicao para o Inference Service de forma resiliente.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{INFERENCE_URL}/predict",
                json=payload.model_dump(),
                headers={"x-internal-api-key": INTERNAL_API_KEY},
                timeout=15.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Inference Service indisponivel (Timeout)")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail="Erro no Inference Service")
    except Exception as e:
        logger.error(f"Erro inesperado no proxy predict: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

@app.post("/api/v1/admin/train", dependencies=[Depends(verify_admin_key)])
@limiter.limit("1/minute")
async def proxy_train(request: Request):
    """
    Aciona o pipeline de treinamento no MLOps.
    Protegida por token de administrador (header x-admin-api-key) + rate limit + CORS estrito.
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{MLOPS_URL}/pipeline/run",
                headers={"x-internal-api-key": INTERNAL_API_KEY},
                timeout=10.0
            )
            response.raise_for_status()
            return response.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="MLOps Service indisponivel (Timeout)")
    except httpx.HTTPStatusError as e:
        raise HTTPException(status_code=e.response.status_code, detail="Erro no MLOps Service")
    except Exception as e:
        logger.error(f"Erro inesperado no proxy train: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

catalog = Catalog()
catalog.load()


@app.get("/api/v1/fighters")
@limiter.limit("60/minute")
def get_fighters(request: Request, search: str = "", category: str = "", active: bool | None = None,
                 limit: int = 50, offset: int = 0):
    """Lista leve, ordenada por Elo. active=true traz so quem lutou nos ultimos dois anos."""
    limit, offset = max(1, min(limit, 5000)), max(0, offset)
    items = catalog.search(search, category, active)
    return {"total": len(items), "limit": limit, "offset": offset, "items": items[offset:offset + limit]}


@app.get("/api/v1/fighters/{fighter_id}")
@limiter.limit("120/minute")
def get_fighter(request: Request, fighter_id: str):
    """Perfil completo de um atleta (stats, radar e ultimas lutas)."""
    fighter = catalog.by_id.get(fighter_id)
    if not fighter:
        raise HTTPException(status_code=404, detail="Lutador nao encontrado")
    return fighter


async def _predict(client: httpx.AsyncClient, red: dict, blue: dict, mode: str = "absoluto") -> dict:
    response = await client.post(
        f"{INFERENCE_URL}/predict",
        json={"features": build_features(red, blue, mode)},
        headers={"x-internal-api-key": INTERNAL_API_KEY or ""},
        timeout=15.0,
    )
    response.raise_for_status()
    return response.json()


@app.post("/api/v1/predict/matchup")
@limiter.limit("30/minute")
async def predict_matchup(request: Request, payload: MatchupPayload):
    """Prediz um confronto por ids e devolve probabilidades + fatores traduzidos."""
    red, blue = catalog.by_id.get(payload.red), catalog.by_id.get(payload.blue)
    if not red or not blue:
        raise HTTPException(status_code=404, detail="Lutador nao encontrado")
    if red is blue:
        raise HTTPException(status_code=422, detail="Escolha dois atletas diferentes")
    try:
        async with httpx.AsyncClient() as client:
            pred = await _predict(client, red, blue, payload.mode)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Inference Service indisponivel (Timeout)")
    except Exception as e:
        logger.error(f"Erro no predict/matchup: {e}")
        raise HTTPException(status_code=500, detail="Erro interno do servidor")

    red_probability = round(pred["fighter_a_win_probability"] * 100)
    return {
        "redProbability": red_probability,
        "blueProbability": 100 - red_probability,
        "factors": translate_factors(pred.get("key_factors", []), red, blue),
    }


# --- Confrontos em destaque: os dois melhores ratings em atividade de cada divisao ---
_featured_cache = {"version": None, "matchups": []}


@app.get("/api/v1/featured")
@limiter.limit("60/minute")
async def get_featured(request: Request):
    """Confrontos em destaque ja preditos; recalculados quando o catalogo muda."""
    version = catalog.version
    if _featured_cache["version"] == version:
        return {"matchups": _featured_cache["matchups"]}
    pairs = {}
    for fighter in catalog.search(active=True):
        pairs.setdefault(fighter["category"], []).append(fighter)
    pairs.pop(None, None)
    top = sorted((p[:2] for p in pairs.values() if len(p) > 1), key=lambda p: -(p[0]["elo"] + p[1]["elo"]))[:4]
    try:
        async with httpx.AsyncClient() as client:
            preds = [await _predict(client, catalog.by_id[a["id"]], catalog.by_id[b["id"]]) for a, b in top]
    except Exception as e:
        logger.error(f"Falha ao montar confrontos em destaque: {e}")
        raise HTTPException(status_code=503, detail="Confrontos em destaque indisponiveis")
    _featured_cache.update(version=version, matchups=[
        {"a": a, "b": b, "probA": p["fighter_a_win_probability"], "probB": p["fighter_b_win_probability"]}
        for (a, b), p in zip(top, preds)
    ])
    return {"matchups": _featured_cache["matchups"]}


def _data_file(name: str):
    try:
        return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise HTTPException(status_code=404, detail="Dado indisponivel")


@app.get("/api/v1/model/metrics")
@limiter.limit("60/minute")
def get_model_metrics(request: Request):
    """Metricas do modelo em lutas que ele nunca viu."""
    return _data_file("model_metrics.json")


@app.get("/api/v1/events")
@limiter.limit("20/minute")
def get_events(request: Request):
    """Ultimos eventos reais presentes na base (fonte: UFC Stats)."""
    return {"events": _data_file("events.json")}
