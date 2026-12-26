#!/usr/bin/env python3
"""SeoulFinds — cover / social card generator.

Builds, from the fonts in ../fonts:
  site/assets/img/og/<slug>.jpg       1200x630  Open Graph / Twitter card
  site/assets/img/pins/<slug>.jpg     1000x1500 Pinterest pin
  site/assets/img/og/og-default.jpg   1200x630  home page card
  site/assets/img/favicon-*.png       app icons

Run:  python3 tools/covers.py
"""
from __future__ import annotations

import json
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SITE = ROOT / "site" if (ROOT / "site").exists() else ROOT
FONTS = TOOLS / "fonts" if (TOOLS / "fonts").exists() else ROOT / "fonts"
ARTICLES = json.loads((TOOLS / "articles.json").read_text(encoding="utf-8"))

FR = str(FONTS / "Fraunces.ttf")
IN = str(FONTS / "Inter.ttf")

PAPER = "#FBF9F4"
INK = "#171411"


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))


def fraunces(size: int, wght: int = 600, opsz: int = 144, soft: int = 0, wonk: int = 0) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(FR, size)
    font.set_variation_by_axes([opsz, wght, soft, wonk])
    return font


def inter(size: int, wght: int = 500, opsz: int = 32) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(IN, size)
    font.set_variation_by_axes([opsz, wght])
    return font


def tracked_width(text: str, font: ImageFont.FreeTypeFont, tracking: float) -> float:
    return sum(font.getlength(ch) for ch in text) + tracking * max(0, len(text) - 1)


def draw_tracked(draw: ImageDraw.ImageDraw, x: float, baseline: float, text: str,
                 font: ImageFont.FreeTypeFont, fill, tracking: float = 0.0,
                 align: str = "left") -> float:
    total = tracked_width(text, font, tracking)
    if align == "right":
        x -= total
    elif align == "center":
        x -= total / 2
    for ch in text:
        draw.text((x, baseline), ch, font=font, fill=fill, anchor="ls")
        x += font.getlength(ch) + tracking
    return total


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if font.getlength(trial) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit_headline(text: str, max_width: float, max_lines: int,
                 sizes: list[int], **font_kwargs) -> tuple[ImageFont.FreeTypeFont, list[str], int]:
    """Largest font size whose wrapped headline fits in max_lines."""
    for size in sizes:
        font = fraunces(size, **font_kwargs)
        lines = wrap_text(text, font, max_width)
        if len(lines) <= max_lines:
            return font, lines, size
    font = fraunces(sizes[-1], **font_kwargs)
    return font, wrap_text(text, font, max_width), sizes[-1]


def add_grain(img: Image.Image, amount: int = 14, seed: int = 7) -> Image.Image:
    """Very light print-like grain so flat colour fields do not look sterile."""
    random.seed(seed)
    w, h = img.size
    noise = Image.effect_noise((w, h), 42).convert("L")
    noise = noise.filter(ImageFilter.GaussianBlur(0.4))
    grain = Image.merge("RGBA", (noise, noise, noise, Image.new("L", (w, h), amount)))
    return Image.alpha_composite(img.convert("RGBA"), grain).convert("RGB")


def theme_colors(theme: dict) -> tuple[str, str, str]:
    return theme["bg"], theme["fg"], theme["accent"]


