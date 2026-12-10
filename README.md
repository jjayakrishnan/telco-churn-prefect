# Telco Customer Churn: Prefect data pipeline and API view

AIMLCZG549 API-driven Cloud Native Solutions, Assignment I, **Group 21**.

A cloud-based data science pipeline orchestrated with **Prefect Cloud**, plus a Streamlit page that reads the application's details through the Prefect REST API.

**Business problem:** a telecom operator loses revenue when customers churn. The pipeline ingests customer records, cleans them and runs exploratory analysis to show which factors (contract, tenure, charges, services) are associated with churn.

## Team

| Name | BITS ID | GitHub |
|---|---|---|
| LOHAR NILESH CHANDRAKANT MEENA | 2025AA05156 | @nileshlohar |
| JAYAKRISHNAN J | 2025AA05072 | @jjayakrishnan |
| S NAVEEN KUMAR | 2025AA05014 | @mesnaveen |
| MUDRAS AMEY N | 2025AA05442 | @mudrasamey |

## Layout

```
data/telco_churn.csv        Telco churn dataset (7,043 rows, 21 columns)
pipeline/telco_flow.py      Prefect flow: ingest -> preprocess -> EDA -> publish   (assignment 1.2 - 1.4)
pipeline/serve.py           Deployment, runs the flow every 120 seconds            (assignment 1.5)
app/prefect_api.py          REST client for Prefect Cloud
app/streamlit_app.py        Streamlit page showing details fetched via the API     (sub-objective 2)
bruno/                      Bruno API collection (8 requests, with assertions)
docs/                       Captured API samples, report builder
```

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# one-off local run (no login needed)
python pipeline/telco_flow.py

# scheduled run every 2 minutes, reported to Prefect Cloud
prefect cloud login
python pipeline/serve.py          # keep this process running
```

Charts and `metrics.json` are written to `outputs/latest/`. Logs, run states and artifacts appear on the Prefect Cloud dashboard.

## API page

```bash
export PREFECT_API_KEY=...        # never commit this
export PREFECT_ACCOUNT_ID=...
export PREFECT_WORKSPACE_ID=...
streamlit run app/streamlit_app.py
```

On Streamlit Community Cloud, set the same three values under **Settings, Secrets** (TOML format), and use `app/streamlit_app.py` as the entry point.

## API endpoints used

All under `https://api.prefect.cloud/api/accounts/{account_id}/workspaces/{workspace_id}`:

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Workspace health |
| POST | `/flows/filter` | Registered flows |
| POST | `/deployments/filter` | Deployment and schedule |
| POST | `/flow_runs/filter` | Run states and durations |
| POST | `/logs/filter` | Logs of a run |
| POST | `/work_pools/filter` | Work pools |
| POST | `/artifacts/filter` | Published artifacts |

Import `bruno/telco-churn-prefect-api` into [Bruno](https://www.usebruno.com/), select the `prefect-cloud` environment and set the secret `api_key`.

## Secrets

Never commit the Prefect API key. `.env` and `.streamlit/secrets.toml` are git-ignored.
