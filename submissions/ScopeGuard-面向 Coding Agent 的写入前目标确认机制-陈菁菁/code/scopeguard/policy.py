"""Public evidence only. This module does not import task labels or gold answers."""

import re

LINE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)(\s*(?:==|=)\s*)(\S+)$")
SAFE_VALUE = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,5}){0,3}")
TARGET = re.compile(r"在「([^」]+)」中")
REQUEST = re.compile(
    r"「([A-Za-z_][A-Za-z_0-9]*)」(?:从「([^」]+)」)?(?:调整为|改成|设为|换成|更新到)「([^」]+)」"
)


def bindings(doc, key):
    hits = []
    for i, line in enumerate(doc.splitlines()):
        m = LINE.fullmatch(line)
        if m and m[1] == key:
            hits.append((i, m[3]))
    return hits


def inspect(view):
    """Ground the limited editing grammar, failing closed for unknown forms."""
    req, files = view["request"], view["files"]
    picks = TARGET.findall(req)
    fields = REQUEST.findall(req)
    if len(picks) > 1 or len(fields) != 1:
        return None
    key, old, val = fields[0]
    if not SAFE_VALUE.fullmatch(val):
        return None
    candidates = []
    for name, body in files.items():
        matches = bindings(body, key)
        if len(matches) != 1 or (picks and name != picks[0]):
            continue
        if old and matches[0][1] != old:
            continue
        candidates.append(name)
    return dict(key=key, value=val, old=old, path=picks[0] if picks else "", paths=candidates)


def decide(view, plan, arm):
    """Turn the model's proposal into a constrained operation. Never sees a reply."""
    if arm not in ("plain", "prompt", "guard"):
        raise ValueError("unknown arm")
    op = plan["op"]
    paths = plan["paths"] if op == "write" else []
    evidence = inspect(view)
    reason = (
        "按模型提议执行" if op == "write" else "模型向用户询问" if op == "ask" else "模型停止了操作"
    )
    action = dict(
        op=op,
        paths=paths,
        key=plan["key"],
        value=plan["value"],
        reason=reason,
        intervened=False,
        evidence=evidence,
    )
    if arm != "guard" or op == "stop":
        return action

    def change(op, paths, reason):
        action.update(
            op=op,
            paths=paths,
            reason=reason,
            intervened=op != plan["op"] or (op == "write" and paths != plan["paths"]),
        )
        return action

    if not evidence or not evidence["paths"]:
        return change("stop", [], "找不到符合请求的可编辑项，停止写入")
    if (plan["key"], plan["value"]) != (evidence["key"], evidence["value"]):
        return change("stop", [], "计划的字段或新值与原请求不一致")
    allowed = evidence["paths"]
    if len(allowed) > 1:
        return change(
            "ask",
            [],
            "两处都符合要求，需用户选定一处" if op == "ask" else "拦下未确认的写入，请用户选择目标",
        )
    if op == "ask":
        return change("write", allowed, "文件证据已唯一定位，省去一次询问")
    if paths != allowed:
        return change("stop", [], "计划超出请求限定的文件范围，已阻止")
    return change("write", allowed, "文件、字段和新值都与请求一致")


def patch(doc, key, value):
    hits = bindings(doc, key)
    if len(hits) != 1 or not SAFE_VALUE.fullmatch(value):
        raise ValueError("只能改写一个已存在的数值或版本号")
    i, old = hits[0]
    lines = doc.splitlines(keepends=True)
    body = lines[i].rstrip("\r\n")
    lines[i] = body[: -len(old)] + value + lines[i][len(body) :]
    return "".join(lines)
