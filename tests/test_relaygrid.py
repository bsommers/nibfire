"""Exercise the installable Relaygrid Mono kit from an isolated checkout build."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import ImageFont

BASE = Path("/usr/share/fonts/truetype/dejavu")
SOURCE = Path(__file__).resolve().parents[1] / "examples/relaygrid"
BUILD = [sys.executable, str(SOURCE / "build.py")]
SAMPLE = "fi fl => -> != == && ✓✗" + "".join(
    chr(code)
    for start, end in (
        (32, 127),
        (0x2500, 0x25A0),
        (0x2800, 0x2900),
        (0xE0A0, 0xE0A3),
        (0xE0B0, 0xE0B4),
        (0xE100, 0xE105),
    )
    for code in range(start, end)
)


@unittest.skipUnless(
    (BASE / "DejaVuSansMono.ttf").exists()
    and (BASE / "DejaVuSansMono-Bold.ttf").exists(),
    "requires DejaVu Sans Mono 2.37",
)
class RelaygridTest(unittest.TestCase):
    def test_kit(self):
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(BUILD, cwd=work, check=True, timeout=30)
            output = Path(work) / "output/relaygrid"
            with ZipFile(output / "RelaygridMono.zip") as kit:
                self.assertEqual(
                    kit.read("README.md"), (SOURCE / "README.md").read_bytes()
                )
                with TTFont(BASE / "DejaVuSansMono.ttf") as upstream:
                    license_text = upstream["name"].getDebugName(13)
                self.assertIn(license_text, kit.read("LICENSE-DejaVu.txt").decode())
                for style in ("Regular", "Bold"):
                    with self.subTest(style=style):
                        path = output / f"RelaygridMono-{style}.ttf"
                        self.assertEqual(kit.read(path.name), path.read_bytes())
                        self.check_face(path, style)

    def check_face(self, path, style):
        with TTFont(path, checkChecksums=2) as face:
            self.assertEqual(face["name"].getDebugName(1), "Relaygrid Mono")
            self.assertEqual(face["name"].getDebugName(2), style)
            self.assertEqual(face["name"].getDebugName(6), path.stem)
            self.assertTrue(face["post"].isFixedPitch)
            self.assertEqual(
                face["OS/2"].usWeightClass, 700 if style == "Bold" else 400
            )
            self.assertEqual({a for a, _ in face["hmtx"].metrics.values()}, {0, 1233})
        buf = hb.Buffer()
        buf.add_str(SAMPLE)
        buf.guess_segment_properties()
        hb.shape(hb.Font(hb.Face(path.read_bytes())), buf)
        self.assertEqual(len(buf.glyph_infos), len(SAMPLE))
        self.assertTrue(all(info.codepoint for info in buf.glyph_infos))
        self.assertEqual({p.x_advance for p in buf.glyph_positions}, {1233})
        for size in (12, 14, 16, 20):
            raster = ImageFont.truetype(path, size)
            for group in ("0Oo", "1Il|i", "2Z", "5S", "{}[]()"):
                with self.subTest(size=size, group=group):
                    masks = {bytes(raster.getmask(c)) for c in group}
                    self.assertTrue(all(any(mask) for mask in masks))
                    self.assertEqual(len(masks), len(group))

    def test_rejects_wrong_source(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work)
            with TTFont(BASE / "DejaVuSansMono.ttf") as font:
                font["name"].removeNames(nameID=1)
                font["name"].setName("Other Mono", 1, 3, 1, 1033)
                font.save(base / "DejaVuSansMono.ttf")
            (base / "DejaVuSansMono-Bold.ttf").symlink_to(
                BASE / "DejaVuSansMono-Bold.ttf"
            )
            result = subprocess.run(
                [*BUILD, "--base", work],
                check=False,
                cwd=work,
                capture_output=True,
                timeout=30,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"DejaVu Sans Mono", result.stderr)
            self.assertFalse((base / "output/relaygrid/RelaygridMono.zip").exists())
