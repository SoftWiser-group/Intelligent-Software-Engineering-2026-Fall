"""Classify one rendered result. Shell words are metadata only and are never executed."""
import json
import re
import shlex

CATEGORIES = ("search", "directory", "log", "test", "diff", "git", "build", "json", "terminal", "html")
SHELL_TOOLS = {"bash", "pwsh", "shell", "terminal", "exec_command"}
_LOG = re.compile(r"(?:^|\s)(?:TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL|CRITICAL)(?:\s|:|\])|\[(?:INFO|WARN|ERROR)\]", re.M)
_DSH_SEARCH = re.compile(r"^Found \d+(?: of \d+)? match(?:es)?\s*\n")
_PATCH = re.compile(r"^diff --git |^--- [^\n]+\n\+\+\+ ", re.M)
_DIAG = re.compile(r"^(?:[^\n]+:\d+(?::\d+)?:\s*(?:fatal )?(?:error|warning)\b|error\[E\d+\]|error TS\d+)", re.M | re.I)
_TEST = re.compile(r"^(?:=+ (?:FAILURES|test session starts)|(?:FAIL|PASS)\s+\S+\.(?:test|spec)\.|(?:--- (?:FAIL|PASS):|test result:|Test (?:Suites|Files)\s+))", re.M)
_HTML = re.compile(r"^(?:<\?xml[^>]*>\s*)?(?:<!doctype\s+html\b|<html\b|<article\b)", re.I)


def _command_words(command):
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>()")
        lexer.whitespace_split = True
        lexer.commenters = ""
        words = list(lexer)
    except ValueError:
        return []
    if any(re.fullmatch(r"[;&|<>()]+", word) for word in words):
        return []
    while words and (re.match(r"^[A-Za-z_]\w*=", words[0]) or
                     words[0] in ("env", "command", "rtk", "proxy", "npx", "uvx")):
        words.pop(0)
    if words:
        words[0] = words[0].rsplit("/", 1)[-1].removesuffix(".exe").lower()
    return words


def _git_command(args):
    pos = 0
    while pos < len(args) and args[pos].startswith("-"):
        pos += 2 if args[pos] in {"-C", "-c", "--git-dir", "--work-tree", "--namespace"} else 1
    return args[pos] if pos < len(args) else ""


def classify(raw, tool="", command="", *, pattern="", path=""):
    sample = raw.lstrip()[:32768]
    name = tool.lower()
    words = _command_words(command[:4096])
    exe = words[0] if words else name
    args = words[1:]
    # Structured rg records must reach the search parser before general JSON.
    first = sample.split("\n", 1)[0]
    event = None
    if first.startswith("{"):
        try:
            event = json.loads(first)
        except (ValueError, RecursionError):
            pass
    if isinstance(event, dict) and event.get("type") in ("begin", "match", "context", "end", "summary") and isinstance(event.get("data"), dict) and (
            exe == "rg" or '"submatches"' in sample or '"line_number"' in sample):
        return "search", "rg-json"
    if _HTML.match(sample):
        return "html", ""
    if _PATCH.match(sample) or (sample.startswith("commit ") and _PATCH.search(sample)):
        return "diff", ""
    if sample.startswith("{") or re.match(r'^\[\s*(?:[{"\]\d-]|true\b|false\b|null\b)', sample):
        return "json", ""
    if exe in ("grep", "rg", "ag") and any(
            arg in ("--files", "--files-with-matches", "--files-without-match", "-l", "-L") for arg in args):
        return "directory", "find"
    if exe in ("grep", "rg", "ag") or _DSH_SEARCH.match(sample):
        # A match-all grep on a log file is a request to read log records.
        broad = pattern in (".", ".*", "^.*$", "^", "") if name == "grep" else any(
            arg in (".", ".*", "^.*$", "^") for arg in args)
        log_path = re.search(r"\.log(?:\.\d+)?(?:\s|$)", path + "\n" + sample + "\n" + command, re.M | re.I)
        if broad and (log_path or len(_LOG.findall(sample)) >= 2):
            return "log", "grep"
        return "search", exe
    if exe in ("find", "ls", "tree", "glob"):
        return "directory", exe
    if exe == "git":
        sub = _git_command(args)
        if sub in ("diff", "show"):
            return "diff", sub
        if sub in ("status", "log"):
            return "git", sub
    if exe in ("pytest", "jest", "vitest") or (exe.startswith("python") and args[:2] == ["-m", "pytest"]):
        return "test", "pytest" if exe.startswith("python") else exe
    if exe in ("cargo", "go") and "test" in args[:3]:
        return "test", exe
    if exe in ("npm", "pnpm", "yarn", "bun", "uv", "poetry"):
        if any(arg in ("pytest", "jest", "vitest") for arg in args[:3]):
            return "test", next(arg for arg in args[:3] if arg in ("pytest", "jest", "vitest"))
        if _TEST.search(sample) or args[:1] == ["test"] or args[:2] == ["run", "test"]:
            return "test", ""
    if _TEST.search(sample):
        return "test", ""
    if exe in ("gcc", "g++", "clang", "clang++", "cc", "eslint", "tsc", "make", "cmake") or (
            exe == "cargo" and any(arg in ("build", "check", "clippy") for arg in args[:3])) or (
            exe in ("npm", "pnpm", "yarn", "bun") and any(arg in ("build", "lint", "eslint") for arg in args[:3])) or _DIAG.search(sample):
        return "build", exe
    if exe == "tail" or (exe == "docker" and "logs" in args[:2]) or len(_LOG.findall(sample)) >= 2:
        return "log", ""
    if re.search(r"^[^\s\n][^\n]*?:\d+:", sample, re.M):
        return "search", ""
    if name in SHELL_TOOLS or command or "\x1b[" in sample:
        return "terminal", ""
    return None, ""
