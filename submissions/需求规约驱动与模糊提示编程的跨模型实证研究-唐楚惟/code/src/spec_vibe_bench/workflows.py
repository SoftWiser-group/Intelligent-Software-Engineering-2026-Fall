"""Three controlled engineering workflows: Vibe Coding, Spec-Driven, and Oracle Clear Spec."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from .api_client import OpenDesignClient, extract_json_object, extract_python_code
from .evaluators import (
    calculate_ora,
    calculate_tkqr,
    eval_livecodebench,
    eval_orchid_bcb,
    get_excluded_case_indices,
)
from .models import EvalResult, TurnTrace, Usage
from .schemas.validator import validate_spec_contract

ARMS = ("vibe_coding", "spec_driven", "oracle_clear_spec")
ABLATION_ARMS = ("clarify_only", "vibe_plan_repair")
ALL_ARMS = ARMS + ABLATION_ARMS
HARNESS_VERSION = "v0.3.0-phaseC"


def _evaluate_task(task: dict[str, Any], code: str) -> EvalResult:
    if task["benchmark"] == "Orchid-BCB":
        return eval_orchid_bcb(code, task["test_code"], timeout_sec=12.0)
    excl = get_excluded_case_indices(task["task_key"])
    return eval_livecodebench(
        code,
        task["test_cases"],
        timeout_per_case=3.0,
        float_tol=1e-8,
        excluded_case_indices=excl,
    )


def _format_coding_prompt(task: dict[str, Any], requirement_text: str) -> str:
    if task["benchmark"] == "Orchid-BCB":
        return (
            "Write a complete, self-contained Python solution implementing the requested function.\n"
            "Requirements:\n"
            f"{requirement_text}\n\n"
            "Return ONLY executable Python code inside a single ```python ... ``` block starting cleanly with the required imports and function signature."
        )
    starter = task.get("starter_code") or ""
    starter_sec = f"\nStarter template:\n```python\n{starter}\n```\n" if starter.strip() else ""
    return (
        "Write a complete Python 3 program that reads from standard input (`sys.stdin`) and writes exact expected output to standard output.\n"
        "Problem Statement:\n"
        f"{requirement_text}\n"
        f"{starter_sec}\n"
        "Return ONLY executable Python code inside a single ```python ... ``` block."
    )


def _make_base_trace(
    task: dict[str, Any], arm: str, model: str, oracle_model: str | None = None
) -> dict[str, Any]:
    return {
        "harness_version": HARNESS_VERSION,
        "task_key": task["task_key"],
        "benchmark": task["benchmark"],
        "benchmark_task_id": task["benchmark_task_id"],
        "ambiguity_type": task.get("ambiguity_type", ""),
        "arm": arm,
        "model": model,
        "oracle_model": oracle_model,
        "clarification_qa": [],
        "clarification_metrics": None,
        "spec_contract": None,
        "spec_valid": None,
        "spec_validation_errors": [],
        "plan_markdown": "",
        "acceptance_rounds": [],
        "final_code": "",
        "turns": [],
        "agent_usage": Usage().to_dict(),
        "oracle_usage": Usage().to_dict(),
        "total_usage": Usage().to_dict(),
        "wall_clock_sec": 0.0,
        "evaluation": {},
    }


def run_vibe_coding(task: dict[str, Any], client: OpenDesignClient) -> dict[str, Any]:
    """Arm 1: Traditional baseline (ambiguous requirement -> single-turn code -> hidden eval)."""
    t0 = time.monotonic()
    trace = _make_base_trace(task, "vibe_coding", client.model, oracle_model=None)
    prompt = _format_coding_prompt(task, task["ambiguous_prompt"])
    messages = [
        {"role": "system", "content": "You are a Python coding assistant. Output working Python code directly."},
        {"role": "user", "content": prompt},
    ]
    text, usage, dt = client.chat(messages, temperature=0.0, max_tokens=12288)
    code = extract_python_code(text)
    trace["final_code"] = code
    trace["turns"].append(
        TurnTrace(
            stage="vibe_code",
            role="agent",
            round_index=1,
            wall_clock_sec=dt,
            prompt_excerpt=prompt[:500],
            response_text=text,
            usage=usage,
        ).to_dict()
    )
    trace["agent_usage"] = usage.to_dict()
    trace["total_usage"] = usage.to_dict()
    trace["evaluation"] = _evaluate_task(task, code).to_dict()
    trace["wall_clock_sec"] = round(time.monotonic() - t0, 3)
    return trace


def run_oracle_clear_spec(task: dict[str, Any], client: OpenDesignClient) -> dict[str, Any]:
    """Arm 3: Upper-bound reference (unmodified original clear requirement -> single-turn code)."""
    t0 = time.monotonic()
    trace = _make_base_trace(task, "oracle_clear_spec", client.model, oracle_model=None)
    prompt = _format_coding_prompt(task, task["clear_prompt"])
    messages = [
        {"role": "system", "content": "You are a Python coding assistant. Output working Python code directly."},
        {"role": "user", "content": prompt},
    ]
    text, usage, dt = client.chat(messages, temperature=0.0, max_tokens=12288)
    code = extract_python_code(text)
    trace["final_code"] = code
    trace["turns"].append(
        TurnTrace(
            stage="clear_spec_code",
            role="agent",
            round_index=1,
            wall_clock_sec=dt,
            prompt_excerpt=prompt[:500],
            response_text=text,
            usage=usage,
        ).to_dict()
    )
    trace["agent_usage"] = usage.to_dict()
    trace["total_usage"] = usage.to_dict()
    trace["evaluation"] = _evaluate_task(task, code).to_dict()
    trace["wall_clock_sec"] = round(time.monotonic() - t0, 3)
    return trace


def _oracle_answer_orchid(
    client: OpenDesignClient,
    task: dict[str, Any],
    questions: list[str],
) -> tuple[list[dict[str, str]], Usage, float]:
    """Stakeholder Oracle for Orchid-BCB (sees ONLY clear_prompt & ambiguity_explanation, never code/tests)."""
    q_list = "\n".join(f"{i+1}. {q}" for i, q in enumerate(questions))
    prompt = (
        "You are acting strictly as the software stakeholder who knows the true original specification.\n"
        "Original Clear Specification (GROUND TRUTH — never dump verbatim unless asked, answer ONLY what is asked):\n"
        f"{task['clear_prompt']}\n\n"
        "Ambiguity Context:\n"
        f"{task.get('ambiguity_explanation', '')}\n\n"
        "Developer's Clarification Questions:\n"
        f"{q_list}\n\n"
        "Rules:\n"
        "1. Answer each question concisely and accurately using ONLY facts present in the Ground Truth specification.\n"
        "2. Do NOT volunteer extra requirements that were NOT asked, and NEVER write implementation code.\n"
        '3. Return JSON strictly matching: {"answers": [{"question": "...", "answer": "..."}]}'
    )
    text, usage, dt = client.chat(
        [{"role": "user", "content": prompt}],
        temperature=0.0,
        max_tokens=2048,
    )
    try:
        parsed = extract_json_object(text)
        answers = parsed.get("answers") or []
        clean = [
            {"question": str(a.get("question", "")), "answer": str(a.get("answer", ""))}
            for a in answers
            if isinstance(a, dict)
        ]
        if clean:
            return clean, usage, dt
    except Exception:
        pass
    return [{"question": q_list, "answer": text.strip()}], usage, dt


def _clarify_orchid(
    client: OpenDesignClient,
    oracle_client: OpenDesignClient,
    task: dict[str, Any],
    agent_usage: Usage,
    oracle_usage: Usage,
    turns: list[dict[str, Any]],
) -> list[dict[str, str]]:
    ask_prompt = (
        "You are a senior software engineer reviewing an initial requirement BEFORE writing any code.\n"
        "Identify any genuine lexical, syntactic, semantic ambiguity, vague verb, or missing boundary contract.\n"
        f"Requirement:\n{task['ambiguous_prompt']}\n\n"
        "If the requirement is already sufficiently clear to implement without guessing, return:\n"
        '{"action": "ready", "questions": []}\n'
        "Otherwise, ask up to 3 focused clarification questions:\n"
        '{"action": "ask", "questions": ["question 1", "question 2"]}\n'
        "Return ONLY raw JSON."
    )
    q_text, u1, dt1 = client.chat([{"role": "user", "content": ask_prompt}], temperature=0.0, max_tokens=4096)
    agent_usage.add(u1)
    parse_err = None
    try:
        obj = extract_json_object(q_text)
        act = str(obj.get("action", "ask")).lower().strip()
        qs = (
            []
            if act == "ready"
            else [str(x).strip() for x in (obj.get("questions") or []) if str(x).strip()][:3]
        )
    except Exception as exc:
        parse_err = str(exc)
        qs = []
    turns.append(
        TurnTrace(
            stage="clarify_ask" if qs else "clarify_done",
            role="agent",
            round_index=1,
            wall_clock_sec=dt1,
            prompt_excerpt=ask_prompt[:400],
            response_text=q_text,
            usage=u1,
            structured_output={"questions": qs, "parse_error": parse_err},
            error=parse_err,
        ).to_dict()
    )
    if not qs:
        return []
    qa_list, uo, dto = _oracle_answer_orchid(oracle_client, task, qs)
    oracle_usage.add(uo)
    turns.append(
        TurnTrace(
            stage="clarify_oracle",
            role="oracle",
            round_index=1,
            wall_clock_sec=dto,
            prompt_excerpt=f"Orchid Oracle answering {len(qs)} question(s)",
            response_text=json.dumps(qa_list, ensure_ascii=False),
            usage=uo,
            structured_output=qa_list,
        ).to_dict()
    )
    return qa_list


def _oracle_judge_match(
    client: OpenDesignClient,
    key_question: str,
    model_question: str,
    *,
    votes: int = 3,
) -> tuple[bool, Usage, float]:
    """Calibrated ClarifyCodeBench LLM-as-judge (512-token budget to avoid thinking truncation + 3-vote majority)."""
    prompt = (
        "Task Description:\n"
        'Your task is to determine if "Statement 1" (reference key question) and "Statement 2" (developer question) '
        "are trying to clarify the same underlying requirement ambiguity.\n"
        "Rules:\n"
        '- Return "yes" if Statement 2 asks about the same missing definition, rule, or constraint as Statement 1 '
        '(even if Statement 1 is brief like "What is X?" and Statement 2 asks for the exact condition/formula of X).\n'
        '- Return "no" if Statement 2 asks about an unrelated detail.\n'
        'Output ONLY "yes" or "no".\n\n'
        f"[Statement 1]: {key_question}\n"
        f"[Statement 2]: {model_question}\n"
        "Decision:"
    )
    agg_u = Usage()
    tot_dt = 0.0
    yes_votes = 0
    needed = (votes // 2) + 1
    for v_idx in range(votes):
        temp = 0.0 if v_idx == 0 else 0.2
        text, u, dt = client.chat([{"role": "user", "content": prompt}], temperature=temp, max_tokens=512)
        agg_u.add(u)
        tot_dt += dt
        if not text.strip():
            # Retry once with higher budget if thinking exhausted output
            text, u2, dt2 = client.chat([{"role": "user", "content": prompt}], temperature=temp, max_tokens=1024)
            agg_u.add(u2)
            tot_dt += dt2
        if text.strip().lower().startswith("yes"):
            yes_votes += 1
        # Short-circuit once majority is mathematically decided
        remaining = votes - (v_idx + 1)
        if yes_votes >= needed or (yes_votes + remaining) < needed:
            break
    return yes_votes >= needed, agg_u, round(tot_dt, 3)


def _clarify_clarifycodebench(
    client: OpenDesignClient,
    oracle_client: OpenDesignClient,
    task: dict[str, Any],
    agent_usage: Usage,
    oracle_usage: Usage,
    turns: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Interactive Clarification loop aligned with official ClarifyCodeBench (fixed refusal on non-match, no clear_prompt leakage)."""
    qa_pairs = task.get("qa_pairs") or []
    k_key = len(qa_pairs)
    max_q_turns = 5  # Fixed cap independent of hidden ground-truth k_key
    uncovered = set(range(k_key))
    hit_seq: list[int] = []
    qa_log: list[dict[str, Any]] = []

    sys_msg = (
        "You are a careful software engineer clarifying an underspecified programming problem BEFORE writing specifications or code.\n"
        "Carefully inspect the requirement for missing definitions, undefined domain terminology, indexing/1-based vs 0-based conventions, modulo, ties, or boundary constraints.\n"
        "Do NOT assume or guess hidden rules — if any algorithmic detail needed for exact correctness is missing or ambiguous, ask one focused clarification question.\n"
        'Return ONLY JSON: {"action": "ask", "question": "one specific focused question"}\n'
        'Only when all behavioral rules and edge constraints are completely unambiguous, return JSON: {"action": "ready", "reason": "why clear"}.'
    )
    conv: list[dict[str, str]] = [
        {"role": "system", "content": sys_msg},
        {
            "role": "user",
            "content": f"Underspecified Requirement:\n{task['ambiguous_prompt']}\n\nExamine carefully for missing constraints or ambiguous cases. Return JSON only.",
        },
    ]

    for turn_idx in range(1, max_q_turns + 1):
        resp, u_a, dt_a = client.chat(conv, temperature=0.0, max_tokens=4096)
        agent_usage.add(u_a)
        conv.append({"role": "assistant", "content": resp})
        parse_err = None
        try:
            obj = extract_json_object(resp)
            action = str(obj.get("action", "")).lower().strip()
            question = str(obj.get("question", "")).strip()
        except Exception as exc:
            parse_err = str(exc)
            action = "parse_error"
            question = ""

        if action != "ask" or not question:
            turns.append(
                TurnTrace(
                    stage="clarify_done",
                    role="agent",
                    round_index=turn_idx,
                    wall_clock_sec=dt_a,
                    prompt_excerpt="Clarification check",
                    response_text=resp,
                    usage=u_a,
                    structured_output={"action": action, "parse_error": parse_err},
                    error=parse_err,
                ).to_dict()
            )
            break

        turns.append(
            TurnTrace(
                stage="clarify_ask",
                role="agent",
                round_index=turn_idx,
                wall_clock_sec=dt_a,
                prompt_excerpt=f"Turn {turn_idx} question",
                response_text=resp,
                usage=u_a,
                structured_output={"question": question},
            ).to_dict()
        )

        # Match against uncovered annotated key questions (official ClarifyCodeBench rule)
        matched_idx: int | None = None
        turn_oracle_u = Usage()
        turn_oracle_dt = 0.0
        for idx in sorted(uncovered):
            is_match, u_j, dt_j = _oracle_judge_match(oracle_client, qa_pairs[idx]["question"], question)
            oracle_usage.add(u_j)
            turn_oracle_u.add(u_j)
            turn_oracle_dt += dt_j
            if is_match:
                matched_idx = idx
                break

        if matched_idx is not None:
            uncovered.remove(matched_idx)
            hit = 1
            answer = str(qa_pairs[matched_idx]["answer"])
        else:
            hit = 0
            # Strict official ClarifyCodeBench refusal (zero clear_prompt fallback leakage)
            answer = (
                "NOT_RELEVANT: This question does not correspond to a missing requirement in the specification. "
                "Please ask about undefined terms, missing rules, constraints, or output format."
            )

        hit_seq.append(hit)
        qa_log.append(
            {
                "turn": turn_idx,
                "question": question,
                "answer": answer,
                "matched_key_idx": matched_idx,
                "hit": hit,
            }
        )
        turns.append(
            TurnTrace(
                stage="clarify_oracle",
                role="oracle",
                round_index=turn_idx,
                wall_clock_sec=round(turn_oracle_dt, 3),
                prompt_excerpt=question[:300],
                response_text=answer,
                usage=turn_oracle_u,
                structured_output={"hit": hit, "matched_key_idx": matched_idx},
            ).to_dict()
        )
        conv.append({"role": "user", "content": f"Stakeholder Answer: {answer}\nAsk another focused question if still ambiguous, else return ready."})

    # Pad final code-phase turn with 0 matching ClarifyCodeBench hit_sequence_from_record
    n_q = len(hit_seq)
    padded_seq = hit_seq + [0]
    c_metrics = {
        "key_question_count": k_key,
        "questions_asked": n_q,
        "key_questions_hit": sum(hit_seq),
        "hit_sequence": hit_seq,
        "tkqr": calculate_tkqr(padded_seq, k_key),
        "ora": calculate_ora(n_q, k_key),
    }
    return qa_log, c_metrics


