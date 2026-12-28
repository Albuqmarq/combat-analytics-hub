import json
import logging
import re
from pathlib import Path
import pandas as pd
import numpy as np

from app.pipeline.profiles import load_master

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

K_FACTOR = 32
STANCE_ENCODE = {'Orthodox': 0, 'Southpaw': 1, 'Switch': 2}

ROLLING_STATS = [
    'sig_landed', 'sig_atmp', 'kd', 'td_success', 'td_atmp',
    'sub_att', 'ctrl_seconds', 'sig_str_landed_head', 'sig_str_landed_body',
    'sig_str_landed_leg', 'sig_str_landed_distance', 'sig_str_landed_clinch',
    'sig_str_landed_ground', 'total_str_landed'
]

# Forma do atleta: qualidade dos adversarios, desgaste e ritmo por minuto (com o que sofreu).
# Escolhidas por validacao cruzada temporal (2016-2023); ver train_model.cross_validate.
FORM_STATS = [
    'opp_elo', 'perf_elo', 'ko_loss_2y', 'fights_2y', 'decay_win', 'sig_pm', 'sig_abs_pm',
    'sig_diff_pm', 'sig_acc', 'sig_def', 'td_p15', 'td_defense', 'td_abs_p15', 'ctrl_share', 'kd_diff_p15',
]
_PAIRED = ('sig_landed', 'sig_atmp', 'td_success', 'td_atmp', 'ctrl_seconds', 'kd')

def expected_score(ra, rb):
    return 1 / (1 + 10 ** ((rb - ra) / 400))

def parse_height(h):
    if pd.isna(h) or not isinstance(h, str): return np.nan
    try:
        p = h.replace('"','').replace(' ','').split("'")
        return round(float(p[0]) * 30.48 + (float(p[1]) if len(p) > 1 and p[1] else 0) * 2.54, 2)
    except: return np.nan

def safe_float(v):
    """Numero ou NaN. Ausente continua ausente: zero significaria 'aconteceu zero vezes'."""
    try: return float(v)
    except (TypeError, ValueError): return np.nan


def fight_stats(row, corner):
    """Estatisticas do atleta na luta. Se nenhum dos dois tem golpe registrado, a luta
    nao foi contabilizada na fonte (vem como zero) e tudo vira NaN."""
    attempts = [safe_float(row.get(f'{c}_total_total_str_atmp')) for c in ('r', 'b')]
    if not np.nansum(attempts):
        return {s: np.nan for s in ROLLING_STATS}
    return {s: safe_float(row.get(f'{corner}_total_{s}')) for s in ROLLING_STATS}


def fight_minutes(row):
    """Duracao real da luta: rounds completos mais o tempo do ultimo."""
    try:
        minutes, seconds = str(row['finish_time']).split(':')
        lengths = re.search(r'\(([\d-]+)\)', str(row['time_format']))
        rounds = [int(m) for m in lengths[1].split('-')] if lengths else [5] * 5
        return sum(rounds[:int(row['finish_round']) - 1]) + int(minutes) + int(seconds) / 60
    except (KeyError, ValueError):
        return np.nan


def _mean(values):
    values = [v for v in values if v is not None and not np.isnan(v)]
    return float(np.mean(values)) if values else np.nan


def _ratio(a, b):
    return a / b if b > 0 else np.nan


def form_state(hist, date):
    """Forma do atleta antes de `date`. Lutas antigas pesam menos (meia-vida de 2 anos nos
    resultados e 3 nas estatisticas). O que nao foi medido fica NaN."""
    recent, decided = hist[-5:], [h for h in hist if h['win'] is not None]
    days = lambda h: (date - h['date']).days
    weights = [.5 ** (days(h) / 730) for h in decided]
    measured = [(.5 ** (days(h) / 1095), h) for h in hist if not np.isnan(h['sig_landed']) and h['minutes'] > 0]
    total = lambda k: sum(w * h[k] for w, h in measured if not np.isnan(h[k]))
    minutes = total('minutes')
    return {
        'opp_elo': _mean([h['opp_elo'] for h in recent]),
        # Rating de desempenho: Elo do adversario, +400 na vitoria e -400 na derrota.
        'perf_elo': _mean([h['opp_elo'] + 400 * (2 * h['win'] - 1) for h in recent if h['win'] is not None]),
        'ko_loss_2y': float(sum(h['ko_loss'] for h in hist if days(h) <= 730)),
        'fights_2y': float(sum(days(h) <= 730 for h in hist)),
        # Uma vitoria e uma derrota ficticias evitam 100% ou 0% com poucas lutas.
        'decay_win': (sum(w * h['win'] for w, h in zip(weights, decided)) + 1) / (sum(weights) + 2),
        'sig_pm': _ratio(total('sig_landed'), minutes),
        'sig_abs_pm': _ratio(total('opp_sig_landed'), minutes),
        'sig_diff_pm': _ratio(total('sig_landed') - total('opp_sig_landed'), minutes),
        'sig_acc': _ratio(total('sig_landed'), total('sig_atmp')),
        'sig_def': 1 - _ratio(total('opp_sig_landed'), total('opp_sig_atmp')),
        'td_p15': _ratio(15 * total('td_success'), minutes),
        'td_defense': 1 - _ratio(total('opp_td_success'), total('opp_td_atmp')),
        'td_abs_p15': _ratio(15 * total('opp_td_success'), minutes),
        'ctrl_share': _ratio((total('ctrl_seconds') - total('opp_ctrl_seconds')) / 60, minutes),
        'kd_diff_p15': _ratio(15 * (total('kd') - total('opp_kd')), minutes),
    }


