"""Rebuild the independent sample in isolation and compare both export formats."""

import base64
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile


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

            output = Path(work) / "output/keelthorn"
            shutil.copyfile(source.parents[1] / "LICENSE", Path(work) / "LICENSE")
            # Exercise packaging without requiring Inkscape in the test suite.
            plate = output / "Keelthorn-Family.svg"
            plate.write_text("<svg/>")
            shutil.copyfile(source / "Keelthorn-Family.png", plate.with_suffix(".png"))

            def kit():
                subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        (
                            "import sys; sys.path.insert(0, sys.argv[1]); "
                            "import family; family.sampler(); family.package()"
                        ),
                        str(source),
                    ],
                    cwd=work,
                    check=True,
                    timeout=30,
                )
                return output / "Keelthorn.zip"

            archive = kit()
            original = archive.read_bytes()
            os.utime(plate, (946684800, 946684800))
            plate.chmod(0o600)
            self.assertEqual(original, kit().read_bytes())
            with ZipFile(archive) as bundle:
                for name in ("LICENSE", "OFL.txt"):
                    self.assertEqual(
                        bundle.read(name),
                        (
                            Path(work) / name if name == "LICENSE" else source / name
                        ).read_bytes(),
                    )
                html = bundle.read("Keelthorn.html")
                expected = []
                for cut in ("Regular", "Iron", "Elder", "Storm"):
                    for ext in ("ttf", "woff2"):
                        name = f"Keelthorn-{cut}.{ext}"
                        data = bundle.read(name)
                        self.assertEqual(data, (output / name).read_bytes())
                        expected.append(f"{hashlib.sha256(data).hexdigest()}  {name}")
                        if ext == "woff2":
                            self.assertIn(base64.b64encode(data), html)
                self.assertEqual(
                    bundle.read("SHA256SUMS").decode().splitlines(), expected
                )

            (output / "Keelthorn-Iron.ttf").write_bytes(
                (output / "Keelthorn-Regular.ttf").read_bytes()
            )
            failed = subprocess.run(
                [sys.executable, str(source / "verify.py"), str(output)],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(failed.returncode, 1)
            self.assertIn("differs from filename", failed.stderr)
