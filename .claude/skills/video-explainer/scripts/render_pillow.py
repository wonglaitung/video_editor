#!/usr/bin/env python3
"""
Pillow 幻灯片渲染器：把分镜段落渲染成 1920x1080 图片

支持类型: title / bullets / image / chart / code
"""

import glob
import os

from PIL import Image, ImageDraw, ImageFont

THEMES = {
    "dark": {
        "bg": (14, 17, 22),
        "fg": (255, 255, 255),
        "muted": (154, 164, 178),
        "accent": (62, 166, 255),
        "card": (22, 27, 34),
    },
    "light": {
        "bg": (255, 255, 255),
        "fg": (17, 24, 39),
        "muted": (107, 114, 128),
        "accent": (37, 99, 235),
        "card": (243, 244, 246),
    },
}

FONT_REGULAR = [
    os.path.expanduser("~/.local/share/fonts/NotoSansCJKsc-Regular.otf"),
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]

FONT_BOLD = [
    os.path.expanduser("~/.local/share/fonts/NotoSansCJKsc-Bold.otf"),
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]

FONT_MONO = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
]


def find_font(candidates):
    for path in candidates:
        if os.path.exists(path):
            return path
    for pattern in ("/usr/share/fonts/**/*.ttf", "/usr/share/fonts/**/*.ttc"):
        matches = glob.glob(pattern, recursive=True)
        if matches:
            return matches[0]
    raise RuntimeError("找不到可用字体，请安装 Noto Sans CJK 或其他中文字体")


def load_font(candidates, size):
    path = find_font(candidates)
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.truetype(path, size, index=0)


def wrap_text(text, font, max_width):
    lines, current = [], ""
    for ch in text:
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
    return lines


def draw_lines(draw, lines, font, color, x, y, line_height):
    for line in lines:
        draw.text((x, y), line, font=font, fill=color)
        y += line_height
    return y


def draw_footer(draw, index, total, theme, size, font):
    w, h = size
    draw.text((w - 120, h - 70), f"{index}/{total}", font=font, fill=theme["muted"], anchor="ra")


def canvas(size, theme):
    img = Image.new("RGB", size, theme["bg"])
    return img, ImageDraw.Draw(img)


