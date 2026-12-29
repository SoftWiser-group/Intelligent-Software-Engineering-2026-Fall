#!/bin/bash
set -eu
cd "$(dirname "$0")"
v=$(realpath "${OBSVIEW_ENV:-$HOME/obsview-validation}")
exec bash offline.sh "$v/.adapter/bin/python" "$@"
