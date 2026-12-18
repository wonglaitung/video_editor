#!/usr/bin/env python3
"""轻量动画渲染：要点逐条出现、柱状/折线图生长（纯 Pillow，无外部动画库）"""

import math
import os
import shutil
import subprocess
import tempfile

from render_pillow import render_slide


def _encode_concat(items, size, fps, out, crf, preset):
    work = tempfile.mkdtemp(prefix="anim_")
    list_path = os.path.join(work, "list.txt")
    try:
        with open(list_path, "w", encoding="utf-8") as f:
            for path, duration in items:
                f.write(f"file '{os.path.abspath(path)}'\n")
                f.write(f"duration {duration:.3f}\n")
            f.write(f"file '{os.path.abspath(items[-1][0])}'\n")
        total = sum(d for _, d in items)
        subprocess.run([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path,
            "-vf", f"scale={size[0]}:{size[1]},fps={fps},format=yuv420p",
            "-t", f"{total:.3f}", "-c:v", "libx264", "-crf", crf, "-preset", preset,
            "-pix_fmt", "yuv420p", out,
        ], check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def render_bullets(spec, size, theme, duration, fps, out, crf, preset, index, total):
    items = spec.get("items", [])
    if not items:
        return False
    lead = min(0.8, duration * 0.25)
    per = (duration - lead) / len(items)
    work = tempfile.mkdtemp(prefix="bullets_")
    try:
        slides = []
        for k in range(len(items) + 1):
            sub = dict(spec)
            sub["items"] = items[:k]
            path = os.path.join(work, f"k_{k:02d}.png")
            render_slide(sub, size=size, theme_name=theme, index=index, total=total).save(path)
            slides.append((path, lead if k == 0 else per))
        _encode_concat(slides, size, fps, out, crf, preset)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return True


def render_chart(spec, size, theme, duration, fps, out, crf, preset, index, total):
    anim_fps = 12
    frames = max(2, math.ceil(duration * anim_fps))
    work = tempfile.mkdtemp(prefix="chart_")
    try:
        for j in range(frames):
            p = (j + 1) / frames
            p = 1 - (1 - p) ** 3
            sub = dict(spec)
            sub["scale"] = p
            sub["show_values"] = p >= 0.8
            path = os.path.join(work, f"f_{j:04d}.png")
            render_slide(sub, size=size, theme_name=theme, index=index, total=total).save(path)
        subprocess.run([
            "ffmpeg", "-y", "-framerate", str(anim_fps), "-i", os.path.join(work, "f_%04d.png"),
            "-t", f"{duration:.3f}", "-vf", f"scale={size[0]}:{size[1]},fps={fps},format=yuv420p",
            "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p", out,
        ], check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return True


PROGRESSIVE_KEYS = {
    "timeline": ("events", "items"),
    "kpi": ("cards", "items"),
    "funnel": ("stages", "items"),
    "pyramid": ("levels", "items"),
    "table": ("rows",),
    "mindmap": ("branches", "items"),
    "matrix": ("cells", "items", "quadrants"),
}


def render_progressive(spec, key, size, theme, duration, fps, out, crf, preset,
                       index, total):
    items = spec.get(key) or []
    if not items:
        return False
    lead = min(0.6, duration * 0.20)
    per = (duration - lead) / len(items)
    work = tempfile.mkdtemp(prefix=f"{key}_")
    try:
        slides = []
        for k in range(len(items) + 1):
            sub = dict(spec)
            sub[key] = items[:k]
            path = os.path.join(work, f"k_{k:02d}.png")
            render_slide(sub, size=size, theme_name=theme,
                         index=index, total=total).save(path)
            slides.append((path, lead if k == 0 else per))
        _encode_concat(slides, size, fps, out, crf, preset)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return True


def render_segment(visual, size, theme, duration, fps, out, crf="20", preset="medium",
                   index=1, total=1):
    kind = visual.get("type")
    if kind == "chart" and visual.get("engine") == "matplotlib":
        import render_mpl
        return render_mpl.render_video(visual, size, theme, duration, fps, out, crf, preset, index, total)
    if kind == "bullets":
        return render_bullets(visual, size, theme, duration, fps, out, crf, preset, index, total)
    if kind == "chart":
        return render_chart(visual, size, theme, duration, fps, out, crf, preset, index, total)
    for key in PROGRESSIVE_KEYS.get(kind, ()):
        if render_progressive(visual, key, size, theme, duration, fps,
                              out, crf, preset, index, total):
            return True
    return False
