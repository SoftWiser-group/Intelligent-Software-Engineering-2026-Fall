"""Command line entry point."""
from __future__ import annotations

import argparse


def build_parser():
    parser = argparse.ArgumentParser(prog="faultlib")
    parser.add_argument("--verbose", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    mean_cmd = sub.add_parser("mean")
    mean_cmd.add_argument("values", nargs="+", type=float)
    slug_cmd = sub.add_parser("slug")
    slug_cmd.add_argument("text")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "mean":
        from .calc import mean
        return mean(args.values)
    from .text import slugify
    return slugify(args.text)