def fighter_state(hist, elo, date):
    """Retrato do atleta em uma data, usando apenas as lutas anteriores a ela.
    E a unica definicao das features: vale para o treino e para o catalogo."""
    streak = 0
    for h in reversed(hist):
        if h['win'] is None or (streak and (h['win'] == 1) != (streak > 0)):
            break
        streak += 1 if h['win'] == 1 else -1
    decided = [h for h in hist if h['win'] is not None]
    state = {
        'elo': elo,
        'days_inactive': (date - hist[-1]['date']).days if hist else np.nan,
        'streak': streak,
        'win_rate_5': _mean([h['win'] for h in decided[-5:]]),
        'finish_rate': _mean([h['was_finish'] for h in decided[-10:]]),
        'num_fights': len(hist),
    }
    for s in ROLLING_STATS:
        state[f'roll_{s}'] = _mean([h[s] for h in hist[-5:]])
    if not hist:
        # Estreante: aqui zero e fato (nunca lutou nesta base), nao dado ausente. Sem isto o
        # delta inteiro viraria NaN e o historico do adversario se perderia.
        state.update({k: 0.0 for k in state if k.startswith('roll_')}, days_inactive=0, finish_rate=0.0)
    if not decided:
        state['win_rate_5'] = 0.5
    return {**state, **form_state(hist, date)}


def build_temporal_features(df: pd.DataFrame, return_history: bool = False):
    """Enriquece cada luta com o estado PRE-luta dos dois atletas. Com return_history,
    devolve tambem {atleta: historico} e {atleta: Elo} apos a ultima luta."""
    logger.info("Construindo features temporais (Elo, medias moveis, sequencia, inatividade)...")
    df = df.copy()
    df['event_date'] = pd.to_datetime(df['event_date'], errors='coerce')
    df = df.dropna(subset=['event_date']).sort_values('event_date', kind='stable').reset_index(drop=True)

    history, elos, enriched = {}, {}, []
    for row in df.to_dict('records'):
        date = row['event_date']
        ids = {c: row[f'{c}_fighter_id'] for c in ('r', 'b')}
        pre_elo = {c: elos.get(ids[c], 1500.0) for c in ('r', 'b')}

        feat = {'fight_id': row['fight_id']}
        for c in ('r', 'b'):
            state = fighter_state(history.setdefault(ids[c], []), pre_elo[c], date)
            feat.update({f'{c}_{k}': v for k, v in state.items()})
        enriched.append(feat)

        method = str(row.get('method', ''))
        is_finish = int(method.startswith(('KO/TKO', 'TKO', 'Submission')))
        minutes, stats = fight_minutes(row), {c: fight_stats(row, c) for c in ('r', 'b')}
        for c, other in (('r', 'b'), ('b', 'r')):
            # Empate e luta sem resultado nao sao vitoria nem derrota.
            win = None if row['result_status'] != 'win' else int(row['winner_id'] == ids[c])
            if win is not None:
                elos[ids[c]] = pre_elo[c] + K_FACTOR * (win - expected_score(pre_elo[c], pre_elo[other]))
            history[ids[c]].append({
                'date': date, 'win': win, 'was_finish': is_finish if win else 0,
                'fight_id': row['fight_id'], 'minutes': minutes, 'opp_elo': pre_elo[other],
                'ko_loss': int(win == 0 and 'KO' in method), **stats[c],
                **{f'opp_{s}': stats[other][s] for s in _PAIRED},
            })

    out = pd.merge(df, pd.DataFrame(enriched), on='fight_id', how='left')
    return (out, history, elos) if return_history else out

