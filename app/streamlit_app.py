"""Streamlit page showing application details fetched live from the Prefect Cloud REST API."""
import os
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.dirname(__file__))
from prefect_api import PrefectClient  # noqa: E402

st.set_page_config(page_title="Telco Churn Pipeline - API view", layout="wide")
st.title("Telco Churn Pipeline: Prefect Cloud API view")
st.caption("AIMLCZG549 Assignment I, Group 21. All data below is fetched live through the Prefect Cloud REST API.")


def _secret(name: str) -> str:
    try:
        return st.secrets[name]
    except Exception:
        return os.environ.get(name, "")


api_key = _secret("PREFECT_API_KEY")
account_id = _secret("PREFECT_ACCOUNT_ID")
workspace_id = _secret("PREFECT_WORKSPACE_ID")
if not (api_key and account_id and workspace_id):
    st.error("Set PREFECT_API_KEY, PREFECT_ACCOUNT_ID and PREFECT_WORKSPACE_ID in Streamlit secrets or env vars.")
    st.stop()

client = PrefectClient(api_key, account_id, workspace_id)

if st.button("Refresh"):
    st.cache_data.clear()


@st.cache_data(ttl=30)
def fetch(kind: str, arg: str = ""):
    resp = {
        "health": client.health,
        "flows": client.flows,
        "deployments": client.deployments,
        "runs": client.flow_runs,
        "pools": client.work_pools,
        "artifacts": client.artifacts,
    }[kind]() if kind != "logs" else client.flow_run_logs(arg)
    try:
        body = resp.json()
    except ValueError:
        body = resp.text
    return resp.status_code, resp.elapsed.total_seconds(), body


# ---- 1. Health ----
code, secs, body = fetch("health")
c1, c2, c3 = st.columns(3)
c1.metric("API health (GET /health)", "OK" if code == 200 else "DOWN", f"HTTP {code}")
code_f, _, flows = fetch("flows")
code_d, _, deployments = fetch("deployments")
code_r, _, runs = fetch("runs")
c2.metric("Flows registered", len(flows) if code_f == 200 else "n/a", f"HTTP {code_f}")
c3.metric("Deployments", len(deployments) if code_d == 200 else "n/a", f"HTTP {code_d}")

# ---- 2. Flow & deployment ----
st.subheader("Flow and deployment details")
left, right = st.columns(2)
with left:
    st.markdown("**Flows** (`POST /flows/filter`)")
    if code_f == 200:
        st.dataframe(
            pd.DataFrame([{"name": f["name"], "id": f["id"], "created": f["created"]} for f in flows]),
            width="stretch",
        )
with right:
    st.markdown("**Deployments and schedule** (`POST /deployments/filter`)")
    if code_d == 200:
        rows = []
        for d in deployments:
            sched = (d.get("schedules") or [{}])[0].get("schedule", {})
            rows.append(
                {
                    "name": d["name"],
                    "status": d.get("status"),
                    "interval_seconds": sched.get("interval"),
                    "paused": d.get("paused"),
                    "tags": ", ".join(d.get("tags", [])),
                }
            )
        st.dataframe(pd.DataFrame(rows), width="stretch")

# ---- 3. Flow runs ----
st.subheader("Recent flow runs (`POST /flow_runs/filter`)")
if code_r == 200 and runs:
    df = pd.DataFrame(
        [
            {
                "run": r["name"],
                "state": r["state_name"],
                "start": r.get("start_time"),
                "duration_s": round(r.get("total_run_time") or 0, 2),
                "id": r["id"],
            }
            for r in runs
        ]
    )
    ok = (df["state"] == "Completed").mean()
    m1, m2, m3 = st.columns(3)
    m1.metric("Runs shown", len(df))
    m2.metric("Success rate", f"{ok:.0%}")
    m3.metric("Avg duration (s)", f"{df['duration_s'].mean():.2f}")
    st.dataframe(df, width="stretch")
    st.bar_chart(df.set_index("run")["duration_s"])

    st.markdown("**Logs of a run** (`POST /logs/filter`)")
    chosen = st.selectbox("Pick a run", df["run"])
    run_id = df.loc[df["run"] == chosen, "id"].iloc[0]
    code_l, _, logs = fetch("logs", run_id)
    if code_l == 200:
        st.dataframe(
            pd.DataFrame([{"time": l["timestamp"], "level": l["level"], "message": l["message"][:200]} for l in logs]),
            width="stretch",
        )
else:
    st.info("No runs yet. Start `python pipeline/serve.py` and wait two minutes.")

# ---- 4. Work pools & artifacts ----
a, b = st.columns(2)
with a:
    st.subheader("Work pools (`POST /work_pools/filter`)")
    code_p, _, pools = fetch("pools")
    if code_p == 200:
        st.dataframe(pd.DataFrame([{"name": p["name"], "type": p["type"], "status": p.get("status")} for p in pools]))
with b:
    st.subheader("Artifacts (`POST /artifacts/filter`)")
    code_a, _, arts = fetch("artifacts")
    if code_a == 200:
        st.dataframe(pd.DataFrame([{"key": x.get("key"), "type": x["type"], "created": x["created"]} for x in arts]))
