#!/usr/bin/env python3
"""UI motion 矢量动效渲染：浅灰网格、白卡片、便签、浏览器、节点与流程。

纯 Pillow 逐帧绘制，输出与 explainer 其他版式一致的视频片段。
"""

import argparse
import math
import os
import shutil
import subprocess
import tempfile
from functools import lru_cache

from PIL import Image, ImageDraw

from render_pillow import FONT_BOLD, FONT_REGULAR, load_font, wrap_text

THEME = {
    "bg": (244, 244, 242),
    "grid": (230, 230, 225),
    "fg": (30, 34, 40),
    "muted": (107, 114, 128),
    "card": (255, 255, 255),
    "border": (226, 226, 221),
    "shadow": (30, 34, 40),
    "accent": (62, 139, 255),
    "pink": (255, 111, 174),
    "green": (126, 217, 87),
    "orange": (255, 159, 67),
    "yellow": (255, 209, 102),
    "purple": (155, 140, 255),
    "blue": (62, 139, 255),
}

PALETTE = ["pink", "blue", "green", "orange", "purple", "yellow"]


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def ease_out_cubic(p):
    p = clamp(p)
    return 1 - (1 - p) ** 3


def ease_out_back(p):
    p = clamp(p)
    c = 1.70158
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2


def entry(t, delay, duration=0.55):
    return ease_out_back((t - delay) / duration)


def accent_of(item, index):
    name = item.get("color") or item.get("accent")
    if name in THEME:
        return THEME[name]
    return THEME[PALETTE[index % len(PALETTE)]]


def normalize_cards(spec):
    cards = spec.get("cards") or spec.get("items") or []
    out = []
    for index, item in enumerate(cards):
        if isinstance(item, str):
            out.append({"title": item, "desc": ""})
        else:
            out.append(dict(item))
    return out


def alpha_fill(color, alpha):
    return tuple(color) + (int(clamp(alpha) * 255),)


def paste_tile(base, tile, x, y, alpha=1.0, scale=1.0, rotate=0.0):
    if scale != 1.0:
        tile = tile.resize(
            (max(1, int(tile.width * scale)), max(1, int(tile.height * scale))),
            Image.Resampling.BICUBIC,
        )
    if rotate:
        tile = tile.rotate(rotate, expand=True, resample=Image.Resampling.BICUBIC)
    if alpha < 1.0:
        a = tile.getchannel("A").point(lambda v: int(v * clamp(alpha)))
        tile = tile.copy()
        tile.putalpha(a)
    base.alpha_composite(tile, (int(x), int(y)))


def fit_font(text, max_width, start, bold=True, max_lines=2):
    candidates = FONT_BOLD if bold else FONT_REGULAR
    size = start
    font = load_font(candidates, size)
    lines = wrap_text(text, font, max_width)
    while size > 18 and (len(lines) > max_lines or any(font.getlength(line) > max_width for line in lines)):
        size -= 2
        font = load_font(candidates, size)
        lines = wrap_text(text, font, max_width)
    return font, lines, size


