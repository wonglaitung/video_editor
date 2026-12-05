#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

OUT="$(mktemp /tmp/ve_smoke_XXXXXX).mp4"
SRT="${OUT%.mp4}.srt"
LOG="/tmp/ve_smoke.log"
trap 'rm -f "$OUT" "$SRT"' EXIT

python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard tests/fixtures/storyboard.smoke.json \
  --out "$OUT" \
  --tts command \
  --tts-command "ffmpeg -y -v error -f lavfi -i anullsrc=r=44100:cl=stereo -t 0.6 {out}" \
  >"$LOG" 2>&1 || { echo "generate failed:"; tail -30 "$LOG"; exit 1; }

python3 - "$OUT" "$SRT" <<'PY'
import os
import subprocess
import sys

out, srt = sys.argv[1], sys.argv[2]
assert os.path.exists(out), "no output video"
assert os.path.exists(srt), "no srt"

pix = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt", "-of", "csv=p=0", out],
    capture_output=True, text=True, check=True,
).stdout.strip()
assert pix == "yuv420p", f"pix_fmt={pix}"

dur = float(subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out],
    capture_output=True, text=True, check=True,
).stdout)
assert dur > 1.0, f"duration={dur}"

subprocess.run(["ffmpeg", "-v", "error", "-i", out, "-f", "null", "-"], check=True)
print(f"OK duration={dur:.2f}s pix_fmt={pix}")
PY

echo "smoke test passed"
