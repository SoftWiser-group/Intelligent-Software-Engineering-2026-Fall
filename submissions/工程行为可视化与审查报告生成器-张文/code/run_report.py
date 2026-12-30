"""工程行为可视化与审查报告生成器 —— 启动脚本。

从 IES 实验产出的 L2 SQLite 数据库（``l2.sqlite``）生成 L3 审查报告，复现完整调用链：

    InputAdapter（只读）→ DetectionRunner（三引擎 + 聚合）→
    ReportPipeline（可选 LLM 增强）→ export_bundle（六件套导出）

用法（在 ``code/`` 目录下执行）：

    PYTHONPATH=src python run_report.py --db <l2.sqlite 路径>
    PYTHONPATH=src python run_report.py --db <l2.sqlite 路径> --run-id <run_id>
    PYTHONPATH=src python run_report.py --db <l2.sqlite 路径> --llm

参数说明：

    --db       必填。L2 SQLite 数据库路径（如 .../round1/l2.sqlite）。
    --run-id   可选。要生成报告的 Run 的 run_id；缺省时按以下顺序定位：
               1) db 同级 ``summary.json`` 里的 ``run_id``；
               2) 数据库里 ``started_at`` 最新的一条 Run。
    --out-dir  可选。输出目录，缺省为 db 同级的 ``report/``。
    --llm      可选。开启四个 LLM 增强任务（文字叙事 / 图注释 / finding 解释 /
               结构图整理），独立失败隔离；缺省关闭（纯规则报告）。

LLM 配置一律从 ``TR_LLM_*`` 环境变量读取（见 ``src/tr/l3/llm/config.py``）：

    - ``TR_LLM_ENABLED``    是否开启（--llm 会强制置为开启）
    - ``TR_LLM_API_KEY``    必需
    - ``TR_LLM_BASE_URL``   可选，模型网关地址
    - ``TR_LLM_MODEL``      可选，模型名

本脚本不硬编码任何 API Key、网关地址或模型名。

产物：report.html / report.md / report.json / trace.html / graph.svg / graph.mmd
（开启 LLM 时另有 annotations.json / metadata.json）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

# Windows 控制台默认 GBK，把标准输出/错误重配为 UTF-8，避免中文乱码。
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

from ies.l2 import L2Database, L2Repository
from tr.l3.analysis.pipeline import DetectionRunner
from tr.l3.export import export_bundle
from tr.l3.input.adapter import InputAdapter
from tr.l3.llm.config import LLMConfig
from tr.l3.llm.service import LLMService
from tr.l3.pipeline import ReportPipeline
from tr.l3.reader import RunReader


def _discover_run_id(db_path: Path, repo: L2Repository) -> str:
    """从 db 同级 summary.json 读取 run_id，读不到则取最新一条 Run。"""
    summary = db_path.parent / "summary.json"
    if summary.exists():
        try:
            data = json.loads(summary.read_text(encoding="utf-8"))
            run_id = data.get("run_id")
            if run_id:
                return run_id
        except (json.JSONDecodeError, OSError):
            pass
    runs = repo.list_runs()
    if not runs:
        raise SystemExit(
            f"[错误] 数据库中没有 Run：{db_path}\n"
            "请确认库已写入 agent_runs，或用 --run-id 指定。")
    return runs[0].run_id


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="从 IES L2 SQLite 数据库生成 L3 审查报告")
    ap.add_argument("--db", required=True, help="l2.sqlite 路径（必填）")
    ap.add_argument("--run-id", default=None, help="run_id（缺省自动定位）")
    ap.add_argument("--out-dir", default=None, help="输出目录（缺省 db 同级 report/）")
    ap.add_argument("--llm", action="store_true", help="开启四个 LLM 增强任务（需 TR_LLM_API_KEY）")
    args = ap.parse_args(argv)

    db_path = Path(args.db)
    if not db_path.exists():
        raise SystemExit(f"[错误] 找不到数据库：{db_path}")
    out_dir = Path(args.out_dir) if args.out_dir else db_path.parent / "report"

    db = L2Database(db_path)
    repo = L2Repository(db)

    run_id = args.run_id or _discover_run_id(db_path, repo)
    out_dir.mkdir(parents=True, exist_ok=True)

    # v3 检测链：InputAdapter（只读）→ DetectionRunner（三引擎 + 聚合）。
    adapter = InputAdapter(repo)
    v3_ctx = adapter.load_run(run_id)
    detection = DetectionRunner(adapter=adapter).run(v3_ctx)

    # v2 报告链：RunReader（只读）→ ReportPipeline → export_bundle。
    v2_ctx = RunReader(repo).read_run(run_id)

    llm_service = None
    if args.llm:
        config = LLMConfig.from_env()
        if not config.api_key:
            raise SystemExit(
                "[错误] --llm 需要环境变量 TR_LLM_API_KEY（可选 TR_LLM_BASE_URL / TR_LLM_MODEL），"
                "请先设置。")
        llm_service = LLMService(config.model_copy(update={"enabled": True}))

    report = ReportPipeline(llm_service=llm_service).build(v2_ctx, detection=detection)
    files = export_bundle(report, repo=repo, out_dir=out_dir)

    o = report.overview
    print("== 工程行为可视化与审查报告生成器 ==")
    print(f"  run_id      : {report.run_id}")
    print(f"  项目        : {o.project_name}（workspace {v3_ctx.workspace_root}）")
    print(f"  修改        : 新增 {o.added_files} / 修改 {o.modified_files} / 删除 {o.deleted_files}"
          f" · 涉及文件 {len(report.changes.by_file)}")
    print(f"  行为事件    : {o.total_events} 条")
    print(f"  测试        : {report.tests.passed}/{report.tests.total} 通过（失败 {report.tests.failed}）")
    print(f"  风险        : {o.risk_count} 条")
    print(f"  检测发现    : {len(report.findings)} 条")
    print(f"  数据状态    : {report.data_status}")
    if report.analysis_errors:
        print(f"  分析错误    : {report.analysis_errors}")

    if args.llm:
        print("\n-- LLM 增强状态 --")
        print(f"  文字叙事    : {report.llm_status.status}")
        print(f"  图注释      : {report.annotation_status.status}")
        print(f"  finding解释 : {report.finding_explanation_status.status}")
        org_status = report.architecture_organization_status
        print(f"  结构图整理  : {org_status.status}"
              + (f"（{org_status.error}）" if org_status.error else ""))
        org = report.architecture_organization
        if org:
            print(f"\n  归纳模块    : {len(org.groups)} 个")
            for g in org.groups:
                print(f"    - {g.name or g.id}  [{g.importance}]  ({len(g.members)} 实体)")

    print("\n导出产物：")
    for name, path in sorted(files.items()):
        print(f"  {path}  ({path.stat().st_size} bytes)")

    db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
