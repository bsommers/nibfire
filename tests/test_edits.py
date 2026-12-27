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

    def test_shared_geometry(self):
        changes = [{"path": "/glyphs/H/bridge/y", "value": 350}]
        proposal = edits.propose_change(*self.base, changes)
        self.assertEqual(proposal.affected_styles, ["text", "display"])
        self.assertNotEqual(edits.apply_change(*self.base, changes).revision, self.rev)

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
