# Nutri AI — Backend (Fases 1-5)

API real em FastAPI que substitui os dados mockados do frontend por
autenticação, perfil, progresso, banco de alimentos, análise de refeição
por foto e chatbot — tudo persistido em PostgreSQL, com IA rodando
localmente via **Ollama** (sem chaves de API, sem custo por chamada).

## Stack

- **FastAPI** (async) + **Uvicorn**
- **PostgreSQL 16** via **SQLAlchemy 2.0** (async, `asyncpg`)
- **Alembic** para migrations versionadas
- **Pydantic v2** para validação/serialização
- **JWT** (access + refresh com rotação e revogação) via `python-jose`
- **bcrypt** para hash de password
- **Ollama** (local) para visão computacional (análise de foto) e chat
- Arquitetura em camadas: `api → services → repositories → models`
  (Repository Pattern, services concentram as regras de negócio)
- Testes automatizados com `pytest` + `httpx.AsyncClient`

## Estrutura

```
app/
  core/       configuração (.env) e segurança (hash, JWT)
  db/         engine assíncrono, base declarativa, mixins (timestamps, soft delete)
  models/     entidades SQLAlchemy (User, Profile, RefreshToken, WeightLog,
              MealEntry, WaterLog, Food, MealAnalysis, ChatMessage)
  schemas/    contratos Pydantic v2 (request/response)
  repositories/  acesso a dados, isolado dos services
  services/   regras de negócio (auth, perfil, progresso, IA)
  api/v1/     rotas HTTP + dependências (get_current_user)
alembic/      migrations versionadas
tests/        suite pytest (roda contra um banco Postgres real de teste)
```

## Rodando com Docker (recomendado)

```bash
cp .env.example .env   # ajuste JWT_SECRET_KEY para produção
docker compose up --build
```

Isto sobe Postgres, Redis, **Ollama** e a API. As migrations e o seed do
banco de alimentos rodam automaticamente. Falta só descarregar os modelos
de IA (não vêm na imagem — ficaria gigante):

```bash
docker compose exec ollama ollama pull llama3.2          # chat
docker compose exec ollama ollama pull llama3.2-vision   # análise de foto
```

A API sobe em `http://localhost:8000`:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Health check: `http://localhost:8000/health`

## Rodando localmente sem Docker

