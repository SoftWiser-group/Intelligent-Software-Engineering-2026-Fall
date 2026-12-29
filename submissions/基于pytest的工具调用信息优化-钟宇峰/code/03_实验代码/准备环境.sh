#!/bin/bash
# Create clean environments only. No model downloads or service startup.
set -eu
cd "$(dirname "$0")"
env_dir=$(realpath -m "${OBSVIEW_ENV:-$HOME/obsview-validation}")
python_bin=${OBSVIEW_PYTHON:-python3.12}
uv_bin=${OBSVIEW_UV:-uv}
if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != "--logs-only" ]; }; then
    echo "用法  bash 03_实验代码/准备环境.sh [--logs-only]" >&2
    exit 2
fi
if ! command -v bwrap >/dev/null || ! command -v python3 >/dev/null; then
    echo "请先安装 bubblewrap 和 Python 3。" >&2
    exit 1
fi
if [ "$#" -eq 0 ] && ! command -v curl >/dev/null; then
    echo "本地模型的启动检查需要 curl。" >&2
    exit 1
fi
mkdir -p "$env_dir"
create_env() {
    dest="$env_dir/$1"
    lock="$(pwd)/requirements-$2.txt"
    if [ -e "$dest" ]; then
        echo "已有目录，保持原样  $dest"
        return
    fi
    if command -v "$uv_bin" >/dev/null; then
        "$uv_bin" venv --python "${OBSVIEW_PYTHON:-3.12.16}" "$dest"
        "$uv_bin" pip install --python "$dest/bin/python" -r "$lock"
        "$uv_bin" pip check --python "$dest/bin/python"
    else
        "$python_bin" -m venv "$dest"
        "$dest/bin/python" -m pip install -r "$lock"
        "$dest/bin/python" -m pip check
    fi
}
create_env .venv pytest
if [ "$#" -eq 0 ]; then
    create_env .adapter agent
fi
echo "实验环境目录  $env_dir"
