#!/usr/bin/env python3
"""
TTS 配音流水线：统一语速配音 + 按配音时长重排画面 + 重建字幕/进度条

用法:
    python3 dub.py --video clean.mp4 --srt clean.srt --output dubbed.mp4
    python3 dub.py --video clean.mp4 --srt clean.srt --output dubbed.mp4 --rate "+35%" --voice zh-CN-YunyangNeural

假设 --srt 与 --video 使用同一时间轴，且字幕覆盖整段视频。
"""

import argparse
import asyncio
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import edge_tts
import numpy as np
import soundfile as sf

SR = 44100


def to_ms(ts):
    h, m, r = ts.split(":")
    s, ms = r.split(",")
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(ms)


def ms_to_ts(ms):
    ms = max(0, int(round(ms)))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_srt(path):
    cues = []
    for block in re.split(r"\n\s*\n", open(path, encoding="utf-8").read().strip()):
        lines = [x for x in block.splitlines() if x.strip()]
        if len(lines) < 3:
            continue
        a, b = lines[1].split("-->")
        cues.append([to_ms(a.strip()), to_ms(b.strip()), " ".join(lines[2:])])
    return cues


def run(cmd):
    subprocess.run(cmd, check=True)


def probe(args):
    return subprocess.run(
        ["ffprobe", "-v", "error", *args],
        stdout=subprocess.PIPE, text=True, check=True,
    ).stdout.strip()


def decode(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-af", "aresample=44100", "-ac", "1", "-f", "f32le", "-"],
        stdout=subprocess.PIPE, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


async def synth(text, path, voice, rate):
    await edge_tts.Communicate(text, voice, rate=rate).save(path)


def video_duration(path):
    return float(probe(["-show_entries", "format=duration", "-of", "csv=p=0", path]))


def video_fps(path):
    raw = probe(["-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", path])
    try:
        num, den = raw.split("/")
        return max(1, round(int(num) / int(den)))
    except Exception:
        return 30


def main():
    parser = argparse.ArgumentParser(description="TTS 配音并重排画面/字幕")
    parser.add_argument("--video", required=True, help="无字幕源视频（时间轴需与 --srt 一致）")
    parser.add_argument("--srt", required=True, help="与源视频同时间轴的字幕")
    parser.add_argument("--output", required=True)
    parser.add_argument("--voice", default="zh-CN-XiaoxiaoNeural")
    parser.add_argument("--rate", default="+45%", help="TTS 统一语速，如 +45%%")
    parser.add_argument("--gap", type=float, default=0.12, help="每条之间留白秒数")
    parser.add_argument("--font", default="Noto Sans CJK SC")
    parser.add_argument("--font-size", type=int, default=22)
    parser.add_argument("--fps", type=int, default=0, help="输出帧率，0 则沿用源视频")
    parser.add_argument("--crf", default="20")
    parser.add_argument("--preset", default="medium")
    parser.add_argument("--no-progress", action="store_true")
    args = parser.parse_args()

    total_src = video_duration(args.video)
    fps = args.fps or video_fps(args.video)
    cues = parse_srt(args.srt)
    work = tempfile.mkdtemp(prefix="dub_")

    segs = []
    for i, (a, b, text) in enumerate(cues, 1):
        start = max(0.0, min(total_src, a / 1000))
        end = max(0.0, min(total_src, b / 1000))
        if end <= start:
            end = min(total_src, start + 0.3)
        mp3 = os.path.join(work, f"seg_{i:02d}.mp3")
        asyncio.run(synth(text, mp3, args.voice, args.rate))
        audio = decode(mp3)
        dur = len(audio) / SR
        segs.append({
            "start": start, "end": end, "text": text, "audio": audio,
            "dur": dur, "total": dur + args.gap,
        })

    offset = 0.0
    for seg in segs:
        seg["timeline"] = offset
        offset += seg["total"]
    total_out = offset
    print(f"cues={len(segs)} voice={args.voice} rate={args.rate} total={total_out:.2f}s")

    for i, seg in enumerate(segs, 1):
        span = seg["end"] - seg["start"]
        factor = seg["total"] / span
        run([
            "ffmpeg", "-y", "-ss", f"{seg['start']:.3f}", "-t", f"{span:.3f}", "-i", args.video,
            "-vf", f"setpts=(PTS-STARTPTS)*{factor:.6f},fps={fps}",
            "-an", "-c:v", "libx264", "-crf", args.crf, "-preset", "veryfast",
            "-pix_fmt", "yuv420p", os.path.join(work, f"v_{i:02d}.mp4"),
        ])
        print(f"video {i:>2}/{len(segs)} {seg['start']:6.2f}-{seg['end']:6.2f} -> {seg['total']:5.2f}s")

    with open(os.path.join(work, "list.txt"), "w") as f:
        for i in range(1, len(segs) + 1):
            f.write(f"file '{work}/v_{i:02d}.mp4'\n")
    video = os.path.join(work, "video.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(work, "list.txt"), "-c", "copy", video])

    master = np.zeros(int(total_out * SR) + SR, dtype=np.float32)
    for seg in segs:
        pos = int(round(seg["timeline"] * SR))
        a = seg["audio"].copy()
        fade = int(0.008 * SR)
        if len(a) > 2 * fade:
            a[:fade] *= np.linspace(0, 1, fade)
            a[-fade:] *= np.linspace(1, 0, fade)
        master[pos:pos + len(a)] += a
    peak = float(np.max(np.abs(master))) or 1.0
    master = master[: int(round(total_out * SR))] / peak * 0.89
    audio = os.path.join(work, "audio.wav")
    sf.write(audio, np.column_stack([master, master]), SR, subtype="PCM_16")

    srt_path = os.path.join(work, "sub.srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segs, 1):
            f.write(f"{i}\n{ms_to_ts(seg['timeline'] * 1000)} --> {ms_to_ts((seg['timeline'] + seg['dur']) * 1000)}\n{seg['text']}\n\n")

    style = (
        f"FontName={args.font},FontSize={args.font_size},PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BorderStyle=1,Outline=1,Shadow=1,MarginV=18"
    )
    video_sub = os.path.join(work, "video_sub.mp4")
    run([
        "ffmpeg", "-y", "-i", video, "-vf", f"subtitles={srt_path}:force_style='{style}'",
        "-an", "-c:v", "libx264", "-crf", args.crf, "-preset", args.preset,
        "-pix_fmt", "yuv420p", video_sub,
    ])

    out_srt = str(Path(args.output).with_suffix(".srt"))
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write(open(srt_path, encoding="utf-8").read())

    if args.no_progress:
        run([
            "ffmpeg", "-y", "-i", video_sub, "-i", audio, "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
            "-movflags", "+faststart", args.output,
        ])
    else:
        progress = Path(__file__).resolve().parents[2] / "video-subtitle" / "scripts" / "progress_bar.py"
        run([
            sys.executable, str(progress), video_sub, args.output,
            "--audio", audio, "--crf", args.crf, "--preset", args.preset,
        ])

    print(f"done -> {args.output} ({total_out:.2f}s), srt -> {out_srt}")


if __name__ == "__main__":
    main()
