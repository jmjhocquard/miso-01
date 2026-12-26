#!/bin/sh
# MISO from nothing: surfaces, body, moves, files for the page.   sh scripts/build/miso.sh [surfaces|body|moves|page ...]
# BLENDER = the program (5.3); CPU=1 without a graphics card. What people take away is made by renew.sh.
cd "$(dirname "$0")/../.." || exit 1; set -e; : "${BLENDER:=$(cat .blender-path 2>/dev/null || echo blender)}"; W="$(cygpath -m "$PWD" 2>/dev/null || pwd)"
: "${PYTHON:=$(ls "$(dirname "$BLENDER")"/*/python/bin/python* 2>/dev/null | head -1)}"; [ $# -gt 0 ] || set -- surfaces body moves page
LOG="${TMPDIR:-/tmp}/miso-build.log"; run() { what=$1; shift; "$@" > "$LOG" 2>&1 || { tail -25 "$LOG"; echo "STOPPED"; exit 1; }; grep "$what" "$LOG" | tail -4 || true; }      # a step that fails stops everything
for step in "$@"; do echo "== $step"; case $step in
  surfaces) "$PYTHON" scripts/build/bowls.py; "$PYTHON" scripts/build/maps.py bowls ;;
  body) mkdir -p scripts/blend; run "points\|SAVED" "$BLENDER" -b --factory-startup --python-exit-code 1 --python scripts/build/model.py -- "$W/scripts/blend/miso.blend"
        run "OUT\|EXPORT" "$BLENDER" -b scripts/blend/miso.blend --python-exit-code 1 --python scripts/build/export.py -- "$W/scripts/exports/raw" ;;
  moves) run clips "$PYTHON" scripts/anim/bake.py; run GOLDEN "$PYTHON" scripts/build/golden.py; run "with findings" "$PYTHON" scripts/anim/check.py ;;
  page) node scripts/build/pack.mjs all ;;
  *) echo "unknown step $step"; exit 1 ;; esac; done
