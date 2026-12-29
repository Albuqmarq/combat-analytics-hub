"""Gera o catalogo de atletas (fighters.json) e os ultimos eventos (events.json).

Tudo vem do master.csv (UFC Stats) e do enriquecimento do Wikidata. Dado que a fonte nao
tem sai como null: nenhum valor padrao e colocado no lugar.

    python -m app.pipeline.build_catalog
"""
import json
import logging
import math
import os
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from app.pipeline.feature_engineering import (
    FORM_STATS, ROLLING_STATS, build_temporal_features, fight_minutes, fighter_state, parse_height,
)
from app.pipeline.profiles import EXTRA, load_master

logger = logging.getLogger(__name__)

BASE = Path(__file__).resolve().parents[2]
ENRICHMENT = BASE / "data" / "enrichment" / "athletes.json"
# Categoria das lutas em que o UFC Stats nao informa (cinturao BMF), cada uma com a fonte.
DIVISION_FIXES = BASE / "data" / "enrichment" / "divisions.json"
# Com menos lutas que isto, so entra quem esta em atividade.
MIN_FIGHTS = 3
ACTIVE_DAYS = 730
RECENT_FIGHTS = 5
MIN_REFERENCE_FIGHTS = 5
RECENT_EVENTS = 10

DIVISIONS = {
    "Strawweight", "Flyweight", "Bantamweight", "Featherweight", "Lightweight", "Welterweight",
    "Middleweight", "Light Heavyweight", "Heavyweight", "Women's Strawweight",
    "Women's Flyweight", "Women's Bantamweight", "Women's Featherweight",
}
# Eventos em que o mesmo nome de categoria tinha outro limite de peso.
OWN_LIMITS = ("PRIDE", "DREAM", "DYNAMITE")
UNIFIED_RULES = pd.Timestamp("2000-11-17")
_DIVISION_NAME = re.compile(
    r"\b(Women's )?(Light Heavyweight|Strawweight|Flyweight|Bantamweight|Featherweight|Lightweight|"
    r"Welterweight|Middleweight|(?<!Super )Heavyweight|135 lbs|145 lbs)\b")
_BY_POUNDS = {"135 lbs": "Bantamweight", "145 lbs": "Featherweight"}


def catalog_dir() -> Path:
    return Path(os.getenv("CATALOG_DIR") or BASE.parent / "gateway" / "app" / "data")


def _val(value, digits=None):
    """Numero/texto pronto para JSON; NaN, NaT e vazio viram None."""
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    if isinstance(value, str):
        return value.strip() or None
    return round(float(value), digits) if digits is not None else value


def _division(label, event, date):
    """Categoria atual correspondente ao rotulo da luta ("WEC Featherweight" -> "Featherweight").
    None quando nao da para comparar: peso casado, peso aberto ou limites proprios do evento."""
    found = _DIVISION_NAME.search(str(label))
    if not found or date < UNIFIED_RULES or str(event).upper().startswith(OWN_LIMITS):
        return None
    name = (found[1] or "") + _BY_POUNDS.get(found[2], found[2])
    return name if name in DIVISIONS else None


def _record(fights):
    wins, losses, draws = (sum(f["result"] == r for f in fights) for r in "VDE")
    return f"{wins}-{losses}" + (f"-{draws}" if draws else "")


def _records(fights):
    """Cartel em cada categoria, da mais recente para a mais antiga. division None reune as lutas
    sem categoria comparavel, para a soma bater sempre com o cartel total."""
    groups = {}
    for f in reversed(fights):
        groups.setdefault(f["class"], []).append(f)
    return [{"division": d, "record": _record(groups[d]), "fights": len(groups[d])}
            for d in sorted(groups, key=lambda d: d is None)]


def _slug(name):
    return "".join(ch for ch in name.lower().strip().replace(" ", "-") if ch.isalnum() or ch == "-")


CAREER_STATS = ("sig_landed", "sig_atmp", "td_success", "td_atmp", "sub_att", "ctrl_seconds")


def _fights_by_athlete(df):
    """{atleta: lutas em ordem de data}, com o que ele fez e o que sofreu em cada uma."""
    fights = {}
    for row in df.sort_values("event_date", kind="stable").to_dict("records"):
        seconds = _duration(row)
        attempts = [row[f"{c}_total_total_str_atmp"] for c in "rb"]
        measured = seconds is not None and np.nansum(attempts) > 0
        for c, o in (("r", "b"), ("b", "r")):
            fight = {
                "name": row[f"{c}_fighter_name"], "nick": row[f"{c}_fighter_nick_name"],
                "opponent": row[f"{o}_fighter_name"], "height": row[f"{c}_height"],
                "weight": row[f"{c}_weight_lbs"], "reach": row[f"{c}_reach_inches"],
                "stance": row[f"{c}_stance"], "dob": row[f"{c}_dob"], "division": row["weight_class"],
                "class": _division(row["weight_class"], row["event_name"], row["event_date"]),
                "title": row["title_fight"], "date": row["event_date"], "event": row["event_name"],
                "method": row["method"], "round": row["finish_round"], "time": row["finish_time"], "result": _result(row, c), "seconds": seconds if measured else None,
            }
            if measured:
                for stat in CAREER_STATS:
                    fight[stat], fight[f"opp_{stat}"] = row[f"{c}_total_{stat}"], row[f"{o}_total_{stat}"]
            fights.setdefault(row[f"{c}_fighter_id"], []).append(fight)
    return fights


