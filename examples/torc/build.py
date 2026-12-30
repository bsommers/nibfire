"""Draw Torc Mono on the DejaVu Sans Mono 2.37 grid."""

import argparse
from pathlib import Path

import pathops
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from tiles import braille, tiles

BASE = Path("/usr/share/fonts/truetype/dejavu")
OUT = Path("output/torc")
# Open strokes on a baseline-up grid. The bowl narrows at the upper right.
BOWL = "M945 858 Q800 1035 590 1035 Q230 1035 230 540 Q230 75 570 75 Q810 75 945 314"
ROUND = "M617 1040 Q1000 1020 1000 560 Q1000 100 617 75 Q234 100 234 560 Q234 1020 617 1040 Z"
STROKES = {
    "D": "M272 0 V1360 Q1010 1360 1010 760 Q1010 135 272 135",
    "C": "M1050 1200 Q900 1400 678 1400 Q224 1400 224 748 Q224 95 668 95 Q890 95 1050 323",
    "M": "M161 0 V1380 Q480 1380 617 625 Q740 1380 1072 1380 V0",
    "N": "M210 0 V1380 Q575 1350 1010 105 V1490",
    "R": "M235 0 V1375 Q994 1440 994 1050 Q994 675 235 644 M575 680 Q780 150 1120 90",
    "y": "M235 1115 V535 Q235 60 530 60 Q940 60 940 565 M940 1120 V180 Q940 -470 245 -290",
    "a": BOWL + " M945 1100 V220 Q945 90 1120 90",
    "d": BOWL + " M945 0 V900 Q945 1270 450 1460",
    "g": BOWL + " M945 1100 V95 Q945 -510 248 -275",
    "q": BOWL + " M945 1100 V-420",
    "o": ROUND,
    "c": "M1030 864 Q870 1040 650 1040 Q235 1040 235 560 Q235 75 650 75 Q890 75 1050 270",
    "e": "M1030 260 Q870 75 625 75 Q235 75 235 550 Q235 1040 635 1040 Q995 1040 995 670 L235 535",
    "t": "M535 1410 V370 Q535 -90 1050 160 M110 965 L1010 1040",
    "f": "M505 0 V1080 Q505 1600 1080 1420 M120 875 L985 960",
    "l": "M245 1440 H585 V360 Q585 15 1040 120",
    "i": "M210 990 H615 V250 Q615 95 1050 95",
    "j": "M250 990 H815 V50 Q815 -425 170 -290",
    "A": "M155 20 L563 1380 H690 L1078 20 M275 456 L960 600",
    "E": "M1080 1370 H670 Q220 1370 220 750 Q220 115 670 115 H1080 M220 710 L953 818",
    "T": "M95 1370 H1138 M616 1370 V0",
    "U": "M215 1490 V600 Q215 90 616 90 Q1018 90 1018 600 V1490",
    "O": "M616 1410 Q1020 1370 1020 745 Q1020 120 616 80 Q212 120 212 745 Q212 1370 616 1410 Z",
}
# Broad nib entry strokes and pointed finials.
DETAILS = {
    "D": "M35 1460 L476 1420 L255 1160 Z",
    "R": "M25 1470 L477 1440 L243 1180 Z",
    "C": "M795 1340 L1140 1480 L1050 1000 Z",
    "N": "M28 1490 H255 V1190 Z M764 1490 H1102 V1150 Z",
    "y": "M34 1115 H333 V815 Z",
    "a": "M730 990 L1050 1175 V785 Z",
    "g": "M740 980 L1060 1170 V800 Z M160 -120 L475 -230 L285 -423 Z",
    "q": "M740 980 L1060 1170 V800 Z",
    "c": "M770 1000 L1130 1040 L1010 660 Z",
    "f": "M815 1480 L1160 1560 L1030 1220 Z",
    "t": "M305 1320 L630 1500 V1160 Z",
    "l": "M155 1556 H650 V1180 Z",
    "E": "M835 1450 L1150 1510 L1050 1160 Z M835 55 L1150 0 L1050 325 Z",
    "T": "M40 1500 L380 1430 L100 1100 Z M1193 1500 L853 1430 L1133 1100 Z M616 240 L855 0 H377 Z",
    "U": "M30 1490 H320 V1180 Z M820 1490 H1120 V1180 Z",
}


def draw(font, char, bold):
    width = 258 if bold else 184
    shape = pathops.Path()
    if char in STROKES:
        parse_path(STROKES[char], shape.getPen())
        shape.stroke(width, pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        shape.convertConicsToQuads(1)
    else:
        font.getGlyphSet()[char].draw(shape.getPen())
    detail = DETAILS.get(char, "")
    if char in "ij":
        x = 615 if char == "i" else 815
        r = 192 if bold else 160
        detail = f"M{x} {1430 + r} l{r} -{r} l-{r} -{r} l-{r} {r} Z"
    if char in "nhmbpkrFHL":
        top = 1556 if char in "hbk" else 1493 if char.isupper() else 1120
        left = min(x for x, y in font["glyf"][char].coordinates if y == top)
        detail = f"M{max(28, left - 190)} {top} H{left + width} V{top - 320} Z"
    if detail:
        extra = pathops.Path()
        parse_path(detail, extra.getPen())
        shape = pathops.op(shape, extra, pathops.PathOp.UNION)
    shape.simplify(clockwise=True)
    pen = TTGlyphPen(None)
    shape.draw(pen)
    return pen.glyph()


def build(base, bold):
    style = "Bold" if bold else "Regular"
    source = base / ("DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf")
    with TTFont(source, recalcTimestamp=False) as font:
        names = font["name"]
        if (
            names.getDebugName(5) != "Version 2.37"
            or names.getDebugName(1) != "DejaVu Sans Mono"
        ):
            raise ValueError("Expected DejaVu Sans Mono 2.37")
        (OUT / "LICENSE-DejaVu.txt").write_text(names.getDebugName(13))
        family = "Torc Mono"
        ps = "TorcMono-" + style
        copyright_text = (
            names.getDebugName(0)
            + "\nTorc Mono modifications © 2026 Nibfire contributors"
        )
        names.names = [n for n in names.names if n.nameID in (13, 14)]
        for key, value in {
            0: copyright_text,
            1: family,
            2: style,
            3: "0.100;TORC;" + ps,
            4: family + " " + style,
            5: "Version 0.100",
            6: ps,
            10: "Based on DejaVu Sans Mono 2.37",
        }.items():
            names.setName(value, key, 3, 1, 1033)
        font["head"].fontRevision = 0.1
        del font["FFTM"]
        cmap = font.getBestCmap()
        drawings = {ord(c): draw(font, c, bold) for c in [*STROKES, *"nhmbpkrFHL"]}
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
        target = OUT / (ps + ".ttf")
        font.save(target)
        print(target, len(cmap))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=BASE)
    OUT.mkdir(parents=True, exist_ok=True)
    base = parser.parse_args().base
    for bold in (False, True):
        build(base, bold)
