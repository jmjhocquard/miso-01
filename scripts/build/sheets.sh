#!/bin/sh
# sh scripts/build/sheets.sh SHOTS SIZE clip ...   -> scripts/review/clips/NAME.jpg
cd "$(dirname "$0")/../.."; B="$(cat .blender-path)"; W="$(cygpath -m "$PWD")"; export NODE_PATH=$PWD/web/node_modules; K=$1; PX=$2; shift 2
"$B" -b $W/scripts/blend/miso.blend --python scripts/build/sheet.py -- $W/scripts/review/frames $K $PX "$@" 2>&1 | grep -i "error\|Trace\|  File"
for n in "$@"; do node scripts/build/grid.cjs scripts/review/clips/$n.jpg $K $PX $(ls -t scripts/review/frames/${n}_a_*.png | head -$K | sort) $(ls -t scripts/review/frames/${n}_b_*.png | head -$K | sort); done
