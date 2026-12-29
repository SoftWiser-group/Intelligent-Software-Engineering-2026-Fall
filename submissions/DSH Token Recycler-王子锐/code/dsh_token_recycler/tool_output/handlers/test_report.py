"""Condense recognisable test reports while keeping failure identity with diagnostics."""
import re

from ..packing import ranked_lines


_ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_SUMMARY = re.compile(r"^(?:=+\s*)?(?:(?:\d+ (?:failed|passed|errors?|skipped|xfailed|xpassed|deselected)\b)|"
                      r"test result:\s*(?:ok|FAILED)|(?:Test Suites|Tests|Snapshots|Test Files)\s*:"
                      r"|(?:Test Files|Tests)\s+\d+\s+(?:failed|passed)|FAIL\s+\S+\s+(?:\d|\[)|ok\s+\S+\s+\d"
                      r"|no tests (?:ran|collected)|Ran \d+ tests?)", re.I)
_CASE = re.compile(r"^\s*(?:_{2,}\s+(.+?)\s+_{2,}|----\s+(.+?) stdout\s+----|●\s+(.+)|"
                   r"(?:×|✕|✗)\s+(.+)|--- FAIL:\s+(\S+))\s*")
_DIAG = re.compile(r"^\s*(?:E\s+\S|>\s+\S|(?:Expected|Received|actual|left|right|want|got)\b|"
                   r"(?:[\w.]+(?:Error|Exception)|Error|panic):|thread .+ panicked|assertion.+failed|"
                   r"(?:at\s|❯\s).+[:(]\d+|\S+\.(?:go|py|rs|[cm]?[jt]sx?):\d+\b|"
                   r"[-+]\s+\S)", re.I)
_FILE = re.compile(r"^\s*(?:FAIL|FAILED)\s+(.+?(?:\.(?:[cm]?[jt]sx?|py|go|rs)))(?:\s|$)")
_FLAT = re.compile(r"^\s*(?:(?:FAILED|ERROR)\s+\S+::\S+|test\s+\S+\s+\.\.\. FAILED)")
_END = re.compile(r"^\s*(?:(?:=== (?:RUN|PAUSE|CONT)|--- (?:PASS|SKIP):|PASS\s)|"
                  r"test\s+\S+\s+\.\.\. (?:ok|ignored)|=+\s*(?:short test summary|warnings summary|FAILURES))")
_GO_START = re.compile(r"^=== RUN\s+(\S+)")
_GO_STATUS = re.compile(r"^\s*--- (?:PASS|FAIL|SKIP):")
_GO_FAILURE = re.compile(r"^\s*--- FAIL:\s*(\S+)")


def compress(raw, question, budget, counter, *, command='', tool='', variant=''):
    lines = [_ANSI.sub('', line).rstrip() for line in raw.splitlines()]
    summaries = []
    failures = []
    suite = ''
    label = ''
    details = []
    go_diagnostics = {}
    go_active = ''
    def finish():
        if label:
            # Retain identity and the first diagnostic lines as an atomic record.
            visible = list(dict.fromkeys(details))
            if len(visible) > 9:
                visible = [*visible[:8], f'[… {len(visible) - 9} diagnostic lines omitted …]', visible[-1]]
            failures.append('\n'.join([label, *visible]))
    for line in lines:
        stripped = line.strip()
        if _GO_START.match(line):
            go_active = _GO_START.match(line)[1]
            go_diagnostics.setdefault(go_active, [])
        elif go_active and _DIAG.match(line) and not _GO_STATUS.match(line):
            go_diagnostics[go_active].append(line)
        if _GO_STATUS.match(line):
            go_active = ''
        if _SUMMARY.match(stripped):
            finish()
            label, details = '', []
            summaries.append(stripped)
        elif _FLAT.match(line):
            finish()
            label, details = '', []
            failures.append(stripped)
        elif _FILE.match(line):
            finish()
            suite = _FILE.match(line)[1].strip()
            label, details = stripped, []
        elif _CASE.match(line):
            finish()
            go = _GO_FAILURE.match(line)
            label = suite + ' | ' + stripped if suite and not go else stripped
            details = list(go_diagnostics.get(go[1], ())) if go else []
        elif stripped.startswith("thread ") and " panicked at " in stripped and not label:
            label, details = stripped, []
        elif _END.match(line):
            finish()
            label, details = '', []
        elif label and _DIAG.match(line):
            details.append(line)
    finish()
    failures = list(dict.fromkeys(failures))
    summaries = list(dict.fromkeys(summaries))
    if not summaries and not failures:
        return None
    # Preserve final counts as a unit. For Go's per-package output retain every failed
    # package and the last package result without making every successful package mandatory.
    mandatory = [row for row in summaries if not re.match(r'^ok\s+\S+\s+\d', row, re.I)]
    if summaries and summaries[-1] not in mandatory:
        mandatory.append(summaries[-1])
    footer = '\n'.join(mandatory)
    padding = counter.text('\n' + footer) if footer else 0
    if footer and counter.text(footer) > budget:
        return None
    if not failures:
        # An unrecognised reporter may provide a recognisable summary. In a failing run
        # do not strip its diagnostic context merely because we recognised the counts.
        failed = re.search(r'\b[1-9]\d* (?:failed|errors?)\b|^FAIL\s|test result: FAILED', footer, re.I | re.M)
        return None if failed else footer or None
    records = failures
    words = set(re.findall(r"[\w.-]{2,}", question.casefold()))
    def priority(i):
        row = records[i]
        # Prefer the diagnostic with identity over a bare file marker.
        return (-len(words.intersection(re.findall(r"[\w.-]+", row.casefold()))),
                '\n' not in row, i)
    view = ranked_lines(records, sorted(range(len(records)), key=priority), budget - padding, counter)
    if not view:
        return None
    rich = [row for row in failures if '\n' in row]
    if rich and not any(row in view for row in rich):
        return None
    result = (view + '\n' + footer) if footer else view
    return result if counter.text(result) <= budget else None
