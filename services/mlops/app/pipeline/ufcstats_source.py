"""Atualiza o master.csv com lutas reais do UFC Stats.

Fonte: https://github.com/Greco1899/scrape_ufc_stats, que republica em CSV os dados
publicos de ufcstats.com depois dos eventos. Os IDs de luta, evento e atleta sao os
mesmos do nosso master.csv, entao a juncao e exata (nunca por semelhanca).

Regras:
  - so acrescenta lutas que ainda nao temos; as existentes nao sao alteradas;
  - valor ausente na fonte continua ausente (NaN), nunca e preenchido;
  - luta cujo atleta nao pode ser identificado sem ambiguidade e descartada e registrada.

    python -m app.pipeline.ufcstats_source                 # busca lutas novas
    python -m app.pipeline.ufcstats_source --check-fresh   # falha se a fonte parou
"""
import io
import logging
import os
import re
import sys
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from app.pipeline.profiles import save_updated

logger = logging.getLogger(__name__)

SOURCE_URL = os.getenv(
    "UFCSTATS_CSV_URL",
    "https://raw.githubusercontent.com/Greco1899/scrape_ufc_stats/main",
)
FILES = (
    "ufc_event_details", "ufc_fight_results", "ufc_fight_stats",
    "ufc_fighter_details", "ufc_fighter_tott",
)

# A maior pausa normal do UFC desde 2016 foi de 42 dias (fim de ano).
STALE_DAYS = 50

# Ordem importa: "Light Heavyweight" antes de "Heavyweight", femininos antes de todos.
DIVISIONS = (
    "Women's Strawweight", "Women's Flyweight", "Women's Bantamweight", "Women's Featherweight",
    "Light Heavyweight", "Super Heavyweight", "Heavyweight", "Middleweight", "Welterweight",
    "Lightweight", "Featherweight", "Bantamweight", "Flyweight", "Strawweight",
    "Catch Weight", "Open Weight",
)

# coluna da fonte -> nome no master ("X of Y" vira landed/atmp)
PAIR_STATS = {
    "SIG.STR.": ("sig_landed", "sig_atmp"),
    "TOTAL STR.": ("total_str_landed", "total_str_atmp"),
    "TD": ("td_success", "td_atmp"),
    "HEAD": ("sig_str_landed_head", "sig_str_atmp_head"),
    "BODY": ("sig_str_landed_body", "sig_str_atmp_body"),
    "LEG": ("sig_str_landed_leg", "sig_str_atmp_leg"),
    "DISTANCE": ("sig_str_landed_distance", "sig_str_atmp_distance"),
    "CLINCH": ("sig_str_landed_clinch", "sig_str_atmp_clinch"),
    "GROUND": ("sig_str_landed_ground", "sig_str_atmp_ground"),
}
SINGLE_STATS = {"KD": "kd", "SUB.ATT": "sub_att", "REV.": "rev"}


def _clean(value):
    """Texto sem espacos sobrando; '--' e vazio viram None."""
    if not isinstance(value, str):
        return None
    value = re.sub(r"\s+", " ", value).strip()
    return None if value in ("", "--", "---") else value


def _url_id(url):
    return url.strip().rstrip("/").split("/")[-1]


def _seconds(value):
    value = _clean(value)
    if not value or ":" not in value:
        return np.nan
    minutes, seconds = value.split(":")
    return int(minutes) * 60 + int(seconds)


def _number(value):
    value = _clean(value)
    match = re.search(r"\d+(\.\d+)?", value) if value else None
    return float(match.group()) if match else np.nan


def _division(text):
    return next((d for d in DIVISIONS if d.lower() in text.lower()), None)


def download(source_url: str = SOURCE_URL) -> dict:
    tables = {}
    for name in FILES:
        response = requests.get(f"{source_url}/{name}.csv", timeout=60)
        response.raise_for_status()
        tables[name] = pd.read_csv(io.StringIO(response.content.decode("utf-8")))
    return tables


def load_dir(path: Path) -> dict:
    return {name: pd.read_csv(Path(path) / f"{name}.csv") for name in FILES}


