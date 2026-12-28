"""Correspondencia unica entre o JSON do catalogo e as colunas do banco."""

JSON_TO_MODEL = {
    "id": "id", "ufcStatsId": "ufcstats_id", "name": "name", "nickname": "nickname",
    "category": "category", "record": "record", "records": "records", "country": "country", "flag": "flag",
    "photo": "photo", "birthDate": "birth_date", "lastFightDate": "last_fight_date",
    "heightCm": "height_cm", "reachCm": "reach_cm", "weightKg": "weight_kg", "stance": "stance",
    "elo": "elo", "streak": "streak", "numFights": "num_fights", "winRate": "win_rate",
    "finishRate": "finish_rate", "rolling": "rolling", "stats": "stats", "radar": "radar",
    "lastFights": "last_fights",
}