def draw_icon(draw, box, kind, color):
    x, y, s = box
    pad = s * 0.18
    stroke = max(2, int(s * 0.08))
    if kind == "folder":
        draw.rounded_rectangle([x + pad, y + s * 0.30, x + s - pad, y + s - pad], radius=int(s * 0.10), fill=color)
        draw.rounded_rectangle([x + pad, y + s * 0.18, x + s * 0.62, y + s * 0.40], radius=int(s * 0.08), fill=color)
    elif kind == "browser":
        draw.rounded_rectangle([x + pad, y + pad, x + s - pad, y + s - pad], radius=int(s * 0.12), outline=color, width=stroke)
        draw.line([x + pad, y + s * 0.34, x + s - pad, y + s * 0.34], fill=color, width=stroke)
        for i in range(3):
            draw.ellipse([x + pad + i * s * 0.12, y + s * 0.20, x + pad + i * s * 0.12 + s * 0.055, y + s * 0.255], fill=color)
    elif kind == "check":
        draw.line([x + s * 0.22, y + s * 0.52, x + s * 0.43, y + s * 0.72, x + s * 0.80, y + s * 0.28], fill=color, width=stroke + 1, joint="curve")
    elif kind == "chart":
        for i, h in enumerate((0.30, 0.55, 0.78)):
            draw.rounded_rectangle(
                [x + s * (0.20 + i * 0.22), y + s * (0.82 - h), x + s * (0.34 + i * 0.22), y + s * 0.82],
                radius=int(s * 0.03), fill=color,
            )
    elif kind == "lock":
        draw.rounded_rectangle([x + s * 0.24, y + s * 0.46, x + s * 0.76, y + s * 0.82], radius=int(s * 0.08), fill=color)
        draw.arc([x + s * 0.33, y + s * 0.18, x + s * 0.67, y + s * 0.60], 180, 360, fill=color, width=stroke)
    elif kind == "bot":
        draw.rounded_rectangle([x + s * 0.20, y + s * 0.30, x + s * 0.80, y + s * 0.74], radius=int(s * 0.14), fill=color)
        draw.ellipse([x + s * 0.34, y + s * 0.44, x + s * 0.43, y + s * 0.53], fill=THEME["card"])
        draw.ellipse([x + s * 0.57, y + s * 0.44, x + s * 0.66, y + s * 0.53], fill=THEME["card"])
        draw.line([x + s * 0.50, y + s * 0.30, x + s * 0.50, y + s * 0.18], fill=color, width=stroke)
    elif kind == "node":
        draw.ellipse([x + s * 0.28, y + s * 0.18, x + s * 0.72, y + s * 0.62], outline=color, width=stroke)
        draw.line([x + s * 0.50, y + s * 0.62, x + s * 0.50, y + s * 0.84], fill=color, width=stroke)
        draw.ellipse([x + s * 0.36, y + s * 0.70, x + s * 0.64, y + s * 0.86], fill=color)
    elif kind == "spark":
        draw.line([x + s * 0.50, y + s * 0.14, x + s * 0.57, y + s * 0.43, x + s * 0.84, y + s * 0.50,
                   x + s * 0.57, y + s * 0.57, x + s * 0.50, y + s * 0.86, x + s * 0.43, y + s * 0.57,
                   x + s * 0.16, y + s * 0.50, x + s * 0.43, y + s * 0.43, x + s * 0.50, y + s * 0.14],
                  fill=color, width=max(2, stroke - 1))
    else:
        draw.rounded_rectangle([x + pad, y + pad, x + s - pad, y + s - pad], radius=int(s * 0.12), outline=color, width=stroke)
        draw.line([x + s * 0.30, y + s * 0.36, x + s * 0.70, y + s * 0.36], fill=color, width=stroke)
        draw.line([x + s * 0.30, y + s * 0.53, x + s * 0.70, y + s * 0.53], fill=color, width=stroke)
        draw.line([x + s * 0.30, y + s * 0.70, x + s * 0.56, y + s * 0.70], fill=color, width=stroke)


def card_tile(card, width, height, accent, index, focus=False):
    pad = 28
    tile = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    ox, oy = pad, pad
    for off, alpha in ((16, 14), (11, 20), (6, 26), (2, 30)):
        draw.rounded_rectangle(
            [ox + off, oy + off, ox + width + off, oy + height + off],
            radius=26, fill=alpha_fill(THEME["shadow"], alpha / 255),
        )
    outline = accent if focus else THEME["border"]
    draw.rounded_rectangle(
        [ox, oy, ox + width, oy + height], radius=26,
        fill=alpha_fill(THEME["card"], 1), outline=outline, width=5 if focus else 2,
    )
    draw.rounded_rectangle([ox, oy, ox + width, oy + 8], radius=4, fill=accent)
    icon_box = (ox + 26, oy + 30, 52)
    draw.rounded_rectangle(
        [icon_box[0], icon_box[1], icon_box[0] + icon_box[2], icon_box[1] + icon_box[2]],
        radius=15, fill=accent,
    )
    draw_icon(draw, (icon_box[0] + 8, icon_box[1] + 8, icon_box[2] - 16), card.get("icon", "doc"), THEME["card"])

    badge = f"{index + 1:02d}"
    draw.text(
        (ox + width - 26, oy + 34), badge,
        font=load_font(FONT_BOLD, 20), fill=alpha_fill(THEME["muted"], 0.85), anchor="ra",
    )
    title = str(card.get("title", ""))
    font, lines, size = fit_font(title, width - 60, 32, bold=True, max_lines=2)
    ty = oy + 106
    for line in lines[:2]:
        draw.text((ox + 28, ty), line, font=font, fill=alpha_fill(THEME["fg"], 1))
        ty += size + 8
    desc = str(card.get("desc", ""))
    if desc:
        desc_font = load_font(FONT_REGULAR, 21)
        for line in wrap_text(desc, desc_font, width - 60)[:3]:
            draw.text((ox + 28, ty + 6), line, font=desc_font, fill=alpha_fill(THEME["muted"], 1))
            ty += 30
    return tile


