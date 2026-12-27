"""Rillmark, a geometric sans built from circles and low, level bridges.

The alphabet and figures use a common skeleton for both cuts. Marks and
punctuation use Nibfire's shared construction on the same 1000-unit grid.
"""

from fontTools.agl import UV2AGL

from .drawing import _bar, _diagonal, _stem
from .repertoire import _accented, _path, _punctuation, _ring


def recipe(style: str):
    if style not in ("text", "display"):
        raise ValueError("Expected text or display")
    display = style == "display"
    bearing = 40 if display else 56
    return {
        "schema": 1,
        "family": "Rillmark Display" if display else "Rillmark",
        "style": "Regular",
        "metrics": {
            "cap_height": 700,
            "x_height": 500,
            "ascender": 1000,
            "descender": -260,
            "line_gap": 0,
        },
        "stroke": {
            "stem_width": 116 if display else 76,
            "bar_width": 106 if display else 68,
        },
        "terminals": {"serif_width": 0, "serif_height": 0, "bevel": 0},
        "carve": {"baseline_jitter": 0, "edge_roughness": 0, "seed": 0},
        "spacing": {"left_sb": bearing, "right_sb": bearing, "tracking": 0},
    }


def _open_bowl():
    return _path(
        (572, 535),
        (515, 615, 428, 670, 312, 670),
        (134, 670, -8, 528, -8, 350),
        (-8, 172, 134, 30, 312, 30),
        (428, 30, 515, 85, 572, 165),
    )


def _capitals():
    def spine():
        return _stem("spine", 70)

    def bowl():
        return _path(
            (70, 0),
            (70, 660),
            (308, 660),
            (552, 660, 552, 294, 308, 294),
            (70, 294),
        )

    def circle():
        return _ring(320, 350, 360, 360)

    def crown():
        return _bar("crown", 70, 484, 673)

    def tongue():
        return _bar("tongue", 70, 410, 324)

    def leg():
        return _diagonal("leg", 270, 294, 510, 0)

    return {
        "A": [
            _diagonal("left", 26, 0, 323, 700),
            _diagonal("right", 323, 700, 620, 0),
            _bar("bridge", 112, 534, 192),
        ],
        "B": [
            _path(
                (70, 354),
                (70, 660),
                (294, 660),
                (498, 660, 498, 354, 294, 354),
                (70, 354),
            ),
            _path(
                (70, 354), (294, 354), (550, 354, 550, 40, 322, 40), (70, 40), (70, 354)
            ),
        ],
        "C": [_open_bowl()],
        "D": [
            _path(
                (70, 660), (250, 660), (663, 660, 663, 40, 250, 40), (70, 40), (70, 660)
            ),
        ],
        "E": [spine(), crown(), tongue(), _bar("foot", 70, 484, 27)],
        "F": [spine(), crown(), tongue()],
        "G": [
            _path(
                (560, 551),
                (505, 623, 418, 670, 312, 670),
                (134, 670, -8, 528, -8, 350),
                (-8, 172, 134, 30, 312, 30),
                (488, 30, 610, 159, 610, 317),
                (324, 317),
            )
        ],
        "H": [_stem("left", 60), _stem("right", 560), _bar("bridge", 60, 560, 318)],
        "I": [_stem("spine", 100)],
        "J": [_path((35, 188), (35, -26, 355, -26, 355, 188), (355, 700))],
        "K": [
            spine(),
            _path((531, 679), (70, 242)),
            _diagonal("leg", 228, 392, 536, 0),
        ],
        "L": [spine(), _bar("foot", 70, 459, 27)],
        "M": [
            _stem("left", 55),
            _stem("right", 735),
            _diagonal("fall", 55, 700, 395, 95),
            _diagonal("rise", 395, 95, 735, 700),
        ],
        "N": [
            _stem("left", 55),
            _stem("right", 575),
            _diagonal("bridge", 55, 700, 575, 0),
        ],
        "O": [circle()],
        "P": [bowl()],
        "Q": [circle(), _path((397, 249), (657, -11))],
        "R": [bowl(), leg()],
        "S": [
            _path(
                (459, 539),
                (425, 620, 349, 670, 252, 670),
                (128, 670, 52, 603, 52, 517),
                (52, 289, 479, 417, 479, 184),
                (479, 94, 390, 30, 258, 30),
                (145, 30, 57, 78, 19, 166),
            )
        ],
        "T": [_stem("spine", 300), _bar("crown", 15, 585, 673)],
        "U": [_path((60, 700), (60, 269), (60, -51, 540, -51, 540, 269), (540, 700))],
        "V": [_diagonal("left", 22, 700, 317, 0), _diagonal("right", 317, 0, 612, 700)],
        "W": [
            _diagonal("left", 25, 700, 236, 0),
            _diagonal("rise", 236, 0, 447, 584),
            _diagonal("fall", 447, 584, 658, 0),
            _diagonal("right", 658, 0, 869, 700),
        ],
        "X": [_diagonal("fall", 29, 700, 559, 0), _diagonal("rise", 29, 0, 559, 700)],
        "Y": [
            _diagonal("left", 31, 700, 309, 302),
            _diagonal("right", 309, 302, 587, 700),
            _path((309, 302), (309, 0)),
        ],
        "Z": [_path((23, 660), (498, 660), (29, 40), (509, 40))],
    }


