"""Exercise review archive creation and rights rejection."""

import json
import tempfile
import unittest
from contextlib import chdir, redirect_stdout
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from fontTools.ttLib import TTFont

from nibfire import ForgeError, Workspace
from nibfire.cli import main
from nibfire.licensing import starter_rights
from nibfire.package import prepare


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
            "license": "OFL-1.1",
            "notices": "Keep this fixture private",
            "revision": self.rev,
        }
        self.rights = folder / "rights.json"

    def test_starter_license_and_webfont_metadata(self):
        project = self.workspace.init("starter", extended=True)
        folder = self.root / "projects/starter"
        rights = folder / "rights.json"
        record = json.loads(rights.read_bytes())
        self.assertEqual(record["license"], "OFL-1.1")
        self.assertEqual(record["revision"], project.revision)
        archive = prepare(self.workspace, "starter", project.revision, rights)
        with ZipFile(self.root / archive.location) as bundle:
            self.assertEqual(bundle.read("OFL.txt"), (folder / "OFL.txt").read_bytes())
            for style in project.styles:
                for ext in ("ttf", "woff2"):
                    with TTFont(BytesIO(bundle.read(f"{style}/font.{ext}"))) as font:
                        names = font["name"]
                        self.assertEqual(names.getDebugName(0), record["notices"])
                        self.assertIn("Open Font License", names.getDebugName(13))
                        self.assertEqual(
                            names.getDebugName(14), "https://openfontlicense.org"
                        )
        rights.write_text(json.dumps({**record, "license": "Apache-2.0"}))
        with self.assertRaisesRegex(ForgeError, "requires OFL"):
            prepare(self.workspace, "starter", project.revision, rights)

    def test_rillmark_keeps_attribution_after_rename(self):
        self.workspace.init("trial", family="rillmark")
        folder = self.root / "projects/trial"
        rights = folder / "rights.json"
        record = json.loads(rights.read_bytes())
        for field in ("creator", "source", "notices"):
            self.assertIn("Rillmark", record[field])
        for style in ("text", "display"):
            path = folder / f"{style}.yaml"
            path.write_text(path.read_text().replace("Rillmark", "New Label"))
        revision = self.workspace.inspect_project("trial").revision
        rights.write_text(json.dumps(starter_rights(revision, "mythic-uncial")))
        with self.assertRaisesRegex(ForgeError, "another starter"):
            prepare(self.workspace, "trial", revision, rights)
        rights.write_text(json.dumps({**record, "revision": revision}))
        package = prepare(self.workspace, "trial", revision, rights)
        with ZipFile(self.root / package.location) as archive:
            notice = record["notices"].encode()
            self.assertIn(notice, archive.read("OFL.txt"))
            self.assertEqual(archive.read("OFL.txt"), (folder / "OFL.txt").read_bytes())
            for style in ("text", "display"):
                manifest = json.loads(archive.read(f"{style}/manifest.json"))
                self.assertEqual(manifest["family_id"], "rillmark")
                self.assertIn("New Label", manifest["family"])
                self.assertIn(notice, archive.read(f"{style}/proof.html"))
                for ext in ("ttf", "woff2"):
                    with TTFont(BytesIO(archive.read(f"{style}/font.{ext}"))) as font:
                        self.assertEqual(
                            font["name"].getDebugName(0), record["notices"]
                        )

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
            self.assertIn(b"SIL OPEN FONT LICENSE Version 1.1", archive.read("OFL.txt"))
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
