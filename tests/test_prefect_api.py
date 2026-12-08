"""Tests for the Prefect API client (Amey). Write the five tests from TASK.md below.

The HTTP layer must be mocked, so no API key and no network are needed.
Run:  pytest tests -q
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from prefect_api import PrefectClient  # noqa: E402

BASE = "https://api.prefect.cloud/api/accounts/ACC/workspaces/WS"


def make_client():
    return PrefectClient("test-key", "ACC", "WS")


def fake_response(status=200, body=None):
    r = MagicMock()
    r.status_code = status
    r.json.return_value = body if body is not None else []
    return r


def test_bearer_header_is_set():
    client = make_client()
    assert client.session.headers["Authorization"] == "Bearer test-key"


def test_health_calls_get_on_health_url():
    client = make_client()
    with patch.object(client.session, "request", return_value=fake_response(200)) as mock_req:
        resp = client.health()

    assert resp.status_code == 200
    mock_req.assert_called_once()
    method, url = mock_req.call_args.args
    assert method == "GET"
    assert url == f"{BASE}/health"


def test_flow_runs_excludes_scheduled_runs():
    client = make_client()
    with patch.object(client.session, "request", return_value=fake_response(200)) as mock_req:
        client.flow_runs(limit=5)

    mock_req.assert_called_once()
    method, url = mock_req.call_args.args
    assert method == "POST"
    assert url == f"{BASE}/flow_runs/filter"
    body = mock_req.call_args.kwargs["json"]
    assert body["limit"] == 5
    states = body["flow_runs"]["state"]["type"]["any_"]
    assert "COMPLETED" in states
    assert "SCHEDULED" not in states


def test_logs_filter_uses_flow_run_id():
    client = make_client()
    with patch.object(client.session, "request", return_value=fake_response(200)) as mock_req:
        client.flow_run_logs("abc-123", limit=7)

    mock_req.assert_called_once()
    method, url = mock_req.call_args.args
    assert method == "POST"
    assert url == f"{BASE}/logs/filter"
    body = mock_req.call_args.kwargs["json"]
    assert body["limit"] == 7
    assert body["logs"]["flow_run_id"]["any_"] == ["abc-123"]


def test_bad_request_targets_unknown_flow():
    client = make_client()
    with patch.object(client.session, "request", return_value=fake_response(404)) as mock_req:
        resp = client.bad_request()

    assert resp.status_code == 404
    mock_req.assert_called_once()
    method, url = mock_req.call_args.args
    assert method == "GET"
    assert url == f"{BASE}/flows/00000000-0000-0000-0000-000000000000"
