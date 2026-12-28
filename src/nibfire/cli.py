"""Command-line adapter for a local Nibfire workspace."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import ForgeError, Workspace, languages
from .families import DEFAULT

_EXIT_CODES = {
    "INVALID_SOURCE": 2,
    "MISSING_GLYPHS": 2,
    "INVALID_ARGUMENT": 2,
    "NOT_FOUND": 3,
    "STALE_REVISION": 3,
    "ALREADY_EXISTS": 3,
    "COMPILER_FAILED": 4,
    "VALIDATION_FAILED": 4,
    "ACCESS_DENIED": 5,
    "LIMIT_EXCEEDED": 5,
    "CANCELLED": 130,
}

_COMMANDS = {
    "families": "list available starter families",
    "anchors": "inspect automatic and overridden glyph anchors",
    "coverage": "audit core letters by language",
    "init": "create a starter project without overwriting an existing one",
    "inspect": "show the source revision, styles and character coverage",
    "build": "compile a static UFO and TrueType font",
    "validate": "check a completed build",
    "specimen": "render a proof from a completed build",
    "propose": "preview a list of changes without writing",
    "apply": "apply a reviewed list of changes",
    "redo": "reapply the last undone edit",
    "quality": "render a proof matrix and compare against an optional baseline",
    "undo": "restore the preceding source revision",
    "package": "prepare a local review ZIP with rights and checksums",
}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # Route usage failures through the same envelope as workspace errors.
        raise ForgeError("INVALID_ARGUMENT", message)


def _changes(value):
    try:
        result = json.loads(value)
    except (ValueError, RecursionError):
        raise argparse.ArgumentTypeError("expected a JSON list of changes") from None
    if not isinstance(result, list) or not all(
        isinstance(item, dict) for item in result
    ):
        raise argparse.ArgumentTypeError("expected a JSON list of change objects")
    return result


def _parse(argv):
    common = Parser(add_help=False)
    common.add_argument("--json", action="store_true", help="emit a v1 JSON result")
    parser = Parser(
        prog="nibfire",
        parents=[common],
        allow_abbrev=False,
        description="Create and compile a font project in the current workspace.",
    )
    from importlib.metadata import version

    parser.add_argument(
        "--version", action="version", version="Nibfire " + version("nibfire")
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in _COMMANDS.items():
        command = commands.add_parser(
            name,
            parents=[common],
            allow_abbrev=False,
            help=help_text,
        )
        if name == "families":
            continue
        if name == "anchors":
            command.add_argument("--glyph", required=True)
        if name == "coverage":
            command.add_argument("--language", choices=languages(), required=True)
        command.add_argument("project", help="project ID under projects/")
        if name == "init":
            command.add_argument(
                "--family", default=DEFAULT, choices=Workspace.families()
            )
            command.add_argument(
                "--extended",
                action="store_true",
                help="use the expanded starter repertoire",
            )
        if name in ("build", "validate", "specimen", "quality"):
            command.add_argument("--style", required=True, choices=("text", "display"))
        if name in ("validate", "specimen", "quality"):
            command.add_argument("--build-id", required=True)
        if name == "quality":
            command.add_argument("--baseline", help="reference build ID for this cut")
            command.add_argument(
                "--fontbakery",
                action="store_true",
                help="run the universal profile offline",
            )
            command.add_argument(
                "--tolerance",
                type=int,
                default=0,
                help="allowed changed pixels per size",
            )
        if name in ("specimen", "quality"):
            command.add_argument("--text", default="HERO STONE")
        if name == "package":
            command.add_argument(
                "--rights", required=True, type=Path, help="workspace rights JSON file"
            )
        if name in ("build", "propose", "apply", "undo", "redo", "package"):
            command.add_argument(
                "--revision",
                required=name != "build",
                help="require this source revision",
            )
        if name in ("propose", "apply"):
            command.add_argument(
                "--changes",
                type=_changes,
                required=True,
                help="JSON list of path and value objects",
            )
        if name in ("apply", "undo", "redo"):
            command.add_argument(
                "--confirm",
                action="store_true",
                required=True,
                help="confirm this source edit",
            )
    mcp = commands.add_parser("mcp", allow_abbrev=False, help="run a local MCP server")
    mcp.add_argument("--stdio", action="store_true", required=True)
    mcp.add_argument("--workspace", required=True, type=Path)
    for name in ("tui", "gui", "web"):
        commands.add_parser(name, help=f"start the {name} interface")
    args = parser.parse_args(argv)
    if args.command not in _COMMANDS and args.json:
        parser.error("--json is available only for non-interactive commands")
    return args


def _run(args):
    name = args.command
    if name == "mcp":
        from .server import serve

        if not args.workspace.is_absolute() or not args.workspace.is_dir():
            raise ForgeError(
                "INVALID_ARGUMENT", "Choose an existing absolute workspace directory"
            )
        serve(args.workspace)
        return
    if name == "web":
        from .web import serve

        serve(Path.cwd())
        return
    if name in ("gui", "tui"):
        from . import clients

        getattr(clients, name)(Path.cwd())
        return

    if name == "families":
        return Workspace.families()
    project = args.project
    with Workspace(Path.cwd()) as workspace:
        if name == "init":
            return workspace.init(project, extended=args.extended, family=args.family)
        if name == "coverage":
            return workspace.coverage(project, args.language)
        if name == "anchors":
            return workspace.anchors(project, args.glyph)
        if name == "inspect":
            return workspace.inspect_project(project)
        if name == "build":
            return workspace.build_font(project, args.style, revision=args.revision)
        if name == "validate":
            return workspace.validate_font(
                args.build_id, project=project, style=args.style
            )
        if name == "specimen":
            return workspace.render_specimen(
                args.build_id,
                args.text,
                project=project,
                style=args.style,
            )
        if name == "propose":
            return workspace.propose_change(project, args.revision, args.changes)
        if name == "apply":
            return workspace.apply_change(project, args.revision, args.changes)
        if name == "package":
            from .package import prepare

            return prepare(workspace, project, args.revision, args.rights)
        if name == "quality":
            return workspace.quality(
                project,
                args.style,
                args.build_id,
                baseline=args.baseline,
                fontbakery=args.fontbakery,
                text=args.text,
                tolerance=args.tolerance,
            )
        if name == "redo":
            return workspace.redo(project, args.revision)
        if name == "undo":
            return workspace.undo(project, args.revision)
        raise AssertionError(name)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    # Usage errors can occur before argparse returns a namespace.
    as_json = "--json" in argv
    try:
        args = _parse(argv)
        result = _run(args)
        if args.command not in _COMMANDS:
            return 0
        data = result if isinstance(result, dict) else asdict(result)
    except ForgeError as exc:
        error = exc
    except KeyboardInterrupt:
        error = ForgeError("CANCELLED", "Command interrupted")
    except PermissionError:
        error = ForgeError("ACCESS_DENIED", "Workspace access denied")
    except Exception:  # noqa: BLE001 - protect the public error envelope from tracebacks
        error = ForgeError(
            "INTERNAL", "Unexpected failure. Check the workspace and report the issue."
        )
    else:
        if as_json:
            print(json.dumps({"version": 1, "ok": True, "data": data}))
        else:
            for key, value in data.items():
                if isinstance(value, (list, tuple)):
                    value = ", ".join(map(str, value)) or "(none)"
                print(f"{key}: {value}")
        return 0

    if as_json:
        payload = {
            "code": error.code,
            "message": error.message,
            "details": error.details,
        }
        print(json.dumps({"version": 1, "ok": False, "error": payload}))
    print(f"{error.code}: {error.message}", file=sys.stderr)
    return _EXIT_CODES.get(error.code, 1)


if __name__ == "__main__":
    sys.exit(main())
