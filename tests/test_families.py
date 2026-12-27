"""Compatibility, isolation and negative cases for starter definitions."""

import json
import tempfile
import unittest

from nibfire import ForgeError, Workspace


class FamilyTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.w = Workspace(folder.name)

    def test_legacy_v03_still_loads(self):
        from nibfire.families import mythic_drawings

        self.w.init("legacy")
        original = mythic_drawings(True)
        original["license"] = "OFL-1.1"
        path = self.w.root / "projects/legacy/glyphs.json"
        path.write_text(json.dumps(original))
        project = self.w.inspect_project("legacy")
        self.assertEqual(len(project.coverage), 140)
        self.assertEqual(
            self.w.coverage("legacy", "de")["missing_characters"], ["ß", "ẞ"]
        )
        self.w.build_font("legacy", "text", project.revision)
        self.assertEqual(json.loads(path.read_text()), original)
        self.assertEqual(
            project.revision,
            "34382e76c97b1b5b6d827cdeae90932b126ba8bcde82e0b3986fbac2950e2e58",
        )

    def test_default_is_mythic(self):
        project = self.w.init("legacy", extended=True)
        other = self.w.init("explicit", family="mythic-uncial", extended=True)
        self.assertEqual(project.revision, other.revision)
        self.assertTrue(self.w.coverage("legacy", "es")["complete"])

    def test_unknown_family_never_writes(self):
        for key in ("../../outside", "unknown", None, []):
            with self.assertRaises(ForgeError) as caught:
                self.w.init("trial", family=key)
            self.assertEqual(caught.exception.code, "INVALID_ARGUMENT")
        self.assertFalse((self.w.root / "projects").exists())

    def test_source_identity_validation(self):
        self.w.init("study", family="rillmark")
        path = self.w.root / "projects/study/glyphs.json"
        original = json.loads(path.read_text())
        self.assertEqual(original["family_id"], "rillmark")
        for key in ("family_id", "license"):
            path.write_text(json.dumps({**original, key: "invalid"}))
            with self.assertRaises(ForgeError) as caught:
                self.w.inspect_project("study")
            self.assertEqual(caught.exception.code, "INVALID_SOURCE")
