#!/usr/bin/env python3
"""Render documentation/specimen.png and the Google Fonts article image."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = str(ROOT / "fonts/ttf/KuttiTamil-Regular.ttf")
PAPER, RULE, MARGIN = "#fffbee", "#acdbea", "#f2a99a"
RED, BLUE, GREEN, PURPLE = "#d54638", "#23499c", "#0e7a5f", "#6b3d8f"


def font(size):
    return ImageFont.truetype(FONT, size, layout_engine=ImageFont.Layout.RAQM)


def notebook(w, h, gap):
    im = Image.new("RGB", (w, h), PAPER); d = ImageDraw.Draw(im)
    for y in range(gap, h, gap):
        d.line((0, y, w, y), fill=RULE, width=2)
    d.line((100, 0, 100, h), fill=MARGIN, width=3)
    return im, d


def write(d, x, baseline, text, size, fill):
    d.text((x, baseline), text, font=font(size), fill=fill, anchor="ls", language="ta")


def specimen():
    im, d = notebook(1800, 1980, 180)
    rows = [("குட்டித் தமிழ்", 150, RED), ("அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ ஃ", 72, BLUE),
            ("க ங ச ஞ ட ண த ந ப", 100, GREEN), ("ம ய ர ல வ ழ ள ற ன", 100, BLUE),
            ("க கா கி கீ கு கூ கெ கே கை கொ கோ கௌ க்", 62, PURPLE),
            ("அம்மா அப்பா பாப்பா", 110, BLUE), ("நிலா நிலா ஓடி வா!", 110, RED),
            ("Hello! ABC abc 0123456789", 96, GREEN), ("The quick brown fox jumps.", 90, PURPLE),
            ("Kutti Tamil  /  Regular", 44, BLUE)]
    for i, (text, size, fill) in enumerate(rows):
        write(d, 160, 160 + i * 180, text, size, fill)
    im.save(ROOT / "documentation/specimen.png", optimize=True)


def article():
    im, d = notebook(2048, 1024, 170)
    write(d, 170, 270, "குட்டித் தமிழ்", 170, RED)
    write(d, 170, 500, "நிலா நிலா ஓடி வா!", 115, BLUE)
    write(d, 170, 670, "அம்மா அப்பா பாப்பா", 115, GREEN)
    write(d, 170, 840, "Kutti Tamil  ·  ABC abc 123", 100, PURPLE)
    out = ROOT / "documentation/article"; out.mkdir(parents=True, exist_ok=True)
    im.save(out / "kutti-tamil-specimen.png", optimize=True)


if __name__ == "__main__":
    specimen(); article()
    print("Rendered documentation/specimen.png and documentation/article/kutti-tamil-specimen.png")
