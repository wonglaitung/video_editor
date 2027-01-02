#!/usr/bin/env python3
"""合成：拼接视频/音频、生成 SRT、烧录字幕、叠加进度条、混音"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 44100
PROGRESS = Path(__file__).resolve().parents[2] / "video-subtitle" / "scripts" / "progress_bar.py"


def run(cmd):
    subprocess.run(cmd, check=True)


TRANSITIONS = ("fade", "wipeleft", "wiperight", "wipeup", "wipedown", "dissolve")


def pick_transition(kind, index, offset=0):
    if kind == "auto" or kind is None:
        return TRANSITIONS[(index - 1 + offset) % len(TRANSITIONS)]
    if kind in TRANSITIONS or kind == "none":
        return kind
    raise ValueError(f"未知转场: {kind}")


def apply_transition(src, out, kind, duration, td, width, height, fps, crf="20", preset="veryfast"):
    if kind == "none" or td <= 0 or duration <= td * 2:
        if os.path.abspath(src) != os.path.abspath(out):
            run(["ffmpeg", "-y", "-v", "error", "-i", src, "-c", "copy", out])
        return
    fade = kind == "fade"
    kind = "fade" if kind == "dissolve" else kind
    td = min(td, duration / 4)
    if fade:
        run([
            "ffmpeg", "-y", "-v", "error", "-i", src,
            "-vf", f"fade=t=in:st=0:d={td:.3f},fade=t=out:st={duration - td:.3f}:d={td:.3f},"
                   f"format=yuv420p",
            "-an", "-c:v", "libx264", "-crf", crf, "-preset", preset,
            "-pix_fmt", "yuv420p", "-r", str(fps), out,
        ])
        return
    fc = (
        f"[0:v]fps={fps},scale={width}:{height},format=yuv420p,setpts=PTS-STARTPTS[seg];"
        f"color=c=black:s={width}x{height}:r={fps}:d={td:.3f},format=yuv420p[bin];"
        f"color=c=black:s={width}x{height}:r={fps}:d={td:.3f},format=yuv420p[bout];"
        f"[bin][seg]xfade=transition={kind}:duration={td:.3f}:offset=0[enter];"
        f"[enter][bout]xfade=transition={kind}:duration={td:.3f}:offset={duration - td:.3f}[v]"
    )
    run([
        "ffmpeg", "-y", "-v", "error", "-i", src,
        "-filter_complex", fc, "-map", "[v]", "-an",
        "-c:v", "libx264", "-crf", crf, "-preset", preset,
        "-pix_fmt", "yuv420p", "-r", str(fps), out,
    ])


def concat_videos(paths, out):
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        for path in paths:
            f.write(f"file '{os.path.abspath(path)}'\n")
        list_path = f.name
    try:
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", out])
    finally:
        os.remove(list_path)


def concat_audio(segments, out):
    tracks = []
    for seg in segments:
        data, sr = sf.read(seg["audio"], dtype="float32", always_2d=True)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        target = int(round(seg["total"] * SR))
        if len(data) > target:
            data = data[:target]
        else:
            data = np.pad(data, ((0, target - len(data)), (0, 0)))
        tracks.append(data)
    mixed = np.concatenate(tracks, axis=0) if tracks else np.zeros((1, 2), dtype=np.float32)
    peak = float(np.max(np.abs(mixed))) or 1.0
    mixed = mixed / peak * 0.89
    sf.write(out, mixed, SR, subtype="PCM_16")


def add_bgm(audio, bgm, out, volume=0.15, duration=None, duck=True, fade=1.0):
    parts = [f"[1:a]volume={volume}", f"afade=t=in:st=0:d={fade:.3f}"]
    if duration:
        out_start = max(0, duration - fade)
        parts.append(f"afade=t=out:st={out_start:.3f}:d={fade:.3f}")
    filters = ",".join(parts) + "[bg]"
    if duck:
        filters += (
            ";[0:a]asplit=2[nar][key];"
            "[bg][key]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=250[duck];"
            "[nar][duck]amix=inputs=2:duration=first:normalize=0[a]"
        )
    else:
        filters += ";[0:a][bg]amix=inputs=2:duration=first:dropout_transition=0[a]"
    cmd = ["ffmpeg", "-y", "-i", audio, "-stream_loop", "-1", "-i", bgm,
           "-filter_complex", filters, "-map", "[a]"]
    if duration:
        cmd += ["-t", f"{duration:.3f}"]
    cmd += ["-ar", str(SR), "-ac", "2", out]
    run(cmd)


def split_subtitle(text, max_chars=28):
    parts = re.split(r"(?<=[。！？；，、：,.!?;:])", text.strip())
    chunks, current = [], ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if len(current) + len(part) <= max_chars:
            current += part
            continue
        if current:
            chunks.append(current)
            current = ""
        while len(part) > max_chars:
            cut = max_chars
            space = part.rfind(" ", 0, max_chars)
            if space > max_chars // 2:
                cut = space
            chunks.append(part[:cut].strip())
            part = part[cut:].strip()
        current = part
    if current:
        chunks.append(current)
    return chunks or [text]


def build_srt(segments, out):
    def ts(ms):
        ms = max(0, int(round(ms)))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    index = 1
    with open(out, "w", encoding="utf-8") as f:
        for seg in segments:
            chunks = split_subtitle(seg["text"])
            total = sum(len(c) for c in chunks) or 1
            cursor = seg["start"]
            for chunk in chunks:
                dur = seg["audio_dur"] * len(chunk) / total
                f.write(
                    f"{index}\n{ts(cursor * 1000)} --> {ts((cursor + dur) * 1000)}\n{chunk}\n\n"
                )
                index += 1
                cursor += dur


def burn_subs(video, srt, out, font="Noto Sans CJK SC", font_size=22, crf="20", preset="medium"):
    style = (
        f"FontName={font},FontSize={font_size},PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,BorderStyle=1,Outline=1,Shadow=1,MarginV=18"
    )
    run([
        "ffmpeg", "-y", "-i", video, "-vf", f"subtitles={os.path.abspath(srt)}:force_style='{style}'",
        "-an", "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p", out,
    ])


def mux(video, audio, out):
    run([
        "ffmpeg", "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out,
    ])


def finalize(video, audio, srt, out, progress=True, font="Noto Sans CJK SC", font_size=22,
             crf="20", preset="medium", workdir=None):
    workdir = workdir or tempfile.mkdtemp(prefix="explainer_")
    video_sub = os.path.join(workdir, "video_sub.mp4")
    burn_subs(video, srt, video_sub, font=font, font_size=font_size, crf=crf, preset=preset)
    if progress:
        run([
            sys.executable, str(PROGRESS), video_sub, out,
            "--audio", audio, "--crf", crf, "--preset", preset,
        ])
    else:
        mux(video_sub, audio, out)
