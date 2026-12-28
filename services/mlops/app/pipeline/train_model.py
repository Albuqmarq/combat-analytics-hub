import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, roc_auc_score

from app.pipeline.feature_engineering import mirror_features

logger = logging.getLogger(__name__)

PARAMS = dict(
    max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.8,
    objective='binary:logistic', eval_metric='logloss', random_state=42, n_jobs=2,
)
# Abaixo disto o modelo novo nao substitui o publicado (dado corrompido, coluna trocada...).
MIN_ROC_AUC = 0.62


def symmetric_proba(model, X: pd.DataFrame) -> np.ndarray:
    """P(vermelho vence), media das duas ordens: trocar os cantos nao muda o resultado."""
    return (model.predict_proba(X)[:, 1] + 1 - model.predict_proba(mirror_features(X))[:, 1]) / 2


def _load(data_dir: Path, name: str):
    df = pd.read_parquet(data_dir / f"{name}.parquet")
    return df.drop(columns=['target']), df['target']


def evaluate(y, p) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y, p > 0.5)), 4),
        "roc_auc": round(float(roc_auc_score(y, p)), 4),
        "log_loss": round(float(log_loss(y, p)), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
    }


def train_and_evaluate():
    base_dir = Path(__file__).resolve().parents[2]
    data_dir, model_dir = base_dir / "data" / "features", base_dir / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    (X_train, y_train), (X_val, y_val), (X_test, y_test) = (_load(data_dir, n) for n in ("train", "val", "test"))
    candidate = xgb.XGBClassifier(n_estimators=600, early_stopping_rounds=30, **PARAMS)
    candidate.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)

    scores = evaluate(y_test, symmetric_proba(candidate, X_test))
    # Regra simples de comparacao: apostar sempre em quem tem o maior Elo.
    elo_rule = np.where(X_test['delta_elo'] == 0, y_test.mean() > 0.5, X_test['delta_elo'] > 0)
    logger.info(f"Teste (lutas nunca vistas): {scores}")
    if scores["roc_auc"] < MIN_ROC_AUC:
        raise ValueError(f"Modelo reprovado: ROC AUC {scores['roc_auc']} < {MIN_ROC_AUC}. Mantendo o publicado.")

    # Publica um modelo ajustado com TODAS as lutas, no numero de arvores escolhido na
    # validacao. As metricas acima vem do candidato, que nunca viu o periodo de teste.
    X_all, y_all = _load(data_dir, "all")
    model = xgb.XGBClassifier(n_estimators=candidate.best_iteration + 1, **PARAMS)
    model.fit(X_all, y_all, verbose=False)

    importances = pd.Series(model.feature_importances_, index=X_all.columns).sort_values(ascending=False)
    split = json.loads((data_dir / "split.json").read_text(encoding="utf-8"))
    metrics = {
        **scores,
        "baseline_elo_accuracy": round(float(accuracy_score(y_test, elo_rule.astype(int))), 4),
        "n_features": X_all.shape[1],
        "n_train": len(X_train) // 2, "n_val": len(X_val), "n_test": len(X_test),
        "n_final": len(X_all) // 2,
        "test_period": split["test"],
        "top_features": {k: round(float(v), 4) for k, v in importances.head(10).items()},
    }

    joblib.dump(model, model_dir / "xgb_v3.joblib")
    (model_dir / "metrics.json").write_text(json.dumps(metrics, indent=4), encoding="utf-8")
    (model_dir / "feature_columns.json").write_text(json.dumps(list(X_all.columns)), encoding="utf-8")

    from app.pipeline.explainability import generate_explanations
    generate_explanations()
    return metrics


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    print(json.dumps(train_and_evaluate(), indent=2))