def _fighters(tables) -> dict:
    """nome -> lista de atletas (mais de um quando ha homonimos)."""
    nicknames = {
        _url_id(r.URL): _clean(r.NICKNAME) for r in tables["ufc_fighter_details"].itertuples()
    }
    by_name = {}
    for r in tables["ufc_fighter_tott"].drop_duplicates("URL").itertuples():
        name = _clean(r.FIGHTER)
        if not name:
            continue
        fighter_id = _url_id(r.URL)
        dob = pd.to_datetime(_clean(r.DOB), format="%b %d, %Y", errors="coerce")
        by_name.setdefault(name, []).append({
            "fighter_id": fighter_id,
            "fighter_name": name,
            "fighter_nick_name": nicknames.get(fighter_id),
            "height": _clean(r.HEIGHT),
            "weight_lbs": _number(r.WEIGHT),
            "reach_inches": _number(r.REACH),
            "stance": _clean(r.STANCE),
            "dob": dob.strftime("%Y-%m-%d") if pd.notna(dob) else None,
        })
    return by_name


def _totals(tables) -> dict:
    """(evento, luta, atleta) -> totais da luta (soma dos rounds)."""
    raw = tables["ufc_fight_stats"].drop_duplicates()
    out = pd.DataFrame({
        "event": raw["EVENT"].map(_clean), "bout": raw["BOUT"].map(_clean),
        "fighter": raw["FIGHTER"].map(_clean), "round": raw["ROUND"].map(_clean),
    })
    for column, (landed, attempted) in PAIR_STATS.items():
        pair = raw[column].astype("string").str.extract(r"(\d+)\s+of\s+(\d+)")
        out[landed] = pd.to_numeric(pair[0])
        out[attempted] = pd.to_numeric(pair[1])
    for column, name in SINGLE_STATS.items():
        out[name] = pd.to_numeric(raw[column], errors="coerce")
    out["ctrl_seconds"] = raw["CTRL"].map(_seconds)
    out = out.dropna(subset=["fighter", "round"])
    out = out.drop_duplicates(["event", "bout", "fighter", "round"])
    stats = [c for c in out.columns if c not in ("event", "bout", "fighter", "round")]
    # min_count=1: sem nenhum round registrado o total fica NaN, nao zero.
    grouped = out.groupby(["event", "bout", "fighter"])[stats].sum(min_count=1)
    return grouped.astype(float).to_dict("index")


def _name_key(name):
    """Chave de grafia: ignora acento, hifen, pontuacao, caixa e sufixo Jr./Sr./II/III."""
    text = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9 ]", "", text.replace("-", " "))
    return " ".join(w for w in text.split() if w not in ("jr", "sr", "ii", "iii"))


def _profile_columns(corner):
    return [f"{corner}_{c}" for c in (
        "fighter_id", "fighter_name", "fighter_nick_name", "height", "weight_lbs",
        "reach_inches", "stance", "dob",
    )]


def _aliases(by_name, master=None) -> dict:
    """grafia -> atletas, somando os nomes que o master ja usa para os mesmos IDs."""
    aliases = {}
    known = [f for group in by_name.values() for f in group]
    if master is not None:
        for corner in ("r", "b"):
            part = master[_profile_columns(corner)].drop_duplicates(f"{corner}_fighter_id", keep="last")
            part.columns = [c[2:] for c in part.columns]
            known += part.astype(object).where(part.notna(), None).to_dict("records")
    for fighter in known:
        aliases.setdefault(_name_key(fighter["fighter_name"]), {}).setdefault(fighter["fighter_id"], fighter)
    return {key: list(group.values()) for key, group in aliases.items()}


def _pick(candidates, division_weight):
    """Resolve homonimos pelo peso cadastrado; None se continuar ambiguo."""
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    if division_weight is None:
        return None
    near = [c for c in candidates if abs(c["weight_lbs"] - division_weight) <= 1]
    return near[0] if len(near) == 1 else None


DIVISION_LBS = {
    "Strawweight": 115, "Flyweight": 125, "Bantamweight": 135, "Featherweight": 145,
    "Lightweight": 155, "Welterweight": 170, "Middleweight": 185, "Light Heavyweight": 205,
}


