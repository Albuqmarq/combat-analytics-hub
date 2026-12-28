"""Traduz um confronto para o modelo (features) e o modelo para o torcedor (fatores)."""

STANCE = {"Orthodox": 0, "Southpaw": 1, "Switch": 2}
STANCE_PT = {"Orthodox": "destro", "Southpaw": "canhoto", "Switch": "ambidestro"}

# feature do modelo -> media movel do catalogo (mesmos nomes usados no treino)
ROLLING = (
    "sig_landed", "sig_atmp", "kd", "td_success", "td_atmp", "sub_att", "ctrl_seconds",
    "sig_str_landed_head", "sig_str_landed_body", "sig_str_landed_leg",
    "sig_str_landed_distance", "sig_str_landed_clinch", "sig_str_landed_ground",
    "total_str_landed",
)
# feature do modelo -> medida de forma do catalogo (guardada junto das medias moveis)
FORM = (
    "opp_elo", "perf_elo", "ko_loss_2y", "fights_2y", "decay_win", "sig_pm", "sig_abs_pm",
    "sig_diff_pm", "sig_acc", "sig_def", "td_p15", "td_defense", "td_abs_p15", "ctrl_share", "kd_diff_p15",
)


def _diff(a, b):
    """Diferenca real, ou None quando falta a medida de um dos dois."""
    return None if a is None or b is None else a - b


def _over35(age):
    return None if age is None else int(age > 35)


def build_features(a: dict, b: dict, mode: str = "absoluto") -> dict:
    p4p = mode == "p4p"
    features = {
        "delta_elo": _diff(a["elo"], b["elo"]),
        "delta_days_inactive": _diff(a["daysInactive"], b["daysInactive"]),
        "delta_streak": _diff(a["streak"], b["streak"]),
        "delta_win_rate": _diff(a["winRate"], b["winRate"]),
        "delta_finish_rate": _diff(a["finishRate"], b["finishRate"]),
        "delta_experience": _diff(a["numFights"], b["numFights"]),
        "delta_height": 0 if p4p else _diff(a["heightCm"], b["heightCm"]),
        "delta_reach": 0 if p4p else _diff(a["reachCm"], b["reachCm"]),
        "delta_age": _diff(a["exactAge"], b["exactAge"]),
        "r_age_over35": _over35(a["exactAge"]),
        "b_age_over35": _over35(b["exactAge"]),
        "stance_matchup": _diff(STANCE.get(a["stance"]), STANCE.get(b["stance"])),
    }
    for stat in ROLLING:
        features[f"delta_roll_{stat}"] = _diff(a["rolling"].get(stat), b["rolling"].get(stat))
    for stat in FORM:
        features[f"delta_{stat}"] = _diff(a["rolling"].get(stat), b["rolling"].get(stat))
    return features


def _num(value, digits=1):
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{value:.0f}"
    return text.replace(".", ",")


def _plain(key, text, digits=0):
    return lambda w, l: None if w[key] is None or l[key] is None else text.format(_num(w[key], digits), _num(l[key], digits))


def _percent(key, text):
    return lambda w, l: None if w[key] is None or l[key] is None else text.format(_num(w[key] * 100, 0), _num(l[key] * 100, 0))


def _rolling(stat, text):
    def detail(w, l):
        a, b = w["rolling"].get(stat), l["rolling"].get(stat)
        return None if a is None or b is None else text.format(_num(a), _num(b)) + " por luta, na média recente."
    return detail


def _form(stat, text, digits=1, scale=1):
    def detail(w, l):
        a, b = w["rolling"].get(stat), l["rolling"].get(stat)
        return None if a is None or b is None else text.format(_num(a * scale, digits), _num(b * scale, digits))
    return detail


def _streak(w, l):
    def text(n):
        return "vem de empate ou sem resultado" if not n else f"{abs(n)} {'vitória' if n > 0 else 'derrota'}{'s' if abs(n) > 1 else ''} seguida{'s' if abs(n) > 1 else ''}"
    return f"{text(w['streak'])}, contra {text(l['streak'])}.".capitalize()


def _stance(w, l):
    a, b = STANCE_PT.get(w["stance"]), STANCE_PT.get(l["stance"])
    return f"{a} contra {b}.".capitalize() if a and b else None


_AGE = ("Idade", _plain("age", "{} anos, contra {}."))

