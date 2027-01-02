#!/usr/bin/env python3
"""YouTube 素材生成：缩略图与描述文件"""

import os

from PIL import Image, ImageDraw

from render_pillow import FONT_BOLD, FONT_REGULAR, load_font

W, H = 1280, 720
BG = (14, 17, 22)
FG = (255, 255, 255)
MUTED = (154, 164, 178)
CARD = (22, 27, 34)
ACCENT = (62, 166, 255)


def fmt_ts(seconds):
    seconds = max(0, int(round(seconds)))
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _wrap(text, font, max_width, max_lines=2):
    lines, current = [], ""
    for ch in str(text):
        if ch == "\n":
            lines.append(current)
            current = ""
            continue
        if font.getlength(current + ch) <= max_width:
            current += ch
        else:
            lines.append(current)
            current = ch
    if current:
        lines.append(current)
    if len(lines) > max_lines:
        kept = lines[:max_lines]
        kept[-1] = kept[-1][:-1] + "…"
        return kept
    return lines


def _fit_lines(text, max_width, start, max_lines=2, bold=True):
    candidates = FONT_BOLD if bold else FONT_REGULAR
    for size in range(start, 24, -2):
        font = load_font(candidates, size)
        lines = _wrap(text, font, max_width, max_lines)
        if len(lines) <= max_lines and all(font.getlength(line) <= max_width for line in lines):
            return lines, font, size
    return lines, font, size


def make_thumbnail(title, subtitle, right_img, out, output_label="", full_bleed=False,
                   safe_area=True):
    if full_bleed and right_img and os.path.exists(right_img):
        return make_hero_thumbnail(title, subtitle, right_img, out, output_label,
                                   safe_area=safe_area)

    img = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(img)

    title_lines, title_font, title_size = _fit_lines(title, 530, 68, 2, bold=True)
    y = 110
    bar_h = (title_size + 14) * len(title_lines)
    draw.rectangle([64, y + 6, 72, y + 6 + bar_h], fill=ACCENT)
    for line in title_lines:
        draw.text((96, y), line, font=title_font, fill=FG)
        y += title_size + 14

    y += 14
    sub_text = subtitle if isinstance(subtitle, str) else " · ".join(subtitle or [])
    if sub_text:
        sub_font = load_font(FONT_REGULAR, 27)
        for line in _wrap(sub_text, sub_font, 530, 2):
            draw.text((98, y), line, font=sub_font, fill=MUTED)
            y += 38

    if output_label:
        draw.text((98, H - 70), output_label, font=load_font(FONT_REGULAR, 22), fill=MUTED)

    if right_img and os.path.exists(right_img):
        shot = Image.open(right_img).convert("RGB")
        box = (650, 140, 1210, 580)
        shot.thumbnail((box[2] - box[0], box[3] - box[1]), Image.LANCZOS)
        sx = box[0] + (box[2] - box[0] - shot.width) // 2
        sy = box[1] + (box[3] - box[1] - shot.height) // 2
        draw.rounded_rectangle(
            [sx - 16, sy - 16, sx + shot.width + 16, sy + shot.height + 16],
            radius=16, fill=CARD, outline=(60, 68, 80), width=2,
        )
        img.paste(shot, (sx, sy))
        draw.rectangle([sx, sy + shot.height + 22, sx + 150, sy + shot.height + 28], fill=ACCENT)

    img.save(out)
    return out


def make_hero_thumbnail(title, subtitle, image_path, out, output_label="", safe_area=True):
    src = Image.open(image_path).convert("RGB")
    if safe_area:
        from render_pillow import fit_safe
        img = fit_safe(src, (W, H)).convert("RGBA")
    else:
        scale = max(W / src.width, H / src.height)
        src = src.resize((max(W, int(src.width * scale)), max(H, int(src.height * scale))), Image.LANCZOS)
        left = (src.width - W) // 2
        top = (src.height - H) // 2
        img = src.crop((left, top, left + W, top + H)).convert("RGBA")

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for x in range(W):
        alpha = int(205 * max(0.0, 1 - x / (W * 0.78)))
        od.line([(x, 0), (x, H)], fill=(8, 10, 14, alpha))
    for y in range(int(H * 0.58), H):
        alpha = int(90 * (y - H * 0.58) / (H * 0.42))
        od.line([(0, y), (W, y)], fill=(8, 10, 14, alpha))
    img = Image.alpha_composite(img, overlay)

    draw = ImageDraw.Draw(img)
    title_lines, title_font, title_size = _fit_lines(title, 650, 92, 3, bold=True)
    y = 92
    bar_h = (title_size + 16) * len(title_lines)
    draw.rectangle([72, y + 8, 82, y + 8 + bar_h], fill=(255, 111, 174, 255))
    for line in title_lines:
        draw.text((108, y), line, font=title_font, fill=(255, 255, 255, 255),
                  stroke_width=6, stroke_fill=(8, 10, 14, 190))
        y += title_size + 16

    y += 10
    sub_text = subtitle if isinstance(subtitle, str) else " · ".join(subtitle or [])
    if sub_text:
        sub_font = load_font(FONT_REGULAR, 30)
        for line in _wrap(sub_text, sub_font, 620, 2):
            draw.text((110, y), line, font=sub_font, fill=(246, 246, 246, 255),
                      stroke_width=4, stroke_fill=(8, 10, 14, 180))
            y += 42

    if output_label:
        draw.text((110, H - 68), output_label, font=load_font(FONT_REGULAR, 22),
                  fill=(230, 230, 230, 255), stroke_width=3, stroke_fill=(8, 10, 14, 180))

    img.convert("RGB").save(out)
    return out


def make_description(title, summary, chapters, tags, notes, out, srt_name="",
                     width=1920, height=1080, fps=30, title_alternatives=None):
    tags = [str(t).strip() for t in (tags or []) if str(t).strip()]
    hashtags = " ".join("#" + t.replace(" ", "").replace(",", "") for t in tags[:5])
    alternatives = [str(a).strip() for a in (title_alternatives or []) if str(a).strip()]

    lines = ["# YouTube 发布信息", "", "## 标题（建议）", "", title, ""]
    if alternatives:
        lines.extend(["**备选标题：**", ""])
        lines.extend(f"- {alt}" for alt in alternatives)
        lines.append("")
    lines.extend(["## 描述", "", summary.strip(), ""])
    chapters = [(t, label) for t, label in (chapters or []) if label]
    if len(chapters) >= 3:
        chapters.sort()
        if chapters[0][0] > 0:
            chapters.insert(0, (0, "开场"))
        lines.append("章节：")
        lines.append("")
        for seconds, label in chapters:
            lines.append(f"{fmt_ts(seconds)} {label}")
        lines.append("")
    if notes:
        lines.extend([notes.strip(), ""])
    if hashtags:
        lines.extend([hashtags, ""])
    lines.extend(["## 标签（逗号分隔）", "", ", ".join(tags), ""])
    lines.extend([
        "## 上传设置建议",
        "",
        f"- 视频：{width}×{height}，{fps}fps，H.264 / AAC",
    ])
    if srt_name:
        lines.append(f"- 字幕：上传同名 `{srt_name}`，语言选中文（简体）")
    lines.extend([
        "- 缩略图：`thumbnail.png`",
        "- 类别：科学与技术",
        "- 语言：中文（简体）",
        "- 允许嵌入",
    ])

    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines).rstrip() + "\n")
    return out
