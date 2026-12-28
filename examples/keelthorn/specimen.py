"""Plot actual HarfBuzz-positioned outlines over a cut-paper fjord."""

from pathlib import Path
from subprocess import run
from zipfile import ZIP_DEFLATED, ZipFile

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

folder = Path("output/keelthorn")
ttf = folder / "Keelthorn-Regular.ttf"
face = hb.Font(hb.Face(ttf.read_bytes()))
font = TTFont(ttf)
glyphs = font.getGlyphSet()
ivory = "#f7e8c6"
copper = "#f7a660"
ice = "#8ccfca"
items = [
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 960" width="1200" height="960">
<rect width="1200" height="960" fill="#0c1e28"/>
<path fill="#143744" d="M0 0H1200V492H0Z"/>
<circle cx="600" cy="401" r="114" fill="#f7a660"/>
<path fill="#32616a" d="M0 243L119 278 220 345 332 304 490 417 830 359 940 295 990 314 1111 240 1200 233V460H0Z"/>
<path fill="#659798" d="M0 243L119 278 220 345 104 295 58 294ZM332 304L418 365 337 332 317 337 288 320ZM990 314L1111 240 1200 233 1116 259 1090 287 1079 279Z"/>
<path fill="#102934" d="M0 286L94 314 220 405 295 374 481 447H738L963 338 1018 358 1200 274V507H0Z"/>
<path fill="#1b4651" d="M0 425H1200V515H0Z"/>
<path fill="#0c1e28" d="M0 413L330 450 0 494ZM1200 394L853 450 1200 480Z"/>
<path fill="#ffbd72" d="M490 425H710L661 442H704L597 454 681 461 568 468 624 474 587 481 605 487 559 478 565 473 513 467 559 460 500 450 549 444Z"/>
<g fill="#0c1e28">
<path d="M428 383Q468 426 600 415Q743 425 755 381L749 365 763 350 760 361 780 368 756 372 764 390Q750 437 691 446H513Q454 440 428 383Z"/>
<path d="M598 423L596 258H604L607 426ZM600 261L665 267 631 275 652 281 600 279Z"/>
<path d="M494 294L675 283Q648 343 683 396L495 405Q466 349 494 294Z"/>
</g>
<path fill="#b44532" d="M495 300L666 290Q644 341 674 390L502 399Q477 347 495 300Z"/>
<path fill="#f6d098" d="M520 299L543 298Q525 348 548 397L527 398Q503 348 520 299ZM572 296L595 294Q576 343 600 394L578 395Q553 345 572 296ZM624 292L646 291Q627 340 652 391L630 392Q604 343 624 292Z"/>
<path stroke="#0c1e28" stroke-width="3" fill="none" d="M448 410L599 270 750 405M481 295L687 282"/>
<path stroke="#42747b" fill="none" d="M100 734H579L600 721 621 734H1100M579 734L600 747 621 734"/>
"""
]
for i in range(12):
    items.append(
        f'<circle cx="{491 + i * 20}" cy="{424 + int(4 * (1 - ((i - 5.5) / 6) ** 2))}" r="6" fill="#b76a42"/>'
    )


def line(text, y, width, color, tracking=0):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(face, buf)
    scale = width / (
        sum(p.x_advance for p in buf.glyph_positions) + tracking * (len(text) - 1)
    )
    x = (1200 - width) / 2
    for g, p in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
        assert g.codepoint
        pen = SVGPathPen(glyphs)
        glyphs[font.getGlyphName(g.codepoint)].draw(pen)
        items.append(
            f'<path fill="{color}" transform="translate({x} {y}) scale({scale} {-scale})" d="{pen.getCommands()}"/>'
        )
        x += scale * (p.x_advance + tracking)


line("NIBFIRE   /   NORTH SEA STUDIES   /   01", 46, 530, ice, 132)
line("KEELTHORN", 220, 1020, ivory, 32)
line("A B C D E F G H I J K L M", 603, 971, ivory)
line("N O P Q R S T U V W X Y Z", 686, 971, ivory)
line("ÞÓR   ÆGIR   SKAÐI   NJÖRÐR", 834, 962, copper, 28)
line("Fjord   ·   Skjold   ·   0123456789", 914, 860, ice, 52)
items.append("</svg>")
svg = folder / "Keelthorn.svg"
svg.write_text("\n".join(items))
run(["inkscape", str(svg), "-o", str(svg.with_suffix(".png"))], check=True)

with ZipFile(folder / "Keelthorn.zip", "w", ZIP_DEFLATED) as archive:
    for item in (
        ttf,
        ttf.with_suffix(".woff2"),
        svg,
        svg.with_suffix(".png"),
        Path("LICENSE"),
    ):
        archive.write(item, item.name)
    for name in ("build.py", "specimen.py", "OFL.txt", "README.md"):
        archive.write(Path(__file__).with_name(name), name)
