"""Local MCP interface. Only the explicitly registered operations are exposed."""

import asyncio
import json
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent

from . import ForgeError, Workspace


def _result(data, *, failed=False):
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(data))],
        structured_content=data,
        is_error=failed,
    )


def serve(root: Path) -> None:
    server = MCPServer("Font Forge", log_level="WARNING")
    # Keep the transport responsive while limiting concurrent work per session.
    lock = asyncio.Lock()

    def run(operation, *args):
        try:
            with Workspace(root) as workspace:
                return _result(asdict(operation(workspace, *args)))
        except ForgeError as exc:
            return _result(
                {"code": exc.code, "message": exc.message, "details": exc.details},
                failed=True,
            )
        except Exception:  # noqa: BLE001 - never expose unexpected host details to clients
            return _result(
                {
                    "code": "INTERNAL",
                    "message": "Workspace operation failed",
                    "details": {},
                },
                failed=True,
            )

    async def call(operation, *args):
        async with lock:
            return await asyncio.to_thread(run, operation, *args)

    @server.tool()
    async def inspect_project(project: str) -> CallToolResult:
        """Read a project's revision, supported styles and character coverage."""
        return await call(Workspace.inspect_project, project)

    @server.tool()
    async def build_font(
        project: str,
        style: Literal["text", "display"],
        revision: str | None = None,
    ) -> CallToolResult:
        """Build a static cut and return its build ID. Pin revision to compare cuts."""
        return await call(Workspace.build_font, project, style, revision)

    @server.tool()
    async def validate_font(build_id: str) -> CallToolResult:
        """Validate an existing build in this workspace and report diagnostics."""
        return await call(Workspace.validate_font, build_id)

    @server.tool()
    async def render_specimen(
        build_id: str, text: str = "HERO STONE"
    ) -> CallToolResult:
        """Render a sample with a completed build and return the local proof location."""
        return await call(Workspace.render_specimen, build_id, text)

    @server.tool()
    async def propose_change(
        project: str, revision: str, changes: list[dict]
    ) -> CallToolResult:
        """Preview path/value changes for local review without saving project edits."""
        return await call(Workspace.propose_change, project, revision, changes)

    server.run(transport="stdio")
