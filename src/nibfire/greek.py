"""Modern Greek on the two starter skeletons, including monotonic vowels."""

from copy import deepcopy
from unicodedata import normalize

from .characters import glyph_name
from .drawing import _bar, _stem
from .repertoire import _dot, _path, _ring

_UPPER = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"
_LOWER = "αβγδεζηθικλμνξοπρςστυφχψω"
_VOWELS = "ΆΈΉΊΌΎΏΪΫάέήίόύώϊϋΐΰ"
LETTERS = _UPPER + _LOWER + _VOWELS
CHARACTERS = LETTERS + ";··"


def _capitals(latin, geometric):
    # Matching capitals share proportions, but stay independently editable.
    twins = dict(zip("ΑΒΕΖΗΙΚΜΝΟΡΤΥΧ", "ABEZHIKMNOPTYX", strict=True))
    letters = {key: deepcopy(latin[base]) for key, base in twins.items()}
    left, right = (60, 580) if geometric else (95, 535)
    foot, cap = (40, 660) if geometric else (27, 673)
    letters.update(
        {
            "Γ": [_stem("spine", left), _bar("crown", left, 495, 673)],
            "Δ": [
                *deepcopy(latin["A"][:2]),
                _bar("foot", 25 if geometric else 58, 621 if geometric else 588, 27),
            ],
            "Θ": [*deepcopy(latin["O"]), _bar("cross", 180, 460, 350)],
            "Λ": deepcopy(latin["A"][:2]),
            "Ξ": [
                _bar("crown", 20, 534, 673),
                _bar("belt", 90, 464, 350),
                _bar("foot", 20, 534, 27),
            ],
            "Π": [
                _stem("left", left),
                _stem("right", right),
                _bar("crown", left, right, 673),
            ],
            "Σ": [_path((538, cap), (67, cap), (295, 350), (67, foot), (538, foot))],
            "Φ": [_ring(323, 350, 325 if geometric else 300, 271), _stem("spine", 323)],
            "Ψ": [
                _stem("spine", 320),
                _path((44, 700), (44, 502), (44, 130, 596, 130, 596, 502), (596, 700)),
            ],
            "Ω": [
                _path(
                    (14, foot),
                    (210, foot),
                    (210, 90),
                    (-68, 225, -3, cap, 317, cap),
                    (637, cap, 702, 225, 424, 90),
                    (424, foot),
                    (620, foot),
                )
            ],
        }
    )
    return letters


def _lowercase(latin, geometric):
    height = 500 if geometric else 490
    width = 420 if geometric else 390
    tail = -182
    return {
        "α": [
            *deepcopy(latin["o"]),
            _path(
                (width + 24, height),
                (width - 36, 310),
                (width - 40, 26, width + 12, 28, width + 94, 45),
            ),
        ],
        "β": [
            _path(
                (45, tail),
                (45, 535),
                (45, 758, 396, 757, 396, 548),
                (396, 458, 334, 389, 188, 389),
                (518, 389, 483, 31, 236, 31),
                (145, 31, 78, 68, 45, 120),
            )
        ],
        "γ": [
            _path((10, 460), (165, 502, 180, 167, 242, 38), (242, tail)),
            _path((242, 38), (442, height)),
        ],
        "δ": [
            *deepcopy(latin["o"]),
            _path((323, 451), (91, 622), (38, 686, 144, 730, 348, 665)),
        ],
        "ε": [
            _path(
                (369, 407),
                (232, 529, 45, 454, 45, 352),
                (45, 274, 113, 249, 251, 249),
                (118, 249, 27, 216, 27, 146),
                (27, 21, 248, -22, 397, 91),
            )
        ],
        "ζ": [
            _path(
                (63, 690),
                (367, 690),
                (287, 603, 13, 367, 39, 159),
                (54, -10, 307, 110, 322, -47),
                (330, -124, 287, -159, 209, tail),
            )
        ],
        "η": [
            _path((42, height), (42, 0)),
            _path((42, 275), (42, 530, width, 530, width, 275), (width, tail)),
        ],
        "θ": [_ring(218, 350, 215, 365), _bar("cross", 43, 393, 350)],
        "ι": [_path((45, height), (45, 148), (45, 49, 94, 16, 197, 54))],
        "κ": [
            _path((30, height), (30, 0)),
            _path((402, 474), (30, 166)),
            _path((185, 293), (407, 14)),
        ],
        "λ": [
            _path((33, 692), (124, 737, 155, 640, 203, 525), (433, 10)),
            _path((231, 460), (29, 10)),
        ],
        "μ": [
            _path((43, height), (43, tail)),
            _path((43, 222), (43, -23, width, -23, width, 222)),
            _path((width, height), (width, 0)),
        ],
        "ν": deepcopy(latin["v"]),
        "ξ": [
            _path(
                (110, 714),
                (155, 674, 220, 661, 376, 661),
                (33, 661, -31, 362, 323, 362),
                (-31, 362, -24, 41, 225, 41),
                (385, 41, 440, -133, 247, tail),
            )
        ],
        "ο": deepcopy(latin["o"]),
        "π": [
            _bar("crown", -15, width + 75, height - 34),
            _path((77, height - 34), (77, 0)),
            _path((width - 20, height - 34), (width - 20, 0)),
        ],
        "ρ": [*deepcopy(latin["o"]), _path((42, 251), (42, tail))],
        "ς": [
            _path(
                (402, 405),
                (261, 533, 37, 457, 37, 247),
                (37, -12, 347, 102, 347, -45),
                (347, -125, 281, -159, 185, tail),
            )
        ],
        "σ": [*deepcopy(latin["o"]), _bar("crown", 206, 538, height - 34)],
        "τ": [
            _bar("crown", 0, 389, height - 34),
            _path((171, height - 34), (171, 155), (171, 39, 246, 12, 357, 56)),
        ],
        "υ": [
            _path((32, height), (32, 218), (32, -31, 401, -31, 401, 218), (401, height))
        ],
        "φ": [_ring(264, 246, 261, 258), _path((264, 470), (264, tail))],
        "χ": [_path((15, 476), (433, tail)), _path((433, 476), (15, tail))],
        "ψ": [
            _path((289, height), (289, tail)),
            _path(
                (34, height), (34, 252), (34, -42, 544, -42, 544, 252), (544, height)
            ),
        ],
        "ω": [
            _path(
                (117, 481),
                (-37, 233, 29, 35, 194, 35),
                (311, 35, 347, 119, 347, 257),
                (347, 119, 383, 35, 500, 35),
                (665, 35, 731, 233, 577, 481),
            )
        ],
    }