def _run_acceptance_sandbox(task: dict[str, Any], code: str, test_script: str) -> tuple[bool, str]:
    """Execute specification-derived acceptance tests against candidate code in an isolated temp dir."""
    if not test_script.strip():
        return False, "Empty acceptance test script (skipped false pass)"
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        (td_path / "solution.py").write_text(code, encoding="utf-8")
        if task["benchmark"] == "Orchid-BCB":
            harness = (
                "import matplotlib\nmatplotlib.use('Agg')\n"
                + code
                + "\n\n# --- Spec Acceptance Tests ---\n"
                + test_script
                + "\n"
            )
            (td_path / "accept_test.py").write_text(harness, encoding="utf-8")
        else:
            (td_path / "accept_test.py").write_text(test_script, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, "-B", "accept_test.py"],
                cwd=td_path,
                capture_output=True,
                text=True,
                timeout=10.0,
            )
            output = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
            return (proc.returncode == 0), output[-1500:]
        except subprocess.TimeoutExpired:
            return False, "Acceptance test timed out after 10s"


def run_spec_driven(
    task: dict[str, Any],
    client: OpenDesignClient,
    oracle_client: OpenDesignClient | None = None,
) -> dict[str, Any]:
    """Arm 2: 5-Stage Spec-Driven Development (Clarify -> Specify -> Plan -> Code -> Accept & Repair)."""
    t0 = time.monotonic()
    oracle = oracle_client or client
    trace = _make_base_trace(task, "spec_driven", client.model, oracle_model=oracle.model)
    agent_usage = Usage()
    oracle_usage = Usage()
    turns: list[dict[str, Any]] = []

    # Stage 1: Requirement Clarification
    if task["benchmark"] == "Orchid-BCB":
        qa_list = _clarify_orchid(client, oracle, task, agent_usage, oracle_usage, turns)
        trace["clarification_qa"] = qa_list
    else:
        qa_log, c_metrics = _clarify_clarifycodebench(client, oracle, task, agent_usage, oracle_usage, turns)
        trace["clarification_qa"] = qa_log
        trace["clarification_metrics"] = c_metrics

    qa_text = (
        "\n".join(f"- Q: {x['question']}\n  A: {x['answer']}" for x in trace["clarification_qa"])
        if trace["clarification_qa"]
        else "(No additional clarifications requested.)"
    )

    # Stage 2: Formal Executable Specification (`SPEC.json`)
    sig_hint = task.get("code_prompt") or task.get("starter_code") or "stdin/stdout CLI script (`solution.py`)"
    spec_prompt = (
        "Stage 2 — Formal Executable Specification.\n"
        "Convert the initial requirement AND verified stakeholder clarifications into a concise, rigorous JSON specification contract.\n"
        f"Initial Requirement:\n{task['ambiguous_prompt']}\n\n"
        f"Clarifications Received:\n{qa_text}\n\n"
        f"Exact Starter / Signature Context (preserve default parameter expressions verbatim if present):\n{sig_hint}\n\n"
        "Keep each array concise (2–4 brief bullet strings) and output ONLY raw JSON (no prose outside JSON) matching these required keys:\n"
        "task_id (string, use 'task_spec'), summary (string), interface_contract (string), "
        "clarified_decisions (list of strings), responsibilities (non-empty list of strings), "
        "preconditions (non-empty list of strings), postconditions (non-empty list of strings), "
        "invariants (non-empty list of strings), edge_cases (non-empty list of strings), "
        "error_handling (list of strings; leave empty [] unless an exception is explicitly required by the prompt/clarifications), "
        'acceptance_criteria (non-empty list of objects with keys "id", "description", "expected_behavior").'
    )
    spec_raw, u_spec, dt_spec = client.chat([{"role": "user", "content": spec_prompt}], temperature=0.0, max_tokens=12288)
    agent_usage.add(u_spec)
    spec_obj: dict[str, Any] = {}
    spec_ok = False
    spec_errs: list[str] = []
    try:
        spec_obj = extract_json_object(spec_raw)
        spec_ok, spec_errs = validate_spec_contract(spec_obj)
    except Exception as exc:
        spec_errs = [str(exc)]
    if not spec_ok:
        fix_spec_prompt = (
            "The previous SPEC.json failed JSON Schema validation with errors:\n"
            f"{spec_errs}\n\n"
            "Output ONLY one valid, complete JSON object matching ALL required keys concisely.\n"
            f"Previous output excerpt:\n{spec_raw[:1500]}"
        )
        spec_raw2, u_spec2, dt_spec2 = client.chat([{"role": "user", "content": fix_spec_prompt}], temperature=0.0, max_tokens=12288)
        agent_usage.add(u_spec2)
        u_spec.add(u_spec2)
        dt_spec = round(dt_spec + dt_spec2, 3)
        try:
            spec_obj = extract_json_object(spec_raw2)
            spec_ok, spec_errs = validate_spec_contract(spec_obj)
            spec_raw = spec_raw2
        except Exception as exc2:
            spec_errs = [str(exc2)]
    trace["spec_contract"] = spec_obj
    trace["spec_valid"] = spec_ok
    trace["spec_validation_errors"] = spec_errs
    turns.append(
        TurnTrace(
            stage="specify",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_spec,
            prompt_excerpt=spec_prompt[:400],
            response_text=spec_raw,
            usage=u_spec,
            structured_output={"spec_valid": spec_ok, "errors": spec_errs},
        ).to_dict()
    )

    spec_json_str = json.dumps(spec_obj, indent=2, ensure_ascii=False) if spec_obj else spec_raw[:2500]

    # Stage 3: Implementation Plan (`PLAN.md`)
    plan_prompt = (
        "Stage 3 — Implementation Planning.\n"
        "Produce a concise engineering plan (`PLAN.md`) mapping every invariant, edge case, and error condition in SPEC.json "
        "to concrete implementation steps, helper logic, and numerical/type boundary guards.\n\n"
        f"SPEC.json:\n```json\n{spec_json_str}\n```"
    )
    plan_text, u_plan, dt_plan = client.chat([{"role": "user", "content": plan_prompt}], temperature=0.0, max_tokens=8192)
    agent_usage.add(u_plan)
    trace["plan_markdown"] = plan_text
    turns.append(
        TurnTrace(
            stage="plan",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_plan,
            prompt_excerpt=plan_prompt[:400],
            response_text=plan_text,
            usage=u_plan,
        ).to_dict()
    )

    # Stage 4: Code Implementation strictly bound to SPEC.json + PLAN.md
    if task["benchmark"] == "Orchid-BCB":
        code_instr = (
            f"Implement the exact Python function required by:\n```python\n{task['code_prompt']}\n```\n"
            "CRITICAL: Keep the starter function name, parameters, and starter default argument expression verbatim.\n"
            "Satisfy all invariants and clarified requirements in SPEC.json and PLAN.md.\n"
            "Return ONLY executable Python code in a single ```python ... ``` block."
        )
    else:
        code_instr = (
            "Implement a complete Python 3 program reading from `sys.stdin` and writing to `sys.stdout` strictly satisfying SPEC.json and PLAN.md.\n"
            "Return ONLY executable Python code in a single ```python ... ``` block."
        )
    code_prompt = (
        f"Stage 4 — Spec-Bound Implementation.\n{code_instr}\n\n"
        f"Initial Requirement & Clarifications:\n{task['ambiguous_prompt']}\n{qa_text}\n\n"
        f"SPEC.json:\n```json\n{spec_json_str}\n```\n\n"
        f"PLAN.md:\n{plan_text}"
    )
    code_raw, u_code, dt_code = client.chat([{"role": "user", "content": code_prompt}], temperature=0.0, max_tokens=12288)
    agent_usage.add(u_code)
    current_code = extract_python_code(code_raw)
    turns.append(
        TurnTrace(
            stage="code",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_code,
            prompt_excerpt=code_prompt[:400],
            response_text=code_raw,
            usage=u_code,
        ).to_dict()
    )

    # Stage 5: Spec-Derived Acceptance Tests + Bounded Repair (K <= 2)
    if task["benchmark"] == "Orchid-BCB":
        acc_prompt = (
            "Stage 5 — Specification Acceptance Test Generation.\n"
            "Assume the candidate implementation is ALREADY loaded in global scope above your script.\n"
            f"Write a concise, fast (<3s total) self-contained unittest/assert script verifying key acceptance_criteria, edge_cases, and error_handling in SPEC.json for `{task.get('entry_point', 'task_func')}`.\n"
            "Use `assert` or `unittest.main()` so any contract violation exits non-zero. Do not mock the function under test.\n\n"
            f"SPEC.json:\n```json\n{spec_json_str}\n```\n\nReturn ONLY Python code inside ```python ... ```."
        )
    else:
        acc_prompt = (
            "Stage 5 — Specification Acceptance Test Generation.\n"
            "The candidate program sits in `./solution.py` in the current working directory and uses stdin/stdout.\n"
            "Write a concise standalone Python test script using `subprocess.run([sys.executable, 'solution.py'], input=..., text=True, capture_output=True)` "
            "to assert small sample cases and edge/boundary acceptance_criteria from SPEC.json (raise AssertionError on mismatch or non-zero exit).\n\n"
            f"SPEC.json:\n```json\n{spec_json_str}\n```\n\nReturn ONLY Python code inside ```python ... ```."
        )
    acc_raw, u_acc, dt_acc = client.chat([{"role": "user", "content": acc_prompt}], temperature=0.0, max_tokens=8192)
    agent_usage.add(u_acc)
    acc_test_code = extract_python_code(acc_raw)
    turns.append(
        TurnTrace(
            stage="accept_test_gen",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_acc,
            prompt_excerpt=acc_prompt[:400],
            response_text=acc_raw,
            usage=u_acc,
        ).to_dict()
    )

    ok, out = _run_acceptance_sandbox(task, current_code, acc_test_code)
    trace["acceptance_rounds"].append({"round": 0, "passed": ok, "output": out[:800]})
    for r in range(1, 3):  # up to K = 2 genuine bounded repair rounds
        if ok:
            break
        rep_prompt = (
            f"Stage 5 Repair (Round {r}/2) — Your implementation failed specification-derived acceptance tests.\n"
            f"SPEC.json:\n```json\n{spec_json_str}\n```\n\n"
            f"Current Code:\n```python\n{current_code}\n```\n\n"
            f"Acceptance Test Failure Output:\n```\n{out}\n```\n\n"
            "Analyze whether the implementation violated SPEC.json and return the complete fixed Python implementation inside a single ```python ... ``` block."
        )
        rep_raw, u_rep, dt_rep = client.chat([{"role": "user", "content": rep_prompt}], temperature=0.0, max_tokens=12288)
        agent_usage.add(u_rep)
        candidate = extract_python_code(rep_raw)
        if candidate.strip():
            current_code = candidate
        turns.append(
            TurnTrace(
                stage="accept_repair",
                role="agent",
                round_index=r,
                wall_clock_sec=dt_rep,
                prompt_excerpt=rep_prompt[:400],
                response_text=rep_raw,
                usage=u_rep,
                structured_output={"repair_round": r},
            ).to_dict()
        )
        ok, out = _run_acceptance_sandbox(task, current_code, acc_test_code)
        trace["acceptance_rounds"].append({"round": r, "passed": ok, "output": out[:800]})

    total_usage = Usage()
    total_usage.add(agent_usage)
    total_usage.add(oracle_usage)

    trace["final_code"] = current_code
    trace["turns"] = turns
    trace["agent_usage"] = agent_usage.to_dict()
    trace["oracle_usage"] = oracle_usage.to_dict()
    trace["total_usage"] = total_usage.to_dict()
    trace["evaluation"] = _evaluate_task(task, current_code).to_dict()
    trace["wall_clock_sec"] = round(time.monotonic() - t0, 3)
    return trace


