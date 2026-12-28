"""Perfil dos atletas (medidas, base, nascimento), aplicado sobre o master.csv.

O master guarda o perfil do dia em que cada luta entrou. Dois arquivos o completam:
  - profiles_ufcstats.json: o que a fonte corrigiu ou preencheu depois. Refeito a cada atualizacao.
  - profiles_extra.json: atletas sem medida no UFC Stats, com o link da fonte de cada um.
    So preenche o que falta, nunca substitui.
"""
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parents[2]
MASTER = BASE / "data" / "raw" / "master.csv"
UPDATED = BASE / "data" / "enrichment" / "profiles_ufcstats.json"
EXTRA = BASE / "data" / "enrichment" / "profiles_extra.json"
FIELDS = ("height", "reach_inches", "stance", "dob")


def _read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def apply_profiles(df, updated=None, extra=None):
    updated = _read(UPDATED) if updated is None else updated
    extra = _read(EXTRA) if extra is None else extra
    for corner in "rb":
        ids = df[f"{corner}_fighter_id"]
        for field in FIELDS:
            column = f"{corner}_{field}"
            newer = ids.map({k: v[field] for k, v in updated.items() if field in v})
            missing = ids.map({k: v[field] for k, v in extra.items() if field in v})
            merged = newer.astype(object).where(newer.notna(), df[column].astype(object))
            df[column] = merged.where(merged.notna(), missing)
            if field == "reach_inches":
                df[column] = pd.to_numeric(df[column])
    return df


def load_master():
    """master.csv com os perfis mais recentes. Treino e catalogo leem por aqui."""
    return apply_profiles(pd.read_csv(MASTER, low_memory=False))


def save_updated(source_profiles, master):
    """Guarda so o que a fonte tem hoje de diferente do master."""
    last = pd.concat([
        master[["event_date", f"{c}_fighter_id", *(f"{c}_{f}" for f in FIELDS)]].set_axis(["date", "id", *FIELDS], axis=1)
        for c in "rb"
    ]).sort_values("date", kind="stable").groupby("id").last()
    changes = {}
    for row in last.itertuples():
        now = source_profiles.get(row.Index, {})
        diff = {
            f: now[f] for f in FIELDS
            if f in now and not pd.isna(now[f]) and _plain(now[f]) != _plain(getattr(row, f))
        }
        if diff:
            changes[row.Index] = {"name": now["fighter_name"], **diff}
    UPDATED.write_text(json.dumps(changes, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return changes


def _plain(value):
    return None if pd.isna(value) else str(value).replace(" ", "").removesuffix(".0")
