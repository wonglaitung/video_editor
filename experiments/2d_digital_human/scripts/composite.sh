#!/usr/bin/env bash
set -euo pipefail

WORK="${1:?usage: composite.sh <workdir> <lipsync.mp4> <out.mp4>}"
VIDEO="${2:?usage: composite.sh <workdir> <lipsync.mp4> <out.mp4>}"
OUT="${3:?usage: composite.sh <workdir> <lipsync.mp4> <out.mp4>}"

ffmpeg -y -v error \
  -loop 1 -framerate 25 -i "$WORK/background.png" \
  -i "$VIDEO" \
  -loop 1 -framerate 25 -i "$WORK/video_mask.png" \
  -loop 1 -framerate 25 -i "$WORK/overlay.png" \
  -filter_complex "\
[1:v]scale=1280:720,setsar=1,format=rgba[vid];\
[2:v]format=gray[mask];\
[vid][mask]alphamerge[rounded];\
[0:v][rounded]overlay=320:140:shortest=1[base];\
[base][3:v]overlay=0:0,\
subtitles=$WORK/sub.srt:force_style='FontName=Noto Sans CJK SC,FontSize=28,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=1,MarginV=42'[v]" \
  -map "[v]" -map 1:a \
  -c:v libx264 -crf 20 -preset medium \
  -c:a aac -b:a 160k -shortest \
  "$OUT"

echo "output -> $OUT"
