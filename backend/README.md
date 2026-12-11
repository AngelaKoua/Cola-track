# Colatrack — Backend (FastAPI API)

REST and real-time API for Colatrack: measurements for the two machines (reverse osmosis unit
*osmoseur*, filling machine *remplisseuse*), incidents, technicians, notifications, ML
predictions, decision-support engine, Gemini chatbot and Business Intelligence on a data warehouse.

**Stack:** Python 3.12 · FastAPI · SQLAlchemy 2 · Pydantic 2 · PostgreSQL · scikit-learn · XGBoost · JWT · WebSockets

> Domain names (machines, measurements) are kept in French in the code and database, as in the
> plant (e.g. `taux_recuperation` = recovery rate, `rendement` = efficiency).

---

## Table of contents

- [Architecture](#architecture)
- [Features and routes](#features-and-routes)
- [AI engine](#ai-engine)
- [Data warehouse and BI](#data-warehouse-and-bi)
- [Security](#security)
- [Installation](#installation)
- [Configuration](#configuration)
- [Tests](#tests)
- [Deployment](#deployment)
- [Folder structure](#folder-structure)

---

## Architecture

The code follows a layered architecture: a route never talks to the database directly, it goes
through a service.

```text
HTTP request
   │
   ▼
routers/        → validates input (Pydantic schemas/), checks permissions, calls a service
   │
   ▼
services/       → business logic (calculations, rules, AI, notifications, e-mails)
   │
   ▼
models/ + repositories/  → data access through SQLAlchemy
   │
   ▼
PostgreSQL  (operational tables · iot schema · dw schema)
```

Two **background tasks** start with the application ([app/jobs/](app/jobs/)):

| Task | Role | Frequency |
| --- | --- | --- |
| `inference_scheduler` | Runs the ML models on each machine and stores the predictions | 30 min (`INFERENCE_INTERVAL_SECONDS`) |
| `deadline_scheduler` | Detects overdue incidents and notifies the assignees | 30 min (`DEADLINE_CHECK_INTERVAL_SECONDS`) |

## Features and routes

Full interactive documentation is generated automatically: **<http://localhost:8000/docs>**
(Swagger) and **/redoc**.

| Area | Prefix | Main operations |
| --- | --- | --- |
| Authentication | `/token`, `/token/demo`, `/api/users` | JWT login, demo login, user list*, password change* |
| Osmosis unit | `/api/osmoseur` | Paginated and sorted CRUD, latest measurement, statistics |
| Filling machine | `/api/remplisseuse` | Paginated and sorted CRUD, latest measurement, statistics |
| IoT | `/api/iot/osmoseur` | Sensor reading ingestion, latest reading, history, device status |
| Incidents | `/api/incidents` | CRUD, resolution, KPIs |
| Notifications | `/api/notifications` + WebSocket `/ws/notifications/{user_id}` | List, unread count, mark as read, real-time push |
| Technicians | `/api/technicians` | CRUD, status, statistics, welcome e-mail — **managers only** |
| ML predictions | `/api/ml` | Latest predictions, remaining useful life (RUL) |
| Advanced analysis | `/api/ml/advanced/{machine_id}` | Timeline, comparison with normal operation, trends, forecast, diagnosis, recommendations, explainability |
| Chatbot | `/api/ai/chat` | Contextual answer from ColaAssist (Gemini) |
| BI | `/analytics` | Global KPIs, time series, technician ranking, correlations |
| Administration | `/admin` | Runs the data warehouse ETL — **managers only** |

\* requires being logged in.

## AI engine

The trained models (`app/ml_models/*.joblib`) are produced by
[data-science/train_models.py](../data-science/train_models.py) and loaded by
[app/services/ml_service.py](app/services/ml_service.py):

| Model | Output |
| --- | --- |
| Isolation Forest (per machine) | Anomaly score |
| XGBoost (per machine) | Probability of failure within 24 hours |
| Gradient Boosting Regressor (per machine) | Health index |
| Random Forest / Logistic Regression | Quality risk (filling machine) |

Features (derivatives, rolling means) are computed on the fly by
[app/services/feature_service.py](app/services/feature_service.py), with a time-limited
in-memory cache to avoid repeating identical queries.

On top of the models, [app/services/ai/](app/services/ai/) organises the analysis in **5 layers**:

| Layer | File | Answers |
| --- | --- | --- |
| 1. Situation | `situation_engine.py` | What is happening now? |
| 2. Anomalies | `anomaly_engine.py` | Which parameters are drifting? (z-score, drift detection) |
| 3. Diagnosis | `diagnostic_engine.py` | What is the probable cause? (failure patterns + confidence) |
| 4. Prognosis | `prognostic_engine.py` | How will it evolve, what is the remaining useful life? |
| 5. Decision | `decision_engine.py` | What to do, with which priority and deadline? |
| Cross-cutting | `explainability.py` | Which variables weigh in the prediction? |

The chatbot ([app/services/ai/chat_service.py](app/services/ai/chat_service.py)) calls the Gemini
API with the conversation history, the current page and the indicators on screen, and relies on a
domain guide ([colatrack_guide.txt](app/services/ai/colatrack_guide.txt)).

## Data warehouse and BI

- **Star schema** (`dw`): [datawarehouse/dw_schema.sql](datawarehouse/dw_schema.sql)
  - dimensions `dim_time` (hourly, key `YYYYMMDDHH24` in UTC) and `dim_technician`;
  - facts `fact_osmoseur_hourly`, `fact_remplisseuse_hourly`, `fact_incident`.
- **ETL**: [datawarehouse/etl_dw.py](datawarehouse/etl_dw.py). Set-based queries, can be
  re-run without creating duplicates, about 25 s on Neon.
- **BI API**: [analytics/](analytics/README.md). Native SQL queries on the `dw` schema only.

## Security

- Signed **JWT** (HS256) with configurable lifetime, passwords hashed with **bcrypt**.
- **Roles**: `technician` and `manager`. Technician-management and administration routes require `manager`.
- **Startup guard**: in production (`DEBUG=False`), the API refuses to start if `SECRET_KEY` is
  shorter than 32 characters or still the example value.
- **Demo mode** (`POST /token/demo`): a `demo` account is created automatically with a random
  password that is never shared. Its token carries a `demo` claim, and a middleware rejects (403)
  every write request made with it, whatever the client.
- **CORS** limited to the origins listed in `CORS_ORIGINS`.
- Every input validated by Pydantic, parameterised queries through SQLAlchemy.
- No secret in the code: everything goes through `.env` (not versioned).

## Installation

Requirements: **Python 3.12** and a PostgreSQL database (local or [Neon](https://neon.tech)).

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate                  # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy env.example .env                   # Linux/Mac: cp env.example .env
```

On Windows, [setup.ps1](setup.ps1) automates these steps.

Fill in at least `DATABASE_URL` and `SECRET_KEY` in `.env`, then initialise the database:

```bash
# 1. Operational tables: created automatically on first start when DEBUG=True
uvicorn app.main:app --reload

# 2. technician and manager accounts (passwords printed only once)
python -m scripts.seed.seed_users

# 3. Demo data (⚠️ deletes existing measurements)
python -m scripts.seed.seed_realistic_data_2026

# 4. Data warehouse: create the schema, then run the ETL
psql "$DATABASE_URL" -f datawarehouse/dw_schema.sql
python -m scripts.etl.run_etl
```

All available scripts and their risk level are described in [scripts/README.md](scripts/README.md).
Read it before running any of them against the production database.

The API is then available at <http://localhost:8000>. From `frontend/`, `npm run dev` starts the
backend and the frontend together.

## Configuration

Variables read from `.env` ([app/config.py](app/config.py), template: [env.example](env.example)):

| Variable | Role | Default |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL connection | local database |
| `SECRET_KEY` | JWT signing key (≥ 32 characters in production) | example value |
| `DEBUG` | Development mode (table creation, detailed errors) | `True` |
| `CORS_ORIGINS` | Allowed origins, comma-separated | `http://localhost:3000,…` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `30` |
| `DEMO_ENABLED` | Enables the “Voir la démo” (view demo) button | `True` |
| `INFERENCE_INTERVAL_SECONDS` | ML inference job frequency | `1800` |
| `DEADLINE_CHECK_INTERVAL_SECONDS` | Deadline check frequency | `1800` |
| `GEMINI_API_KEY` | Gemini API key (chatbot) | empty |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` | Sending welcome e-mails | empty |
| `PLATFORM_URL` | Site URL included in e-mails | `http://localhost:3000` |
| `SQL_ECHO` | Logs every SQL statement (debugging) | `False` |
| `RATE_LIMIT_PER_MINUTE` | Per-IP request limit on the root route | `60` |

## Tests

```bash
python -m pytest
```

27 tests ([tests/](tests/)) that **never touch a database**: `conftest.py` points `DATABASE_URL`
at an unreachable address. They cover:

- rejection of protected routes without a token or with a forged token;
- the manager role check;
- demo mode (every write refused, CORS headers kept, can be disabled);
- the `SECRET_KEY` startup guard;
- the format of the ETL time keys.

Manual checks against a running API live in [scripts/checks/](scripts/checks/).

## Deployment

Deployed on **Render** (Python web service), with the database on **Neon**:

| Render setting | Value |
| --- | --- |
| Root directory | `backend` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Variables | `DATABASE_URL`, `SECRET_KEY`, `DEBUG=False`, `CORS_ORIGINS=<Vercel URL>`, `GEMINI_API_KEY` |

The Python version is set by [.python-version](.python-version). `scikit-learn` and `xgboost`
versions are pinned in `requirements.txt`, because the `.joblib` models must be loaded with the
version that created them.

Render's free tier puts the service to sleep after 15 minutes of inactivity: the next request
takes about a minute.

## Folder structure

```text
backend/
├── app/
│   ├── main.py              # Entry point: routes, middlewares (CORS, demo mode), jobs, WebSocket
│   ├── config.py            # Settings read from .env
│   ├── database.py          # SQLAlchemy engine and sessions
│   ├── models/              # Tables (SQLAlchemy)
│   ├── schemas/             # Input/output validation (Pydantic)
│   ├── routers/             # API routes
│   ├── services/            # Business logic
│   │   └── ai/              # 5-layer AI engine + Gemini chatbot
│   ├── repositories/        # Telemetry data access
│   ├── jobs/                # Background tasks (ML inference, deadlines)
│   └── ml_models/           # Trained models (.joblib)
├── analytics/               # BI API on the data warehouse
├── datawarehouse/           # Star schema + ETL
├── alembic/                 # Migration configuration
├── scripts/                 # Admin scripts (see scripts/README.md)
│   ├── seed/  db/  etl/  checks/  debug/
├── tests/                   # Automated tests (pytest)
├── env.example              # Configuration template
├── requirements.txt         # Python dependencies
└── setup.ps1                # Automated setup (Windows)
```
