"""Build and run C test drivers."""

import json
import re
import subprocess

HEADERS = """#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <limits.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
"""


def driver(task):
    signature = task["signature"]
    entry = signature.split("(")[0].split()[-1]
    declarations = signature.split("(")[1].split(")")[0].split(",")
    lines = [HEADERS, signature + ";", "int main(void) {"]
    expected = []
    for args, answer in task["cases"]:
        lines.append("{")
        params = []
        for i, value in enumerate(args):
            name = f"a{i}"
            if isinstance(value, int):
                params.append(str(value))
            elif isinstance(value, str):
                lines.append(f"char {name}[] = {json.dumps(value)};")
                params.append(name)
            elif not value and declarations[len(params)].count("*") == 2:
                params.extend(["NULL", "0", "NULL"])
            elif value and isinstance(value[0], list):
                for j, row in enumerate(value):
                    lines.append(
                        f"int {name}_{j}[] = {{" + ",".join(map(str, row)) + "};"
                    )
                lines.append(
                    f"int *{name}[] = {{"
                    + ",".join(f"{name}_{j}" for j in range(len(value)))
                    + "};"
                )
                lines.append(
                    f"int {name}_cols[] = {{"
                    + ",".join(str(len(row)) for row in value)
                    + "};"
                )
                params.extend([name, str(len(value)), name + "_cols"])
            else:
                lines.append(
                    f"int {name}[] = {{" + ",".join(map(str, value or [0])) + "};"
                )
                params.extend([name, str(len(value))])
        if isinstance(answer, list):
            lines.append("int n = -1;")
            params.append("&n")
            if answer and isinstance(answer[0], list):
                lines.append("int *width = NULL;")
                params.append("&width")
        if task.get("immutable_input"):
            lines.append("int original[sizeof(a0) / sizeof(int)];")
            lines.append("memcpy(original, a0, sizeof(a0));")
        call = f"{entry}({', '.join(params)})"
        if isinstance(answer, int):
            lines.append(f'printf("%d ", {call});')
            expected.append(answer)
        else:
            matrix = bool(answer) and isinstance(answer[0], list)
            lines.append(f"int {'**' if matrix else '*'}out = {call};")
            lines.append(f"if (n != {len(answer)} || (n > 0 && !out)) return 1;")
            if task.get("immutable_input"):
                lines.append("if (memcmp(original, a0, sizeof(a0)) != 0) return 1;")
            if matrix:
                for j, row in enumerate(answer):
                    lines.append(
                        f"if (!width || width[{j}] != {len(row)} || !out[{j}]) return 1;"
                    )
                    lines.append(
                        f'for(int i=0; i<width[{j}]; ++i) printf("%d ", out[{j}][i]);'
                    )
                    expected.extend(row)
            else:
                lines.append('for(int i=0; i<n; ++i) printf("%d ", out[i]);')
                expected.extend(answer)
        lines.append("}")
    lines.append("return 0; }")
    return "\n".join(lines), " ".join(map(str, expected))


def matches(task, output, expected):
    if not task.get("unordered"):
        return output == expected
    values = output.split()
    offset = 0
    for _, answer in task["cases"]:
        end = offset + len(answer)
        if sorted(values[offset:end]) != sorted(map(str, answer)):
            return False
        offset = end
    return offset == len(values)


def evaluate_code(task, candidate):
    harness, expected = driver(task)
    source = HEADERS + task["signature"] + ";\n" + candidate
    if not re.search(r"\b" + task["entry"] + r"\s*\(", candidate):
        return False, {"error": "Missing entry function"}
    command = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--network=none",
        "--memory=512m",
        "--pids-limit=64",
        "--read-only",
        "--tmpfs",
        "/tmp:exec,size=128m",
        "--user",
        "65534:65534",
        "-w",
        "/tmp",
        "gcc:14",
        "sh",
        "-c",
        'head -c "$1" > solution.c; cat > check.c; '
        "timeout 12 gcc -std=c11 -O1 -fsanitize=undefined -fno-sanitize-recover=all solution.c check.c -lm -o judge && timeout 4 ./judge",
        "judge",
        str(len(source.encode())),
    ]
    result = subprocess.run(
        command, input=(source + harness).encode(), capture_output=True, timeout=45
    )
    if result.returncode in (125, 126, 127):
        raise RuntimeError("Check Docker and the gcc:14 image.")
    output = result.stdout.decode(errors="replace").strip()
    passed = result.returncode == 0 and matches(task, output, expected)
    return passed, {} if passed else {
        "exit": result.returncode,
        "compiler": result.stderr[:1500].decode(errors="replace"),
        "output": output[:500],
    }
