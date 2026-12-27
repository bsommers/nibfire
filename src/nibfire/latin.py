"""Additional Latin letters and Spanish punctuation for extended starters."""

from copy import deepcopy

from .characters import glyph_name
from .drawing import _bar, _diagonal, _stem
from .repertoire import _dot, _path, _ring

CHARACTERS = "ßẞÆæŒœÃÕãõŸÿ¡¿"


def _joined_letters(round_sans):
    """Share the stem of the majuscule E and the eye of the minuscule e."""
    bridge = 192 if round_sans else 233
    waist = 314 if round_sans else 342
    rx = 240 if round_sans else 204
    x = 2 * rx - 37
    y = 250 if round_sans else 245

    def e_arms(at):
        return [
            _stem("spine", at),
            _bar("crown", at, at + 345, 673),
            _bar("tongue", at, at + 295, waist),
            _bar("foot", at, at + 365, 27),
        ]

    def eye():
        return _path(
            (x, y),
            (x + 368, y),
            (x + 368, y + 291, x, y + 291, x, y),
            (x, -7, x + 234, -42, x + 362, 95),
        )

    return {
        "Æ": [
            _diagonal("left", 0, 0, 385, 700),
            _bar("bridge", 385 * bridge // 700, 414, bridge),
            *e_arms(414),
        ],
        "Œ": [
            _path((470, 667), (348, 667), (-76, 667, -76, 33, 348, 33), (470, 33)),
            *e_arms(470),
        ],
        "æ": [
            _path(
                (53, 391),
                (135, 500, x, 523, x, y + 27),
                (x, 7, 40, -50, 40, 148),
                (40, 248, 167, y, x, y),
            ),
            eye(),
        ],
        "œ": [_ring(rx, y, rx, y + 8), eye()],
    }


def _sharp_s(round_sans):
    """Distinguish an ascender loop in ß from the broad, angular ẞ shoulder."""
    arch = 708 if round_sans else 721
    width = 478 if round_sans else 431
    return {
        "ß": [
            _path(
                (45, 0),
                (45, 524),
                (45, arch + 61, 388, arch + 61, 388, 542),
                (388, 441, 250, 424, 250, 354),
                (250, 276, width, 306, width, 166),
                (width, 36, 298, -18, 172, 79),
            )
        ],
        "ẞ": [
            _path(
                (57, 0),
                (57, 462),
                (57, 644, 221, 699, 426, 664),
                (543, 550),
                (337, 369),
                (682, 379, 691, -76, 222, 60),
            )
        ],
    }


def extend(document, family_id):
    """Append independent, editable records to a complete starter alphabet."""
    bases = {
        chr(g["unicode"]): g["primitives"]
        for g in document["glyphs"]
        if g["unicode"] is not None
    }
    geometric = family_id == "rillmark"
    additions = _joined_letters(geometric) | _sharp_s(geometric)
    # Spanish punctuation hangs below the baseline with the dot at x-height.
    additions["¡"] = [_dot(0, 412), _path((0, 286), (0, -200))]
    additions["¿"] = [
        _dot(205, 412),
        _path((386, -63), (344, -222, 11, -241, 11, -46), (11, 134, 205, 93, 205, 284)),
    ]
    # Borrow the accent strokes of ñ, Ñ, ä and Ä, retaining the base's handles.
    for letter, base, model, count, offset in (
        ("ã", "a", "ñ", 1, 0),
        ("õ", "o", "ñ", 1, 0),
        ("Ã", "A", "Ñ", 1, 8),
        ("Õ", "O", "Ñ", 1, 5),
        ("ÿ", "y", "ä", 2, 0),
        ("Ÿ", "Y", "Ä", 2, -14 if geometric else -35),
    ):
        parts = deepcopy(bases[base])
        for i, stroke in enumerate(deepcopy(bases[model][-count:]), 1):
            stroke["id"] = f"accent{i}"
            stroke["start"][0] += offset
            for segment in stroke["segments"]:
                for point in segment:
                    point[0] += offset
            parts.append(stroke)
        additions[letter] = parts
    for char in CHARACTERS:
        parts = additions[char]
        for index, part in enumerate(parts, 1):
            part.setdefault("id", f"part{index}")
        document["glyphs"].append(
            {"id": glyph_name(char), "unicode": ord(char), "primitives": parts}
        )
