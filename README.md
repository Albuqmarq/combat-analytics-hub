# Combat Analytics Hub

Plataforma de análise estatística e previsão de resultados de lutas do UFC via Machine Learning.

**Veja no ar: [combat-analytics-hub.vercel.app](https://combat-analytics-hub.vercel.app)** (inglês e português)

O modelo acertou 62,8% de 1.717 lutas que nunca tinha visto. Escolher sempre o maior Elo acerta 54%.

## Arquitetura

Microserviços independentes orquestrados via Docker Compose:

| Serviço     | Porta | Papel |
|-------------|-------|-------|
| `frontend`  | 3000  | Next.js (BFF) - a "Arena de Simulação" e o catálogo de atletas |
| `gateway`   | 8000  | API Gateway - CORS, rate limiting, logs estruturados e proxy resiliente |
| `inference` | 8001  | Inferência em tempo real (XGBoost + SHAP), protegida por chave interna |
| `mlops`     | 8002  | Pipeline de feature engineering, treino e explicabilidade |
| `data`      | 8003  | **Django + DRF** - dono do catálogo no PostgreSQL, com **Admin** para curar os dados |
| `db`        | 5432  | PostgreSQL (persistência do catálogo) |

O `gateway` carrega o catálogo do serviço `data` na subida (com fallback para um JSON local).
A interface de administração dos dados fica em **http://localhost:8003/admin** (usuário `admin`, senha definida por você no `.env`).

## Como executar

Pré-requisitos: Docker + Docker Compose.

```bash
cp .env.example .env   # preencha as chaves e senhas em branco: sem elas o projeto não sobe
docker compose up --build
```

Depois abra **http://localhost:3000**. Para derrubar: `Ctrl+C` e `docker compose down`.

O treino publica o modelo em `services/inference/app/model`, de onde a inferência o carrega.

## Publicar na Vercel

O [vercel.json](vercel.json) sobe `frontend`, `gateway` e `inference` num projeto só. Apenas o site fica público.
O Django, o banco e o MLOps não vão: o gateway lê o catálogo versionado em `services/gateway/app/data`.

1. Em [vercel.com/new](https://vercel.com/new), importe este repositório e mantenha a raiz (`./`) como pasta do projeto.
2. Crie a variável `INTERNAL_API_KEY` com uma chave forte.
3. Publique. A partir daí, cada merge na `main` atualiza o site.

## Dados

Só entra dado com fonte. O que a fonte não tem aparece como "Sem dado" no site e como ausente no modelo;
nenhum valor padrão é colocado no lugar.

| O quê | Fonte | Como é ligado |
|-------|-------|---------------|
| Lutas, golpes, medidas, cartel | UFC Stats, via [Greco1899/scrape_ufc_stats](https://github.com/Greco1899/scrape_ufc_stats) | mesmo ID de luta e de atleta |
| Medidas que faltam no UFC Stats | perfil público da ESPN, copiado uma vez, com link em [profiles_extra.json](services/mlops/data/enrichment/profiles_extra.json) | nome **e** data de nascimento iguais |
| País | [Wikidata](https://www.wikidata.org) | nome (ou ID do UFC) **e** data de nascimento iguais |
| Fotos | [Wikimedia Commons](https://commons.wikimedia.org), só licenças livres | idem; autor e licença aparecem no site |

O cartel considera as lutas presentes na base (UFC, PRIDE, Strikeforce, WEC...), não a carreira
inteira. O rating Elo é calculado por este projeto a partir dessas lutas.

**Créditos e licenças:** as lutas vêm dos CSVs de
[Greco1899/scrape_ufc_stats](https://github.com/Greco1899/scrape_ufc_stats), publicados sob
[GPL-3.0](https://github.com/Greco1899/scrape_ufc_stats/blob/main/LICENSE). Este projeto converte essas
tabelas para `services/mlops/data/raw/master.csv` e calcula as estatísticas derivadas. As fotos seguem a
licença de cada autor e foram redimensionadas e convertidas para WebP. Projeto de estudo, sem vínculo com o UFC.

**Atualização automática:** o workflow [Atualizar dados](.github/workflows/update-data.yml) roda toda
segunda-feira, busca as lutas novas, retreina e abre um PR com as métricas para conferência.
Se passarem mais de 50 dias sem luta nova, ele falha de propósito, e o GitHub avisa por e-mail.
Para rodar à mão:

```bash
cd services/mlops
python -m app.pipeline.ufcstats_source           # acrescenta as lutas novas ao master.csv
python -m app.pipeline.wikidata_source --photos  # países e fotos
python -m app.pipeline.feature_engineering       # features + split temporal
python -m app.pipeline.train_model               # treino, métricas e SHAP
python -m app.pipeline.build_catalog             # catálogo do site
```

Correções feitas no Admin do Django são preservadas nas atualizações.

## O modelo de IA

- **Alvo:** probabilidade de vitória de cada lutador em um confronto.
- **Features (41):** diferenças entre os dois atletas em Elo, idade, medidas, sequência, resultados
  recentes (lutas antigas pesam menos), nível dos adversários, nocautes sofridos, ritmo e defesa por
  minuto, e médias das últimas cinco lutas.
- **Validação cruzada temporal:** cada ano, de 2016 a 2023, é previsto por um modelo treinado só com
  os anos anteriores. As features e os parâmetros foram escolhidos por ela.
- **Teste final:** lutas de 2024 em diante, fora do treino e dessas escolhas. As métricas atuais
  ficam em [metrics.json](services/mlops/models/metrics.json). O modelo publicado é reajustado com
  todas as lutas depois da avaliação.
- **Simetria:** cada luta é prevista nas duas ordens e o resultado é a média, então trocar os
  atletas de lado não muda o favorito.
- **Explicabilidade:** SHAP aponta os fatores que mais pesaram em cada previsão.

## Segurança

- Comunicação interna entre serviços autenticada por `INTERNAL_API_KEY`.
- Rota de treino (`/api/v1/admin/train`) protegida por `ADMIN_API_KEY` (fail-closed).
- Segredos ficam em `.env` (nunca versionado); veja `.env.example`.
