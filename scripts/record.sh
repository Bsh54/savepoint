#!/usr/bin/env bash
# Record the screen to assets/demo.mp4 with ffmpeg. Set DISPLAY (e.g. :0) first.
set -euo pipefail
cd "$(dirname "$0")/.."

: "${DISPLAY:?set DISPLAY, for example :0}"
OUT="${1:-assets/demo.mp4}"
mkdir -p "$(dirname "$OUT")"

ffmpeg -y -f x11grab -framerate 30 -video_size 1920x1080 -i "${DISPLAY}+0,0" \
  -c:v libx264 -preset veryfast -crf 20 -pix_fmt yuv420p "$OUT"

echo "wrote $OUT"
