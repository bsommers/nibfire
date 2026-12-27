"""Compare compiled reference cuts and exercise the failure paths."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from nibfire import ForgeError, Workspace
from nibfire.quality import bakery, compare, render

SAMPLE = "AVATAR To Wa Yo Élan café"


class QualityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.w = Workspace(directory.name)
        self.project = self.w.init("study", extended=True)

    def test_pixel_regressions(self):
        build = self.w.build_font("study", "text")
        evidence = self.w.quality(
            "study", "text", build.build_id, baseline=build.build_id, text=SAMPLE
        )
        self.assertEqual([m["changed_pixels"] for m in evidence.samples], [0] * 4)
        self.w.apply_change(
            "study",
            self.project.revision,
            [{"path": "/text/stroke/stem_width", "value": 82}],
        )
        changed = self.w.build_font("study", "text")
        with self.assertRaises(ForgeError) as raised:
            self.w.quality(
                "study", "text", changed.build_id, baseline=build.build_id, text=SAMPLE
            )
        self.assertEqual(raised.exception.code, "VALIDATION_FAILED")
        report = self.w.root / raised.exception.details["location"]
        self.assertFalse(json.loads(report.read_text())["passed"])
        self.assertTrue(report.with_name("difference-72.png").exists())
        with self.assertRaises(ForgeError):
            self.w.quality("study", "display", build.build_id)
        with self.assertRaises(ForgeError):
            self.w.quality("study", "text", build.build_id, text="Ж")

    def test_reference_rasters(self):
        for family, prefix in [("mythic-uncial", ""), ("rillmark", "rillmark-")]:
            project = self.w.init(family, family=family, extended=True)
            for style in project.styles:
                build = self.w.build_font(family, style)
                data = (self.w.root / build.manifest).with_name("font.ttf").read_bytes()
                for size in (14, 72):
                    current = render(data, SAMPLE, size)
                    path = (
                        Path(__file__).parent
                        / "fixtures"
                        / f"{prefix}{style}-{size}.png"
                    )
                    with Image.open(path) as expected:
                        self.assertEqual(expected.size, current.size)
                        self.assertEqual(compare(expected, current)[0], 0, path.name)

    def test_bakery_unavailable(self):
        with (
            patch("nibfire.quality.find_spec", return_value=None),
            self.assertRaises(ForgeError) as err,
        ):
            bakery(b"")
        self.assertEqual(err.exception.code, "NOT_FOUND")

    def test_failed_bakery_report(self):
        def failed(*args, **kwargs):
            (kwargs["cwd"] / "report.json").write_text('{"result":{"FAIL":1,"PASS":5}}')
            return __import__("subprocess").CompletedProcess([], 1)

        with (
            patch("nibfire.quality.find_spec", return_value=True),
            patch("nibfire.quality.subprocess.run", side_effect=failed),
        ):
            self.assertFalse(bakery(b"")[1])
