#!/usr/bin/env bash
# Encodes renders/loop_frames into the delivery loop and a still sheet of its story beats. Run from the project root.
set -e
F=renders/loop_frames
[ "$(ls $F/f_*.png | wc -l)" = 144 ] || { echo "expected 144 frames in $F"; exit 1; }
ffmpeg -loglevel error -y -framerate 24 -start_number 1 -i $F/f_%04d.png -c:v libx264 -preset slow -crf 14 \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart renders/miso_01_loop.mp4
a=(); for n in 0008 0036 0041 0056 0065 0073 0077 0118; do a+=(-i $F/f_$n.png); done
ffmpeg -loglevel error -y "${a[@]}" -filter_complex "[0][1][2][3]hstack=inputs=4[t];[4][5][6][7]hstack=inputs=4[u];[t][u]vstack,scale=2160:-2" -frames:v 1 renders/miso_01_loop_beats.png
ffprobe -v error -count_frames -select_streams v -show_entries stream=codec_name,width,height,r_frame_rate,nb_read_frames:format=duration -of default=nw=1 renders/miso_01_loop.mp4
