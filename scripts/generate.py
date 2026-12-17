#!/usr/bin/env python3
"""Create the starting Kutti Tamil sources from the Noto base fonts.

Run this once to (re)create the drawing sources:

    sources/KuttiTamil-Regular.ufo      outlines and advance widths, edit these
    sources/KuttiTamil-Regular.layout.ttx  character map, names, metrics and
                                        OpenType layout (Tamil shaping, accents)

It merges Noto Sans Tamil Regular with the Latin, Greek and Cyrillic letters
of Noto Sans Regular, then redraws every outline as a rounded, slightly uneven
hand-written stroke (each letter with its own slant, size and baseline).

Warning: running it again overwrites hand edits in the UFO. After you start
drawing, use scripts/build.py only.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from collections import defaultdict
import copy, random, re, shutil, unicodedata

import numpy as np
from scipy.ndimage import gaussian_filter1d
from fontTools import subset
from fontTools.merge import Merger
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import ttProgram
from fontTools.pens.basePen import BasePen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ufoLib import UFOWriter

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "sources/upstream"
UFO = ROOT / "sources/KuttiTamil-Regular.ufo"
LAYOUT = ROOT / "sources/KuttiTamil-Regular.layout.ttx"

# Latin (with Vietnamese and African letters), spacing accents, punctuation,
# currency and arrows from Noto Sans. Tamil comes from Noto Sans Tamil.
LATIN_RANGES = [(0x20, 0x24F), (0x250, 0x2FF), (0x300, 0x36F), (0x1D00, 0x1DFF),
                (0x1E00, 0x1EFF), (0x2000, 0x206F), (0x2070, 0x209F), (0x20A0, 0x20CF),
                (0x2100, 0x214F), (0x2190, 0x21FF), (0x2200, 0x22FF), (0x2C60, 0x2C7F),
                (0xA720, 0xA7FF), (0xAB30, 0xAB6F)]
NO_WIDTH = {0x203F, 0x2040, 0x2054, 0xAB5B}  # tie characters with no advance in Noto


def merge():
    tamil = TTFont(UP / "NotoSansTamil-Regular.ttf")
    latin = TTFont(UP / "NotoSans-Regular.ttf")
    have = set(tamil.getBestCmap())
    add = {c for c in latin.getBestCmap()
           if c not in have and c not in NO_WIDTH and any(a <= c <= b for a, b in LATIN_RANGES)}
    opt = subset.Options(); opt.layout_features = ["*"]; opt.hinting = False; opt.name_IDs = ["*"]
    sub = subset.Subsetter(options=opt); sub.populate(unicodes=add); sub.subset(latin)
    with TemporaryDirectory() as tmp:
        paths = []
        for f, n in ((tamil, "tamil.ttf"), (latin, "latin.ttf")):
            for tag in ("DSIG", "fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX"):
                if tag in f:
                    del f[tag]
            for g in f["glyf"].glyphs.values():
                if hasattr(g, "program"):
                    g.program = ttProgram.Program(); g.program.fromBytecode([])
            p = str(Path(tmp) / n); f.save(p); paths.append(p)
        merged = Merger().merge(paths)
    # Keep Noto Sans's labels for its stylistic sets (e.g. "Titling Alternates").
    for r in latin["name"].names:
        if r.nameID >= 256:
            merged["name"].setName(r.toUnicode(), r.nameID, r.platformID, r.platEncID, r.langID)
    return merged


# ---------------------------------------------------------------- accents
def mark_subtables(font):
    subs = []
    for lk in font["GPOS"].table.LookupList.Lookup:
        for st in lk.SubTable:
            if lk.LookupType == 9:
                st = st.ExtSubTable
            if st.LookupType == 4:
                subs.append(st)
    return subs


def add_base(font, st, glyph, ref):
    # Copy ref's base anchors in one mark-to-base subtable to glyph, centred on its advance.
    bases = st.BaseCoverage.glyphs
    if glyph in bases or ref not in bases:
        return False
    hmtx = font["hmtx"]
    rec = copy.deepcopy(st.BaseArray.BaseRecord[bases.index(ref)])
    dx = (hmtx[glyph][0] - hmtx[ref][0]) // 2
    for a in rec.BaseAnchor:
        if a is None:
            continue
        a.XCoordinate += dx
        if getattr(a, "Format", 1) == 2:
            a.Format = 1; del a.AnchorPoint
    pairs = sorted(zip(bases + [glyph], st.BaseArray.BaseRecord + [rec]), key=lambda p: font.getGlyphID(p[0]))
    st.BaseCoverage.glyphs = [p[0] for p in pairs]
    st.BaseArray.BaseRecord = [p[1] for p in pairs]; st.BaseArray.BaseCount = len(pairs)
    return True


LOOKALIKE = {"ɔ": "o", "ɛ": "e", "ɓ": "b", "ə": "e", "ǝ": "e", "ɗ": "d", "ɖ": "d", "ɩ": "ı", "ɨ": "ı",
             "ʋ": "v", "ɣ": "y", "ʉ": "u", "ʊ": "u", "ɲ": "n", "ŋ": "n", "ƴ": "y", "ƙ": "k",
             "Ɛ": "E", "Ɔ": "O", "Ə": "E", "Ǝ": "E", "Ɓ": "B", "Ɗ": "D", "Ɖ": "D", "Ɩ": "I",
             "Ɨ": "I", "Ʋ": "V", "Ɣ": "Y", "Ʊ": "U", "Ɲ": "N", "Ŋ": "N", "Ƴ": "Y", "Ƙ": "K",
             "ɤ": "y", "Ɤ": "Y"}


def add_capital_ramshorn(font):
    # U+A7CB Ɤ (Dan, Goo) is not in Noto Sans; make it from ɤ (U+0264) at capital height.
    from fontTools.pens.transformPen import TransformPen
    cmap = font.getBestCmap()
    if 0xA7CB in cmap or 0x264 not in cmap:
        return
    src = cmap[0x264]; gs = font.getGlyphSet()
    sy = 714 / 536; sx = 1 + (sy - 1) * 0.45
    pen = TTGlyphPen(gs); gs[src].draw(TransformPen(pen, (sx, 0, 0, sy, 0, 0)))
    font.setGlyphOrder(font.getGlyphOrder() + ["uniA7CB"])
    font["glyf"]["uniA7CB"] = pen.glyph()
    adv, lsb = font["hmtx"][src]
    font["hmtx"]["uniA7CB"] = (round(adv * sx), round(lsb * sx))
    for t in font["cmap"].tables:
        if t.isUnicode():
            t.cmap[0xA7CB] = "uniA7CB"


def attach_marks(font):
    cmap = font.getBestCmap()
    subs = mark_subtables(font)
    # Dotted circle: a vowel sign or accent typed on its own sits on ◌.
    dc = cmap.get(0x25CC)
    for st in subs:
        bases = st.BaseCoverage.glyphs
        ref = next((g for g in (cmap.get(0x6F), cmap.get(0xB95)) if g in bases), bases[0])
        add_base(font, st, dc, ref)
    # Latin letters without their own accent positions borrow them from o / O.
    latin = [st for st in subs if cmap.get(0x6F) in st.BaseCoverage.glyphs or cmap.get(0x4F) in st.BaseCoverage.glyphs]
    for cp, g in sorted(cmap.items()):
        if not (0x80 <= cp < 0x2D00 or 0xA720 <= cp < 0xAB70):
            continue
        ch = chr(cp)
        if ch not in LOOKALIKE and (not unicodedata.category(ch).startswith("L") or unicodedata.decomposition(ch)):
            continue
        ref = cmap.get(ord(LOOKALIKE.get(ch, "O" if ch.isupper() else "o")))
        for st in latin:
            if ref:
                add_base(font, st, g, ref)


# ---------------------------------------------------------- handwriting
class HandPen(BasePen):
    """Samples each contour, smooths it and redraws it as a wobbly hand stroke."""

    def __init__(self, glyphSet, out, params):
        super().__init__(glyphSet)
        self.out, (self.sl, self.sz, self.dy, self.ph) = out, params

    def _moveTo(self, p):
        self.start = self.p = np.array(p, float); self.pts = []

    def _lineTo(self, p):
        self._qCurveToOne((self.p + p) / 2, p)

    def _curveToOne(self, p1, p2, p3):
        self._qCurveToOne(p2, p3)

    def _qCurveToOne(self, q, p):
        q, p = np.array(q, float), np.array(p, float)
        steps = max(2, int((np.linalg.norm(q - self.p) + np.linalg.norm(p - q)) / 6))
        t = np.arange(0, 1, 1 / steps)[:, None]
        self.pts.extend((1 - t) ** 2 * self.p + 2 * t * (1 - t) * q + t * t * p); self.p = p

    def _closePath(self):
        if np.any(self.p != self.start):
            self._lineTo(self.start)
        a = np.array(self.pts); a = np.vstack([a, a[0]])
        s = np.r_[0, np.linalg.norm(np.diff(a, axis=0), axis=1).cumsum()]
        if s[-1] < 10:
            return
        ts = np.linspace(0, s[-1], max(12, round(s[-1] / 21)), endpoint=False)
        x, y = gaussian_filter1d(np.array([np.interp(ts, s, v) for v in a.T]), 1.24, mode="wrap")
        sl, sz, dy, ph = self.sl, self.sz, self.dy, self.ph
        X = x + (y - 270) * sl + 14 * np.sin(y / 88 + ph + x / 356) + 5 * np.sin((y + x) / 49 + ph)
        Y = y * sz + dy + 17 * np.sin(x / 124 + ph + y / 480) + 6 * np.sin(x / 47 + ph - y / 160)
        pts = list(zip(np.rint(X).astype(int).tolist(), np.rint(Y).astype(int).tolist()))
        self.out.qCurveTo(*pts, None); self.out.closePath()

    _endPath = _closePath


def is_mark(font, name):
    return font["hmtx"][name][0] == 0 or "vowelsign" in name or "virama" in name or "comb" in name


def handwrite(font):
    gs = font.getGlyphSet(); glyf = font["glyf"]; new = {}
    for name in font.getGlyphOrder():
        if name in (".notdef",) or glyf[name].numberOfContours == 0:
            continue
        # One personality per letter: Tamil vowel signs share their base's seed.
        r = random.Random(re.sub("(ii?|uu?)vowelsigntamil$", "tamil", name))
        sl, sz, dy, ph = r.uniform(-.085, .09), r.uniform(.91, 1.055), r.uniform(-27, 27), r.uniform(0, 6.28)
        if is_mark(font, name):
            sl *= .48; dy *= .45; sz = (1 + sz) / 2
        pen = TTGlyphPen(None)
        gs[name].draw(HandPen(gs, pen, (sl, sz, dy, ph)))
        new[name] = pen.glyph()
    for name, g in new.items():
        glyf[name] = g


# ------------------------------------------------------------- export
def export(font):
    glyf = font["glyf"]
    chars = defaultdict(list)
    for cp, name in font.getBestCmap().items():
        chars[name].append(cp)
    if UFO.exists():
        shutil.rmtree(UFO)
    with UFOWriter(UFO, formatVersion=3) as w:
        w.writeInfo(SimpleNamespace(familyName="Kutti Tamil", styleName="Regular", unitsPerEm=1000,
                                    ascender=1100, descender=-450, xHeight=536, capHeight=714,
                                    versionMajor=1, versionMinor=0, openTypeOS2WeightClass=400))
        w.writeLib({"public.glyphOrder": font.getGlyphOrder()})
        layer = w.getGlyphSet()
        for name in font.getGlyphOrder():
            g = glyf[name]
            layer.writeGlyph(name, SimpleNamespace(width=font["hmtx"][name][0], unicodes=sorted(chars[name])),
                             drawPointsFunc=lambda pen, g=g: g.drawPoints(pen, glyf))
        layer.writeContents(); w.writeLayerContents()
    # Everything except the outlines and widths, which live in the UFO.
    keep = [t for t in font.keys() if t not in ("GlyphOrder", "glyf", "loca", "hmtx")]
    font.saveXML(LAYOUT, tables=["GlyphOrder"] + keep)


def main():
    font = merge()
    if "STAT" in font:  # refers to Noto's style names; a single Regular needs none
        del font["STAT"]
    add_capital_ramshorn(font)
    attach_marks(font)
    handwrite(font)
    font.save(ROOT / "sources/.generated.ttf")   # temporary, for reading back clean tables
    font = TTFont(ROOT / "sources/.generated.ttf")
    export(font)
    (ROOT / "sources/.generated.ttf").unlink()
    print(f"Wrote {UFO.relative_to(ROOT)} ({len(font.getGlyphOrder())} glyphs) and {LAYOUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
