# Colatrack — Backend (API FastAPI)

API REST et temps réel de Colatrack : gestion des mesures des deux machines (osmoseur,
remplisseuse), incidents, techniciens, notifications, prédictions ML, moteur d'aide à la
décision, chatbot Gemini et Business Intelligence sur un data warehouse.

**Stack :** Python 3.12 · FastAPI · SQLAlchemy 2 · Pydantic 2 · PostgreSQL · scikit-learn · XGBoost · JWT · WebSockets

---

## Sommaire

- [Architecture](#architecture)
- [Fonctionnalités et routes](#fonctionnalités-et-routes)
- [Moteur IA](#moteur-ia)
- [Data warehouse et BI](#data-warehouse-et-bi)
- [Sécurité](#sécurité)
- [Installation](#installation)
- [Configuration](#configuration)
- [Tests](#tests)
- [Déploiement](#déploiement)
- [Structure du dossier](#structure-du-dossier)

---

## Architecture

Le code suit une architecture en couches : une route ne parle jamais directement à la base,
elle passe par un service.

```text
Requête HTTP
   │
   ▼
routers/        → valide l'entrée (schemas/ Pydantic), vérifie les droits, appelle un service
   │
   ▼
services/       → logique métier (calculs, règles, IA, notifications, e-mails)
   │
   ▼
models/ + repositories/  → accès aux données via SQLAlchemy
   │
   ▼
PostgreSQL  (tables opérationnelles · schéma iot · schéma dw)
```

En parallèle, deux **tâches de fond** démarrent avec l'application ([app/jobs/](app/jobs/)) :

| Tâche | Rôle | Fréquence |
| --- | --- | --- |
| `inference_scheduler` | Lance les modèles ML sur chaque machine et enregistre les prédictions | 30 min (`INFERENCE_INTERVAL_SECONDS`) |
| `deadline_scheduler` | Détecte les incidents en retard et notifie les responsables | 30 min (`DEADLINE_CHECK_INTERVAL_SECONDS`) |

## Fonctionnalités et routes

La documentation interactive complète est générée automatiquement : **<http://localhost:8000/docs>**
(Swagger) et **/redoc**.

| Domaine | Préfixe | Principales opérations |
| --- | --- | --- |
| Authentification | `/token`, `/token/demo`, `/api/users` | Connexion JWT, connexion démo, liste des utilisateurs*, changement de mot de passe* |
| Osmoseur | `/api/osmoseur` | CRUD paginé et trié, dernière mesure, statistiques |
| Remplisseuse | `/api/remplisseuse` | CRUD paginé et trié, dernière mesure, statistiques |
| IoT | `/api/iot/osmoseur` | Ingestion de lectures capteurs, dernière lecture, historique, état de l'équipement |
| Incidents | `/api/incidents` | CRUD, résolution, KPI |
| Notifications | `/api/notifications` + WebSocket `/ws/notifications/{user_id}` | Liste, compteur non lus, marquer comme lu, push temps réel |
| Techniciens | `/api/technicians` | CRUD, statut, statistiques, e-mail de bienvenue — **réservé aux managers** |
| Prédictions ML | `/api/ml` | Dernières prédictions, durée de vie restante (RUL) |
| Analyse avancée | `/api/ml/advanced/{machine_id}` | Timeline, comparaison au fonctionnement normal, tendances, prévision, diagnostic, recommandations, explicabilité |
| Chatbot | `/api/ai/chat` | Réponse contextuelle de ColaAssist (Gemini) |
| BI | `/analytics` | KPI globaux, séries temporelles, classement des techniciens, corrélations |
| Administration | `/admin` | Lancement de l'ETL du data warehouse — **réservé aux managers** |

\* nécessite d'être connecté.

## Moteur IA

Les modèles entraînés (`app/ml_models/*.joblib`) sont produits par
[data-science/train_models.py](../data-science/train_models.py) et chargés par
[app/services/ml_service.py](app/services/ml_service.py) :

| Modèle | Sortie |
| --- | --- |
| Isolation Forest (par machine) | Score d'anomalie |
| XGBoost (par machine) | Probabilité de panne dans les 24 h |
| Gradient Boosting Regressor (par machine) | Indice de santé |
| Random Forest / Régression logistique | Risque qualité (remplisseuse) |

Les caractéristiques (dérivées, moyennes glissantes) sont calculées à la volée par
[app/services/feature_service.py](app/services/feature_service.py), avec un cache mémoire
à durée limitée pour éviter de relancer les mêmes requêtes.

Au-dessus des modèles, [app/services/ai/](app/services/ai/) organise l'analyse en **5 couches** :

| Couche | Fichier | Répond à |
| --- | --- | --- |
| 1. Situation | `situation_engine.py` | Que se passe-t-il maintenant ? |
| 2. Anomalies | `anomaly_engine.py` | Quels paramètres dérivent ? (z-score, détection de dérive) |
| 3. Diagnostic | `diagnostic_engine.py` | Quelle est la cause probable ? (motifs de panne + confiance) |
| 4. Pronostic | `prognostic_engine.py` | Quelle évolution, quelle durée de vie restante ? |
| 5. Décision | `decision_engine.py` | Quoi faire, avec quelle priorité et quel délai ? |
| Transverse | `explainability.py` | Quelles variables pèsent dans la prédiction ? |

Le chatbot ([app/services/ai/chat_service.py](app/services/ai/chat_service.py)) appelle l'API
Gemini avec l'historique de la conversation, la page consultée et les indicateurs affichés, et
s'appuie sur un guide métier ([colatrack_guide.txt](app/services/ai/colatrack_guide.txt)).

## Data warehouse et BI

- **Schéma en étoile** (`dw`) : [datawarehouse/dw_schema.sql](datawarehouse/dw_schema.sql)
  - dimensions `dim_time` (heure, clé `YYYYMMDDHH24` en UTC) et `dim_technician` ;
  - faits `fact_osmoseur_hourly`, `fact_remplisseuse_hourly`, `fact_incident`.
- **ETL** : [datawarehouse/etl_dw.py](datawarehouse/etl_dw.py). Requêtes ensemblistes,
  relançable sans créer de doublons, environ 25 s sur Neon.
- **API BI** : [analytics/](analytics/README.md). Requêtes SQL natives sur le schéma `dw` uniquement.

## Sécurité

- **JWT** signé (HS256), durée de validité configurable, mots de passe hachés avec **bcrypt**.
- **Rôles** : `technician` et `manager`. Les routes techniciens et administration exigent `manager`.
- **Garde au démarrage** : en production (`DEBUG=False`), l'API refuse de démarrer si
  `SECRET_KEY` fait moins de 32 caractères ou est la valeur d'exemple.
- **Mode démo** (`POST /token/demo`) : compte `demo` créé automatiquement, avec un mot de passe aléatoire
  jamais communiqué. Son jeton porte la mention `demo`. Un middleware rejette (403) toute requête
  d'écriture faite avec ce jeton, quel que soit le client utilisé.
- **CORS** limité aux origines déclarées dans `CORS_ORIGINS`.
- Validation de toutes les entrées par Pydantic, requêtes paramétrées via SQLAlchemy.
- Aucun secret dans le code : tout passe par `.env` (non versionné).

## Installation

Prérequis : **Python 3.12** et une base PostgreSQL (locale ou [Neon](https://neon.tech)).

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate                  # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
copy env.example .env                   # Linux/Mac : cp env.example .env
```

Sous Windows, [setup.ps1](setup.ps1) automatise ces étapes.

Renseigner au minimum `DATABASE_URL` et `SECRET_KEY` dans `.env`, puis initialiser la base :

```bash
# 1. Tables opérationnelles : créées automatiquement au premier démarrage si DEBUG=True
uvicorn app.main:app --reload

# 2. Comptes technician et manager (mots de passe affichés une seule fois)
python -m scripts.seed.seed_users

# 3. Données de démonstration (⚠️ efface les mesures existantes)
python -m scripts.seed.seed_realistic_data_2026

# 4. Data warehouse : créer le schéma, puis lancer l'ETL
psql "$DATABASE_URL" -f datawarehouse/dw_schema.sql
python -m scripts.etl.run_etl
```

Tous les scripts disponibles et leur niveau de risque sont décrits dans
[scripts/README.md](scripts/README.md). Lisez-le avant d'en lancer un sur la base de production.

L'API est ensuite disponible sur <http://localhost:8000>. Depuis `frontend/`, `npm run dev`
lance le backend et le frontend en même temps.

## Configuration

Variables lues depuis `.env` ([app/config.py](app/config.py), modèle : [env.example](env.example)) :

| Variable | Rôle | Défaut |
| --- | --- | --- |
| `DATABASE_URL` | Connexion PostgreSQL | base locale |
| `SECRET_KEY` | Clé de signature JWT (≥ 32 caractères en production) | valeur d'exemple |
| `DEBUG` | Mode développement (création des tables, erreurs détaillées) | `True` |
| `CORS_ORIGINS` | Origines autorisées, séparées par des virgules | `http://localhost:3000,…` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Durée de validité d'un jeton | `30` |
| `DEMO_ENABLED` | Active le bouton « Voir la démo » | `True` |
| `INFERENCE_INTERVAL_SECONDS` | Fréquence du job d'inférence ML | `1800` |
| `DEADLINE_CHECK_INTERVAL_SECONDS` | Fréquence de contrôle des échéances | `1800` |
| `GEMINI_API_KEY` | Clé de l'API Gemini (chatbot) | vide |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL` | Envoi des e-mails de bienvenue | vide |
| `PLATFORM_URL` | URL du site incluse dans les e-mails | `http://localhost:3000` |
| `SQL_ECHO` | Affiche chaque requête SQL (débogage) | `False` |
| `RATE_LIMIT_PER_MINUTE` | Limite de requêtes par IP sur la route racine | `60` |

## Tests

```bash
python -m pytest
```

27 tests ([tests/](tests/)) qui **ne touchent aucune base de données** : `conftest.py` pointe
`DATABASE_URL` vers une adresse injoignable. Ils couvrent :

- le refus des routes protégées sans jeton ou avec un jeton falsifié ;
- le contrôle du rôle manager ;
- le mode démo (toute écriture refusée, en-têtes CORS conservés, désactivation) ;
- la garde `SECRET_KEY` au démarrage ;
- le format des clés temporelles de l'ETL.

Les vérifications manuelles contre une API lancée sont dans [scripts/checks/](scripts/checks/).

## Déploiement

Déployé sur **Render** (service web Python), avec la base sur **Neon** :

| Paramètre Render | Valeur |
| --- | --- |
| Root directory | `backend` |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Variables | `DATABASE_URL`, `SECRET_KEY`, `DEBUG=False`, `CORS_ORIGINS=<URL Vercel>`, `GEMINI_API_KEY` |

La version de Python est fixée par [.python-version](.python-version). Les versions de
`scikit-learn` et `xgboost` sont figées dans `requirements.txt`, car les modèles `.joblib`
doivent être relus avec la version qui les a créés.

L'offre gratuite de Render met le service en veille après 15 min d'inactivité : la première
requête suivante prend environ une minute.

## Structure du dossier

```text
backend/
├── app/
│   ├── main.py              # Point d'entrée : routes, middlewares (CORS, mode démo), jobs, WebSocket
│   ├── config.py            # Paramètres lus depuis .env
│   ├── database.py          # Moteur et sessions SQLAlchemy
│   ├── models/              # Tables (SQLAlchemy)
│   ├── schemas/             # Validation des entrées/sorties (Pydantic)
│   ├── routers/             # Routes de l'API
│   ├── services/            # Logique métier
│   │   └── ai/              # Moteur IA en 5 couches + chatbot Gemini
│   ├── repositories/        # Accès aux données de télémétrie
│   ├── jobs/                # Tâches de fond (inférence ML, échéances)
│   └── ml_models/           # Modèles entraînés (.joblib)
├── analytics/               # API BI sur le data warehouse
├── datawarehouse/           # Schéma en étoile + ETL
├── alembic/                 # Configuration des migrations
├── scripts/                 # Scripts d'administration (voir scripts/README.md)
│   ├── seed/  db/  etl/  checks/  debug/
├── tests/                   # Tests automatisés (pytest)
├── env.example              # Modèle de configuration
├── requirements.txt         # Dépendances Python
└── setup.ps1                # Installation automatisée (Windows)
```
