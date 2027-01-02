#!/usr/bin/env python3
"""SeoulFinds — photo-led cover generator (from guide 17 onward).

Builds a magazine-style cover from a real-feeling editorial photograph:
  site/assets/img/og/<slug>.jpg    1200x630  (Open Graph / hero / home card)
  site/assets/img/pins/<slug>.jpg  1000x1500 (Pinterest pin)

The text-only flat-colour cards from covers.py are NOT used for new guides.
Only the article passed on the command line is written; earlier covers stay
untouched.

Usage:
  python3 tools/photo_covers.py <slug> <og_source> <pin_source>
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
SITE = ROOT / "site" if (ROOT / "site").exists() else ROOT
FONTS = TOOLS / "fonts" if (TOOLS / "fonts").exists() else ROOT / "fonts"

FR = str(FONTS / "Fraunces.ttf")
IN = str(FONTS / "Inter.ttf")

INK = (38, 31, 26)        # warm espresso
ACCENT = (150, 72, 44)    # terracotta
CREAM = (250, 245, 236)   # paper wash


def fraunces(size: int, wght: int = 560, opsz: int = 144, soft: int = 0, wonk: int = 0) -> ImageFont.FreeTypeFont:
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
    """Largest size whose lines (a newline in `text` is a forced break) fit."""
    paragraphs = text.split("\n")
    for size in sizes:
        font = fraunces(size, **font_kwargs)
        lines: list[str] = []
        for p in paragraphs:
            lines += wrap_text(p, font, max_width)
        if len(lines) <= max_lines:
            return font, lines, size
    font = fraunces(sizes[-1], **font_kwargs)
    lines = []
    for p in paragraphs:
        lines += wrap_text(p, font, max_width)
    return font, lines, sizes[-1]


def grain(img: Image.Image, amount: int = 9, seed: int = 3) -> Image.Image:
    """A whisper of print grain so the type and photo sit on the same paper."""
    noise = Image.effect_noise(img.size, 26).convert("L").filter(ImageFilter.GaussianBlur(0.35))
    layer = Image.merge("RGBA", (noise, noise, noise, Image.new("L", img.size, amount)))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def cover_crop(img: Image.Image, width: int, height: int, *, focus_y: float = 0.5, focus_x: float = 0.5) -> Image.Image:
    """Scale to fill (width, height) and crop around the focus point."""
    src_w, src_h = img.size
    scale = max(width / src_w, height / src_h)
    new_w, new_h = round(src_w * scale), round(src_h * scale)
    resized = img.resize((new_w, new_h), Image.LANCZOS)
    left = round((new_w - width) * focus_x)
    top = round((new_h - height) * focus_y)
    left = max(0, min(new_w - width, left))
    top = max(0, min(new_h - height, top))
    return resized.crop((left, top, left + width, top + height))


def v_gradient_mask(width: int, height: int, stops: list[tuple[float, float]]) -> Image.Image:
    """Alpha mask (L) with linear vertical stops: (y_fraction, alpha 0..1)."""
    mask = Image.new("L", (1, height))
    px = mask.load()
    stops = sorted(stops)
    for y in range(height):
        f = y / max(1, height - 1)
        if f <= stops[0][0]:
            a = stops[0][1]
        elif f >= stops[-1][0]:
            a = stops[-1][1]
        else:
            a = stops[-1][1]
            for (f0, a0), (f1, a1) in zip(stops, stops[1:]):
                if f0 <= f <= f1:
                    t = (f - f0) / (f1 - f0) if f1 > f0 else 0
                    a = a0 + (a1 - a0) * t
                    break
        px[0, y] = round(a * 255)
    return mask.resize((width, height), Image.BILINEAR)


def h_gradient_mask(width: int, height: int, stops: list[tuple[float, float]]) -> Image.Image:
    """Alpha mask (L) with linear horizontal stops: (x_fraction, alpha 0..1)."""
    mask = Image.new("L", (width, 1))
    px = mask.load()
    stops = sorted(stops)
    for x in range(width):
        f = x / max(1, width - 1)
        if f <= stops[0][0]:
            a = stops[0][1]
        elif f >= stops[-1][0]:
            a = stops[-1][1]
        else:
            a = stops[-1][1]
            for (f0, a0), (f1, a1) in zip(stops, stops[1:]):
                if f0 <= f <= f1:
                    t = (f - f0) / (f1 - f0) if f1 > f0 else 0
                    a = a0 + (a1 - a0) * t
                    break
        px[x, 0] = round(a * 255)
    return mask.resize((width, height), Image.BILINEAR)


def wash(img: Image.Image, mask: Image.Image, colour: tuple[int, int, int]) -> Image.Image:
    layer = Image.new("RGBA", img.size, colour + (255,))
    layer.putalpha(mask)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


# --------------------------------------------------------------------------
# Open Graph / hero card — 1200 x 630
# --------------------------------------------------------------------------
def render_og(src: Image.Image, *, label: str, eyebrow: str, headline: str, subline: str, footer: str, date_label: str = "JANUARY 2027") -> Image.Image:
    W, H = 1200, 630
    img = cover_crop(src, W, H, focus_x=0.5, focus_y=0.45)

    # paper wash on the left so the type sits on calm, bright wall, and a thin
    # one along the foot so the footer clears the stone edge
    mask = h_gradient_mask(W, H, [(0.0, 0.92), (0.34, 0.88), (0.52, 0.55), (0.64, 0.0), (1.0, 0.0)])
    img = wash(img, mask, CREAM)
    foot_mask = v_gradient_mask(W, H, [(0.0, 0.0), (0.84, 0.0), (0.93, 0.62), (1.0, 0.80)])
    img = wash(img, foot_mask, CREAM)
    d = ImageDraw.Draw(img)

    m = 68
    # masthead
    draw_tracked(d, m, 72, "SEOULFINDS", inter(20, 700, 32), INK + (255,), tracking=4.0)
    draw_tracked(d, W - m, 72, label, inter(18, 650, 32), ACCENT + (255,), tracking=3.6, align="right")
    d.line((m, 92, W - m, 92), fill=INK + (70,), width=1)

    # eyebrow
    draw_tracked(d, m, 152, eyebrow, inter(16, 650, 32), ACCENT + (255,), tracking=3.4)

    # headline (kept left of the still life; 2 lines: 'Korean cleansing' / 'oil, ranked')
    font, lines, size = fit_headline(
        headline, max_width=600, max_lines=2,
        sizes=[92, 88, 84, 80, 76, 72, 68, 62, 56], wght=540, opsz=144, soft=20
    )
    line_h = int(size * 1.02)
    y = 180
    for line in lines:
        d.text((m, y), line, font=font, fill=INK + (255,), anchor="la")
        y += line_h

    # subline (the five products)
    sub_font = inter(17, 550, 32)
    sub_lines = wrap_text(subline, sub_font, 500)
    sy = min(H - 190, y + 14)
    for sl in sub_lines:
        d.text((m, sy), sl, font=sub_font, fill=(INK[0], INK[1], INK[2], 205))
        sy += 25

    # footer
    d.rectangle((m, H - 92, m + 46, H - 88), fill=ACCENT + (255,))
    d.line((m, H - 74, W - m, H - 74), fill=INK + (50,), width=1)
    foot = inter(15, 600, 32)
    draw_tracked(d, m, H - 48, footer, foot, INK + (165,), tracking=2.6)
    draw_tracked(d, W - m, H - 48, date_label, foot, INK + (165,), tracking=2.6, align="right")

    return grain(img, 8)


# --------------------------------------------------------------------------
# Pinterest pin — 1000 x 1500
# --------------------------------------------------------------------------
def render_pin(src: Image.Image, *, label: str, eyebrow: str, headline: str, subline: str,
               footer: str, number: str, note: str = "Five Korean oil cleansers, compared") -> Image.Image:
    W, H = 1000, 1500
    img = cover_crop(src, W, H, focus_x=0.5, focus_y=0.5)

    # cream wash across the top for the title block, and a thin one at the foot
    top_mask = v_gradient_mask(W, H, [(0.0, 0.95), (0.32, 0.92), (0.48, 0.45), (0.58, 0.0), (1.0, 0.0)])
    img = wash(img, top_mask, CREAM)
    foot_mask = v_gradient_mask(W, H, [(0.0, 0.0), (0.86, 0.0), (0.93, 0.72), (1.0, 0.86)])
    img = wash(img, foot_mask, CREAM)
    d = ImageDraw.Draw(img)

    m = 70
    draw_tracked(d, m, 96, "SEOULFINDS", inter(25, 700, 32), INK + (255,), tracking=5.0)
    draw_tracked(d, W - m, 96, label, inter(21, 650, 32), ACCENT + (255,), tracking=4.0, align="right")
    d.line((m, 122, W - m, 122), fill=INK + (70,), width=2)

    draw_tracked(d, m, 186, eyebrow, inter(19, 650, 32), ACCENT + (255,), tracking=3.8)

    font, lines, size = fit_headline(
        headline, max_width=W - 2 * m, max_lines=3,
        sizes=[126, 118, 110, 102, 96, 90, 84, 78], wght=540, opsz=144, soft=20
    )
    line_h = int(size * 1.02)
    y = 216
    for line in lines:
        d.text((m, y), line, font=font, fill=INK + (255,), anchor="la")
        y += line_h

    sub_font = inter(25, 550, 32)
    sub_lines = wrap_text(subline, sub_font, W - 2 * m)
    sy = y + 30
    for sl in sub_lines:
        d.text((m, sy), sl, font=sub_font, fill=(INK[0], INK[1], INK[2], 215))
        sy += 36

    # round "issue" seal on the right of the footer band
    cx, cy, r = W - m - 74, H - 116, 62
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=ACCENT + (255,), width=3)
    d.ellipse((cx - r + 7, cy - r + 7, cx + r - 7, cy + r - 7), outline=ACCENT + (110,), width=1)
    d.text((cx, cy - 2), number, font=fraunces(64, wght=560, opsz=144), fill=ACCENT + (255,), anchor="mm")
    draw_tracked(d, cx, cy + 34, "ISSUE", inter(12, 650, 32), ACCENT + (230,), tracking=2.2, align="center")

    # footer text (left of the seal)
    d.rectangle((m, H - 140, m + 46, H - 136), fill=ACCENT + (255,))
    d.text((m, H - 112), footer, font=inter(24, 600, 32), fill=INK + (235,))
    d.text((m, H - 76), note, font=inter(20, 500, 32), fill=INK + (175,))

    return grain(img, 8)


CONFIGS: dict[str, dict[str, str]] = {
    # Guide 17 — Korean cleansing oil, ranked
    "anua-heartleaf-vs-manyo-pure-vs-skin1004-centella-vs-round-lab-1025-dokdo-vs-beauty-of-joseon-radiance": {
        "label": "K-BEAUTY · ISSUE 17",
        "eyebrow": "THE OIL CLEANSER EDIT",
        "og_headline": "Korean cleansing\noil, ranked",
        "pin_headline": "Korean cleansing oil, ranked",
        "subline": "Anua · ma:nyo · SKIN1004 · Round Lab · Beauty of Joseon",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five Korean oil cleansers, compared",
        "number": "17",
    },
    # Guide 18 — 75% mechanical keyboards, ranked
    "aula-f75-vs-keychron-v1-max-vs-keychron-k2-vs-rk84-vs-wobkey-rainy75": {
        "label": "TECH & EVERYDAY · ISSUE 18",
        "eyebrow": "THE 75% KEYBOARD EDIT",
        "og_headline": "The 75% keyboard,\nranked",
        "pin_headline": "The 75% keyboard, ranked",
        "subline": "AULA F75 · Keychron V1 Max · Keychron K2 · RK84 · Rainy75",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five 75% boards, from $57 to $160",
        "number": "18",
    },
    # Guide 19 — electric toothbrushes, ranked
    "oral-b-pro-1000-vs-sonicare-4100-vs-oral-b-io-series-9-vs-sonicare-9900-prestige-vs-suri-pro": {
        "label": "TECH & EVERYDAY · ISSUE 19",
        "eyebrow": "THE ELECTRIC TOOTHBRUSH EDIT",
        "og_headline": "The electric toothbrush,\nranked",
        "pin_headline": "The electric toothbrush, ranked",
        "subline": "Oral-B Pro 1000 · Sonicare 4100 · iO Series 9 · 9900 Prestige · SURI Pro",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five brushes, from $40 to $300",
        "number": "19",
    },
    # Guide 20 — buy-it-for-life boots, ranked
    "red-wing-iron-ranger-vs-thursday-captain-vs-blundstone-550-vs-thorogood-american-heritage-vs-danner-mountain-light": {
        "label": "BUY IT FOR LIFE · ISSUE 20",
        "eyebrow": "THE HERITAGE BOOT EDIT",
        "og_headline": "The buy-it-for-life\nboot, ranked",
        "pin_headline": "The buy-it-for-life boot, ranked",
        "subline": "Red Wing Iron Ranger · Thursday Captain · Blundstone 550 · Thorogood · Danner Mountain Light",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five welted boots, from $199 to $470",
        "number": "20",
    },
    # Guide 21 — Korean sunscreen, US edition, ranked
    "skin1004-hyalu-cica-vs-anua-zero-cast-vs-beauty-of-joseon-dayscreen-vs-round-lab-birch-juice-vs-isntree": {
        "label": "K-BEAUTY · ISSUE 21",
        "eyebrow": "THE KOREAN SUNSCREEN EDIT",
        "og_headline": "Korean sunscreen,\nUS edition, ranked",
        "pin_headline": "Korean sunscreen,\nUS edition, ranked",
        "subline": "SKIN1004 · Anua Zero-Cast · Beauty of Joseon · Round Lab · Isntree",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five US-version K-sunscreens, from $12.60 to $24.99",
        "number": "21",
    },
    # Guide 22 — buy-it-for-life coffee grinders, ranked
    "baratza-encore-vs-encore-esp-vs-fellow-ode-gen-2-vs-kingrinder-k6-vs-1zpresso-j-ultra": {
        "label": "BUY IT FOR LIFE · ISSUE 22",
        "eyebrow": "THE BUY-IT-FOR-LIFE GRINDER EDIT",
        "og_headline": "The coffee grinder,\nbuilt to last",
        "pin_headline": "The coffee grinder,\nbuilt to last",
        "subline": "Baratza Encore · Encore ESP · Fellow Ode · Kingrinder K6 · 1Zpresso J-Ultra",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five burr grinders, from $109 to $400",
        "number": "22",
    },
    # Guide 23 — noise-cancelling headphones, ranked
    "sony-wh-1000xm6-vs-bose-quietcomfort-ultra-2nd-gen-vs-apple-airpods-max-2-vs-bose-quietcomfort-2nd-gen-vs-sennheiser-hdb-630": {
        "label": "TECH & EVERYDAY · ISSUE 23",
        "eyebrow": "THE NOISE-CANCELLING EDIT",
        "og_headline": "Best noise-cancelling headphones, ranked",
        "pin_headline": "Best noise-cancelling headphones, ranked",
        "subline": "Sony WH-1000XM6 · Bose QC Ultra · AirPods Max 2 · Bose QC 2nd Gen · Sennheiser HDB 630",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five ANC headphones, from $219 to $500",
        "number": "23",
    },
    # Guide 24 — Korean serums, ranked by job
    "beauty-of-joseon-glow-serum-vs-anua-azelaic-acid-10-vs-skin1004-centella-ampoule-vs-torriden-dive-in-vs-anua-niacinamide-10-txa-4": {
        "label": "K-BEAUTY · ISSUE 24",
        "eyebrow": "THE KOREAN SERUM EDIT",
        "og_headline": "The Korean serum,\nranked by job",
        "pin_headline": "The Korean serum,\nranked by job",
        "subline": "Beauty of Joseon · Anua Azelaic · SKIN1004 · Torriden · Anua TXA",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five Korean serums, from $15.99 to $22.50",
        "number": "24",
    },
    # Guide 25 — buy-it-for-life cast iron skillets, ranked
    "lodge-classic-vs-chef-collection-vs-blacklock-vs-stargazer-vs-field-company-cast-iron-skillet": {
        "label": "BUY IT FOR LIFE · ISSUE 25",
        "eyebrow": "THE CAST IRON SKILLET EDIT",
        "og_headline": "The cast iron skillet,\nbuilt for life",
        "pin_headline": "The cast iron skillet, built for life",
        "subline": "Lodge Classic · Chef Collection · Blacklock · Stargazer · Field",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five cast iron skillets, from $30 to $175",
        "number": "25",
    },
    # Guide 26 — portable chargers (power banks), ranked by job
    "anker-20000mah-87w-vs-iniu-p512-vs-anker-10000mah-30w-vs-ugreen-nexode-130w-vs-anker-laptop-25000mah-165w": {
        "label": "TECH & EVERYDAY · ISSUE 26",
        "eyebrow": "THE PORTABLE CHARGER EDIT",
        "og_headline": "The power bank,\nranked by job",
        "pin_headline": "The power bank,\nranked by job",
        "subline": "Anker 87W · INIU P512 · Anker 10K · UGREEN 130W · Anker 25K",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five power banks, from $25.99 to $119.99",
        "number": "26",
    },
    # Guide 27 — Korean low-pH cleansers, ranked by job
    "anua-heartleaf-quercetinol-vs-cosrx-low-ph-good-morning-vs-round-lab-1025-dokdo-vs-medicube-pdrn-vs-haruharu-black-rice-cleanser": {
        "label": "K-BEAUTY · ISSUE 27",
        "eyebrow": "THE KOREAN CLEANSER EDIT",
        "og_headline": "The Korean cleanser,\nranked by job",
        "pin_headline": "The Korean cleanser,\nranked by job",
        "subline": "Anua Heartleaf · COSRX Good Morning · Round Lab 1025 · medicube PDRN · Haruharu",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five low-pH cleansers, from $8.96 to $16.90",
        "number": "27",
    },
    # Guide 28 — buy-it-for-life chef's knives, ranked by job
    "victorinox-fibrox-pro-vs-mercer-culinary-renaissance-vs-shun-classic-vs-zwilling-pro-vs-wusthof-classic-chef-knife": {
        "label": "BUY IT FOR LIFE · ISSUE 28",
        "eyebrow": "THE CHEF'S KNIFE EDIT",
        "og_headline": "The chef's knife,\nbuilt for life",
        "pin_headline": "The chef's knife,\nbuilt for life",
        "subline": "Victorinox Fibrox · Mercer Renaissance · Shun Classic · Zwilling Pro · Wüsthof Classic",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five chef's knives, from $46 to $164",
        "number": "28",
    },
    # Guide 29 — home air purifiers, ranked by job
    "levoit-core-300-p-vs-levoit-vital-200s-p-vs-winix-5510-vs-coway-airmega-ap-1512hh-mighty-vs-blueair-blue-pure-311i-max-air-purifier": {
        "label": "TECH & EVERYDAY · ISSUE 29",
        "eyebrow": "THE AIR PURIFIER EDIT",
        "og_headline": "The air purifier,\nranked by job",
        "pin_headline": "The air purifier,\nranked by job",
        "subline": "Levoit Core 300-P · Vital 200S-P · Winix 5510 · Coway Mighty · Blueair 311i Max",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five air purifiers, from $85 to $230",
        "number": "29",
    },
    # Guide 30 — Korean retinoids (retinal & retinol), ranked by step
    "celimax-vita-a-retinal-shot-vs-meditherapy-retinal-booster-vs-beauty-of-joseon-revive-eye-serum-vs-cosrx-retinol-0-1-cream-vs-retinol-0-5-oil": {
        "label": "K-BEAUTY · ISSUE 30",
        "eyebrow": "THE KOREAN RETINOL EDIT",
        "og_headline": "The Korean retinol,\nranked by step",
        "pin_headline": "The Korean retinol,\nranked by step",
        "subline": "celimax Retinal Shot · MEDITHERAPY · Beauty of Joseon · COSRX 0.1 · COSRX 0.5 Oil",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five Korean retinoids, from $15.99 to $22.00",
        "number": "30",
    },
    # Guide 31 — buy-it-for-life stainless steel skillets, ranked
    "all-clad-d3-vs-made-in-vs-tramontina-vs-demeyere-industry-5-vs-heritage-steel-stainless-skillet": {
        "label": "BUY IT FOR LIFE · ISSUE 31",
        "eyebrow": "THE STAINLESS SKILLET EDIT",
        "og_headline": "The stainless skillet,\nbuilt for life",
        "pin_headline": "The stainless skillet,\nbuilt for life",
        "subline": "All-Clad D3 · Made In · Tramontina · Demeyere Industry 5 · Heritage Steel",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five clad skillets, from $34 to $250",
        "number": "31",
    },
    # Guide 32 — 2026 e-readers (Kindle vs Paperwhite vs Signature vs Colorsoft vs Kobo Libra Colour)
    "kindle-2026-vs-kindle-paperwhite-2026-vs-paperwhite-signature-edition-vs-kindle-colorsoft-vs-kobo-libra-colour": {
        "label": "TECH & EVERYDAY · ISSUE 32",
        "eyebrow": "THE E-READER EDIT",
        "og_headline": "The e-reader,\nranked by reader",
        "pin_headline": "The e-reader,\nranked by reader",
        "subline": "Kindle · Kindle Paperwhite · Paperwhite Signature · Kindle Colorsoft · Kobo Libra Colour",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five e-readers, from $150 to $290",
        "number": "32",
    },
    # Guide 33 — Korean lip masks & lip serums, ranked by job
    "laneige-lip-sleeping-mask-vs-medicube-pdrn-lip-sleeping-mask-vs-dr-reju-all-pdrn-lip-serum-vs-abib-pdrn-collagen-lip-mask-vs-torriden-ceramide-lip-essence": {
        "label": "K-BEAUTY · ISSUE 33",
        "eyebrow": "THE KOREAN LIP MASK EDIT",
        "og_headline": "The Korean lip mask,\nranked by job",
        "pin_headline": "The Korean lip mask,\nranked by job",
        "subline": "LANEIGE · medicube PDRN · Dr.Reju-All · Abib Glazed Jelly · Torriden",
        "footer": "SEOULFINDS.GITHUB.IO",
        "pin_footer": "Full guide at seoulfinds.github.io",
        "pin_note": "Five Korean lip masks, from $12.81 to $24.00",
        "number": "33",
    },
}


def main() -> None:
    if len(sys.argv) != 4:
        raise SystemExit("usage: photo_covers.py <slug> <og_source> <pin_source>")
    slug, og_src, pin_src = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    cfg = CONFIGS.get(slug)
    if cfg is None:
        raise SystemExit(f"no cover config for slug: {slug}")

    og = Image.open(og_src).convert("RGB")
    pin = Image.open(pin_src).convert("RGB")

    og_out = render_og(
        og,
        label=cfg["label"],
        eyebrow=cfg["eyebrow"],
        headline=cfg["og_headline"],
        subline=cfg["subline"],
        footer=cfg["footer"],
        date_label=cfg.get("date", "JANUARY 2027"),
    )
    pin_out = render_pin(
        pin,
        label=cfg["label"],
        eyebrow=cfg["eyebrow"],
        headline=cfg["pin_headline"],
        subline=cfg["subline"],
        footer=cfg["pin_footer"],
        number=cfg["number"],
        note=cfg["pin_note"],
    )

    og_dir = SITE / "assets" / "img" / "og"
    pin_dir = SITE / "assets" / "img" / "pins"
    og_dir.mkdir(parents=True, exist_ok=True)
    pin_dir.mkdir(parents=True, exist_ok=True)
    og_out.save(og_dir / f"{slug}.jpg", quality=90, optimize=True, progressive=True)
    pin_out.save(pin_dir / f"{slug}.jpg", quality=90, optimize=True, progressive=True)
    print("wrote", og_dir / f"{slug}.jpg", og_out.size)
    print("wrote", pin_dir / f"{slug}.jpg", pin_out.size)


if __name__ == "__main__":
    main()
