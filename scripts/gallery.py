"""Rebuild repository graphics with uv run python scripts/gallery.py and Inkscape."""

from html import escape
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from font_forge import Workspace

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/assets"
MINT = "#67f4db"
WHITE = "#eff7ff"
DARK = "#081321"
BLUE = "#65baff"

MARK = """
<path fill="#eff7ff" d="M12 10H57L47 20H23V45L12 56Z"/>
<path fill="#67f4db" d="M28 25H49L39 35H28Z"/>
<path fill="#65baff" d="M28 40H40L28 52Z"/>
"""


def page(w, h, content):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
<defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse">
<path d="M40 0H0V40" stroke="#58bfff" opacity=".16" fill="none"/></pattern></defs>
<rect width="100%" height="100%" fill="{DARK}" rx="22"/>
<rect width="100%" height="100%" fill="url(#grid)" rx="22"/>
{content}</svg>"""


def label(x, y, size, text, color=MINT):
    return f'<text x="{x}" y="{y}" font-family="DejaVu Sans Mono,monospace" font-size="{size}" fill="{color}">{escape(text)}</text>'


def word(font, text, x, y, size, color=WHITE):
    shapes = []
    glyphs = font.getGlyphSet()
    for char in text:
        name = font.getBestCmap()[ord(char)]
        pen = SVGPathPen(glyphs)
        glyphs[name].draw(pen)
        shapes.append(
            f'<path transform="translate({x:.3f} {y}) scale({size / 1000} {-size / 1000})" d="{pen.getCommands()}" fill="{color}"/>'
        )
        x += glyphs[name].width * size / 1000
    if x > 1160:
        raise ValueError(f"Overflow {text}: {x}")
    return "".join(shapes)


def save(path, svg, png=True):
    path.write_text(svg)
    if png:
        run(["inkscape", str(path), "-o", str(path.with_suffix(".png"))], check=True)


def main():
    icon = page(512, 512, f'<g transform="scale(8)">{MARK}</g>')
    save(ROOT / "assets/logo.svg", icon)
    save(DOCS / "icon.svg", icon, False)
    for name, symbol in {
        "source": "M13 48L32 14L51 48ZM21 36H43",
        "build": "M10 18L25 32L10 46M31 47H54",
        "proof": "M12 16H52V48H12ZM32 16V48",
    }.items():
        save(
            DOCS / f"icons/icon-{name}.svg",
            page(
                64,
                64,
                f'<path d="{symbol}" stroke="{MINT}" stroke-width="4" fill="none"/>',
            ),
            False,
        )
    with TemporaryDirectory() as tmp:
        w = Workspace(tmp)
        w.init("gallery", extended=True)
        text, display = [
            TTFont((w.root / w.build_font("gallery", s).manifest).with_name("font.ttf"))
            for s in ("text", "display")
        ]
        hero = f'<g transform="translate(28 56) scale(3.55)">{MARK}</g>'
        hero += label(305, 80, 19, "01  /  TYPE DESIGN WORKBENCH")
        hero += word(display, "FONT FORGE", 295, 201, 120)
        hero += label(
            304, 260, 24, "Draw once. Proof two cuts. Keep every build.", WHITE
        )
        hero += label(
            304, 316, 18, "PYTHON    CLI    MCP    TERMINAL    DESKTOP    WEB", BLUE
        )
        save(DOCS / "logo.svg", page(1200, 360, hero))
        proof = label(52, 54, 20, "MYTHIC UNCIAL     /     SAME SKELETON, TWO CUTS")
        for i, (font, title) in enumerate(
            [
                (text, "01   TEXT      /   68 UNIT STEM"),
                (display, "02   DISPLAY   /   118 UNIT STEM"),
            ]
        ):
            base = 211 + i * 213
            proof += label(52, base - 103, 17, title, BLUE)
            proof += (
                f'<path d="M50 {base}H1150" stroke="#347295" stroke-dasharray="5 6"/>'
            )
            proof += word(font, "NORTH STAR", 49, base, 116)
            proof += word(
                font, "HERO STONE    HEART    EARTH    SHORES", 52, base + 49, 33, MINT
            )
        save(DOCS / "specimen.svg", page(1200, 520, proof))
        sheet = label(48, 54, 20, "03   /   EXTENDED REPERTOIRE     +     TEXT CUT")
        for i, line in enumerate(
            [
                "ABCDEFGHIJKLM",
                "NOPQRSTUVWXYZ",
                "abcdefghijklm",
                "nopqrstuvwxyz",
                "0123456789  &  ?  !",
            ]
        ):
            sheet += word(text, line, 45, 156 + 116 * i, 93, WHITE if i < 4 else MINT)
        sheet += word(text, "café    piñata    déjà vu    naïve", 45, 733, 70)
        save(DOCS / "alphabet.svg", page(1200, 800, sheet))
        text.close()
        display.close()


if __name__ == "__main__":
    main()