def _duration(row):
    """Duracao real da luta em segundos."""
    minutes = fight_minutes(row)
    return None if math.isnan(minutes) else round(minutes * 60)


def _ratio(a, b):
    return a / b if b else np.nan


def _career(fights):
    """Precisao de carreira, em %, calculada das proprias lutas registradas."""
    measured = [f for f in fights if f["seconds"]]
    total = {k: float(np.nansum([f[k] for f in measured])) for k in CAREER_STATS}
    return {
        "str_acc": 100 * _ratio(total["sig_landed"], total["sig_atmp"]),
        "td_acc": 100 * _ratio(total["td_success"], total["td_atmp"]),
    }


# Notas de estilo: (nota, medidas). Cada medida e feito / oportunidade, e o ultimo numero e quanta
# oportunidade "media" se soma a de cada atleta: com poucas lutas, a nota fica perto da media.
STYLE_SCORES = (
    ("Volume", [("sig_landed", "minutes", 60)]),
    ("Finalização", [("finishes", "decided", 5)]),
    # Derrubar e controlar: metade cada.
    ("Wrestling", [("td_success", "minutes", 60), ("ctrl_seconds", "minutes", 60)]),
    ("Jiu-Jitsu", [("sub_att", "minutes", 60)]),
    ("Def. Queda", [("td_stopped", "opp_td_atmp", 15)]),
    ("Def. em Pé", [("sig_avoided", "opp_sig_atmp", 200)]),
)


def _style_totals(fights):
    measured = [f for f in fights if f["seconds"]]
    decided = [f for f in fights if f["result"] in ("V", "D")][-10:]
    total = {k: float(np.nansum([f[k] for f in measured])) for s in CAREER_STATS for k in (s, f"opp_{s}")}
    return {
        **total, "minutes": sum(f["seconds"] for f in measured) / 60,
        "td_stopped": total["opp_td_atmp"] - total["opp_td_success"],
        "sig_avoided": total["opp_sig_atmp"] - total["opp_sig_landed"],
        "finishes": sum(f["result"] == "V" and str(f["method"]).startswith(("KO/TKO", "TKO", "Submission")) for f in decided),
        "decided": len(decided),
    }


def _style_radar(totals, reference):
    """Nota = % dos atletas de referencia (lista de bool) que ficam abaixo. Vai de 0 a 99, porque
    ninguem supera a si mesmo. Sem oportunidade medida, a nota e None."""
    data, ref = pd.DataFrame(totals), np.array(reference, dtype=bool)

    def percentile(values):
        ranked = np.sort(values[ref])
        return (np.searchsorted(ranked, values, "left") + np.searchsorted(ranked, values, "right")) / 2 / len(ranked) * 100

    columns = {}
    for label, measures in STYLE_SCORES:
        parts = []
        for done, chance, prior in measures:
            average = data[done][ref].sum() / data[chance][ref].sum()
            parts.append(percentile(((data[done] + prior * average) / (data[chance] + prior)).to_numpy()))
        score = percentile(np.mean(parts, axis=0)) if len(parts) > 1 else parts[0]
        columns[label] = [int(min(99, round(s))) if c > 0 else None for s, c in zip(score, data[measures[0][1]])]
    return [[{"subject": label, "A": columns[label][i], "fullMark": 100} for label, _ in STYLE_SCORES] for i in range(len(data))]


def _result(row, corner):
    if row["result_status"] != "win":
        return "E" if row["result_status"] == "draw" else "NC"
    return "V" if row["winner_id"] == row[f"{corner}_fighter_id"] else "D"


