"""Generate a blinded Greek reading proof. See docs/PRINT.md for the command."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from nibfire import Workspace

OUTPUT = Path(__file__).resolve().parents[1] / "docs/assets/greek-proof.pdf"
SHEETS = (
    ("K7", "rillmark", "display"),
    ("M2", "mythic-uncial", "text"),
    ("P9", "rillmark", "text"),
    ("T4", "mythic-uncial", "display"),
)
# Different text at each size keeps the reader from memorizing a repeated line.
READING = (
    (
        8,
        611,
        "Στις έξι το πρωί, η Ελένη άνοιξε το παράθυρο και κοίταξε προς τη θάλασσα.",
    ),
    (10, 580, "Στην άκρη του δρόμου φύτρωσαν τρεις μικρές παπαρούνες."),
    (12, 546, "Πού είναι τα κλειδιά μου; Τα άφησα δίπλα στο ρολόι."),
    (14, 510, "Ο ήλιος έδυσε πίσω από το βουνό."),
    (18, 468, "Στις εννιά φεύγει το πλοίο."),
    (24, 419, "Στη γιορτή του Μαΐου"),
)
MARKS = "Μαΐου   αϋπνία   καΐκι   Ταΰγετος"
PROBES = (
    ("01", "σ ς   ο θ   ν υ   ι τ   η μ   ρ φ   χ κ   ζ ξ   ω ο"),
    ("02", "Ά Έ Ή Ί Ό Ύ Ώ   Ϊ Ϋ   ά έ ή ί ό ύ ώ   ϊ ϋ ΐ ΰ"),
    ("03", MARKS),
    ("04", normalize("NFD", MARKS)),
    ("05", "ή η   πού που   πώς πως   πότε ποτέ   πλάι πλοίο"),
)


class Outline(BasePen):
    """BasePen converts TrueType quadratic segments to PDF cubic curves."""

    def __init__(self, glyphs, path):
        super().__init__(glyphs)
        self.path = path

    def _moveTo(self, point):
        self.path.moveTo(*point)

    def _lineTo(self, point):
        self.path.lineTo(*point)

    def _curveToOne(self, first, second, end):
        self.path.curveTo(*first, *second, *end)

    def _closePath(self):
        self.path.close()


def sample(pdf, binary, face, text, x, y, size):
    """Use actual shaped glyphs and offsets, with no OS font substitution."""
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.language = "el"
    hb.shape(face, buffer)
    scale = size / binary["head"].unitsPerEm
    glyphs = binary.getGlyphSet()
    pdf.setFillGray(0)
    for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True):
        if not info.codepoint:
            raise ValueError(f"Missing glyph in {text}")
        name = binary.getGlyphName(info.codepoint)
        outline = binary["glyf"][name]
        left = x + pos.x_offset * scale
        if outline.numberOfContours:
            if left + outline.xMin * scale < 44 or left + outline.xMax * scale > 568:
                raise ValueError(f"Line exceeds printable area at {size} pt: {text}")
            pdf.saveState()
            pdf.translate(left, y + pos.y_offset * scale)
            pdf.scale(scale, scale)
            path = pdf.beginPath()
            glyphs[name].draw(Outline(glyphs, path))
            pdf.drawPath(path, stroke=0, fill=1, fillMode=1)
            pdf.restoreState()
        x += pos.x_advance * scale


def label(pdf, x, y, text, size=9, font="Helvetica", shade=0.2):
    pdf.setFillGray(shade)
    pdf.setFont(font, size)
    pdf.drawString(x, y, text)


def section(pdf, y, title):
    pdf.setStrokeGray(0.65)
    pdf.setLineWidth(0.5)
    pdf.line(46, y + 14, 566, y + 14)
    label(pdf, 46, y, title, 9, "Helvetica-Bold")


def sheet(pdf, code, data):
    label(
        pdf,
        46,
        740,
        "NIBFIRE     /     MODERN GREEK     /     READING PROOF",
        10,
        "Helvetica-Bold",
    )
    label(pdf, 518, 734, code, 27, "Helvetica-Bold", 0)
    with TTFont(BytesIO(data)) as binary:
        face = hb.Font(hb.Face(data))
        sample(pdf, binary, face, "Φως στο λιμάνι", 46, 681, 36)
        section(
            pdf,
            642,
            "A     /     READ ALOUD      +      Circle letters or spaces that interrupt reading.",
        )
        for size, y, phrase in READING:
            label(pdf, 46, y, f"{size:02} pt", 9, "Courier")
            sample(pdf, binary, face, phrase, 94, y, size)
        section(
            pdf,
            369,
            "B     /     CHECK AT 16 PT      +      Mark unclear pairs, fused accents and uneven spacing.",
        )
        for i, (reference, phrase) in enumerate(PROBES):
            y = 336 - 32 * i
            label(pdf, 46, y, reference, 9, "Courier")
            sample(pdf, binary, face, phrase, 94, y, 16)
    section(pdf, 165, "C     /     READER NOTES")
    label(
        pdf,
        46,
        143,
        "Smallest comfortable size ______ pt      Reading distance ______ cm      Reader code __________",
    )
    label(pdf, 46, 120, "What did you read instead? Which letter or word felt unusual?")
    pdf.line(46, 97, 566, 97)
    pdf.line(46, 76, 566, 76)
    label(pdf, 46, 48, "Letter   /   Print at 100%   /   Check 50 mm between ticks", 8)
    label(pdf, 266, 48, sha256(data).hexdigest()[:16], 8, "Courier")
    pdf.setStrokeGray(0)
    start = 566 - 50 * mm
    pdf.line(start, 51, 566, 51)
    for i in range(6):
        x = start + i * 10 * mm
        pdf.line(x, 47, x, 55)
    pdf.showPage()


def component_count(image):
    """Count disconnected ink regions, treating diagonal pixels as joined."""
    pixels = image.load()
    ink = {
        (x, y)
        for y in range(image.height)
        for x in range(image.width)
        if pixels[x, y] == 0
    }
    count = 0
    while ink:
        count += 1
        stack = [ink.pop()]
        while stack:
            x, y = stack.pop()
            for i in range(x - 1, x + 2):
                for j in range(y - 1, y + 2):
                    if (i, j) in ink:
                        ink.remove((i, j))
                        stack.append((i, j))
    return count


def verify_rasters(pdf):
    """Use Ghostscript for an optional digital preflight of 1-bit output."""
    with TemporaryDirectory(dir=OUTPUT.parent) as directory:
        folder = Path(directory)
        source = folder / "proof.pdf"
        source.write_bytes(pdf)
        for dpi in (300, 600):
            run(
                [
                    "gs",
                    "-q",
                    "-dSAFER",
                    "-dBATCH",
                    "-dNOPAUSE",
                    "-sDEVICE=pngmono",
                    f"-r{dpi}",
                    f"-sOutputFile={dpi}-%d.png",
                    source.name,
                ],
                cwd=folder,
                check=True,
                timeout=60,
            )
            for index, (code, _, _) in enumerate(SHEETS, 1):
                with Image.open(folder / f"{dpi}-{index}.png") as page:
                    if page.size != (int(8.5 * dpi), 11 * dpi):
                        raise ValueError(f"{code} unexpected paper size")
                    # Section B row 02 at 16 pt. The crop excludes its reference label.
                    region = page.crop(
                        tuple(round(v * dpi / 72) for v in (91, 470, 580, 496))
                    )
                    count = component_count(region)
                    print(f"{code} {dpi} dpi / 16 pt / {count} of 48 ink regions")
                    # 20 vowels, 14 single accents, 4 dot pairs, 2 triple marks.
                    if count != 48:
                        raise ValueError(
                            f"{code} inspect the accents in B02 at {dpi} dpi"
                        )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--preflight",
        action="store_true",
        help="Check 16 pt accents in 300 and 600 dpi Ghostscript output before writing",
    )
    args = parser.parse_args()
    packet = BytesIO()
    pdf = Canvas(packet, pagesize=letter, invariant=1, pageCompression=1)
    pdf.setTitle("Nibfire / Modern Greek reading proof")
    pdf.setAuthor("Nibfire")
    with TemporaryDirectory() as directory, Workspace(directory) as work:
        projects = {
            name: work.init(name, family=name, extended=True)
            for name in sorted({name for _, name, _ in SHEETS})
        }
        for code, name, style in SHEETS:
            build = work.build_font(name, style, projects[name].revision)
            data = (work.root / build.manifest).with_name("font.ttf").read_bytes()
            sheet(pdf, code, data)
            print(code, name, style, sha256(data).hexdigest())
    pdf.save()
    if args.preflight:
        verify_rasters(packet.getvalue())
    OUTPUT.write_bytes(packet.getvalue())


if __name__ == "__main__":
    main()
