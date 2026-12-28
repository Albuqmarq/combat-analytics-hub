import logging
from fastapi import FastAPI, BackgroundTasks, Security, HTTPException, Header
import httpx
import os
import secrets
from pydantic import BaseModel

from app.pipeline.feature_engineering import main as run_feature_engineering
from app.pipeline.train_model import train_and_evaluate
from app.pipeline.ufcstats_source import update_master
from app.pipeline.build_catalog import build_catalog
from app.pipeline import wikidata_source

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="MLOps API",
    description="Servico de treinamento e pipeline de dados",
    version="1.0.0"
)

# Vem do .env. Sem ela, toda chamada protegida e recusada.
INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY", "")
INFERENCE_URL = os.getenv("INFERENCE_URL", "http://localhost:8001")
DATA_URL = os.getenv("DATA_URL", "http://localhost:8003")

def verify_internal_api_key(x_internal_api_key: str = Header(None)):
    if not INTERNAL_API_KEY or not secrets.compare_digest((x_internal_api_key or "").encode(), INTERNAL_API_KEY.encode()):
        raise HTTPException(status_code=403, detail="Acesso negado: chave de integracao interna invalida ou ausente")
    return x_internal_api_key

class PipelineResponse(BaseModel):
    status: str
    message: str

def _notify(name, url):
    try:
        response = httpx.post(url, headers={"x-internal-api-key": INTERNAL_API_KEY}, timeout=60.0)
        response.raise_for_status()
        logger.info(f"{name} atualizado.")
    except Exception as e:
        logger.error(f"{name} nao foi avisado: {e}")


def execute_full_pipeline():
    """Busca lutas novas; havendo alguma, retreina e publica modelo e catalogo."""
    logger.info("=== ATUALIZACAO INICIADA ===")
    try:
        if not update_master():
            logger.info("=== NADA NOVO: modelo e catalogo mantidos ===")
            return
        try:
            wikidata_source.update()
        except Exception as e:
            # Pais e foto sao complemento: sem eles a atualizacao das lutas segue.
            logger.warning(f"Wikidata indisponivel, mantendo o enriquecimento anterior: {e}")
        run_feature_engineering()
        train_and_evaluate()
        build_catalog()
        _notify("Inference", f"{INFERENCE_URL}/reload-model")
        _notify("Catalogo", f"{DATA_URL}/api/catalog/reload/")
        logger.info("=== ATUALIZACAO CONCLUIDA ===")
    except Exception:
        logger.exception("Atualizacao interrompida; o que estava publicado continua valendo")

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "mlops"}

@app.post("/pipeline/run", response_model=PipelineResponse, dependencies=[Security(verify_internal_api_key)])
def trigger_pipeline(background_tasks: BackgroundTasks):
    """
    Gatilho assincrono para rodar toda a esteira de MLOps em background.
    Ideal para uso com cronjobs, GitHub Actions ou acionamento manual administrativo.
    """
    background_tasks.add_task(execute_full_pipeline)
    return PipelineResponse(status="accepted", message="Pipeline MLOps iniciado em background.")
