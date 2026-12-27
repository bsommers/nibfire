"""Interactive local clients. Tk is optional for all other entry points."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import ufoLib2
from fontTools.pens.basePen import BasePen

from . import Workspace
from .drawing import draw
from .errors import ForgeError
from .source import load


def _projects(root):
    directory = root / "projects"
    if directory.is_dir() and not directory.is_symlink():
        names = sorted(
            p.name
            for p in directory.iterdir()
            if not p.is_symlink()
            and p.is_dir()
            and p.name.isascii()
            and p.name.replace("-", "").isalnum()
        )
        if names:
            return names
    raise ForgeError("NOT_FOUND", "Create a project first with font-forge init")


class _Session:
    def __init__(self, root, workspace):
        self.root = root
        self.workspace = workspace
        self.projects = _projects(root)
        self.open(self.projects[0])

    def open(self, name):
        revision, source, styles = load(self.root, name)
        self.project, self.revision, self.styles = name, revision, styles
        self.records = {record["id"]: record for record in source["glyphs"]}

    def bridge(self):
        return next(
            (
                p
                for p in self.records.get("H", {}).get("primitives", [])
                if p["id"] == "bridge" and p["type"] == "bar"
            ),
            None,
        )

    def field(self, style, key):
        if key == "stem":
            return f"/{style}/stroke/stem_width", self.styles[style]["stroke"][
                "stem_width"
            ]
        if key == "bridge" and self.bridge():
            return "/glyphs/H/bridge/y", self.bridge()["y"]
        raise ValueError("Choose stem or an available H bridge")

    def save(self, changes):
        self.workspace.apply_change(self.project, self.revision, changes)
        self.open(self.project)

    def undo(self):
        self.workspace.undo(self.project, self.revision)
        self.open(self.project)

    def proof(self, style, text):
        build = self.workspace.build_font(self.project, style, revision=self.revision)
        proof = self.workspace.render_specimen(build.build_id, text)
        return f"{style} • {build.build_id}\n{proof.location}"


def tui(root: Path):
    """A line-oriented terminal UI usable with a screen reader or a plain pipe."""
    with Workspace(root) as workspace:
        session = _Session(root, workspace)
        style = "text"
        print("Projects:", ", ".join(session.projects))
        print(
            "open PROJECT | text | display | stem WIDTH | bridge Y | proof [WORDS] | undo | reload | quit"
        )
        while True:
            try:
                print(
                    f"{session.project}  {session.revision[:12]}  {' '.join(session.records)}"
                )
                print(
                    f"{style} stem {session.field(style, 'stem')[1]}",
                    "H bridge",
                    (session.bridge() or {}).get("y", "unavailable"),
                )
                cmd, _, arg = input("forge> ").strip().partition(" ")
                if cmd in ("q", "quit"):
                    break
                if cmd in session.styles:
                    style = cmd
                elif cmd in ("open", "reload"):
                    session.open(arg if cmd == "open" else session.project)
                elif cmd == "proof":
                    print(session.proof(style, arg or "HERO STONE"))
                elif cmd in ("stem", "bridge"):
                    path, old = session.field(style, cmd)
                    value = int(arg)
                    if input(f"{path} {old} → {value}. Save? [y/N] ").lower() == "y":
                        session.save([{"path": path, "value": value}])
                elif cmd == "undo":
                    if input("Undo the last edit? [y/N] ").lower() == "y":
                        session.undo()
                else:
                    print("Unknown command. Use quit to exit.")
            except EOFError:
                break
            except (ForgeError, ValueError) as exc:
                print(getattr(exc, "code", "Invalid input"), str(exc))


class _CanvasPen(BasePen):
    """Sample curves for the preview only. The compiler retains native curves."""

    def __init__(self, canvas, scale, x, baseline):
        super().__init__(None)
        self.canvas, self.scale, self.x, self.baseline = canvas, scale, x, baseline

    def _moveTo(self, pt):
        self.points = [pt]

    def _lineTo(self, pt):
        self.points.append(pt)

    def _curveToOne(self, a, b, end):
        start = self.points[-1]
        for step in range(1, 25):
            t = step / 24
            u = 1 - t
            self.points.append(
                tuple(
                    u**3 * s + 3 * u * u * t * x + 3 * u * t * t * y + t**3 * e
                    for s, x, y, e in zip(start, a, b, end, strict=True)
                )
            )

    def _closePath(self):
        area = sum(
            x * y2 - y * x2
            for (x, y), (x2, y2) in zip(
                self.points, self.points[1:] + self.points[:1], strict=True
            )
        )
        self.canvas.create_polygon(
            [
                (self.x + x * self.scale, self.baseline - y * self.scale)
                for x, y in self.points
            ],
            fill="#163437" if area > 0 else "#fffdf7",
        )


def _desktop(window, session):
    import tkinter as tk
    from tkinter import messagebox, ttk

    window.title("Font Forge · Control letters")
    window.minsize(680, 530)
    panel = ttk.Frame(window, padding=18)
    panel.pack(expand=True, fill="both")
    project = tk.StringVar(value=session.project)
    style = tk.StringVar(value="text")
    letter = tk.StringVar(value=next(iter(session.records)))
    stem, bridge, status = tk.StringVar(), tk.StringVar(), tk.StringVar()
    row = ttk.Frame(panel)
    row.pack(fill="x")
    selectors = []
    for title, variable, choices, width in (
        ("Project", project, session.projects, 20),
        ("Style", style, list(session.styles), 9),
        ("Letter", letter, list(session.records), 6),
    ):
        ttk.Label(row, text=title).pack(side="left", padx=6)
        selector = ttk.Combobox(
            row, textvariable=variable, values=choices, width=width, state="readonly"
        )
        selector.pack(side="left", padx=(0, 12))
        selectors.append(selector)
    canvas = tk.Canvas(panel, width=640, height=320, bg="#fffdf7", highlightthickness=0)
    canvas.pack(fill="both", expand=True, pady=12)
    fields = ttk.Frame(panel)
    fields.pack(fill="x")
    for title, variable in (("Style stem width", stem), ("Shared H crossbar", bridge)):
        ttk.Label(fields, text=title).pack(side="left", padx=6)
        entry = ttk.Entry(fields, textvariable=variable, width=9)
        entry.pack(side="left", padx=(0, 18))
    actions = ttk.Frame(panel)
    actions.pack(fill="x", pady=12)
    ttk.Label(panel, textvariable=status, wraplength=630).pack(anchor="w")

    def changes():
        output = []
        for key, var in (("stem", stem), ("bridge", bridge)):
            if key == "bridge" and not session.bridge():
                continue
            path, old = session.field(style.get(), key)
            value = int(var.get())
            if old != value:
                output.append({"path": path, "value": value})
        return output

    def preview(event=None):
        canvas.delete("all")
        try:
            record = deepcopy(session.records[letter.get()])
            recipe = deepcopy(session.styles[style.get()])
            for change in changes():
                if change["path"].endswith("stem_width"):
                    recipe["stroke"]["stem_width"] = change["value"]
                elif letter.get() == "H":
                    next(p for p in record["primitives"] if p["id"] == "bridge")[
                        "y"
                    ] = change["value"]
            if not 1 <= recipe["stroke"]["stem_width"] <= 2000:
                raise ValueError("Stem width must be between 1 and 2000")
            glyph = ufoLib2.Font().newGlyph(record["id"])
            draw(glyph, record, recipe)
            w, h = canvas.winfo_width(), canvas.winfo_height()
            scale = min(h / 960, w / (glyph.width + 140))
            baseline = h * 0.875
            for y, label in ((0, "Baseline"), (recipe["metrics"]["cap_height"], "Cap")):
                cy = baseline - y * scale
                canvas.create_line(0, cy, w, cy, fill="#d7c6ad")
                canvas.create_text(12, cy - 12, text=label, anchor="w", fill="#75634b")
            glyph.draw(
                _CanvasPen(canvas, scale, (w - glyph.width * scale) / 2, baseline)
            )
            status.set(
                f"{record['id']} · advance {glyph.width} · source {session.revision[:12]}"
            )
        except (ValueError, ForgeError) as exc:
            status.set(str(exc))

    def refresh(event=None):
        if project.get() != session.project:
            try:
                session.open(project.get())
            except ForgeError as exc:
                project.set(session.project)
                status.set(str(exc))
                return
            selectors[2].configure(values=list(session.records))
            letter.set(next(iter(session.records)))
        stem.set(str(session.field(style.get(), "stem")[1]))
        bridge.set(str((session.bridge() or {}).get("y", "")))
        preview()

    def perform(action):
        try:
            if action == "Save":
                edits = changes()
                if not edits:
                    status.set("No changes")
                    return
                details = "\n".join(
                    f"{item['path']} → {item['value']}" for item in edits
                )
                if not messagebox.askyesno(
                    "Save these changes?", details, parent=window
                ):
                    return
                session.save(edits)
            elif action == "Undo":
                if not messagebox.askyesno(
                    "Undo", "Revert last saved edit?", parent=window
                ):
                    return
                session.undo()
            elif action == "Reload":
                session.open(session.project)
            else:
                if changes():
                    status.set("Save or reload before proofing")
                    return
                status.set("Building HERO STONE…")
                for control in [*selectors, *buttons]:
                    control.state(["disabled"])
                task = pool.submit(session.proof, style.get(), "HERO STONE")

                def finish():
                    if not task.done():
                        window.after(100, finish)
                        return
                    for control in [*selectors, *buttons]:
                        control.state(["!disabled"])
                    try:
                        status.set(task.result())
                    except ForgeError as exc:
                        status.set(str(exc))

                window.after(100, finish)
                return
            refresh()
        except (ForgeError, ValueError) as exc:
            status.set(str(exc))

    buttons = []
    for label in ("Save", "Undo", "Reload", "Build proof"):
        button = ttk.Button(actions, text=label, command=lambda a=label: perform(a))
        button.pack(side="left", padx=5)
        buttons.append(button)
    for selector in selectors[:2]:
        selector.bind("<<ComboboxSelected>>", refresh)
    selectors[2].bind("<<ComboboxSelected>>", preview)
    canvas.bind("<Configure>", preview)
    for var in (stem, bridge):
        var.trace_add("write", lambda *_: preview())
    refresh()
    with ThreadPoolExecutor(max_workers=1) as pool:
        window.mainloop()


def gui(root: Path):
    try:
        import tkinter as tk
    except ImportError as exc:
        raise ForgeError(
            "INVALID_ARGUMENT", "Tkinter is required for the desktop editor"
        ) from exc
    with Workspace(root) as workspace:
        session = _Session(root, workspace)
        try:
            window = tk.Tk()
        except tk.TclError as exc:
            raise ForgeError("INVALID_ARGUMENT", "Desktop display unavailable") from exc
        _desktop(window, session)
