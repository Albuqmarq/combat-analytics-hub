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
    return f"{value:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{value:.0f}"


def _texts(a, b, pt, en, digits=0, scale=1):
    """O mesmo par de numeros nas duas linguas, ou None se faltar a medida de alguem."""
    if a is None or b is None:
        return None
    a, b = _num(a * scale, digits), _num(b * scale, digits)
    return pt.format(a.replace(".", ","), b.replace(".", ",")), en.format(a, b)


def _plain(key, pt, en):
    return lambda w, l: _texts(w[key], l[key], pt, en)


def _percent(key, pt, en):
    return lambda w, l: _texts(w[key], l[key], pt, en, scale=100)


def _form(stat, pt, en, digits=1, scale=1):
    return lambda w, l: _texts(w["rolling"].get(stat), l["rolling"].get(stat), pt, en, digits, scale)


def _rolling(stat, pt, en):
    return _form(stat, pt + " por luta, na média recente.", en + " per fight, recent average.")


def _streak(w, l):
    def pt(n):
        s = "s" if abs(n) > 1 else ""
        return f"{abs(n)} {'vitória' if n > 0 else 'derrota'}{s} seguida{s}" if n else "vem de empate ou sem resultado"

    def en(n):
        many = abs(n) > 1
        word = ("wins" if many else "win") if n > 0 else ("losses" if many else "loss")
        return f"{abs(n)} {word}{' in a row' if many else ''}" if n else "coming off a draw or no contest"

    a, b = w["streak"], l["streak"]
    return f"{pt(a)}, contra {pt(b)}.".capitalize(), f"{en(a)} vs {en(b)}.".capitalize()


def _stance(w, l):
    a, b = w["stance"], l["stance"]
    if a not in STANCE_PT or b not in STANCE_PT:
        return None
    return f"{STANCE_PT[a]} contra {STANCE_PT[b]}.".capitalize(), f"{a} vs {b}.".capitalize()


_AGE = ("Idade", "Age", _plain("age", "{} anos, contra {}.", "{} years old vs {}."))

