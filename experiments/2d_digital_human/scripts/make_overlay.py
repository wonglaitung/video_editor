#!/usr/bin/env python3
"""生成 2D 数字人验证用的背景、圆角遮罩、信息条和字幕。"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / ".claude" / "skills" / "video-explainer" / "scripts"))

from render_pillow import FONT_BOLD, FONT_REGULAR, load_font  # noqa: E402


def make_background(size):
    w, h = size
    img = Image.new("RGB", size, (10, 15, 26))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        draw.line([(0, y), (w, y)], fill=(int(10 + 8 * t), int(15 + 12 * t), int(26 + 20 * t)))
    for x in range(0, w, 48):
        draw.line([(x, 0), (x, h)], fill=(28, 37, 54), width=1)
    for y in range(0, h, 48):
        draw.line([(0, y), (w, y)], fill=(28, 37, 54), width=1)
    glow = Image.new("RGBA", size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([w * 0.42, -h * 0.2, w * 1.1, h * 0.55], fill=(50, 130, 255, 26))
    gd.ellipse([-w * 0.2, h * 0.45, w * 0.45, h * 1.2], fill=(255, 111, 174, 20))
    glow = glow.filter(ImageFilter.GaussianBlur(80))
    return Image.alpha_composite(img.convert("RGBA"), glow)


def make_mask(video_size, radius=28):
    w, h = video_size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    return mask


def make_overlay(size, video_size, title, subtitle):
    w, h = size
    vw, vh = video_size
    x = (w - vw) // 2
    y = 140
    overlay = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    draw.rounded_rectangle(
        [x - 4, y - 4, x + vw + 4, y + vh + 4],
        radius=32, outline=(62, 139, 255, 160), width=3,
    )

    pill = "AI 生成 · 技术验证"
    pill_font = load_font(FONT_BOLD, 20)
    tw = pill_font.getlength(pill)
    draw.rounded_rectangle([x, 64, x + tw + 34, 102], radius=19, fill=(62, 139, 255, 210))
    draw.text((x + 17, 72), pill, font=pill_font, fill=(255, 255, 255, 255))

    lx, ly, lw, lh = x + 40, y + vh - 160, 700, 130
    draw.rounded_rectangle(
        [lx, ly, lx + lw, ly + lh], radius=16,
        fill=(10, 15, 26, 220), outline=(62, 139, 255, 180), width=2,
    )
    draw.rectangle([lx, ly, lx + 8, ly + lh], fill=(255, 111, 174, 255))
    draw.text((lx + 28, ly + 20), title, font=load_font(FONT_BOLD, 38), fill=(255, 255, 255, 255))
    draw.text((lx + 28, ly + 76), subtitle, font=load_font(FONT_REGULAR, 24), fill=(200, 204, 212, 255))

    for yy in range(int(h * 0.76), h):
        alpha = int(150 * (yy - h * 0.76) / (h * 0.24))
        draw.line([(0, yy), (w, yy)], fill=(0, 0, 0, alpha))
    return overlay


def main():
    parser = argparse.ArgumentParser(description="生成 2D 数字人合成素材")
    parser.add_argument("--out-dir", default="/tmp/2d_poc")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--video-width", type=int, default=1280)
    parser.add_argument("--video-height", type=int, default=720)
    parser.add_argument("--title", default="2D 数字人播报验证")
    parser.add_argument("--subtitle", default="Wav2Lip · edge-tts · 口型同步测试")
    parser.add_argument("--line1", default="大家好，欢迎收看本期数字人播报。")
    parser.add_argument("--line2", default="今天我们测试二维数字人的口型同步效果。")
    args = parser.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    size = (args.width, args.height)
    video_size = (args.video_width, args.video_height)

    make_background(size).convert("RGB").save(out / "background.png")
    make_mask(video_size).save(out / "video_mask.png")
    make_overlay(size, video_size, args.title, args.subtitle).save(out / "overlay.png")

    srt = (
        "1\n00:00:00,000 --> 00:00:03,800\n"
        f"{args.line1}\n\n"
        "2\n00:00:03,800 --> 00:00:07,900\n"
        f"{args.line2}\n"
    )
    (out / "sub.srt").write_text(srt, encoding="utf-8")
    print(f"assets -> {out}")


if __name__ == "__main__":
    main()
