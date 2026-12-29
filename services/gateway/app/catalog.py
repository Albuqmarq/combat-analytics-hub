"""Catalogo de atletas em memoria, recarregado periodicamente do servico de dados."""
import json
import logging
import os
import threading
import time
from datetime import date
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_URL = os.getenv("DATA_URL", "http://localhost:8003")
# "json" serve direto o arquivo versionado, sem depender do Django (deploy enxuto e testes).
# Na Vercel nao ha Django, entao o arquivo e o padrao.
SOURCE = os.getenv("CATALOG_SOURCE") or ("json" if os.getenv("VERCEL") else "service")
REFRESH_SECONDS = int(os.getenv("CATALOG_REFRESH_SECONDS", "300"))
ACTIVE_DAYS = 730

LIGHT_FIELDS = (
    "id", "name", "nickname", "category", "record", "divisionRecord", "elo", "country", "flag", "photo",
    "lastFightDate", "active",
)


def hydrate(fighter: dict, today: date) -> dict:
    """Idade e inatividade dependem do dia de hoje, entao sao calculadas ao carregar."""
    born, last = fighter.get("birthDate"), fighter.get("lastFightDate")
    exact_age = (today - date.fromisoformat(born)).days / 365.25 if born else None
    inactive = (today - date.fromisoformat(last)).days if last else None
    return {
        **fighter,
        # Cartel so na categoria atual. None se nenhuma luta dela tem limite comparavel ao de hoje.
        "divisionRecord": next((r["record"] for r in fighter.get("records") or []
                                if r["division"] and r["division"] == fighter.get("category")), None),
        "exactAge": exact_age,
        "age": int(exact_age) if exact_age is not None else None,
        "daysInactive": inactive,
        "active": inactive is not None and inactive <= ACTIVE_DAYS,
    }


class Catalog:
    def __init__(self):
        self.by_id, self.light, self.version = {}, [], 0

    def _set(self, fighters):
        today = date.today()
        full = [hydrate(f, today) for f in fighters]
        # Trocas atomicas de referencia: quem esta lendo ve o catalogo antigo ou o novo.
        self.by_id = {f["id"]: f for f in full}
        self.light = [{k: f.get(k) for k in LIGHT_FIELDS} for f in full]
        self.version += 1

    def refresh(self) -> bool:
        response = httpx.get(f"{DATA_URL}/api/catalog/", timeout=15.0)
        response.raise_for_status()
        fighters = response.json()
        if not fighters:
            return False
        self._set(fighters)
        return True

    def load(self, attempts: int = 5, delay: float = 2.0):
        for attempt in range(1, attempts + 1 if SOURCE == "service" else 1):
            try:
                if self.refresh():
                    logger.info(f"Catalogo do servico de dados: {len(self.by_id)} atletas")
                    break
            except Exception as e:
                logger.warning(f"Servico de dados indisponivel ({attempt}/{attempts}): {e}")
            if attempt < attempts:
                time.sleep(delay)
        if not self.by_id:
            self._set(json.loads((DATA_DIR / "fighters.json").read_text(encoding="utf-8")))
            logger.warning(f"Catalogo do arquivo local: {len(self.by_id)} atletas")
        if SOURCE == "service":
            threading.Thread(target=self._keep_fresh, daemon=True).start()

    def _keep_fresh(self):
        # Assim uma correcao feita no Admin aparece no site sem reiniciar nada.
        while True:
            time.sleep(REFRESH_SECONDS)
            try:
                self.refresh()
            except Exception as e:
                logger.warning(f"Catalogo nao recarregado, mantendo o atual: {e}")

    def search(self, query="", category="", active=None):
        q = query.strip().lower()
        return [
            f for f in self.light
            if (not q or q in f["name"].lower() or q in (f["nickname"] or "").lower())
            and (not category or f["category"] == category)
            and (active is None or f["active"] == active)
        ]