Requer PostgreSQL 16 e [Ollama](https://ollama.com/download) instalados
localmente.

```bash
ollama serve &                      # se não estiver já a correr como serviço
ollama pull llama3.2
ollama pull llama3.2-vision

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edita DATABASE_URL para o teu Postgres local, e
# OLLAMA_BASE_URL=http://localhost:11434

alembic upgrade head
python -m app.seed_foods   # popula o banco de alimentos (idempotente)
uvicorn app.main:app --reload --port 8000
```

## Testes

```bash
# cria um banco de teste dedicado (uma vez)
createdb -O nutriai nutriai_test

pytest -v
```

Os testes de IA (`test_chat.py`, `test_meal_analysis.py`) usam mock do
Ollama — não fazem chamadas reais, então passam mesmo sem o Ollama a
correr.

## Endpoints

| Método | Rota                            | Descrição                                          |
|--------|----------------------------------|------------------------------------------------------|
| POST   | `/api/v1/auth/register`          | Cria conta, devolve access+refresh token             |
| POST   | `/api/v1/auth/login`             | Autentica, devolve access+refresh token              |
| POST   | `/api/v1/auth/refresh`           | Rotaciona o refresh token                             |
| POST   | `/api/v1/auth/logout`            | Revoga o refresh token (sessão/dispositivo)           |
| GET    | `/api/v1/auth/me`                | Utilizador autenticado atual                          |
| GET    | `/api/v1/auth/me/has-profile`    | Se já completou o onboarding                          |
| POST   | `/api/v1/profile`                | Cria o perfil (uma vez, no fim do onboarding)         |
| GET    | `/api/v1/profile`                | Perfil + IMC/TMB/calorias/macros/streak reais         |
| PATCH  | `/api/v1/profile`                | Atualização parcial do perfil                         |
| POST   | `/api/v1/weight-logs`            | Regista peso/adesão do dia                            |
| GET    | `/api/v1/weight-logs/weekly`     | Últimos 7 dias (usado no painel)                      |
| GET    | `/api/v1/weight-logs/history`    | Histórico paginado, com filtro por período            |
| POST   | `/api/v1/meals`                  | Regista uma refeição (nome, calorias, macros)         |
| GET    | `/api/v1/meals`                  | Refeições de um dia (padrão: hoje)                    |
| DELETE | `/api/v1/meals/{id}`             | Remove uma refeição                                   |
| POST   | `/api/v1/water-logs`             | Acrescenta ml ao total de hoje                        |
| GET    | `/api/v1/water-logs/today`       | Total de hoje                                         |
| GET    | `/api/v1/dashboard/today`        | Agregado: metas + consumo + peso semanal + streak     |
| GET    | `/api/v1/foods`                  | Busca/lista alimentos (filtro + paginação)            |
| GET    | `/api/v1/foods/categories`       | Categorias distintas existentes                       |
| GET    | `/api/v1/foods/{id}`             | Detalhe de um alimento                                |
| POST   | `/api/v1/meal-analysis`          | Envia foto → análise real por IA de visão (Ollama)    |
| GET    | `/api/v1/meal-analysis`          | Histórico de análises recentes                        |
| POST   | `/api/v1/meal-analysis/{id}/log-meal` | Confirma a análise e regista como refeição de hoje |
| POST   | `/api/v1/chat/stream`            | Envia mensagem → resposta em streaming (texto puro)   |
| GET    | `/api/v1/chat/history`           | Histórico da conversa persistido                      |
| DELETE | `/api/v1/chat/history`           | Limpa o histórico da conversa                          |

## Decisões relevantes

- **Refresh tokens são persistidos** (tabela `refresh_tokens`, com `jti`,
  `revoked`, `expires_at`) — não apenas JWTs stateless. Isso é o que
  permite logout real e revogação por dispositivo, algo que um JWT puro
  não oferece.
- **IMC/TMB/calorias/macros nunca são armazenados** — são sempre
  recalculados a partir do peso/altura/idade/objetivo atuais
  (`Profile.bmi`, `.bmr`, `.daily_calories_goal`, `.macro_targets_g`).
- **`streak_days` deriva sempre de atividade real** (`compute_streak()`,
  testado isoladamente), nunca é uma coluna armazenada.
- **`/dashboard/today` agrega tudo numa chamada só** para a tela inicial.
- **Banco de alimentos com seed idempotente** (`app/seed_foods.py`), 15
  alimentos angolanos com dados nutricionais completos.
- **IA roda localmente via Ollama** (`app/services/vision_service.py` e
  `app/services/chat_ai_service.py`), sem depender de chave de API nem
  enviar dados para terceiros. A análise de foto usa *structured outputs*
  do Ollama (o JSON Schema do Pydantic é passado como `format`, forçando
  a resposta a vir estruturada — sem parsing frágil de texto livre). O
  chat usa `/api/chat` com `stream=True`, lendo a resposta linha a linha.
  Erros do Ollama (serviço em baixo, modelo não descarregado) viram um
  `502`/mensagem clara no chat, nunca um crash silencioso.
- **`ChatService` abre a própria sessão de BD** (`AsyncSessionLocal`,
  não o `Depends(get_db)` da rota) porque uma `StreamingResponse`
  continua a correr depois do handler retornar — uma sessão
  request-scoped já estaria fechada nessa altura.
- **A análise de foto é separada do registo da refeição**: `POST
  /meal-analysis` só analisa e persiste a sugestão; o utilizador confirma
  com `POST /meal-analysis/{id}/log-meal`, que cria uma `MealEntry` de
  verdade (reaproveitando o serviço da Fase 2).
- **Imagens são guardadas em disco** (`UPLOAD_DIR`, montado como volume
  Docker) por auditoria/histórico — o frontend usa o preview local
  (`URL.createObjectURL`) em vez de buscar a imagem de volta.
- **Testes de IA usam mock** (`unittest.mock.patch` no `OllamaVisionService`
  e `OllamaChatService`) — chamadas reais a um modelo local não devem
  rodar em CI (lentas, dependem de hardware disponível).
- **Soft delete** já modelado em `User` (`deleted_at`) para a Fase de
  conformidade/auditoria, mesmo sem endpoint de exclusão ainda.

## Nota sobre os modelos do Ollama

`OLLAMA_CHAT_MODEL` (padrão `llama3.2`) e `OLLAMA_VISION_MODEL` (padrão
`llama3.2-vision`) precisam de ser descarregados antes de usar (`ollama
pull <modelo>`). Sem isso, `/chat/stream` e `/meal-analysis` devolvem
erro claro explicando o que falta. Modelos maiores dão respostas melhores
mas precisam de mais RAM/VRAM — ajusta ao hardware disponível.

## Próximas fases (roadmap combinado)

6. Redis (cache/rate limit), Celery+RabbitMQ, Nginx, CI, deploy
