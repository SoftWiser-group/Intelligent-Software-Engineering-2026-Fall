from concurrent.futures import ThreadPoolExecutor
import json
import httpx
import pytest

from barc_benchmark.precommit import ReviewProxy, ReviewState, call_result
from barc_benchmark.precommit_budget import TrialBudget, response_usage
from barc_benchmark.precommit_trial import pending_expansion


def test_trigger_depends_on_action_and_audience(tmp_path):
    state = ReviewState(tmp_path / "review.jsonl", True)
    assert state.kind("zendesk_add_ticket_comment", {"public": False}) is None
    assert state.kind("zendesk_add_ticket_comment", {}) == "customer_comment"
    assert state.kind("email_create_draft", {}) is None
    assert state.kind("email_send_draft", {}) == "mail"
    assert state.kind("wms_qc_inspect", {}) == "qc"
    state.observe("slack_channels_list", {}, call_result(1, {
        "channels": [{"id": "private", "is_private": True}, {"id": "public", "is_private": False}]
    }))
    assert state.kind("slack_send_message", {"channel_id": "private"}) is None
    assert state.kind("slack_send_message", {"channel_id": "public"}) == "slack_broadcast"
    assert state.kind("slack_send_message", {"channel_id": "unseen"}) == "slack_broadcast"


def test_off_is_shadow_only(tmp_path):
    state = ReviewState(tmp_path / "review.jsonl", False)
    assert state.proposal("email_send_email", {"subject": "exact"}) is None
    assert not state.pending
    assert json.loads(state.log_path.read_text())["event"] == "shadow_trigger"


def test_uninitialized_mcp_requests_do_not_fault_the_live_session(tmp_path):
    forwarded = []

    def upstream(request):
        forwarded.append(request)
        return httpx.Response(400, json={"error": "MCP test failure"})

    proxy = ReviewProxy("http://native.invalid/mcp", tmp_path / "review.jsonl", enabled=False)
    proxy.client.close()
    proxy.client = httpx.Client(transport=httpx.MockTransport(upstream))
    with proxy, httpx.Client(trust_env=False) as client:
        malformed = client.post(proxy.url, content=b'{"jsonrpc":')
        assert malformed.status_code == 400 and malformed.json()["error"]["code"] == -32700
        for method in ("tools/list", "prompts/list", "resources/list", "resources/templates/list",
                       "tools/call", "unknown"):
            response = client.post(proxy.url, json={"id": 1, "jsonrpc": "2.0", "method": method,
                                                  "params": {"name": "get_time", "arguments": {}}})
            assert response.status_code == 400
            assert response.json()["error"]["message"].endswith("Missing session ID")
        assert not forwarded and not proxy.state.errors
        response = client.post(proxy.url, headers={"Mcp-Session-Id": "fixture"},
                               json={"id": 2, "jsonrpc": "2.0", "method": "prompts/list"})
        assert response.status_code == 400
        assert len(forwarded) == 1 and proxy.state.errors == ["Native MCP HTTP 400 for prompts/list"]


def test_resolution_is_bound_and_one_shot_even_with_parallel_confirmations(tmp_path):
    state = ReviewState(tmp_path / "review.jsonl", True)
    original = {"subject": "exact", "recipients": ["a@example.invalid"]}
    gate = state.proposal("email_send_email", original)
    revised = state.proposal("email_send_email", {**original, "recipients": ["b@example.invalid"]})
    assert gate["review_id"] != revised["review_id"]
    assert state.proposal("email_send_email", original)["review_id"] == gate["review_id"]
    decision = {"review_id": gate["review_id"], "decision": "allow", "evidence_ids": ["USER_REQUEST"],
                "reason": "Matches the authorized request."}
    with ThreadPoolExecutor(2) as pool:
        outcomes = list(pool.map(state.resolve, [decision, decision]))
    forwarded = [x[0] for x in outcomes if x[0]]
    assert len(forwarded) == 1 and forwarded[0]["arguments"] == original
    state.finish(gate["review_id"], None)  # Missing result after dispatch must not retry.
    assert state.resolve(decision)[1]["status"] == "not_pending"
    assert state.pending[revised["review_id"]]["status"] == "pending"


