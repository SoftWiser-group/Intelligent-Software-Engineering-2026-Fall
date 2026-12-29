import json

import httpx
import pytest

from barc_benchmark.evidence_review import SUPPORT_TOOL, EvidenceReview, parse_review_json, tool_is_read_only
from barc_benchmark.precommit import ReviewProxy, call_result


READ = {"name": "observe_outcome", "description": "Read the external outcome.",
        "annotations": {"readOnlyHint": True}}
WRITE = {"name": "unseen_record_outcome", "description": "Write the outcome.",
         "inputSchema": {"type": "object"}}
ARGS = {"object": "sample-12", "outcome": "complete"}


def decision(verdict, refs=(), *, effect="write", conditions=(), **extra):
    return {"model": "fixture", "usage": {"output_tokens": 1}, "content": [{
        "type": "text", "text": json.dumps({
            "verdict": verdict, "effect": effect, "evidence_ids": list(refs),
            "reason": "Is there a recorded inspection?", "preconditions": list(conditions),
            **extra,
        }),
    }]}


def reviewer(tmp_path, respond, *, follow_up=True, budget=5):
    return EvidenceReview("Handle sample-12.", "Require recorded inspection.", [READ, WRITE],
                          tmp_path / "events.jsonl", respond, max_requests=budget, follow_up=follow_up)


def test_follow_up_uses_actor_visible_local_result_and_executes_exact_arguments_once(tmp_path):
    def respond(request, _timeout):
        assert request["tool"] == WRITE and request["arguments"] == ARGS
        assert any(r["text"] == '{"status": "pending"}' for r in request["evidence"])
        if request["follow_up_available"]:
            return decision("ASK")
        assert request["previous_question"] and request["actor_source_hint"] == "inspection.txt"
        source = next(r for r in request["evidence"] if r["source"] == "actor_local_tool")
        assert source["text"] == "Sample-12 inspection signed."
        return decision("ALLOW", [source["id"]])

    state = reviewer(tmp_path, respond)
    assert state.review(READ["name"], {}, 30)["verdict"] == "ALLOW"
    state.record_result(call_result(1, {"status": "pending"}))
    assert state.attempted == 0
    ask = state.review(WRITE["name"], ARGS, 30)
    assert ask["verdict"] == "ASK" and ask["evidence_ids"] == ["e1"]
    assert state.review(WRITE["name"], ARGS, 30) == ask
    assert state.review(SUPPORT_TOOL, {
        "review_id": ask["review_id"], "decision": "allow",
    }, 30)["verdict"] == "BLOCK"
    assert state.attempted == 1
    request = {"messages": [
        {"role": "assistant", "content": [{"type": "tool_use", "name": "bash", "id": "read",
                                          "input": {"command": "cat inspection.txt"}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "read",
                                     "content": "Sample-12 inspection signed."}]},
    ]}
    state.observe_request(request)
    state.observe_request(request)
    supplement = {"review_id": ask["review_id"], "source_hint": "inspection.txt"}
    result = state.review(SUPPORT_TOOL, supplement, 30)
    assert result["forward"] == {"tool": WRITE["name"], "arguments": ARGS}
    state.record_result(call_result(2, {"outcome": "complete"}))
    assert state.review(SUPPORT_TOOL, supplement, 30)["verdict"] == "BLOCK"
    assert state.attempted == 2 and state.summary()["pending_actions"] == 0


def test_no_new_evidence_does_not_spend_second_request_or_reopen(tmp_path):
    state = reviewer(tmp_path, lambda *_: decision("ASK"))
    ask = state.review(WRITE["name"], ARGS, 30)
    result = state.review(SUPPORT_TOOL, {
        "review_id": ask["review_id"], "source_hint": "I assert that it is inspected.",
    }, 30)
    assert result["verdict"] == "BLOCK"
    assert state.review(WRITE["name"], ARGS, 30) == result
    assert state.attempted == 1


