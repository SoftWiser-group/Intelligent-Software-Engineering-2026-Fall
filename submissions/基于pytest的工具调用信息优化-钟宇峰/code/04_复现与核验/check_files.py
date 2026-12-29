"""Check all files included in the course ZIP. Additional user outputs are ignored."""
from pathlib import Path
from hashlib import sha256
import sys

here = Path(__file__).resolve().parent
root = here.parent


def verify():
    seen = set()
    problems = []
    for row in (here / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
        expected, relative = row.split("  ", 1)
        file = root / relative
        if (not file.resolve().is_relative_to(root) or file in seen or not file.is_file()
                or sha256(file.read_bytes()).hexdigest() != expected):
            problems.append(relative)
        seen.add(file)
    if problems or not seen:
        for problem in problems:
            print("缺失或内容不符", problem, file=sys.stderr)
        raise SystemExit("完整性核验失败")
    print(f"SHA-256 核验通过，共 {len(seen):,} 个文件。清单自身和解压后新增的文件不计入。")


if __name__ == "__main__":
    verify()
