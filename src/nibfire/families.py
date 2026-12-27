"""Trusted starter factories. Every call yields fresh editable project data."""

from collections.abc import Callable
from dataclasses import dataclass

from . import rillmark
from .drawing import starter
from .repertoire import expand

DEFAULT = "mythic-uncial"


@dataclass(frozen=True)
class Family:
    name: str
    drawings: Callable[[bool], dict]
    recipe: Callable[[str], dict]


def mythic_recipe(style):
    display = style == "display"
    return {
        "schema": 1,
        "family": "Mythic Uncial Display" if display else "Mythic Uncial",
        "style": "Regular",
        "metrics": {
            "cap_height": 700,
            "x_height": 510 if display else 490,
            "ascender": 990 if display else 980,
            "descender": -250,
            "line_gap": 0,
        },
        "stroke": {
            "stem_width": 118 if display else 68,
            "bar_width": 72 if display else 54,
        },
        "terminals": {
            "serif_width": 64 if display else 24,
            "serif_height": 46 if display else 18,
            "bevel": 12 if display else 0,
        },
        "carve": {
            "baseline_jitter": 9 if display else 0,
            "edge_roughness": 2.5 if display else 0,
            "seed": 42,
        },
        "spacing": {
            "left_sb": 72 if display else 55,
            "right_sb": 72 if display else 55,
            "tracking": 28 if display else 0,
        },
    }


def mythic_drawings(extended):
    document = starter()
    if extended:
        document["glyphs"].extend(expand())
        document["kerning"] = {
            "AV": -62,
            "VA": -55,
            "AW": -42,
            "WA": -38,
            "Ta": -44,
            "Te": -42,
            "To": -48,
            "Yo": -45,
            "LT": -32,
            "AT": -44,
            "TA": -44,
            "AY": -56,
            "YA": -56,
            "FA": -34,
            "PA": -38,
            "RA": -12,
            "LA": -10,
            "LV": -45,
            "LY": -52,
            "Ty": -32,
            "Tr": -29,
            "Tu": -28,
            "Va": -32,
            "Ve": -30,
            "Vo": -34,
            "Wa": -24,
            "We": -20,
            "Wo": -22,
            "Ya": -40,
            "Ye": -42,
            "Fo": -22,
            "Po": -14,
            "T.": -54,
            "T,": -54,
            "V.": -46,
            "V,": -46,
            "Y.": -56,
            "Y,": -56,
            "f.": -20,
            "r.": -26,
            "r,": -26,
            "AC": -18,
            "AG": -18,
            "AO": -22,
            "AU": -14,
            "CA": -14,
            "DA": -20,
            "OA": -22,
            "OT": -18,
            "OY": -25,
            "TO": -18,
            "VO": -19,
            "YO": -25,
            "KO": -20,
            "LO": -16,
            "RT": -22,
            "RY": -18,
            "Tw": -31,
            "Tv": -34,
            "Ti": -10,
            "Pa": -18,
            "Fe": -19,
            "Fa": -24,
            "Ly": -30,
            "Vu": -24,
            "Wu": -16,
            "Yu": -32,
            "Yi": -12,
            "re": -8,
            "ro": -9,
            "ry": -6,
            "ra": -7,
            "rt": -5,
            "fa": -7,
            "fo": -9,
            "fe": -9,
            "te": -7,
            "to": -8,
            "va": -10,
            "vo": -10,
            "ve": -10,
            "wa": -8,
            "yo": -11,
            "ya": -12,
            "y.": -27,
            "v.": -26,
            "w.": -20,
            "y,": -27,
            "v,": -26,
            "w,": -20,
        }
    return document


FAMILIES = {
    DEFAULT: Family("Mythic Uncial", mythic_drawings, mythic_recipe),
    "rillmark": Family("Rillmark", rillmark.drawings, rillmark.recipe),
}


def catalog():
    return {key: family.name for key, family in FAMILIES.items()}
