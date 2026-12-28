import os

# Os testes usam o catalogo versionado, sem depender do servico de dados.
os.environ.setdefault("CATALOG_SOURCE", "json")
# Porta sem ninguem ouvindo: os testes nao podem depender do que esta rodando na maquina.
os.environ["INFERENCE_URL"] = "http://127.0.0.1:9"
