"""Check a Keelthorn family kit independently of its source and build environment.

Run with Python, fontTools, brotli and uharfbuzz. Pass the directory containing
the eight font files, or run alongside them in the extracted kit.
"""

import argparse
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.ttLib import TTFont, TTLibError, woff2

CUTS = ("Regular", "Iron", "Elder", "Storm")
# Deliberately independent of the drawing registry. Some letters are shared.
ELDER = "ᚠᚢᚦᚨᚱᚲᚷᚹᚺᚾᛁᛃᛇᛈᛉᛊᛏᛒᛖᛗᛚᛜᛞᛟ"
LONG_BRANCH = "ᚠᚢᚦᚬᚱᚴᚼᚾᛁᛅᛋᛏᛒᛘᛚᛦ"
SHORT_TWIG = "ᚠᚢᚦᚭᚱᚴᚽᚿᛁᛆᛌᛐᛓᛙᛚᛧ"
PUNCTUATION = "᛫᛬᛭"
ORNAMENTS = "".join(map(chr, range(0xE000, 0xE00F)))
LATIN = "".join(map(chr, range(32, 127))) + "\u00a0·ÁÄÅÆÉÍÐÓÖØÚÜÝÞáäåæéíðóöøúüýþ–—‘’“”…"
ROWS = (ELDER, LONG_BRANCH, SHORT_TWIG, PUNCTUATION, ORNAMENTS, LATIN)
REQUIRED = set("".join(ROWS))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def shape(font, text):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    require(
        buf.glyph_infos and all(g.codepoint for g in buf.glyph_infos),
        f"Missing glyph in {text!r}",
    )
    return [
        (g.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True)
    ]


def inspect(path):
    data = path.read_bytes()
    if path.suffix == ".woff2":
        decoded = BytesIO()
        woff2.decompress(BytesIO(data), decoded)
        data = decoded.getvalue()
    with TTFont(BytesIO(data), checkChecksums=2) as font:
        ps = font["name"].getDebugName(6)
        require(ps == path.stem, f"PostScript name {ps!r} differs from filename")
        family = font["name"].getDebugName(16)
        cut = font["name"].getDebugName(17)
        require(
            family == "Keelthorn" and f"{family}-{cut}" == ps,
            f"Invalid family grouping on {path.name}",
        )
        require(font.getGlyphName(0) == ".notdef", "Missing .notdef")
        cmap = {chr(c): name for c, name in font.getBestCmap().items()}
        missing = sorted(REQUIRED - cmap.keys())
        require(not missing, "Missing " + ", ".join(f"U+{ord(c):04X}" for c in missing))
        glyphs = font.getGlyphSet()
        outlines = {}
        metrics = {}
        os2 = font["OS/2"]
        for char, name in {**cmap, ".notdef": ".notdef"}.items():
            advance, lsb = font["hmtx"][name]
            metrics[char] = (advance, lsb)
            require(advance > 0, f"Nonpositive advance on {name}")
            glyph = font["glyf"][name]
            if char in (" ", "\u00a0"):
                require(glyph.numberOfContours == 0, f"Visible space {name}")
                continue
            require(glyph.numberOfContours != 0, f"Empty outline {name}")
            pen = AreaPen(glyphs)
            glyphs[name].draw(pen)
            require(abs(pen.value) > 0, f"No ink area on {name}")
            points, ends, flags = glyph.getCoordinates(font["glyf"])
            # WOFF2 can alter storage flags. Keep only on-curve markers.
            outlines[char] = (tuple(points), tuple(ends), tuple(f & 1 for f in flags))
            if glyph.yMax > os2.usWinAscent or glyph.yMin < -os2.usWinDescent:
                print(f"Review {path.name}: {name} exceeds Windows vertical metrics")
        require(metrics[" "] == metrics["\u00a0"], "Spaces disagree")
        for row in (ELDER, LONG_BRANCH, SHORT_TWIG, PUNCTUATION, ORNAMENTS):
            require(
                len({outlines[c] for c in row}) == len(row),
                f"Duplicate drawings in {row!r}",
            )
        require(
            all(metrics[c][0] == 700 for c in ORNAMENTS),
            "Ornaments must align on the 700-unit tile grid",
        )
        shaper = hb.Font(hb.Face(data))
        samples = {}
        for row in ROWS:
            result = shape(shaper, row)
            expected = [font.getGlyphID(cmap[char]) for char in row]
            require(
                [g[0] for g in result] == expected,
                f"Unexpected substitution in {row!r}",
            )
            samples[row] = result
        samples["pairs"] = shape(shaper, "AVATAR ÞÓR ÆGIR Fjord ᚠ᛬ᚢ᛫ᚦ᛭ᚱ")
        return outlines, metrics, samples


def verify(folder):
    previous = {}
    repertoire = None
    for cut in CUTS:
        ttf = folder / f"Keelthorn-{cut}.ttf"
        web = ttf.with_suffix(".woff2")
        outlines, metrics, samples = inspect(ttf)
        for label, desktop, browser in zip(
            ("outlines", "metrics", "shaping"),
            (outlines, metrics, samples),
            inspect(web),
            strict=True,
        ):
            require(desktop == browser, f"{cut} {label} differ across formats")
        if repertoire is None:
            repertoire = metrics.keys()
        require(metrics.keys() == repertoire, f"{cut} repertoire differs")
        for other, prior in previous.items():
            for name, row in (
                ("Latin", LATIN),
                ("Runic", ELDER + LONG_BRANCH + SHORT_TWIG),
            ):
                require(
                    any(outlines[c] != prior[c] for c in row if not c.isspace()),
                    f"{cut} and {other} share identical {name} drawings",
                )
        previous[cut] = outlines
        print(f"{cut} OK · {len(metrics) - 1} mappings · TTF and WOFF2 agree")


def main():
    here = Path(__file__).resolve().parent
    default = (
        here
        if (here / "Keelthorn-Regular.ttf").is_file()
        else here.parent.parent / "output" / "keelthorn"
    )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=default)
    args = parser.parse_args()
    try:
        verify(args.directory)
    except (ValueError, OSError, TTLibError) as exc:
        parser.exit(1, f"Verification failed: {exc}\n")


if __name__ == "__main__":
    main()