def build_catalog():
    df = load_master()
    _, history, elos = build_temporal_features(df, return_history=True)
    df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")
    fixes = json.loads(DIVISION_FIXES.read_text(encoding="utf-8"))
    unknown = df["weight_class"] == "Bout"
    df.loc[unknown, "weight_class"] = df["fight_id"].map({k: v["division"] for k, v in fixes.items()}).fillna("Bout")
    recent = df["event_date"] >= df["event_date"].max() - pd.Timedelta(days=ACTIVE_DAYS)
    for r in df[recent & (df["weight_class"] == "Bout")].itertuples():
        logger.warning(f"Luta sem categoria na fonte: {r.event_name} | {r.r_fighter_name} x {r.b_fighter_name} | {r.fight_id}")
    athletes = _fights_by_athlete(df.dropna(subset=["event_date"]))
    today = pd.Timestamp.now().normalize()
    extra = json.loads(ENRICHMENT.read_text(encoding="utf-8")) if ENRICHMENT.exists() else {}

    profiles = json.loads(EXTRA.read_text(encoding="utf-8"))

    groups = {
        fid: fights for fid, fights in athletes.items()
        if len(fights) >= MIN_FIGHTS or (today - fights[-1]["date"]).days <= ACTIVE_DAYS
    }
    names = {fid: fights[-1]["name"] for fid, fights in groups.items()}
    slugs = {fid: _slug(n) for fid, n in names.items()}
    # Homonimos: todos levam um pedaco do ID do UFC Stats, para o endereco nunca mudar de dono.
    repeated = {s for s, n in Counter(slugs.values()).items() if n > 1}

    out = []
    for fid, fights in groups.items():
        state, career = fighter_state(history[fid], elos.get(fid, 1500.0), today), _career(fights)

        def known(field):
            """Valor mais recente que a fonte informou."""
            return next((f[field] for f in reversed(fights) if _val(f[field]) is not None), None)

        height, reach, weight = parse_height(known("height")), known("reach"), known("weight")
        dob = pd.to_datetime(known("dob"), errors="coerce")
        # A categoria atual e a da ultima luta; o rotulo antigo so vale para quem nao tem outra.
        divisions = [f["class"] for f in fights if f["class"]] or [f["division"] for f in fights if f["division"] in DIVISIONS]
        info = extra.get(fid, {})
        if not info.get("country"):
            info = {**info, **{k: v for k, v in profiles.get(fid, {}).items() if k in ("country", "flag")}}
        finish = state["finish_rate"]
        slug = slugs[fid]

        out.append({
            "id": f"{slug}-{fid[:6]}" if slug in repeated else slug, "ufcStatsId": fid,
            "name": names[fid], "nickname": _val(known("nick")),
            "category": divisions[-1] if divisions else None,
            "record": _record(fights), "records": _records(fights),
            "country": info.get("country"), "flag": info.get("flag"), "photo": info.get("photo"),
            "birthDate": str(dob.date()) if pd.notna(dob) else None,
            "heightCm": _val(height, 1), "stance": _val(known("stance")),
            "reachCm": None if reach is None else round(reach * 2.54, 1),
            "weightKg": None if weight is None else round(weight * 0.45359237, 1),
            "lastFightDate": str(fights[-1]["date"].date()),
            "elo": round(state["elo"], 1), "streak": state["streak"], "numFights": state["num_fights"],
            "winRate": _val(state["win_rate_5"], 4), "finishRate": _val(finish, 4),
            # As mesmas medidas usadas no treino, sem arredondar para exibicao.
            "rolling": {
                **{s: _val(state[f"roll_{s}"], 4) for s in ROLLING_STATS},
                **{s: _val(state[s], 4) for s in FORM_STATS},
            },
            "stats": {
                "striking": _val(career.get("str_acc"), 0), "takedown": _val(career.get("td_acc"), 0),
                "titleFights": int(sum(f["title"] == 1 for f in fights)),
            },
            "radar": [],
            "lastFights": [
                {"date": str(f["date"].date()), "event": f["event"], "opponent": f["opponent"],
                 "result": f["result"], "method": _val(f["method"]), "round": _val(f["round"]), "time": _val(f["time"])}
                for f in reversed(fights[-RECENT_FIGHTS:])
            ],
        })

    # As notas comparam com quem esta em atividade e tem historico.
    reference = [f["numFights"] >= MIN_REFERENCE_FIGHTS and (today - pd.Timestamp(f["lastFightDate"])).days <= ACTIVE_DAYS for f in out]
    for fighter, radar in zip(out, _style_radar([_style_totals(f) for f in groups.values()], reference)):
        fighter["radar"] = radar

    out.sort(key=lambda x: -x["elo"])
    events = df.groupby("event_id").agg(
        name=("event_name", "first"), date=("event_date", "first"),
        location=("event_location", "first"), fights=("fight_id", "count"),
    ).sort_values("date", ascending=False).head(RECENT_EVENTS).reset_index()
    events = [
        {"id": e.event_id, "name": e.name, "date": str(e.date.date()), "location": _val(e.location), "fights": int(e.fights)}
        for e in events.itertuples(index=False)
    ]

    target = catalog_dir()
    target.mkdir(parents=True, exist_ok=True)
    # allow_nan=False: um NaN esquecido quebra aqui, e nao no navegador.
    (target / "fighters.json").write_text(json.dumps(out, ensure_ascii=False, allow_nan=False), encoding="utf-8")
    (target / "events.json").write_text(json.dumps(events, ensure_ascii=False, indent=1), encoding="utf-8")
    metrics = BASE / "models" / "metrics.json"
    if metrics.exists():
        (target / "model_metrics.json").write_text(metrics.read_text(encoding="utf-8"), encoding="utf-8")
    logger.info(f"Catalogo: {len(out)} atletas, ultima luta em {out and max(f['lastFightDate'] for f in out)}")
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    build_catalog()
