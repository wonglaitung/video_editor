#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

WORKDIR="$(mktemp -d /tmp/ve_smoke_XXXXXX)"
OUT="$WORKDIR/out.mp4"
SRT="$WORKDIR/out.srt"
LOG="$WORKDIR/smoke.log"
trap 'rm -rf "$WORKDIR"' EXIT

python3 .claude/skills/video-explainer/scripts/generate.py \
  --storyboard tests/fixtures/storyboard.smoke.json \
  --out "$OUT" \
  --tts command \
  --tts-command "ffmpeg -y -v error -f lavfi -i anullsrc=r=44100:cl=stereo -t 0.6 {out}" \
  --comfy off \
  >"$LOG" 2>&1 || { echo "generate failed:"; tail -30 "$LOG"; exit 1; }

python3 - "$WORKDIR" "$OUT" "$SRT" <<'PY'
import os
import subprocess
import sys

workdir, out, srt = sys.argv[1], sys.argv[2], sys.argv[3]
assert os.path.exists(out), "no output video"
assert os.path.exists(srt), "no srt"
assert os.path.exists(os.path.join(workdir, "youtube_description.md")), "no youtube description"
assert os.path.exists(os.path.join(workdir, "thumbnail.png")), "no thumbnail"
desc = open(os.path.join(workdir, "youtube_description.md"), encoding="utf-8").read()
assert "备选标题" in desc and "备选标题一" in desc, "title alternatives missing"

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
print(f"OK duration={dur:.2f}s pix_fmt={pix} + youtube assets")
PY

echo "smoke test passed"
