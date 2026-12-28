"""Private loopback proof desk. An ephemeral session authorizes one workspace."""

import base64
import json
import re
import secrets
import threading
import time
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files

from . import ForgeError, Workspace, coverage, engine, source

_ASSETS = {
    "/": ("index.html", "text/html"),
    "/desk.css": ("desk.css", "text/css"),
    "/desk.js": ("desk.js", "text/javascript"),
}


def _catalog(root):
    directory = root / "projects"
    if directory.is_symlink():
        raise ForgeError("ACCESS_DENIED", "Linked project directory")
    if not directory.is_dir():
        return []
    return sorted(
        path.name
        for path in directory.iterdir()
        if re.fullmatch("[a-z][a-z0-9-]{0,62}", path.name)
        and not path.is_symlink()
        and path.is_dir()
    )


def _dispatch(workspace, request):
    action = request.get("action")
    project = request.get("project")
    revision = request.get("revision")
    changes = request.get("changes")
    if action == "list":
        return {"projects": _catalog(workspace.root), "families": workspace.families()}
    if action == "init":
        return asdict(
            workspace.init(
                project,
                family=request.get("family", source.DEFAULT),
                extended=request.get("extended", False),
            )
        )
    if action == "inspect":
        rev, glyphs, styles = source.load(workspace.root, project)
        h = next(g for g in glyphs["glyphs"] if g["id"] == "H")
        bridge = next(
            (
                part.get("y")
                for part in h["primitives"]
                if part["id"] == "bridge" and part.get("type") == "bar"
            ),
            None,
        )
        characters = [
            chr(g["unicode"]) for g in glyphs["glyphs"] if g["unicode"] is not None
        ] + [" ", "\u00a0"]
        return {
            "revision": rev,
            "project": project,
            "styles": styles,
            "bridge": bridge,
            "anchors": engine.anchor_positions(glyphs, styles),
            "coverage": characters,
            "profiles": [
                coverage.report(characters, tag) for tag in coverage.languages()
            ],
        }
    if action == "propose":
        return asdict(workspace.propose_change(project, revision, changes))
    if action == "apply" and request.get("confirm") is True:
        return asdict(workspace.apply_change(project, revision, changes))
    if action == "redo" and request.get("confirm") is True:
        return asdict(workspace.redo(project, revision))
    if action == "undo" and request.get("confirm") is True:
        return asdict(workspace.undo(project, revision))
    if action == "proof" and isinstance(revision, str):
        cuts = {}
        for style in ("text", "display"):
            build = workspace.build_font(project, style, revision=revision)
            data, report = engine.read_build(
                workspace.root, build.build_id, project, style
            )
            engine.shape_text(data, request.get("text"), report.coverage)
            cuts[style] = {"id": build.build_id, "ttf": base64.b64encode(data).decode()}
        return {"cuts": cuts, "revision": revision}
    raise ForgeError("INVALID_ARGUMENT", "Unknown or unconfirmed action")


class Desk(ThreadingHTTPServer):
    def __init__(self, root):
        self.workspace = Workspace(root)
        self.launch = secrets.token_urlsafe()
        self.session = None
        self.until = time.monotonic() + 300
        self.lock = threading.Lock()
        super().__init__(("127.0.0.1", 0), _Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.url = f"http://{self.host}/#{self.launch}"


class _Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # Keep the session, workspace paths and request bodies out of logs.

    def _reply(self, status, body, mime="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            return  # The browser closed or navigated away while the build ran.

    def _allowed(self, post=False):
        expected = [f"http://{self.server.host}"]
        origins = self.headers.get_all("Origin")
        return self.headers.get_all("Host") == [self.server.host] and (
            origins == expected or (not post and origins is None)
        )

    def do_GET(self):
        if not self._allowed():
            return self._reply(403, {"error": "Invalid host or origin"})
        if self.path not in _ASSETS:
            return self._reply(404, {"error": "Unknown resource"})
        name, mime = _ASSETS[self.path]
        self._reply(200, files("nibfire").joinpath("static", name).read_bytes(), mime)

    def do_POST(self):
        if not self._allowed(post=True) or self.path != "/api":
            return self._reply(403, {"error": "Invalid host or origin"})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if (
                not 1 <= size <= 16384
                or self.headers.get_content_type() != "application/json"
                or "Transfer-Encoding" in self.headers
            ):
                return self._reply(400, {"error": "Expected JSON up to 16 KiB"})
            request = json.loads(self.rfile.read(size))
            if not isinstance(request, dict):
                return self._reply(400, {"error": "Expected a JSON object"})
        except (ValueError, RecursionError):
            return self._reply(400, {"error": "Invalid JSON"})

        token = self.headers.get("X-Forge-Token", "")
        desk = self.server
        with desk.lock:
            launch = request.get("action") == "connect"
            expected = desk.launch if launch else desk.session
            if not (
                expected
                and token.isascii()
                and secrets.compare_digest(token, expected)
                and time.monotonic() < desk.until
            ):
                return self._reply(
                    403, {"error": "Session unavailable. Restart nibfire web."}
                )
            if launch:
                desk.launch = None
                desk.session = secrets.token_urlsafe()
                desk.until = time.monotonic() + 3600
                return self._reply(200, {"token": desk.session})
            try:
                response = _dispatch(desk.workspace, request)
            except ForgeError as exc:
                return self._reply(400, {"error": f"{exc.code} · {exc.message}"})
            except (OSError, ValueError, KeyError, TypeError):
                return self._reply(500, {"error": "Unable to complete request"})
        self._reply(200, response)


def serve(root):
    with Desk(root) as server:
        print(
            f"Open this one-time link within five minutes. Stop with Ctrl+C.\n{server.url}",
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