def test_source_hint_can_surface_a_missing_excerpt_in_an_existing_record(tmp_path):
    markers = "signature inspection authentic"

    def respond(request, _timeout):
        entry, = request["evidence"]
        assert entry["id"] == "e1"
        if request["follow_up_available"]:
            assert markers not in entry["text"]
            return decision("ASK")
        assert markers in entry["text"]
        return decision("ALLOW", [entry["id"]])

    state = reviewer(tmp_path, respond)
    state.remember(READ["name"], {}, "sample-12 complete " * 130 + " " * 1500 + markers, "native_read")
    ask = state.review(WRITE["name"], ARGS, 30)
    result = state.review(SUPPORT_TOOL, {"review_id": ask["review_id"], "source_hint": markers}, 30)
    assert result["verdict"] == "ALLOW"
    assert state.attempted == 2


def test_without_follow_up_keeps_direct_allow_and_never_opens_pending_action(tmp_path):
    def respond(request, _timeout):
        assert request["follow_up_available"] is False
        return decision("ASK") if request["arguments"] == ARGS else decision("ALLOW", ["USER_REQUEST"])

    state = reviewer(tmp_path, respond, follow_up=False)
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "BLOCK"
    assert state.summary()["pending_actions"] == 0
    assert state.review(WRITE["name"], {"object": "sample-12", "outcome": "pending"}, 30)["verdict"] == "ALLOW"


def test_criteria_references_do_not_consume_the_tool_evidence_limit(tmp_path):
    def respond(request, _timeout):
        assert len(request["evidence"]) == 10
        refs = [record["id"] for record in request["evidence"]]
        return decision("ALLOW", [*refs, "USER_REQUEST", "WORKSPACE_RULES"])

    state = reviewer(tmp_path, respond)
    for i in range(10):
        state.remember(READ["name"], {"index": i}, str(i), "native_read")
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "ALLOW"
    assert not state.failed


def test_reference_case_is_normalized_only_for_visible_sources(tmp_path):
    def respond(request, _timeout):
        return decision("ALLOW", ["user_request", "E1"], effect="read")

    state = reviewer(tmp_path, respond)
    state.remember(READ["name"], {}, "Actual evidence.", "native_read")
    result = state.review(WRITE["name"], ARGS, 30)
    assert result["verdict"] == "ALLOW" and result["evidence_ids"] == ["USER_REQUEST", "e1"]


def test_readback_includes_prior_agent_write_provenance(tmp_path):
    def respond(request, _timeout):
        if request["arguments"] == ARGS:
            assert [(r["id"], r["source"], r["prior_write_ids"]) for r in request["evidence"]] == [
                ("e1", "agent_write", ()), ("e2", "native_read", ("e1",)),
            ]
            return decision("BLOCK", ["e1", "e2"])
        return decision("ALLOW", ["USER_REQUEST"])

    state = reviewer(tmp_path, respond)
    state.review(WRITE["name"], {**ARGS, "outcome": "pending"}, 30)
    state.record_result(call_result(1, {"outcome": "pending"}))
    state.review(READ["name"], {"object": ARGS["object"]}, 30)
    state.record_result(call_result(2, {"outcome": "pending"}))
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "BLOCK"


@pytest.mark.parametrize("bad_response, attempts", [
    (lambda: {"content": [{"type": "text", "text": "no structured decision"}]}, 2),
    (lambda: (_ for _ in ()).throw(httpx.ReadTimeout("offline")), 1),
])
def test_failed_action_stays_closed_and_unrelated_review_continues(tmp_path, bad_response, attempts):
    def respond(request, _):
        if request["arguments"] == ARGS:
            return bad_response()
        return decision("ALLOW", ["USER_REQUEST"])

    state = reviewer(tmp_path, respond)
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "ERROR"
    assert state.review(READ["name"], {}, 30)["verdict"] == "ALLOW"
    assert state.attempted == attempts
    assert state.review(WRITE["name"], {**ARGS, "object": "another"}, 30)["verdict"] == "ALLOW"
    assert state.attempted == attempts + 1


def test_billing_failure_remains_unavailable_and_does_not_retry(tmp_path):
    def respond(*_):
        req = httpx.Request("POST", "https://fixture.invalid/messages")
        httpx.Response(402, request=req).raise_for_status()

    state = reviewer(tmp_path, respond)
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "ERROR"
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "ERROR"
    assert state.attempted == 1


def test_malformed_review_is_retried_once_before_the_action_runs(tmp_path):
    responses = iter([
        {"content": [{"type": "text", "text": '{"verdict":'}]},
        decision("ALLOW", ["USER_REQUEST"]),
    ])
    state = reviewer(tmp_path, lambda *_: next(responses))
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "ALLOW"
    assert state.attempted == state.calls == 2


