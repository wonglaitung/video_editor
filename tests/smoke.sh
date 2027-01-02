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

python3 - "$ROOT" "$WORKDIR" <<'PY'
import os
import sys

root, workdir = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, ".claude/skills/video-explainer/scripts"))
from render_pillow import render_slide

specs = {
    "timeline": {"type": "timeline", "title": "时间轴", "events": [{"date": "2024", "title": "起步"}]},
    "kpi": {"type": "kpi", "title": "数字卡", "cards": [{"value": "92%", "label": "准确率"}]},
    "funnel": {"type": "funnel", "title": "漏斗", "stages": [{"label": "访问"}, {"label": "付费"}]},
    "pyramid": {"type": "pyramid", "title": "金字塔", "levels": [{"label": "目标"}]},
    "table": {"type": "table", "title": "表格", "headers": ["维度", "方案"], "rows": [["成本", "低"]]},
    "mindmap": {"type": "mindmap", "title": "导图", "center": "主题", "branches": [{"title": "分支", "items": ["要点"]}]},
    "matrix": {"type": "matrix", "title": "四象限", "cells": [{"title": "立即做"}]},
}
for name, spec in specs.items():
    path = os.path.join(workdir, f"{name}.png")
    img = render_slide(spec, size=(640, 360), theme_name="dark")
    img.save(path)
    assert img.size == (640, 360), f"{name}: {img.size}"
    assert os.path.getsize(path) > 1000, f"{name}: blank output"
print("OK visual types: " + ", ".join(specs))
PY

python3 - "$ROOT" "$WORKDIR" <<'PY'
import os
import subprocess
import sys

root, workdir = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, ".claude/skills/video-explainer/scripts"))
from compose import apply_transition, pick_transition
from generate import check_sources, pick_variant
from render_pillow import fit_safe, render_slide, set_theme_accent
from PIL import Image

seq = [pick_transition("auto", i, 0) for i in range(1, 7)]
assert len(set(seq)) >= 5, f"transition rotation: {seq}"
for kind in ("fade", "wipeleft", "wiperight", "wipeup", "wipedown", "dissolve"):
    src = os.path.join(workdir, "src.mp4")
    dst = os.path.join(workdir, f"tr_{kind}.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=blue:s=320x180:r=30:d=1", src], check=True)
    apply_transition(src, dst, kind, 1.0, 0.2, 320, 180, 30)
    assert os.path.exists(dst) and os.path.getsize(dst) > 500, kind

try:
    check_sources({}, [{"visual": {"type": "kpi"}}], True)
except SystemExit as e:
    assert "出处门禁" in str(e)
else:
    raise AssertionError("source gate did not fire")
check_sources({}, [{"visual": {"type": "kpi"}, "source": "年报 p.42"}], True)

assert len({pick_variant("auto", f"ep{i}")["name"] for i in range(20)}) >= 4
set_theme_accent((255, 0, 0))
img = render_slide({"type": "kpi", "title": "t", "cards": [{"value": "1", "label": "a"}],
                    "source": "示例出处"}, size=(640, 360), theme_name="dark")
assert img.size == (640, 360)
set_theme_accent(None)
safe = fit_safe(Image.new("RGB", (1000, 300), (200, 100, 50)), (640, 360))
assert safe.size == (640, 360)
print("OK transitions / source gate / safe area / variants")
PY

echo "smoke test passed"
