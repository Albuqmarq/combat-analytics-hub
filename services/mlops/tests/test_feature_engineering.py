import numpy as np
import pandas as pd
from app.pipeline.feature_engineering import (
    FORM_STATS, ROLLING_STATS, build_temporal_features, calculate_deltas, fighter_state, fight_minutes, mirror_features, symmetrize_data,
)
from app.pipeline.train_model import cross_validate, symmetric_proba


def _enriched_row():
    """Monta uma luta ja enriquecida (saida de build_temporal_features),
    no schema real que calculate_deltas espera."""
    row = {
        "fight_id": [1], "winner": ["R"], "event_date": [pd.Timestamp("2021-01-01")],
        "r_elo": [1600.0], "b_elo": [1500.0],
        "r_days_inactive": [100], "b_days_inactive": [200],
        "r_streak": [3], "b_streak": [1],
        "r_win_rate_5": [0.8], "b_win_rate_5": [0.6],
        "r_finish_rate": [0.5], "b_finish_rate": [0.2],
        "r_num_fights": [10], "b_num_fights": [8],
        "r_height": ["6'0\""], "b_height": ["5'10\""],
        "r_reach_inches": [76.0], "b_reach_inches": [72.0],
        "r_dob": [pd.Timestamp("1990-01-01")], "b_dob": [pd.Timestamp("1995-01-01")],
        "r_stance": ["Orthodox"], "b_stance": ["Southpaw"],
    }
    for s in ROLLING_STATS:
        row[f"r_roll_{s}"] = [2.0]
        row[f"b_roll_{s}"] = [1.0]
    for s in FORM_STATS:
        row[f"r_{s}"], row[f"b_{s}"] = [2.0], [1.0]
    return pd.DataFrame(row)


def test_calculate_deltas():
    out = calculate_deltas(_enriched_row())
    assert len(out) == 1
    assert out["delta_elo"].iloc[0] == 100.0
    assert out["delta_experience"].iloc[0] == 2
    assert out["delta_streak"].iloc[0] == 2
    assert round(out["delta_height"].iloc[0], 2) == 5.08      # 182.88 - 177.80
    assert round(out["delta_reach"].iloc[0], 2) == 10.16      # 193.04 - 182.88
    assert out["delta_roll_sig_landed"].iloc[0] == 1.0
    # r ~31 anos, b ~26 -> nenhum acima de 35
    assert out["r_age_over35"].iloc[0] == 0
    assert out["b_age_over35"].iloc[0] == 0


def test_symmetrize_data():
    df = pd.DataFrame({
        "fight_id": [1], "winner": ["R"], "event_date": [pd.Timestamp("2020-01-01")],
        "delta_elo": [50.0], "delta_age": [3.0],
        "r_age_over35": [1], "b_age_over35": [0], "stance_matchup": [1],
    })

    sym = symmetrize_data(df)
    assert len(sym) == 2

    inv = sym.iloc[1]
    assert inv["winner"] == "B"               # vencedor invertido
    assert inv["delta_elo"] == -50.0          # deltas negados
    assert inv["delta_age"] == -3.0
    assert inv["r_age_over35"] == 0            # flags de idade trocadas
    assert inv["b_age_over35"] == 1
    assert inv["stance_matchup"] == -1         # matchup de base negado


def _fight(n, date, status="win", winner="x", landed=10):
    row = {"fight_id": f"f{n}", "event_date": date, "r_fighter_id": "x", "b_fighter_id": "y",
           "winner_id": winner if status == "win" else None, "result_status": status, "method": "KO/TKO",
           "finish_round": 2, "finish_time": "2:30", "time_format": "3 Rnd (5-5-5)"}
    for c in "rb":
        row.update({f"{c}_total_{s}": landed for s in ROLLING_STATS}, **{f"{c}_total_total_str_atmp": landed * 2})
    return row


def test_estado_inclui_a_ultima_luta_e_empate_nao_e_derrota():
    df = pd.DataFrame([_fight(1, "2020-01-01"), _fight(2, "2020-06-01", status="draw")])
    enriched, history, elos = build_temporal_features(df, return_history=True)
    # Antes da 2a luta: uma vitoria. Nada do que acontece nela pode aparecer aqui.
    assert enriched.loc[1, "r_streak"] == 1 and enriched.loc[1, "r_num_fights"] == 1
    state = fighter_state(history["x"], elos["x"], pd.Timestamp("2021-01-01"))
    assert state["num_fights"] == 2 and state["win_rate_5"] == 1.0
    assert elos["x"] > 1500 > elos["y"]


def test_luta_sem_registro_nao_conta_como_zero_golpes():
    df = pd.DataFrame([_fight(1, "2020-01-01", landed=0), _fight(2, "2020-06-01", landed=30)])
    _, history, elos = build_temporal_features(df, return_history=True)
    assert fighter_state(history["x"], elos["x"], pd.Timestamp("2021-01-01"))["roll_sig_landed"] == 30


def test_medida_desconhecida_vira_nan():
    row = _enriched_row()
    row["b_dob"] = pd.NaT
    row["b_reach_inches"] = np.nan
    out = calculate_deltas(row).iloc[0]
    assert np.isnan(out["delta_age"]) and np.isnan(out["b_age_over35"]) and np.isnan(out["delta_reach"])
    assert out["r_age_over35"] == 0


def test_previsao_nao_depende_do_lado():
    class Biased:
        def predict_proba(self, X):
            p = 1 / (1 + np.exp(-(0.3 + X["delta_elo"].to_numpy() / 100)))
            return np.column_stack([1 - p, p])

    X = calculate_deltas(_enriched_row()).drop(columns=["fight_id", "winner", "event_date"])
    assert np.isclose(symmetric_proba(Biased(), X)[0], 1 - symmetric_proba(Biased(), mirror_features(X))[0])


def test_forma_usa_adversario_minutos_e_nocaute_sofrido():
    df = pd.DataFrame([_fight(1, "2020-01-01", landed=30)])
    enriched, history, elos = build_temporal_features(df, return_history=True)
    assert enriched.loc[0, "r_fights_2y"] == 0 and np.isnan(enriched.loc[0, "r_sig_pm"])  # nada da propria luta
    winner, loser = (fighter_state(history[f], elos[f], pd.Timestamp("2020-06-01")) for f in "xy")
    assert fight_minutes(_fight(1, "2020-01-01")) == 7.5 and np.isclose(winner["sig_pm"], 4.0)
    assert (winner["ko_loss_2y"], loser["ko_loss_2y"]) == (0, 1) and winner["perf_elo"] == 1900
    assert winner["decay_win"] > 0.5 > loser["decay_win"]


def test_validacao_cruzada_treina_apenas_com_o_passado(monkeypatch):
    import app.pipeline.train_model as tm
    seen = []

    class Coin:
        def predict_proba(self, X):
            return np.full((len(X), 2), 0.5)

    monkeypatch.setattr(tm, "fit", lambda X, y: seen.append(X["delta_elo"].max()) or Coin())
    monkeypatch.setattr(tm, "CV_YEARS", 2)
    years = pd.Series([2019, 2019, 2020, 2020, 2021, 2021])
    X = pd.DataFrame({"delta_elo": years.astype(float), "stance_matchup": 0.0, "r_age_over35": 0.0, "b_age_over35": 0.0})
    result = cross_validate(X, pd.Series([1, 0] * 3), years)
    assert seen == [2019, 2020] and list(result["folds"]) == ["2020", "2021"]