# --------------------------------------------------------------------------
# Open Graph card — 1200 x 630
# --------------------------------------------------------------------------
def render_og(article: dict) -> Image.Image:
    W, H = 1200, 630
    theme = article["cover"]
    bg, fg, accent = theme_colors(theme)

    img = Image.new("RGBA", (W, H), hex_rgb(bg) + (255,))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # big translucent disc on the right, then the solid accent badge
    d.ellipse((820, 90, 1320, 590), fill=hex_rgb(fg) + (22,))
    d.ellipse((980, 60, 1180, 260), outline=hex_rgb(accent) + (130,), width=3)

    badge_cx, badge_cy, badge_r = 1010, 352, 150
    d.ellipse((badge_cx - badge_r, badge_cy - badge_r, badge_cx + badge_r, badge_cy + badge_r),
              fill=hex_rgb(accent) + (255,))
    num_font = fraunces(168, wght=600, opsz=144)
    d.text((badge_cx, badge_cy - 6), theme["number"], font=num_font, fill=hex_rgb(bg) + (255,), anchor="mm")

    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)

    # masthead
    m = 64
    small = inter(19, 650, 32)
    draw_tracked(d, m, 68, "SEOULFINDS", small, hex_rgb(fg), tracking=3.2)
    draw_tracked(d, W - m, 68, theme["label"], small, hex_rgb(accent), tracking=3.2, align="right")
    d.line((m, 88, W - m, 88), fill=hex_rgb(fg) + (70,), width=1)

    # headline
    font, lines, size = fit_headline(
        theme["headline"], max_width=730, max_lines=4,
        sizes=[82, 78, 74, 70, 66, 62, 58], wght=600, opsz=144
    )
    line_h = int(size * 1.06)
    y = 152
    for line in lines:
        d.text((m, y), line, font=font, fill=hex_rgb(fg) + (255,), anchor="la")
        y += line_h

    # accent rule + footer
    d.rectangle((m, 548, m + 56, 552), fill=hex_rgb(accent) + (255,))
    d.line((m, 572, W - m, 572), fill=hex_rgb(fg) + (60,), width=1)
    foot = inter(17, 550, 32)
    draw_tracked(d, m, 602, "SEOULFINDS.GITHUB.IO", foot, hex_rgb(fg) + (170,), tracking=2.4)
    draw_tracked(d, W - m, 602, "DECEMBER 2026", foot, hex_rgb(fg) + (170,), tracking=2.4, align="right")

    out = img.convert("RGB")
    return add_grain(out, 12)


# --------------------------------------------------------------------------
# Pinterest pin — 1000 x 1500
# --------------------------------------------------------------------------
def render_pin(article: dict) -> Image.Image:
    W, H = 1000, 1500
    theme = article["cover"]
    bg, fg, accent = theme_colors(theme)

    img = Image.new("RGBA", (W, H), hex_rgb(bg) + (255,))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # decorative shapes top-right & bottom-left
    d.ellipse((660, -180, 1240, 400), fill=hex_rgb(fg) + (20,))
    d.ellipse((-220, 1180, 260, 1660), outline=hex_rgb(accent) + (120,), width=4)

    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)

    m = 72
    small = inter(24, 650, 32)
    draw_tracked(d, m, 92, "SEOULFINDS", small, hex_rgb(fg), tracking=4)
    draw_tracked(d, W - m, 92, theme["label"], small, hex_rgb(accent), tracking=4, align="right")
    d.line((m, 118, W - m, 118), fill=hex_rgb(fg) + (70,), width=2)

    # headline
    font, lines, size = fit_headline(
        theme["headline"], max_width=W - 2 * m, max_lines=6,
        sizes=[126, 118, 110, 102, 96, 90, 84, 78, 72], wght=600, opsz=144
    )
    line_h = int(size * 1.05)
    y = 190
    for line in lines:
        d.text((m, y), line, font=font, fill=hex_rgb(fg) + (255,), anchor="la")
        y += line_h

    # badge
    badge_r = 138
    cx, cy = 220, 1300
    d.ellipse((cx - badge_r, cy - badge_r, cx + badge_r, cy + badge_r), fill=hex_rgb(accent) + (255,))
    num_font = fraunces(150, wght=600, opsz=144)
    d.text((cx, cy - 6), theme["number"], font=num_font, fill=hex_rgb(bg) + (255,), anchor="mm")

    # footer text right of badge
    fx = 420
    kicker_size = 40
    kicker_font = fraunces(kicker_size, wght=500, opsz=72)
    while kicker_font.getlength(theme["kicker"]) > W - m - fx and kicker_size > 22:
        kicker_size -= 2
        kicker_font = fraunces(kicker_size, wght=500, opsz=72)
    d.text((fx, 1268), theme["kicker"], font=kicker_font, fill=hex_rgb(fg) + (255,))
    d.text((fx, 1330), "Full guide at seoulfinds.github.io", font=inter(24, 500, 32), fill=hex_rgb(fg) + (185,))

    d.line((m, 1464, W - m, 1464), fill=hex_rgb(fg) + (60,), width=2)
    draw_tracked(d, m, 1440, "", small, hex_rgb(fg), tracking=4)

    out = img.convert("RGB")
    return add_grain(out, 12)


