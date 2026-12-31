"""Compile a fixed-pitch family on the DejaVu Sans Mono grid."""

from fontTools.ttLib import TTFont
from tiles import braille, tiles


def build(base, bold, out, family, vendor, draw_letters):
    style = "Bold" if bold else "Regular"
    source = base / ("DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf")
    with TTFont(source, recalcTimestamp=False) as font:
        names = font["name"]
        if (
            names.getDebugName(2) != ("Bold" if bold else "Book")
            or names.getDebugName(5) != "Version 2.37"
            or names.getDebugName(1) != "DejaVu Sans Mono"
        ):
            raise ValueError("Expected DejaVu Sans Mono 2.37")
        (out / "LICENSE-DejaVu.txt").write_text(names.getDebugName(13))
        ps = family.replace(" ", "") + "-" + style
        copyright_text = (
            names.getDebugName(0)
            + f"\n{family} modifications © 2026 Nibfire contributors"
        )
        names.names = [n for n in names.names if n.nameID in (13, 14)]
        for key, value in {
            0: copyright_text,
            1: family,
            2: style,
            3: f"0.100;{vendor};" + ps,
            4: family + " " + style,
            5: "Version 0.100",
            6: ps,
            10: "Based on DejaVu Sans Mono 2.37",
        }.items():
            names.setName(value, key, 3, 1, 1033)
        font["head"].fontRevision = 0.1
        del font["FFTM"]
        cmap = font.getBestCmap()
        drawings = dict(draw_letters(font, bold))
        drawings.update(tiles(bold))
        drawings.update(braille(bold))
        # Composite hints may reference point numbers in the former outlines.
        changed = {cmap[cp] for cp in drawings if cp in cmap}
        for name in font.getGlyphOrder():
            component = font["glyf"][name]
            if component.isComposite() and changed.intersection(
                component.getComponentNames(font["glyf"])
            ):
                component.removeHinting()
        for cp, glyph in drawings.items():
            name = cmap.get(cp, f"uni{cp:04X}")
            font["glyf"][name] = glyph
            glyph.recalcBounds(font["glyf"])
            font["hmtx"][name] = (1233, glyph.xMin if glyph.numberOfContours else 0)
            for table in font["cmap"].tables:
                if table.isUnicode() and table.format in (4, 12):
                    table.cmap[cp] = name
        font["OS/2"].recalcUnicodeRanges(font)
        target = out / (ps + ".ttf")
        font.save(target)
        print(target, len(cmap))
