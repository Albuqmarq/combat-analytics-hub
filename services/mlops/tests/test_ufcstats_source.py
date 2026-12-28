import pandas as pd
import pytest

from app.pipeline.ufcstats_source import check_fresh, to_master_rows

URL = "http://ufcstats.com/{}/{}"


def _round(fighter, landed, ctrl="1:30", bout="Ana Lima vs. Bia Cruz"):
    pair = f"{landed} of 20"
    return {
        "EVENT": "UFC 1", "BOUT": bout, "ROUND": "Round 1", "FIGHTER": fighter, "KD": 1.0,
        "SIG.STR.": pair, "TOTAL STR.": pair, "TD": "1 of 2", "SUB.ATT": 0.0, "REV.": 0.0, "CTRL": ctrl,
        **{c: pair for c in ("HEAD", "BODY", "LEG", "DISTANCE", "CLINCH", "GROUND")},
    }


@pytest.fixture
def tables():
    fighters = [("Ana", "Lima", "a1", "115 lbs."), ("Bia", "Cruz", "b1", "115 lbs."),
                ("Bruno", "Silva", "s1", "125 lbs."), ("Bruno", "Silva", "s2", "185 lbs.")]
    result = {"EVENT": "UFC 1", "METHOD": "KO/TKO ", "ROUND": 1, "TIME": "2:00",
              "TIME FORMAT": "3 Rnd (5-5-5)", "REFEREE": None, "DETAILS": None}
    return {
        "ufc_event_details": pd.DataFrame([{"EVENT": "UFC 1", "URL": URL.format("event-details", "e1"),
                                            "DATE": "December 12, 2026", "LOCATION": "Las Vegas"}]),
        "ufc_fight_results": pd.DataFrame([
            {**result, "BOUT": "Ana Lima vs. Bia  Cruz", "OUTCOME": "L/W", "WEIGHTCLASS": "UFC Women's Strawweight Title Bout", "URL": URL.format("fight-details", "f1")},
            {**result, "BOUT": "Bruno Silva vs. Bia Cruz", "OUTCOME": "D/D", "WEIGHTCLASS": "Middleweight Bout", "URL": URL.format("fight-details", "f2")},
            {**result, "BOUT": "Bruno Silva vs. Ana Lima", "OUTCOME": "W/L", "WEIGHTCLASS": "Catch Weight Bout", "URL": URL.format("fight-details", "f3")},
            {**result, "BOUT": "Ana Lima vs. Quem Sabe", "OUTCOME": "W/L", "WEIGHTCLASS": "Bout", "URL": URL.format("fight-details", "f4")},
        ]),
        "ufc_fight_stats": pd.DataFrame([_round("Ana Lima", 7), {**_round("Ana Lima", 3), "ROUND": "Round 2"},
                                         _round("Bia Cruz", 9, ctrl="--")]),
        "ufc_fighter_details": pd.DataFrame([{"FIRST": f, "LAST": l, "NICKNAME": None, "URL": URL.format("fighter-details", i)} for f, l, i, _ in fighters]),
        "ufc_fighter_tott": pd.DataFrame([{"FIGHTER": f"{f} {l}", "HEIGHT": "--", "WEIGHT": w, "REACH": "--", "STANCE": None, "DOB": "--", "URL": URL.format("fighter-details", i)} for f, l, i, w in fighters]),
    }


def test_converte_luta_e_soma_os_rounds(tables):
    row = to_master_rows(tables)[0].set_index("fight_id").loc["f1"]
    assert (row.winner_id, row.result_status, row.title_fight) == ("b1", "win", 1)
    assert row.weight_class == "Women's Strawweight"
    assert row.event_date == "2026-12-12"
    assert row.r_total_sig_landed == 10 and row.r_total_ctrl_seconds == 180


def test_dado_ausente_continua_ausente(tables):
    rows = to_master_rows(tables)[0].set_index("fight_id")
    assert pd.isna(rows.loc["f1", "b_total_ctrl_seconds"])
    assert pd.isna(rows.loc["f1", "r_reach_inches"]) and pd.isna(rows.loc["f1", "r_dob"])
    assert pd.isna(rows.loc["f2", "r_total_sig_landed"])


def test_homonimo_resolvido_pelo_peso_e_ambiguo_descartado(tables):
    rows, skipped = to_master_rows(tables)
    rows = rows.set_index("fight_id")
    assert rows.loc["f2", "r_fighter_id"] == "s2"
    assert rows.loc["f2", "result_status"] == "draw" and pd.isna(rows.loc["f2", "winner_id"])
    assert {s[0] for s in skipped} == {"f3", "f4"}


def test_nao_repete_luta_existente(tables):
    assert "f1" not in set(to_master_rows(tables, skip_ids={"f1"})[0].fight_id)


def test_avisa_quando_a_fonte_para():
    check_fresh(pd.Timestamp("2026-01-24"), "2025-12-13")  # pausa normal de fim de ano
    with pytest.raises(SystemExit, match="Dados parados"):
        check_fresh(pd.Timestamp("2026-03-01"), "2025-12-13")


def test_nome_de_luta_vem_do_id_do_ufc():
    from app.pipeline.ufcstats_source import _name_key
    from app.pipeline.wikidata_source import _name_from_ufc_id
    assert _name_from_ufc_id("charles-oliveira") == _name_key("Charles Oliveira")
    assert _name_from_ufc_id("bruno-silva-2") == _name_key("Bruno Silva")


def test_perfil_da_fonte_corrige_e_o_extra_so_preenche():
    from app.pipeline.profiles import apply_profiles
    row = {f"{c}_{k}": v for c in "rb" for k, v in {"height": None, "reach_inches": 70.0, "stance": None, "dob": "1990-01-01"}.items()}
    df = pd.DataFrame([{**row, "r_fighter_id": "a", "b_fighter_id": "b"}])
    out = apply_profiles(df, updated={"a": {"reach_inches": 71.0}}, extra={"a": {"reach_inches": 99.0, "height": "5' 6\""}}).iloc[0]
    assert (out.r_reach_inches, out.r_height, out.b_reach_inches) == (71.0, "5' 6\"", 70.0)
    assert pd.isna(out.b_height) and pd.isna(out.r_stance)
