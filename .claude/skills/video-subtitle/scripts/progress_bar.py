#!/usr/bin/env python3
"""
顶部进度条叠加工具

用法:
    python3 progress_bar.py in.mp4 out.mp4
    python3 progress_bar.py in.mp4 out.mp4 --audio audio.wav
    python3 progress_bar.py in.mp4 out.mp4 --audio none --height 6 --color FF7A45

注意: 叠加带透明通道的 PNG 会让输出变成 yuv444p，脚本已强制 format=yuv420p。
"""

import argparse
import os
import subprocess
import tempfile

from PIL import Image


def probe_value(args):
    return subprocess.run(
        ["ffprobe", "-v", "error", *args],
        stdout=subprocess.PIPE, text=True, check=True,
    ).stdout.strip()


def video_width(path):
    return int(probe_value(["-select_streams", "v:0", "-show_entries", "stream=width", "-of", "csv=p=0", path]))


def duration(path):
    return float(probe_value(["-show_entries", "format=duration", "-of", "csv=p=0", path]))


def has_audio(path):
    return bool(probe_value(["-select_streams", "a:0", "-show_entries", "stream=index", "-of", "csv=p=0", path]))


def main():
    parser = argparse.ArgumentParser(description="顶部进度条叠加工具")
    parser.add_argument("input")
    parser.add_argument("output")
    parser.add_argument("--height", type=int, default=4)
    parser.add_argument("--color", default="3EA6FF", help="HEX 颜色，如 3EA6FF")
    parser.add_argument("--alpha", type=int, default=230, help="填充不透明度 0-255")
    parser.add_argument("--track-alpha", type=float, default=0.22, help="底轨不透明度 0-1")
    parser.add_argument("--audio", default="copy", help="copy | none | 音频文件路径")
    parser.add_argument("--crf", default="20")
    parser.add_argument("--preset", default="medium")
    args = parser.parse_args()

    width = video_width(args.input)
    total = duration(args.input)
    color = args.color.lstrip("#")
    rgb = tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))

    with tempfile.TemporaryDirectory() as tmp:
        fill = os.path.join(tmp, "fill.png")
        Image.new("RGBA", (width, args.height), (*rgb, args.alpha)).save(fill)

        cmd = ["ffmpeg", "-y", "-i", args.input, "-i", fill]
        if args.audio not in ("none", "copy"):
            cmd += ["-i", args.audio]

        cmd += [
            "-filter_complex",
            f"[0:v]drawbox=x=0:y=0:w=iw:h={args.height}:color=black@{args.track_alpha}:t=fill[bg];"
            f"[bg][1:v]overlay=x='-w+w*t/{total:.6f}':y=0:eval=frame,format=yuv420p[v]",
            "-map", "[v]",
        ]

        if args.audio == "none":
            cmd += ["-an"]
        elif args.audio == "copy":
            if has_audio(args.input):
                cmd += ["-map", "0:a", "-c:a", "copy"]
            else:
                cmd += ["-an"]
        else:
            cmd += ["-map", "2:a", "-c:a", "aac", "-b:a", "160k", "-shortest"]

        cmd += [
            "-c:v", "libx264", "-crf", args.crf, "-preset", args.preset,
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", args.output,
        ]
        subprocess.run(cmd, check=True)
    print(f"done -> {args.output}")


if __name__ == "__main__":
    main()
