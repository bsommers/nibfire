"""Exercise the CLI as a process, including stderr and exit status."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CommandTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)

    def invoke(self, *args, status=0):
        result = subprocess.run(
            [sys.executable, "-m", "nibfire.cli", *args],
            check=False,
            cwd=self.root,
            text=True,
            capture_output=True,
            timeout=45,
        )
        self.assertEqual(result.returncode, status, (result.stdout, result.stderr))
        return result

    def request(self, *args, status=0):
        result = self.invoke(*args, status=status)
        self.assertEqual(len(result.stdout.splitlines()), 1, result.stdout)
        envelope = json.loads(result.stdout)
        self.assertEqual(envelope["version"], 1)
        self.assertIs(envelope["ok"], status == 0)
        if status:
            self.assertIn(envelope["error"]["code"], result.stderr)
            self.assertIn("details", envelope["error"])
            return envelope["error"]
        return envelope["data"]

    def test_create_inspect_and_build(self):
        created = self.request("--json", "init", "sample")
        inspected = self.request("inspect", "sample", "--json")
        self.assertEqual(created["revision"], inspected["revision"])
        self.assertCountEqual(inspected["styles"], ["text", "display"])
        self.assertTrue(set("HOENARTS").issubset(inspected["coverage"]))
        built = self.request(
            "build",
            "sample",
            "--style",
            "text",
            "--revision",
            inspected["revision"],
            "--json",
        )
        self.assertEqual(built["revision"], inspected["revision"])
        self.request(
            "quality",
            "sample",
            "--style",
            "text",
            "--build-id",
            built["build_id"],
            "--json",
        )
        self.assertEqual(built["manifest"], f"output/{built['build_id']}/manifest.json")
        self.assertTrue((self.root / built["manifest"]).is_file())

        params = (
            "sample",
            "--style",
            "text",
            "--build-id",
            built["build_id"],
            "--json",
        )
        self.assertTrue(self.request("validate", *params)["passed"])
        proof = self.request("specimen", *params)
        self.assertTrue((self.root / proof["location"]).is_file())
        error = self.request("specimen", *params, "--text", "RIVER", status=2)
        self.assertEqual(error["code"], "MISSING_GLYPHS")

    def test_usage_errors_are_json(self):
        for args in (("--json",), ("build", "sample", "--style", "bold", "--json")):
            with self.subTest(args=args):
                error = self.request(*args, status=2)
                self.assertEqual(error["code"], "INVALID_ARGUMENT")

    def test_refuse_overwrite_and_stale_build(self):
        result = self.invoke("init", "sample")
        self.assertIn("revision:", result.stdout)
        duplicate = self.request("init", "sample", "--json", status=3)
        self.assertEqual(duplicate["code"], "ALREADY_EXISTS")
        stale = self.request(
            "--json",
            "build",
            "sample",
            "--style",
            "display",
            "--revision",
            "0" * 64,
            status=3,
        )
        self.assertEqual(stale["code"], "STALE_REVISION")

    def test_missing_project_prints_only_diagnostic(self):
        result = self.invoke("inspect", "missing", status=3)
        self.assertEqual(result.stdout, "")
        self.assertIn("NOT_FOUND", result.stderr)

    def test_confirmed_source_edits(self):
        created = self.request("init", "sample", "--json")
        params = (
            "sample",
            "--json",
            "--revision",
            created["revision"],
            "--changes",
            '[{"path":"/display/stroke/stem_width","value":120}]',
        )
        self.assertEqual(self.request("propose", *params)["diff"][0]["old"], 118)
        self.request("apply", *params, status=2)
        saved = self.request("apply", *params, "--confirm")
        self.assertNotEqual(saved["revision"], created["revision"])
        undo = ("undo", "sample", "--json", "--revision", saved["revision"])
        self.request(*undo, status=2)
        self.request(*undo, "--confirm")
        self.assertEqual(
            self.request("inspect", "sample", "--json")["revision"], created["revision"]
        )

        redo = ("redo", "sample", "--json", "--revision", created["revision"])
        self.request(*redo, status=2)
        self.assertEqual(
            self.request(*redo, "--confirm")["revision"], saved["revision"]
        )

    def test_extended_starter(self):
        created = self.request("init", "sample", "--extended", "--json")
        self.assertEqual(created["coverage"][:95], [chr(n) for n in range(32, 127)])

    def test_family_coverage(self):
        self.assertEqual(self.request("families", "--json")["rillmark"], "Rillmark")
        self.request("init", "study", "--family", "rillmark", "--extended", "--json")
        report = self.request("coverage", "study", "--language", "de", "--json")
        self.assertTrue(report["complete"])
        greek = self.request("coverage", "study", "--language", "el", "--json")
        self.assertEqual((greek["script"], greek["covered"]), ("Grek", 69))
        points = self.request("anchors", "study", "--glyph", "beta", "--json")
        self.assertEqual(set(points["anchors"]["top"]), {"text", "display"})
        self.request("coverage", "study", "--language", "unknown", "--json", status=2)
