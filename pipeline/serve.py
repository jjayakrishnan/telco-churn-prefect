"""Create the deployment and run the flow every 2 minutes (assignment 1.5).

Prerequisite: `prefect cloud login` (once). Then:  python pipeline/serve.py
Keep this process running; Prefect Cloud shows the runs, logs and artifacts.
"""
from telco_flow import telco_churn_pipeline

if __name__ == "__main__":
    telco_churn_pipeline.serve(
        name="telco-churn-every-2-min",
        interval=120,  # seconds -> every 2 minutes
        tags=["assignment-1", "group-21", "telco-churn"],
        description="Ingest, pre-process and run EDA on the Telco churn dataset every 2 minutes.",
    )
