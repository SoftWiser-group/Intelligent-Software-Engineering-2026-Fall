"""Check specifications and proofs and extract counterexamples."""

import re
import subprocess
import tempfile
from pathlib import Path

from pycparser import c_parser

from translator import CToBoogieVisitor, preprocess_code, strip_comments


class TraceTranslator(CToBoogieVisitor):
    def capture(self, label):
        self._emit(f'assume {{:captureState "{label}"}} true;')

    def _hook_proc_entry(self, proc_name):
        self.capture(proc_name + ".entry")

    def _hook_proc_exit(self, proc_name):
        self.capture(proc_name + ".exit")

    def _hook_insert_snap_entry(self, current_id, visible_vars):
        self.capture(f"loop_{current_id}.entry")

    def _hook_insert_snap_head(self, current_id, visible_vars):
        self.capture(f"loop_{current_id}.head")

    def _hook_insert_snap_body(self, current_id, visible_vars):
        self.capture(f"loop_{current_id}.backedge")

    def _hook_insert_snap_done(self, current_id, visible_vars):
        self.capture(f"loop_{current_id}.exit")

    def _hook_insert_snap_call(self, current_id, visible_vars):
        self.capture(f"loop_{current_id}.before_call")

    def _hook_insert_snap_called(self, current_id, visible_vars):
        self.capture(f"loop_{current_id}.after_call")


def translate(task, proof):
    fixed = task["spec"].fixed_contract
    fixed.update(proof)
    tree = c_parser.CParser().parse(preprocess_code(task["code"]))
    visitor = TraceTranslator(fixed, entry_function=task["entry"])
    visitor.visit(tree)
    return strip_comments(visitor.get_code()).replace("free invariant ", "invariant ")


def procedures(source):
    return {
        name: (args, outputs)
        for name, args, outputs in re.findall(
            r"(?m)^procedure\s+(\w+)\(([^\n]*)\) returns \(([^\n]*)\)", source
        )
    }


def validate(module, fields):
    if not isinstance(module, dict) or set(module) - fields:
        raise ValueError("Unexpected annotation fields")
    for clauses in module.values():
        if not isinstance(clauses, list):
            raise ValueError("Each field must be a list of formulas")
        for expression in clauses:
            if (
                not isinstance(expression, str)
                or not expression.strip()
                or re.search(
                    r'[;{}"\\\r\n]|//|/\*|\*/|\b(assume|admit|axiom|procedure|implementation|free|havoc|goto|return|assert|requires|ensures|invariant)\b',
                    expression,
                    re.I,
                )
            ):
                raise ValueError("Provide a single Boogie expression per clause")
            stack = []
            for token in expression:
                if token in "([":
                    stack.append(token)
                if token in ")]" and (
                    not stack or stack.pop() != {")": "(", "]": "["}[token]
                ):
                    raise ValueError("Unbalanced formula")
            if stack:
                raise ValueError("Unbalanced formula")


def proof_program(task, proof):
    names = set(procedures(task["template"])) - {task["entry"]}
    if not names:
        validate(proof, {"assertions"})
        statements = "".join(
            f"  assert {expr};\n" for expr in proof.get("assertions", [])
        )
        before, marker, after = task["template"].rpartition("  return;")
        if not marker:
            raise ValueError("Missing procedure exit")
        return before + statements + marker + after
    if not isinstance(proof, dict) or set(proof) - names:
        raise ValueError("Only extracted procedures can receive proof annotations")
    for m in proof.values():
        validate(m, {"requires", "ensures", "invariants"})
    return translate(task, proof)


def conjunction(clauses):
    return " && ".join(f"({c})" for c in clauses) or "true"


def spec_program(task, candidate):
    validate(candidate, {"requires", "ensures"})
    if not candidate.get("ensures"):
        raise ValueError("Expected a nonempty postcondition")
    args, outputs = procedures(task["template"])[task["entry"]]
    spec = task["spec"]
    pre = conjunction(spec.requires)
    post = conjunction(spec.ensures)
    new_pre = conjunction(candidate.get("requires", []))
    new_post = conjunction(candidate["ensures"])
    return "\n".join(
        [
            *spec.definitions,
            f"procedure domain({args})",
            "{",
            f"  assert ({pre}) <==> ({new_pre});",
            "}",
            f"procedure behavior({args}, {outputs})",
            f"  requires {pre};",
            "{",
            f"  assert ({post}) <==> ({new_post});",
            "}",
        ]
    )