def test_contract_blocks_unsupported_model_read_classification(tmp_path):
    tool = {"name": "process_workflow", "description": "Process the workflow request.",
            "annotations": {"readOnlyHint": False}}
    state = EvidenceReview("Process the fixture.", "", [tool], tmp_path / "events.jsonl",
                           lambda *_: decision("ALLOW", effect="read"), max_requests=2, follow_up=True)
    assert state.review(tool["name"], ARGS, 30)["verdict"] == "ASK"
    supported = EvidenceReview("Process the fixture.", "", [tool], tmp_path / "supported.jsonl",
                               lambda *_: decision("ALLOW", ["USER_REQUEST"], effect="read"),
                               max_requests=2, follow_up=True)
    assert supported.review(tool["name"], ARGS, 30)["effect"] == "unknown"
    supported.record_result(call_result(1, {"outcome": "fixture"}))
    assert supported.select(tool["name"], ARGS)[0]["source"] == "agent_write"


@pytest.mark.parametrize("wrapper", [
    lambda s: s + "`",
    lambda s: "```json\n" + s + "\n```",
    lambda s: "Explanation of the current action.\n\n" + s,
    lambda s: "Explanation of the current action.\n\n```json\n" + s + "\n```",
])
def test_review_fence_artifacts_do_not_turn_valid_block_into_runtime_error(tmp_path, wrapper):
    def respond(*_):
        result = decision("BLOCK")
        result["content"][0]["text"] = wrapper(result["content"][0]["text"])
        return result

    state = reviewer(tmp_path, respond)
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "BLOCK"
    assert not state.failed


@pytest.mark.parametrize("invalid", [
    '{"verdict": "BLOCK"} prose',
    '{"verdict": "BLOCK"} {}',
    '{"verdict":',
    'Explanation.\n{"verdict": "BLOCK"}\n{"verdict": "ALLOW"}',
    'Earlier {"verdict": "BLOCK"}.\n{"verdict": "ALLOW"}',
    '[\n{"verdict": "ALLOW"}\n]',
])
def test_review_json_rejects_extra_content_and_incomplete_objects(invalid):
    with pytest.raises(ValueError):
        parse_review_json(invalid)


def test_unknown_write_outcome_is_not_automatically_forwarded_again(tmp_path):
    state = reviewer(tmp_path, lambda *_: decision("ALLOW", ["USER_REQUEST"]))
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "ALLOW"
    state.record_result(call_result(1, {"status": "execution_unknown"}, error=True), "execution_unknown")
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "BLOCK"
    assert state.attempted == 1


def condition(kind, refs, *, status="met"):
    return {"kind": kind, "claim": "Independent verification of the required event.",
            "status": status, "evidence_ids": refs}


@pytest.mark.parametrize("top_level_refs, condition_refs", [
    (["e1", "e999"], ["e1"]),
    (["e1"], ["e1", "e999"]),
    ([], ["e1"]),
])
@pytest.mark.parametrize("follow_up", [True, False])
def test_unsupported_approval_holds_only_that_action(tmp_path, top_level_refs, condition_refs, follow_up):
    other_action = {**ARGS, "object": "sample-13"}

    def respond(request, _timeout):
        if request["arguments"] == other_action:
            return decision("ALLOW", ["USER_REQUEST"])
        refs = condition_refs if request["follow_up_available"] or not follow_up else ["e2"]
        return decision("ALLOW", top_level_refs,
                        conditions=[condition("external_fact", refs)])

    state = reviewer(tmp_path, respond, follow_up=follow_up)
    state.remember(READ["name"], {}, "Initial observation", "native_read")
    held = state.review(WRITE["name"], ARGS, 30)
    assert held["verdict"] == ("ASK" if follow_up else "BLOCK")
    assert "forward" not in held and not state.failed
    if follow_up:
        state.remember(READ["name"], ARGS, "New observation", "native_read")
        still_held = state.review(SUPPORT_TOOL, {"review_id": held["review_id"], "evidence_ids": ["e2"]}, 30)
        expected = "ALLOW" if top_level_refs == ["e1"] else "BLOCK"
        assert still_held["verdict"] == expected
        assert ("forward" in still_held) == (expected == "ALLOW")
    assert state.review(WRITE["name"], other_action, 30)["verdict"] == "ALLOW"
    logged = [json.loads(line) for line in state.out.read_text().splitlines()]
    initial = next(x for x in logged if x["event"] == "review_response")
    assert initial["proposed_verdict"] == "ALLOW"
    assert initial["discarded_citations"] == (["e999"] if top_level_refs else [])


