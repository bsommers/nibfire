"""Local MCP interface. Only the explicitly registered operations are exposed."""

import asyncio
import json
from base64 import b64encode
from dataclasses import asdict
from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, ImageContent, TextContent

from . import ForgeError, Workspace, assistant


def _result(data, *, failed=False, images=()):
    content = [TextContent(type="text", text=json.dumps(data))]
    content.extend(
        ImageContent(
            type="image", data=b64encode(png).decode("ascii"), mimeType="image/png"
        )
        for png in images
    )
    return CallToolResult(
        content=content,
        structured_content=data,
        is_error=failed,
    )


def serve(root: Path) -> None:
    server = MCPServer("Nibfire", log_level="WARNING")
    # Keep the transport responsive while limiting concurrent work per session.
    lock = asyncio.Lock()

    def run(operation, *args):
        try:
            with Workspace(root) as workspace:
                result = operation(workspace, *args)
                if isinstance(result, assistant.Review):
                    return _result(result.data, images=result.images)
                return _result(result if isinstance(result, dict) else asdict(result))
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
    async def check_coverage(project: str, language: str) -> CallToolResult:
        """Audit core Latin letters for de, en, es, fr, it or pt. Show missing scalars."""
        return await call(Workspace.coverage, project, language)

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
        return await call(assistant.propose_change, project, revision, changes)

    @server.tool()
    async def inspect_source(
        project: str, glyph_id: str, revision: str
    ) -> CallToolResult:
        """Read one editable glyph, related kerning pairs and both style recipes."""
        return await call(assistant.inspect_source, project, glyph_id, revision)

    @server.tool()
    async def propose_glyph(
        project: str, revision: str, target_id: str, primitives: list[dict]
    ) -> CallToolResult:
        """Preview /drawing/<target_id> creation or replacement with 1–64 primitives. Never saves."""
        return await call(
            assistant.propose_glyph, project, revision, target_id, primitives
        )

    @server.tool()
    async def preview_png(
        build_id: str, text: str = "HERO STONE", size: int = 72
    ) -> CallToolResult:
        """Return a PNG proof, spacing metrics and review notes for up to 24 characters at 14–96 px."""
        return await call(assistant.preview_png, build_id, text, size)

    @server.tool()
    async def critique_design(
        build_id: str, text: str = "HERO STONE", size: int = 72
    ) -> CallToolResult:
        """Report proof metrics and concrete review suggestions without transmitting an image."""
        return await call(assistant.critique_design, build_id, text, size)

    @server.tool()
    async def compare_candidates(
        project: str,
        revision: str,
        style: Literal["text", "display"],
        candidates: list[list[dict]],
        text: str = "HERO STONE",
        size: int = 72,
    ) -> CallToolResult:
        """Compare exactly three path/value change lists against the same source. Returns three PNGs in order, metrics and diffs. Writes only builds."""
        return await call(
            assistant.compare_candidates,
            project,
            revision,
            style,
            candidates,
            text,
            size,
        )

    server.run(transport="stdio")
