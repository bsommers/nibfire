import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from nibfire import edits, source
from nibfire.errors import ForgeError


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

    def test_persistent_history_repeated_revisions_and_branch(self):
        revisions = [self.rev]
        for value in (120, 122, 120, 126):
            saved = edits.apply_change(
                self.root,
                "pilot",
                revisions[-1],
                [{"path": "/display/stroke/stem_width", "value": value}],
            )
            revisions.append(saved.revision)
        self.assertEqual(revisions[1], revisions[3])
        for i in range(4, 0, -1):
            restored = edits.undo(self.root, "pilot", revisions[i])
            self.assertEqual(restored.revision, revisions[i - 1])
        with self.assertRaises(ForgeError) as ctx:
            edits.undo(*self.base)
        self.assertEqual(ctx.exception.code, "NOT_FOUND")
        for i in range(4):
            restored = edits.redo(self.root, "pilot", revisions[i])
            self.assertEqual(restored.revision, revisions[i + 1])
        restored = edits.undo(self.root, "pilot", revisions[-1])
        branch = edits.apply_change(
            self.root,
            "pilot",
            restored.revision,
            [{"path": "/text/stroke/stem_width", "value": 70}],
        )
        with self.assertRaises(ForgeError) as ctx:
            edits.redo(self.root, "pilot", branch.revision)
        self.assertEqual(ctx.exception.code, "NOT_FOUND")
        self.assertEqual(
            edits.undo(self.root, "pilot", branch.revision).revision, revisions[-2]
        )
        self.assertEqual(
            edits.undo(self.root, "pilot", revisions[-2]).revision, revisions[-3]
        )

    def test_preserve_matching_legacy_undo(self):
        file = self.directory / "display.yaml"
        backup = file.read_bytes()
        file.write_bytes(backup.replace(b"stem_width: 118", b"stem_width: 120"))
        current = source.load(self.root, "pilot")[0]
        legacy = self.directory / (".undo-" + current)
        legacy.write_bytes(f"{self.rev}\ndisplay.yaml\n".encode() + backup)
        self.assertEqual(edits.undo(self.root, "pilot", current).revision, self.rev)
        self.assertEqual(edits.redo(*self.base).revision, current)

    def test_history_after_interrupted_undo_and_tampering(self):
        saved = edits.apply_change(*self.base, self.changes)
        args = (self.root, "pilot", saved.revision)
        replace = edits._replace

        def fail(fd, filename, data):
            if filename == "display.yaml":
                raise OSError("simulated interruption")
            replace(fd, filename, data)

        with patch.object(edits, "_replace", fail), self.assertRaises(ForgeError):
            edits.undo(*args)
        self.assertEqual(source.load(self.root, "pilot")[0], saved.revision)
        self.assertEqual(edits.undo(*args).revision, self.rev)
        with self.assertRaises(ForgeError) as ctx:
            edits.redo(*args)
        self.assertEqual(ctx.exception.code, "STALE_REVISION")
        heads = json.loads((self.directory / ".undo-history").read_bytes())
        node = self.directory / (".undo-node-" + heads[self.rev]["redo"])
        node.write_bytes(b"corrupt")
        with self.assertRaises(ForgeError) as ctx:
            edits.redo(*self.base)
        self.assertEqual(ctx.exception.code, "INVALID_SOURCE")
        self.assertEqual(source.load(self.root, "pilot")[0], self.rev)

    def test_preview_and_apply_component(self):
        changes = [
            {"path": "/components/Q", "value": [{"glyph": "O", "dx": 0, "dy": 0}]},
            {
                "path": "/drawing/Q",
                "value": [
                    {
                        "id": "tail",
                        "type": "diagonal",
                        "x0": 400,
                        "y0": 160,
                        "x1": 600,
                        "y1": -50,
                    }
                ],
            },
        ]
        before = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        expected, document, _ = edits.preview(*self.base, changes)
        self.assertEqual(document["glyphs"][-1]["unicode"], ord("Q"))
        self.assertEqual(len(source.resolve(document)["glyphs"][-1]["primitives"]), 2)
        self.assertEqual(
            before, {p.name: p.read_bytes() for p in self.directory.iterdir()}
        )
        self.assertEqual(edits.apply_change(*self.base, changes).revision, expected)
        self.assertEqual(source.load(self.root, "pilot")[1], document)
        with self.assertRaises(ForgeError) as ctx:
            edits.preview(*self.base, changes)
        self.assertEqual(ctx.exception.code, "STALE_REVISION")
        self.assertEqual(edits.undo(self.root, "pilot", expected).revision, self.rev)
        self.assertEqual(edits.redo(*self.base).revision, expected)

    def test_drawing_and_component_rejections(self):
        ref = [{"glyph": "O", "dx": 0, "dy": 0}]
        for changes in (
            [
                {
                    "path": "/components/Q",
                    "value": [{"glyph": "Ghost", "dx": 0, "dy": 0}],
                }
            ],
            [{"path": "/components/Q", "value": [{"glyph": "Q", "dx": 0, "dy": 0}]}],
            [{"path": "/components/Q", "value": [{"glyph": "O", "dx": 0, "dy": True}]}],
            [{"path": "/components/Q", "value": [{"glyph": "O", "dx": 2001, "dy": 0}]}],
            [{"path": "/components/Q", "value": ref * 33}],
            [{"path": "/components/unknown", "value": ref}],
            [{"path": "/drawing/H", "value": []}],
            [{"path": "/drawing/Q", "value": [{"id": "foo", "type": "unknown"}]}],
            [
                {
                    "path": "/drawing/H",
                    "value": [
                        {"id": "left", "type": "stem", "x": 105, "y0": 0, "y1": 700}
                    ],
                },
                {"path": "/glyphs/H/left/x", "value": 108},
            ],
        ):
            with self.subTest(changes=changes), self.assertRaises(ForgeError):
                edits.apply_change(*self.base, changes)
        self.assertEqual(source.load(self.root, "pilot")[0], self.rev)
