#!/bin/sh
# encode.sh FOLDER OUT.mp4 CLIP... : the numbered pictures of several clips as one film, 24 pictures a second. Needs ffmpeg.
[ -n "$3" ] || { sed -n 2p "$0"; exit 2; }; d="$1"; out="$2"; shift 2; n=0; f=""
for c in "$@"; do n=$((n + 1)); done; i=0; for c in "$@"; do set -- "$@" -framerate 24 -i "$d/$c/%04d.jpg"; f="$f[$i:v]"; i=$((i + 1)); done; shift $n
"${FFMPEG:-ffmpeg}" -hide_banner -loglevel warning -y "$@" -filter_complex "${f}concat=n=$n:v=1:a=0,scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p" -r 24 -c:v libx264 -preset slow -crf 15 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart -map_metadata -1 -fflags +bitexact "$out"