def _lowercase():
    def circle():
        return _ring(216, 250, 258, 258)

    def arch(x):
        return _path((x, 278), (x, 534, x + 384, 534, x + 384, 278), (x + 384, 0))

    def dot(x):
        return _bar("dot", x - 47, x + 47, 650)

    return {
        "a": [circle(), _path((432, 500), (432, 0))],
        "b": [circle(), _path((0, 724), (0, 0))],
        "c": [
            _path(
                (392, 382),
                (350, 437, 290, 468, 216, 468),
                (-75, 468, -75, 32, 216, 32),
                (290, 32, 350, 63, 392, 118),
            )
        ],
        "d": [circle(), _path((432, 724), (432, 0))],
        "e": [
            _path(
                (-2, 251),
                (434, 251),
                (434, 371, 336, 468, 216, 468),
                (-75, 468, -75, 32, 216, 32),
                (299, 32, 360, 72, 398, 119),
            )
        ],
        "f": [
            _path((105, 0), (105, 546), (105, 657, 188, 705, 295, 685)),
            _bar("cross", -13, 288, 436),
        ],
        "g": [circle(), _path((432, 500), (432, 46), (432, -207, 156, -248, 31, -105))],
        "h": [_path((0, 724), (0, 0)), arch(0)],
        "i": [_path((40, 500), (40, 0)), dot(40)],
        "j": [_path((170, 500), (170, -18), (170, -120, 118, -170, 0, -170)), dot(170)],
        "k": [
            _path((0, 724), (0, 0)),
            _path((384, 482), (0, 146)),
            _diagonal("leg", 141, 270, 389, 0),
        ],
        "l": [_path((40, 724), (40, 155), (40, 74, 83, 40, 171, 40))],
        "m": [_path((0, 500), (0, 0)), arch(0), arch(384)],
        "n": [_path((0, 500), (0, 0)), arch(0)],
        "o": [circle()],
        "p": [circle(), _path((0, 500), (0, -198))],
        "q": [circle(), _path((432, 500), (432, -198))],
        "r": [_path((0, 500), (0, 0)), _path((0, 242), (0, 389, 83, 466, 236, 466))],
        "s": [
            _path(
                (340, 380),
                (264, 511, 26, 482, 26, 367),
                (26, 222, 344, 292, 344, 145),
                (344, 9, 88, -12, 14, 127),
            )
        ],
        "t": [
            _path((102, 650), (102, 173), (102, 61, 151, 40, 270, 40)),
            _bar("cross", -12, 266, 436),
        ],
        "u": [
            _path((24, 500), (24, 222), (24, -34, 408, -34, 408, 222)),
            _path((408, 500), (408, 0)),
        ],
        "v": [_diagonal("left", 0, 500, 213, 0), _diagonal("right", 213, 0, 426, 500)],
        "w": [
            _diagonal("left", 0, 500, 154, 0),
            _diagonal("rise", 154, 0, 308, 407),
            _diagonal("fall", 308, 407, 462, 0),
            _diagonal("right", 462, 0, 616, 500),
        ],
        "x": [_diagonal("fall", 0, 500, 399, 0), _diagonal("rise", 0, 0, 399, 500)],
        "y": [
            _diagonal("left", 0, 500, 215, 0),
            _diagonal("right", 430, 500, 130, -198),
        ],
        "z": [_path((10, 462), (381, 462), (15, 38), (395, 38))],
    }


def _digits():
    return {
        "0": [_ring(260, 350, 254, 360), _path((116, 125), (404, 575))],
        "1": [_path((24, 529), (224, 652), (224, 0))],
        "2": [
            _path(
                (39, 474),
                (39, 738, 435, 734, 435, 485),
                (435, 389, 368, 345, 303, 280),
                (63, 40),
                (471, 40),
            )
        ],
        "3": [
            _path(
                (38, 660),
                (403, 660),
                (196, 392),
                (518, 424, 525, 32, 235, 32),
                (129, 32, 50, 88, 22, 170),
            )
        ],
        "4": [_path((373, 0), (373, 648), (37, 211), (505, 211))],
        "5": [
            _path(
                (418, 660),
                (83, 660),
                (83, 377),
                (228, 481, 437, 423, 437, 222),
                (437, 18, 144, -43, 31, 143),
            )
        ],
        "6": [_ring(224, 216, 224, 224), _path((81, 314), (315, 690))],
        "7": [_path((8, 660), (431, 660), (138, 16))],
        "8": [_ring(224, 525, 185, 185), _ring(224, 212, 220, 220)],
        "9": [_ring(224, 484, 224, 224), _path((367, 386), (133, 10))],
    }


def drawings(extended: bool):
    letters = _capitals()
    if extended:
        letters.update(_lowercase() | _digits() | _punctuation())
        _accented(letters)
    else:
        letters = {char: letters[char] for char in "HOENARTS"}
    records = []
    for char, parts in sorted(letters.items()):
        for index, part in enumerate(parts, 1):
            part.setdefault("id", f"part{index}")
        records.append(
            {"id": UV2AGL[ord(char)], "unicode": ord(char), "primitives": parts}
        )
    if extended:
        back = _open_bowl()
        back["id"] = "back"
        records.append(
            {
                "id": "E.ss01",
                "unicode": None,
                "primitives": [back, _bar("tongue", -8, 448, 324)],
            }
        )

    pairs = {}
    for value, group in (
        (-70, "AV VA AY YA"),
        (-54, "AT TA AW WA LT LV LY To Ta Te Yo Ya Ye"),
        (-42, "FA PA LW TY V. V, T. T, Y. Y,"),
        (-32, "Va Vo Ve Wa Wo We Tu Tr Tv Ty"),
        (-24, "AC AO AG CA OA DA KO LO OT TO OY YO VO"),
        (-16, "Fo Fe Po Pa RA RT RY"),
    ):
        for pair in group.split():
            if all(c in letters for c in pair):
                pairs[pair] = value
    return {"schema": 1, "upm": 1000, "glyphs": records, "kerning": pairs}