def to_master_rows(tables, skip_ids=frozenset(), master=None):
    """Converte a fonte para o esquema do master.csv. Devolve (linhas, descartadas)."""
    events = {
        _clean(r.EVENT): (_url_id(r.URL), pd.to_datetime(r.DATE), _clean(r.LOCATION))
        for r in tables["ufc_event_details"].itertuples()
    }
    fighters, totals = _fighters(tables), _totals(tables)
    aliases = _aliases(fighters, master)
    rows, skipped = [], []

    def find(name, lbs):
        # Nome exato primeiro; a grafia aproximada so vale se apontar para um unico atleta.
        return _pick(fighters.get(name), lbs) or _pick(aliases.get(_name_key(name)), lbs)

    for r in tables["ufc_fight_results"].drop_duplicates("URL").to_dict("records"):
        fight_id = _url_id(r["URL"])
        if fight_id in skip_ids:
            continue
        event, bout = _clean(r["EVENT"]), _clean(r["BOUT"])
        red_name, _, blue_name = bout.partition(" vs. ")
        weight_text = _clean(r["WEIGHTCLASS"]) or ""
        division = _division(weight_text)
        lbs = DIVISION_LBS.get((division or "").replace("Women's ", ""))
        red, blue = find(red_name, lbs), find(blue_name, lbs)
        if event not in events or not red or not blue or red_name == blue_name:
            skipped.append((fight_id, event, bout))
            continue

        event_id, date, location = events[event]
        outcome = _clean(r["OUTCOME"])
        winner = {"W/L": red, "L/W": blue}.get(outcome)
        row = {
            "fight_id": fight_id, "event_id": event_id, "event_name": event,
            "event_date": date.strftime("%Y-%m-%d"), "event_location": location,
            # Lutas sem divisao no nome (ex.: "BMF Title Bout") ficam como "Bout",
            # a mesma convencao do master.
            "weight_class": division or "Bout",
            "title_fight": int("title" in weight_text.lower()),
            "winner_id": winner["fighter_id"] if winner else None,
            "result_status": {"W/L": "win", "L/W": "win", "D/D": "draw"}.get(outcome, "no_contest"),
            "method": _clean(r["METHOD"]), "finish_round": r["ROUND"],
            "finish_time": _clean(r["TIME"]), "time_format": _clean(r["TIME FORMAT"]),
            "referee": _clean(r["REFEREE"]), "details": _clean(r["DETAILS"]),
        }
        for corner, fighter, name in (("r", red, red_name), ("b", blue, blue_name)):
            row.update({f"{corner}_{k}": v for k, v in fighter.items()})
            stats = totals.get((event, bout, name), {})
            row.update({f"{corner}_total_{k}": v for k, v in stats.items()})
        rows.append(row)
    return pd.DataFrame(rows), skipped


def update_master(tables=None) -> int:
    """Acrescenta as lutas novas ao master.csv e devolve quantas entraram."""
    master_path = Path(__file__).resolve().parents[2] / "data" / "raw" / "master.csv"
    master = pd.read_csv(master_path, low_memory=False)
    tables = tables or download()
    changes = save_updated({f["fighter_id"]: f for group in _fighters(tables).values() for f in group}, master)
    logger.info(f"{len(changes)} atletas com perfil corrigido pela fonte.")
    new, skipped = to_master_rows(tables, skip_ids=set(master["fight_id"]), master=master)
    for fight_id, event, bout in skipped:
        logger.warning(f"Luta descartada (atleta ambiguo ou ausente na fonte): {event} | {bout} | {fight_id}")
    if new.empty:
        logger.info("Nenhuma luta nova na fonte.")
        return 0

    # So acrescenta linhas: o que ja existe no arquivo nao e reescrito. Grava ao lado e
    # troca no fim, para uma falha no meio nao corromper o master atual.
    new = new.reindex(columns=master.columns).astype(object)
    new = new.map(lambda v: int(v) if isinstance(v, float) and v.is_integer() else v)
    current = master_path.read_bytes()
    text = new.to_csv(index=False, header=False, lineterminator="\n").encode("utf-8")
    tmp = master_path.with_suffix(".csv.tmp")
    tmp.write_bytes(current + (b"" if current.endswith(b"\n") else b"\n") + text)
    tmp.replace(master_path)
    logger.info(f"{len(new)} lutas novas ({new.event_date.min()} a {new.event_date.max()}).")
    return len(new)


def check_fresh(today=None, last=None):
    """Falha se faz tempo demais que nao entra luta: sem isto, a fonte parar de ser
    atualizada seria igual a "nenhuma luta nova"."""
    if last is None:
        path = Path(__file__).resolve().parents[2] / "data" / "raw" / "master.csv"
        last = pd.read_csv(path, usecols=["event_date"])["event_date"].max()
    days = ((today or pd.Timestamp.now()) - pd.Timestamp(last)).days
    if days > STALE_DAYS:
        raise SystemExit(f"Dados parados: ultima luta ha {days} dias ({last}). Confira a fonte {SOURCE_URL}")
    logger.info(f"Dados em dia: ultima luta ha {days} dias ({last}).")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    check_fresh() if "--check-fresh" in sys.argv else update_master()
