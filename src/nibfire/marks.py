"""Editable combining strokes and anchor-driven Latin and Greek composition."""

from unicodedata import normalize

from .characters import glyph_name
from .repertoire import _dot, _path

CHARACTERS = "\u0300\u0301\u0302\u0303\u0308\u0327"
_BOTTOM = "\u0327"


def valid_position(value):
    return (
        isinstance(value, list)
        and len(value) == 2
        and all(type(coord) is int and abs(coord) <= 4096 for coord in value)
    )


def anchor_names(record):
    code = record["unicode"]
    char = chr(code) if code is not None else ""
    if char and char in CHARACTERS:
        side = "bottom" if char == _BOTTOM else "top"
        return {side, "_" + side}
    if char.isalpha() or record["id"] == "E.ss01":
        return {"top", "bottom"}
    return set()


def extend(document, family_id):
    """Both families draw these skeletons at their own recipe weights."""
    shapes = {
        "\u0300": [_path((-66, 717), (55, 591))],
        "\u0301": [_path((-55, 591), (66, 717))],
        "\u0302": [_path((-122, 589), (0, 697), (122, 589))],
        "\u0303": [_path((-144, 615), (-53, 788, 51, 492, 144, 669))],
        "\u0308": [_dot(-92, 599), _dot(92, 599)],
        _BOTTOM: [_path((12, 20), (-24, -65), (112, -84, 61, -185, -70, -162))],
    }
    for character, strokes in shapes.items():
        for i, stroke in enumerate(strokes, 1):
            stroke["id"] = f"mark{i}"
        document["glyphs"].append(
            {
                "id": glyph_name(character),
                "unicode": ord(character),
                "primitives": strokes,
            }
        )


def _compose(font, names):
    """Prefer the reviewed outlines for canonical sequences, longest first."""
    substitutions = {}
    for char, name in names.items():
        parts = normalize("NFD", char)
        if len(parts) < 2 or not all(mark in CHARACTERS for mark in parts[1:]):
            continue
        # Also cover a partially composed sequence such as ϊ + acute.
        for i in range(1, len(parts)):
            sequence = normalize("NFC", parts[:i]) + parts[i:]
            if all(part in names for part in sequence):
                substitutions[tuple(names[part] for part in sequence)] = name
    if substitutions:
        rules = [
            f"    sub {' '.join(parts)} by {substitutions[parts]};"
            for parts in sorted(substitutions, key=lambda p: (-len(p), p))
        ]
        font.features.text += "\nfeature ccmp {\n" + "\n".join(rules) + "\n} ccmp;"


def attach(font):
    """Supply UFO anchors for ufo2ft's mark-to-base and mark-to-mark writers."""
    names = {chr(g.unicode): g.name for g in font if g.unicode is not None}
    if not any(mark in names for mark in CHARACTERS):
        return
    # A script-specific kern lookup can otherwise shadow DFLT mark positioning.
    font.features.text = (
        "languagesystem DFLT dflt;\nlanguagesystem latn dflt;\n"
        "languagesystem grek dflt;\n" + font.features.text
    )
    _compose(font, names)
    # Derive anchors from the final ink, including edits, weights and jitter.
    gap = round(font.info.unitsPerEm * 0.05)
    for glyph in font:
        char = chr(glyph.unicode) if glyph.unicode is not None else None
        is_mark = char is not None and char in CHARACTERS
        if not (is_mark or (char and char.isalpha()) or glyph.name == "E.ss01"):
            continue
        left, bottom, right, top = glyph.getBounds()
        center = round((left + right) / 2)
        if is_mark:
            glyph.move((-center, 0))
            glyph.width = 0
            center = 0
            if char == _BOTTOM:
                # Let the cedilla touch the base as in the precomposed C.
                anchors = {"_bottom": top - 16, "bottom": bottom - gap}
            else:
                anchors = {"_top": bottom, "top": top + gap}
        else:
            anchors = {"bottom": bottom, "top": top + gap}
        for name, y in anchors.items():
            glyph.appendAnchor({"name": name, "x": center, "y": round(y)})
