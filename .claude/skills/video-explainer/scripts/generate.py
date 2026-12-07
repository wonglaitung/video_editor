#!/usr/bin/env python3
"""
教程视频生成编排器：分镜 JSON -> TTS -> Pillow 渲染 -> 合成

用法:
    python3 generate.py --storyboard story.json --out final.mp4
    python3 generate.py --storyboard story.json --out final.mp4 --tts edge
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile

import soundfile as sf

from compose import build_srt, concat_audio, concat_videos, finalize, add_bgm
from render_pillow import render_slide
import render_animated
import comfy
import youtube
from tts import synthesize

DEFAULT_FORBIDDEN = [
    "ICBC (Asia) · Financial Technology Department",
    "ICBC (Asia)",
    "ICBC",
    "Industry Exchange · 2026",
    "Industry Exchange",
    "Financial Technology Department",
    "工银亚洲",
    "金融科技部",
]


def forbidden_terms():
    extra = os.environ.get("VIDEO_EXPLAINER_FORBIDDEN", "")
    terms = list(DEFAULT_FORBIDDEN) + [t.strip() for t in extra.split(",") if t.strip()]
    return list(dict.fromkeys(terms))


def check_forbidden(text, where, terms):
    low = text.lower()
    hits = [t for t in terms if t.lower() in low]
    if hits:
        raise SystemExit(f"[保密红线] {where} 命中禁止内容：{', '.join(hits)}")



def parse_resolution(value, default=(1920, 1080)):
    if not value:
        return default
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return int(value[0]), int(value[1])
    if isinstance(value, str) and "x" in value:
        w, h = value.lower().split("x", 1)
        return int(w), int(h)
    return default


def even(value):
    return value if value % 2 == 0 else value - 1


def main():
    parser = argparse.ArgumentParser(description="从分镜生成教程视频")
    parser.add_argument("--storyboard", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--tts", default="auto", help="auto/cosyvoice2/piper/edge/command")
    parser.add_argument("--voice", default=None, help="edge 音色或 CosyVoice 说话人")
    parser.add_argument("--tts-rate", default=None, help="edge 语速，如 +10%%")
    parser.add_argument("--tts-model", default=None, help="本地 TTS 模型路径/目录")
    parser.add_argument("--speaker", default=None, help="CosyVoice2 说话人")
    parser.add_argument("--tts-command", default=None, help="自定义 TTS 命令模板")
    parser.add_argument("--resolution", default=None)
    parser.add_argument("--fps", type=int, default=0)
    parser.add_argument("--theme", default=None)
    parser.add_argument("--tail", type=float, default=0.25, help="每段结尾留白秒数")
    parser.add_argument("--font", default="Noto Sans CJK SC")
    parser.add_argument("--font-size", type=int, default=22)
    parser.add_argument("--crf", default="20")
    parser.add_argument("--preset", default="medium")
    parser.add_argument("--no-progress", action="store_true")
    parser.add_argument("--transition", default="fade", choices=["fade", "none"], help="段落转场")
    parser.add_argument("--transition-duration", type=float, default=0.2)
    parser.add_argument("--bgm", default=None)
    parser.add_argument("--bgm-volume", type=float, default=0.15)
    parser.add_argument("--bgm-fade", type=float, default=1.0)
    parser.add_argument("--no-duck", action="store_true", help="背景乐不按旁白自动闪避")
    parser.add_argument("--no-youtube", action="store_true", help="不生成 YouTube 描述与缩略图")
    parser.add_argument("--youtube-title", default=None)
    parser.add_argument("--youtube-tags", default=None, help="逗号分隔的标签")
    parser.add_argument("--comfy-workflow", default=None, help="ComfyUI API 工作流（默认 MiniMax H3 T2V）")
    parser.add_argument("--comfy-timeout", type=int, default=1800)
    parser.add_argument("--no-comfy-cache", action="store_true")
    parser.add_argument("--keep-work", action="store_true")
    args = parser.parse_args()

    data = json.load(open(args.storyboard, encoding="utf-8"))
    terms = forbidden_terms()
    check_forbidden(json.dumps(data, ensure_ascii=False), "分镜", terms)
    segments_in = data.get("segments") or []
    if not segments_in:
        sys.exit("分镜为空")

    width, height = parse_resolution(args.resolution or data.get("resolution"))
    width, height = even(width), even(height)
    fps = args.fps or int(data.get("fps", 30))
    theme = args.theme or data.get("theme", "dark")
    work = tempfile.mkdtemp(prefix="explainer_")
    print(f"segments={len(segments_in)} {width}x{height}@{fps} theme={theme} work={work}")

    segments = []
    sections = []
    start = 0.0
    for i, item in enumerate(segments_in, 1):
        narration = item.get("narration") or item.get("text") or ""
        visual = item.get("visual") or {"type": "bullets", "title": narration[:16], "items": [narration]}
        if visual.get("type") == "section":
            sections.append((start, visual.get("title") or visual.get("number") or "章节"))
        audio = os.path.join(work, f"seg_{i:02d}.wav")
        used = synthesize(
            narration, audio, engine=args.tts,
            voice=args.voice or data.get("voice"),
            rate=args.tts_rate, model=args.tts_model,
            speaker=args.speaker, command=args.tts_command,
        )
        info = sf.info(audio)
        audio_dur = info.frames / info.samplerate
        total = audio_dur + args.tail

        fade = args.transition != "none" and item.get("transition", "fade") != "none"
        td = min(args.transition_duration, total / 4)
        vf_parts = [f"scale={width}:{height}"]
        if fade:
            vf_parts.append(f"fade=t=in:st=0:d={td:.3f}")
            vf_parts.append(f"fade=t=out:st={total - td:.3f}:d={td:.3f}")
        vf_parts.append("format=yuv420p")
        vf = ",".join(vf_parts)

        seg_video = os.path.join(work, f"seg_{i:02d}.mp4")
        built = False
        if visual.get("type") == "video":
            clip = visual.get("path")
            if not clip:
                prompt = visual.get("prompt")
                if not prompt:
                    sys.exit("video 类型需要 path 或 prompt")
                clip = comfy.generate_clip(
                    prompt,
                    duration=visual.get("duration", 3.0),
                    seed=visual.get("seed"),
                    megapixels=visual.get("megapixels", 0.3),
                    aspect=visual.get("aspect", "16:9 (Widescreen)"),
                    workflow_path=args.comfy_workflow,
                    cache=not args.no_comfy_cache,
                    timeout=args.comfy_timeout,
                )
            video_parts = [
                f"scale={width}:{height}:force_original_aspect_ratio=increase",
                f"crop={width}:{height}",
                f"fps={fps}",
            ]
            if fade:
                video_parts.append(f"fade=t=in:st=0:d={td:.3f}")
                video_parts.append(f"fade=t=out:st={total - td:.3f}:d={td:.3f}")
            video_parts.append("format=yuv420p")
            subprocess.run([
                "ffmpeg", "-y", "-stream_loop", "-1", "-i", clip,
                "-t", f"{total:.3f}", "-vf", ",".join(video_parts), "-an",
                "-c:v", "libx264", "-crf", args.crf, "-preset", "veryfast",
                "-pix_fmt", "yuv420p", "-r", str(fps), seg_video,
            ], check=True)
            built = True

        if not built:
            animated = visual.get("animate") and render_animated.render_segment(
                visual, (width, height), theme, total, fps,
                os.path.join(work, f"seg_{i:02d}_raw.mp4"),
                crf=args.crf, preset="veryfast", index=i, total=len(segments_in),
            )
            if animated:
                subprocess.run([
                    "ffmpeg", "-y", "-i", os.path.join(work, f"seg_{i:02d}_raw.mp4"),
                    "-t", f"{total:.3f}", "-vf", vf, "-an",
                    "-c:v", "libx264", "-crf", args.crf, "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", "-r", str(fps), seg_video,
                ], check=True)
            else:
                png = os.path.join(work, f"seg_{i:02d}.png")
                if visual.get("type") == "chart" and visual.get("engine") == "matplotlib":
                    import render_mpl
                    render_mpl.render_png(visual, size=(width, height), theme_name=theme, out=png)
                else:
                    render_slide(visual, size=(width, height), theme_name=theme, index=i, total=len(segments_in)).save(png)
                subprocess.run([
                    "ffmpeg", "-y", "-loop", "1", "-framerate", str(fps), "-i", png,
                    "-t", f"{total:.3f}", "-vf", vf, "-an",
                    "-c:v", "libx264", "-crf", args.crf, "-preset", "veryfast",
                    "-pix_fmt", "yuv420p", "-r", str(fps), seg_video,
                ], check=True)

        segments.append({
            "audio": audio, "audio_dur": audio_dur, "total": total,
            "start": start, "text": narration, "video": seg_video,
        })
        start += total
        print(f"seg {i:>2}/{len(segments_in)} tts={used} audio={audio_dur:5.2f}s total={total:5.2f}s")

    video = os.path.join(work, "video.mp4")
    concat_videos([s["video"] for s in segments], video)

    audio = os.path.join(work, "audio.wav")
    concat_audio(segments, audio)
    if args.bgm:
        mixed = os.path.join(work, "audio_bgm.wav")
        add_bgm(audio, args.bgm, mixed, volume=args.bgm_volume, duration=start,
                duck=not args.no_duck, fade=args.bgm_fade)
        audio = mixed

    srt = os.path.join(work, "sub.srt")
    build_srt(segments, srt)
    check_forbidden(open(srt, encoding="utf-8").read(), "字幕", terms)

    finalize(
        video, audio, srt, args.out, progress=not args.no_progress,
        font=args.font, font_size=args.font_size, crf=args.crf, preset=args.preset,
        workdir=work,
    )
    out_srt = os.path.splitext(args.out)[0] + ".srt"
    with open(out_srt, "w", encoding="utf-8") as f:
        f.write(open(srt, encoding="utf-8").read())

    if not args.no_youtube:
        yt = data.get("youtube") or {}
        title_visual = next(
            (s["visual"] for s in segments_in if (s.get("visual") or {}).get("type") == "title"), {}
        )
        title = (
            args.youtube_title or yt.get("title") or data.get("title")
            or title_visual.get("text") or os.path.splitext(os.path.basename(args.out))[0]
        )
        subtitle = yt.get("subtitle") or title_visual.get("subtitle")
        agenda = next(
            (s["visual"] for s in segments_in if (s.get("visual") or {}).get("type") == "agenda"), {}
        )
        if not subtitle:
            subtitle = " · ".join((agenda.get("items") or [])[:3])
        summary = yt.get("description") or data.get("description")
        if not summary:
            items = agenda.get("items") or []
            summary = ("本片结构：" + "、".join(items) + "。") if items else title
        tags = (
            [t.strip() for t in args.youtube_tags.split(",") if t.strip()]
            if args.youtube_tags else (yt.get("tags") or ["教程", "AI", "技术"])
        )
        notes = yt.get("notes") or ""

        priority = ["diagram", "compare", "steps", "chart", "image_grid", "image", "code", "bullets"]
        visuals = [s.get("visual") or {} for s in segments_in]
        diagrams = [v for v in visuals if v.get("type") == "diagram"]
        chosen = next((v for v in diagrams if v.get("layout") in ("layers", "tracks")), None)
        if not chosen and diagrams:
            chosen = diagrams[0]
        if not chosen:
            for kind in priority:
                chosen = next((v for v in visuals if v.get("type") == kind), None)
                if chosen:
                    break
        thumb_src = None
        if chosen:
            thumb_src = os.path.join(work, "thumb_src.png")
            try:
                render_slide(chosen, size=(width, height), theme_name=theme, index=1, total=1).save(thumb_src)
            except Exception:
                thumb_src = None

        outdir = os.path.dirname(os.path.abspath(args.out)) or "."
        thumb_title = yt.get("thumbnail_title") or title
        thumb = youtube.make_thumbnail(thumb_title, subtitle, thumb_src, os.path.join(outdir, "thumbnail.png"))
        desc = youtube.make_description(
            title, summary, sections, tags, notes,
            os.path.join(outdir, "youtube_description.md"),
            srt_name=os.path.basename(out_srt), width=width, height=height, fps=fps,
            title_alternatives=yt.get("title_alternatives"),
        )
        print(f"youtube -> {desc}, {thumb}")

    print(f"done -> {args.out} ({start:.2f}s), srt -> {out_srt}")
    if not args.keep_work:
        import shutil
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