# O detalhe mostra os numeros dos dois (favorecido primeiro), sem afirmar quem e "melhor":
# o modelo pesa combinacoes, e o favorecido em um fator nem sempre tem o numero maior.
FACTORS = {
    "delta_elo": ("Rating geral", _plain("elo", "Rating {}, contra {}.")),
    "delta_age": _AGE, "r_age_over35": _AGE, "b_age_over35": _AGE,
    "delta_reach": ("Envergadura", _plain("reachCm", "{} cm, contra {} cm.")),
    "delta_height": ("Altura", _plain("heightCm", "{} cm, contra {} cm.")),
    "delta_streak": ("Momento na carreira", _streak),
    "delta_win_rate": ("Resultados recentes", _percent("winRate", "Venceu {}% das lutas mais recentes, contra {}%.")),
    "delta_finish_rate": ("Poder de finalização", _percent("finishRate", "Venceu antes do tempo {}% das lutas recentes, contra {}%.")),
    "delta_experience": ("Experiência", _plain("numFights", "{} lutas registradas, contra {}.")),
    "delta_days_inactive": ("Ritmo de luta", _plain("daysInactive", "{} dias desde a última luta, contra {}.")),
    "stance_matchup": ("Confronto de bases", _stance),
    "delta_roll_sig_landed": ("Golpes significativos", _rolling("sig_landed", "{} acertados, contra {}")),
    "delta_roll_sig_atmp": ("Volume de ataque", _rolling("sig_atmp", "{} golpes tentados, contra {}")),
    "delta_roll_total_str_landed": ("Volume total de golpes", _rolling("total_str_landed", "{} acertados, contra {}")),
    "delta_roll_kd": ("Poder de nocaute", _rolling("kd", "{} knockdown, contra {}")),
    "delta_roll_td_success": ("Jogo de quedas", _rolling("td_success", "{} quedas, contra {}")),
    "delta_roll_td_atmp": ("Iniciativa de quedas", _rolling("td_atmp", "{} tentativas de queda, contra {}")),
    "delta_roll_sub_att": ("Perigo no chão", _rolling("sub_att", "{} tentativas de finalização, contra {}")),
    "delta_roll_ctrl_seconds": ("Controle", _rolling("ctrl_seconds", "{} segundos no controle, contra {}")),
    "delta_roll_sig_str_landed_head": ("Golpes na cabeça", _rolling("sig_str_landed_head", "{} acertados, contra {}")),
    "delta_roll_sig_str_landed_body": ("Golpes no corpo", _rolling("sig_str_landed_body", "{} acertados, contra {}")),
    "delta_roll_sig_str_landed_leg": ("Chutes na perna", _rolling("sig_str_landed_leg", "{} acertados, contra {}")),
    "delta_roll_sig_str_landed_distance": ("Trocação à distância", _rolling("sig_str_landed_distance", "{} golpes, contra {}")),
    "delta_roll_sig_str_landed_clinch": ("Trabalho no clinch", _rolling("sig_str_landed_clinch", "{} golpes, contra {}")),
    "delta_roll_sig_str_landed_ground": ("Ground and pound", _rolling("sig_str_landed_ground", "{} golpes, contra {}")),
    "delta_opp_elo": ("Nível dos adversários", _form("opp_elo", "Rating médio dos últimos adversários: {}, contra {}.", 0)),
    "delta_perf_elo": ("Desempenho recente", _form("perf_elo", "Rating de desempenho nas últimas lutas: {}, contra {}.", 0)),
    "delta_ko_loss_2y": ("Nocautes sofridos", _form("ko_loss_2y", "Derrotas por nocaute em dois anos: {}, contra {}.", 0)),
    "delta_fights_2y": ("Atividade", _form("fights_2y", "Lutas em dois anos: {}, contra {}.", 0)),
    "delta_decay_win": ("Fase atual", _form("decay_win", "Índice de vitórias que valoriza as lutas recentes: {}%, contra {}%.", 0, 100)),
    "delta_sig_pm": ("Ritmo de golpes", _form("sig_pm", "{} golpes significativos por minuto, contra {}.")),
    "delta_sig_abs_pm": ("Golpes sofridos", _form("sig_abs_pm", "Sofre {} golpes por minuto, contra {}.")),
    "delta_sig_diff_pm": ("Saldo de golpes", _form("sig_diff_pm", "Saldo por minuto (acertados menos sofridos): {}, contra {}.")),
    "delta_sig_acc": ("Precisão", _form("sig_acc", "Acerta {}% dos golpes, contra {}%.", 0, 100)),
    "delta_sig_def": ("Defesa em pé", _form("sig_def", "Evita {}% dos golpes, contra {}%.", 0, 100)),
    "delta_td_p15": ("Ritmo de quedas", _form("td_p15", "{} quedas a cada 15 minutos, contra {}.")),
    "delta_td_defense": ("Defesa de quedas", _form("td_defense", "Evita {}% das quedas, contra {}%.", 0, 100)),
    "delta_td_abs_p15": ("Quedas sofridas", _form("td_abs_p15", "Sofre {} quedas a cada 15 minutos, contra {}.")),
    "delta_ctrl_share": ("Domínio no chão", _form("ctrl_share", "Saldo de controle: {}% do tempo de luta, contra {}%.", 0, 100)),
    "delta_kd_diff_p15": ("Saldo de knockdowns", _form("kd_diff_p15", "Saldo a cada 15 minutos: {}, contra {}.")),
}


def translate_factors(key_factors: list, red: dict, blue: dict) -> list:
    """'(Lutador A) Vantagem em delta_elo' -> rotulo, numeros reais e quem e favorecido."""
    out, seen = [], set()
    for raw in key_factors:
        favors = "red" if "(Lutador A)" in raw else "blue"
        winner, loser = (red, blue) if favors == "red" else (blue, red)
        label, detail = FACTORS[raw.rsplit(" ", 1)[-1]]
        text = detail(winner, loser)
        # Sem o numero dos dois lados nao ha o que explicar; idade aparece uma vez so.
        if text is None or label in seen:
            continue
        seen.add(label)
        out.append({"label": label, "detail": text, "favors": favors})
    return out