def render_title(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 96)
    sub_font = load_font(FONT_REGULAR, 44)
    text = spec.get("text") or spec.get("title", "")
    lines = wrap_text(text, title_font, w - 320)
    block_h = len(lines) * 120
    y = (h - block_h) // 2 - 40
    for line in lines:
        draw.text((w // 2, y), line, font=title_font, fill=theme["fg"], anchor="ma")
        y += 120
    draw.rectangle([w // 2 - 80, y + 10, w // 2 + 80, y + 18], fill=theme["accent"])
    subtitle = spec.get("subtitle")
    if subtitle:
        sub_lines = wrap_text(subtitle, sub_font, w - 400)
        y += 60
        for line in sub_lines:
            draw.text((w // 2, y), line, font=sub_font, fill=theme["muted"], anchor="ma")
            y += 60
    draw_footer(draw, index, total, theme, size, load_font(FONT_REGULAR, 28))
    return img


def render_bullets(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 64)
    body_font = load_font(FONT_REGULAR, 46)
    title = spec.get("title", "")
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=title_font, fill=theme["fg"])
    y = 300
    for item in spec.get("items", []):
        draw.ellipse([130, y + 18, 150, y + 38], fill=theme["accent"])
        lines = wrap_text(str(item), body_font, w - 320)
        y = draw_lines(draw, lines, body_font, theme["fg"], 180, y, 62)
        y += 34
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def draw_footer_font():
    return load_font(FONT_REGULAR, 28)


def render_image(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    path = spec.get("path")
    top = 120
    if spec.get("title"):
        title_font = load_font(FONT_BOLD, 56)
        draw.text((120, 90), spec["title"], font=title_font, fill=theme["fg"])
        top = 210
    box = (120, top, w - 120, h - 220)
    if path and os.path.exists(path):
        src = Image.open(path).convert("RGB")
        src.thumbnail((box[2] - box[0], box[3] - box[1]))
        x = box[0] + (box[2] - box[0] - src.width) // 2
        y = box[1] + (box[3] - box[1] - src.height) // 2
        draw.rounded_rectangle([x - 12, y - 12, x + src.width + 12, y + src.height + 12], radius=18, fill=theme["card"])
        img.paste(src, (x, y))
    else:
        draw.text((w // 2, h // 2), "图片缺失", font=load_font(FONT_REGULAR, 48), fill=theme["muted"], anchor="mm")
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_chart(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 56)
    label_font = load_font(FONT_REGULAR, 32)
    title = spec.get("title", "数据")
    draw.text((120, 90), title, font=title_font, fill=theme["fg"])
    raw = [float(x) for x in spec.get("data", [1, 2, 3])]
    p = float(spec.get("scale", 1.0))
    data = [v * p for v in raw]
    show_values = spec.get("show_values", True)
    labels = spec.get("labels") or [str(i + 1) for i in range(len(data))]
    chart = (160, 240, w - 160, h - 240)
    draw.line([chart[0], chart[3], chart[2], chart[3]], fill=theme["muted"], width=3)
    draw.line([chart[0], chart[1], chart[0], chart[3]], fill=theme["muted"], width=3)
    vmax = max(data) or 1
    kind = spec.get("chart", "bar")
    n = len(data)
    if kind == "line":
        points = []
        for i, v in enumerate(data):
            x = chart[0] + (chart[2] - chart[0]) * (i + 0.5) / n
            y = chart[3] - (chart[3] - chart[1]) * (v / vmax) * 0.9
            points.append((x, y))
        if len(points) > 1:
            draw.line(points, fill=theme["accent"], width=6, joint="curve")
        for i, ((x, y), v) in enumerate(zip(points, data)):
            draw.ellipse([x - 9, y - 9, x + 9, y + 9], fill=theme["accent"])
            if show_values:
                draw.text((x, y - 22), f"{raw[i]:g}", font=label_font, fill=theme["fg"], anchor="mb")
    else:
        slot = (chart[2] - chart[0]) / n
        bar_w = slot * 0.55
        for i, v in enumerate(data):
            x = chart[0] + slot * i + (slot - bar_w) / 2
            y = chart[3] - (chart[3] - chart[1]) * (v / vmax) * 0.9
            draw.rounded_rectangle([x, y, x + bar_w, chart[3]], radius=8, fill=theme["accent"])
            if show_values:
                draw.text((x + bar_w / 2, y - 16), f"{raw[i]:g}", font=label_font, fill=theme["fg"], anchor="mb")
    for i, lab in enumerate(labels):
        x = chart[0] + (chart[2] - chart[0]) * (i + 0.5) / n
        draw.text((x, chart[3] + 16), str(lab), font=label_font, fill=theme["muted"], anchor="ma")
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_code(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 52)
    code_font = load_font(FONT_MONO, 34)
    if spec.get("title"):
        draw.text((120, 80), spec["title"], font=title_font, fill=theme["fg"])
    box = [120, 190, w - 120, h - 220]
    draw.rounded_rectangle(box, radius=18, fill=theme["card"])
    code = spec.get("code", "")
    y = box[1] + 36
    for line in str(code).splitlines() or [""]:
        draw.text((box[0] + 36, y), line, font=code_font, fill=theme["fg"])
        y += 48
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


RENDERERS = {
    "title": render_title,
    "bullets": render_bullets,
    "image": render_image,
    "chart": render_chart,
    "code": render_code,
}


def render_slide(spec, size=(1920, 1080), theme_name="dark", index=1, total=1):
    theme = THEMES.get(theme_name, THEMES["dark"])
    kind = spec.get("type", "bullets")
    renderer = RENDERERS.get(kind, render_bullets)
    return renderer(spec, size, theme, index, total)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="渲染分镜幻灯片")
    parser.add_argument("--type", default="title")
    parser.add_argument("--text", default="示例标题")
    parser.add_argument("--title", default="")
    parser.add_argument("--out", required=True)
    parser.add_argument("--theme", default="dark")
    args = parser.parse_args()
    spec = {"type": args.type, "text": args.text, "title": args.title}
    render_slide(spec, theme_name=args.theme).save(args.out)
    print("saved", args.out)
