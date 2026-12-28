"""Build Keelthorn from editable stave paths. Run in the Nibfire environment."""

from io import BytesIO
from math import hypot
from pathlib import Path
from random import Random
from string import ascii_uppercase
from unicodedata import normalize

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable, woff2
from fontTools.ttLib.tables.ttProgram import Program

from nibfire.characters import glyph_name
from nibfire.engine import check_binary
from nibfire.quality import render

HERE = Path(__file__).resolve().parent
OUT = Path.cwd() / "output/keelthorn"
# Each path is a series of x,y pairs. The baseline is 0, the cap line 700.
# A single segment running up or down is a spear-ended stave.
O = (0, 140, 0, 560, 208, 700, 416, 560, 416, 140, 208, 0, 0, 140)
P = (0, 590, 193, 700, 416, 528, 193, 342, 0, 430)
STAFF = (0, 0, 0, 700)
LETTERS = {
    "A": [(0, 0, 0, 490, 202, 700, 404, 490, 404, 0), (0, 240, 404, 378)],
    "B": [
        STAFF,
        (0, 590, 185, 700, 396, 528, 163, 360, 421, 177, 190, 0, 0, 106),
        (0, 360, 163, 360),
    ],
    "C": [(402, 565, 206, 700, 0, 554, 0, 146, 206, 0, 402, 135)],
    "D": [STAFF, (0, 700, 410, 495, 410, 205, 0, 0)],
    "E": [STAFF, (0, 579, 370, 700), (0, 306, 282, 399), (0, 0, 370, 122)],
    "F": [STAFF, (0, 579, 370, 700), (0, 306, 282, 399)],
    "G": [(402, 565, 206, 700, 0, 554, 0, 146, 206, 0, 410, 140, 410, 337, 229, 278)],
    "H": [STAFF, (410, 0, 410, 700), (0, 255, 410, 445)],
    "I": [STAFF, (-87, 297, 87, 403)],
    "J": [(0, 146, 190, 0, 365, 150, 365, 700), (155, 625, 365, 700)],
    "K": [STAFF, (430, 700, 0, 290), (128, 412, 440, 0)],
    "L": [STAFF, (0, 0, 372, 145)],
    "M": [STAFF, (0, 685, 261, 335, 522, 685), (522, 0, 522, 700)],
    "N": [STAFF, (0, 675, 411, 29), (411, 0, 411, 700)],
    "O": [O],
    "P": [STAFF, P],
    "Q": [O, (215, 212, 457, -70)],
    "R": [STAFF, P, (193, 342, 458, 0)],
    "S": [(410, 570, 210, 700, 0, 529, 407, 171, 196, 0, -4, 130)],
    "T": [(0, 551, 227, 700, 454, 551), (227, 0, 227, 695)],
    "U": [(0, 700, 0, 144, 208, 0, 416, 144, 416, 700)],
    "V": [(0, 700, 219, 0, 438, 700)],
    "W": [(0, 700, 0, 203, 246, 0, 492, 203, 492, 700), (246, 0, 246, 512)],
    "X": [(0, 0, 423, 700), (0, 700, 423, 0)],
    "Y": [(0, 700, 221, 368, 442, 700), (221, 0, 221, 368)],
    "Z": [(0, 570, 406, 700, 0, 0, 406, 130)],
    "Þ": [STAFF, (0, 569, 370, 350, 0, 131)],
    "Ð": [STAFF, (0, 700, 410, 495, 410, 205, 0, 0), (-115, 311, 183, 403)],
    "Æ": [
        (0, 0, 275, 690),
        (275, 0, 275, 700),
        (123, 273, 567, 401),
        (275, 580, 626, 700),
        (275, 0, 626, 122),
    ],
    "Ø": [O, (-17, -40, 433, 740)],
    "0": [O, (0, 160, 416, 540)],
    "1": [(0, 530, 161, 700, 161, 0), (0, 0, 304, 0)],
    "2": [(0, 543, 185, 700, 395, 532, 0, 0, 400, 0)],
    "3": [(0, 561, 194, 700, 395, 518, 146, 350, 395, 180, 194, 0, 0, 136)],
    "4": [(315, 0, 315, 700), (315, 700, 0, 219, 445, 219)],
    "5": [(392, 659, 0, 659, 0, 364, 185, 410, 396, 226, 198, 0, 0, 132)],
    "6": [(360, 700, 0, 407, 0, 144, 193, 0, 393, 162, 206, 361, 0, 238)],
    "7": [(0, 661, 411, 661, 90, 0), (74, 289, 351, 402)],
    "8": [(0, 534, 202, 700, 404, 534, 0, 166, 202, 0, 404, 166, 0, 534)],
    "9": [(33, 0, 393, 293, 393, 556, 200, 700, 0, 538, 187, 339, 393, 462)],
}
# Single points are lozenge-shaped punches.
SIGNS = {
    ".": [(0, 53)],
    ",": [(0, -71, 91, 104)],
    ":": [(0, 53), (0, 405)],
    ";": [(0, -71, 91, 104), (65, 405)],
    "!": [(0, 210, 0, 700), (0, 53)],
    "?": [(0, 550, 171, 700, 344, 545, 171, 351, 171, 215), (171, 53)],
    "'": [(0, 519, 60, 700)],
    '"': [(0, 519, 60, 700), (160, 519, 220, 700)],
    "-": [(0, 305, 267, 394)],
    "–": [(0, 350, 421, 350)],
    "—": [(0, 350, 762, 350)],
    "/": [(0, -60, 336, 760)],
    "(": [(205, 753, 0, 508, 0, 192, 205, -53)],
    ")": [(0, 753, 205, 508, 205, 192, 0, -53)],
    "+": [(0, 350, 375, 350), (187, 165, 187, 535)],
    "=": [(0, 238, 375, 238), (0, 462, 375, 462)],
    "&": [(515, 0, 0, 497, 170, 700, 350, 520, 0, 170, 177, 0, 510, 332)],
    "·": [(0, 350)],
    "…": [(0, 53), (189, 53), (378, 53)],
}
SIGNS.update(
    {
        "#": [
            (90, 0, 192, 700),
            (309, 0, 411, 700),
            (0, 223, 484, 223),
            (24, 477, 508, 477),
        ],
        "$": [*LETTERS["S"], (204, -95, 204, 788)],
        "%": [
            (0, 0, 525, 700),
            (0, 558, 98, 676, 196, 558, 98, 440, 0, 558),
            (329, 142, 427, 260, 525, 142, 427, 24, 329, 142),
        ],
        "*": [(168, 361, 168, 725), (0, 438, 336, 648), (0, 648, 336, 438)],
        "<": [(382, 542, 0, 350, 382, 158)],
        ">": [(0, 542, 382, 350, 0, 158)],
        "@": [
            (
                550,
                0,
                226,
                0,
                0,
                158,
                0,
                562,
                302,
                700,
                619,
                562,
                619,
                165,
                442,
                247,
                442,
                478,
                198,
                410,
                198,
                222,
                442,
                247,
            )
        ],
        "[": [(193, 732, 0, 732, 0, -32, 193, -32)],
        "]": [(0, 732, 193, 732, 193, -32, 0, -32)],
        "\\": [(0, 760, 336, -60)],
        "^": [(0, 421, 181, 697, 362, 421)],
        "_": [(0, -94, 466, -94)],
        "`": [(0, 706, 95, 535)],
        "|": [(0, -79, 0, 779)],
        "{": [(268, 756, 108, 651, 108, 436, 0, 350, 108, 264, 108, 49, 268, -56)],
        "}": [(0, 756, 160, 651, 160, 436, 268, 350, 160, 264, 160, 49, 0, -56)],
        "~": [(0, 288, 132, 403, 283, 288, 415, 403)],
    }
)
for ch, base in {"Ä": "A", "Ö": "O", "Ü": "U"}.items():
    LETTERS[ch] = LETTERS[base] + [(99, 865), (309, 865)]
