#!/usr/bin/env python3
"""
脚本转分镜：把 Markdown 风格脚本转换成 video-explainer 的分镜 JSON

用法:
    python3 storyboard.py --script script.md --out storyboard.json
    python3 storyboard.py --script script.md --out storyboard.json --resolution 1920x1080 --fps 30
"""

import argparse
import json
import re


def clean(text):
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"\*([^*]+)\*", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text.strip()


def strip_heading(line):
    return re.sub(r"^#+\s*", "", line).strip()


def is_bullet(line):
    return bool(re.match(r"^\s*([-*+]|\d+[.)])\s+", line))


def bullet_text(line):
    return re.sub(r"^\s*([-*+]|\d+[.)])\s+", "", line).strip()


def join_sentence(text):
    text = text.strip()
    if text and text[-1] not in "。！？.!?":
        text += "。"
    return text


def content_segment(lines, heading):
    lines = [line for line in lines if line.strip()]
    if not lines:
        return None
    if all(is_bullet(line) for line in lines):
        items = [clean(bullet_text(line)) for line in lines]
        narration = "；".join(item.rstrip("。；") for item in items)
        narration = join_sentence(narration)
        return {
            "narration": narration,
            "visual": {"type": "bullets", "title": heading or "要点", "items": items, "animate": True},
        }
    text = " ".join(clean(line) for line in lines)
    return {
        "narration": join_sentence(text),
        "visual": {"type": "text", "title": heading or "", "text": text},
    }


def parse(script, resolution, fps, theme):
    blocks, current = [], []
    for line in script.splitlines():
        if line.strip() == "":
            if current:
                blocks.append(current)
                current = []
        else:
            current.append(line.rstrip())
    if current:
        blocks.append(current)

    segments = []
    heading = None
    for block in blocks:
        first = block[0].strip()
        if first.startswith("#"):
            level = len(re.match(r"^(#+)", first).group(1))
            heading = strip_heading(first)
            rest = [line for line in block[1:] if line.strip()]
            if rest:
                seg = content_segment(rest, heading)
                if seg:
                    segments.append(seg)
            elif level == 1:
                segments.append({
                    "narration": join_sentence(clean(heading)),
                    "visual": {"type": "title", "text": clean(heading)},
                })
                heading = None
        else:
            seg = content_segment([line for line in block if line.strip()], heading)
            if seg:
                segments.append(seg)
    return {
        "resolution": resolution,
        "fps": fps,
        "theme": theme,
        "segments": segments,
    }


def main():
    parser = argparse.ArgumentParser(description="脚本转分镜 JSON")
    parser.add_argument("--script", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--resolution", default="1920x1080")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--theme", default="dark")
    args = parser.parse_args()

    w, h = (int(x) for x in args.resolution.lower().split("x", 1))
    data = parse(open(args.script, encoding="utf-8").read(), [w, h], args.fps, args.theme)
    if not data["segments"]:
        raise SystemExit("脚本为空或无法解析")
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"{len(data['segments'])} segments -> {args.out}")


if __name__ == "__main__":
    main()
