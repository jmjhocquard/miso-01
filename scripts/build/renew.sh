#!/bin/sh
# After a change of the movements: everything that is made from them.   [MOVES="Name Name"] sh scripts/build/renew.sh [PLATE ...]
# The page must be served on port 4321 for the little films. MOVES: only these have changed. BAKED=1: the moves are baked and checked already. PYTHON3: a Python 3.14 (it reads the compressed Blender file).
cd "$(dirname "$0")/../.." || exit 1; set -e; : "${BLENDER:=$(cat .blender-path 2>/dev/null || echo blender)}"; W="$(cygpath -m "$PWD" 2>/dev/null || pwd)"
: "${PYTHON:=$(ls "$(dirname "$BLENDER")"/*/python/bin/python* 2>/dev/null | head -1)}"; LOG="${TMPDIR:-/tmp}/miso-renew.log"
run() { what=$1; shift; "$@" > "$LOG" 2>&1 || { tail -25 "$LOG"; echo "STOPPED"; exit 1; }; grep "$what" "$LOG" | tail -${LINES_:-3} || true; }      # a step that fails stops everything
[ -n "$BAKED" ] || { run clips "$PYTHON" scripts/anim/bake.py $MOVES; run clips node scripts/build/pack.mjs moves; run GOLDEN "$PYTHON" scripts/build/golden.py; run "with findings" env EVERY=1 "$PYTHON" scripts/anim/check.py $MOVES; }
(cd site && run KB node tools/film.mjs $MOVES && run KB node tools/stills.mjs)
[ $# -eq 0 ] || LINES_=30 run PLATE "$BLENDER" -b scripts/blend/miso.blend --python-exit-code 1 --python scripts/build/plates.py -- "$W/scripts/plates" 96 "$@"
run miso node scripts/build/pack.mjs whole; run "SAVED\|HANDLES\|ACTIONS" "$BLENDER" -b scripts/blend/miso.blend --python-exit-code 1 --python scripts/build/actions.py -- "$W/scripts/release/parts/miso-01.blend"
(cd site && run KB env BIG="$W/scripts/release/parts/moods" node tools/film.mjs Happy Shy Sad Surprised Laugh Grumpy Worried Drowsy)
run SHEET node scripts/build/sheet.mjs; LINES_=9 run miso "${PYTHON3:-python}" scripts/build/zips.py; run THUMBS node scripts/build/thumbs.mjs; echo RENEWED