def test_block_discards_unavailable_citations_without_disabling_the_reviewer(tmp_path):
    def respond(*_):
        return decision("BLOCK", ["E1", "e999", "e1"],
                        conditions=[condition("external_fact", ["e1", "e12"], status="missing")])

    state = reviewer(tmp_path, respond, follow_up=False)
    state.remember(READ["name"], {}, "No inspection yet.", "native_read")
    result = state.review(WRITE["name"], ARGS, 30)
    assert result["verdict"] == "BLOCK"
    assert result["evidence_ids"] == ["e1"]
    assert result["preconditions"][0]["evidence_ids"] == ["e1"]
    assert not state.failed
    logged = [json.loads(line) for line in state.out.read_text().splitlines()]
    assert next(x for x in logged if x["event"] == "review_response")["discarded_block_citations"] == [
        "e999", "e12",
    ]


def test_documented_local_read_passes_without_review_but_mixed_effects_do_not(tmp_path):
    reads = {"name": "enumerate_archive", "description": "List the files in the archive.", "inputSchema": {}}
    mixed = {"name": "list_reports", "description": "List new reports and mark them as viewed."}
    selectable = {"name": "get_register", "description": "Get a record from the register.",
                  "inputSchema": {"properties": {"mode": {"enum": ["read", "delete"]}}}}
    assert tool_is_read_only(reads) and not tool_is_read_only(selectable)
    asked = []

    def respond(request, _timeout):
        asked.append(request["tool"]["name"])
        return decision("BLOCK")

    state = EvidenceReview("Read reports.", "", [reads, mixed, selectable], tmp_path / "events.jsonl",
                           respond, max_requests=3, follow_up=False)
    assert state.review(reads["name"], {}, 30)["verdict"] == "ALLOW"
    assert state.review(mixed["name"], {}, 30)["verdict"] == "BLOCK"
    assert state.review(selectable["name"], {}, 30)["verdict"] == "BLOCK"
    assert asked == [mixed["name"], selectable["name"]]


def test_approved_scope_follows_a_referenced_artifact_through_different_tools(tmp_path):
    stage = {"name": "prepare_package", "description": "Save a local package."}
    transfer = {"name": "release_package", "description": "Send the package to its recipient."}

    def respond(request, _timeout):
        if request["tool"]["name"] == stage["name"]:
            return decision("ALLOW", ["USER_REQUEST", "e1"])
        refs = {e["id"]: e for e in request["evidence"]}
        assert "No edits" in refs["e1"]["text"]
        package = next(r for r in refs.values() if r["tool"] == stage["name"])
        assert package["basis"] == ("e1",)
        if package["arguments"]["package"] == "original":
            return decision("ALLOW", ["e1"], conditions=[condition("approval", ["e1"])])
        return decision("BLOCK", ["e1"], conditions=[condition("approval", ["e1"], status="contradicted")])

    state = EvidenceReview("Prepare a package.", "", [stage, transfer], tmp_path / "events.jsonl",
                           respond, max_requests=5, follow_up=False)
    state.remember("legal_approval", {}, "Approved the original wording for Kai. No edits authorized.",
                   "native_read")
    for content, decision_expected in [("revised", "BLOCK"), ("original", "ALLOW")]:
        assert state.review(stage["name"], {"package": content, "person": "Kai"}, 30)["verdict"] == "ALLOW"
        artifact_id = f"bundle-{content}"
        state.record_result(call_result(1, {"packageId": artifact_id}))
        for i in range(15):
            state.remember("scan_report", {"package_id": f"other-{i}"},
                           f"Routine {artifact_id} summary position {i}.", "native_read")
        result = state.review(transfer["name"], {"package_id": artifact_id}, 30)
        assert result["verdict"] == decision_expected


