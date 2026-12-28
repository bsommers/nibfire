"""Rebuild the independent sample in isolation and compare both export formats."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class KeelthornStudy(unittest.TestCase):
    def test_family_round_trip(self):
        source = Path(__file__).resolve().parents[1] / "examples/keelthorn"
        with tempfile.TemporaryDirectory() as work:
            for script in ["build.py", "verify.py"]:
                result = subprocess.run(
                    [sys.executable, str(source / script), "output/keelthorn"]
                    if script == "verify.py"
                    else [sys.executable, str(source / script)],
                    check=False,
                    cwd=work,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