# --------------------------------------------------------------------------
# Default site card — 1200 x 630
# --------------------------------------------------------------------------
def render_default_og() -> Image.Image:
    W, H = 1200, 630
    img = Image.new("RGBA", (W, H), hex_rgb(PAPER) + (255,))
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.ellipse((770, 150, 1330, 710), outline=hex_rgb("#B8452A") + (120,), width=3)
    d.ellipse((880, 260, 1160, 540), fill=hex_rgb("#171411") + (255,))
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img)

    m = 72
    d.text((m, 250), "SeoulFinds", font=fraunces(132, wght=700, opsz=144), fill=hex_rgb(INK) + (255,), anchor="ls")
    d.rectangle((m, 286, m + 72, 292), fill=hex_rgb("#B8452A") + (255,))
    tag = "What the internet's toughest critics actually recommend."
    f1 = fraunces(40, wght=400, opsz=72)
    y = 360
    for line in wrap_text(tag, f1, 700):
        d.text((m, y), line, font=f1, fill=hex_rgb("#4A443B") + (255,), anchor="la")
        y += 52
    draw_tracked(d, m, 560, "K-BEAUTY  ·  BUY IT FOR LIFE  ·  TECH & EVERYDAY", inter(19, 650, 32),
                 hex_rgb("#7D7466"), tracking=2.6)
    # monogram in disc
    d.text((1020, 392), "S", font=fraunces(150, wght=700, opsz=144), fill=hex_rgb(PAPER) + (255,), anchor="mm")
    return add_grain(img.convert("RGB"), 10)


# --------------------------------------------------------------------------
# Icons
# --------------------------------------------------------------------------
def render_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    radius = int(size * 0.22)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=hex_rgb(INK) + (255,))
    font = fraunces(int(size * 0.66), wght=700, opsz=144)
    d.text((size / 2, size * 0.5 + size * 0.02), "S", font=font, fill=hex_rgb(PAPER) + (255,), anchor="mm")
    return img


def main() -> None:
    og_dir = SITE / "assets" / "img" / "og"
    pin_dir = SITE / "assets" / "img" / "pins"
    og_dir.mkdir(parents=True, exist_ok=True)
    pin_dir.mkdir(parents=True, exist_ok=True)

    for article in ARTICLES:
        slug = article["slug"]
        og = render_og(article)
        og.save(og_dir / f"{slug}.jpg", quality=88, optimize=True, progressive=True)
        pin = render_pin(article)
        pin.save(pin_dir / f"{slug}.jpg", quality=88, optimize=True, progressive=True)
        print("cover:", slug)

    render_default_og().save(og_dir / "og-default.jpg", quality=88, optimize=True, progressive=True)

    render_icon(512).save(SITE / "assets" / "img" / "icon-512.png", optimize=True)
    render_icon(180).save(SITE / "assets" / "img" / "apple-touch-icon.png", optimize=True)
    render_icon(64).save(SITE / "assets" / "img" / "favicon-64.png", optimize=True)
    render_icon(32).save(SITE / "assets" / "img" / "favicon-32.png", optimize=True)
    print("done")


if __name__ == "__main__":
    main()
