# Scripts utilitaires du backend

Scripts à lancer **à la main**, depuis `backend/`, sous forme de module (pour que `app` soit importable) :

```powershell
.venv\Scripts\python -m scripts.<dossier>.<nom_du_script>
# exemple : .venv\Scripts\python -m scripts.etl.run_etl
```

> ⚠️ **Ils utilisent la base indiquée par `DATABASE_URL` dans `backend/.env`** : si elle pointe vers Neon,
> c'est la base de **production**. Vérifiez-la avant de lancer un script marqué 🔴 ou 🟠.

Légende : 🟢 lecture seule · 🟠 ajoute ou modifie des données · 🔴 **efface des données**

Les tests automatisés ne sont pas ici mais dans [`../tests/`](../tests/) (`pytest`), et ils ne touchent jamais à une base de données.

## `seed/` : remplir la base

| Script | Effet |
| --- | --- |
| `seed_users.py` | 🟠 Crée les comptes `technician` et `manager` s'ils n'existent pas (mot de passe aléatoire affiché une fois, ou lu dans `SEED_TECHNICIAN_PASSWORD` / `SEED_MANAGER_PASSWORD`) |
| `seed_realistic_data_2026.py` | 🔴 **Efface toutes les mesures** osmoseur et remplisseuse, puis insère des données de démonstration 2026 |
| `seed_realistic_data.py` | 🔴 **Efface toutes les mesures**, puis insère des données de démonstration (ancienne version) |
| `seed_data.py` | 🟠 Ajoute des mesures aléatoires simples |

## `etl/` : data warehouse (schéma `dw`)

| Script | Effet |
| --- | --- |
| `run_etl.py` | 🟠 Remplit le data warehouse à partir des tables opérationnelles (peut être relancé sans créer de doublons) |
| `load_remplisseuse.py` | 🟠 Recharge uniquement les faits remplisseuse |
| `verify_pipeline.py` | 🟢 Vérifie le contenu du data warehouse et l'endpoint `/analytics/dashboard/overview` (API lancée) |

## `db/` : inspection et maintenance de la base

| Script | Effet |
| --- | --- |
| `inspect_db.py` | 🟢 Liste les tables et leurs colonnes |
| `check_db.py` | 🟢 Teste la connexion |
| `check_data.py`, `verify_record.py` | 🟢 Vérifient la présence de mesures |
| `check_users_content.py` | 🟢 Liste les utilisateurs |
| `add_timestamp_columns.py` | 🟠 Migration ponctuelle : ajoute les colonnes `created_at` / `updated_at` |
| `tmp_migrate_fk.py` | 🟠 Migration ponctuelle : clé étrangère des notifications en `ON DELETE CASCADE` |
| `clear_dw.py` | 🔴 **Vide les tables de faits** du data warehouse |
| `drop_tables.py` | 🔴 **Supprime les tables** de mesures (et leurs données) |

## `checks/` : vérifications manuelles de l'API

La plupart nécessitent l'API lancée sur `http://localhost:8000`.

| Script | Effet |
| --- | --- |
| `check_login.py` | 🟢 Teste la connexion du compte `technician` (mot de passe dans `TEST_TECHNICIAN_PASSWORD`) |
| `check_ai_chat.py`, `check_ai_chat_expert.py` | 🟢 Envoient une question au chatbot (consomme du quota Gemini) |
| `verify_scenarios.py` | 🟢 Vérifie que les scénarios de dérive sont visibles dans les données |
| `check_incident_http.py` | 🟠 Crée un incident via l'API |
| `create_test_incident.py` | 🟠 Crée un incident de test directement en base |
| `check_incident_flow.py` | 🟠 Parcours complet d'un incident (création, mise à jour, résolution) |
| `delete_first_incident.py` | 🔴 **Supprime le premier incident** trouvé en base |

## `debug/` : diagnostic

| Script | Effet |
| --- | --- |
| `debug_start.py` | 🟢 Vérifie que l'application se charge |
| `debug_db.py` | 🟢 Diagnostic de connexion et d'encodage |
| `debug_remplisseuse.py` | 🟠 Rejoue pas à pas l'ETL remplisseuse (réécrit une ligne de faits) |