def slice_names(obligation, region):
    names = set(re.findall(r"\b[A-Za-z_]\w*\b", obligation))
    assignments = re.findall(
        r"(?m)^\s*(?:call )?([\w, ]+)(?:\[[^;]*?\])? := (.*?);", region
    )
    while True:
        before = len(names)
        for lhs, rhs in assignments:
            if names.intersection(re.findall(r"\w+", lhs)):
                names.update(re.findall(r"\b[A-Za-z_]\w*\b", rhs))
        if len(names) == before:
            break
    names.update(n.removeprefix("in_") for n in list(names))
    names.update("in_" + n for n in list(names))
    return names


def replay(model, obligation, region=""):
    maps = {}
    for symbol, body in re.findall(r"(?ms)^(\S+) -> \{\n(.*?)^\}", model):
        maps[symbol] = dict(
            line.strip().split(" -> ", 1)
            for line in body.splitlines()
            if " -> " in line.strip()
        )
    names = slice_names(obligation, region)
    state = {}
    history = []
    for label, block in re.findall(
        r"(?ms)^\*\*\* STATE (.*?)\n(.*?)^\*\*\* END_STATE", model
    ):
        for line in block.splitlines():
            name, sep, value = line.strip().partition(" ->")
            if sep:
                if value.strip():
                    reference = re.fullmatch(
                        r"\(_ \(as-array\) \(([^)]+)\)\)", value.strip()
                    )
                    state[name] = (
                        maps.get(reference[1], value.strip())
                        if reference
                        else value.strip()
                    )
                else:
                    state.pop(name, None)
        history.append(
            {"at": label, "values": {k: v for k, v in state.items() if k in names}}
        )
    return history


def diagnostic(source, output, model):
    lines = source.splitlines()
    locations = [
        int(n)
        for n in re.findall(
            r"\((\d+),\d+\):\s*(?:Error|Related location)", output, re.I
        )
    ]
    info = {"message": output[:1500]}
    if locations:
        failure = locations[0]
        line = locations[-1]
        if 1 <= line <= len(lines) and 1 <= failure <= len(lines):
            clause = lines[line - 1].strip()
            context = [s.strip() for s in lines[:failure] if s.startswith("procedure ")]
            region = (
                "\n".join(lines).split(context[-1], 1)[1].split("\nprocedure ", 1)[0]
                if context
                else ""
            )
            guards = re.findall(r"(?m)^\s*while (.+)$", region)
            focus = (
                clause + " " + (guards[-1] if guards else "") + " " + lines[failure - 1]
            )
            info.update(
                line=failure,
                obligation_line=line,
                obligation=clause,
                procedure=context[-1] if context else "",
                path=replay(model, focus, region),
            )
    return info


def invoke(source, limit):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        (path / "check.bpl").write_text(source)
        try:
            result = subprocess.run(
                [
                    "boogie",
                    "-errorLimit:1",
                    f"-timeLimit:{limit}",
                    "-mv:trace.mv",
                    "check.bpl",
                ],
                cwd=path,
                text=True,
                capture_output=True,
                timeout=limit * max(1, source.count("procedure ")) + 10,
            )
        except subprocess.TimeoutExpired:
            return None, {"message": "Boogie process timeout"}
        output = (result.stdout + "\n" + result.stderr).strip()
        trace = path / "trace.mv"
        match = re.search(r"finished with (\d+) verified, (\d+) errors?\s*$", output)
        if (
            not match
            or result.returncode
            or re.search(
                r"timed? out|timeout|inconclusive|out of memory|resource limit|prover error",
                output,
                re.I,
            )
        ):
            return None, diagnostic(source, output, "")
        counts = tuple(map(int, match.groups()))
        return counts, diagnostic(
            source, output, trace.read_text() if trace.exists() else ""
        )


def check(source, limit, standalone=False):
    count = len(re.findall(r"(?m)^\s*procedure\s+", source))
    if count == 0:
        raise ValueError("No procedures")
    counts, info = invoke(source, limit)
    if counts != (count, 0):
        return False, info
    prefix = re.split(r"(?m)^procedure\s+", source, 1)[0]
    probes = (
        [prefix + "\nprocedure consistency()\n{\n  assert false;\n}"]
        if standalone
        else []
    )
    if not standalone:
        for name, args, requires in re.findall(
            r"(?ms)^procedure (\w+)\(([^\n]*?)\)(?: returns \([^\n]*\))?\n(.*?)^\{",
            source,
        ):
            assumptions = "\n".join(
                s for s in requires.splitlines() if s.strip().startswith("requires ")
            )
            probes.append(
                f"{prefix}\nprocedure probe_{name}({args})\n{assumptions}\n{{\n  assert false;\n}}"
            )
        if len(probes) != count:
            raise ValueError("Missing procedure precondition check")
    for probe in probes:
        counts, detail = invoke(probe, limit)
        if counts != (0, 1) or "assertion" not in detail["message"].lower():
            return False, {
                "message": "Vacuous or inconclusive precondition check",
                "detail": detail,
            }
    return True, info
