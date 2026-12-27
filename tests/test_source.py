import json
import os
import tempfile
import unittest
from pathlib import Path

from font_forge import source
from font_forge.errors import ForgeError


class SourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.directory = self.root / "projects" / "pilot"
        self.rev, self.glyphs, self.styles = source.create(self.root, "pilot")

    def load_error(self, code="INVALID_SOURCE"):
        with self.assertRaises(ForgeError) as ctx:
            source.load(self.root, "pilot")
        self.assertEqual(ctx.exception.code, code)

    def test_repeatable_revision(self):
        self.assertEqual(self.rev, source.load(self.root, "pilot")[0])
        file = self.directory / "glyphs.json"
        file.write_text(json.dumps(self.glyphs, sort_keys=True))
        self.assertEqual(self.rev, source.load(self.root, "pilot")[0])
        text = self.directory / "text.yaml"
        text.write_text(text.read_text().replace("stem_width: 68", "stem_width: 72"))
        self.assertNotEqual(self.rev, source.load(self.root, "pilot")[0])

    def test_bad_names_and_collisions(self):
        for bad in ("CON", "con", "lpt9", "..", "a/b", "a" * 64, "Bad"):
            with self.subTest(bad=bad), self.assertRaises(ForgeError) as ctx:
                source.create(self.root, bad)
            self.assertEqual(ctx.exception.code, "INVALID_ARGUMENT")
        self.directory.rename(self.directory.with_name("PILOT"))
        with self.assertRaises(ForgeError) as ctx:
            source.create(self.root, "pilot")
        self.assertEqual(ctx.exception.code, "ALREADY_EXISTS")

    def test_metadata(self):
        path = self.directory / "glyphs.json"
        for change in (
            {"id": "space"},
            {"unicode": 0xD800},
            {"unicode": 32},
            {"unicode": None},
            {"primitives": []},
            {"extra": True},
        ):
            data = json.loads(json.dumps(self.glyphs))
            data["glyphs"][0].update(change)
            path.write_text(json.dumps(data))
            self.load_error()
        path.write_text('{"schema":1,' + json.dumps(self.glyphs)[1:])
        self.load_error()
        path.write_text("[" * 17 + "]" * 17)
        self.load_error("LIMIT_EXCEEDED")
        path.write_bytes(b" " * (2**20 + 1))
        self.load_error("LIMIT_EXCEEDED")

    def test_restricted_yaml(self):
        path = self.directory / "text.yaml"
        original = path.read_text()
        for bad in (
            "!!int 68",
            "&key 68",
            "*alias",
            ".nan",
            "1 / 2",
            "0",
            "true",
            "[1]",
            "68\n  stem_width: 70",
        ):
            with self.subTest(bad=bad):
                path.write_text(
                    original.replace("stem_width: 68", "stem_width: " + bad)
                )
                self.load_error()
        path.write_text(original + "command: anything\n")
        self.load_error()

    def test_refuse_links_and_fifo(self):
        file = self.directory / "display.yaml"
        original = file.rename(self.root / "save")
        file.symlink_to(original)
        self.load_error("ACCESS_DENIED")
        file.unlink()
        file.hardlink_to(original)
        self.load_error("ACCESS_DENIED")
        file.unlink()
        os.mkfifo(file)
        self.load_error("ACCESS_DENIED")
        moved = self.directory.rename(self.root / "moved")
        self.directory.symlink_to(moved)
        self.load_error("ACCESS_DENIED")
