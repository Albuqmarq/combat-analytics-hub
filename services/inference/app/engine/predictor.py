import logging
import os
from pathlib import Path

import numpy as np
import xgboost as xgb

from app.schemas.predict import PredictRequest, PredictResponse

logger = logging.getLogger(__name__)

# Publicado pelo MLOps a cada treino e versionado junto do codigo.
MODEL_DIR = Path(__file__).resolve().parent.parent / "model"
TOP_FACTORS = 8


class ModelEngine:
    def __init__(self):
        self._model = None

    def _load_artifacts(self):
        path = Path(os.getenv("MODELS_DIR") or MODEL_DIR) / "xgb_v3.json"
        if not path.exists():
            raise FileNotFoundError(f"Modelo nao encontrado: {path}")
        logger.info(f"Carregando modelo de {path}")
        self._model = xgb.Booster(model_file=str(path))

    def reload(self):
        logger.info("Forcando recarregamento do modelo em memoria...")
        self._model = None

    @staticmethod
    def _mirror(row: dict) -> dict:
        """A mesma luta com os lutadores trocados de lado."""
        swapped = {k: None if v is None else -v for k, v in row.items()}
        swapped["r_age_over35"], swapped["b_age_over35"] = row["b_age_over35"], row["r_age_over35"]
        return swapped

    def warm_up(self):
        """Carrega o modelo na subida, para a primeira previsao nao esperar por isso."""
        if self._model is None:
            self._load_artifacts()

    def predict(self, request: PredictRequest) -> PredictResponse:
        if self._model is None:
            self._load_artifacts()

        # A mesma luta e avaliada nas duas ordens e a media e o resultado: trocar os
        # lutadores de lado nao pode mudar o favorito. Medida ausente (None) vira NaN,
        # que o XGBoost trata nativamente.
        row = request.features.model_dump()
        names = self._model.feature_names
        pair = xgb.DMatrix(
            np.array([[side[n] for n in names] for side in (row, self._mirror(row))], dtype=float),
            feature_names=names,
        )

        proba = self._model.predict(pair)
        prob_a = float((proba[0] + 1 - proba[1]) / 2)
        prob_b = 1 - prob_a

        # Valores SHAP calculados pelo proprio XGBoost (a ultima coluna e o valor base).
        direct, swapped = (dict(zip(names, s)) for s in self._model.predict(pair, pred_contribs=True)[:, :-1])
        contribution = {n: (direct[n] - swapped[n]) / 2 for n in names}
        # Na ordem trocada, a idade de A ocupa a coluna de B (e vice-versa).
        contribution["r_age_over35"] = (direct["r_age_over35"] - swapped["b_age_over35"]) / 2
        contribution["b_age_over35"] = (direct["b_age_over35"] - swapped["r_age_over35"]) / 2

        top = sorted(contribution.items(), key=lambda item: -abs(item[1]))[:TOP_FACTORS]
        key_factors = [f"({'Lutador A' if value > 0 else 'Lutador B'}) Vantagem em {name}" for name, value in top]

        return PredictResponse(
            fighter_a_win_probability=round(prob_a, 4),
            fighter_b_win_probability=round(prob_b, 4),
            key_factors=key_factors
        )

# Instancia global do motor de inferencia
engine = ModelEngine()

def calculate_prediction(data: PredictRequest) -> PredictResponse:
    return engine.predict(data)

def reload_model_engine():
    engine.reload()
    engine.warm_up()
