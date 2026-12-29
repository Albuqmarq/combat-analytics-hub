import pandas as pd
import pytest

from app.pipeline.build_catalog import _division, _records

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
