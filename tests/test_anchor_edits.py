"""Check both the review contract and compiled mark positioning."""

import json
import tempfile
import unittest

import uharfbuzz as hb

from nibfire import ForgeError, Workspace, engine, source


class AnchorEdits(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.w = Workspace(folder.name)
        self.project = self.w.init("study", extended=True)
        self.revision = self.project.revision

    def edit(self, value, path="/anchors/x/top"):
        return [{"path": path, "value": value}]

    def test_change_position_and_restore_automatic(self):
        changes = self.edit([310, 620])
        proposal = self.w.propose_change("study", self.revision, changes)
        self.assertIsNone(proposal.diff[0]["old"])
        self.assertEqual(proposal.affected_styles, ["text", "display"])
        self.assertEqual(self.w.inspect_project("study"), self.project)
        saved = self.w.apply_change("study", self.revision, changes)
        self.assertEqual(self.w.undo("study", saved.revision).revision, self.revision)
        self.assertEqual(self.w.redo("study", self.revision).revision, saved.revision)
        _, document, styles = source.load(self.w.root, "study")
        for recipe in styles.values():
            anchors = engine.make_ufo(document, recipe)["x"].anchors
            self.assertIn(("top", 310, 620), [(a.name, a.x, a.y) for a in anchors])
        restored = self.w.apply_change("study", saved.revision, self.edit(None))
        self.assertEqual(restored.revision, self.revision)

    def test_compiled_layout_respects_both_attachment_points(self):
        changes = self.edit([320, 704], "/anchors/beta/top") + self.edit(
            [17, 599], "/anchors/acutecomb/_top"
        )
        changes.append(
            {"path": "/components/Q", "value": [{"glyph": "O", "dx": 50, "dy": 0}]}
        )
        saved = self.w.apply_change("study", self.revision, changes)
        for style in self.project.styles:
            build = self.w.build_font("study", style, saved.revision)
            data = (self.w.root / build.manifest).with_name("font.ttf").read_bytes()
            buf = hb.Buffer()
            buf.add_str("β\u0301")
            buf.guess_segment_properties()
            hb.shape(hb.Font(hb.Face(data)), buf)
            base, accent = buf.glyph_positions
            self.assertEqual(
                (base.x_advance + accent.x_offset, accent.y_offset), (303, 105)
            )

    def test_reject_bad_overrides_and_source(self):
        for change in [
            self.edit(v) for v in (None, [], [False, 1], [2, 3.5], [1, 4097], "auto")
        ] + [
            self.edit([1, 2], path)
            for path in (
                "/anchors/x/_top",
                "/anchors/acutecomb/bottom",
                "/anchors/zero/top",
                "/anchors/unknown/top",
            )
        ]:
            with self.assertRaises(ForgeError):
                self.w.apply_change("study", self.revision, change)
        self.assertEqual(self.w.inspect_project("study"), self.project)
        path = self.w.root / "projects/study/glyphs.json"
        data = json.loads(path.read_text())
        data["glyphs"][0]["anchors"] = {"top": [False, 2]}
        path.write_text(json.dumps(data))
        with self.assertRaises(ForgeError):
            self.w.inspect_project("study")
