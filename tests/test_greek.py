"""Exercise monotonic Greek mappings, drawing independence and accent clearance."""

import unittest
from tempfile import TemporaryDirectory
from unicodedata import normalize

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from nibfire import Workspace
from nibfire.families import FAMILIES
from nibfire.greek import CHARACTERS, LETTERS, extend


class GreekTests(unittest.TestCase):
    def test_alphabet_and_independent_drawings(self):
        alphabet = "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ"
        expected = alphabet + alphabet.lower() + "ςΆΈΉΊΌΎΏάέήίόύώΪΫϊϋΐΰ"
        self.assertCountEqual(LETTERS, expected)
        self.assertCountEqual(CHARACTERS, expected + "\u037e\u0387\u00b7")
        for family, definition in FAMILIES.items():
            doc = definition.drawings(True)
            extend(doc, family)
            parts = {
                chr(g["unicode"]): g["primitives"]
                for g in doc["glyphs"]
                if g["unicode"] is not None
            }
            for latin, greek in (("A", "Α"), ("O", "Ο"), (";", ";"), ("·", "·")):
                self.assertEqual(parts[latin], parts[greek])
                self.assertIsNot(parts[latin][0], parts[greek][0])
            self.assertNotEqual(parts["σ"], parts["ς"])
            self.assertLess(doc["kerning"]["ΛΤ"], 0)

    def test_mark_clearance_and_shaping(self):
        with TemporaryDirectory() as root, Workspace(root) as workspace:
            for family in workspace.families():
                project = workspace.init(family, family=family, extended=True)
                for style in project.styles:
                    with self.subTest(family=family, style=style):
                        cut = workspace.build_font(family, style)
                        path = (workspace.root / cut.manifest).with_name("font.ttf")
                        with TTFont(path) as binary:
                            cmap = binary.getBestCmap()
                            for original, equivalent in ((";", ";"), ("·", "·")):
                                a, b = (cmap[ord(c)] for c in (original, equivalent))
                                self.assertEqual(binary["hmtx"][a], binary["hmtx"][b])
                                self.assertEqual(
                                    binary["glyf"][a].coordinates,
                                    binary["glyf"][b].coordinates,
                                )
                            counts = {
                                char: binary["glyf"][cmap[ord(char)]].numberOfContours
                                for char in CHARACTERS
                            }
                            self.assertTrue(all(n > 0 for n in counts.values()))
                            for letter in LETTERS:
                                base, *marks = normalize("NFD", letter)
                                if marks:
                                    # Diaeresis contributes two dots, tonos one stroke.
                                    extra = len(marks) + marks.count("\u0308")
                                    self.assertEqual(
                                        counts[letter], counts[base] + extra, letter
                                    )

                        font = hb.Font(hb.Face(path.read_bytes()))
                        text = "Άνοιξη στην Αθήνα, ΐ ΰ καΐκι κόσμος"
                        ids = _shape(font, text)
                        self.assertNotIn(0, ids)
                        self.assertEqual(ids, _shape(font, normalize("NFD", text)))


def _shape(font, sample):
    buf = hb.Buffer()
    buf.add_str(sample)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [g.codepoint for g in buf.glyph_infos]
