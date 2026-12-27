"""Exercise review archive creation and rights rejection."""

import json
import tempfile
import unittest
from contextlib import chdir, redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from font_forge import ForgeError, Workspace
from font_forge.cli import main
from font_forge.package import prepare


class PackageTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.workspace = self.enterContext(Workspace(self.root))
        self.workspace.init("second-family")
        folder = self.root / "projects/second-family"
        for style in ("text", "display"):
            path = folder / f"{style}.yaml"
            path.write_text(path.read_text().replace("Mythic Uncial", "Test Family"))
        self.rev = self.workspace.inspect_project("second-family").revision
        self.record = {
            "creator": "Test author",
            "source": "Original test drawings",
            "permission": "Local test only",
            "license": "LicenseRef-Test",
            "notices": "Keep this fixture private",
            "revision": self.rev,
        }
        self.rights = folder / "rights.json"

    def test_reproducible_second_family(self):
        self.rights.write_text(json.dumps(self.record))
        stream = StringIO()
        with chdir(self.root), redirect_stdout(stream):
            status = main(
                [
                    "package",
                    "second-family",
                    "--revision",
                    self.rev,
                    "--rights",
                    "projects/second-family/rights.json",
                    "--json",
                ]
            )
        self.assertEqual(status, 0, stream.getvalue())
        data = json.loads(stream.getvalue())["data"]
        target = self.root / data["location"]
        payload = target.read_bytes()
        self.assertEqual(sha256(payload).hexdigest(), data["sha256"])
        with ZipFile(target) as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(json.loads(archive.read("rights.json")), self.record)
            names = sorted(set(archive.namelist()) - {"SHA256SUMS"})
            expected = "".join(
                f"{sha256(archive.read(name)).hexdigest()}  {name}\n" for name in names
            )
            self.assertEqual(archive.read("SHA256SUMS").decode(), expected)
            for cut, family in (
                ("text", "Test Family"),
                ("display", "Test Family Display"),
            ):
                manifest = archive.read(f"{cut}/manifest.json")
                self.assertEqual(json.loads(manifest)["family"], family)
                self.assertEqual(sha256(manifest).hexdigest(), data["builds"][cut])
                self.assertTrue(archive.read(f"{cut}/font.woff2").startswith(b"wOF2"))
                self.assertTrue(
                    archive.read(f"{cut}/font.ttf").startswith(b"\0\x01\0\0")
                )
                self.assertIn(b"HERO STONE", archive.read(f"{cut}/proof.html"))
                self.assertTrue(
                    json.loads(archive.read(f"{cut}/validation.json"))["passed"]
                )
        second = prepare(self.workspace, "second-family", self.rev, self.rights)
        self.assertEqual(second.sha256, data["sha256"])
        self.assertEqual(target.read_bytes(), payload)

    def test_missing_or_stale_rights_prevent_compilation(self):
        with patch.object(self.workspace, "build_font") as build:
            with self.assertRaises(ForgeError):
                prepare(self.workspace, "second-family", self.rev, self.rights)
            for key in self.record:
                invalid = dict(self.record)
                del invalid[key]
                self.rights.write_text(json.dumps(invalid))
                with self.subTest(key=key), self.assertRaises(ForgeError):
                    prepare(self.workspace, "second-family", self.rev, self.rights)
            self.rights.write_text(
                json.dumps(
                    {**self.record, "license": "REPLACE_WITH_FONT_LICENSE_IDENTIFIER"}
                )
            )
            with self.assertRaises(ForgeError):
                prepare(self.workspace, "second-family", self.rev, self.rights)
            self.rights.write_text(json.dumps({**self.record, "revision": "stale"}))
            with self.assertRaises(ForgeError) as caught:
                prepare(self.workspace, "second-family", self.rev, self.rights)
            self.assertEqual(caught.exception.code, "STALE_REVISION")
            linked = self.root / "linked.json"
            linked.symlink_to(self.rights)
            with self.assertRaises(ForgeError) as denied:
                prepare(self.workspace, "second-family", self.rev, linked)
            self.assertEqual(denied.exception.code, "ACCESS_DENIED")
            build.assert_not_called()
        self.assertFalse((self.root / "output").exists())
