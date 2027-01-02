#!/usr/bin/env python3
"""
教程视频生成编排器：分镜 JSON -> TTS -> Pillow 渲染 -> 合成

用法:
    python3 generate.py --storyboard story.json --out final.mp4
    python3 generate.py --storyboard story.json --out final.mp4 --tts edge
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import soundfile as sf

from compose import (
    add_bgm,
    apply_transition,
    build_srt,
    concat_audio,
    concat_videos,
    finalize,
    pick_transition,
)
from render_pillow import render_slide, render_video_overlay, render_keyword_overlay
import render_animated
import render_ui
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


DEFAULT_COMFY_PROMPT = (
    "cinematic corporate technology background, dark blue and charcoal, "
    "abstract data and security architecture, slow camera move, realistic, "
    "no text, no logos, no people"
)


AROLL_TYPES = {"text", "paragraph", "bullets", "compare", "steps", "quote"}


def should_aroll(visual):
    if visual.get("aroll") is False:
        return False
    if visual.get("aroll") is True:
        return True
    return visual.get("type", "bullets") in AROLL_TYPES


def aroll_spec(visual, narration, duration, args):
    seed = visual.get("seed")
    if seed is None:
        seed = int(hashlib.sha1(narration.encode("utf-8")).hexdigest()[:8], 16)
    prompt = visual.get("comfy_prompt") or visual.get("prompt") or (
        "cinematic abstract main shot, sculptural glass and volumetric light, "
        "dark blue and charcoal palette, slow camera move, realistic, "
        "no text, no logos, no people"
    )
    return {
        "type": "video",
        "prompt": prompt,
        "duration": min(max(3.0, duration), args.aroll_duration),
        "seed": seed,
        "megapixels": float(visual.get("comfy_megapixels", args.aroll_megapixels)),
        "aspect": visual.get("comfy_aspect", "16:9 (Widescreen)"),
    }


def extract_last_frame(clip, out):
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-sseof", "-0.2", "-i", clip,
        "-frames:v", "1", "-update", "1", out,
    ], check=True)
    return out


def extract_first_frame(clip, out):
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-i", clip,
        "-frames:v", "1", "-update", "1", out,
    ], check=True)
    return out


def auto_section_spec(visual):
    title = visual.get("title", "")
    subtitle = visual.get("subtitle", "")
    seed = visual.get("seed")
    if seed is None:
        seed = int(hashlib.sha1(f"{title}|{subtitle}".encode("utf-8")).hexdigest()[:8], 16)
    spec = {
        "type": "video",
        "prompt": visual.get("comfy_prompt") or visual.get("prompt") or DEFAULT_COMFY_PROMPT,
        "duration": float(visual.get("comfy_duration", 4.0)),
        "seed": seed,
        "megapixels": float(visual.get("comfy_megapixels", 0.35)),
        "aspect": visual.get("comfy_aspect", "16:9 (Widescreen)"),
    }
    for key in ("number", "title", "subtitle", "part"):
        if visual.get(key):
            spec[key] = visual[key]
    return spec



DATA_TYPES = {"kpi", "chart", "table", "timeline", "funnel", "pyramid", "matrix"}

VARIANTS = [
    {"name": "azure", "accent": (62, 166, 255), "anim_fps": 12},
    {"name": "teal", "accent": (45, 212, 191), "anim_fps": 14},
    {"name": "violet", "accent": (167, 139, 250), "anim_fps": 12},
    {"name": "amber", "accent": (245, 166, 35), "anim_fps": 15},
    {"name": "rose", "accent": (244, 114, 182), "anim_fps": 13},
]


def pick_variant(value, seed):
    if value in (None, "auto"):
        idx = int(hashlib.sha1(str(seed).encode("utf-8")).hexdigest()[:8], 16) % len(VARIANTS)
        return dict(VARIANTS[idx], index=idx)
    for idx, v in enumerate(VARIANTS):
        if v["name"] == value or str(idx + 1) == str(value):
            return dict(v, index=idx)
    sys.exit(f"未知变体: {value}（可选 auto / {' / '.join(v['name'] for v in VARIANTS)}）")


def check_sources(data, segments_in, required):
    if not required:
        return
    missing = []
    for i, item in enumerate(segments_in, 1):
        visual = item.get("visual") or {}
        if visual.get("type") not in DATA_TYPES:
            continue
        src = item.get("source") or visual.get("source") or data.get("sources")
        if not src:
            missing.append(i)
    if missing:
        sys.exit(f"[出处门禁] 含数据的段落缺少 source：{missing}（可在段落、visual 或根节点提供 source）")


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
    parser.add_argument("--transition", default=None,
                        help="段落转场：auto（轮换）/ fade / wipeleft / wiperight / wipeup / wipedown / dissolve / none")
    parser.add_argument("--transition-duration", type=float, default=0.2)
    parser.add_argument("--bgm", default=None)
    parser.add_argument("--bgm-volume", type=float, default=0.15)
    parser.add_argument("--bgm-fade", type=float, default=1.0)
    parser.add_argument("--no-duck", action="store_true", help="背景乐不按旁白自动闪避")
    parser.add_argument("--no-youtube", action="store_true", help="不生成 YouTube 描述与缩略图")
    parser.add_argument("--youtube-title", default=None)
    parser.add_argument("--youtube-tags", default=None, help="逗号分隔的标签")
    parser.add_argument("--comfy", choices=["auto", "on", "off"], default="auto",
                        help="ComfyUI 画面：auto 自动尝试/失败回退，on 强制，off 关闭")
    parser.add_argument("--mode", choices=["explainer", "aroll"], default=None,
                        help="项目模式：explainer(默认)/aroll；也可在分镜根节点写 mode")
    parser.add_argument("--aroll", dest="aroll", action="store_true", default=None,
                        help="显式开启叙述段 ComfyUI 主画面")
    parser.add_argument("--no-aroll", dest="aroll", action="store_false",
                        help="显式关闭叙述段主画面，回退静态版式")
    parser.add_argument("--aroll-duration", type=float, default=10.0)
    parser.add_argument("--aroll-megapixels", type=float, default=0.35)
    parser.add_argument("--comfy-workflow", default=None, help="ComfyUI API 工作流（默认 MiniMax H3 T2V）")
    parser.add_argument("--comfy-timeout", type=int, default=1800)
    parser.add_argument("--no-comfy-cache", action="store_true")
    parser.add_argument("--require-sources", action="store_true",
                        help="出处门禁：含数据的段落必须提供 source，否则拒绝出片")
    parser.add_argument("--variant", default=None,
                        help="每期变体：auto（按分镜自动选）/ azure / teal / violet / amber / rose")
    parser.add_argument("--keep-work", action="store_true")
    args = parser.parse_args()

    data = json.load(open(args.storyboard, encoding="utf-8"))
    mode = args.mode or data.get("mode") or "explainer"
    if mode not in ("explainer", "aroll"):
        sys.exit(f"未知 mode: {mode}")
    aroll = args.aroll if args.aroll is not None else (mode == "aroll")
    terms = forbidden_terms()
    check_forbidden(json.dumps(data, ensure_ascii=False), "分镜", terms)
    segments_in = data.get("segments") or []
    if not segments_in:
        sys.exit("分镜为空")
    check_sources(data, segments_in, args.require_sources or data.get("require_sources", False))

    width, height = parse_resolution(args.resolution or data.get("resolution"))
    width, height = even(width), even(height)
    fps = args.fps or int(data.get("fps", 30))
    theme = args.theme or data.get("theme", "dark")
    transition = args.transition or data.get("transition") or "fade"
    variant = pick_variant(args.variant or data.get("variant"), args.storyboard)
    transition_offset = variant["index"]
    from render_pillow import set_theme_accent
    set_theme_accent(variant["accent"])
    section_backgrounds = data.get("section_backgrounds") or []
    section_no = 0
    work = tempfile.mkdtemp(prefix="explainer_")
    print(f"segments={len(segments_in)} {width}x{height}@{fps} theme={theme} mode={mode} "
          f"transition={transition} variant={variant['name']} work={work}")

    segments = []
    sections = []
    comfy_auto_disabled = False
    aroll_last_frame = None
    start = 0.0
    for i, item in enumerate(segments_in, 1):
        narration = item.get("narration") or item.get("text") or ""
        visual = dict(item.get("visual") or {"type": "bullets", "title": narration[:16], "items": [narration]})
        if (item.get("source") or visual.get("source") or data.get("sources")) and not visual.get("source"):
            visual["source"] = item.get("source") or data.get("sources")
        if visual.get("type") == "ui" and "anim_fps" not in visual:
            visual["anim_fps"] = variant["anim_fps"]
        if visual.get("type") == "section":
            if section_backgrounds and not visual.get("path"):
                visual["path"] = section_backgrounds[
                    (section_no + variant["index"]) % len(section_backgrounds)
                ]
            section_no += 1
        if visual.get("type") == "section" or (
            visual.get("type") in ("video", "ui") and visual.get("part")
        ):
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

        td = min(args.transition_duration, total / 4)
        vf = f"scale={width}:{height},format=yuv420p"
        seg_transition = pick_transition(
            item.get("transition") or transition, i, transition_offset
        )

        seg_video = os.path.join(work, f"seg_{i:02d}.mp4")
        seg_raw = os.path.join(work, f"seg_{i:02d}_raw.mp4")
        built = False
        video_spec = None
        auto_comfy = False
        if visual.get("type") == "video":
            video_spec = visual
        elif (
            visual.get("type") == "section"
            and args.comfy != "off"
            and not comfy_auto_disabled
        ):
            video_spec = auto_section_spec(visual)
            auto_comfy = True
        elif (
            aroll
            and args.comfy != "off"
            and not comfy_auto_disabled
            and should_aroll(visual)
        ):
            video_spec = aroll_spec(visual, narration, total - args.tail, args)
            if aroll_last_frame:
                video_spec["first_frame"] = aroll_last_frame
            auto_comfy = True
        if video_spec is not None:
            try:
                clip = video_spec.get("path")
                if not clip:
                    prompt = video_spec.get("prompt")
                    if not prompt:
                        sys.exit("video 类型需要 path 或 prompt")
                    clip = comfy.generate_clip(
                        prompt,
                        duration=video_spec.get("duration", 3.0),
                        seed=video_spec.get("seed"),
                        megapixels=video_spec.get("megapixels", 0.3),
                        aspect=video_spec.get("aspect", "16:9 (Widescreen)"),
                        workflow_path=args.comfy_workflow,
                        cache=not args.no_comfy_cache,
                        timeout=args.comfy_timeout,
                        first_frame=video_spec.get("first_frame"),
                    )
                if aroll and should_aroll(visual):
                    aroll_last_frame = extract_last_frame(
                        clip, os.path.join(work, f"seg_{i:02d}_last.png")
                    )
            except (Exception, SystemExit) as exc:
                if auto_comfy and args.comfy == "auto":
                    comfy_auto_disabled = True
                    print(f"[comfy] 自动 ComfyUI 画面不可用，回退静态页：{exc}")
                else:
                    raise
            else:
                if video_spec.get("safe_area", not data.get("allow_crop_hero", False)):
                    video_parts = [
                        f"scale={width}:{height}:force_original_aspect_ratio=decrease",
                        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black",
                        f"fps={fps}",
                    ]
                else:
                    video_parts = [
                        f"scale={width}:{height}:force_original_aspect_ratio=increase",
                        f"crop={width}:{height}",
                        f"fps={fps}",
                    ]
                post = ["format=yuv420p"]
                keyword = video_spec.get("keyword")
                section_overlay = any(
                    video_spec.get(k) for k in ("number", "title", "subtitle", "part")
                )
                has_overlay = bool(keyword or section_overlay)
                if has_overlay:
                    overlay_png = os.path.join(work, f"seg_{i:02d}_overlay.png")
                    renderer = render_keyword_overlay if keyword else render_video_overlay
                    renderer(video_spec, size=(width, height), theme_name=theme).save(overlay_png)
                    fc = (
                        f"[0:v]{','.join(video_parts)}[bg];"
                        f"[1:v]format=rgba[ov];"
                        f"[bg][ov]overlay=0:0[comp];"
                        f"[comp]{','.join(post)}[v]"
                    )
                    subprocess.run([
                        "ffmpeg", "-y", "-stream_loop", "-1", "-i", clip,
                        "-loop", "1", "-framerate", str(fps), "-i", overlay_png,
                        "-t", f"{total:.3f}", "-filter_complex", fc, "-map", "[v]", "-an",
                        "-c:v", "libx264", "-crf", args.crf, "-preset", "veryfast",
                        "-pix_fmt", "yuv420p", "-r", str(fps), seg_raw,
                    ], check=True)
                else:
                    post = ",".join(video_parts + post)
                    subprocess.run([
                        "ffmpeg", "-y", "-stream_loop", "-1", "-i", clip,
                        "-t", f"{total:.3f}", "-vf", post, "-an",
                        "-c:v", "libx264", "-crf", args.crf, "-preset", "veryfast",
                        "-pix_fmt", "yuv420p", "-r", str(fps), seg_raw,
                    ], check=True)
                built = True

        if not built and visual.get("type") == "ui":
            render_ui.render_segment(
                visual, (width, height), theme, total, fps, seg_raw,
                crf=args.crf, preset="veryfast", index=i, total=len(segments_in),
                fade=False,
            )
            built = True

        if not built:
            animated = visual.get("animate") and render_animated.render_segment(
                visual, (width, height), theme, total, fps, seg_raw,
                crf=args.crf, preset="veryfast", index=i, total=len(segments_in),
            )
            if not animated:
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
                    "-pix_fmt", "yuv420p", "-r", str(fps), seg_raw,
                ], check=True)

        apply_transition(
            seg_raw, seg_video, seg_transition, total, td,
            width, height, fps, crf=args.crf, preset="veryfast",
        )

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

        priority = [
            "ui", "diagram", "timeline", "kpi", "funnel", "pyramid",
            "table", "mindmap", "matrix", "compare", "steps", "chart",
            "image_grid", "image", "code", "bullets",
        ]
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

        hero = yt.get("hero") or data.get("hero") or {}
        if isinstance(hero, str):
            hero = {"path": hero}
        hero_prompt = hero.get("prompt") or yt.get("hero_prompt") or data.get("hero_prompt")
        hero_path = hero.get("path")
        hero_full = bool(hero.get("full_bleed", True))
        thumb_src = None
        full_bleed = False
        if hero_path and os.path.exists(hero_path):
            thumb_src = hero_path
            full_bleed = hero_full
        elif hero_prompt and args.comfy != "off":
            try:
                hero_clip = comfy.generate_clip(
                    hero_prompt,
                    duration=float(hero.get("duration", 3.0)),
                    seed=hero.get("seed"),
                    megapixels=float(hero.get("megapixels", 0.5)),
                    aspect=hero.get("aspect", "16:9 (Widescreen)"),
                    workflow_path=args.comfy_workflow,
                    cache=not args.no_comfy_cache,
                    timeout=args.comfy_timeout,
                )
                hero_png = os.path.join(work, "hero.png")
                extract_first_frame(hero_clip, hero_png)
                thumb_src = hero_png
                full_bleed = hero_full
            except (Exception, SystemExit) as exc:
                if args.comfy == "on":
                    raise
                print(f"[comfy] hero 封面生成失败，回退静态缩略图：{exc}")
        if not thumb_src and chosen:
            thumb_src = os.path.join(work, "thumb_src.png")
            try:
                render_slide(chosen, size=(width, height), theme_name=theme, index=1, total=1).save(thumb_src)
            except Exception:
                thumb_src = None

        outdir = os.path.dirname(os.path.abspath(args.out)) or "."
        thumb_title = yt.get("thumbnail_title") or title
        thumb = youtube.make_thumbnail(
            thumb_title, subtitle, thumb_src, os.path.join(outdir, "thumbnail.png"),
            full_bleed=full_bleed, safe_area=not data.get("allow_crop_hero", False),
        )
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
