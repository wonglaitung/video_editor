#!/usr/bin/env python3
"""
Pillow 幻灯片渲染器：把分镜段落渲染成 1920x1080 图片

支持类型: title / bullets / compare / steps / chart / code / diagram / timeline / kpi / funnel / pyramid / table / mindmap / matrix 等
"""

import glob
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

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
    "ui": {
        "bg": (244, 244, 242),
        "fg": (30, 34, 40),
        "muted": (107, 114, 128),
        "accent": (62, 139, 255),
        "card": (255, 255, 255),
    },
}

THEMES["viz"] = THEMES["ui"]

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


_ACTIVE_BG = {"path": None, "scrim": 0.62}
_ACTIVE_ACCENT = {"rgb": None}


def fit_safe(src, size, bg=(8, 10, 14)):
    w, h = size
    contained = src.copy()
    contained.thumbnail((w, h), Image.Resampling.LANCZOS)
    backdrop = src.copy()
    scale = max(w / backdrop.width, h / backdrop.height)
    backdrop = backdrop.resize((max(w, int(backdrop.width * scale)),
                                max(h, int(backdrop.height * scale))),
                               Image.Resampling.LANCZOS)
    left = (backdrop.width - w) // 2
    top = (backdrop.height - h) // 2
    backdrop = backdrop.crop((left, top, left + w, top + h))
    backdrop = backdrop.filter(ImageFilter.GaussianBlur(radius=min(w, h) * 0.04))
    backdrop = Image.blend(backdrop, Image.new("RGB", size, bg), 0.35)
    px = (w - contained.width) // 2
    py = (h - contained.height) // 2
    backdrop.paste(contained, (px, py))
    return backdrop


def set_theme_accent(rgb):
    _ACTIVE_ACCENT["rgb"] = tuple(rgb) if rgb else None


def canvas(size, theme, image_path=None, scrim=None):
    if image_path is None and _ACTIVE_BG["path"]:
        image_path, scrim = _ACTIVE_BG["path"], _ACTIVE_BG["scrim"]
    if scrim is None:
        scrim = 0.45
    if not image_path or not os.path.exists(image_path):
        img = Image.new("RGB", size, theme["bg"])
        return img, ImageDraw.Draw(img)
    src = Image.open(image_path).convert("RGB")
    scale = max(size[0] / src.width, size[1] / src.height)
    resized = src.resize((max(size[0], int(src.width * scale)),
                          max(size[1], int(src.height * scale))),
                         Image.Resampling.LANCZOS)
    left = (resized.width - size[0]) // 2
    top = (resized.height - size[1]) // 2
    img = resized.crop((left, top, left + size[0], top + size[1]))
    overlay = Image.new("RGB", size, theme["bg"])
    img = Image.blend(img, overlay, scrim)
    return img, ImageDraw.Draw(img)


def render_title(spec, size, theme, index, total):
    img, draw = canvas(size, theme, spec.get("path"), scrim=0.50)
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
    items = spec.get("items", [])
    title_font = load_font(FONT_BOLD, 64 if w >= 1600 else 52)
    n = len(items)
    body_size = 46 if n <= 3 else (36 if n <= 5 else 30)
    if w < 1600:
        body_size = min(body_size, 34)
    body_font = load_font(FONT_REGULAR, body_size)
    line_h = int(body_size * 1.35)
    gap = 34 if n <= 3 else (18 if n <= 5 else 12)
    title = spec.get("title", "")
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=title_font, fill=theme["fg"])
    y = 290 if n <= 3 else (250 if h >= 650 else 210)
    for item in items:
        draw.ellipse([130, y + 12, 148, y + 30], fill=theme["accent"])
        lines = wrap_text(str(item), body_font, w - 320)[:2]
        y = draw_lines(draw, lines, body_font, theme["fg"], 180, y, line_h)
        y += gap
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
    title = spec.get("title", "对比")
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=title_font, fill=theme["fg"])
    sides = [spec.get(key, {}) for key in ("left", "right")]
    max_items = max(len(side.get("items", [])) for side in sides)
    compact = w < 1600
    body_size = (30 if compact else 34) if max_items <= 3 else (24 if compact else 28)
    line_h = int(body_size * 1.35)
    item_gap = 18 if max_items <= 3 else 10
    body_font = load_font(FONT_REGULAR, body_size)
    top, bottom, gap = 250, h - 110, 40
    colw = (w - 240 - gap) // 2
    for col, (key, side) in enumerate(zip(("left", "right"), sides)):
        x = 120 + col * (colw + gap)
        draw.rounded_rectangle([x, top, x + colw, bottom], radius=20, fill=theme["card"])
        color = theme["accent"] if key == "right" else theme["muted"]
        draw.rectangle([x + 30, top + 36, x + 90, top + 42], fill=color)
        draw.text((x + 30, top + 60), side.get("title", ""), font=head_font, fill=theme["fg"])
        y = top + 120
        for item in side.get("items", [])[:5]:
            draw.ellipse([x + 30, y + 12, x + 44, y + 26], fill=color)
            lines = wrap_text(str(item), body_font, colw - 100)[:2]
            y = draw_lines(draw, lines, body_font, theme["fg"], x + 64, y, line_h)
            y += item_gap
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
    img, draw = canvas(size, theme, spec.get("path"), scrim=0.52)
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


