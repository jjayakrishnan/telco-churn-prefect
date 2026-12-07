"""Thin client for the Prefect Cloud REST API (assignment Sub-Objective 2)."""
from __future__ import annotations

import requests

API_BASE = "https://api.prefect.cloud/api"


class PrefectClient:
    def __init__(self, api_key: str, account_id: str, workspace_id: str, timeout: int = 20):
        self.base = f"{API_BASE}/accounts/{account_id}/workspaces/{workspace_id}"
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        )

    def _call(self, method: str, path: str, **kwargs) -> requests.Response:
        return self.session.request(method, f"{self.base}{path}", timeout=self.timeout, **kwargs)

    # --- endpoints used (each returns the raw Response so status codes are visible) ---
    def health(self) -> requests.Response:
        return self._call("GET", "/health")

    def flows(self, limit: int = 10) -> requests.Response:
        return self._call("POST", "/flows/filter", json={"limit": limit})

    def deployments(self, limit: int = 10) -> requests.Response:
        return self._call("POST", "/deployments/filter", json={"limit": limit})

    def flow_runs(self, limit: int = 10) -> requests.Response:
        return self._call(
            "POST",
            "/flow_runs/filter",
            json={
                "limit": limit,
                "sort": "START_TIME_DESC",
                # skip the pre-created future "Scheduled" runs
                "flow_runs": {
                    "state": {"type": {"any_": ["COMPLETED", "FAILED", "CRASHED", "RUNNING"]}}
                },
            },
        )

    def flow_run_logs(self, flow_run_id: str, limit: int = 20) -> requests.Response:
        return self._call(
            "POST",
            "/logs/filter",
            json={
                "limit": limit,
                "logs": {"flow_run_id": {"any_": [flow_run_id]}},
                "sort": "TIMESTAMP_DESC",
            },
        )

    def work_pools(self) -> requests.Response:
        return self._call("POST", "/work_pools/filter", json={})

    def artifacts(self, limit: int = 10) -> requests.Response:
        return self._call("POST", "/artifacts/filter", json={"limit": limit})

    def bad_request(self) -> requests.Response:
        """Deliberate 404 for the API-testing section (unknown flow id)."""
        return self._call("GET", "/flows/00000000-0000-0000-0000-000000000000")
