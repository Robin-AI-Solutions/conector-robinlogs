from unittest.mock import MagicMock

import pytest

from ruvic_robinlogs_connector import (
    RobinLogsAuthError,
    RobinLogsClient,
    RobinLogsConfig,
    RobinLogsConfigError,
)


def _log(run, case, evaluator=None, subcategory="case_result", _id="x"):
    return {
        "id": _id,
        "timestamp": "2026-12-06T10:00:00Z",
        "level": "info",
        "metadata": {
            "type": "evaluation",
            "category": "rag_answer",
            "subcategory": subcategory,
            "data": {"run_id": run, "case_id": case, "component": "rag_answer",
                     "evaluator": evaluator, "score": None},
        },
    }


def _client(pages):
    session = MagicMock()
    responses = []
    for i, logs in enumerate(pages, 1):
        r = MagicMock(status_code=200)
        r.json.return_value = {"data": logs, "pagination": {"page": i, "pages": len(pages), "total": 9}}
        responses.append(r)
    session.request.side_effect = responses
    cfg = RobinLogsConfig(base_url="https://x/api/logs", api_key="k")
    return RobinLogsClient(cfg, session), session


def test_config_requires_url_and_credential(monkeypatch):
    for v in ("URL", "API_KEY", "JWT"):
        monkeypatch.delenv(f"RUVIC_ROBINLOGS_{v}", raising=False)
    with pytest.raises(RobinLogsConfigError):
        RobinLogsConfig.from_env()
    monkeypatch.setenv("RUVIC_ROBINLOGS_URL", "https://x/api/logs/")
    with pytest.raises(RobinLogsConfigError):
        RobinLogsConfig.from_env()
    monkeypatch.setenv("RUVIC_ROBINLOGS_API_KEY", "k")
    cfg = RobinLogsConfig.from_env()
    assert cfg.base_url == "https://x/api/logs"
    assert cfg.headers()["X-API-Key"] == "k"


def test_jwt_wins_over_api_key():
    cfg = RobinLogsConfig(base_url="u", api_key="k", jwt="j")
    assert cfg.headers() == {"Content-Type": "application/json", "Authorization": "Bearer j"}


def test_pagination_and_run_filter():
    client, session = _client([[_log("r1", "a"), _log("r2", "b")], [_log("r1", "c")]])
    cases = client.evaluation_cases(run_id="r1")
    assert [c["case_id"] for c in cases] == ["a", "c"]
    assert session.request.call_count == 2


def test_pending_excludes_judged_cases():
    client, _ = _client([[_log("r1", "a"), _log("r1", "a", evaluator="ev"), _log("r1", "b")]])
    pending = client.evaluation_cases(pending_only=True)
    assert [c["case_id"] for c in pending] == ["b"]


def test_auth_error():
    session = MagicMock()
    session.request.return_value = MagicMock(status_code=401)
    client = RobinLogsClient(RobinLogsConfig(base_url="u", api_key="k"), session)
    with pytest.raises(RobinLogsAuthError):
        client.list_logs()


def test_submit_verdict_payload():
    session = MagicMock()
    session.request.return_value = MagicMock(status_code=201, json=lambda: {"success": True})
    client = RobinLogsClient(RobinLogsConfig(base_url="u", api_key="k"), session)
    case = {"run_id": "r1", "case_id": "a", "component": "rag_answer", "log_id": "z"}
    client.submit_verdict(case, score=0.4, passed=False, evaluator="ev@1")
    body = session.request.call_args.kwargs["json"]
    assert body["type"] == "evaluation" and body["subcategory"] == "case_result"
    assert body["level"] == "warning"
    assert body["data"]["passed"] is False and body["data"]["evaluator"] == "ev@1"
    assert "log_id" not in body["data"]
    with pytest.raises(Exception):
        client.submit_verdict(case, score=2, passed=True, evaluator="ev")


def test_submit_verdict_includes_scores_map():
    session = MagicMock()
    session.request.return_value = MagicMock(status_code=201, json=lambda: {"success": True})
    client = RobinLogsClient(RobinLogsConfig(base_url="u", api_key="k"), session)
    case = {"run_id": "r1", "case_id": "a", "component": "rag_answer"}
    scores = {"correctness": {"score": 0.9, "passed": True, "status": "ok", "note": ""}}
    client.submit_verdict(case, score=0.9, passed=True, evaluator="ev", scores=scores)
    assert session.request.call_args.kwargs["json"]["data"]["scores"] == scores