def render_agenda(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    title_font = load_font(FONT_BOLD, 56)
    num_font = load_font(FONT_BOLD, 44)
    item_font = load_font(FONT_REGULAR, 42)
    title = spec.get("title", "本片结构")
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=title_font, fill=theme["fg"])
    items = spec.get("items", [])
    y = 280
    step = min(120, (h - 360) // max(1, len(items)))
    for i, item in enumerate(items):
        text = item if isinstance(item, str) else item.get("title", "")
        draw.text((160, y), f"{i + 1:02d}", font=num_font, fill=theme["accent"])
        draw.text((280, y - 4), text, font=item_font, fill=theme["fg"])
        if i < len(items) - 1:
            draw.line([160, y + step - 28, w - 160, y + step - 28], fill=theme["card"], width=2)
        y += step
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_section(spec, size, theme, index, total):
    img, draw = canvas(size, theme, spec.get("path"), scrim=0.52)
    w, h = size
    number = spec.get("number", "")
    title = spec.get("title", "")
    subtitle = spec.get("subtitle", "")
    part = spec.get("part", "")
    if number:
        draw.text((120, h // 2 - 220), number, font=load_font(FONT_BOLD, 200), fill=theme["accent"])
    lines = wrap_text(title, load_font(FONT_BOLD, 76), w - 320)
    y = h // 2 + 10
    for line in lines:
        draw.text((128, y), line, font=load_font(FONT_BOLD, 76), fill=theme["fg"])
        y += 96
    if subtitle:
        draw.text((132, y + 14), subtitle, font=load_font(FONT_REGULAR, 38), fill=theme["muted"])
    if part:
        draw.text((w - 120, 90), part, font=load_font(FONT_REGULAR, 32), fill=theme["muted"], anchor="ra")
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_keyword_overlay(spec, size, theme_name="dark", index=1, total=1):
    theme = THEMES.get(theme_name, THEMES["dark"])
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    text = str(spec.get("keyword", "")).strip()
    if not text:
        return img
    lines = text.split("\n")
    size_px = int(spec.get("keyword_size", 64))
    font = load_font(FONT_BOLD, size_px)
    line_h = size_px + 14
    widths = [font.getlength(line) for line in lines]
    pad_x, pad_y = 38, 18
    box_w = int(max(widths)) + pad_x * 2
    box_h = line_h * len(lines) + pad_y * 2
    x = (w - box_w) // 2
    y = int(spec.get("keyword_y", 64))
    accent = tuple(theme["accent"]) + (255,)
    draw.rounded_rectangle(
        [x, y, x + box_w, y + box_h], radius=18,
        fill=(16, 20, 28, 218), outline=accent, width=3,
    )
    cy = y + pad_y
    for line in lines:
        draw.text((w // 2, cy), line, font=font, fill=(255, 255, 255, 255), anchor="ma")
        cy += line_h
    return img


def render_video_overlay(spec, size, theme_name="dark", index=1, total=1):
    theme = THEMES.get(theme_name, THEMES["dark"])
    w, h = size
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    scrim = Image.new("RGBA", (w, h), (0, 0, 0, 165))
    img = Image.alpha_composite(img, scrim)
    draw = ImageDraw.Draw(img)

    fg = (255, 255, 255, 255)
    muted = (200, 204, 212, 255)
    accent = tuple(theme["accent"]) + (255,)

    draw.rectangle([0, 0, 16, h], fill=accent)
    number = spec.get("number", "")
    title = spec.get("title", "")
    subtitle = spec.get("subtitle", "")
    part = spec.get("part", "")

    if number:
        draw.text((120, h // 2 - 230), number, font=load_font(FONT_BOLD, 200), fill=accent)
    lines = wrap_text(title, load_font(FONT_BOLD, 76), w - 320)
    y = h // 2 + 10
    title_font = load_font(FONT_BOLD, 76)
    for line in lines:
        draw.text((128, y), line, font=title_font, fill=fg)
        y += 96
    if subtitle:
        draw.text((132, y + 14), subtitle, font=load_font(FONT_REGULAR, 38), fill=muted)
    if part:
        draw.text((w - 120, 90), part, font=load_font(FONT_REGULAR, 32), fill=muted, anchor="ra")
    return img


def _mix(c1, c2, t):
    return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))


def _diagram_header(draw, spec, theme):
    title = spec.get("title", "")
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=load_font(FONT_BOLD, 56), fill=theme["fg"])


def _diagram_cards(draw, items, w, top, bottom, theme, numbered=True):
    n = len(items)
    cols = 2
    rows = -(-n // cols)
    gap = 30
    cellw = (w - 240 - gap * (cols - 1)) // cols
    cellh = (bottom - top - gap * (rows - 1)) // rows
    title_font = load_font(FONT_BOLD, 40)
    desc_font = load_font(FONT_REGULAR, 30)
    num_font = load_font(FONT_BOLD, 26)
    for i, item in enumerate(items):
        r, c = divmod(i, cols)
        x = 120 + c * (cellw + gap)
        y = top + r * (cellh + gap)
        draw.rounded_rectangle([x, y, x + cellw, y + cellh], radius=16, fill=theme["card"])
        ty = y + 26
        if numbered:
            draw.text((x + 30, ty), f"{i + 1:02d}", font=num_font, fill=theme["accent"])
            ty += 44
        draw.text((x + 30, ty), item.get("title", ""), font=title_font, fill=theme["fg"])
        desc = item.get("desc", "")
        if desc:
            lines = wrap_text(desc, desc_font, cellw - 60)
            draw_lines(draw, lines, desc_font, theme["muted"], x + 30, ty + 58, 42)


def _diagram_matrix(draw, items, w, top, bottom, theme):
    n = len(items)
    cols = 2
    rows = -(-n // cols)
    gap = 30
    cellw = (w - 240 - gap * (cols - 1)) // cols
    cellh = (bottom - top - gap * (rows - 1)) // rows
    title_font = load_font(FONT_BOLD, 46)
    desc_font = load_font(FONT_REGULAR, 30)
    for i, item in enumerate(items):
        r, c = divmod(i, cols)
        x = 120 + c * (cellw + gap)
        y = top + r * (cellh + gap)
        draw.rounded_rectangle([x, y, x + cellw, y + cellh], radius=16, fill=theme["card"])
        draw.rectangle([x + 30, y + 36, x + 94, y + 42], fill=theme["accent"])
        draw.text((x + 30, y + 66), item.get("title", ""), font=title_font, fill=theme["fg"])
        lines = wrap_text(item.get("desc", ""), desc_font, cellw - 60)
        draw_lines(draw, lines, desc_font, theme["muted"], x + 30, y + 140, 44)


def _diagram_layers(draw, layers, w, top, bottom, theme):
    n = len(layers)
    gap = 18
    cellh = (bottom - top - gap * (n - 1)) // n
    label_font = load_font(FONT_BOLD, 36)
    desc_font = load_font(FONT_REGULAR, 30)
    tag_font = load_font(FONT_BOLD, 28)
    for i, layer in enumerate(layers):
        y = top + i * (cellh + gap)
        t = 0.10 + 0.10 * (n - 1 - i) / max(1, n - 1)
        fill = _mix(theme["card"], theme["accent"], t)
        draw.rounded_rectangle([120, y, w - 120, y + cellh], radius=16, fill=fill)
        tag = layer.get("tag", "")
        if tag:
            draw.text((150, y + cellh // 2), tag, font=tag_font, fill=theme["accent"], anchor="lm")
            tag_box = draw.textbbox((0, 0), tag, font=tag_font)
            tx = 150 + (tag_box[2] - tag_box[0]) + 30
        else:
            tx = 150
        draw.text((tx, y + cellh // 2), layer.get("label", ""), font=label_font, fill=theme["fg"], anchor="lm")
        draw.text((w - 150, y + cellh // 2), layer.get("desc", ""), font=desc_font, fill=theme["muted"], anchor="rm")


def _diagram_flow(draw, nodes, w, top, bottom, theme):
    n = len(nodes)
    gap = 70
    boxw = (w - 240 - gap * (n - 1)) // n
    boxh = 240
    y = top + (bottom - top - boxh) // 2
    title_font = load_font(FONT_BOLD, 34)
    desc_font = load_font(FONT_REGULAR, 26)
    arrow_font = load_font(FONT_BOLD, 52)
    for i, node in enumerate(nodes):
        x = 120 + i * (boxw + gap)
        draw.rounded_rectangle([x, y, x + boxw, y + boxh], radius=18, fill=theme["card"])
        draw.rectangle([x + 24, y + 28, x + boxw - 24, y + 34], fill=theme["accent"])
        lines = wrap_text(node.get("title", ""), title_font, boxw - 48)
        ty = y + 64
        for line in lines:
            draw.text((x + boxw // 2, ty), line, font=title_font, fill=theme["fg"], anchor="ma")
            ty += 44
        desc = node.get("desc", "")
        if desc:
            for line in wrap_text(desc, desc_font, boxw - 48):
                draw.text((x + boxw // 2, ty + 10), line, font=desc_font, fill=theme["muted"], anchor="ma")
                ty += 36
        if i < n - 1:
            draw.text((x + boxw + gap // 2, y + boxh // 2), "→", font=arrow_font, fill=theme["accent"], anchor="mm")


def _diagram_tracks(draw, spec, w, top, bottom, theme):
    gap = 40
    bottom_h = int((bottom - top) * 0.22)
    panel_h = bottom - top - bottom_h - 40
    colw = (w - 240 - gap) // 2
    head_font = load_font(FONT_BOLD, 40)
    body_font = load_font(FONT_REGULAR, 32)
    for col, key in enumerate(("left", "right")):
        x = 120 + col * (colw + gap)
        draw.rounded_rectangle([x, top, x + colw, top + panel_h], radius=18, fill=theme["card"])
        side = spec.get(key, {})
        color = theme["accent"] if key == "right" else theme["muted"]
        draw.rectangle([x + 30, top + 34, x + 90, top + 40], fill=color)
        draw.text((x + 30, top + 58), side.get("title", ""), font=head_font, fill=theme["fg"])
        y = top + 130
        for item in side.get("items", []):
            draw.ellipse([x + 30, y + 10, x + 44, y + 24], fill=color)
            y = draw_lines(draw, wrap_text(item, body_font, colw - 100), body_font, theme["fg"], x + 62, y, 44)
            y += 20
    by = top + panel_h + 40
    draw.rounded_rectangle([120, by, w - 120, by + bottom_h], radius=18, fill=_mix(theme["card"], theme["accent"], 0.14))
    bottom_spec = spec.get("bottom", {})
    draw.text((150, by + bottom_h // 2), bottom_spec.get("title", "意图检测层"), font=load_font(FONT_BOLD, 34), fill=theme["accent"], anchor="lm")
    items = bottom_spec.get("items", [])
    if items:
        text = "   ·   ".join(items)
        draw.text((w - 150, by + bottom_h // 2), text, font=load_font(FONT_REGULAR, 30), fill=theme["fg"], anchor="rm")


def render_diagram(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    _diagram_header(draw, spec, theme)
    top = min(240, int(h * 0.34))
    bottom = max(top + 80, h - 190)
    layout = spec.get("layout", "cards")
    if layout == "cards":
        _diagram_cards(draw, spec.get("cards") or spec.get("items") or [], w, top, bottom, theme)
    elif layout == "matrix":
        _diagram_matrix(draw, spec.get("cells") or spec.get("items") or [], w, top, bottom, theme)
    elif layout == "layers":
        _diagram_layers(draw, spec.get("layers") or [], w, top, bottom, theme)
    elif layout == "flow":
        _diagram_flow(draw, spec.get("nodes") or [], w, top, bottom, theme)
    elif layout == "tracks":
        _diagram_tracks(draw, spec, w, top, bottom, theme)
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def _visual_title(draw, title, theme):
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=load_font(FONT_BOLD, 56), fill=theme["fg"])


def _item_label(item, index):
    if isinstance(item, dict):
        return str(item.get("title") or item.get("label") or item.get("name")
                   or item.get("date") or item.get("time") or f"{index + 1}")
    return str(item)


def _info_bounds(size, top=250, bottom_pad=190):
    h = size[1]
    top = min(top, int(h * 0.34))
    bottom_pad = min(bottom_pad, int(h * 0.22))
    return top, max(top + 80, h - bottom_pad)


def render_timeline(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    _visual_title(draw, spec.get("title", "时间线"), theme)
    events = spec.get("events") or spec.get("items") or []
    footer_font = draw_footer_font()
    if not events:
        draw_footer(draw, index, total, theme, size, footer_font)
        return img
    date_font = load_font(FONT_BOLD, 30)
    title_font = load_font(FONT_BOLD, 34)
    desc_font = load_font(FONT_REGULAR, 26)
    vertical = spec.get("orientation") == "vertical" or len(events) > 6
    if vertical:
        x_line = 260
        y0, y1 = _info_bounds(size, 260, 200)
        draw.line([x_line, y0, x_line, y1], fill=theme["muted"], width=4)
        step = (y1 - y0) / len(events)
        for i, event in enumerate(events):
            y = y0 + step * (i + 0.5)
            draw.ellipse([x_line - 12, y - 12, x_line + 12, y + 12], fill=theme["accent"])
            date = (event.get("date") or event.get("time") or f"{i + 1}"
                    if isinstance(event, dict) else f"{i + 1}")
            draw.text((x_line - 40, y), str(date), font=date_font,
                      fill=theme["accent"], anchor="rm")
            name = _item_label(event, i)
            desc = str(event.get("desc", "")) if isinstance(event, dict) else ""
            label = f"{name} · {desc}" if desc else name
            for j, line in enumerate(wrap_text(label, title_font,
                                               w - x_line - 220)[:2]):
                draw.text((x_line + 40, y - 22 + j * 38), line,
                          font=title_font, fill=theme["fg"])
    else:
        x0, x1 = 180, w - 180
        y_line = int(h * 0.65)
        draw.line([x0, y_line, x1, y_line], fill=theme["muted"], width=4)
        slot = (x1 - x0) / len(events)
        for i, event in enumerate(events):
            x = x0 + slot * (i + 0.5)
            draw.ellipse([x - 14, y_line - 14, x + 14, y_line + 14], fill=theme["accent"])
            date = (event.get("date") or event.get("time") or f"{i + 1}"
                    if isinstance(event, dict) else f"{i + 1}")
            name = _item_label(event, i)
            above = i % 2 == 0
            label_y = y_line - int(h * 0.21) if above else y_line + int(h * 0.12)
            desc_y = label_y + 46
            draw.line([x, y_line - 16 if above else y_line + 16, x,
                       label_y + 22 if above else label_y - 8],
                      fill=theme["accent"], width=2)
            draw.text((x, label_y), f"{date} · {name}", font=title_font,
                      fill=theme["fg"], anchor="mm" if above else "ma")
            desc = event.get("desc", "") if isinstance(event, dict) else ""
            if desc:
                y = desc_y
                for line in wrap_text(str(desc), desc_font, slot - 40)[:2]:
                    draw.text((x, y), line, font=desc_font, fill=theme["muted"], anchor="ma")
                    y += 36
    draw_footer(draw, index, total, theme, size, footer_font)
    return img


def render_kpi(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    _visual_title(draw, spec.get("title", "关键数字"), theme)
    cards = spec.get("cards") or spec.get("items") or []
    if not cards:
        draw_footer(draw, index, total, theme, size, draw_footer_font())
        return img
    cols = min(4, len(cards))
    rows = -(-len(cards) // cols)
    gap = 30
    top, bottom = _info_bounds(size, 240, 190)
    cellw = (w - 240 - gap * (cols - 1)) // cols
    cellh = (bottom - top - gap * (rows - 1)) // rows
    value_font = load_font(FONT_BOLD, 76)
    label_font = load_font(FONT_BOLD, 32)
    desc_font = load_font(FONT_REGULAR, 26)
    for i, card in enumerate(cards):
        r, c = divmod(i, cols)
        x = 120 + c * (cellw + gap)
        y = top + r * (cellh + gap)
        draw.rounded_rectangle([x, y, x + cellw, y + cellh], radius=18, fill=theme["card"])
        draw.rectangle([x + 30, y + 32, x + 92, y + 38], fill=theme["accent"])
        if isinstance(card, dict):
            value = str(card.get("value", ""))
            label = str(card.get("label", ""))
            desc = str(card.get("desc", ""))
        else:
            value, label, desc = "", str(card), ""
        ty = y + 68
        if value:
            draw.text((x + 30, ty), value, font=value_font, fill=theme["accent"])
            ty += 96
        for line in wrap_text(label, label_font, cellw - 60)[:2]:
            draw.text((x + 30, ty), line, font=label_font, fill=theme["fg"])
            ty += 44
        if desc:
            draw_lines(draw, wrap_text(desc, desc_font, cellw - 60),
                       desc_font, theme["muted"], x + 30,
                       min(ty + 14, y + cellh - 76), 36)
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def _draw_stacked_layers(draw, size, theme, title, items, first_w, last_w):
    w, h = size
    draw.rectangle([120, 110, 132, 190], fill=theme["accent"])
    draw.text((160, 110), title, font=load_font(FONT_BOLD, 56), fill=theme["fg"])
    n = len(items)
    if not n:
        return
    label_font = load_font(FONT_BOLD, 36)
    num_font = load_font(FONT_BOLD, 26)
    top, bottom = _info_bounds(size, 250, 190)
    layer_h = (bottom - top) / n
    for i, item in enumerate(items):
        t = i / max(1, n - 1)
        cur_w = first_w + (last_w - first_w) * t
        next_w = first_w + (last_w - first_w) * ((i + 1) / max(1, n - 1))
        y0, y1 = top + i * layer_h, top + (i + 1) * layer_h
        cx = w / 2
        fill = _mix(theme["card"], theme["accent"], 0.12 + 0.38 * t)
        draw.polygon([(cx - cur_w / 2, y0), (cx + cur_w / 2, y0),
                      (cx + next_w / 2, y1), (cx - next_w / 2, y1)], fill=fill)
        desc = str(item.get("desc", "")) if isinstance(item, dict) else ""
        max_w = min(cur_w, next_w) - 80
        label_lines = wrap_text(_item_label(item, i), label_font, max_w)[:1]
        if desc:
            label_lines = [f"{label_lines[0]} · {desc}"]
        block_h = len(label_lines) * 42
        ty = y0 + (layer_h - block_h) / 2 + 19
        for line in label_lines:
            draw.text((cx, ty), line, font=label_font, fill=theme["fg"], anchor="mm")
            ty += 42
        draw.text((cx - min(cur_w, next_w) / 2 + 26, y0 + 14),
                  f"{i + 1:02d}", font=num_font, fill=theme["accent"])


def render_funnel(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, _ = size
    _draw_stacked_layers(draw, size, theme, spec.get("title", "转化漏斗"),
                         spec.get("stages") or spec.get("items") or [],
                         w - 420, 520)
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_pyramid(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, _ = size
    _draw_stacked_layers(draw, size, theme, spec.get("title", "层级结构"),
                         spec.get("levels") or spec.get("items") or [],
                         520, w - 420)
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_table(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    _visual_title(draw, spec.get("title", "对照表"), theme)
    rows = spec.get("rows") or []
    headers = spec.get("headers") or []
    if not rows:
        draw_footer(draw, index, total, theme, size, draw_footer_font())
        return img
    if not headers:
        first = rows[0]
        width = len(first) if isinstance(first, (list, tuple)) else len(first.keys())
        headers = [f"列{i + 1}" for i in range(width)]
    normalized = []
    for row in rows:
        if isinstance(row, dict):
            normalized.append([row.get(head, "") for head in headers])
        else:
            normalized.append(list(row))
    head_font = load_font(FONT_BOLD, 30)
    body_font = load_font(FONT_REGULAR, 26)
    cols = len(headers)
    gap = 16
    colw = (w - 240 - gap * (cols - 1)) // cols
    top, bottom = _info_bounds(size, 250, 190)
    row_h = (bottom - top) / (len(normalized) + 1)
    draw.rounded_rectangle([120, top, w - 120, bottom], radius=18, fill=theme["card"])
    for c, head in enumerate(headers):
        x = 120 + c * (colw + gap)
        draw.rounded_rectangle([x, top + 12, x + colw, top + row_h - 8],
                               radius=10, fill=theme["accent"])
        for j, line in enumerate(wrap_text(str(head), head_font, colw - 28)[:2]):
            draw.text((x + colw / 2, top + 28 + j * 38), line,
                      font=head_font, fill=theme["fg"], anchor="ma")
    for r, row in enumerate(normalized):
        y = top + row_h * (r + 1)
        fill = theme["bg"] if r % 2 == 0 else theme["card"]
        draw.rectangle([124, y + 4, w - 124, y + row_h - 4], fill=fill)
        for c, head in enumerate(row[:cols]):
            x = 120 + c * (colw + gap)
            lines = wrap_text(str(head), body_font, colw - 28)[:2]
            ty = y + row_h / 2 - (len(lines) - 1) * 18
            for line in lines:
                draw.text((x + colw / 2, ty), line, font=body_font,
                          fill=theme["fg"], anchor="mm")
                ty += 36
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_mindmap(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    _visual_title(draw, spec.get("title", "思维导图"), theme)
    branches = spec.get("branches") or spec.get("items") or []
    if not branches:
        draw_footer(draw, index, total, theme, size, draw_footer_font())
        return img
    center = str(spec.get("center", "主题"))
    center_font = load_font(FONT_BOLD, 40)
    branch_font = load_font(FONT_BOLD, 32)
    item_font = load_font(FONT_REGULAR, 26)
    cx, cy = w / 2, h / 2 + 30
    center_w = max(180, min(360, w // 3))
    center_h = max(90, min(150, h // 5))
    draw.rounded_rectangle([cx - center_w / 2, cy - center_h / 2,
                            cx + center_w / 2, cy + center_h / 2],
                           radius=22, fill=theme["accent"])
    for j, line in enumerate(wrap_text(center, center_font, center_w - 48)[:2]):
        draw.text((cx, cy - 24 + j * 48), line, font=center_font,
                  fill=theme["fg"], anchor="mm")
    per_side = -(-len(branches) // 2)
    box_w = max(120, (w - center_w - 240) // 2)
    box_h = max(70, min(180, (h - 320) // max(1, per_side) - 20))
    for i, branch in enumerate(branches[:6]):
        side = -1 if i % 2 == 0 else 1
        row = i // 2
        by = max(260, h // 3) + row * (box_h + 30)
        bx = cx + side * (center_w / 2 + max(40, w // 16))
        if side < 0:
            box = [bx - box_w, by, bx, by + box_h]
            anchor = (cx - center_w / 2, cy)
            end = (bx, by + box_h / 2)
        else:
            box = [bx, by, bx + box_w, by + box_h]
            anchor = (cx + center_w / 2, cy)
            end = (bx, by + box_h / 2)
        draw.line([anchor, ((anchor[0] + end[0]) / 2, anchor[1]),
                   ((anchor[0] + end[0]) / 2, end[1]), end],
                  fill=theme["accent"], width=4, joint="curve")
        draw.rounded_rectangle(box, radius=16, fill=theme["card"])
        title = _item_label(branch, i)
        draw.text((box[0] + 24, box[1] + 20), title,
                  font=branch_font, fill=theme["fg"])
        items = branch.get("items", []) if isinstance(branch, dict) else []
        if isinstance(items, str):
            items = [items]
        y = box[1] + 68
        for item in items[:2]:
            for line in wrap_text(f"· {item}", item_font, box_w - 48)[:1]:
                draw.text((box[0] + 24, y), line, font=item_font,
                          fill=theme["muted"])
                y += 32
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


def render_matrix(spec, size, theme, index, total):
    img, draw = canvas(size, theme)
    w, h = size
    _visual_title(draw, spec.get("title", "四象限"), theme)
    cells = spec.get("cells") or spec.get("items") or spec.get("quadrants") or []
    top, bottom = _info_bounds(size, 270, 190)
    left, right = 220, w - 120
    cx, cy = (left + right) // 2, (top + bottom) // 2
    draw.line([cx, top, cx, bottom], fill=theme["muted"], width=3)
    draw.line([left, cy, right, cy], fill=theme["muted"], width=3)
    x_label = str(spec.get("x_label", ""))
    y_label = str(spec.get("y_label", ""))
    if x_label:
        draw.text((right, bottom + 26), x_label, font=load_font(FONT_BOLD, 28),
                  fill=theme["accent"], anchor="ra")
    if y_label:
        draw.text((left + 10, top - 46), y_label, font=load_font(FONT_BOLD, 28),
                  fill=theme["accent"])
    title_font = load_font(FONT_BOLD, 34)
    desc_font = load_font(FONT_REGULAR, 26)
    cellw, cellh = (right - left) // 2 - 20, (bottom - top) // 2 - 20
    for i, cell in enumerate(cells[:4]):
        r, c = divmod(i, 2)
        x = left + 10 + c * cellw
        y = top + 10 + r * cellh
        draw.rounded_rectangle([x, y, x + cellw - 20, y + cellh - 20],
                               radius=14, fill=theme["card"])
        draw.text((x + 24, y + 22), _item_label(cell, i),
                  font=title_font, fill=theme["accent"])
        desc = cell.get("desc", "") if isinstance(cell, dict) else ""
        if desc:
            draw_lines(draw, wrap_text(str(desc), desc_font, cellw - 70),
                       desc_font, theme["fg"], x + 24, y + 74, 36)
    draw_footer(draw, index, total, theme, size, draw_footer_font())
    return img


RENDERERS = {
    "title": render_title,
    "agenda": render_agenda,
    "section": render_section,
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
    "diagram": render_diagram,
    "timeline": render_timeline,
    "kpi": render_kpi,
    "funnel": render_funnel,
    "pyramid": render_pyramid,
    "table": render_table,
    "mindmap": render_mindmap,
    "matrix": render_matrix,
}


def render_slide(spec, size=(1920, 1080), theme_name="dark", index=1, total=1):
    theme = dict(THEMES.get(theme_name, THEMES["dark"]))
    if _ACTIVE_ACCENT["rgb"] is not None:
        theme["accent"] = _ACTIVE_ACCENT["rgb"]
    kind = spec.get("type", "bullets")
    if kind == "ui":
        from render_ui import render_snapshot
        return render_snapshot(spec, size=size, theme_name=theme_name)
    renderer = RENDERERS.get(kind, render_bullets)
    bg_path = spec.get("path")
    prev = dict(_ACTIVE_BG)
    try:
        _ACTIVE_BG["path"] = bg_path if bg_path and os.path.exists(bg_path) else None
        _ACTIVE_BG["scrim"] = float(spec.get("scrim", 0.62))
        img = renderer(spec, size, theme, index, total)
    finally:
        _ACTIVE_BG.clear()
        _ACTIVE_BG.update(prev)
    source = spec.get("source")
    if source:
        text = source if isinstance(source, str) else " · ".join(str(x) for x in source)
        draw = ImageDraw.Draw(img)
        font = load_font(FONT_REGULAR, max(18, int(size[1] * 0.027)))
        max_w = size[0] - 260
        lines = wrap_text("来源：" + text, font, max_w)[:2]
        y = size[1] - 40 - len(lines) * (font.size + 4)
        for line in lines:
            draw.text((120, y), line, font=font, fill=theme["muted"])
            y += font.size + 4
    return img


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
