"""Loopback security and end-to-end proof desk checks."""

import base64
import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from nibfire.web import Desk


class DeskTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.server = Desk(Path(folder.name))
        worker = threading.Thread(target=self.server.serve_forever, args=(0.01,))
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.token = self.server.launch

    def request(self, action, *, status=200, headers=None, **args):
        client = HTTPConnection(self.server.host, timeout=120)
        self.addCleanup(client.close)
        payload = json.dumps({"action": action, **args})
        default = {
            "X-Forge-Token": self.token,
            "Origin": f"http://{self.server.host}",
            "Content-Type": "application/json",
        }
        client.request("POST", "/api", payload, default | (headers or {}))
        response = client.getresponse()
        data = json.loads(response.read())
        self.assertEqual(response.status, status, data.get("error"))
        self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
        return data

    def connect(self):
        self.token = self.request("connect")["token"]

    def test_assets_only(self):
        for url, expected in (
            ("/", 200),
            ("/desk.js", 200),
            ("/desk.css", 200),
            ("/../source.py", 404),
        ):
            with self.subTest(url=url):
                client = HTTPConnection(self.server.host, timeout=5)
                self.addCleanup(client.close)
                client.request("GET", url)
                response = client.getresponse()
                self.assertEqual(response.status, expected)
                self.assertIn(
                    "frame-ancestors 'none'",
                    response.getheader("Content-Security-Policy"),
                )
                self.assertNotIn(self.token.encode(), response.read())

    def test_local_session(self):
        self.request("list", status=403)
        launch = self.token
        self.connect()
        for header in (
            {"Origin": "https://example.org"},
            {"Origin": "null"},
            {"Host": "example.org"},
            {"X-Forge-Token": launch},
            {"X-Forge-Token": ""},
        ):
            self.request("list", status=403, headers=header)
        self.request("connect", status=403, headers={"X-Forge-Token": launch})
        catalog = self.request("list")
        self.assertEqual(catalog["projects"], [])
        self.assertEqual(catalog["families"]["rillmark"], "Rillmark")
        self.server.until = 0
        self.request("list", status=403)

    def test_family_choice(self):
        self.connect()
        data = self.request("init", project="study", family="rillmark", extended=True)
        self.assertIn("ñ", data["coverage"])
        state = self.request("inspect", project="study")
        self.assertEqual(state["styles"]["text"]["family"], "Rillmark")
        profiles = {item["language"]: item for item in state["profiles"]}
        self.assertTrue(profiles["de"]["complete"])
        self.assertEqual(profiles["el"]["covered"], 69)
        self.assertIn("text", state["anchors"]["beta"]["top"])
        changes = [{"path": "/anchors/beta/top", "value": [321, 805]}]
        self.request(
            "apply",
            project="study",
            revision=state["revision"],
            changes=changes,
            confirm=True,
        )
        saved = self.request("inspect", project="study")
        self.assertEqual(saved["anchors"]["beta"]["top"]["override"], [321, 805])

    def test_review_and_compare(self):
        self.connect()
        project = "mythic-uncial"
        init = self.request("init", project=project)
        state = self.request("inspect", project=project)
        self.assertEqual(init["revision"], state["revision"])
        args = {"project": project, "revision": state["revision"]}
        result = self.request("proof", text="HERO STONE", **args)
        self.assertEqual(result["revision"], state["revision"])
        self.assertEqual(set(result["cuts"]), {"text", "display"})
        for cut in result["cuts"].values():
            self.assertTrue(
                base64.b64decode(cut["ttf"]).startswith(b"\x00\x01\x00\x00")
            )

        changes = [{"path": "/glyphs/H/bridge/y", "value": 350}]
        proposal = self.request("propose", changes=changes, **args)
        self.assertEqual(proposal["diff"][0]["old"], 336)
        self.request("apply", changes=changes, status=400, **args)
        saved = self.request("apply", changes=changes, confirm=True, **args)
        self.assertNotEqual(saved["revision"], state["revision"])
        self.request("undo", confirm=True, status=400, **args)
        restored = self.request(
            "undo", project=project, revision=saved["revision"], confirm=True
        )
        self.assertEqual(restored["revision"], state["revision"])
        self.request("redo", status=400, **args)
        self.assertEqual(
            self.request("redo", confirm=True, **args)["revision"], saved["revision"]
        )
