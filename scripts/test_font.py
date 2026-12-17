#!/usr/bin/env python3
"""Check fonts/ttf/KuttiTamil-Regular.ttf.

- every assigned Tamil character and every letter A-Z / a-z is present;
- HarfBuzz shapes every vowel, consonant + vowel sign and sample sentence with
  no missing glyph (.notdef) and no stray dotted circle;
- accents attach to Latin letters (they are moved by mark positioning).

    python scripts/test_font.py
"""
from pathlib import Path
import sys, unicodedata

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "fonts/ttf/KuttiTamil-Regular.ttf"

VOWELS = "அஆஇஈஉஊஎஏஐஒஓஔஃ"
CONSONANTS = "கஙசஞடணதநபமயரலவழளறனஜஷஸஹஶ"
SIGNS = ["", "ா", "ி", "ீ", "ு", "ூ", "ெ", "ே", "ை", "ொ", "ோ", "ௌ", "்"]
SENTENCES = ["குட்டித் தமிழ்", "நிலா நிலா ஓடி வா!", "அம்மா அப்பா பாப்பா", "எனக்குப் படம் வரையப் பிடிக்கும்.",
             "க்ஷ ஸ்ரீ ௐ", "௧௨௩௪௫௬௭௮௯௦ ₹ 2026", "The quick brown fox jumps over the lazy dog.",
             "Café Ñandú Việt Nam Ɛ́ ɔ̃ Ɤ́", "ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz"]


def main():
    font = TTFont(FONT)
    cmap = font.getBestCmap()
    order = font.getGlyphOrder()
    tamil = [c for c in range(0xB80, 0xC00) if unicodedata.category(chr(c)) != "Cn"]
    missing = [hex(c) for c in tamil + list(range(0x41, 0x5B)) + list(range(0x61, 0x7B)) if c not in cmap]
    assert not missing, f"missing characters: {missing}"

    hbfont = hb.Font(hb.Face(hb.Blob.from_file_path(str(FONT))))
    dotted = cmap[0x25CC]

    def shape(text):
        buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
        hb.shape(hbfont, buf, {})
        return buf

    texts = list(VOWELS) + [c + s for c in CONSONANTS for s in SIGNS] + SENTENCES
    for t in texts:
        names = [order[i.codepoint] for i in shape(t).glyph_infos]
        assert ".notdef" not in names, (t, names)
        assert dotted not in names, (t, "dotted circle inserted")

    # Letters with no ready-made accented form: the accent must be moved onto
    # the letter by mark positioning, not left at its default place.
    for t in ("x̃", "ɔ̃", "Ɛ́", "Ɤ́", "ɓ̀"):
        offsets = [(p.x_offset, p.y_offset) for p in shape(unicodedata.normalize("NFD", t)).glyph_positions]
        assert any(o != (0, 0) for o in offsets[1:]), f"accent not positioned in {t}"

    print(f"PASS: {len(tamil)} Tamil characters, {len(cmap)} characters in all, "
          f"{len(texts)} strings shaped without missing glyphs")


if __name__ == "__main__":
    sys.exit(main())