LETTERS["Å"] = LETTERS["A"] + [(202, 839, 111, 919, 202, 999, 293, 919, 202, 839)]
for ch, base in zip("ÁÉÍÓÚÝ", "AEIOUY", strict=True):
    center = 0 if base == "I" else 202
    LETTERS[ch] = LETTERS[base] + [(center - 79, 804, center + 93, 957)]
for ch in "‘’":
    SIGNS[ch] = SIGNS["'"]
for ch in "“”":
    SIGNS[ch] = SIGNS['"']


# stem, cross-stroke, skeleton width, margin, OS/2 weight
CUTS = {
    "Regular": (99, 73, 1.0, 45, 400),
    "Iron": (166, 116, 1.18, 35, 800),
    "Elder": (66, 59, 0.86, 58, 300),
    "Storm": (122, 86, 1.04, 43, 600),
}

# Iron's squared shoulders leave more room for the counters at heavy weight.
IRON_O = (0, 96, 0, 604, 121, 700, 321, 700, 442, 604, 442, 96, 321, 0, 121, 0, 0, 96)
IRON_P = (0, 669, 310, 669, 427, 568, 427, 426, 312, 317, 0, 317)
IRON = {
    "A": [(0, 0, 0, 537, 147, 692, 294, 692, 441, 537, 441, 0), (0, 246, 441, 312)],
    "B": [
        STAFF,
        (
            0,
            665,
            302,
            665,
            416,
            560,
            416,
            453,
            297,
            348,
            434,
            243,
            434,
            136,
            308,
            35,
            0,
            35,
        ),
        (0, 348, 297, 348),
    ],
    "C": [
        (
            441,
            525,
            441,
            604,
            321,
            700,
            121,
            700,
            0,
            604,
            0,
            96,
            121,
            0,
            321,
            0,
            441,
            96,
            441,
            175,
        )
    ],
    "D": [STAFF, (0, 666, 252, 666, 430, 498, 430, 202, 252, 34, 0, 34)],
    "E": [STAFF, (0, 622, 420, 675), (0, 316, 321, 358), (0, 25, 420, 78)],
    "F": [STAFF, (0, 622, 420, 675), (0, 316, 321, 358)],
    "G": [
        (
            435,
            564,
            318,
            700,
            121,
            700,
            0,
            604,
            0,
            96,
            121,
            0,
            321,
            0,
            441,
            96,
            441,
            314,
            209,
            314,
        )
    ],
    "H": [STAFF, (455, 0, 455, 700), (0, 291, 455, 409)],
    "I": [STAFF, (-138, 666, 138, 666), (-138, 34, 138, 34)],
    "K": [STAFF, (458, 700, 0, 282), (150, 417, 460, 0)],
    "M": [STAFF, (0, 662, 266, 387, 532, 662), (532, 0, 532, 700)],
    "O": [IRON_O],
    "P": [STAFF, IRON_P],
    "Q": [IRON_O, (246, 227, 481, -63)],
    "R": [STAFF, IRON_P, (212, 317, 458, 0)],
    "S": [
        (
            431,
            534,
            293,
            683,
            107,
            683,
            0,
            560,
            0,
            496,
            424,
            214,
            424,
            140,
            313,
            17,
            131,
            17,
            -7,
            166,
        )
    ],
    "T": [(0, 539, 0, 645, 493, 645, 493, 539), (247, 0, 247, 645)],
    "U": [(0, 700, 0, 96, 121, 0, 321, 0, 442, 96, 442, 700)],
    "V": [(0, 700, 0, 393, 220, 37, 440, 393, 440, 700)],
    "Y": [(0, 700, 0, 526, 225, 316, 450, 526, 450, 700), (225, 0, 225, 316)],
    "Ø": [IRON_O, (-10, -30, 452, 730)],
    "0": [IRON_O, (0, 121, 442, 579)],
}
ELDER = {
    "A": [(0, 0, 205, 706, 410, 0), (78, 266, 332, 266)],
    "C": [(406, 700, 0, 350, 406, 0)],
    "D": [STAFF, (0, 700, 430, 350, 0, 0)],
    "H": [STAFF, (410, 0, 410, 700), (0, 506, 410, 194)],
    "I": [STAFF],
    "M": [STAFF, (0, 700, 466, 224), (466, 700, 0, 224), (466, 0, 466, 700)],
    "O": [(0, 350, 236, 700, 472, 350, 236, 0, 0, 350)],
    "S": [(387, 700, 0, 399, 387, 301, 0, 0)],
    "U": [(0, 700, 0, 0, 404, 210, 404, 700)],
}


