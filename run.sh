#!/usr/bin/env bash
# Helper: ./run.sh build [args] | ./run.sh check | ./run.sh views OUT ENGINE SIZE VIEWS [FRAME] | ./run.sh py SCRIPT [args]
cd "$(dirname "$0")"
# Blender 5.3: set BLENDER, or write the path of the program into a file named .blender-path, or have it on the PATH
B="${BLENDER:-$(cat .blender-path 2>/dev/null || command -v blender)}"
[ -n "$B" ] || { echo "Blender not found: set BLENDER to its program file"; exit 1; }
# the checks run in Blender's own Python, which brings NumPy; set PYTHON to use another one
P="${PYTHON:-$(ls "${B%/*}"/5.3/python/bin/python* "${B%/*}"/../Resources/5.3/python/bin/python* 2>/dev/null | head -1)}"
case "$1" in
  build) shift; "$B" -b --factory-startup --python-exit-code 1 --python scripts/miso_build.py -- "$@" ;;
  views) shift; "$B" -b --factory-startup blender/miso_01.blend --python-exit-code 1 --python scripts/miso_views.py -- "$@" ;;
  check) mkdir -p review/check; "$B" -b --factory-startup blender/miso_01.blend --python-exit-code 1 --python scripts/miso_dump.py -- review/check/motion.npz | grep -E "DUMP|Error|line" && "$P" scripts/miso_check.py review/check/motion.npz | tee review/check/report.txt; exit ${PIPESTATUS[0]} ;;
  selftest) "$P" scripts/miso_selftest.py | tee review/check/selftest.txt; exit ${PIPESTATUS[0]} ;;
  ranges) "$B" -b --factory-startup blender/miso_01.blend --python-exit-code 1 --python scripts/miso_ranges.py -- x | grep -E "DUMP|Error|line" && "$P" scripts/miso_ranges.py | tee review/check/ranges.txt ;;
  py) S="$2"; shift 2; "$B" -b --factory-startup blender/miso_01.blend --python-exit-code 1 --python "$S" -- "$@" ;;
esac
# ./run.sh sheet OUT.png COLS IMG... : contact sheet
if [ "$1" = sheet ]; then shift; o="$1"; c="$2"; shift 2; a=(); for i in "$@"; do a+=(-i "$i"); done
  n=$#; f=""; for ((i=0;i<n;i++)); do f+="[$i]scale=640:-2[s$i];"; done; for ((i=0;i<n;i++)); do f+="[s$i]"; done
  l=""; for ((i=0;i<n;i++)); do x=$((i%c)); y=$((i/c)); xs=0; for ((k=0;k<x;k++)); do xs+="+w0"; done; ys=0; for ((k=0;k<y;k++)); do ys+="+h0"; done; l+="${xs}_${ys}|"; done
  ffmpeg -loglevel error -y "${a[@]}" -filter_complex "${f}xstack=inputs=$n:layout=${l%|}:fill=gray" -frames:v 1 "$o"; fi
