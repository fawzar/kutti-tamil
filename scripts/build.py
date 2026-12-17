#!/usr/bin/env python3
"""Build Kutti Tamil from its drawing sources.

    sources/KuttiTamil-Regular.ufo          outlines and advance widths (edit in
                                            FontForge, Fontra, Glyphs, RoboFont...)
    sources/KuttiTamil-Regular.layout.ttx   character map and OpenType layout

writes fonts/ttf/KuttiTamil-Regular.ttf and fonts/webfonts/KuttiTamil-Regular.woff2.

You can redraw, move and resize any glyph and change its width. Keep glyph
names and Unicode values as they are: the Tamil shaping rules refer to glyphs
by name. Accent and vowel-sign positions (anchors) live in the layout file.

    python scripts/build.py
"""
from pathlib import Path
from types import SimpleNamespace

from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import ttProgram
from fontTools.ufoLib import UFOReader
from fontTools.pens.ttGlyphPen import TTGlyphPointPen
from fontTools.misc.roundTools import otRound

ROOT = Path(__file__).resolve().parents[1]
UFO = ROOT / "sources/KuttiTamil-Regular.ufo"
LAYOUT = ROOT / "sources/KuttiTamil-Regular.layout.ttx"
FAMILY, PS, VERSION = "Kutti Tamil", "KuttiTamil-Regular", "1.000"
REPO = "https://github.com/fawzar/kutti-tamil"
COPYRIGHT = ("Copyright 2026 The Kutti Tamil Project Authors (" + REPO + "), "
             "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/tamil), "
             "Copyright 2022 The Noto Project Authors (https://github.com/notofonts/latin-greek-cyrillic)")
ASCENT, DESCENT = 1100, -450
BUILD_DATE = 3880310400  # 2026-12-17, fixed so every build is identical


def load():
    font = TTFont(recalcTimestamp=False)
    font.importXML(LAYOUT)
    order = font.getGlyphOrder()
    cmap = {}
    for cp, name in font.getBestCmap().items():
        cmap.setdefault(name, []).append(cp)
    glyf = newTable("glyf"); glyf.glyphOrder = order; glyf.glyphs = {}
    hmtx = newTable("hmtx"); hmtx.metrics = {}
    with UFOReader(UFO) as reader:
        layer = reader.getGlyphSet()
        missing = set(order) - set(layer.keys())
        assert not missing, f"glyphs missing from the UFO: {sorted(missing)[:10]}"
        for name in order:
            info = SimpleNamespace(unicodes=[], width=0)
            pen = TTGlyphPointPen(glyphSet=None)
            layer.readGlyph(name, info, pen)
            assert sorted(info.unicodes or []) == sorted(cmap.get(name, [])), \
                f"{name}: Unicode values changed in the UFO; keep them as generated"
            glyph = pen.glyph()
            glyf.glyphs[name] = glyph
            hmtx.metrics[name] = (otRound(info.width or 0), 0)
    font["glyf"], font["hmtx"], font["loca"] = glyf, hmtx, newTable("loca")
    for name in order:
        g = glyf[name]
        g.recalcBounds(glyf)
        if g.numberOfContours:
            hmtx.metrics[name] = (hmtx.metrics[name][0], g.xMin)
    return font


def finish(font):
    name = font["name"]
    keep = [r for r in name.names if r.nameID >= 256]  # stylistic-set labels
    name.names = keep
    values = {
        0: COPYRIGHT, 1: FAMILY, 2: "Regular", 3: f"{VERSION};UKWN;{PS}", 4: f"{FAMILY} Regular",
        5: f"Version {VERSION}", 6: PS, 8: "The Kutti Tamil Project Authors",
        9: "Fawzar; Noto Sans Tamil by Indian Type Foundry, Tom Grace and the Monotype Design Team; "
           "Noto Sans by the Monotype Design Team",
        10: "Kutti Tamil is a playful handwritten Tamil and Latin typeface inspired by a child "
            "practising letters in a school notebook.",
        11: REPO, 12: "https://github.com/fawzar",
        13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. "
            "This license is available with a FAQ at: https://openfontlicense.org",
        14: "https://openfontlicense.org",
    }
    for nid, value in values.items():
        name.setName(value, nid, 3, 1, 0x409)
    head, hhea, os2, glyf = font["head"], font["hhea"], font["OS/2"], font["glyf"]
    head.fontRevision = float(VERSION); head.macStyle = 0
    head.created = head.modified = BUILD_DATE
    os2.usWeightClass, os2.usWidthClass, os2.achVendID = 400, 5, "UKWN"
    os2.fsType = 0
    os2.fsSelection = (os2.fsSelection | 0x40 | 0x80) & ~(0x01 | 0x20 | 0x200)
    font["post"].italicAngle = 0
    hhea.caretSlopeRise, hhea.caretSlopeRun = 1, 0
    ymax = max(getattr(glyf[n], "yMax", 0) for n in font.getGlyphOrder())
    ymin = min(getattr(glyf[n], "yMin", 0) for n in font.getGlyphOrder())
    hhea.ascent, hhea.descent, hhea.lineGap = ASCENT, DESCENT, 0
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = ASCENT, DESCENT, 0
    os2.usWinAscent, os2.usWinDescent = max(ASCENT, ymax), max(-DESCENT, -ymin)
    os2.recalcUnicodeRanges(font); os2.recalcCodePageRanges(font); os2.recalcAvgCharWidth(font)
    for tag in ("DSIG", "fpgm", "prep", "cvt ", "gasp", "hdmx", "LTSH", "VDMX"):
        if tag in font:
            del font[tag]
    # Unhinted: smooth rendering at every size, with smart dropout control.
    gasp = newTable("gasp"); gasp.version = 1; gasp.gaspRange = {0xFFFF: 0x000F}; font["gasp"] = gasp
    prep = newTable("prep"); prep.program = ttProgram.Program()
    prep.program.fromAssembly(["PUSHW[ ]", "511", "SCANCTRL[ ]", "PUSHB[ ]", "4", "SCANTYPE[ ]"])
    font["prep"] = prep
    meta = newTable("meta"); meta.data = {"dlng": "Taml, Latn", "slng": "Taml, Latn"}; font["meta"] = meta


def main():
    font = load()
    finish(font)
    ttf = ROOT / "fonts/ttf" / f"{PS}.ttf"
    web = ROOT / "fonts/webfonts" / f"{PS}.woff2"
    ttf.parent.mkdir(parents=True, exist_ok=True); web.parent.mkdir(parents=True, exist_ok=True)
    font.save(ttf)
    w = TTFont(ttf, recalcTimestamp=False); w.flavor = "woff2"; w.save(web)
    print(f"{ttf.relative_to(ROOT)}: {len(font.getGlyphOrder())} glyphs, {len(font.getBestCmap())} characters")


if __name__ == "__main__":
    main()
