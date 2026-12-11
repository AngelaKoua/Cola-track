# Colatrack (CTrack) — Industrial Monitoring and Predictive Maintenance

> Full-stack web platform that monitors a Coca-Cola bottling line, **predicts machine failures
> 24 hours ahead** and helps maintenance teams decide what to do, and when.

<!-- TODO: replace URL_VERCEL with the real address of the site -->
**🔗 Live demo: URL_VERCEL** — click **“Voir la démo”** (“View demo”) on the login page:
instant access, no account needed, read-only.

| | |
| --- | --- |
| **Context** | Project carried out in collaboration with **Coca-Cola Morocco**, designed and developed end to end |
| **Domain** | Industry 4.0, IoT, predictive maintenance, Business Intelligence |
| **Stack** | Next.js 16 · React 19 · TypeScript · FastAPI · PostgreSQL · scikit-learn · XGBoost · Gemini |
| **Deployment** | Vercel (frontend) · Render (API) · Neon (serverless PostgreSQL) |
| **Language** | User interface and reports in French, code and documentation in English |

---

## Table of contents

- [Colatrack (CTrack) — Industrial Monitoring and Predictive Maintenance](#colatrack-ctrack--industrial-monitoring-and-predictive-maintenance)
  - [Table of contents](#table-of-contents)
  - [1. The problem](#1-the-problem)
  - [2. What the application does](#2-what-the-application-does)
  - [3. What I built](#3-what-i-built)
    - [3.1 Data — simulating a realistic plant](#31-data--simulating-a-realistic-plant)
    - [3.2 Machine learning — 4 model families, one per business question](#32-machine-learning--4-model-families-one-per-business-question)
    - [3.3 Decision-support engine — from prediction to action](#33-decision-support-engine--from-prediction-to-action)
    - [3.4 Backend — a complete REST API](#34-backend--a-complete-rest-api)
    - [3.5 Data warehouse and BI](#35-data-warehouse-and-bi)
    - [3.6 Frontend — a business-oriented interface](#36-frontend--a-business-oriented-interface)
    - [3.7 Production, security and quality](#37-production-security-and-quality)
  - [4. Model results](#4-model-results)
  - [5. Architecture](#5-architecture)
  - [6. Technical challenges](#6-technical-challenges)
  - [7. Tech stack](#7-tech-stack)
  - [8. Running locally](#8-running-locally)
  - [9. Repository layout](#9-repository-layout)
  - [10. Limitations and next steps](#10-limitations-and-next-steps)

---

## 1. The problem

On a bottling line, two machines are critical:

- the **reverse osmosis unit** (*osmoseur*), which purifies the water (membrane pressure, conductivity, pH, flow rates…);
- the **filling machine** (*remplisseuse*), which fills the bottles (volume, carbonation, temperature, vibrations, efficiency…).

An unexpected breakdown stops the whole production. Measurements exist, but they are scattered
and say nothing about **what is going to happen**. Colatrack's goal is to move from **reactive**
maintenance (repair after the failure) to **predictive** maintenance (act before it).

## 2. What the application does

| Module | What the user sees |
| --- | --- |
| **Dashboard** | Production KPIs (overall efficiency, recovery rate, output, downtime, water quality), trend charts, alert banner |
| **AI predictions** | Health index of each machine, 24-hour failure probability, quality risk, estimated remaining useful life (RUL), probable root cause, prioritised recommendations, variables driving the prediction |
| **IoT monitoring** | Latest sensor readings and device connection status |
| **Data entry** | Validated forms to record measurements for both machines |
| **Incidents** | Creation, assignment to a technician, deadline, resolution, filters and indicators |
| **Technicians** *(manager)* | List, detailed profile, activity statistics, account creation with welcome e-mail |
| **Real-time notifications** | WebSocket-powered bell: new incident assigned, overdue deadline… |
| **ColaAssist** | Conversational assistant (Google Gemini) aware of the current page and the indicators shown |
| **Roles** | *Technician* and *Manager*, plus a **read-only demo mode** for visitors |

## 3. What I built

### 3.1 Data — simulating a realistic plant

I wrote a **time-series generator** ([data-science/generate_dataset.py](data-science/generate_dataset.py))
that simulates 6 months of operation of the two machines:

- **105,408 measurements** (one every 5 minutes, 2 machines) and **43 incidents**;
- sensor noise, **progressive equipment wear**, day/night and seasonal cycles;
- **physical correlations** between sensors (e.g. pressure ↔ conductivity);
- **pre-incident drift** 24 to 72 hours before each failure, then recovery after maintenance.

I then carried out a full **exploratory data analysis** (distributions, correlations, pre-incident
patterns) and produced a PDF report (in French): [docs/Rapport_Phase1_EDA_Colatrack.pdf](docs/Rapport_Phase1_EDA_Colatrack.pdf).

### 3.2 Machine learning — 4 model families, one per business question

| Question | Model | Why this choice |
| --- | --- | --- |
| *Is the machine behaving abnormally?* | Isolation Forest | Unsupervised: spots unusual behaviour without labelled examples |
| *Will it fail within 24 hours?* | XGBoost | Strong on imbalanced tabular data |
| *What is its health (0–100)?* | Gradient Boosting Regressor | Robust non-linear regression |
| *Is product quality at risk?* | Random Forest / Logistic Regression | Compares a complex model with an interpretable baseline |

**Feature engineering** ([docs/rapport_feature_engineering.md](docs/rapport_feature_engineering.md), in French)
turns instantaneous measurements into temporal signals: derivatives (rate of degradation),
1-hour rolling means, and **one model per machine** (a pressure and a filling speed have nothing
in common).

### 3.3 Decision-support engine — from prediction to action

A probability alone does not help a technician. On top of the models, I built a
**5-layer analysis engine** ([backend/app/services/ai/](backend/app/services/ai/)):

| Layer | Question | Method |
| --- | --- | --- |
| 1. Situation | What is happening now? | Aggregation of the model outputs |
| 2. Anomalies | Which sensors are drifting? | Per-parameter z-score + drift detection |
| 3. Diagnosis | Why? | Business rules per failure pattern, with a confidence score |
| 4. Prognosis | What will happen? | Trend projection, remaining useful life estimate |
| 5. Decision | What should we do? | Recommendations with priority, deadline, justification and impact |
| Cross-cutting | Why does the model say so? | Feature importance (explainability) |

A background **inference job** runs every 30 minutes and stores the predictions, so the
interface stays fast.

### 3.4 Backend — a complete REST API

**FastAPI** API ([backend/](backend/)): 60 routes, Pydantic validation, SQLAlchemy ORM,
layered architecture *routers → services → models*, auto-generated Swagger documentation.

- **JWT authentication** and role-based access control (some routes restricted to managers);
- **Real-time notifications** over WebSocket, plus a job that detects overdue incidents;
- **Welcome e-mail** (SMTP) when a technician account is created;
- **Chatbot** connected to the Gemini API, with the page context sent with every question.

### 3.5 Data warehouse and BI

To separate analytical queries from operational data, I designed a
**star schema** in PostgreSQL ([backend/datawarehouse/dw_schema.sql](backend/datawarehouse/dw_schema.sql)):

- dimensions: `dim_time` (hourly grain), `dim_technician`;
- facts: `fact_osmoseur_hourly`, `fact_remplisseuse_hourly`, `fact_incident`.

An idempotent **ETL** loads it, and a dedicated API layer ([backend/analytics/](backend/analytics/))
serves KPIs, time series (hour / day / month), technician rankings and correlations
(SQL `CORR` function).

### 3.6 Frontend — a business-oriented interface

**Next.js 16 / React 19 / TypeScript** application ([frontend/](frontend/)): 8 screens, Recharts
charts, reusable components, global state (authentication, data), centralised and typed API layer.

### 3.7 Production, security and quality

- **Deployment**: frontend on Vercel, API on Render, database on **Neon** (serverless PostgreSQL).
  Full migration from a local PostgreSQL instance.
- **Security**: the server refuses to start in production with a weak JWT key, no password in
  the code, sensitive routes protected by role, restricted CORS, **read-only demo mode** enforced
  server-side (not just hidden in the UI).
- **Automated tests** (pytest, 27 tests): access control, demo mode, startup security guard,
  ETL time keys. They run **without any database**.
- **Organised, documented code**: one README per part, admin scripts labelled by risk level.

## 4. Model results

Evaluated on a test set of **10,541 measurements** unseen during training
(details: [data-science/outputs/reports/ml_metrics.json](data-science/outputs/reports/ml_metrics.json)).

| Model | Machine | Result |
| --- | --- | --- |
| 24-hour failure (XGBoost) | Osmosis unit | ROC-AUC **0.995** · failure recall **98%** · precision 75% |
| 24-hour failure (XGBoost) | Filling machine | ROC-AUC **0.989** · failure recall **95%** · precision 73% |
| Health index (GBR) | Osmosis / Filling | Mean absolute error (MAE) of **1.0** / **1.3** points |
| Quality risk (Random Forest) | Filling machine | Accuracy 83% · ROC-AUC 0.81 |

**Business reading:** the failure model favours **recall**. It misses very few real failures at
the cost of a few false alarms, which is the right trade-off when a breakdown costs far more than
an inspection.

> ⚠️ These scores come from **simulated data**, where pre-failure signals are cleaner than in a
> real plant. They validate the whole pipeline, not field performance.

## 5. Architecture

```mermaid
flowchart LR
    U[Browser] -->|HTTPS| F[Next.js frontend<br/>Vercel]
    F -->|REST + JWT| B[FastAPI API<br/>Render]
    F <-->|WebSocket| B
    B --> DB[(PostgreSQL Neon)]
    B --> ML[ML models<br/>.joblib]
    B --> G[Gemini API]
    J[Background jobs<br/>every 30 min] --> B
    subgraph DB_detail [PostgreSQL]
      OP[Operational tables<br/>measurements, incidents, users]
      DW[dw schema<br/>star]
      OP -->|ETL| DW
    end
    DS[data-science/<br/>generation + training] -->|writes| ML
```

## 6. Technical challenges

| Problem | Solution |
| --- | --- |
| The row-by-row ETL took several minutes against the remote database and kept being interrupted | Rewritten with **set-based queries** (`INSERT … SELECT`, `generate_series`, `ON CONFLICT`): **~25 s** |
| Wrong time keys in the warehouse (PostgreSQL `HH` is a 12-hour format) | Switched to `HH24` in UTC, covered by an automated test |
| Free serverless database (Neon) with a limited compute quota | Background jobs spaced to 30 min so the database can scale to zero |
| Pushing WebSocket notifications from synchronous routes | Shared event loop and `run_coroutine_threadsafe` |
| Trained models unreadable after a scikit-learn upgrade | **Pinned** dependency versions (`scikit-learn==1.6.1`) |
| Showing the project without exposing the production database | **Demo mode**: signed token carrying a “demo” claim, every write rejected by a middleware |

## 7. Tech stack

| Area | Technologies |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Recharts, Framer Motion |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic 2, JWT (python-jose, bcrypt), WebSockets, slowapi |
| Data | PostgreSQL (Neon), star schema, SQL ETL |
| Data science | pandas, NumPy, scikit-learn, XGBoost, imbalanced-learn, Matplotlib / Seaborn |
| Generative AI | Google Gemini (REST API) |
| Quality | pytest, ESLint, strict TypeScript |
| Deployment | Vercel, Render, Neon, Git / GitHub |

## 8. Running locally

Requirements: Node.js ≥ 22, Python 3.12, PostgreSQL (local or Neon).

```bash
# 1. Backend
cd backend
python -m venv .venv
.venv\Scripts\activate              # Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy env.example .env               # then fill in DATABASE_URL and SECRET_KEY

# 2. Frontend
cd ../frontend
npm install

# 3. Start both servers (from frontend/)
npm run dev
```

- Application: <http://localhost:3000>
- Interactive API documentation: <http://localhost:8000/docs>

Database setup (accounts, demo data, warehouse): see
[backend/README.md](backend/README.md#installation).

## 9. Repository layout

```text
Cola-track/
├── frontend/        → Next.js web application              (see frontend/README.md)
├── backend/         → FastAPI API, AI engine, ETL, BI         (see backend/README.md)
├── data-science/    → Data generation, EDA, model training   (see data-science/README.md)
└── docs/            → Reports (in French): exploratory analysis (PDF), feature engineering
```

## 10. Limitations and next steps

- **Simulated data**: next step, validate the models on real sensor data.
- **Energy page**: mock-up with static data, to be connected to real meters.
- **Schema migrations**: Alembic is configured but tables are still created at startup in
  development; generate versioned migrations.
- **Retraining**: automate model retraining and monitor data drift (MLOps).
- **Tests**: extend coverage to business services and add end-to-end frontend tests.
