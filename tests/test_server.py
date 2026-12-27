"""End-to-end discovery and invocation through a real MCP stdio child."""

import asyncio
import sys
import tempfile
import unittest
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from font_forge import Workspace


class StdioServerTests(unittest.TestCase):
    def test_review_session(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with Workspace(root) as workspace:
                original = workspace.init("sample")
            asyncio.run(self._session(root, original.revision))
            with Workspace(root) as workspace:
                self.assertEqual(
                    workspace.inspect_project("sample").revision, original.revision
                )

    async def _session(self, root, revision):
        server = StdioServerParameters(
            command=sys.executable,
            args=["-m", "font_forge.cli", "mcp", "--stdio", "--workspace", str(root)],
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
                    "build_font",
                    "validate_font",
                    "render_specimen",
                    "propose_change",
                },
            )

            async def invoke(tool, **params):
                result = await client.call_tool(tool, params)
                self.assertFalse(result.is_error, result.content)
                return result.structured_content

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
