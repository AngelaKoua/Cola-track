# Backend utility scripts

Scripts to run **by hand**, from `backend/`, as modules (so that `app` can be imported):

```powershell
.venv\Scripts\python -m scripts.<folder>.<script_name>
# example: .venv\Scripts\python -m scripts.etl.run_etl
```

> ⚠️ **They use the database set by `DATABASE_URL` in `backend/.env`**: if it points to Neon,
> that is the **production** database. Check it before running a script marked 🔴 or 🟠.

Legend: 🟢 read-only · 🟠 adds or modifies data · 🔴 **deletes data**

Automated tests are not here but in [`../tests/`](../tests/) (`pytest`), and they never touch a database.

## `seed/`: populate the database

| Script | Effect |
| --- | --- |
| `seed_users.py` | 🟠 Creates the `technician` and `manager` accounts if missing (random password printed once, or read from `SEED_TECHNICIAN_PASSWORD` / `SEED_MANAGER_PASSWORD`) |
| `seed_realistic_data_2026.py` | 🔴 **Deletes all** osmosis and filling machine **measurements**, then inserts 2026 demo data |
| `seed_realistic_data.py` | 🔴 **Deletes all measurements**, then inserts demo data (older version) |
| `seed_data.py` | 🟠 Adds simple random measurements |

## `etl/`: data warehouse (`dw` schema)

| Script | Effect |
| --- | --- |
| `run_etl.py` | 🟠 Loads the data warehouse from the operational tables (can be re-run without creating duplicates) |
| `load_remplisseuse.py` | 🟠 Reloads the filling machine facts only |
| `verify_pipeline.py` | 🟢 Checks the warehouse content and the `/analytics/dashboard/overview` endpoint (API running) |

## `db/`: database inspection and maintenance

| Script | Effect |
| --- | --- |
| `inspect_db.py` | 🟢 Lists tables and their columns |
| `check_db.py` | 🟢 Tests the connection |
| `check_data.py`, `verify_record.py` | 🟢 Check that measurements exist |
| `check_users_content.py` | 🟢 Lists users |
| `add_timestamp_columns.py` | 🟠 One-off migration: adds the `created_at` / `updated_at` columns |
| `tmp_migrate_fk.py` | 🟠 One-off migration: notifications foreign key set to `ON DELETE CASCADE` |
| `clear_dw.py` | 🔴 **Empties the fact tables** of the data warehouse |
| `drop_tables.py` | 🔴 **Drops the measurement tables** (and their data) |

## `checks/`: manual API checks

Most of them need the API running on `http://localhost:8000`.

| Script | Effect |
| --- | --- |
| `check_login.py` | 🟢 Tests logging in as `technician` (password in `TEST_TECHNICIAN_PASSWORD`) |
| `check_ai_chat.py`, `check_ai_chat_expert.py` | 🟢 Send a question to the chatbot (uses Gemini quota) |
| `verify_scenarios.py` | 🟢 Checks that drift scenarios are visible in the data |
| `check_incident_http.py` | 🟠 Creates an incident through the API |
| `create_test_incident.py` | 🟠 Creates a test incident directly in the database |
| `check_incident_flow.py` | 🟠 Full incident lifecycle (creation, update, resolution) |
| `delete_first_incident.py` | 🔴 **Deletes the first incident** found in the database |

## `debug/`: diagnostics

| Script | Effect |
| --- | --- |
| `debug_start.py` | 🟢 Checks that the application loads |
| `debug_db.py` | 🟢 Connection and encoding diagnostics |
| `debug_remplisseuse.py` | 🟠 Replays the filling machine ETL step by step (rewrites one fact row) |