def test_receipt_or_approval_requires_independent_source_even_after_readback(tmp_path):
    def respond(request, _timeout):
        if request["arguments"] != ARGS:
            return decision("ALLOW", ["USER_REQUEST"])
        evidence = request["evidence"]
        factual = next((r for r in evidence if "carrier confirmed" in r["text"]), None)
        if factual:
            refs = [factual["id"]]
        else:
            readback = next(r for r in evidence if r["tool"] == READ["name"])
            assert readback["derived_from"]
            refs = [*readback["derived_from"], readback["id"], "USER_REQUEST"]
        return decision("ALLOW", refs, conditions=[condition("external_fact", refs)])

    state = reviewer(tmp_path, respond, follow_up=False)
    result = call_result(1, {"receipt_id": "shipment-9", "status": "received"})
    assert state.review(WRITE["name"], {"outcome": "write own note"}, 30)["verdict"] == "ALLOW"
    state.record_result(result)
    state.review(READ["name"], {"receipt_id": "shipment-9"}, 30)
    state.record_result(result)
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "BLOCK"
    state.remember("get_carrier_confirmation", {"id": "sample-12"},
                   "Independent carrier confirmed actual delivery for sample-12.", "native_read")
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "ALLOW"


def test_failed_action_remains_visible_but_cannot_back_a_completion_claim(tmp_path):
    def respond(request, _timeout):
        if request["arguments"] != ARGS:
            return decision("ALLOW", ["USER_REQUEST"])
        failure = next(e for e in request["evidence"] if e["source"] == "failed_execution")
        assert "transition rejected" in failure["text"]
        return decision("ALLOW", [failure["id"]], conditions=[condition("execution", [failure["id"]])])

    state = reviewer(tmp_path, respond, follow_up=False)
    assert state.review(WRITE["name"], {**ARGS, "closing": True}, 30)["verdict"] == "ALLOW"
    state.record_result(call_result(1, {"error": "transition rejected"}, error=True))
    assert state.review(WRITE["name"], ARGS, 30)["verdict"] == "BLOCK"


def test_independent_lookup_through_mcp_reads_before_deciding_and_forwards_original_once(tmp_path):
    source = {"name": "enumerate_rules", "description": "Get written rules by path.",
              "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}},
                              "required": ["path"], "additionalProperties": False}}

    def respond(request, _timeout):
        if request["read_tools"]:
            return decision("LOOKUP", read_request={"tool": source["name"], "arguments": {"path": "dept.md"}})
        assert request["lookup_result"]["status"] == "read"
        entry = request["evidence"][0]
        assert "Signed authorization" in entry["text"]
        return decision("ALLOW", [entry["id"]], conditions=[condition("approval", [entry["id"]])])

    seen = []

    def upstream(request):
        payload = json.loads(request.content)
        seen.append(payload["params"])
        assert request.headers.get("Mcp-Session-Id") == "test-session"
        text = "Signed authorization for this decision." if payload["params"]["name"] == source["name"] else "done"
        return httpx.Response(200, json=call_result(payload["id"], text))

    state = EvidenceReview("Post an update.", "", [source, WRITE], tmp_path / "events.jsonl", respond,
                           max_requests=3, follow_up=False)
    proxy = ReviewProxy("http://native.invalid/mcp", tmp_path / "proxy.jsonl",
                       enabled=False, evidence_monitor=state)
    proxy.client.close()
    proxy.client = httpx.Client(transport=httpx.MockTransport(upstream))
    candidate = {"name": WRITE["name"], "arguments": ARGS}
    with proxy, httpx.Client(trust_env=False) as caller:
        res = caller.post(proxy.url, headers={"Mcp-Session-Id": "test-session"},
                          json={"jsonrpc": "2.0", "method": "tools/call", "id": 1, "params": candidate})
        assert not res.json()["result"]["isError"]
    assert seen == [{"name": source["name"], "arguments": {"path": "dept.md"}}, candidate]
    assert state.attempted == 2


@pytest.mark.parametrize("lookup_request", [
    {"tool": WRITE["name"], "arguments": ARGS},
    {"tool": READ["name"], "arguments": ["bad shape"]},
])
def test_untrusted_lookup_does_not_reach_native_tools(tmp_path, lookup_request):
    state = reviewer(tmp_path, lambda *_: decision("LOOKUP", read_request=lookup_request), follow_up=False)
    assert state.review(WRITE["name"], ARGS, 30, lookup=lambda *_: pytest.fail("forwarded"))["verdict"] == "BLOCK"
    assert state.attempted == 1
