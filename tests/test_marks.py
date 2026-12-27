"""Verify UFO anchor locations and compiled Latin and Greek shaping."""

import unittest
from io import BytesIO
from tempfile import TemporaryDirectory
from unicodedata import normalize

import ufoLib2
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from nibfire import Workspace
from nibfire.characters import glyph_name
from nibfire.marks import CHARACTERS


def shape(font, text):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    return [
        (info.codepoint, pos.x_advance, pos.x_offset, pos.y_offset)
        for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions, strict=True)
    ]


class MarkTests(unittest.TestCase):
    def test_anchors_and_shaping(self):
        with TemporaryDirectory() as directory, Workspace(directory) as workspace:
            for family in ("mythic-uncial", "rillmark"):
                project = workspace.init(family, family=family, extended=True)
                for style in project.styles:
                    with self.subTest(family=family, style=style):
                        cut = workspace.build_font(family, style, project.revision)
                        folder = (workspace.root / cut.manifest).parent
                        ufo = ufoLib2.Font.open(folder / "font.ufo", lazy=False)
                        self.check_anchors(ufo)
                        data = (folder / "font.ttf").read_bytes()
                        with TTFont(BytesIO(data)) as tt:
                            self.check_layout(tt, hb.Font(hb.Face(data)))

    def check_anchors(self, ufo):
        for letter in ("x", "β"):
            glyph = ufo[glyph_name(letter)]
            anchors = {a.name: a for a in glyph.anchors}
            self.assertGreater(anchors["top"].y, glyph.getBounds().yMax)
            self.assertAlmostEqual(anchors["bottom"].y, glyph.getBounds().yMin, delta=1)
        for mark in CHARACTERS:
            glyph = ufo[glyph_name(mark)]
            self.assertEqual(glyph.width, 0)
            side = "bottom" if mark == "\u0327" else "top"
            self.assertEqual({a.name for a in glyph.anchors}, {side, "_" + side})

    def check_layout(self, tt, font):
        for tag, expected in (("GSUB", {"ccmp"}), ("GPOS", {"mark", "mkmk"})):
            records = tt[tag].table.FeatureList.FeatureRecord
            self.assertTrue(expected <= {record.FeatureTag for record in records})
        cmap = tt.getBestCmap()
        for codepoint, name in cmap.items():
            char = chr(codepoint)
            decomposed = normalize("NFD", char)
            if len(decomposed) > 1:
                expected = [(tt.getGlyphID(name), tt["hmtx"][name][0], 0, 0)]
                self.assertEqual(shape(font, decomposed), expected, char)
        for letter in ("x", "β"):
            glyph = tt["glyf"][cmap[ord(letter)]]
            (base,) = shape(font, letter)
            for mark in CHARACTERS:
                first, second = shape(font, letter + mark)
                self.assertEqual(first, base)
                gid, width, dx, dy = second
                self.assertEqual(width, 0)
                self.assertEqual(gid, tt.getGlyphID(cmap[ord(mark)]))
                mark_ink = tt["glyf"][cmap[ord(mark)]]
                self.assertAlmostEqual(
                    base[1] + dx + (mark_ink.xMin + mark_ink.xMax) / 2,
                    (glyph.xMin + glyph.xMax) / 2,
                    delta=3,
                )
                if mark == "\u0327":
                    self.assertLess(mark_ink.yMin + dy, glyph.yMin)
                    self.assertGreaterEqual(mark_ink.yMax + dy, glyph.yMin)
                else:
                    self.assertGreater(mark_ink.yMin + dy, glyph.yMax)

            # No precomposed sequence exists here. Both lookups must operate.
            _, first, second = shape(font, letter + "\u0301\u0308")
            self.assertEqual(first[1:3], second[1:3])
            self.assertGreater(
                tt["glyf"][cmap[0x0308]].yMin + second[3],
                tt["glyf"][cmap[0x0301]].yMax + first[3],
            )
