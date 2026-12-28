from datetime import date

from fastapi.testclient import TestClient

import app.main as main
from app.catalog import hydrate
from app.matchup import FACTORS, build_features, translate_factors

client = TestClient(main.app)
A, B = (main.catalog.by_id[f["id"]] for f in main.catalog.search(active=True)[:2])


def test_all_features_come_from_the_catalog():
    features = build_features(A, B)
    assert len(features) == 41 and set(features) == set(FACTORS)
    assert features["delta_roll_sig_str_landed_head"] == A["rolling"]["sig_str_landed_head"] - B["rolling"]["sig_str_landed_head"]
    assert features["delta_opp_elo"] == A["rolling"]["opp_elo"] - B["rolling"]["opp_elo"]


def test_unknown_measure_is_never_replaced():
    features = build_features({**A, "reachCm": None, "exactAge": None}, B)
    assert features["delta_reach"] is None and features["delta_age"] is None and features["r_age_over35"] is None


def test_p4p_ignores_size():
    features = build_features(A, B, "p4p")
    assert features["delta_height"] == features["delta_reach"] == 0


def test_factor_text_uses_real_numbers_and_skips_missing():
    factors = translate_factors(["(Lutador B) Vantagem em delta_reach"], {**A, "reachCm": 180.3}, {**B, "reachCm": 193.0})
    assert factors == [{
        "label": "Envergadura", "detail": "193 cm, contra 180 cm.", "favors": "blue",
        "en": {"label": "Reach", "detail": "193 cm vs 180 cm."},
    }]
    assert translate_factors(["(Lutador A) Vantagem em delta_reach"], {**A, "reachCm": None}, B) == []
    for key in FACTORS:
        translate_factors([f"(Lutador A) Vantagem em {key}"], A, B)


def test_age_and_activity_follow_the_calendar():
    fighter = {"birthDate": "1990-06-01", "lastFightDate": "2024-01-01"}
    assert hydrate(fighter, date(2025, 5, 31))["age"] == 34
    assert hydrate(fighter, date(2025, 6, 2))["active"] and not hydrate(fighter, date(2027, 1, 1))["active"]


def test_active_filter_and_real_events():
    active = client.get("/api/v1/fighters?active=true&limit=5").json()
    assert 0 < active["total"] < client.get("/api/v1/fighters?limit=1").json()["total"]
    assert all(f["active"] for f in active["items"])
    events = client.get("/api/v1/events").json()["events"]
    assert events == sorted(events, key=lambda e: e["date"], reverse=True) and events[0]["fights"] > 0


def test_same_fighter_is_rejected():
    assert client.post("/api/v1/predict/matchup", json={"red": A["id"], "blue": A["id"]}).status_code == 422


def test_every_factor_has_both_languages():
    known = {**A, "stance": "Orthodox", "streak": 2}, {**B, "stance": "Southpaw", "streak": -1}
    known[0]["rolling"] = known[1]["rolling"] = {**A["rolling"], "sig_pm": 4.5}
    for key in FACTORS:
        for factor in translate_factors([f"(Lutador A) Vantagem em {key}"], *known):
            assert "contra" not in factor["en"]["detail"] and " vs " in factor["en"]["detail"]
            assert " vs " not in factor["detail"]
    pace = translate_factors(["(Lutador A) Vantagem em delta_sig_pm"], *known)[0]
    assert "4,5" in pace["detail"] and "4.5" in pace["en"]["detail"]
    streak = translate_factors(["(Lutador A) Vantagem em delta_streak"], *known)[0]
    assert streak["en"]["detail"] == "2 wins in a row vs 1 loss."
    assert streak["detail"] == "2 vitórias seguidas, contra 1 derrota seguida."
