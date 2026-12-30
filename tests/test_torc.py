"""Exercise Torc's actual desktop fonts, including shaping at terminal widths."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import ImageFont

BASE = Path("/usr/share/fonts/truetype/dejavu")
SOURCE = Path(__file__).resolve().parents[1] / "examples/torc"


class TorcTest(unittest.TestCase):
    @unittest.skipUnless(
        all(
            (BASE / name).exists()
            for name in ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf")
        ),
        "requires DejaVu Sans Mono 2.37",
    )
    def test_cells(self):
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(
                [sys.executable, str(SOURCE / "build.py")],
                cwd=work,
                check=True,
                timeout=30,
            )
            for style in ("Regular", "Bold"):
                with self.subTest(style=style):
                    self.check_face(
                        Path(work) / "output/torc" / f"TorcMono-{style}.ttf"
                    )

    def check_face(self, path):
        sample = "fi fl => -> != == && 0O 1Il | áéíóú ḃċḋḟġṁṗṡṫ ✓✗"
        with TTFont(path, checkChecksums=2) as font:
            self.assertTrue(font["post"].isFixedPitch)
            self.assertEqual(font["name"].getDebugName(1), "Torc Mono")
            self.assertEqual({a for a, _ in font["hmtx"].metrics.values()}, {0, 1233})
            cmap = font.getBestCmap()
            for start, end in [
                (32, 127),
                (0x2500, 0x25A0),
                (0x2800, 0x2900),
                (0xE0A0, 0xE0A3),
                (0xE0B0, 0xE0B4),
                (0xE100, 0xE105),
            ]:
                for cp in range(start, end):
                    self.assertEqual(font["hmtx"][cmap[cp]][0], 1233)
                    glyph = font["glyf"][cmap[cp]]
                    if start == 0x2800:
                        self.assertEqual(
                            glyph.numberOfContours, (cp - start).bit_count()
                        )
                    if cp in (0xE0B0, 0xE0B2):
                        self.assertEqual(
                            (glyph.xMin, glyph.xMax, glyph.yMin, glyph.yMax),
                            (0, 1233, -483, 1901),
                        )
                sample += "".join(map(chr, range(start, end)))
        buf = hb.Buffer()
        buf.add_str(sample)
        buf.guess_segment_properties()
        hb.shape(hb.Font(hb.Face(path.read_bytes())), buf)
        self.assertEqual(len(buf.glyph_infos), len(sample))
        self.assertTrue(all(i.codepoint for i in buf.glyph_infos))
        self.assertEqual({p.x_advance for p in buf.glyph_positions}, {1233})
        for size in (12, 14, 16, 20):
            face = ImageFont.truetype(path, size)
            for group in ("0O", "1Il|", "adqo", "{}[]()"):
                self.assertEqual(
                    len({bytes(face.getmask(c)) for c in group}), len(group)
                )
