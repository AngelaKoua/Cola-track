# Colatrack (CTrack) — Supervision industrielle et maintenance prédictive

> Plateforme web full-stack qui surveille une ligne d'embouteillage Coca-Cola, **prédit les pannes
> 24 h à l'avance** et aide les équipes de maintenance à décider quoi faire, et quand.

<!-- TODO : remplacer URL_VERCEL par l'adresse réelle du site -->
**🔗 Démo en ligne : URL_VERCEL** — cliquez sur **« Voir la démo »** sur la page de connexion :
accès immédiat, sans compte, en consultation seule.

| | |
| --- | --- |
| **Type** | Projet personnel de portfolio (Master), conçu et développé de bout en bout |
| **Domaine** | Industrie 4.0, IoT, maintenance prédictive, Business Intelligence |
| **Stack** | Next.js 16 · React 19 · TypeScript · FastAPI · PostgreSQL · scikit-learn · XGBoost · Gemini |
| **Déploiement** | Vercel (frontend) · Render (API) · Neon (PostgreSQL serverless) |

---

## Sommaire

1. [Le problème](#1-le-problème)
2. [Ce que fait l'application](#2-ce-que-fait-lapplication)
3. [Ce que j'ai réalisé](#3-ce-que-jai-réalisé)
4. [Résultats des modèles](#4-résultats-des-modèles)
5. [Architecture](#5-architecture)
6. [Défis techniques relevés](#6-défis-techniques-relevés)
7. [Stack technique](#7-stack-technique)
8. [Lancer le projet en local](#8-lancer-le-projet-en-local)
9. [Organisation du dépôt](#9-organisation-du-dépôt)
10. [Limites et pistes d'amélioration](#10-limites-et-pistes-damélioration)

---

## 1. Le problème

Sur une ligne d'embouteillage, deux machines sont critiques :

- **l'osmoseur**, qui purifie l'eau par osmose inverse (pression membranaire, conductivité, pH, débits…) ;
- **la remplisseuse**, qui remplit les bouteilles (volume, carbonatation, température, vibrations, rendement…).

Une panne non anticipée arrête toute la production. Les relevés existent, mais ils sont dispersés
et ne disent pas **ce qui va se passer**. L'objectif de Colatrack est de passer d'une maintenance
**réactive** (on répare après la panne) à une maintenance **prédictive** (on intervient avant).

## 2. Ce que fait l'application

| Module | Ce que voit l'utilisateur |
| --- | --- |
| **Tableau de bord** | KPI de production (rendement global, taux de récupération, production, temps d'arrêt, qualité de l'eau), courbes d'évolution, bandeau d'alertes |
| **Prédictions IA** | Indice de santé de chaque machine, probabilité de panne à 24 h, risque qualité, durée de vie restante estimée (RUL), diagnostic de la cause probable, recommandations priorisées, variables qui expliquent la prédiction |
| **Monitoring IoT** | Dernières lectures des capteurs et état de connexion de l'équipement |
| **Saisie des relevés** | Formulaires validés pour enregistrer les mesures des deux machines |
| **Incidents** | Création, assignation à un technicien, échéance, résolution, filtres et indicateurs |
| **Techniciens** *(manager)* | Liste, fiche détaillée, statistiques d'activité, création de compte avec e-mail de bienvenue |
| **Notifications temps réel** | Cloche alimentée par WebSocket : nouvel incident assigné, échéance dépassée… |
| **ColaAssist** | Assistant conversationnel (Google Gemini) qui connaît la page consultée et les indicateurs affichés |
| **Rôles** | *Technicien* et *Manager*, plus un **mode démo en lecture seule** pour les visiteurs |

## 3. Ce que j'ai réalisé

### 3.1 Données — simulation d'une usine réaliste

Faute de données industrielles publiques, j'ai écrit un **générateur de séries temporelles**
([data-science/generate_dataset.py](data-science/generate_dataset.py)) qui simule 6 mois d'exploitation :

- **105 408 mesures** (1 toutes les 5 minutes, 2 machines) et **43 incidents** ;
- bruit capteur, **usure progressive** des équipements, cycles jour/nuit et saisonniers ;
- **corrélations physiques** entre capteurs (ex. pression ↔ conductivité) ;
- **dérive pré-incident** de 24 à 72 h avant chaque panne, puis récupération après maintenance.

J'ai ensuite mené une **analyse exploratoire** complète (distributions, corrélations, patterns
pré-incident) et produit un rapport PDF : [docs/Rapport_Phase1_EDA_Colatrack.pdf](docs/Rapport_Phase1_EDA_Colatrack.pdf).

### 3.2 Machine Learning — 4 familles de modèles, une par question métier

| Question | Modèle | Pourquoi ce choix |
| --- | --- | --- |
| *La machine se comporte-t-elle anormalement ?* | Isolation Forest | Non supervisé : détecte l'inhabituel sans exemples étiquetés |
| *Va-t-elle tomber en panne dans les 24 h ?* | XGBoost | Performant sur données tabulaires déséquilibrées |
| *Quel est son état de santé (0–100) ?* | Gradient Boosting Regressor | Régression non linéaire robuste |
| *La qualité produit est-elle à risque ?* | Random Forest / Régression logistique | Comparaison d'un modèle complexe et d'une référence interprétable |

Le **feature engineering** ([docs/rapport_feature_engineering.md](docs/rapport_feature_engineering.md))
transforme les mesures instantanées en signaux temporels : dérivées (vitesse de dégradation),
moyennes glissantes sur 1 h, et **un modèle par machine** (une pression et une vitesse de
remplissage n'ont rien de comparable).

### 3.3 Moteur d'aide à la décision — de la prédiction à l'action

Une probabilité seule n'aide pas un technicien. J'ai donc construit, au-dessus des modèles, un
**moteur d'analyse en 5 couches** ([backend/app/services/ai/](backend/app/services/ai/)) :

| Couche | Question | Méthode |
| --- | --- | --- |
| 1. Situation | Que se passe-t-il maintenant ? | Agrégation des sorties des modèles |
| 2. Anomalies | Quels capteurs dérivent ? | Z-score par paramètre + détection de dérive |
| 3. Diagnostic | Pourquoi ? | Règles métier par motif de panne, avec score de confiance |
| 4. Pronostic | Que va-t-il se passer ? | Projection des tendances, estimation de la durée de vie restante |
| 5. Décision | Que faut-il faire ? | Recommandations avec priorité, délai, justification et impact |
| Transverse | Pourquoi le modèle dit ça ? | Importance des variables (explicabilité) |

Un **job d'inférence** tourne en tâche de fond toutes les 30 minutes et enregistre les
prédictions, pour que l'interface reste rapide.

### 3.4 Backend — une API REST complète

API **FastAPI** ([backend/](backend/)) : 60 routes, validation Pydantic, ORM SQLAlchemy,
architecture en couches *routers → services → modèles*, documentation Swagger générée.

- **Authentification JWT** et contrôle d'accès par rôle (certaines routes réservées aux managers) ;
- **Notifications temps réel** par WebSocket, plus un job qui détecte les incidents en retard ;
- **E-mail de bienvenue** (SMTP) à la création d'un technicien ;
- **Chatbot** connecté à l'API Gemini, avec le contexte de la page envoyé à chaque question.

### 3.5 Data Warehouse et BI

Pour séparer les requêtes analytiques des données opérationnelles, j'ai conçu un
**schéma en étoile** dans PostgreSQL ([backend/datawarehouse/dw_schema.sql](backend/datawarehouse/dw_schema.sql)) :

- dimensions : `dim_time` (granularité horaire), `dim_technician` ;
- faits : `fact_osmoseur_hourly`, `fact_remplisseuse_hourly`, `fact_incident`.

Un **ETL** idempotent l'alimente, et une couche d'API dédiée ([backend/analytics/](backend/analytics/))
sert les KPI, les séries temporelles (heure / jour / mois), le classement des techniciens et les
corrélations (fonction SQL `CORR`).

### 3.6 Frontend — une interface métier

Application **Next.js 16 / React 19 / TypeScript** ([frontend/](frontend/)) : 8 écrans, graphiques
Recharts, composants réutilisables, état global (authentification, données), couche d'appels
API centralisée et typée.

### 3.7 Mise en production, sécurité et qualité

- **Déploiement** : frontend sur Vercel, API sur Render, base sur **Neon** (PostgreSQL serverless).
  Migration complète depuis un PostgreSQL local.
- **Sécurité** : le serveur refuse de démarrer en production avec une clé JWT faible, aucun mot de
  passe dans le code, routes sensibles protégées par rôle, CORS restreint, **mode démo en lecture
  seule** imposé côté serveur (pas seulement masqué dans l'interface).
- **Tests automatisés** (pytest, 27 tests) : contrôle d'accès, mode démo, garde de sécurité au
  démarrage, clés temporelles de l'ETL. Ils s'exécutent **sans base de données**.
- **Code organisé** et documenté : un README par partie, scripts d'administration classés par
  niveau de risque.

## 4. Résultats des modèles

Évaluation sur un jeu de test de **10 541 mesures** non vues à l'entraînement
(détail : [data-science/outputs/reports/ml_metrics.json](data-science/outputs/reports/ml_metrics.json)).

| Modèle | Machine | Résultat |
| --- | --- | --- |
| Panne à 24 h (XGBoost) | Osmoseur | ROC-AUC **0,995** · rappel des pannes **98 %** · précision 75 % |
| Panne à 24 h (XGBoost) | Remplisseuse | ROC-AUC **0,989** · rappel des pannes **95 %** · précision 73 % |
| Indice de santé (GBR) | Osmoseur / Remplisseuse | Erreur moyenne (MAE) de **1,0** / **1,3** point |
| Risque qualité (Random Forest) | Remplisseuse | Exactitude 83 % · ROC-AUC 0,81 |

**Lecture métier :** le modèle de panne privilégie le **rappel**. Il manque très peu de pannes
réelles, au prix de quelques fausses alertes, ce qui est le bon compromis quand une panne coûte
bien plus cher qu'une inspection.

> ⚠️ Ces scores sont obtenus sur des **données simulées**, où les signaux pré-panne sont plus
> nets que dans une vraie usine. Ils valident la chaîne complète, pas une performance terrain.

## 5. Architecture

```mermaid
flowchart LR
    U[Navigateur] -->|HTTPS| F[Frontend Next.js<br/>Vercel]
    F -->|REST + JWT| B[API FastAPI<br/>Render]
    F <-->|WebSocket| B
    B --> DB[(PostgreSQL Neon)]
    B --> ML[Modèles ML<br/>.joblib]
    B --> G[API Gemini]
    J[Jobs de fond<br/>toutes les 30 min] --> B
    subgraph DB_detail [PostgreSQL]
      OP[Tables opérationnelles<br/>mesures, incidents, users]
      DW[Schéma dw<br/>étoile]
      OP -->|ETL| DW
    end
    DS[data-science/<br/>génération + entraînement] -->|écrit| ML
```

## 6. Défis techniques relevés

| Problème rencontré | Solution |
| --- | --- |
| L'ETL ligne par ligne prenait plusieurs minutes vers la base distante et était interrompu | Réécriture en **requêtes ensemblistes** (`INSERT … SELECT`, `generate_series`, `ON CONFLICT`) : **~25 s** |
| Clés temporelles fausses dans l'entrepôt (format `HH` = heure sur 12 h en PostgreSQL) | Passage à `HH24` en UTC, couvert par un test automatisé |
| Base serverless gratuite (Neon) : quota de calcul limité | Jobs de fond espacés à 30 min pour laisser la base se mettre en veille |
| Envoyer des notifications WebSocket depuis des routes synchrones | Boucle asynchrone partagée et `run_coroutine_threadsafe` |
| Modèles entraînés illisibles après une mise à jour de scikit-learn | Versions de dépendances **figées** (`scikit-learn==1.6.1`) |
| Montrer le projet sans exposer la base de production | **Mode démo** : jeton signé portant une mention « démo », toute écriture rejetée par un middleware |

## 7. Stack technique

| Domaine | Technologies |
| --- | --- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, Recharts, Framer Motion |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic 2, JWT (python-jose, bcrypt), WebSockets, slowapi |
| Données | PostgreSQL (Neon), schéma en étoile, ETL SQL |
| Data science | pandas, NumPy, scikit-learn, XGBoost, imbalanced-learn, Matplotlib / Seaborn |
| IA générative | Google Gemini (API REST) |
| Qualité | pytest, ESLint, TypeScript strict |
| Déploiement | Vercel, Render, Neon, Git / GitHub |

## 8. Lancer le projet en local

Prérequis : Node.js ≥ 22, Python 3.12, PostgreSQL (local ou Neon).

```bash
# 1. Backend
cd backend
python -m venv .venv
.venv\Scripts\activate              # Linux/Mac : source .venv/bin/activate
pip install -r requirements.txt
copy env.example .env               # puis renseigner DATABASE_URL et SECRET_KEY

# 2. Frontend
cd ../frontend
npm install

# 3. Lancer les deux serveurs (depuis frontend/)
npm run dev
```

- Application : <http://localhost:3000>
- Documentation interactive de l'API : <http://localhost:8000/docs>

Initialisation de la base (comptes, données de démonstration, entrepôt) : voir
[backend/README.md](backend/README.md#installation).

## 9. Organisation du dépôt

```text
Cola-track/
├── frontend/        → Application web Next.js          (voir frontend/README.md)
├── backend/         → API FastAPI, moteur IA, ETL, BI    (voir backend/README.md)
├── data-science/    → Génération des données, EDA, entraînement des modèles (voir data-science/README.md)
└── docs/            → Rapports : analyse exploratoire (PDF), feature engineering
```

## 10. Limites et pistes d'amélioration

- **Données simulées** : prochaine étape, valider les modèles sur des données réelles de capteurs.
- **Page Énergie** : maquette avec données statiques, à brancher sur de vrais compteurs.
- **Migrations de schéma** : Alembic est configuré mais les tables sont encore créées au démarrage
  en développement ; générer des migrations versionnées.
- **Ré-entraînement** : automatiser le ré-entraînement des modèles et suivre la dérive des données (MLOps).
- **Tests** : étendre la couverture aux services métier et ajouter des tests end-to-end du frontend.
