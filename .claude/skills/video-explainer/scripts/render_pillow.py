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


def render_text(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 56)
    body_font = load_font(FONT_REGULAR, 44)
    title = spec.get("title", "")
    y = 110
    if title:
        draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
        draw.text((160, 110), title, font=title_font, fill=theme["fg"])
    blocks, total_h = [], 0
    for para in str(spec.get("text", "")).split("\n"):
        if not para.strip():
            blocks.append(([], 28))
            total_h += 28
            continue
        lines = wrap_text(para.strip(), body_font, w - 320)
        blocks.append((lines, 40))
        total_h += len(lines) * 64 + 40
    y = 270 if title else max(170, (h - total_h) // 2)
    for lines, gap in blocks:
        y = draw_lines(draw, lines, body_font, theme["fg"], 160, y, 64)
        y += gap
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_compare(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 56)
    head_font = load_font(FONT_BOLD, 40)
    body_font = load_font(FONT_REGULAR, 34)
    title = spec.get("title", "对比")
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=title_font, fill=theme["fg"])
    top, bottom, gap = 250, h - 200, 40
    colw = (w - 240 - gap) // 2
    for col, key in enumerate(("left", "right")):
        x = 120 + col * (colw + gap)
        draw.rounded_rectangle([x, top, x + colw, bottom], radius=20, fill=theme["card"])
        side = spec.get(key, {})
        color = theme["accent"] if key == "right" else theme["muted"]
        draw.rectangle([x + 30, top + 36, x + 90, top + 42], fill=color)
        draw.text((x + 30, top + 60), side.get("title", ""), font=head_font, fill=theme["fg"])
        y = top + 140
        for item in side.get("items", []):
            draw.ellipse([x + 30, y + 12, x + 44, y + 26], fill=color)
            lines = wrap_text(str(item), body_font, colw - 100)
            y = draw_lines(draw, lines, body_font, theme["fg"], x + 64, y, 48)
            y += 24
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_steps(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 56)
    num_font = load_font(FONT_BOLD, 36)
    label_font = load_font(FONT_REGULAR, 34)
    title = spec.get("title", "步骤")
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=title_font, fill=theme["fg"])
    steps = [str(s) for s in spec.get("steps", [])]
    n = len(steps)
    if n == 0:
        return img
    x0, x1, line_y = 190, w - 190, 440
    draw.line([x0, line_y, x1, line_y], fill=theme["muted"], width=4)
    slot = (x1 - x0) / n
    for i, text in enumerate(steps):
        x = x0 + slot * (i + 0.5)
        draw.ellipse([x - 34, line_y - 34, x + 34, line_y + 34], fill=theme["accent"])
        draw.text((x, line_y), str(i + 1), font=num_font, fill=theme["bg"], anchor="mm")
        lines = wrap_text(text, label_font, slot - 30)
        y = line_y + 70
        for line in lines:
            draw.text((x, y), line, font=label_font, fill=theme["fg"], anchor="ma")
            y += 48
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_quote(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    quote_font = load_font(FONT_BOLD, 62)
    author_font = load_font(FONT_REGULAR, 36)
    draw.text((140, 120), "“", font=load_font(FONT_BOLD, 180), fill=theme["accent"])
    text = spec.get("text", "")
    lines = wrap_text(text, quote_font, w - 420)
    total_h = len(lines) * 92
    y = (h - total_h) // 2
    for line in lines:
        draw.text((w // 2, y), line, font=quote_font, fill=theme["fg"], anchor="ma")
        y += 92
    author = spec.get("author", "")
    if author:
        draw.text((w - 160, y + 30), f"— {author}", font=author_font, fill=theme["muted"], anchor="ra")
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_image_grid(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 52)
    cap_font = load_font(FONT_REGULAR, 28)
    title = spec.get("title", "")
    if title:
        draw.text((120, 90), title, font=title_font, fill=theme["fg"])
    images = spec.get("images", [])
    n = len(images)
    if n == 0:
        draw.text((w // 2, h // 2), "无图片", font=cap_font, fill=theme["muted"], anchor="mm")
        return img
    cols = 2 if n <= 4 else 3
    rows = -(-n // cols)
    top = 220 if title else 160
    bottom = h - 190
    gap = 30
    cellw = (w - 240 - gap * (cols - 1)) // cols
    cellh = (bottom - top - gap * (rows - 1)) // rows
    for i, item in enumerate(images):
        r, c = divmod(i, cols)
        x = 120 + c * (cellw + gap)
        y = top + r * (cellh + gap)
        draw.rounded_rectangle([x, y, x + cellw, y + cellh], radius=16, fill=theme["card"])
        path = item.get("path") if isinstance(item, dict) else item
        caption = item.get("caption", "") if isinstance(item, dict) else ""
        box_w, box_h = cellw - 24, cellh - (58 if caption else 24)
        if path and os.path.exists(path):
            src = Image.open(path).convert("RGB")
            src.thumbnail((box_w, box_h))
            px = x + (cellw - src.width) // 2
            py = y + 12 + (box_h - src.height) // 2
            img.paste(src, (px, py))
        else:
            draw.text((x + cellw // 2, y + cellh // 2), "缺失", font=cap_font, fill=theme["muted"], anchor="mm")
        if caption:
            draw.text((x + cellw // 2, y + cellh - 42), caption, font=cap_font, fill=theme["muted"], anchor="ma")
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


RENDERERS = {
    "title": render_title,
    "bullets": render_bullets,
    "text": render_text,
    "paragraph": render_text,
    "compare": render_compare,
    "steps": render_steps,
    "quote": render_quote,
    "image_grid": render_image_grid,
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