def mini_card_tile(card, width, height, accent, index):
    pad = 22
    tile = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    ox, oy = pad, pad
    for off, alpha in ((10, 14), (6, 20), (2, 26)):
        draw.rounded_rectangle([ox + off, oy + off, ox + width + off, oy + height + off], radius=16,
                               fill=alpha_fill(THEME["shadow"], alpha / 255))
    draw.rounded_rectangle([ox, oy, ox + width, oy + height], radius=16,
                           fill=alpha_fill(THEME["card"], 1), outline=alpha_fill(THEME["border"], 1), width=2)
    draw.rounded_rectangle([ox, oy + 10, ox + 6, oy + height - 10], radius=3, fill=accent)
    icon_size = 38
    icon_box = (ox + 20, oy + (height - icon_size) // 2, icon_size)
    draw.rounded_rectangle(
        [icon_box[0], icon_box[1], icon_box[0] + icon_size, icon_box[1] + icon_size],
        radius=11, fill=accent,
    )
    draw_icon(draw, (icon_box[0] + 6, icon_box[1] + 6, icon_size - 12), card.get("icon", "doc"), THEME["card"])
    tx = icon_box[0] + icon_size + 16
    title = str(card.get("title", ""))
    font, lines, size = fit_font(title, width - (tx - ox) - 54, 23, bold=True, max_lines=1)
    draw.text((tx, oy + 20), lines[0], font=font, fill=alpha_fill(THEME["fg"], 1))
    desc = str(card.get("desc", ""))
    if desc:
        desc_font = load_font(FONT_REGULAR, 17)
        line = wrap_text(desc, desc_font, width - (tx - ox) - 54)[0]
        draw.text((tx, oy + 52), line, font=desc_font, fill=alpha_fill(THEME["muted"], 1))
    draw.text((ox + width - 18, oy + 18), f"{index + 1:02d}",
              font=load_font(FONT_BOLD, 16), fill=alpha_fill(THEME["muted"], 0.8), anchor="ra")
    return tile


def sticky_tile(text, color, width=250, height=170, angle=0):
    pad = 24
    tile = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    ox, oy = pad, pad
    for off, alpha in ((10, 16), (6, 24), (2, 30)):
        draw.rounded_rectangle([ox + off, oy + off, ox + width + off, oy + height + off], radius=10,
                               fill=alpha_fill(THEME["shadow"], alpha / 255))
    draw.rounded_rectangle([ox, oy, ox + width, oy + height], radius=10, fill=alpha_fill(color, 1))
    draw.rectangle([ox, oy, ox + width, oy + 13], fill=alpha_fill((255, 255, 255), 0.28))
    font, lines, size = fit_font(text, width - 36, 30, bold=True, max_lines=3)
    ty = oy + 38
    for line in lines[:3]:
        draw.text((ox + 18, ty), line, font=font, fill=alpha_fill((28, 32, 38), 1))
        ty += size + 6
    if angle:
        tile = tile.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
    return tile


@lru_cache(maxsize=8)
def background(size):
    w, h = size
    img = Image.new("RGBA", size, alpha_fill(THEME["bg"], 1))
    sw, sh = max(1, w // 12), max(1, h // 12)
    soft = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    sd = ImageDraw.Draw(soft)
    sd.ellipse([sw * 0.62, -sh * 0.18, sw * 1.18, sh * 0.42], fill=alpha_fill(THEME["pink"], 0.10))
    sd.ellipse([-sw * 0.16, sh * 0.52, sw * 0.46, sh * 1.18], fill=alpha_fill(THEME["blue"], 0.10))
    sd.ellipse([sw * 0.36, sh * 0.28, sw * 0.82, sh * 0.82], fill=alpha_fill(THEME["green"], 0.07))
    img = Image.alpha_composite(img, soft.resize(size, Image.Resampling.BICUBIC))
    draw = ImageDraw.Draw(img)
    for x in range(0, w, 48):
        draw.line([(x, 0), (x, h)], fill=alpha_fill(THEME["grid"], 0.75), width=1)
    for y in range(0, h, 48):
        draw.line([(0, y), (w, y)], fill=alpha_fill(THEME["grid"], 0.75), width=1)
    draw.line([(0, 0), (w, 0)], fill=alpha_fill(THEME["border"], 0.8), width=2)
    return img


def draw_header(img, spec, size, t):
    base = img
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    w, h = size
    title = str(spec.get("title", ""))
    subtitle = str(spec.get("subtitle", ""))
    eyebrow = str(spec.get("eyebrow") or spec.get("part") or "")
    if not (title or subtitle or eyebrow):
        return
    p = ease_out_cubic(t / 0.65)
    draw = ImageDraw.Draw(img)
    x = 120
    y = 78
    if eyebrow:
        font = load_font(FONT_BOLD, 20)
        tw = font.getlength(eyebrow)
        draw.rounded_rectangle(
            [x, y, x + tw + 34, y + 38], radius=19,
            fill=alpha_fill(THEME["accent"], 0.14 * p),
        )
        draw.text((x + 17, y + 8), eyebrow, font=font, fill=alpha_fill(THEME["accent"], p))
        y += 58
    if title:
        font, lines, size_px = fit_font(title, w - 320, 58, bold=True, max_lines=2)
        for line in lines[:2]:
            draw.text((x, y + int((1 - p) * 18)), line, font=font, fill=alpha_fill(THEME["fg"], p))
            y += size_px + 8
        y += 6
    if subtitle:
        font = load_font(FONT_REGULAR, 26)
        for line in wrap_text(subtitle, font, w - 360)[:2]:
            draw.text((x, y), line, font=font, fill=alpha_fill(THEME["muted"], p))
            y += 36
    draw.line([x, y + 8, x + 72, y + 8], fill=alpha_fill(THEME["accent"], p), width=5)
    base.alpha_composite(img)


def grid_positions(count, area, card_w, card_h, cols=2, gap=64, jitter=True):
    x0, y0, x1, y1 = area
    cols = max(1, min(cols, count))
    rows = -(-count // cols)
    total_h = rows * card_h + (rows - 1) * gap
    top = y0 + (y1 - y0 - total_h) // 2
    positions = []
    for i in range(count):
        row, col = divmod(i, cols)
        in_row = min(cols, count - row * cols)
        row_w = in_row * card_w + (in_row - 1) * gap
        row_left = x0 + (x1 - x0 - row_w) // 2
        x = row_left + col * (card_w + gap)
        y = top + row * (card_h + gap)
        if jitter:
            x += (-10 if i % 2 == 0 else 10)
            y += (-6 if i % 3 == 0 else 6)
        positions.append((x, y))
    return positions


def dashed_line(draw, start, end, color, width=3, dash=14, gap=10, progress=1.0):
    x1, y1 = start
    x2, y2 = end
    length = math.hypot(x2 - x1, y2 - y1)
    if length == 0:
        return
    done = length * clamp(progress)
    ux, uy = (x2 - x1) / length, (y2 - y1) / length
    pos = 0.0
    while pos < done:
        seg = min(dash, done - pos)
        draw.line(
            [(x1 + ux * pos, y1 + uy * pos), (x1 + ux * (pos + seg), y1 + uy * (pos + seg))],
            fill=color, width=width,
        )
        pos += dash + gap
    if progress >= 0.98:
        ax, ay = x2, y2
        draw.polygon(
            [(ax, ay), (ax - ux * 18 - uy * 9, ay - uy * 18 + ux * 9),
             (ax - ux * 18 + uy * 9, ay - uy * 18 - ux * 9)],
            fill=color,
        )


def focus_index(count, t, duration):
    if count <= 1:
        return 0
    start = 1.2
    span = max(1.4, (duration - start) / count)
    return min(count - 1, int(max(0.0, t - start) / span))


def layout_desk(img, spec, size, t, duration):
    base = img
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    w, h = size
    cards = normalize_cards(spec)
    if not cards:
        return
    area = (120, 300, w - 120, h - 130)
    card_w = 360 if len(cards) <= 4 else 330
    card_h = 215 if len(cards) <= 4 else 195
    positions = grid_positions(len(cards), area, card_w, card_h, cols=2, gap=62)
    focus = focus_index(len(cards), t, duration)
    draw = ImageDraw.Draw(img)
    if spec.get("connect"):
        for i in range(len(cards) - 1):
            x1, y1 = positions[i]
            x2, y2 = positions[i + 1]
            p = clamp((t - 0.8 - i * 0.15) / 0.6)
            dashed_line(draw, (x1 + card_w // 2, y1 + card_h // 2),
                        (x2 + card_w // 2, y2 + card_h // 2),
                        alpha_fill(THEME["accent"], 0.55), width=3, progress=p)
    for i, card in enumerate(cards):
        p = entry(t, 0.18 + i * 0.13)
        if p <= 0:
            continue
        accent = accent_of(card, i)
        tile = card_tile(card, card_w, card_h, accent, i, focus=(i == focus and t > 1.0))
        x, y = positions[i]
        float_y = math.sin(t * 1.4 + i * 1.7) * 3
        scale = 0.90 + 0.10 * min(1.0, p)
        if i == focus and t > 1.0:
            scale *= 1.02
        paste_tile(img, tile, x - 28, y - 28 + float_y + (1 - p) * 42, alpha=clamp(p), scale=scale)
    notes = spec.get("notes") or spec.get("stickies") or []
    note_spots = [(w - 400, 268, -3), (128, h - 330, 3), (w - 330, h - 340, -2)]
    for i, note in enumerate(notes[:3]):
        text = note if isinstance(note, str) else note.get("text", "")
        color_name = None if isinstance(note, str) else note.get("color")
        color = THEME.get(color_name or PALETTE[(i + 2) % len(PALETTE)], THEME["pink"])
        p = entry(t, 0.55 + i * 0.18)
        if p <= 0:
            continue
        x, y, angle = note_spots[i]
        tile = sticky_tile(text, color, angle=angle * p)
        paste_tile(img, tile, x - 24, y - 24 + (1 - p) * 30, alpha=clamp(p), scale=0.9 + 0.1 * p)
    base.alpha_composite(img)


def layout_browser(img, spec, size, t, duration):
    base = img
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    w, h = size
    cards = normalize_cards(spec)
    p = ease_out_cubic((t - 0.1) / 0.7)
    if p <= 0:
        return
    x, y = 140, 290
    bw, bh = w - 280, h - y - 130
    draw = ImageDraw.Draw(img)
    for off, alpha in ((14, 16), (9, 22), (4, 28)):
        draw.rounded_rectangle([x + off, y + off, x + bw + off, y + bh + off], radius=26,
                               fill=alpha_fill(THEME["shadow"], alpha / 255 * p))
    draw.rounded_rectangle([x, y, x + bw, y + bh], radius=26, fill=alpha_fill(THEME["card"], p),
                           outline=alpha_fill(THEME["border"], p), width=2)
    draw.rounded_rectangle([x, y, x + bw, y + 62], radius=26, fill=alpha_fill((247, 247, 245), p))
    draw.rectangle([x, y + 36, x + bw, y + 62], fill=alpha_fill((247, 247, 245), p))
    for i, color in enumerate((THEME["pink"], THEME["yellow"], THEME["green"])):
        cx = x + 28 + i * 26
        draw.ellipse([cx, y + 23, cx + 15, y + 38], fill=alpha_fill(color, p))
    url = str(spec.get("url") or spec.get("title") or "workflow.local")
    draw.rounded_rectangle([x + 128, y + 16, x + bw - 28, y + 46], radius=15,
                           fill=alpha_fill((236, 236, 232), p))
    draw.text((x + 146, y + 23), url, font=load_font(FONT_REGULAR, 18), fill=alpha_fill(THEME["muted"], p))
    side_w = 310
    draw.line([x + side_w, y + 62, x + side_w, y + bh], fill=alpha_fill(THEME["border"], p), width=2)
    items = spec.get("items") or [c.get("title", "") for c in cards]
    ey = y + 92
    for i, item in enumerate(items[:6]):
        active = i == focus_index(max(1, len(items)), t, duration)
        if active:
            draw.rounded_rectangle([x + 18, ey - 8, x + side_w - 18, ey + 34], radius=10,
                                   fill=alpha_fill(THEME["accent"], 0.12 * p))
        draw.rectangle([x + 30, ey + 6, x + 38, ey + 14], fill=alpha_fill(THEME["accent"] if active else THEME["muted"], p))
        draw.text((x + 52, ey), str(item)[:12], font=load_font(FONT_BOLD if active else FONT_REGULAR, 20),
                  fill=alpha_fill(THEME["fg"] if active else THEME["muted"], p))
        ey += 52
    main_x, main_y = x + side_w + 34, y + 96
    main_w, main_h = bw - side_w - 68, bh - 130
    if cards:
        cw, ch = (main_w - 26) // 2, (main_h - 26) // 2
        positions = grid_positions(min(4, len(cards)), (main_x, main_y, main_x + main_w, main_y + main_h),
                                   cw - 30, ch - 30, cols=2, gap=36, jitter=False)
        for i, card in enumerate(cards[:4]):
            ep = entry(t, 0.35 + i * 0.12)
            if ep <= 0:
                continue
            accent = accent_of(card, i)
            tile = card_tile(card, cw - 30, ch - 30, accent, i, focus=False)
            px, py = positions[i]
            paste_tile(img, tile, px - 28, py - 28, alpha=clamp(ep), scale=0.92 + 0.08 * ep)
    else:
        for i, line in enumerate(spec.get("lines") or []):
            draw.text((main_x + 10, main_y + i * 54), str(line), font=load_font(FONT_REGULAR, 26),
                      fill=alpha_fill(THEME["fg"], p))
    base.alpha_composite(img)


def layout_nodes(img, spec, size, t, duration):
    base = img
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    w, h = size
    nodes = normalize_cards(spec) if not spec.get("nodes") else [dict(n) for n in spec["nodes"]]
    if not nodes:
        return
    n = min(5, len(nodes))
    nodes = nodes[:n]
    area = (120, 330, w - 120, h - 240)
    gap = 80
    node_w = min(310, (area[2] - area[0] - gap * (n - 1)) // n)
    node_h = 190
    y = area[1] + (area[3] - area[1] - node_h) // 2
    xs = [area[0] + i * (node_w + gap) for i in range(n)]
    draw = ImageDraw.Draw(img)
    for i in range(n - 1):
        p = clamp((t - 0.9 - i * 0.22) / 0.55)
        dashed_line(draw, (xs[i] + node_w, y + node_h // 2), (xs[i + 1], y + node_h // 2),
                    alpha_fill(THEME["accent"], 0.6), width=4, progress=p)
    focus = focus_index(n, t, duration)
    for i, node in enumerate(nodes):
        ep = entry(t, 0.18 + i * 0.18)
        if ep <= 0:
            continue
        accent = accent_of(node, i)
        tile = card_tile(node, node_w, node_h, accent, i, focus=(i == focus and t > 1.0))
        paste_tile(img, tile, xs[i] - 28, y - 28 + (1 - ep) * 36, alpha=clamp(ep), scale=0.88 + 0.12 * ep)
    base.alpha_composite(img)


def layout_flow(img, spec, size, t, duration):
    base = img
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    w, h = size
    cards = normalize_cards(spec)
    if not cards:
        return
    n = min(6, len(cards))
    cards = cards[:n]
    area = (120, 330, w - 120, h - 260)
    gap = 110 if n <= 4 else 80
    card_w = min(340, (area[2] - area[0] - gap * (n - 1)) // n)
    card_h = 210
    y = area[1] + (area[3] - area[1] - card_h) // 2
    xs = [area[0] + i * (card_w + gap) for i in range(n)]
    draw = ImageDraw.Draw(img)
    for i in range(n - 1):
        p = clamp((t - 0.8 - i * 0.2) / 0.5)
        dashed_line(draw, (xs[i] + card_w, y + card_h // 2), (xs[i + 1], y + card_h // 2),
                    alpha_fill(THEME["accent"], 0.65), width=5, progress=p)
    for i, card in enumerate(cards):
        ep = entry(t, 0.18 + i * 0.16)
        if ep <= 0:
            continue
        accent = accent_of(card, i)
        tile = card_tile(card, card_w, card_h, accent, i, focus=False)
        paste_tile(img, tile, xs[i] - 28, y - 28 + (1 - ep) * 40, alpha=clamp(ep), scale=0.9 + 0.1 * ep)
    base.alpha_composite(img)


def layout_kanban(img, spec, size, t, duration):
    base = img
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    w, h = size
    columns = spec.get("columns")
    if not columns:
        cards = normalize_cards(spec)
        titles = spec.get("column_titles") or ["输入", "处理", "输出"]
        size_each = -(-len(cards) // 3) if cards else 0
        columns = []
        for i in range(3):
            columns.append({"title": titles[i], "color": PALETTE[i], "cards": cards[i * size_each:(i + 1) * size_each]})
    area = (120, 300, w - 120, h - 150)
    gap = 34
    col_w = (area[2] - area[0] - gap * 2) // 3
    for c, column in enumerate(columns[:3]):
        ep = entry(t, 0.15 + c * 0.15)
        if ep <= 0:
            continue
        x = area[0] + c * (col_w + gap)
        color = THEME.get(column.get("color") or PALETTE[c], THEME["accent"])
        draw_col = ImageDraw.Draw(img)
        draw_col.rounded_rectangle([x, area[1], x + col_w, area[3]], radius=20,
                                   fill=alpha_fill((238, 238, 234), ep))
        draw_col.rounded_rectangle([x, area[1], x + col_w, area[1] + 8], radius=4, fill=alpha_fill(color, ep))
        draw_col.text((x + 24, area[1] + 26), column.get("title", ""),
                      font=load_font(FONT_BOLD, 28), fill=alpha_fill(THEME["fg"], ep))
        cy = area[1] + 82
        for i, card in enumerate((column.get("cards") or [])[:5]):
            if isinstance(card, str):
                card = {"title": card}
            cep = entry(t, 0.45 + c * 0.1 + i * 0.12)
            if cep <= 0:
                continue
            cw = col_w - 36
            ch = 116
            tile = mini_card_tile(card, cw - 24, ch - 24, color, i)
            paste_tile(img, tile, x + 18 - 22, cy - 22 + (1 - cep) * 24, alpha=clamp(cep), scale=0.94 + 0.06 * cep)
            cy += ch + 8
    base.alpha_composite(img)


def layout_compare(img, spec, size, t, duration):
    base = img
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    w, h = size
    left = spec.get("left") or {}
    right = spec.get("right") or {}
    if not left and not right:
        cards = normalize_cards(spec)
        half = -(-len(cards) // 2)
        left = {"title": "改前", "items": [c.get("title", "") for c in cards[:half]]}
        right = {"title": "改后", "items": [c.get("title", "") for c in cards[half:]]}
    area = (120, 310, w - 120, h - 170)
    gap = 46
    col_w = (area[2] - area[0] - gap) // 2
    for col, (side, color) in enumerate(((left, THEME["orange"]), (right, THEME["green"]))):
        ep = entry(t, 0.2 + col * 0.18)
        if ep <= 0:
            continue
        x = area[0] + col * (col_w + gap)
        draw = ImageDraw.Draw(img)
        for off, alpha in ((12, 14), (7, 20), (3, 26)):
            draw.rounded_rectangle([x + off, area[1] + off, x + col_w + off, area[3] + off], radius=24,
                                   fill=alpha_fill(THEME["shadow"], alpha / 255 * ep))
        draw.rounded_rectangle([x, area[1], x + col_w, area[3]], radius=24, fill=alpha_fill(THEME["card"], ep),
                               outline=alpha_fill(THEME["border"], ep), width=2)
        draw.rounded_rectangle([x + 30, area[1] + 32, x + col_w - 30, area[1] + 42], radius=5, fill=alpha_fill(color, ep))
        draw.text((x + 30, area[1] + 62), side.get("title", ""), font=load_font(FONT_BOLD, 34),
                  fill=alpha_fill(THEME["fg"], ep))
        iy = area[1] + 132
        for i, item in enumerate(side.get("items", [])[:6]):
            iep = entry(t, 0.5 + col * 0.15 + i * 0.12)
            if iep <= 0:
                continue
            draw.ellipse([x + 32, iy + 8, x + 48, iy + 24], fill=alpha_fill(color, iep))
            font = load_font(FONT_REGULAR, 25)
            for line in wrap_text(str(item), font, col_w - 110)[:2]:
                draw.text((x + 64, iy), line, font=font, fill=alpha_fill(THEME["fg"], iep))
                iy += 34
            iy += 20
    draw = ImageDraw.Draw(img)
    cx, cy = w // 2, area[1] + (area[3] - area[1]) // 2
    draw.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=alpha_fill(THEME["accent"], 0.95))
    draw.text((cx, cy), "VS", font=load_font(FONT_BOLD, 22), fill=alpha_fill(THEME["card"], 1), anchor="mm")
    base.alpha_composite(img)


LAYOUTS = {
    "desk": layout_desk,
    "browser": layout_browser,
    "nodes": layout_nodes,
    "flow": layout_flow,
    "kanban": layout_kanban,
    "compare": layout_compare,
}


BASE_SIZE = (1920, 1080)



def render_hero(spec, size, time, duration):
    path = spec.get("path")
    if not path or not os.path.exists(path):
        return None
    w, h = size
    src = Image.open(path).convert("RGB")
    if spec.get("safe_area", False):
        from render_pillow import fit_safe
        img = fit_safe(src, size).convert("RGBA")
    else:
        zoom = 1.03 - 0.03 * ease_out_cubic(min(1.0, time / 3.0))
        scale = max(w / src.width, h / src.height) * zoom
        resized = src.resize((max(w, int(src.width * scale)), max(h, int(src.height * scale))), Image.Resampling.LANCZOS)
        left = (resized.width - w) // 2
        top = (resized.height - h) // 2
        img = resized.crop((left, top, left + w, top + h)).convert("RGBA")

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for y in range(int(h * 0.38), h):
        alpha = int(210 * (y - h * 0.38) / (h * 0.62))
        od.line([(0, y), (w, y)], fill=(8, 10, 14, alpha))
    for x in range(int(w * 0.52)):
        alpha = int(90 * max(0.0, 1 - x / (w * 0.52)))
        od.line([(x, 0), (x, h)], fill=(8, 10, 14, alpha))
    fade = 1.0 - ease_out_cubic(min(1.0, time / 0.9))
    if fade > 0:
        od.rectangle([0, 0, w, h], fill=(8, 10, 14, int(255 * fade)))
    img = Image.alpha_composite(img, overlay)

    p = ease_out_cubic((time - 0.2) / 0.8)
    if p <= 0:
        return img.convert("RGB")
    draw = ImageDraw.Draw(img)
    eyebrow = str(spec.get("eyebrow") or "")
    title = str(spec.get("title", ""))
    subtitle = str(spec.get("subtitle", ""))
    x = 120
    y = h - 390
    if eyebrow:
        font = load_font(FONT_BOLD, 20)
        tw = font.getlength(eyebrow)
        draw.rounded_rectangle([x, y, x + tw + 34, y + 38], radius=19,
                               fill=alpha_fill(THEME["accent"], 0.18 * p))
        draw.text((x + 17, y + 8), eyebrow, font=font, fill=alpha_fill(THEME["card"], p))
        y += 58
    font, lines, size_px = fit_font(title, w - 320, 82, bold=True, max_lines=2)
    for line in lines[:2]:
        draw.text((x, y + int((1 - p) * 24)), line, font=font, fill=alpha_fill(THEME["card"], p),
                  stroke_width=4, stroke_fill=alpha_fill((8, 10, 14), 0.7 * p))
        y += size_px + 12
    if subtitle:
        y += 6
        sub_font = load_font(FONT_REGULAR, 32)
        for line in wrap_text(subtitle, sub_font, w - 400)[:2]:
            draw.text((x, y), line, font=sub_font, fill=alpha_fill((240, 240, 240), p),
                      stroke_width=3, stroke_fill=alpha_fill((8, 10, 14), 0.6 * p))
            y += 42
    draw.rectangle([x, y + 10, x + 78, y + 16], fill=alpha_fill(THEME["pink"], p))
    return img.convert("RGB")


def _render_base(spec, time=0.0, duration=6.0):
    size = BASE_SIZE
    if spec.get("layout") == "hero":
        hero = render_hero(spec, size, time, duration)
        if hero is not None:
            return hero
    img = background(size).copy()
    draw_header(img, spec, size, time)
    layout = LAYOUTS.get(spec.get("layout", "desk"), layout_desk)
    layout(img, spec, size, time, duration)
    return img.convert("RGB")


def render_frame(spec, size=(1920, 1080), time=0.0, duration=6.0):
    img = _render_base(spec, time, duration)
    if tuple(size) != BASE_SIZE:
        img = img.resize((int(size[0]), int(size[1])), Image.Resampling.LANCZOS)
    return img


def render_snapshot(spec, size=(1920, 1080), theme_name="ui", duration=6.0, time=None):
    return render_frame(spec, size, duration if time is None else time, duration)


def render_segment(visual, size, theme, duration, fps, out, crf="20", preset="medium",
                   index=1, total=1, fade=False, fade_duration=0.2):
    anim_fps = int(visual.get("anim_fps", 12))
    frames = max(2, math.ceil(duration * anim_fps))
    filters = [f"scale={size[0]}:{size[1]}"]
    if fade and duration > fade_duration * 2:
        filters.append(f"fade=t=in:st=0:d={fade_duration:.3f}")
        filters.append(f"fade=t=out:st={duration - fade_duration:.3f}:d={fade_duration:.3f}")
    filters.extend([f"fps={fps}", "format=yuv420p"])
    work = tempfile.mkdtemp(prefix="ui_motion_")
    try:
        for j in range(frames):
            t = j / anim_fps
            render_frame(visual, size, t, duration).save(os.path.join(work, f"f_{j:04d}.png"))
        subprocess.run([
            "ffmpeg", "-y", "-framerate", str(anim_fps), "-i", os.path.join(work, "f_%04d.png"),
            "-t", f"{duration:.3f}", "-vf", ",".join(filters),
            "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p", out,
        ], check=True)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return True


def main():
    parser = argparse.ArgumentParser(description="渲染 UI motion 样张或片段")
    parser.add_argument("--spec", help="分镜/场景 JSON")
    parser.add_argument("--layout", default="desk")
    parser.add_argument("--title", default="两轨七控")
    parser.add_argument("--subtitle", default="把 AI 当新员工来带")
    parser.add_argument("--out", required=True)
    parser.add_argument("--duration", type=float, default=0.0)
    parser.add_argument("--fps", type=int, default=30)
    args = parser.parse_args()

    if args.spec:
        import json
        spec = json.load(open(args.spec, encoding="utf-8"))
    else:
        spec = {"type": "ui", "layout": args.layout, "title": args.title, "subtitle": args.subtitle}
    if args.duration > 0:
        render_segment(spec, (1920, 1080), "ui", args.duration, args.fps, args.out)
    else:
        render_snapshot(spec).save(args.out)
    print("saved", args.out)


if __name__ == "__main__":
    main()
