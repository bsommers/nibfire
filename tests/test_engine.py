import json
import unittest
from pathlib import Path
from subprocess import CalledProcessError
from tempfile import TemporaryDirectory
from unittest.mock import patch

import ufoLib2
from fontTools.ttLib import TTFont
from PIL import ImageFont

from font_forge import ForgeError, Workspace


class EngineTests(unittest.TestCase):
    def workspace(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        w = Workspace(temp.name)
        w.init("pilot")
        return w

    def test_reproducible_and_proof(self):
        fixture = json.loads(
            (Path(__file__).parents[1] / "examples/proof.json").read_text()
        )
        first, second = self.workspace(), self.workspace()
        for style in fixture["styles"]:
            a = first.build_font("pilot", style)
            b = second.build_font("pilot", style)
            self.assertEqual(a, b)
            folder = (first.root / a.manifest).parent
            font = folder / "font.ttf"
            self.assertEqual(
                font.read_bytes(),
                (second.root / b.manifest).with_name("font.ttf").read_bytes(),
            )
            ufo = ufoLib2.Font.open(folder / "font.ufo", lazy=False)
            with TTFont(font) as binary:
                self.assertEqual(ufo.info.unitsPerEm, 1000)
                self.assertEqual(binary["head"].unitsPerEm, 1000)
                self.assertEqual(binary["name"].getDebugName(1), ufo.info.familyName)
                self.assertEqual(binary.getGlyphName(0), ".notdef")
                for char in "HOENARTS":
                    self.assertEqual(binary["hmtx"][char][0], ufo[char].width)
                    self.assertEqual(
                        binary["glyf"][char].numberOfContours, 2 if char in "OAR" else 1
                    )
            for size in fixture["sizes_px"]:
                raster = ImageFont.truetype(str(font), size)
                for char in "HOENARTS":
                    self.assertTrue(raster.getmask(char).getbbox())
            for sample in fixture["samples"]:
                proof = first.render_specimen(a.build_id, sample)
                page = (first.root / proof.location).read_text()
                self.assertIn(sample, page)
                self.assertIn("data:font/ttf", page)
            with self.assertRaises(ForgeError) as err:
                first.render_specimen(a.build_id, "RIVER")
            self.assertEqual(err.exception.details["missing"], ["I", "V"])
            with self.assertRaises(ForgeError):
                first.validate_font(a.build_id, project="other")
            font.write_bytes(b"broken")
            with self.assertRaisesRegex(ForgeError, "Artifact changed"):
                first.validate_font(a.build_id)

    def test_invalid_drawing_before_compiler(self):
        w = self.workspace()
        path = w.root / "projects/pilot/glyphs.json"
        original = path.read_text()
        for field, value in [("type", "unknown"), ("x", "eval(h)"), ("x", 999999)]:
            source = json.loads(original)
            source["glyphs"][0]["primitives"][0][field] = value
            path.write_text(json.dumps(source))
            with patch("font_forge.engine.subprocess.run") as run:
                with self.assertRaises(ForgeError) as err:
                    w.build_font("pilot", "text")
                self.assertEqual(err.exception.code, "INVALID_SOURCE")
                run.assert_not_called()
            self.assertFalse((w.root / "output").exists())

    def test_failure_preserves_previous_build(self):
        w = self.workspace()
        a = w.build_font("pilot", "text")
        with (
            patch(
                "font_forge.engine.subprocess.run",
                side_effect=CalledProcessError(1, "fontmake"),
            ),
            self.assertRaises(ForgeError),
        ):
            w.build_font("pilot", "display")
        self.assertTrue(w.validate_font(a.build_id).passed)
        self.assertEqual([p.name for p in (w.root / "output").iterdir()], [a.build_id])

    def test_extended_ascii(self):
        w = self.workspace()
        snapshot = w.init("extended", extended=True)
        characters = "".join(map(chr, range(32, 127)))
        self.assertEqual("".join(snapshot.coverage[:95]), characters)
        self.assertEqual(len(snapshot.coverage), 117)
        for style in snapshot.styles:
            build = w.build_font("extended", style, revision=snapshot.revision)
            self.assertEqual(
                w.validate_font(build.build_id).coverage, snapshot.coverage
            )
            import uharfbuzz as hb

            data = (w.root / build.manifest).with_name("font.ttf").read_bytes()
            buf = hb.Buffer()
            buf.add_str("AV")
            buf.guess_segment_properties()
            hb.shape(hb.Font(hb.Face(data)), buf)
            with TTFont(w.root / Path(build.manifest).with_name("font.ttf")) as binary:
                self.assertEqual(
                    buf.glyph_positions[0].x_advance, binary["hmtx"]["A"][0] - 62
                )
            proof = w.render_specimen(
                build.build_id, characters + " café piñata déjà vu"
            )
            html = (w.root / proof.location).read_text()
            self.assertIn("rounded E", html)
            self.assertIn("&lt;=&gt;", html)
            self.assertNotIn("<=>", html)
