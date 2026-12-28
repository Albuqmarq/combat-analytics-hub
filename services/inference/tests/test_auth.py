import os
import pytest
from fastapi.testclient import TestClient

# Define ambiente antes de importar a aplicacao para o config ler corretamente
os.environ["INTERNAL_API_KEY"] = "test_key_123"

from app.main import app
from app.schemas.predict import PredictionFeatures

client = TestClient(app)

def test_health_check_public():
    """A rota health deve ser acessivel sem autenticacao para orquestradores."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "inference"}

def test_predict_without_auth_header():
    """Requisicoes para /predict sem o header interno devem ser bloqueadas."""
    payload = {"features": {k: 0.0 for k in PredictionFeatures.model_fields}}
    response = client.post("/predict", json=payload)
    assert response.status_code == 403

def test_predict_with_valid_auth_header():
    """Requisicoes com a chave correta devem ser processadas com sucesso."""
    payload = {"features": {k: 0.0 for k in PredictionFeatures.model_fields}}
    headers = {"x-internal-api-key": "test_key_123"}
    response = client.post("/predict", json=payload, headers=headers)
    assert response.status_code == 200

def test_reload_model_without_auth():
    """A rota reload-model deve ser protegida."""
    response = client.post("/reload-model")
    assert response.status_code == 403

def test_reload_model_with_auth():
    """A rota reload-model recarrega com a chave certa."""
    headers = {"x-internal-api-key": "test_key_123"}
    response = client.post("/reload-model", headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "success"


FEATURES = list(PredictionFeatures.model_fields)


def _predict(features):
    response = client.post("/predict", json={"features": features}, headers={"x-internal-api-key": "test_key_123"})
    assert response.status_code == 200
    return response.json()


def test_swapping_fighters_mirrors_the_prediction():
    a = {**{k: 3.0 for k in FEATURES}, "delta_elo": 80.0, "delta_reach": None, "r_age_over35": 0, "b_age_over35": 1}
    b = {k: None if v is None else -v for k, v in a.items()}
    b.update(r_age_over35=1, b_age_over35=0)
    one, two = _predict(a), _predict(b)
    assert one["fighter_a_win_probability"] == pytest.approx(two["fighter_b_win_probability"], abs=2e-4)
    swap = {"A": "B", "B": "A", "r_age_over35": "b_age_over35", "b_age_over35": "r_age_over35"}
    flipped = {f"(Lutador {swap[f[9]]}) Vantagem em {swap.get(f.split()[-1], f.split()[-1])}" for f in two["key_factors"]}
    assert len(flipped & set(one["key_factors"])) >= 7


def test_missing_measures_are_accepted():
    assert 0 < _predict({k: None for k in FEATURES})["fighter_a_win_probability"] < 1
