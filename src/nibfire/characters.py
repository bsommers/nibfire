"""Stable UFO identifiers for the supported BMP repertoire."""

from fontTools.agl import UV2AGL


def glyph_name(character: str) -> str:
    code = ord(character)
    return UV2AGL.get(code, f"uni{code:04X}")


def repertoire():
    from . import greek, latin, marks
    from .repertoire import ACCENTS

    letters = (
        "".join(map(chr, range(33, 127)))
        + ACCENTS
        + latin.CHARACTERS
        + marks.CHARACTERS
        + greek.CHARACTERS
    )
    return {glyph_name(c): ord(c) for c in letters}


def extend(document, family):
    """Build on the starter alphabet, then add the combining glyphs."""
    from . import greek, latin, marks

    for module in (latin, greek, marks):
        module.extend(document, family)
