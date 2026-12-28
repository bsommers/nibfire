"""Build Keelthorn from editable stave paths. Run in the Nibfire environment."""

from io import BytesIO
from pathlib import Path
from string import ascii_uppercase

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


def trace(coords, weight):
    points = list(zip(coords[::2], coords[1::2], strict=True))
    x, y = points[0]
    if len(points) == 1:
        points = [(x - 53, y), (x, y + 68), (x + 53, y), (x, y - 68)]
    elif len(points) == 2 and x == points[1][0]:
        low, high = sorted((y, points[1][1]))
        r = weight / 2
        points = [
            (x - r, low + 25),
            (x + r, low - 27),
            (x + r, high - 25),
            (x - r, high + 27),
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


def draw(char):
    small = char.islower()
    ink = pathops.Path()
    for line in (LETTERS | SIGNS)[char.upper()]:
        width = (
            73
            if len(line) == 4 and line[0] != line[2] and abs(line[1] - line[3]) < 210
            else 99
        )
        if max(line[1::2]) > 790:
            width = 51
        ink = pathops.op(
            ink, trace(line, width + (8 if small else 0)), pathops.PathOp.UNION
        )
    scale = 0.78 if small else 1
    left, _, right, _ = ink.bounds
    margin = 31 if char.upper() in "TVXY" else 45
    if char in "+=<>":
        margin = round((560 - (right - left)) / 2)
    pen = TTGlyphPen(None)
    ink.transform(scaleX=scale, scaleY=scale, translateX=margin - scale * left).draw(
        pen
    )
    return pen.glyph(), (round((right - left) * scale + 2 * margin), margin)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    glyphs, metrics = {}, {}
    chars = list(LETTERS) + list(SIGNS) + [c.lower() for c in LETTERS if c.isalpha()]
    cmap = {ord(c): glyph_name(c) for c in chars}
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
        glyphs[glyph_name(char)], metrics[glyph_name(char)] = draw(char)
        if char in "+=<>":
            metrics[glyph_name(char)] = (560, metrics[glyph_name(char)][1])
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(cmap)
    fb.setupGlyf(glyphs)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1050, descent=-220)
    license_text = (HERE / "OFL.txt").read_text()
    fb.setupNameTable(
        {
            "familyName": "Keelthorn",
            "styleName": "Regular",
            "psName": "Keelthorn-Regular",
            "fullName": "Keelthorn Regular",
            "version": "Version 0.100",
            "uniqueFontIdentifier": "0.100;NONE;Keelthorn-Regular",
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
    fb.setupHead(created=3029529600, modified=3029529600, fontRevision=0.1)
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
    target = OUT / "Keelthorn-Regular.ttf"
    fb.save(target)
    web = target.with_suffix(".woff2")
    woff2.compress(target, web)
    for file in (target, web):
        data = BytesIO()
        with TTFont(file) as font:
            font.flavor = None
            font.save(data)
        check_binary(data.getvalue(), "Keelthorn", cmap)
    render(target.read_bytes(), ascii_uppercase, 58).save(OUT / "alphabet.png")
    print(len(cmap), "mappings", len(rules), "pairs")


if __name__ == "__main__":
    build()
