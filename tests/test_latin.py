"""Regression checks for joined letters, German sharp S and Spanish punctuation."""

import unittest
from tempfile import TemporaryDirectory

from fontTools.ttLib import TTFont

from nibfire import Workspace, engine
from nibfire.latin import CHARACTERS


def _outer_count(glyph):
    """Count clockwise TrueType contours, catching e.g. a detached Æ crossbar."""
    start = outer = 0
    for end in glyph.endPtsOfContours:
        points = glyph.coordinates[start : end + 1]
        area = sum(
            x * ny - nx * y for (x, y), (nx, ny) in zip(points, points[1:] + points[:1])
        )
        outer += area < 0
        start = end + 1
    return outer


class LatinTests(unittest.TestCase):
    def test_extended_latin_in_both_families(self):
        with TemporaryDirectory() as folder, Workspace(folder) as work:
            for family in ("mythic-uncial", "rillmark"):
                project = work.init(family, family=family, extended=True)
                for style in project.styles:
                    with self.subTest(family=family, style=style):
                        cut = work.build_font(family, style, project.revision)
                        path = (work.root / cut.manifest).with_name("font.ttf")
                        engine.shape_text(
                            path.read_bytes(),
                            "Grüße STRAẞE Æsir cœur Œuf L'Haÿ Ÿ São AÇÕES ¡Sí! ¿Qué?",
                            project.coverage,
                        )
                        with TTFont(path) as font:
                            self.check_letters(font)

    def check_letters(self, font):
        cmap = font.getBestCmap()
        glyphs = {c: font["glyf"][cmap[ord(c)]] for c in CHARACTERS}
        self.assertEqual(len({cmap[ord(c)] for c in CHARACTERS}), 14)
        for mark in "¡¿":
            self.assertLess(glyphs[mark].yMin, -100)
            self.assertAlmostEqual(glyphs[mark].yMax, 500, delta=10)
        for sharp_s in "ßẞ":
            self.assertEqual(glyphs[sharp_s].numberOfContours, 1)
        # Each joined form has one outer contour. The capital
        # shares a single counter while the lowercase has two.
        for letter in "ÆŒæœ":
            glyph = glyphs[letter]
            self.assertEqual(glyph.numberOfContours, 2 if letter.isupper() else 3)
            self.assertEqual(_outer_count(glyph), 1, letter)

        # The diagonal and its carved foot must meet without a retraced edge.
        coords = glyphs["Æ"].coordinates
        self.assertEqual(len(set(coords)), len(coords))
