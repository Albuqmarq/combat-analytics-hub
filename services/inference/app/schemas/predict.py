from typing import Optional

from pydantic import BaseModel, Field

class PredictionFeatures(BaseModel):
    """Todas as chaves sao obrigatorias; null significa que a medida nao existe na fonte."""
    delta_elo: Optional[float] = Field(..., description="Diferenca de pontuacao Elo")
    delta_days_inactive: Optional[float] = Field(..., description="Diferenca de dias de inatividade")
    delta_streak: Optional[float] = Field(..., description="Diferenca de sequencia de vitorias/derrotas")
    delta_win_rate: Optional[float] = Field(..., description="Diferenca de taxa de vitoria nas ultimas 5 lutas")
    delta_finish_rate: Optional[float] = Field(..., description="Diferenca de taxa de finalizacao/nocaute nas ultimas 10 lutas")
    delta_experience: Optional[float] = Field(..., description="Diferenca de quantidade total de lutas")
    delta_height: Optional[float] = Field(..., description="Diferenca de altura em cm")
    delta_reach: Optional[float] = Field(..., description="Diferenca de envergadura em cm")
    delta_age: Optional[float] = Field(..., description="Diferenca de idade")
    r_age_over35: Optional[float] = Field(..., description="Lutador A tem mais de 35 anos (1 ou 0)")
    b_age_over35: Optional[float] = Field(..., description="Lutador B tem mais de 35 anos (1 ou 0)")
    stance_matchup: Optional[float] = Field(..., description="Matchup de base de luta")
    delta_roll_sig_landed: Optional[float] = Field(..., description="Diferenca da media movel de golpes significativos aterrissados")
    delta_roll_sig_atmp: Optional[float] = Field(..., description="Diferenca da media movel de golpes significativos tentados")
    delta_roll_kd: Optional[float] = Field(..., description="Diferenca da media movel de knockdowns")
    delta_roll_td_success: Optional[float] = Field(..., description="Diferenca da media movel de quedas aterrissadas")
    delta_roll_td_atmp: Optional[float] = Field(..., description="Diferenca da media movel de quedas tentadas")
    delta_roll_sub_att: Optional[float] = Field(..., description="Diferenca da media movel de tentativas de submissao")
    delta_roll_ctrl_seconds: Optional[float] = Field(..., description="Diferenca da media movel de tempo de controle em segundos")
    delta_roll_sig_str_landed_head: Optional[float] = Field(..., description="Diferenca da media movel de golpes na cabeca")
    delta_roll_sig_str_landed_body: Optional[float] = Field(..., description="Diferenca da media movel de golpes no corpo")
    delta_roll_sig_str_landed_leg: Optional[float] = Field(..., description="Diferenca da media movel de golpes na perna")
    delta_roll_sig_str_landed_distance: Optional[float] = Field(..., description="Diferenca da media movel de golpes a distancia")
    delta_roll_sig_str_landed_clinch: Optional[float] = Field(..., description="Diferenca da media movel de golpes no clinch")
    delta_roll_sig_str_landed_ground: Optional[float] = Field(..., description="Diferenca da media movel de golpes no chao")
    delta_roll_total_str_landed: Optional[float] = Field(..., description="Diferenca da media movel de golpes totais aterrissados")
    delta_opp_elo: Optional[float] = Field(..., description="Diferenca de Elo medio dos ultimos 5 adversarios")
    delta_perf_elo: Optional[float] = Field(..., description="Diferenca de rating de desempenho nas ultimas 5 lutas")
    delta_ko_loss_2y: Optional[float] = Field(..., description="Diferenca de derrotas por nocaute em 2 anos")
    delta_fights_2y: Optional[float] = Field(..., description="Diferenca de lutas em 2 anos")
    delta_decay_win: Optional[float] = Field(..., description="Diferenca de aproveitamento com peso maior nas lutas recentes")
    delta_sig_pm: Optional[float] = Field(..., description="Diferenca de golpes significativos por minuto")
    delta_sig_abs_pm: Optional[float] = Field(..., description="Diferenca de golpes significativos sofridos por minuto")
    delta_sig_diff_pm: Optional[float] = Field(..., description="Diferenca de saldo de golpes por minuto")
    delta_sig_acc: Optional[float] = Field(..., description="Diferenca de precisao dos golpes")
    delta_sig_def: Optional[float] = Field(..., description="Diferenca de defesa de golpes")
    delta_td_p15: Optional[float] = Field(..., description="Diferenca de quedas por 15 minutos")
    delta_td_defense: Optional[float] = Field(..., description="Diferenca de defesa de quedas")
    delta_td_abs_p15: Optional[float] = Field(..., description="Diferenca de quedas sofridas por 15 minutos")
    delta_ctrl_share: Optional[float] = Field(..., description="Diferenca de saldo de controle sobre o tempo de luta")
    delta_kd_diff_p15: Optional[float] = Field(..., description="Diferenca de saldo de knockdowns por 15 minutos")

class PredictRequest(BaseModel):
    features: PredictionFeatures

class PredictResponse(BaseModel):
    fighter_a_win_probability: float
    fighter_b_win_probability: float
    key_factors: list[str] = Field(
        default_factory=list,
        description="Fatores que mais influenciaram a predicao (Explainable AI via SHAP)",
    )