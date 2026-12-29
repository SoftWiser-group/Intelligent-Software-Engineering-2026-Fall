"""File/stdin entry points. stdout is the model view; stderr carries its receipt."""
import argparse
import json
import sys
from pathlib import Path

from .json_codec import compact_json
from .reading import compress_reading
from .sources import OriginalStore, restore
from .tokens import TokenCounter
from .tool_output import CATEGORIES, compress_tool


def read_input(path):
    data = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
    return data.decode("utf-8")


def range_pair(value):
    try:
        first, last = (int(s) for s in value.split(":"))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected two integers separated by a colon") from exc
    return first, last


def _tool_request(raw, args):
    if args.request:
        obj = json.loads(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("text"), str):
            raise ValueError("tool request needs a text field")
        meta = {key: obj.get(key, "") for key in ("tool", "command", "question", "pattern", "path")}
        return obj["text"], meta
    return raw, {"tool": args.tool_name, "command": args.invocation, "question": args.question,
                 "pattern": args.pattern, "path": args.path}


def main(argv=None):
    parser = argparse.ArgumentParser(description="DSH Token Recycler: rule-based document and tool-output compression")
    commands = parser.add_subparsers(dest="action", required=True)
    read = commands.add_parser("read", help="select a verbatim elastic 4K evidence packet")
    tool = commands.add_parser("tool", help="compress one tool result with a format-specific rule")
    commands.add_parser("count-views", help="count tokenizer tokens of a JSON array of text views on stdin")
    recovery = commands.add_parser("restore", help="read the original or a source range")
    for group in (read, tool):
        group.add_argument("--input", default="-", help="UTF-8 input file or - for stdin")
    for group in (read, tool, recovery):
        group.add_argument("--store", default="runtime/originals", help="directory for original inputs")
    read.add_argument("--question", required=True)
    read.add_argument("--options", default="{}", help="JSON object of option labels and texts")
    tool.add_argument("--question", default="")
    tool.add_argument("--budget", type=int, default=1024)
    tool.add_argument("--format", choices=("auto", *CATEGORIES, "jsonl"), default="auto")
    tool.add_argument("--tool-name", default="", help="originating tool, e.g. bash or glob")
    tool.add_argument("--invocation", default="", help="command that produced the text (metadata only)")
    tool.add_argument("--pattern", default="", help="search tool pattern")
    tool.add_argument("--path", default="", help="search tool path (metadata only)")
    tool.add_argument("--overflow", choices=("original", "reference"), default="original",
                      help="return the original or its stored locator if no safe view fits")
    tool.add_argument("--request", action="store_true", help=argparse.SUPPRESS)
    recovery.add_argument("source_id")
    selection = recovery.add_mutually_exclusive_group()
    selection.add_argument("--lines", type=range_pair, help="inclusive original line range, e.g. 5:8")
    selection.add_argument("--chars", type=range_pair, help="zero-based Unicode character range START:END, end excluded")
    selection.add_argument("--pointer", help="JSON Pointer into the stored original")
    args = parser.parse_args(argv)
    try:
        if args.action == "count-views":
            views = json.loads(read_input("-"))
            if not isinstance(views, list) or not all(isinstance(text, str) for text in views):
                raise ValueError("count-views requires an array of strings")
            counter = TokenCounter()
            view = compact_json([counter.text(text) for text in views])
        elif args.action == "restore":
            view = restore(OriginalStore(args.store), args.source_id, lines=args.lines, pointer=args.pointer, chars=args.chars)
        else:
            store = OriginalStore(args.store)
            raw = read_input(args.input)
            counter = TokenCounter()
            if args.action == "tool":
                raw, meta = _tool_request(raw, args)
                metadata = compress_tool(raw, budget=args.budget, counter=counter, kind=args.format,
                                         overflow=args.overflow, store=store, **meta)
                view = metadata.pop("text")
            else:
                metadata = compress_reading(raw, args.question, json.loads(args.options), counter)
                view = compact_json(metadata.pop("evidence"))
                metadata.update(source_id=store.save(raw), input_tokens=counter.text(raw))
            print(compact_json(metadata), file=sys.stderr)
        sys.stdout.buffer.write(view.encode("utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"dsh-token-recycler: {exc}", file=sys.stderr)
        return 2
    return 0
