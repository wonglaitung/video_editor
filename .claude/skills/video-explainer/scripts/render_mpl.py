#!/usr/bin/env python3
"""matplotlib 图表渲染：静态 PNG 与生长动画视频"""

import math
import os
import shutil
import subprocess
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402

from render_pillow import FONT_BOLD, FONT_REGULAR, THEMES, find_font  # noqa: E402


def _hex(rgb):
    return "#%02x%02x%02x" % rgb


def _fp(candidates, size):
    return FontProperties(fname=find_font(candidates), size=size)


def render_png(spec, size=(1920, 1080), theme_name="dark", out="chart.png",
               scale=1.0, show_values=True):
    theme = THEMES.get(theme_name, THEMES["dark"])
    w, h = size
    dpi = 100
    fig = plt.figure(figsize=(w / dpi, h / dpi), dpi=dpi)
    fig.patch.set_facecolor(_hex(theme["bg"]))
    ax = fig.add_axes([0.13, 0.22, 0.76, 0.55])
    ax.set_facecolor(_hex(theme["bg"]))

    raw = [float(x) for x in spec.get("data", [1, 2, 3])]
    data = [v * scale for v in raw]
    labels = spec.get("labels") or [str(i + 1) for i in range(len(raw))]
    accent, muted, fg = _hex(theme["accent"]), _hex(theme["muted"]), _hex(theme["fg"])
    xs = list(range(len(data)))
    kind = spec.get("chart", "bar")

    if kind == "line":
        ax.plot(xs, data, color=accent, linewidth=5, marker="o", markersize=10)
        offsets = (0, 14)
    else:
        ax.bar(xs, data, color=accent, width=0.55)
        offsets = (0, 8)

    if show_values:
        for i, v in enumerate(data):
            ax.annotate(f"{raw[i]:g}", (i, v), textcoords="offset points", xytext=offsets,
                        ha="center", fontproperties=_fp(FONT_REGULAR, 22), color=fg)

    if spec.get("title"):
        fig.text(120 / w, 1 - 90 / h, spec["title"], fontproperties=_fp(FONT_BOLD, 34),
                 color=fg, ha="left", va="top")

    ax.set_xticks(xs)
    ax.set_xticklabels(labels, fontproperties=_fp(FONT_REGULAR, 20), color=muted)
    ax.tick_params(axis="y", colors=muted)
    for lbl in ax.get_yticklabels():
        lbl.set_fontproperties(_fp(FONT_REGULAR, 18))
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(muted)
    ax.grid(axis="y", color=muted, alpha=0.15)
    ax.set_ylim(0, max(data) * 1.15 if data else 1)

    fig.savefig(out, facecolor=fig.get_facecolor())
    plt.close(fig)
    return out


def render_video(spec, size, theme, duration, fps, out, crf="20", preset="medium",
                 index=1, total=1):
    anim_fps = 12
    frames = max(2, math.ceil(duration * anim_fps))
    work = tempfile.mkdtemp(prefix="mpl_")
    try:
        for j in range(frames):
            p = (j + 1) / frames
            p = 1 - (1 - p) ** 3
            path = os.path.join(work, f"f_{j:04d}.png")
            render_png(spec, size=size, theme_name=theme, out=path, scale=p, show_values=p >= 0.8)
        subprocess.run([
            "ffmpeg", "-y", "-framerate", str(anim_fps), "-i", os.path.join(work, "f_%04d.png"),
            "-t", f"{duration:.3f}", "-vf", f"scale={size[0]}:{size[1]},fps={fps},format=yuv420p",
            "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p", out,
        ], check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return True
