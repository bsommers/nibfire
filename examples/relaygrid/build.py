"""Build Relaygrid Mono and its offline installation kit."""

import argparse
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pathops
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "torc"))
from terminal_face import build

OUT = Path("output/relaygrid")
BASE = Path("/usr/share/fonts/truetype/dejavu")

# One design step equals ten font units.
# A short diagonal entry opposes a soft exit on the lower right.
RING = "M22 33V86L40 104H77Q101 104 101 80V26L83 8H46Q22 8 22 33Z"
CAP = "M22 34V121L42 141H76Q101 141 101 116V28L81 8H47Q22 8 22 34Z"
BOWL = "M101 81Q101 104 76 104H41L22 85V33Q22 8 47 8H80L101 29"
P = "M23 0V141H78Q101 141 101 117V90L83 72H23"
STROKES = {
    "A": "M14 1L52 141H71L109 1M27 47H96",
    "B": "M23 8V141H77Q99 141 99 119V95L80 76H23M80 76Q103 76 103 54V27L84 8H23",
    "C": "M102 105V117Q102 141 78 141H43L22 120V33Q22 8 47 8H82L102 28V43",
    "D": "M23 8V141H70L101 110V39Q101 8 70 8Z",
    "E": "M106 141H23V8H106M23 77H92",
    "F": "M23 0V141H107M23 76H91",
    "G": "M101 107V118Q101 141 78 141H42L22 121V33Q22 8 47 8H82L101 27V68H64",
    "H": "M22 0V149M101 0V149M22 76H101",
    "I": "M22 141H101M62 141V8M22 8H101",
    "J": "M30 141H98V29L77 8H46Q22 8 22 33V49",
    "K": "M23 0V149M23 57L103 146M54 91L107 4",
    "L": "M24 149V8H107",
    "M": "M17 0V141H21L62 59L102 141H106V0",
    "N": "M22 0V141H25L98 8H101V149",
    "O": CAP,
    "P": P,
    "Q": CAP + "M65 47L110 -9",
    "R": P + "M63 72L107 4",
    "S": "M101 109V121Q101 141 80 141H41L22 122V98Q22 82 41 79L83 71Q102 68 102 51V27L83 8H42Q21 8 21 29V41",
    "T": "M9 141H114M62 141V0",
    "U": "M22 149V33Q22 8 47 8H81L101 28V149",
    "V": "M14 148L53 8H70L109 148",
    "W": "M13 149L24 8H30L62 82L93 8H99L110 149",
    "X": "M17 145L106 4M17 4L106 145",
    "Y": "M14 145L62 67L109 145M62 67V0",
    "Z": "M16 141H103V137L20 12V8H107",
    "a": "M24 88L40 104H78Q100 104 100 82V0M100 62H39L21 44V27Q21 8 41 8H78L100 27",
    "b": "M22 155V0M22 82L44 104H77Q101 104 101 80V27L82 8H47Q22 8 22 33",
    "c": "M101 75Q101 104 76 104H41L22 85V33Q22 8 46 8H83L102 27",
    "d": BOWL + "M101 155V0",
    "e": "M98 23L83 8H46Q22 8 22 33V85L41 104H77Q101 104 101 80V57H22",
    "f": "M47 0V128L66 147H105M14 99H96",
    "g": BOWL + "M101 112V-19L82 -38H29",
    "h": "M22 155V0M22 82L44 104H77Q101 104 101 80V0",
    "i": "M25 104H62V8M25 8H100M62 155V132",
    "j": "M31 104H81V-17L60 -38H18M81 155V132",
    "k": "M23 155V0M23 39L99 108M55 68L105 4",
    "l": "M25 147H55V31Q55 8 78 8H103",
    "m": "M15 0V112M15 86L33 104H44Q62 104 62 85V0M62 85L81 104H90Q108 104 108 85V0",
    "n": "M22 112V0M22 82L44 104H77Q101 104 101 80V0",
    "o": RING,
    "p": "M22 -42V112M22 82L44 104H77Q101 104 101 80V27L82 8H47Q22 8 22 33",
    "q": BOWL + "M101 112V-42",
    "r": "M29 0V112M29 76L57 104H85Q103 104 103 85V70",
    "s": "M97 89L82 104H40L23 87V78Q23 64 40 62L84 54Q100 51 100 37V25L83 8H39L22 24",
    "t": "M43 144V31Q43 8 66 8H102M12 104H99",
    "u": "M22 112V32Q22 8 46 8H79L101 30M101 112V0",
    "v": "M16 110L54 8H69L107 110",
    "w": "M13 111L28 8H34L62 66L89 8H95L110 111",
    "x": "M20 108L103 4M20 4L103 108",
    "y": "M17 109L58 10H66M106 109L55 -21L38 -38H15",
    "z": "M20 104H101V101L22 11V8H104",
    "0": CAP + "M25 26L98 122",
    "1": "M24 108L62 141H69V8M23 8H108",
    "2": "M22 105V121L42 141H78Q101 141 101 118V99Q101 85 85 74L22 27V8H106",
    "3": "M21 141H100V137L59 81H77Q102 81 102 57V28L82 8H43Q21 8 21 31V39",
    "4": "M85 0V149M67 145L16 56V47H114",
    "5": "M102 141H26L22 77H78Q101 77 101 54V27L82 8H43Q21 8 21 31V38",
    "6": "M94 141H60L22 97V32Q22 8 46 8H82L101 27V58Q101 80 79 80H43L22 61",
    "7": "M15 141H104V136L44 3",
    "8": "M42 76L24 94V122L43 141H78Q99 141 99 120V94L81 76H42L21 57V30Q21 8 43 8H82L102 28V55L81 76",
    "9": "M29 8H64L101 52V117Q101 141 77 141H41L22 122V91Q22 69 44 69H80L101 88",
    "=": "M12 90H111M12 45H111",
    "+": "M12 66H111M62 116V16",
    "-": "M22 66H101",
    ">": "M24 111L100 66L24 21",
    "<": "M99 111L23 66L99 21",
    "!": "M62 149V47M62 24V0",
    ":": "M62 112V88M62 24V0",
    ".": "M62 24V0",
}


def letters(font, bold):
    for char, data in STROKES.items():
        shape = pathops.Path()
        parse_path(data, TransformPen(shape.getPen(), (10, 0, 0, 10, 0, 0)))
        width = 220 if bold else 158
        if char in "mwMW":
            width -= 20
        shape.stroke(width, pathops.LineCap.BUTT_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        shape.convertConicsToQuads(1)
        shape.simplify(clockwise=True)
        pen = TTGlyphPen(None)
        shape.draw(pen)
        yield ord(char), pen.glyph()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=BASE)
    base = parser.parse_args().base
    OUT.mkdir(parents=True, exist_ok=True)
    for bold in (False, True):
        build(base, bold, OUT, "Relaygrid Mono", "RLGD", letters)
    with ZipFile(OUT / "RelaygridMono.zip", "w") as kit:
        for path in (
            HERE / "README.md",
            OUT / "LICENSE-DejaVu.txt",
            OUT / "RelaygridMono-Regular.ttf",
            OUT / "RelaygridMono-Bold.ttf",
        ):
            kit.writestr(
                ZipInfo(path.name), path.read_bytes(), compress_type=ZIP_DEFLATED
            )


if __name__ == "__main__":
    main()
