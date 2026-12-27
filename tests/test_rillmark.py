"""Check Rillmark's defining geometry in the starter and compiled fonts."""

import unittest
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

from nibfire import Workspace
from nibfire.engine import has_alternate
from nibfire.rillmark import drawings, recipe


class RillmarkTests(unittest.TestCase):
    def test_pilot_and_extended_share_control_letters(self):
        pilot = drawings(False)
        extended = drawings(True)
        records = {g["id"]: g for g in extended["glyphs"]}
        self.assertEqual({g["id"] for g in pilot["glyphs"]}, set("HOENARTS"))
        for glyph in pilot["glyphs"]:
            self.assertEqual(glyph, records[glyph["id"]])
        self.assertEqual(pilot["kerning"]["AT"], extended["kerning"]["AT"])
        self.assertNotIn("AV", pilot["kerning"])
        self.assertLess(extended["kerning"]["AV"], 0)
        for base, accented in (("A", "Aacute"), ("O", "Odieresis"), ("n", "ntilde")):
            parts = records[base]["primitives"]
            variant = records[accented]["primitives"]
            self.assertEqual(parts, variant[: len(parts)])
            self.assertIsNot(parts[0], variant[0])
        with self.assertRaises(ValueError):
            recipe("unrecognized")

    def test_both_cuts_preserve_circles_and_counters(self):
        widths = {}
        with TemporaryDirectory() as folder, Workspace(folder) as work:
            project = work.init("study", family="rillmark", extended=True)
            for cut in project.styles:
                build = work.build_font(project.project, cut, project.revision)
                path = (work.root / build.manifest).with_name("font.ttf")
                self.assertTrue(has_alternate(path.read_bytes()))
                with TTFont(path) as font:
                    glyphs = font["glyf"]
                    for letter in "Oo":
                        glyph = glyphs[letter]
                        self.assertEqual(
                            glyph.xMax - glyph.xMin, glyph.yMax - glyph.yMin
                        )
                    for letter in "ADOPQRabdegopq":
                        self.assertEqual(glyphs[letter].numberOfContours, 2, letter)
                    self.assertEqual(glyphs["B"].numberOfContours, 3)
                    upright = glyphs["I"]
                    self.assertEqual(len(upright.coordinates), 4)
                    widths[cut] = upright.xMax - upright.xMin
            self.assertGreater(widths["display"], widths["text"])
