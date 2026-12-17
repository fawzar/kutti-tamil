# Kutti Tamil

**குட்டித் தமிழ்** (Kutti Tamil, "little Tamil") is a playful handwritten typeface for Tamil and Latin. Rounded strokes, gently wobbling lines and an uneven baseline make it look like a child practising letters in a school notebook. Every letter has its own small tilt, size and position.

![Kutti Tamil specimen](documentation/specimen.png)

Good for children's books, classroom and learning materials, invitations, greeting cards, comics, packaging and friendly social media posts.

## Character set

- the full Tamil Unicode block (72 characters) with complete Tamil OpenType shaping: vowel signs, conjuncts, Grantha letters, க்ஷ, ஸ்ரீ and Tamil numerals
- Latin: the Google Fonts Latin Core set and much of Latin Extended, including Vietnamese and many African languages, with accent positioning
- 1,960 characters, 2,460 glyphs

## Download

- [KuttiTamil-Regular.ttf](fonts/ttf/KuttiTamil-Regular.ttf) for desktop apps
- [KuttiTamil-Regular.woff2](fonts/webfonts/KuttiTamil-Regular.woff2) for websites

```css
@font-face {
  font-family: "Kutti Tamil";
  src: url("KuttiTamil-Regular.woff2") format("woff2");
  font-display: swap;
}
```

## Editing the letters

The drawings live in **`sources/KuttiTamil-Regular.ufo`**. Open it in any UFO font editor, for example [FontForge](https://fontforge.org) (free), [Fontra](https://fontra.xyz) (free), Glyphs or RoboFont. Then redraw, move or resize letters and change their widths.

- Keep glyph names and Unicode values unchanged: the Tamil shaping rules refer to glyphs by name.
- Accent and vowel-sign positions (anchors) and kerning are in `sources/KuttiTamil-Regular.layout.ttx`.

Rebuild after editing:

```bash
python -m pip install -r requirements.txt
python scripts/build.py           # UFO + layout -> fonts/ttf and fonts/webfonts
python scripts/test_font.py       # coverage and shaping checks
python scripts/render_specimen.py # documentation images
```

`scripts/generate.py` created the starting UFO from the Noto base fonts in `sources/upstream/`. Running it again **overwrites** hand edits, so use `build.py` once you have started drawing.

## Credits and license

Designed by Fawzar. Based on **Noto Sans Tamil** (Indian Type Foundry, Tom Grace and the Monotype Design Team) and **Noto Sans** (Monotype Design Team) by the Noto Project Authors, both under the SIL Open Font License.

Kutti Tamil is licensed under the [SIL Open Font License 1.1](OFL.txt). You can use it free in personal and commercial work, and bundle, modify and share it. You can't sell the font on its own.