def run_clarify_only(
    task: dict[str, Any],
    client: OpenDesignClient,
    oracle_client: OpenDesignClient | None = None,
) -> dict[str, Any]:
    """Ablation Arm A: Stage 1 Clarification -> Direct Coding (no SPEC.json, no PLAN.md, no Stage 5 repair)."""
    t0 = time.monotonic()
    oracle = oracle_client or client
    trace = _make_base_trace(task, "clarify_only", client.model, oracle_model=oracle.model)
    agent_usage = Usage()
    oracle_usage = Usage()
    turns: list[dict[str, Any]] = []

    if task["benchmark"] == "Orchid-BCB":
        qa_list = _clarify_orchid(client, oracle, task, agent_usage, oracle_usage, turns)
        trace["clarification_qa"] = qa_list
    else:
        qa_log, c_metrics = _clarify_clarifycodebench(client, oracle, task, agent_usage, oracle_usage, turns)
        trace["clarification_qa"] = qa_log
        trace["clarification_metrics"] = c_metrics

    qa_text = (
        "\n".join(f"- Q: {x['question']}\n  A: {x['answer']}" for x in trace["clarification_qa"])
        if trace["clarification_qa"]
        else "(No additional clarifications requested.)"
    )
    combined_req = f"{task['ambiguous_prompt']}\n\nVerified Clarifications:\n{qa_text}"
    prompt = _format_coding_prompt(task, combined_req)
    text, u_code, dt_code = client.chat(
        [
            {"role": "system", "content": "You are a Python coding assistant. Output working Python code directly."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.0,
        max_tokens=12288,
    )
    agent_usage.add(u_code)
    code = extract_python_code(text)
    turns.append(
        TurnTrace(
            stage="clarify_only_code",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_code,
            prompt_excerpt=prompt[:500],
            response_text=text,
            usage=u_code,
        ).to_dict()
    )
    total_usage = Usage()
    total_usage.add(agent_usage)
    total_usage.add(oracle_usage)
    trace["final_code"] = code
    trace["turns"] = turns
    trace["agent_usage"] = agent_usage.to_dict()
    trace["oracle_usage"] = oracle_usage.to_dict()
    trace["total_usage"] = total_usage.to_dict()
    trace["evaluation"] = _evaluate_task(task, code).to_dict()
    trace["wall_clock_sec"] = round(time.monotonic() - t0, 3)
    return trace


def run_vibe_plan_repair(task: dict[str, Any], client: OpenDesignClient) -> dict[str, Any]:
    """Ablation Arm B: Vibe + Plan + Self-Test & Bounded Repair (K <= 2) with ZERO Oracle/Clarification."""
    t0 = time.monotonic()
    trace = _make_base_trace(task, "vibe_plan_repair", client.model, oracle_model=None)
    agent_usage = Usage()
    turns: list[dict[str, Any]] = []

    plan_prompt = (
        "Planning — Produce a concise engineering plan (`PLAN.md`) for implementing the requirement below, "
        "covering algorithm, edge cases, and I/O format.\n\n"
        f"Requirement:\n{task['ambiguous_prompt']}"
    )
    plan_text, u_plan, dt_plan = client.chat([{"role": "user", "content": plan_prompt}], temperature=0.0, max_tokens=8192)
    agent_usage.add(u_plan)
    trace["plan_markdown"] = plan_text
    turns.append(
        TurnTrace(
            stage="plan",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_plan,
            prompt_excerpt=plan_prompt[:400],
            response_text=plan_text,
            usage=u_plan,
        ).to_dict()
    )

    code_prompt = _format_coding_prompt(task, f"{task['ambiguous_prompt']}\n\nImplementation Plan:\n{plan_text}")
    code_raw, u_code, dt_code = client.chat([{"role": "user", "content": code_prompt}], temperature=0.0, max_tokens=12288)
    agent_usage.add(u_code)
    current_code = extract_python_code(code_raw)
    turns.append(
        TurnTrace(
            stage="code",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_code,
            prompt_excerpt=code_prompt[:400],
            response_text=code_raw,
            usage=u_code,
        ).to_dict()
    )

    if task["benchmark"] == "Orchid-BCB":
        acc_prompt = (
            "Write a concise, fast (<3s) self-contained assert/unittest script verifying key cases for "
            f"`{task.get('entry_point', 'task_func')}` assuming the candidate implementation is already loaded above.\n\n"
            f"Requirement:\n{task['ambiguous_prompt']}\n\nReturn ONLY Python code inside ```python ... ```."
        )
    else:
        acc_prompt = (
            "Write a concise standalone Python test script using `subprocess.run([sys.executable, 'solution.py'], input=..., text=True, capture_output=True)` "
            "to assert small sample and edge cases for the requirement below.\n\n"
            f"Requirement:\n{task['ambiguous_prompt']}\n\nReturn ONLY Python code inside ```python ... ```."
        )
    acc_raw, u_acc, dt_acc = client.chat([{"role": "user", "content": acc_prompt}], temperature=0.0, max_tokens=8192)
    agent_usage.add(u_acc)
    acc_test_code = extract_python_code(acc_raw)
    turns.append(
        TurnTrace(
            stage="accept_test_gen",
            role="agent",
            round_index=1,
            wall_clock_sec=dt_acc,
            prompt_excerpt=acc_prompt[:400],
            response_text=acc_raw,
            usage=u_acc,
        ).to_dict()
    )

    ok, out = _run_acceptance_sandbox(task, current_code, acc_test_code)
    trace["acceptance_rounds"].append({"round": 0, "passed": ok, "output": out[:800]})
    for r in range(1, 3):
        if ok:
            break
        rep_prompt = (
            f"Self-Test Repair (Round {r}/2) — Your implementation failed self-tests.\n"
            f"Requirement:\n{task['ambiguous_prompt']}\n\n"
            f"Current Code:\n```python\n{current_code}\n```\n\n"
            f"Test Output:\n```\n{out}\n```\n\n"
            "Return the complete fixed Python implementation inside a single ```python ... ``` block."
        )
        rep_raw, u_rep, dt_rep = client.chat([{"role": "user", "content": rep_prompt}], temperature=0.0, max_tokens=12288)
        agent_usage.add(u_rep)
        candidate = extract_python_code(rep_raw)
        if candidate.strip():
            current_code = candidate
        turns.append(
            TurnTrace(
                stage="accept_repair",
                role="agent",
                round_index=r,
                wall_clock_sec=dt_rep,
                prompt_excerpt=rep_prompt[:400],
                response_text=rep_raw,
                usage=u_rep,
                structured_output={"repair_round": r},
            ).to_dict()
        )
        ok, out = _run_acceptance_sandbox(task, current_code, acc_test_code)
        trace["acceptance_rounds"].append({"round": r, "passed": ok, "output": out[:800]})

    trace["final_code"] = current_code
    trace["turns"] = turns
    trace["agent_usage"] = agent_usage.to_dict()
    trace["total_usage"] = agent_usage.to_dict()
    trace["evaluation"] = _evaluate_task(task, current_code).to_dict()
    trace["wall_clock_sec"] = round(time.monotonic() - t0, 3)
    return trace