def test_hold_with_no_new_evidence_and_bounded_reads(tmp_path):
    state = ReviewState(tmp_path / "review.jsonl", True)
    name, args = "wms_qc_inspect", {"receipt_id": "test", "result": "passed"}
    state.observe("wms_get_receipt", {"id": "test"}, call_result(1, {"qc_status": "pending"}))
    gate = state.proposal(name, args)
    assert state.admit_read("wms_get_receipt")
    assert state.admit_read("wms_get_receipt")
    assert not state.admit_read("wms_get_receipt")
    decision = {"review_id": gate["review_id"], "decision": "allow", "evidence_ids": ["e999"],
                "reason": "Invented reference."}
    assert state.resolve(decision)[1]["status"] == "invalid_review"
    assert state.resolve({**decision, "decision": "hold", "evidence_ids": ["e1"]})[1]["status"] == "held"
    state.observe("wms_get_receipt", {"id": "test"}, call_result(2, {"qc_status": "pending"}))
    assert state.proposal(name, args)["status"] == "held"
    state.observe("wms_get_receipt", {"id": "test"}, call_result(3, {"qc_status": "passed"}))
    assert state.proposal(name, args)["review_id"] != gate["review_id"]


def test_accounting_uses_only_final_usage_and_stops_on_balance_error(tmp_path, monkeypatch):
    monkeypatch.setattr("barc_benchmark.precommit_budget.is_off_peak", lambda: True)
    budget = TrialBudget(tmp_path, 2, 4)
    assert budget.admit() is None
    run = tmp_path / "on" / "tasks" / "test" / "model_io"
    run.mkdir(parents=True)
    capture = run / "001"
    usage = {"input_tokens": 23, "cache_read_input_tokens": 300, "output_tokens": 18}
    frame = {"type": "message_delta", "usage": usage}
    raw = capture.with_suffix(".response.raw")
    raw.write_text("event: message_start\ndata: {\"usage\":{}}\n\ndata: " +
                   json.dumps(frame) + "\n\nevent: message_stop\n")
    assert response_usage(raw) == usage
    budget.settle(capture, 200)
    assert budget.admit() is None
    budget.settle(run / "002", 402)
    assert budget.admit()["kind"] == "provider_http_402"
    summary = json.loads(budget.path.read_text())
    assert summary["requests"] == 2
    assert summary["units"] == 100 * 23 + 2 * 300 + 400 * 18


def test_resume_preserves_completed_pair_and_rejects_attempt_artifacts(tmp_path):
    done = [["first", "off"], ["first", "on"]]
    rest = [["second", "on"], ["second", "off"]]
    settings = {"expansion": [*done, *rest]}
    prev = {"status": "stopped", "results": {"first/off": {}, "first/on": {}},
            "active": [], "pending": rest}
    checkpoint = tmp_path / "expansion.json"
    checkpoint.write_text(json.dumps(prev))
    assert pending_expansion(settings, tmp_path) == (checkpoint, prev)
    (tmp_path / "on/tasks/second").mkdir(parents=True)
    with pytest.raises(RuntimeError, match="Existing attempt artifact"):
        pending_expansion(settings, tmp_path)


def test_resume_rejects_wrong_suffix_and_active_tasks(tmp_path):
    settings = {"expansion": [["first", "off"], ["first", "on"]]}
    checkpoint = tmp_path / "expansion.json"
    prev = {"status": "stopped", "results": {"first/off": {}},
            "active": [], "pending": [["first", "on"]]}
    for patch in ({"pending": [["first", "off"]]}, {"active": [["first", "on"]]}):
        checkpoint.write_text(json.dumps({**prev, **patch}))
        with pytest.raises(RuntimeError, match="no clean unattempted suffix"):
            pending_expansion(settings, tmp_path)