def skeleton(char, cut):
    base = normalize("NFD", char)[0]
    variants = {"Iron": IRON, "Elder": ELDER}.get(cut, {})
    if base in variants:
        return variants[base] + LETTERS[char][len(LETTERS[base]) :]
    return LETTERS[char] if char in LETTERS else SIGNS[char]


def trace(coords, weight, cut, stretch):
    points = list(zip(coords[::2], coords[1::2], strict=True))
    points = [(x * stretch, y) for x, y in points]
    x, y = points[0]
    if len(points) == 1:
        radius = {"Iron": 65, "Elder": 41}.get(cut, 53)
        points = [(x - radius, y), (x, y + 68), (x + radius, y), (x, y - 68)]
    elif len(points) == 2 and x == points[1][0]:
        low, high = sorted((y, points[1][1]))
        r = weight / 2
        points = [
            (x - r, low + 25),
            (x + r, low - 27),
            (x + r, high - 25),
            (x - r, high + 27),
        ]
        if cut == "Iron":
            # Flared hammer ends with a small clipped corner.
            points = [
                (x - r, low + 86),
                (x - r - 19, low + 14),
                (x - r + 7, low - 17),
                (x + r + 19, low - 17),
                (x + r, low + 86),
                (x + r, high - 86),
                (x + r + 19, high - 14),
                (x + r - 7, high + 17),
                (x - r - 19, high + 17),
                (x - r, high - 86),
            ]
    else:
        path = pathops.Path()
        path.moveTo(x, y)
        for pt in points[1:]:
            path.lineTo(*pt)
        if points[0] == points[-1]:
            path.close()
        path.stroke(weight, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2)
        return pathops.simplify(path)
    path = pathops.Path()
    path.moveTo(*points[0])
    for pt in points[1:]:
        path.lineTo(*pt)
    path.close()
    return path


