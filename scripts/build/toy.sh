#!/bin/sh
# toy.sh STEP... : makes the toy from its scripts. BLENDER has to point to Blender 5.3. MISO_CPU=1 works without a graphics card (set up for AMD, see `gpu` in textures.py).
#   build   sculpt, rig, texture maps, clips      -> scripts/blend/miso_v3.blend
#   check   the measurements, stops at a failure
#   export  models and maps for site and release  -> scripts/exports, web/public/miso
#   strings what the controls do to the skeleton, for the pose lab, after export
#   plates  the final pictures                    -> scripts/exports/plates
#   box     artwork, pictures and model of his box
#   film    three clips as a film, needs ffmpeg   -> scripts/exports/film
#   scene   the scene for people who download it  -> scripts/exports/release/miso_01_plain.blend
cd "$(dirname "$0")/../.." || exit 1; set -e; : "${BLENDER:=$(cat .blender-path 2>/dev/null || echo blender)}"; W="$(cygpath -m "$PWD" 2>/dev/null || pwd)"
PY="$("$BLENDER" -b --factory-startup --python-expr 'import sys; print("PYTHON", sys.exec_prefix)' 2>/dev/null | tr -d '\r' | sed -n 's/^PYTHON //p')"; for p in "$PY/bin/python.exe" "$PY/bin/python3.13" "$PY/bin/python3"; do [ -x "$p" ] && { PY="$p"; break; }; done
bl() { b="$1"; s="$2"; shift 2; "$BLENDER" -b $b --python-exit-code 1 --python "$s" -- "$@"; }
T=scripts/blend/wip.blend; M=scripts/blend/miso_v3.blend; mkdir -p scripts/blend scripts/textures scripts/exports
for step in "$@"; do case "$step" in
  build) bl --factory-startup scripts/build/build.py "$W/$T"; bl $T scripts/build/textures.py "$W/scripts/textures" 2048; bl $T scripts/build/anim.py "$W/$M" ;;
  check) for t in cage_check roll_check slosh_check; do "$PY" scripts/tests/$t.py; done; bl $T scripts/tests/lid_check.py; bl $T scripts/tests/contact_check.py rest,settled,leaning,asleep,startled; bl $M scripts/tests/clip_check.py Soak,Sink,Startle,MakeRoom,Serve,LostBean,Greet,Closer,Hop,Dip,Rock,TurnAway,Wonder,Nap,Stretch,Groove,Cheer,Sulk ;;
  export) bl $M scripts/build/export.py "$W/scripts/exports/source" proof,maps,colours,glb; "$PY" scripts/tests/glb_arms.py; "$PY" scripts/tests/glb_pieces.py; node scripts/build/glb.mjs; node scripts/build/glb_release.mjs; cp scripts/exports/web/miso.glb scripts/exports/web/*.webp web/public/miso/; "$PY" scripts/build/site_data.py; "$PY" scripts/build/trace.py web/src/data/trace.json ;;
  strings) bl $M scripts/build/strings.py "$W/scripts/exports/strings.json"; "$PY" scripts/tests/strings_check.py 3600; cp scripts/exports/strings.json web/public/miso/strings.json; "$PY" scripts/tests/strings_golden.py web/tests/strings.golden.json ;;
  plates) bl $M scripts/build/plates.py "$W/scripts/exports/plates" all 1 160 ;;
  box) node scripts/design/box/art.mjs; bl $M scripts/build/box.py "$W/scripts/exports/plates" all 1 160; bl $M scripts/build/box.py "$W/scripts/exports/release/miso_01_box.glb" glb; bl $M scripts/build/box.py "$W/web/src/data/box.json" fit ;;
  film) SAMPLES=96 bl $M scripts/build/playblast.py "$W/scripts/exports/film" Startle:film,LostBean:film,Hop:film 0 1 1080x1350 1; sh scripts/build/encode.sh scripts/exports/film scripts/exports/film/miso_01_film.mp4 Startle_film LostBean_film Hop_film ;;
  scene) bl $M scripts/build/release_blend.py "$W/scripts/exports/release/miso_01_plain.blend" ;;
  *) echo "toy.sh build|check|export|strings|plates|box|film|scene"; exit 2 ;;
esac; done