def _vowel(letter, drawings, geometric):
    base, *marks = normalize("NFD", letter)
    parts = deepcopy(drawings[base])
    if base.isupper() and "\u0301" in marks:
        # Capital tonos sits to the left, tucked into the space above Alpha's leg.
        x = {
            "Α": 45,
            "Ε": -174,
            "Η": -181,
            "Ι": -115 if geometric else -239,
            "Ο": -127,
            "Υ": -213 if geometric else -258,
            "Ω": -121,
        }[base]
        parts.append(_path((x, 539), (x + 57, 692)))
        return parts
    center = {"Ι": 100, "Υ": 300, "ι": 55, "ω": 347}.get(base, 216)
    if "\u0308" in marks:
        y = 814 if base.isupper() else 599
        # Leave a clear channel for the tonos in the two double-marked vowels.
        spread = 222 if len(marks) == 2 else 120
        # At 14 px the 88-unit faceted dots can disappear in a binary proof.
        # Keep full-width strokes above iota and upsilon in all four cuts.
        parts.extend(
            _path((x, y), (x, y + 112)) for x in (center - spread, center + spread)
        )
    if "\u0301" in marks:
        parts.append(_path((center - 26, 596), (center + 44, 747)))
    return parts


def extend(document, family_id):
    """Add all modern monotonic letters and both Greek punctuation equivalents."""
    latin = {
        chr(g["unicode"]): g["primitives"]
        for g in document["glyphs"]
        if g["unicode"] is not None
    }
    geometric = family_id == "rillmark"
    drawings = _capitals(latin, geometric) | _lowercase(latin, geometric)
    for vowel in _VOWELS:
        drawings[vowel] = _vowel(vowel, drawings, geometric)
    drawings[";"] = deepcopy(latin[";"])
    drawings["·"] = [_dot(70, 254)]
    drawings["·"] = [_dot(70, 254)]
    for char in CHARACTERS:
        parts = drawings[char]
        for index, part in enumerate(parts, 1):
            part.setdefault("id", f"part{index}")
        document["glyphs"].append(
            {"unicode": ord(char), "id": glyph_name(char), "primitives": parts}
        )
    pairs = document.setdefault("kerning", {})
    for value, group in (
        (-52, "ΑΥ ΥΑ ΛΥ ΥΛ ΤΑ ΑΤ ΓΑ ΓΛ ΑΓ ΤΛ ΛΤ"),
        (-30, "ΤΟ ΤΩ ΥΟ ΑΟ ΟΑ ΛΟ ΟΛ ΔΥ ΥΔ"),
        (-25, "Τα Το Τε Τω Τη Υα Υο Υω Γα Γο"),
    ):
        pairs.update(dict.fromkeys(group.split(), value))