def weather(ink, char):
    """Incise short triangular chips along the longer edges of Storm."""
    rng = Random(ord(char))
    for contour in list(ink.contours):
        pts = list(contour.points)
        for (x, y), (u, v) in zip(pts, pts[1:] + pts[:1], strict=True):
            dx, dy = u - x, v - y
            length = hypot(dx, dy)
            if length < 165 or rng.random() < 0.24:
                continue
            dx, dy = dx / length, dy / length
            t = rng.uniform(0.28, 0.72) * length
            a, b = x + t * dx, y + t * dy
            chip = pathops.Path()
            chip.moveTo(a - 17 * dx, b - 17 * dy)
            chip.lineTo(a + 31 * dx - 34 * dy, b + 31 * dy + 34 * dx)
            chip.lineTo(a + 12 * dx, b + 12 * dy)
            chip.lineTo(a + 31 * dx + 34 * dy, b + 31 * dy - 34 * dx)
            chip.close()
            ink = pathops.op(ink, chip, pathops.PathOp.DIFFERENCE)
    return ink


class GridPen(TTGlyphPen):
    """Merge vertices that fall on the same TrueType grid point."""

    def moveTo(self, pt):
        super().moveTo(tuple(map(round, pt)))

    def lineTo(self, pt):
        point = tuple(map(round, pt))
        if point != self.points[-1]:
            super().lineTo(point)


def draw(char, cut, runic, ornaments):
    stem, bar, stretch, bearing, _ = CUTS[cut]
    pen = GridPen(None)
    if char in ornaments.ORNAMENTS:
        ink, advance = ornaments.draw(char, cut)
        ink.draw(pen)
        return pen.glyph(), (advance, round(ink.bounds[0]))
    small = char.islower()
    rune = char in runic
    ink = pathops.Path()
    paths = runic[char] if rune else skeleton(char.upper(), cut)
    if rune:
        stem = min(stem, 117)
        bar = stem
    if char in SIGNS:
        stem = min(stem, 109)
        bar = min(bar, 83)
        stretch = 1
    for line in paths:
        width = (
            bar
            if len(line) == 4 and line[0] != line[2] and abs(line[1] - line[3]) < 210
            else stem
        )
        if max(line[1::2]) > 790 and not rune:
            width = 51
        elif small:
            width += 8 if cut != "Iron" else 0
        if char.upper() in "0689ÆØ" and cut == "Iron":
            width = min(width, 126)
        ink = pathops.op(ink, trace(line, width, cut, stretch), pathops.PathOp.UNION)
    if cut == "Storm":
        ink = weather(ink, char)
    scale = 0.78 if small else 1
    left, _, right, _ = ink.bounds
    margin = bearing - 14 if char.upper() in "TVXY" else bearing
    advance = round((right - left) * scale + 2 * margin)
    if char in "+=<>":
        margin = round((560 - (right - left)) / 2)
        advance = 560
    ink.transform(scaleX=scale, scaleY=scale, translateX=margin - scale * left).draw(
        pen
    )
    return pen.glyph(), (advance, margin)


