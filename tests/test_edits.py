import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from font_forge import edits, source
from font_forge.errors import ForgeError


class EditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.rev = source.create(self.root, "pilot")[0]
        self.base = (self.root, "pilot", self.rev)
        self.changes = [{"path": "/display/stroke/stem_width", "value": 120}]
        self.directory = self.root / "projects/pilot"

    def test_review_and_undo(self):
        file = self.directory / "display.yaml"
        file.write_bytes(b"# comment\n" + file.read_bytes())
        original = file.read_bytes()
        proposal = edits.propose_change(*self.base, self.changes)
        self.assertEqual(proposal.diff[0]["old"], 118)
        self.assertEqual(proposal.affected_styles, ["display"])
        self.assertEqual(original, file.read_bytes())
        result = edits.apply_change(*self.base, self.changes)
        self.assertEqual(result.undo_reference, self.rev)
        self.assertEqual(result.revision, source.load(self.root, "pilot")[0])
        restored = edits.undo(self.root, "pilot", result.revision)
        self.assertEqual(restored.revision, self.rev)
        self.assertEqual(original, file.read_bytes())

    def test_kerning(self):
        revision, _, _ = source.create(self.root, "latin", extended=True)
        args = self.root, "latin", revision
        with self.assertRaises(ForgeError):
            edits.apply_change(*args, [{"path": "/kerning/AV", "value": -999}])
        edits.apply_change(*args, [{"path": "/kerning/AV", "value": -54}])
        self.assertEqual(source.load(self.root, "latin")[1]["kerning"]["AV"], -54)

    def test_shared_geometry(self):
        changes = [{"path": "/glyphs/H/bridge/y", "value": 350}]
        proposal = edits.propose_change(*self.base, changes)
        self.assertEqual(proposal.affected_styles, ["text", "display"])
        self.assertNotEqual(edits.apply_change(*self.base, changes).revision, self.rev)

    def test_cubic_coordinates(self):
        changes = [
            {"path": "/glyphs/R/bowl/start/0", "value": 102},
            {"path": "/glyphs/R/bowl/segments/2/2/0", "value": 102},
            {"path": "/glyphs/R/bowl/segments/0/0/1", "value": 704},
        ]
        proposal = edits.propose_change(*self.base, changes)
        self.assertEqual([d["old"] for d in proposal.diff], [100, 100, 700])
        self.assertEqual(proposal.affected_styles, ["text", "display"])
        saved = edits.apply_change(*self.base, changes)
        _, drawing, _ = source.load(self.root, "pilot")
        letter = next(g for g in drawing["glyphs"] if g["id"] == "R")
        bowl = next(p for p in letter["primitives"] if p["id"] == "bowl")
        self.assertEqual(bowl["start"], [102, 700])
        self.assertEqual(bowl["segments"][-1][-1], bowl["start"])
        self.assertEqual(bowl["segments"][0][0], [261, 704])
        self.assertEqual(
            edits.undo(self.root, "pilot", saved.revision).revision, self.rev
        )

    def test_stroke_line_has_only_an_endpoint(self):
        path = self.directory / "glyphs.json"
        data = json.loads(path.read_bytes())
        letter = next(g for g in data["glyphs"] if g["id"] == "H")
        bar = next(p for p in letter["primitives"] if p["id"] == "bridge")
        bar.clear()
        bar.update(
            id="bridge", type="stroke", start=[110, 336], segments=[[[510, 336]]]
        )
        path.write_text(json.dumps(data))
        revision = source.load(self.root, "pilot")[0]
        for index in (1, 2):
            with self.assertRaises(ForgeError) as ctx:
                edits.propose_change(
                    self.root,
                    "pilot",
                    revision,
                    [{"path": f"/glyphs/H/bridge/segments/0/{index}/1", "value": 350}],
                )
            self.assertEqual(ctx.exception.code, "INVALID_ARGUMENT")
        result = edits.apply_change(
            self.root,
            "pilot",
            revision,
            [{"path": "/glyphs/H/bridge/segments/0/0/1", "value": 350}],
        )
        self.assertNotEqual(result.revision, revision)

    def test_only_explicit_coordinate_indices(self):
        for suffix in (
            "start",
            "start/2",
            "start/-1",
            "start/01",
            "start/0/1",
            "segments/0",
            "segments/0/0",
            "segments/0/0/0/0",
            "segments/0/3/0",
            "segments/3/0/0",
            "segments/0/0/2",
            "segments/-1/0/1",
            "segments/0/-1/0",
            "segments/0/0/-1",
            "segments/00/0/0",
            "segments/+1/0/0",
            "segments/0//0",
            "segments/０/0/0",
            "segments/0/0/0.0",
            "hole/0",
        ):
            changes = [{"path": "/glyphs/R/bowl/" + suffix, "value": 102}]
            with self.subTest(suffix=suffix), self.assertRaises(ForgeError) as ctx:
                edits.apply_change(*self.base, changes)
            self.assertEqual(ctx.exception.code, "INVALID_ARGUMENT")
        with self.assertRaises(ForgeError) as ctx:
            edits.apply_change(
                *self.base, [{"path": "/glyphs/R/bowl/start/0", "value": 102}]
            )
        self.assertEqual(ctx.exception.code, "INVALID_SOURCE")
        self.assertEqual(source.load(self.root, "pilot")[0], self.rev)

    def test_reject_bad_input_atomically(self):
        for bad in (
            [],
            self.changes * 2,
            self.changes + [{"path": "/text/stroke/stem_width", "value": 78}],
            [{"path": "/glyphs/H/bridge/y", "value": 100000}],
            [{"path": "/glyphs/O/bowl/rx", "value": 1}],
            [{"path": "/text/stroke/stem_width", "value": 0}],
            [{"path": "/text/stroke/stem_width", "value": True}],
            [{"path": "/text/stroke/stem_width", "value": float("nan")}],
            [{"path": "/text/../schema", "value": 2}],
        ):
            with self.subTest(bad=bad), self.assertRaises(ForgeError):
                edits.apply_change(*self.base, bad)
            self.assertEqual(self.rev, source.load(self.root, "pilot")[0])

    def test_two_competing_saves(self):
        def save(width):
            try:
                edits.apply_change(
                    *self.base, [{"path": "/text/stroke/stem_width", "value": width}]
                )
            except ForgeError as error:
                return error.code
            return "saved"

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(save, [75, 78]), ["saved", "STALE_REVISION"])

    def test_interrupted_save(self):
        replace = edits._replace

        def fail(fd, filename, data):
            if filename == "display.yaml":
                raise OSError("interrupted")
            replace(fd, filename, data)

        with patch.object(edits, "_replace", fail), self.assertRaises(ForgeError):
            edits.apply_change(*self.base, self.changes)
        self.assertEqual(source.load(self.root, "pilot")[0], self.rev)
        with self.assertRaises(ForgeError) as ctx:
            edits.undo(*self.base)
        self.assertEqual(ctx.exception.code, "NOT_FOUND")