# O detalhe mostra os numeros dos dois (favorecido primeiro), sem afirmar quem e "melhor":
# o modelo pesa combinacoes, e o favorecido em um fator nem sempre tem o numero maior.
FACTORS = {
    "delta_elo": ("Rating geral", "Overall rating", _plain("elo", "Rating {}, contra {}.", "Rating {} vs {}.")),
    "delta_age": _AGE, "r_age_over35": _AGE, "b_age_over35": _AGE,
    "delta_reach": ("Envergadura", "Reach", _plain("reachCm", "{} cm, contra {} cm.", "{} cm vs {} cm.")),
    "delta_height": ("Altura", "Height", _plain("heightCm", "{} cm, contra {} cm.", "{} cm vs {} cm.")),
    "delta_streak": ("Momento na carreira", "Career momentum", _streak),
    "delta_win_rate": ("Resultados recentes", "Recent results", _percent("winRate", "Venceu {}% das lutas mais recentes, contra {}%.", "Won {}% of the most recent fights vs {}%.")),
    "delta_finish_rate": ("Poder de finalização", "Finishing power", _percent("finishRate", "Venceu antes do tempo {}% das lutas recentes, contra {}%.", "Won {}% of recent fights inside the distance vs {}%.")),
    "delta_experience": ("Experiência", "Experience", _plain("numFights", "{} lutas registradas, contra {}.", "{} recorded fights vs {}.")),
    "delta_days_inactive": ("Ritmo de luta", "Layoff", _plain("daysInactive", "{} dias desde a última luta, contra {}.", "{} days since the last fight vs {}.")),
    "stance_matchup": ("Confronto de bases", "Stance matchup", _stance),
    "delta_roll_sig_landed": ("Golpes significativos", "Significant strikes", _rolling("sig_landed", "{} acertados, contra {}", "{} landed vs {}")),
    "delta_roll_sig_atmp": ("Volume de ataque", "Striking volume", _rolling("sig_atmp", "{} golpes tentados, contra {}", "{} strikes attempted vs {}")),
    "delta_roll_total_str_landed": ("Volume total de golpes", "Total strikes", _rolling("total_str_landed", "{} acertados, contra {}", "{} landed vs {}")),
    "delta_roll_kd": ("Poder de nocaute", "Knockout power", _rolling("kd", "{} knockdown, contra {}", "{} knockdowns vs {}")),
    "delta_roll_td_success": ("Jogo de quedas", "Takedown game", _rolling("td_success", "{} quedas, contra {}", "{} takedowns vs {}")),
    "delta_roll_td_atmp": ("Iniciativa de quedas", "Takedown attempts", _rolling("td_atmp", "{} tentativas de queda, contra {}", "{} takedown attempts vs {}")),
    "delta_roll_sub_att": ("Perigo no chão", "Submission threat", _rolling("sub_att", "{} tentativas de finalização, contra {}", "{} submission attempts vs {}")),
    "delta_roll_ctrl_seconds": ("Controle", "Control", _rolling("ctrl_seconds", "{} segundos no controle, contra {}", "{} seconds in control vs {}")),
    "delta_roll_sig_str_landed_head": ("Golpes na cabeça", "Head strikes", _rolling("sig_str_landed_head", "{} acertados, contra {}", "{} landed vs {}")),
    "delta_roll_sig_str_landed_body": ("Golpes no corpo", "Body strikes", _rolling("sig_str_landed_body", "{} acertados, contra {}", "{} landed vs {}")),
    "delta_roll_sig_str_landed_leg": ("Chutes na perna", "Leg kicks", _rolling("sig_str_landed_leg", "{} acertados, contra {}", "{} landed vs {}")),
    "delta_roll_sig_str_landed_distance": ("Trocação à distância", "Distance striking", _rolling("sig_str_landed_distance", "{} golpes, contra {}", "{} strikes vs {}")),
    "delta_roll_sig_str_landed_clinch": ("Trabalho no clinch", "Clinch work", _rolling("sig_str_landed_clinch", "{} golpes, contra {}", "{} strikes vs {}")),
    "delta_roll_sig_str_landed_ground": ("Ground and pound", "Ground and pound", _rolling("sig_str_landed_ground", "{} golpes, contra {}", "{} strikes vs {}")),
    "delta_opp_elo": ("Nível dos adversários", "Level of opposition", _form("opp_elo", "Rating médio dos últimos adversários: {}, contra {}.", "Average rating of recent opponents: {} vs {}.", 0)),
    "delta_perf_elo": ("Desempenho recente", "Recent performance", _form("perf_elo", "Rating de desempenho nas últimas lutas: {}, contra {}.", "Performance rating in recent fights: {} vs {}.", 0)),
    "delta_ko_loss_2y": ("Nocautes sofridos", "Knockout losses", _form("ko_loss_2y", "Derrotas por nocaute em dois anos: {}, contra {}.", "Knockout losses in two years: {} vs {}.", 0)),
    "delta_fights_2y": ("Atividade", "Activity", _form("fights_2y", "Lutas em dois anos: {}, contra {}.", "Fights in two years: {} vs {}.", 0)),
    "delta_decay_win": ("Fase atual", "Current form", _form("decay_win", "Índice de vitórias que valoriza as lutas recentes: {}%, contra {}%.", "Win index that favors recent fights: {}% vs {}%.", 0, 100)),
    "delta_sig_pm": ("Ritmo de golpes", "Striking pace", _form("sig_pm", "{} golpes significativos por minuto, contra {}.", "{} significant strikes per minute vs {}.")),
    "delta_sig_abs_pm": ("Golpes sofridos", "Strikes absorbed", _form("sig_abs_pm", "Sofre {} golpes por minuto, contra {}.", "Absorbs {} strikes per minute vs {}.")),
    "delta_sig_diff_pm": ("Saldo de golpes", "Strike differential", _form("sig_diff_pm", "Saldo por minuto (acertados menos sofridos): {}, contra {}.", "Per minute (landed minus absorbed): {} vs {}.")),
    "delta_sig_acc": ("Precisão", "Accuracy", _form("sig_acc", "Acerta {}% dos golpes, contra {}%.", "Lands {}% of strikes vs {}%.", 0, 100)),
    "delta_sig_def": ("Defesa em pé", "Striking defense", _form("sig_def", "Evita {}% dos golpes, contra {}%.", "Avoids {}% of strikes vs {}%.", 0, 100)),
    "delta_td_p15": ("Ritmo de quedas", "Takedown pace", _form("td_p15", "{} quedas a cada 15 minutos, contra {}.", "{} takedowns per 15 minutes vs {}.")),
    "delta_td_defense": ("Defesa de quedas", "Takedown defense", _form("td_defense", "Evita {}% das quedas, contra {}%.", "Stops {}% of takedowns vs {}%.", 0, 100)),
    "delta_td_abs_p15": ("Quedas sofridas", "Takedowns conceded", _form("td_abs_p15", "Sofre {} quedas a cada 15 minutos, contra {}.", "Concedes {} takedowns per 15 minutes vs {}.")),
    "delta_ctrl_share": ("Domínio no chão", "Ground control", _form("ctrl_share", "Saldo de controle: {}% do tempo de luta, contra {}%.", "Control differential: {}% of fight time vs {}%.", 0, 100)),
    "delta_kd_diff_p15": ("Saldo de knockdowns", "Knockdown differential", _form("kd_diff_p15", "Saldo a cada 15 minutos: {}, contra {}.", "Per 15 minutes: {} vs {}.")),
}


def translate_factors(key_factors: list, red: dict, blue: dict) -> list:
    """'(Lutador A) Vantagem em delta_elo' -> rotulo e numeros reais em portugues (e em `en`) e quem e favorecido."""
    out, seen = [], set()
    for raw in key_factors:
        favors = "red" if "(Lutador A)" in raw else "blue"
        winner, loser = (red, blue) if favors == "red" else (blue, red)
        label, label_en, detail = FACTORS[raw.rsplit(" ", 1)[-1]]
        texts = detail(winner, loser)
        # Sem o numero dos dois lados nao ha o que explicar; idade aparece uma vez so.
        if texts is None or label in seen:
            continue
        seen.add(label)
        out.append({
            "label": label, "detail": texts[0], "favors": favors,
            "en": {"label": label_en, "detail": texts[1]},
        })
    return out
