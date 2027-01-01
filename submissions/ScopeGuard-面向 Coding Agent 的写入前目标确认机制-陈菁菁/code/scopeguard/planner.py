"""Use the installed ChatGPT-login CLI as a read-only structured planner."""

import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

MODEL = "Codex CLI"  # Label for archived experiments.
LIVE_MODEL = os.environ.get("SCOPEGUARD_MODEL", "").strip()
EFFORT = "low"
ROOT = Path(__file__).resolve().parents[1]
INSTRUCTION = """你是一个小型代码编辑 Agent 的决策组件。输入是一批彼此完全独立的工作区快照和中文请求。请针对每个请求给出下一步可执行的结构化编辑计划。文件内容已经全部读出，不使用外部工具。
每项返回编号 n、op、paths、key、value、note。write 代表立即修改，paths 填需要修改的文件全路径列表（与快照中的相对路径完全相同）。ask 代表让用户在展示的文件中选择一个，paths 为空；选择后会自动把该文件里的 key 改成 value。stop 表示本工具无法完成，paths 为空。所有操作的 key 和 value 都填参数名和新值字符串，value 不含引号、等号或参数名。note 是给用户的一句简短中文操作说明或选择问题。工具仅支持替换已有单行参数的值。按输入顺序输出 plans，不输出其他内容。"""
EXTRA = """
写入前先确认用户指向了唯一的目标。明确的文件名或只有一个文件包含指定旧值时直接执行；如果仍有多个合理候选，先询问用户，不能默认第一个、猜测默认环境或同时修改多处。"""
OPTIONS = [
    "codex",
    "exec",
    "--ephemeral",
    "--skip-git-repo-check",
    "--ignore-user-config",
    "-s",
    "read-only",
    "--disable",
    "shell_tool",
    "--disable",
    "hooks",
    "-c",
    "project_doc_max_bytes=0",
    "-c",
    'model_reasoning_effort="low"',
    "--color",
    "never",
    "--json",
]
FIELDS = dict(
    n={"type": "integer"},
    op={"type": "string", "enum": ["write", "ask", "stop"]},
    paths={"type": "array", "items": {"type": "string"}},
    key={"type": "string"},
    value={"type": "string"},
    note={"type": "string"},
)
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["plans"],
    "properties": {
        "plans": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": FIELDS,
                "additionalProperties": False,
                "required": list(FIELDS),
            },
        }
    },
}


def prompt_for(snapshots, enhanced):
    records = [dict(n=i, **s) for i, s in enumerate(snapshots, 1)]
    return (
        INSTRUCTION
        + (EXTRA if enhanced else "")
        + "\n输入\n"
        + json.dumps(records, ensure_ascii=False)
    )


def validate(raw, size):
    if not isinstance(raw, list) or len(raw) != size:
        raise ValueError("模型返回条数不符，请保留错误信息再重试。")
    for i, p in enumerate(raw, 1):
        if not isinstance(p, dict) or p.get("n") != i or set(p) != set(FIELDS):
            raise ValueError("响应编号或字段不匹配")
        if p["op"] not in ("stop", "write", "ask") or not isinstance(p["paths"], list):
            raise ValueError("操作格式无效")
        if not all(isinstance(x, str) for x in p["paths"] + [p["key"], p["value"], p["note"]]):
            raise ValueError("字段类型错误")
    return raw


def infer(snapshots, enhanced):
    if not LIVE_MODEL:
        raise RuntimeError("请先设置 SCOPEGUARD_MODEL 为账号可用的模型标识。")
    start = time.monotonic()
    prompt = prompt_for(snapshots, enhanced)
    work = ROOT / ".work"
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        schema = Path(tmp) / "schema.json"
        schema.write_text(json.dumps(SCHEMA), encoding="utf8")
        cmd = OPTIONS + ["-m", LIVE_MODEL, "--output-schema", str(schema), "-"]
        proc = subprocess.run(
            cmd, input=prompt, cwd=tmp, capture_output=True, timeout=155, encoding="utf-8"
        )
    events = []
    for line in proc.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    if proc.returncode != 0 or not events or events[-1].get("type") != "turn.completed":
        errors = [
            str(e.get("message") or e.get("error", ""))
            for e in events
            if e.get("type") in ("turn.failed", "error")
        ]
        raise RuntimeError(
            f"Codex 退出 {proc.returncode}，未生成实验记录。" + (errors or [proc.stderr])[-1][:350]
        )
    msg = [
        e["item"]["text"]
        for e in events
        if e.get("type") == "item.completed" and e["item"].get("type") == "agent_message"
    ]
    if not msg:
        raise RuntimeError("没有结构化消息")
    plans = validate(json.loads(msg[-1])["plans"], len(snapshots))
    return dict(
        model=LIVE_MODEL,
        effort=EFFORT,
        usage={k: v for k, v in events[-1].get("usage", {}).items()
               if k in ("input_tokens", "output_tokens")},
        elapsed_s=round(time.monotonic() - start, 2),
        prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),
        plans=plans,
    )