def build(cut):
    import ornaments
    from runes import RUNES

    OUT.mkdir(parents=True, exist_ok=True)
    glyphs, metrics = {}, {}
    chars = (
        list(LETTERS)
        + list(SIGNS)
        + [c.lower() for c in LETTERS if c.isalpha()]
        + list(RUNES)
        + list(ornaments.ORNAMENTS)
    )
    cmap = {ord(c): glyph_name(c) for c in chars}
    assert len(cmap) == len(chars) == len(set(cmap.values()))
    family = "Keelthorn" if cut == "Regular" else "Keelthorn " + cut
    ps = "Keelthorn-" + cut
    missing = TTGlyphPen(None)
    for points in [
        [(50, 0), (50, 700), (480, 700), (480, 0)],
        [(120, 70), (410, 70), (410, 630), (120, 630)],
    ]:
        missing.moveTo(points[0])
        for pt in points[1:]:
            missing.lineTo(pt)
        missing.closePath()
    glyphs[".notdef"], metrics[".notdef"] = missing.glyph(), (530, 50)
    for char, name in [(" ", "space"), ("\u00a0", "uni00A0")]:
        cmap[ord(char)] = name
        glyphs[name] = TTGlyphPen(None).glyph()
        metrics[name] = (280, 0)
    for char in chars:
        glyphs[glyph_name(char)], metrics[glyph_name(char)] = draw(
            char, cut, RUNES, ornaments
        )
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1050, descent=-220)
    license_text = (HERE / "OFL.txt").read_text()
    fb.setupNameTable(
        {
            "familyName": family,
            "typographicFamily": "Keelthorn",
            "typographicSubfamily": cut,
            "styleName": "Regular",
            "psName": ps,
            "fullName": "Keelthorn " + cut,
            "version": "Version 0.200",
            "uniqueFontIdentifier": "0.200;NONE;" + ps,
            "copyright": license_text.splitlines()[0],
            "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
            "licenseInfoURL": "https://openfontlicense.org",
        },
        mac=False,
    )
    fb.setupOS2(
        version=4,
        sTypoAscender=1050,
        sTypoDescender=-220,
        sTypoLineGap=0,
        usWinAscent=1050,
        usWinDescent=220,
        sCapHeight=700,
        sxHeight=546,
        fsSelection=192,
        usWeightClass=CUTS[cut][-1],
        fsType=0,
    )
    fb.font["OS/2"].recalcCodePageRanges(fb.font)
    fb.setupPost()
    prep = newTable("prep")
    prep.program = Program()
    prep.program.fromAssembly(
        ["PUSHW[ ] 511", "SCANCTRL[ ]", "PUSHB[ ] 4", "SCANTYPE[ ]"]
    )
    fb.font["prep"] = prep
    fb.font["maxp"].maxStackElements = 1
    fb.setupHead(created=3029529600, modified=3029529600, fontRevision=0.2)
    fb.font.recalcTimestamp = False
    pairs = "AV VA AT TA AY YA AW WA LT LV LY RT RV KO TO VO YO TY PA FA"
    rules = []
    for pair in pairs.split():
        a, b = pair
        for left, right, amount in [
            (a, b, -26),
            (a, b.lower(), -30),
            (a.lower(), b.lower(), -18),
        ]:
            rules.append(f"pos {left} {right} {amount};")
    addOpenTypeFeaturesFromString(
        fb.font, "feature kern { " + " ".join(rules) + " } kern;"
    )
    target = OUT / (ps + ".ttf")
    fb.save(target)
    web = target.with_suffix(".woff2")
    woff2.compress(target, web)
    for file in (target, web):
        data = BytesIO()
        with TTFont(file) as font:
            font.flavor = None
            font.save(data)
        check_binary(data.getvalue(), family, cmap)
    render(target.read_bytes(), ascii_uppercase, 58).save(OUT / (ps + "-alphabet.png"))
    print(len(cmap), "mappings", len(rules), "pairs")


if __name__ == "__main__":
    for cut in CUTS:
        build(cut)
