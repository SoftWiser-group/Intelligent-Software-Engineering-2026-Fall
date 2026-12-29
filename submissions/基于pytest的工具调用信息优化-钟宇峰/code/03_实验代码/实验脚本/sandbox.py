"""Offline WSL runner. Only mount project, runtime and the designated output."""
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parents[1]
ENV = Path(os.environ.get("OBSVIEW_ENV", Path.home() / "obsview-validation")).resolve()


def python_mounts(*envs):
    """Support both relative venv links and absolute uv-managed interpreter aliases."""
    roots = {}
    for name in envs:
        env = ENV / name
        link = env / "bin/python"
        if not link.is_file():
            raise FileNotFoundError(f"缺少 Python 环境 {link}，请参阅 04_复现与核验/复现说明.md")
        actual = link.resolve().parents[1]
        if not actual.is_relative_to("/usr") and not actual.is_relative_to(env):
            roots[actual] = actual
        if link.is_symlink():
            alias = Path(os.path.abspath(link.parent / os.readlink(link))).parents[1]
            if not alias.is_relative_to("/usr") and not alias.is_relative_to(env):
                roots[alias] = actual
        roots[env] = env
    return [entry for dest, src in roots.items() for entry in ("--ro-bind", str(src), str(dest))]


def main(mode, command):
    if mode not in ("offline", "local") or not command:
        raise SystemExit("Use offline.sh COMMAND ... or local.sh SCRIPT ...")
    model = mode == "local"
    args = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--ro-bind", "/usr", "/usr", "--symlink", "usr/bin", "/bin",
            "--symlink", "usr/lib", "/lib", "--symlink", "usr/lib64", "/lib64",
            "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp"]
    for item in ("/etc/ld.so.cache", "/etc/passwd", "/etc/hosts"):
        if Path(item).is_file():
            args.extend(["--ro-bind", item, item])
    envs = [".venv"]
    if model or (ENV / ".adapter/bin/python").is_file():
        envs.append(".adapter")
    args += python_mounts(*envs)
    args += ["--ro-bind", PACKAGE, PACKAGE, "--chdir", HERE]
    env = dict(HOME="/tmp", OBSVIEW_ENV=str(ENV), PATH=f"{ENV}/.venv/bin:/usr/bin:/bin",
               MSWEA_SILENT_STARTUP="1", LITELLM_LOCAL_MODEL_COST_MAP="True",
               PYTHONPATH=f"{PACKAGE}/03_实验代码:{PACKAGE}/03_实验代码/mini-swe-agent/src",
               LANG="C.UTF-8", PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
               TIKTOKEN_CACHE_DIR=str(PACKAGE / "03_实验代码/vocab"))
    if "OBSVIEW_OUT" in os.environ:
        out = Path(os.environ["OBSVIEW_OUT"]).resolve()
        if not out.is_dir() or out.parent != PACKAGE or out.name.startswith(("0", ".")):
            raise ValueError("请使用包内独立的新输出目录")
        env["OBSVIEW_OUT"] = str(out)
        args += ["--bind", out, out]
    else:
        args += ["--bind", HERE, HERE]
    if model:
        install = Path(os.environ.get("OBSVIEW_OLLAMA_HOME", Path.home() / ".local")).resolve()
        weights = Path(os.environ.get("OBSVIEW_MODELS", Path.home() / ".ollama/models")).resolve()
        args += ["--ro-bind", "/sys", "/sys",
                 "--ro-bind", install / "bin/ollama", "/opt/bin/ollama",
                 "--ro-bind", install / "lib/ollama", "/opt/lib/ollama",
                 "--ro-bind", weights, "/models"]
        if Path("/dev/dxg").exists():
            args += ["--dev-bind", "/dev/dxg", "/dev/dxg"]
            env["LD_LIBRARY_PATH"] = "/usr/lib/wsl/lib"
        env.update(PATH="/opt/bin:" + env["PATH"], OLLAMA_MODELS="/models", OLLAMA_NO_CLOUD="1",
                   OLLAMA_NOPRUNE="1", OLLAMA_HOST="127.0.0.1:11434")
        command = ["/bin/bash", "serve_local.sh", *command]
    for k, v in env.items():
        args += ["--setenv", k, v]
    return subprocess.call([*args, *command])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
