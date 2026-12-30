"""AST-based repository symbol indexer and Okapi BM25 lexical localizer."""

from __future__ import annotations

import ast
import math
import os
import re
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Tuple


TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def tokenize(text: str) -> List[str]:
    raw = TOKEN_RE.findall(text)
    tokens: List[str] = []
    for word in raw:
        parts = re.sub(r"([a-z])([A-Z])", r"\1_\2", word).lower().split("_")
        tokens.extend(p for p in parts if len(p) > 1)
    return tokens


@dataclass
class SymbolInfo:
    file_path: str
    qualname: str
    kind: str
    start_line: int
    end_line: int
    source: str
    tokens: List[str]


class ASTCodeIndex:
    """Indexes Python files in a multi-file repo into AST symbols and computes BM25."""

    def __init__(self, repo_dir: str) -> None:
        self.repo_dir = repo_dir
        self.symbols: List[SymbolInfo] = []
        self.file_lines: Dict[str, List[str]] = {}
        self._build()

    def _build(self) -> None:
        for root, _, files in os.walk(self.repo_dir):
            for fname in sorted(files):
                if not fname.endswith(".py") or fname.startswith(("test_", "holdout_")):
                    continue
                full_path = os.path.join(root, fname)
                rel_path = os.path.relpath(full_path, self.repo_dir)
                with open(full_path, "r", encoding="utf-8") as f:
                    src = f.read()
                lines = src.splitlines()
                self.file_lines[rel_path] = lines
                try:
                    tree = ast.parse(src, filename=rel_path)
                except SyntaxError:
                    continue
                self._extract(tree, rel_path, lines, prefix="")

    def _extract(self, node: ast.AST, rel_path: str, lines: List[str], prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                self._extract(child, rel_path, lines, prefix=f"{prefix}{child.name}.")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                start = child.lineno
                end = getattr(child, "end_lineno", start)
                snippet = "\n".join(lines[start - 1 : end])
                qname = f"{prefix}{child.name}"
                toks = tokenize(f"{rel_path} {qname} {snippet}")
                self.symbols.append(
                    SymbolInfo(
                        file_path=rel_path,
                        qualname=qname,
                        kind="method" if prefix else "function",
                        start_line=start,
                        end_line=end,
                        source=snippet,
                        tokens=toks,
                    )
                )

    def bm25_rank(self, query_text: str, k1: float = 1.5, b: float = 0.75) -> List[Tuple[SymbolInfo, float]]:
        if not self.symbols:
            return []
        q_tokens = tokenize(query_text)
        n_docs = len(self.symbols)
        avgdl = sum(len(s.tokens) for s in self.symbols) / max(n_docs, 1)
        df: Counter[str] = Counter()
        for sym in self.symbols:
            for t in set(sym.tokens):
                df[t] += 1
        scored: List[Tuple[SymbolInfo, float]] = []
        for sym in self.symbols:
            tf = Counter(sym.tokens)
            dl = len(sym.tokens)
            score = 0.0
            for qt in q_tokens:
                if qt not in tf:
                    continue
                idf = math.log(1.0 + (n_docs - df[qt] + 0.5) / (df[qt] + 0.5))
                denom = tf[qt] + k1 * (1.0 - b + b * dl / max(avgdl, 1.0))
                score += idf * (tf[qt] * (k1 + 1.0)) / max(denom, 1e-9)
            scored.append((sym, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored
