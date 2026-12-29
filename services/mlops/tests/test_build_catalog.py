import pandas as pd
import pytest

from app.pipeline.build_catalog import _division, _records, _style_radar

HOJE = pd.Timestamp("2026-01-01")


@pytest.mark.parametrize("rotulo, evento, data, esperado", [
    ("Lightweight", "UFC 300", HOJE, "Lightweight"),
    ("Light Heavyweight", "UFC 300", HOJE, "Light Heavyweight"),
    ("Women's Flyweight", "UFC 300", HOJE, "Women's Flyweight"),
    ("WEC Featherweight", "WEC 40", HOJE, "Featherweight"),
    ("Strikeforce Women's 135 lbs.", "Strikeforce", HOJE, "Women's Bantamweight"),
    ("Ultimate Fighter 33 Welterweight Tournament", "UFC", HOJE, "Welterweight"),
    # Sem categoria comparavel com a de hoje:
    ("Catch Weight", "UFC 300", HOJE, None),
    ("Super Heavyweight", "UFC 300", HOJE, None),
    ("Women's Atomweight", "DREAM 1", HOJE, None),
    ("Middleweight", "PRIDE 20", HOJE, None),
    ("Lightweight", "UFC 15", pd.Timestamp("1997-10-17"), None),
])
def test_categoria_comparavel_com_a_atual(rotulo, evento, data, esperado):
    assert _division(rotulo, evento, data) == esperado


def test_cartel_por_categoria_separa_as_lutas_e_soma_o_total():
    lutas = [("Featherweight", "V"), (None, "V"), ("Featherweight", "D"), ("Lightweight", "E"), ("Featherweight", "NC"), ("Lightweight", "V")]
    assert _records([{"class": c, "result": r} for c, r in lutas]) == [
        {"division": "Lightweight", "record": "1-0-1", "fights": 2},
        {"division": "Featherweight", "record": "1-1", "fights": 3},
        {"division": None, "record": "1-0", "fights": 1},
    ]


def _totals(**changes):
    base = dict(sig_landed=60, minutes=60, finishes=2, decided=6, td_success=4, ctrl_seconds=600, sub_att=2,
                td_stopped=6, opp_td_atmp=10, sig_avoided=100, opp_sig_atmp=200)
    return {**base, **changes}


def _scores(totals, reference=None):
    radar = _style_radar(totals, reference or [True] * len(totals))
    return [{r["subject"]: r["A"] for r in athlete} for athlete in radar]


def test_wrestling_conta_quedas_e_controle():
    normal, controla, derruba, faz_os_dois = _scores([
        _totals(), _totals(ctrl_seconds=1800), _totals(td_success=12), _totals(ctrl_seconds=1800, td_success=12)])
    assert normal["Wrestling"] < controla["Wrestling"] < faz_os_dois["Wrestling"]
    assert normal["Wrestling"] < derruba["Wrestling"] < faz_os_dois["Wrestling"]


def test_nota_com_poucas_lutas_fica_perto_da_media():
    elenco = [_totals(td_success=n, ctrl_seconds=n * 150) for n in range(1, 12)]
    # Mesmo ritmo do melhor do elenco, mas em um decimo do tempo.
    novato = _totals(td_success=1.1, ctrl_seconds=165, minutes=6)
    notas = _scores([*elenco, novato], [True] * 11 + [False])
    assert notas[5]["Wrestling"] <= notas[11]["Wrestling"] < notas[10]["Wrestling"]


def test_sem_medida_a_nota_fica_vazia_e_o_maximo_e_99():
    notas = _scores([_totals(opp_td_atmp=0, td_stopped=0), _totals(), _totals(sig_landed=600)], [False, True, False])
    assert notas[0]["Def. Queda"] is None
    assert notas[2]["Volume"] == 99
