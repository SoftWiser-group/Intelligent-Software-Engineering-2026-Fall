#!/bin/bash
# This script is invoked by sandbox.py inside an isolated local network.
set -eu
test "$OLLAMA_MODELS" = /models
ollama serve > /tmp/ollama.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in {1..60}; do
    if curl -sSf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
        break
    fi
    sleep 0.25
done
if ! kill -0 "$pid" || ! curl -sSf http://127.0.0.1:11434/api/tags >/dev/null; then
    tail -15 /tmp/ollama.log
    exit 1
fi
"$OBSVIEW_ENV/.adapter/bin/python" "$@" || { tail -15 /tmp/ollama.log; exit 1; }
ollama ps
