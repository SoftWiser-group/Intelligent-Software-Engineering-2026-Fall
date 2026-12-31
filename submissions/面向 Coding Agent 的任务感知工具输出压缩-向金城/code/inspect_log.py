"""Inspect a UTF-8 pytest short traceback. Use - to read from a pipe."""

import argparse
import json
from pathlib import Path
import sys

from compressor import DEFAULT_CAP, METHODS, FailureLog, tokens, words

EXAMPLE = Path(__file__).resolve().parent / "fixtures" / "order1.txt"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", nargs="?", help="file, or - for stdin")
    parser.add_argument("--exit-code", type=int, default=1, help="original pytest exit code")
    parser.add_argument("--task", help="task text (sample only defaults to shipping)")
    parser.add_argument("--method", choices=METHODS, default="task")
    parser.add_argument("--cap", type=int, default=DEFAULT_CAP)
    parser.add_argument("--read", type=int, metavar="N", help="return only the original block N")
    parser.add_argument(
        "--explain", action="store_true", help="write scoring and budget JSON to stderr"
    )
    args = parser.parse_args()
    if args.log is None:
        args.log = str(EXAMPLE)
        if args.task is None:
            args.task = "满 100 元还收运费 (shipping)"
    elif args.read is None and args.method in ("task", "task_or_fixed") and args.task is None:
        parser.error("Use --task with a custom log or choose --method fixed.")
    args.task = args.task or ""
    try:
        raw = sys.stdin.buffer.read() if args.log == "-" else Path(args.log).read_bytes()
        log = FailureLog.parse(raw.decode("utf-8-sig"), args.exit_code)
        if args.read is not None:
            msg = log.read(args.read)
            detail = dict(action="read", selected=[args.read])
        else:
            result = log.decide(args.task, args.cap, args.method)
            msg = result.message
            detail = dict(
                action="select",
                method=args.method,
                reason=result.reason,
                selected=result.selected,
                cap=args.cap if args.method not in ("raw", "clean") else None,
                next_candidate_tokens=result.next_size,
            )
            if args.explain and args.method in ("task", "task_or_fixed"):
                detail["candidates"] = [
                    dict(
                        id=i, name=name, matched=sorted(words(args.task) & words(name)), score=score
                    )
                    for (i, score), name in zip(
                        log.scores(args.task).items(), log.names, strict=True
                    )
                ]
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    size = tokens(msg)
    # Do not append a newline to a piped message. It would change the measured tokens.
    sys.stdout.buffer.write(msg.encode("utf-8") + (b"\n" if sys.stdout.isatty() else b""))
    if args.explain:
        print(json.dumps(dict(**detail, tokens=size), sort_keys=True), file=sys.stderr)
    else:
        print(f"[{size} tokens, o200k_base]", file=sys.stderr)


if __name__ == "__main__":
    main()