def calculate_deltas(df: pd.DataFrame) -> pd.DataFrame:
    if 'r_height' in df.columns:
        df['r_height_cm'] = df['r_height'].apply(parse_height)
        df['b_height_cm'] = df['b_height'].apply(parse_height)

    if 'r_reach_inches' in df.columns:
        df['r_reach_cm'] = df['r_reach_inches'] * 2.54
        df['b_reach_cm'] = df['b_reach_inches'] * 2.54

    df['r_dob'] = pd.to_datetime(df['r_dob'], errors='coerce')
    df['b_dob'] = pd.to_datetime(df['b_dob'], errors='coerce')
    r_age = (df['event_date'] - df['r_dob']).dt.days / 365.25
    b_age = (df['event_date'] - df['b_dob']).dt.days / 365.25

    if 'r_stance' in df.columns:
        df['r_stance_enc'] = df['r_stance'].map(STANCE_ENCODE)
        df['b_stance_enc'] = df['b_stance'].map(STANCE_ENCODE)
    else:
        df['r_stance_enc'] = np.nan
        df['b_stance_enc'] = np.nan

    out = pd.DataFrame()
    out['fight_id'] = df['fight_id']
    out['winner'] = df['winner']
    # Mantemos a data do evento para permitir o split temporal (treinar no passado,
    # testar no futuro). Ela e descartada antes de salvar o dataset de modelagem.
    out['event_date'] = df['event_date']

    out['delta_elo'] = df['r_elo'] - df['b_elo']
    out['delta_days_inactive'] = df['r_days_inactive'] - df['b_days_inactive']
    out['delta_streak'] = df['r_streak'] - df['b_streak']
    out['delta_win_rate'] = df['r_win_rate_5'] - df['b_win_rate_5']
    out['delta_finish_rate'] = df['r_finish_rate'] - df['b_finish_rate']
    out['delta_experience'] = df['r_num_fights'] - df['b_num_fights']
    out['delta_height'] = df['r_height_cm'] - df['b_height_cm']
    out['delta_reach'] = df['r_reach_cm'] - df['b_reach_cm']
    out['delta_age'] = r_age - b_age
    out['r_age_over35'] = (r_age > 35).astype(float).where(r_age.notna())
    out['b_age_over35'] = (b_age > 35).astype(float).where(b_age.notna())
    out['stance_matchup'] = df['r_stance_enc'] - df['b_stance_enc']

    for stat in ROLLING_STATS:
        out[f'delta_roll_{stat}'] = df[f'r_roll_{stat}'] - df[f'b_roll_{stat}']
    for stat in FORM_STATS:
        out[f'delta_{stat}'] = df[f'r_{stat}'] - df[f'b_{stat}']

    # Medida ausente fica NaN: o XGBoost trata ausencia nativamente.
    return out.dropna(subset=['fight_id', 'event_date'])

def mirror_features(X: pd.DataFrame) -> pd.DataFrame:
    """A mesma luta com os cantos trocados."""
    out = X.copy()
    signed = [c for c in out.columns if c.startswith('delta_')] + ['stance_matchup']
    out[signed] = -out[signed]
    out[['r_age_over35', 'b_age_over35']] = X[['b_age_over35', 'r_age_over35']].values
    return out

def symmetrize_data(df: pd.DataFrame) -> pd.DataFrame:
    inv = mirror_features(df)
    inv['winner'] = inv['winner'].map({'R': 'B', 'B': 'R'})
    return pd.concat([df, inv], ignore_index=True)

def _to_model_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Converte um recorte (ja simetrizado ou nao) no formato de modelagem:
    apenas features + coluna 'target', descartando metadados (fight_id, winner, event_date)."""
    df = df.dropna(subset=['winner']).copy()
    df['target'] = (df['winner'] == 'R').astype(int)
    drop_cols = ['fight_id', 'winner', 'event_date']
    features_to_keep = [c for c in df.columns if c not in drop_cols]
    return df[features_to_keep]


def temporal_split_and_save(df: pd.DataFrame, output_dir: Path):
    """Split TEMPORAL para evitar vazamento: treina no passado e avalia no futuro.

    Regras anti-vazamento:
      1. Ordena por data e corta em 70% / 15% / 15% de forma cronologica.
      2. Espelha (R<->B) apenas o treino. Validacao e teste guardam cada luta uma vez;
         a avaliacao usa a media das duas ordens, igual ao que o app faz.
    Salva tambem all.parquet (todas as lutas uma vez, em ordem e com a data), usado na
    validacao cruzada temporal e no ajuste final do modelo publicado.
    """
    df = df.sort_values('event_date', kind='stable').reset_index(drop=True)
    train_end, val_end = int(len(df) * 0.70), int(len(df) * 0.85)
    parts = {'train': df.iloc[:train_end], 'val': df.iloc[train_end:val_end], 'test': df.iloc[val_end:]}

    output_dir.mkdir(parents=True, exist_ok=True)
    for name, part in parts.items():
        logger.info(f"{name}: {len(part)} lutas, {part['event_date'].min().date()} a {part['event_date'].max().date()}")
        frame = symmetrize_data(part) if name == 'train' else part
        _to_model_frame(frame).to_parquet(output_dir / f"{name}.parquet", index=False)
    known = df.dropna(subset=['winner'])
    _to_model_frame(known).assign(event_date=known['event_date']).to_parquet(output_dir / "all.parquet", index=False)

    split = {name: [str(p['event_date'].min().date()), str(p['event_date'].max().date())] for name, p in parts.items()}
    (output_dir / "split.json").write_text(json.dumps(split), encoding="utf-8")

def main():
    base_dir = Path(__file__).resolve().parent.parent.parent
    input_path = base_dir / "data" / "raw" / "master.csv"
    output_dir = base_dir / "data" / "features"

    if not input_path.exists():
        raise FileNotFoundError(input_path)

    df = build_temporal_features(load_master())
    df = df[df['result_status'] == 'win'].copy()
    df['winner'] = np.where(df['winner_id'] == df['r_fighter_id'], 'R', 'B')
    temporal_split_and_save(calculate_deltas(df), output_dir)
    logger.info("Concluido")

if __name__ == "__main__":
    main()
