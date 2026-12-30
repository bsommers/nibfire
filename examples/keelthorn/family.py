"""Render all four cuts and bundle an offline type tester."""

import base64
from hashlib import sha256
from pathlib import Path
from subprocess import run
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from ornaments import ORNAMENTS
from runes import ELDER, PUNCTUATION, SHORT_TWIG, YOUNGER
from verify import CUTS, verify

HERE = Path(__file__).resolve().parent
OUT = Path("output/keelthorn")
COPPER = "#f79d5e"
BONE = "#ffe8bf"
FROST = "#91c9ca"
BRAID = "\ue006" + "\ue000" * 4 + "\ue00e" + "\ue000" * 4 + "\ue007"


def plate():
    items = [
        """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 1370" width="1200" height="1370">
    <defs>
      <linearGradient id="metal" x2="0" y2="1"><stop stop-color="#fff6dc"/><stop offset=".44" stop-color="#f5cb9c"/><stop offset=".45" stop-color="#e49760"/><stop offset="1" stop-color="#ffba75"/></linearGradient>
      <radialGradient id="ember"><stop stop-color="#552317"/><stop offset="1" stop-color="#140f10"/></radialGradient>
    </defs>
    <path fill="#0f1b21" d="M0 0H1200V1370H0Z"/>
    <path fill="url(#ember)" d="M0 0H1200V509H0Z"/>
    <path stroke="#895538" fill="none" d="M24 24H1176V485H24ZM34 34H1166V475H34Z"/>
    <path stroke="#31505a" d="M53 895H1147M53 1195H1147"/>
    """
    ]
    fonts = {cut: TTFont(OUT / f"Keelthorn-{cut}.ttf") for cut in CUTS}

    def line(cut, text, y, width, color, center=600, tracking=0):
        font = fonts[cut]
        glyphs = font.getGlyphSet()
        face = hb.Font(hb.Face((OUT / f"Keelthorn-{cut}.ttf").read_bytes()))
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(face, buf)
        scale = width / (
            sum(p.x_advance for p in buf.glyph_positions) + tracking * (len(text) - 1)
        )
        x = center - width / 2
        for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
            assert g.codepoint
            pen = SVGPathPen(glyphs)
            glyphs[font.getGlyphName(g.codepoint)].draw(pen)
            items.append(
                f'<path fill="{color}" transform="translate({x} {y}) scale({scale} {-scale})" d="{pen.getCommands()}"/>'
            )
            x += scale * (p.x_advance + tracking)

    def label(x, y, text):
        items.append(
            f'<text x="{x}" y="{y}" fill="{FROST}" font-family="DejaVu Sans Mono,monospace" font-size="18" letter-spacing="2">{text}</text>'
        )

    line("Iron", BRAID, 146, 960, COPPER)
    line("Iron", "KEELTHORN", 293, 1030, "url(#metal)", tracking=47)
    line("Iron", "IRON", 438, 432, BONE, tracking=118)
    line("Iron", "\ue00b", 447, 129, COPPER, 197)
    line("Iron", "\ue00c", 447, 129, COPPER, 1003)
    for i, cut in enumerate(CUTS):
        y = 597 + i * 88
        label(68, y - 17, f"0{i + 1}   {cut.upper()}")
        line(cut, "NORTH SEA   975", y, 735, BONE if cut != "Iron" else COPPER, 740, 43)
    label(68, 942, "ELDER FUTHARK   /   24")
    line("Regular", ELDER, 1021, 1060, BONE, tracking=148)
    for title, row, center in [
        ("LONG-BRANCH", YOUNGER, 318),
        ("SHORT-TWIG", SHORT_TWIG, 880),
    ]:
        label(center - 248, 1088, "YOUNGER   /   " + title)
        line("Regular", row, 1162, 505, BONE, center, 156)
    line("Iron", "\ue006\ue000\ue000\ue007", 1321, 355, COPPER, 245)
    line("Iron", "\ue008\ue00a\ue00d", 1321, 282, FROST, 600, 115)
    line("Iron", "\ue006\ue000\ue000\ue007", 1321, 355, COPPER, 955)
    svg = OUT / "Keelthorn-Family.svg"
    svg.write_text("\n".join(items + ["</svg>"]))
    run(["inkscape", str(svg), "-o", str(svg.with_suffix(".png"))], check=True)
    for f in fonts.values():
        f.close()


def sampler():
    css = ""
    for cut in CUTS:
        data = base64.b64encode((OUT / f"Keelthorn-{cut}.woff2").read_bytes()).decode()
        css += f"@font-face{{font-family:K{cut};src:url(data:font/woff2;base64,{data}) format('woff2')}}"
    html = (HERE / "sampler.html").read_text()
    for token, content in {
        "FACES": css,
        "ELDER": ELDER,
        "LONG": YOUNGER,
        "SHORT": SHORT_TWIG,
        "MARKS": PUNCTUATION,
        "ART": "".join(ORNAMENTS),
        "BRAID": BRAID,
        "LICENSE": (HERE / "OFL.txt").read_text(),
    }.items():
        html = html.replace("{{" + token + "}}", content)
    if "{{" in html:
        raise ValueError("Unfilled sampler field")
    (OUT / "Keelthorn.html").write_text(html)


def package():
    fonts = [OUT / f"Keelthorn-{c}.{ext}" for c in CUTS for ext in ("ttf", "woff2")]
    sums = OUT / "SHA256SUMS"
    sums.write_text(
        "".join(f"{sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in fonts)
    )
    files = [
        *fonts,
        sums,
        OUT / "Keelthorn.html",
        OUT / "Keelthorn-Family.svg",
        OUT / "Keelthorn-Family.png",
        HERE / "Keelthorn.png",
        Path("LICENSE"),
    ]
    files.extend(
        file
        for file in sorted(HERE.iterdir())
        if file.suffix in {".py", ".md", ".html", ".txt"}
    )
    with ZipFile(OUT / "Keelthorn.zip", "w") as archive:
        for file in files:
            # Keep the ZIP epoch and fixed Unix permissions across checkouts.
            entry = ZipInfo(file.name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, file.read_bytes(), compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    verify(OUT)
    plate()
    sampler()
    package()
