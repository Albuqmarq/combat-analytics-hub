import json
import logging
import os
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import accuracy_score, brier_score_loss, log_loss, roc_auc_score

from app.pipeline.feature_engineering import mirror_features

logger = logging.getLogger(__name__)

# Arvores rasas e muitas: escolhidas por validacao cruzada temporal em 2016-2023, sem olhar o teste.
PARAMS = dict(
    n_estimators=300, max_depth=3, learning_rate=0.03, min_child_weight=20, subsample=0.8, colsample_bytree=0.5,
    objective='binary:logistic', eval_metric='logloss', random_state=42, n_jobs=2,
)
# Abaixo disto o modelo novo nao substitui o publicado (dado corrompido, coluna trocada...).
MIN_ROC_AUC = 0.62
CV_YEARS = 8


def symmetric_proba(model, X: pd.DataFrame) -> np.ndarray:
    """P(vermelho vence), media das duas ordens: trocar os cantos nao muda o resultado."""
    return (model.predict_proba(X)[:, 1] + 1 - model.predict_proba(mirror_features(X))[:, 1]) / 2


def fit(X: pd.DataFrame, y: pd.Series):
    """Treina com cada luta nas duas ordens."""
    both = pd.concat([X, mirror_features(X)], ignore_index=True)
    return xgb.XGBClassifier(**PARAMS).fit(both, np.concatenate([y, 1 - y]))


def evaluate(y, p) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y, p > 0.5)), 4),
        "roc_auc": round(float(roc_auc_score(y, p)), 4),
        "log_loss": round(float(log_loss(y, p)), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
    }


def cross_validate(X, y, years) -> dict:
    """Validacao cruzada temporal: preve cada ano treinando so com os anos anteriores.
    Embaralhar as lutas deixaria o modelo aprender com o futuro."""
    folds, truth, proba = {}, [], []
    for year in sorted(years.unique())[-CV_YEARS:]:
        past, current = years < year, years == year
        p = symmetric_proba(fit(X[past], y[past]), X[current])
        folds[str(year)] = {"accuracy": round(float(accuracy_score(y[current], p > 0.5)), 4), "fights": int(current.sum())}
        truth.append(y[current])
        proba.append(p)
    return {**evaluate(np.concatenate(truth), np.concatenate(proba)), "folds": folds}


def train_and_evaluate():
    base_dir = Path(__file__).resolve().parents[2]
    data_dir, model_dir = base_dir / "data" / "features", base_dir / "models"
    model_dir.mkdir(parents=True, exist_ok=True)

    data = pd.read_parquet(data_dir / "all.parquet")
    split = json.loads((data_dir / "split.json").read_text(encoding="utf-8"))
    years, y_all = data['event_date'].dt.year, data['target']
    X_all = data.drop(columns=['target', 'event_date'])
    # O teste e o periodo mais recente (15% das lutas); o candidato treina com tudo que veio antes.
    cut = len(data) - len(pd.read_parquet(data_dir / "test.parquet", columns=['target']))
    X_test, y_test = X_all[cut:], y_all[cut:]
    candidate = fit(X_all[:cut], y_all[:cut])

    scores = evaluate(y_test, symmetric_proba(candidate, X_test))
    # Regra simples de comparacao: apostar sempre em quem tem o maior Elo.
    elo_rule = np.where(X_test['delta_elo'] == 0, y_test.mean() > 0.5, X_test['delta_elo'] > 0)
    logger.info(f"Teste (lutas nunca vistas): {scores}")
    if scores["roc_auc"] < MIN_ROC_AUC:
        raise ValueError(f"Modelo reprovado: ROC AUC {scores['roc_auc']} < {MIN_ROC_AUC}. Mantendo o publicado.")

    full_years = years < years[cut]  # so anos completos, anteriores ao teste
    cv = cross_validate(X_all[full_years], y_all[full_years], years[full_years])
    logger.info(f"Validacao cruzada temporal: {cv}")

    # Publica um modelo ajustado com TODAS as lutas. As metricas vem do candidato, que
    # nunca viu o periodo de teste.
    model = fit(X_all, y_all)

    importances = pd.Series(model.feature_importances_, index=X_all.columns).sort_values(ascending=False)
    metrics = {
        **scores,
        "baseline_elo_accuracy": round(float(accuracy_score(y_test, elo_rule.astype(int))), 4),
        "n_features": X_all.shape[1],
        "n_train": cut, "n_test": len(X_test),
        "n_final": len(X_all),
        "test_period": split["test"],
        "temporal_cv": cv,
        "top_features": {k: round(float(v), 4) for k, v in importances.head(10).items()},
    }

    # Lido pelo servico de inferencia. No Docker, MODEL_PUBLISH_DIR aponta para a pasta montada.
    publish_dir = Path(os.getenv("MODEL_PUBLISH_DIR") or base_dir.parent / "inference" / "app" / "model")
    publish_dir.mkdir(parents=True, exist_ok=True)
    model.get_booster().save_model(publish_dir / "xgb_v3.json")
    (model_dir / "metrics.json").write_text(json.dumps(metrics, indent=4), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    print(json.dumps(train_and_evaluate(), indent=2))
