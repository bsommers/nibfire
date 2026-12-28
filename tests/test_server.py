"""End-to-end discovery and invocation through a real MCP stdio child."""

import asyncio
import sys
import tempfile
import unittest
from base64 import b64decode
from io import BytesIO
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image

from nibfire import Workspace


class StdioServerTests(unittest.TestCase):
    def test_review_session(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with Workspace(root) as workspace:
                original = workspace.init("sample")
                workspace.init("greek", family="rillmark", extended=True)

            def snapshot():
                return {
                    path.name: path.read_bytes()
                    for path in (root / "projects/sample").iterdir()
                    if path.is_file()
                }

            files = snapshot()
            asyncio.run(self._session(root, original.revision))
            self.assertEqual(snapshot(), files)
            with Workspace(root) as workspace:
                self.assertEqual(
                    workspace.inspect_project("sample").revision, original.revision
                )

    async def _session(self, root, revision):
        server = StdioServerParameters(
            command=sys.executable,
            args=["-m", "nibfire.cli", "mcp", "--stdio", "--workspace", str(root)],
        )
        async with (
            stdio_client(server) as streams,
            ClientSession(*streams, read_timeout_seconds=45) as client,
        ):
            await client.initialize()
            tools = await client.list_tools()
            self.assertEqual(
                {tool.name for tool in tools.tools},
                {
                    "inspect_project",
                    "check_coverage",
                    "build_font",
                    "validate_font",
                    "render_specimen",
                    "propose_change",
                    "inspect_source",
                    "propose_glyph",
                    "preview_png",
                    "critique_design",
                    "compare_candidates",
                },
            )

            async def invoke(tool, **params):
                result = await client.call_tool(tool, params)
                self.assertFalse(result.is_error, result.content)
                return result.structured_content

            def images(result, count):
                self.assertFalse(result.is_error, result.content)
                blocks = [part for part in result.content if part.type == "image"]
                self.assertEqual(len(blocks), count)
                pixels = []
                for block in blocks:
                    self.assertEqual(block.mime_type, "image/png")
                    with Image.open(
                        BytesIO(b64decode(block.data, validate=True))
                    ) as image:
                        self.assertEqual(image.format, "PNG")
                        self.assertEqual(image.convert("L").getextrema()[1], 255)
                        self.assertLess(image.convert("L").getextrema()[0], 128)
                        pixels.append(image.tobytes())
                self.assertEqual(len(set(pixels)), count)

            greek = await invoke("check_coverage", project="greek", language="el")
            self.assertEqual((greek["script"], greek["covered"]), ("Grek", 69))
            audit = await invoke("check_coverage", project="sample", language="es")
            self.assertIn("U+00F1", audit["missing"])
            info = await invoke("inspect_project", project="sample")
            self.assertEqual(info["revision"], revision)
            build = await invoke(
                "build_font",
                project="sample",
                style="display",
                revision=revision,
            )
            build_id = build["build_id"]
            report = await invoke("validate_font", build_id=build_id)
            self.assertTrue(report["passed"])
            proof = await invoke("render_specimen", build_id=build_id, text="NORTH")
            self.assertTrue((root / proof["location"]).is_file())
            proposal = await invoke(
                "propose_change",
                project="sample",
                revision=revision,
                changes=[{"path": "/display/stroke/stem_width", "value": 120}],
            )
            self.assertEqual(proposal["affected_styles"], ["display"])
            self.assertEqual(proposal["diff"][0]["old"], 118)
            missing = await client.call_tool(
                "render_specimen",
                {"build_id": build_id, "text": "RIVER"},
            )
            self.assertTrue(missing.is_error)
            self.assertEqual(missing.structured_content["code"], "MISSING_GLYPHS")
            denied = await client.call_tool(
                "inspect_project", {"project": "../outside"}
            )
            self.assertTrue(denied.is_error)

            base = {"project": "sample", "revision": revision}
            study = await invoke("inspect_project", project="greek")
            details = await invoke(
                "inspect_source",
                project="greek",
                revision=study["revision"],
                glyph_id="beta",
            )
            self.assertIn("display", details["anchors"]["top"])
            drawing = await invoke("inspect_source", **base, glyph_id="H")
            self.assertEqual(drawing["glyph"]["primitives"][2]["id"], "bridge")
            self.assertEqual(drawing["styles"]["display"]["stroke"]["stem_width"], 118)
            stem = {"id": "stem", "type": "stem", "x": 200, "y0": 0, "y1": 700}
            letter = await invoke(
                "propose_glyph", **base, target_id="I", primitives=[stem]
            )
            self.assertEqual(letter["diff"][0]["path"], "/drawing/I")
            self.assertEqual(letter["diff"][0]["value"], [stem])
            options = {"build_id": build_id, "text": "NORTH", "size": 72}
            preview = await client.call_tool("preview_png", options)
            images(preview, 1)
            notes = await invoke("critique_design", **options)
            self.assertEqual(preview.structured_content, notes)
            self.assertIn("Inspect", notes["critique"][0])
            self.assertGreater(notes["metrics"]["ink_area_px2"], 0)
            candidates = [
                [{"path": "/display/stroke/stem_width", "value": width}]
                for width in (108, 114, 120)
            ]
            comparison = await client.call_tool(
                "compare_candidates",
                {
                    **base,
                    "style": "display",
                    "text": "HORN",
                    "size": 72,
                    "candidates": candidates,
                },
            )
            images(comparison, 3)
            results = comparison.structured_content["candidates"]
            self.assertEqual([r["diff"][0]["old"] for r in results], [118] * 3)
            self.assertEqual([r["diff"][0]["value"] for r in results], [108, 114, 120])
            self.assertEqual(len({r["build_id"] for r in results}), 3)
            for result in results:
                self.assertNotEqual(result["preview_revision"], revision)
                self.assertTrue(
                    (await invoke("validate_font", build_id=result["build_id"]))[
                        "passed"
                    ]
                )

            new_letter = await client.call_tool(
                "compare_candidates",
                {
                    **base,
                    "style": "text",
                    "text": "HI",
                    "candidates": [
                        [{"path": "/drawing/I", "value": [{**stem, "y1": top}]}]
                        for top in (680, 700, 720)
                    ],
                },
            )
            images(new_letter, 3)
            self.assertNotIn(
                "I", (await invoke("inspect_project", project="sample"))["coverage"]
            )

            for tool, kwargs, expected in (
                (
                    "propose_change",
                    {
                        **base,
                        "changes": [{"path": "/drawing/I", "value": ["X" * 33000]}],
                    },
                    "LIMIT_EXCEEDED",
                ),
                (
                    "inspect_source",
                    {**base, "glyph_id": "H", "revision": "old"},
                    "STALE_REVISION",
                ),
                ("preview_png", {**options, "text": "H" * 25}, "INVALID_ARGUMENT"),
                ("preview_png", {**options, "size": 99999}, "INVALID_ARGUMENT"),
                ("preview_png", {**options, "text": "I"}, "MISSING_GLYPHS"),
                (
                    "propose_glyph",
                    {**base, "target_id": "I", "primitives": [stem] * 65},
                    "INVALID_ARGUMENT",
                ),
                (
                    "compare_candidates",
                    {**base, "style": "display", "candidates": candidates[:2]},
                    "INVALID_ARGUMENT",
                ),
                (
                    "compare_candidates",
                    {**base, "style": "display", "candidates": candidates[:1] * 3},
                    "INVALID_ARGUMENT",
                ),
            ):
                result = await client.call_tool(tool, kwargs)
                self.assertTrue(result.is_error, tool)
                self.assertEqual(result.structured_content["code"], expected, tool)
