"""CLI interface for Spec-or-Vibe Benchmark Harness."""

from __future__ import annotations

import argparse
from pathlib import Path

from .api_client import DEFAULT_MODEL
from .runner import ensure_downloaded, re_evaluate_archived, replay_offline, run_experiments


def _default_root() -> Path:
    return Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="spec-vibe-bench")
    parser.add_argument("--root", type=Path, default=_default_root(), help="Project root directory")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("download", help="Download official Orchid-BCB, ClarifyCodeBench, and LiveCodeBench sets")

    p_run = sub.add_parser("run", help="Execute live cloud runs via OpenDesign API")
    p_run.add_argument("--model", default=DEFAULT_MODEL)
    p_run.add_argument("--oracle-model", default=DEFAULT_MODEL, help="Fixed Stakeholder Oracle & Judge model")
    p_run.add_argument("--workers", type=int, default=4)
    p_run.add_argument("--limit", type=int, default=None)
    p_run.add_argument("--force", action="store_true")
    p_run.add_argument("--tasks", nargs="*", default=None, help="Specific task_keys to run")
    p_run.add_argument("--arms", nargs="*", default=None, help="Specific arms to run (e.g. spec_driven clarify_only vibe_plan_repair)")

    sub.add_parser("eval", help="Offline re-evaluation of archived code against official test suites")
    p_rep = sub.add_parser("replay", help="Print summary statistics from archived traces without API calls")
    p_rep.add_argument("--model", default=None, help="Filter replay summary to a specific model")

    args = parser.parse_args(argv)
    root = args.root.resolve()

    if args.cmd == "download":
        manifest = ensure_downloaded(root)
        print("Downloaded & selected:", manifest["counts"])
        return 0
    if args.cmd == "run":
        run_experiments(
            root,
            model=args.model,
            oracle_model=args.oracle_model,
            workers=args.workers,
            limit=args.limit,
            force=args.force,
            task_keys=args.tasks,
            arms=args.arms,
        )
        return 0
    if args.cmd == "eval":
        res = re_evaluate_archived(root)
        print(f"Re-evaluated {len(res)} archived runs.")
        return 0
    if args.cmd == "replay":
        replay_offline(root, model_filter=args.model)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
