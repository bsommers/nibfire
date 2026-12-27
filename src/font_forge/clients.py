"""Interactive local clients. Tk is optional for all other entry points."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pathops
import ufoLib2
from fontTools.pens.basePen import BasePen

from . import Workspace
from .drawing import _expand, _noise, draw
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


def _coordinates(record):
    """Map visible paths to their writable locations inside a drawing record."""
    fields = {}
    for part in record["primitives"]:
        name = part["id"]
        for key, value in part.items():
            if type(value) in (int, float):
                fields[f"{name}/{key}"] = part, key
        if "start" in part:
            for axis in (0, 1):
                fields[f"{name}/start/{axis}"] = part["start"], axis
            for i, segment in enumerate(part["segments"]):
                for j, point in enumerate(segment):
                    for axis in (0, 1):
                        fields[f"{name}/segments/{i}/{j}/{axis}"] = point, axis
    return fields


def _number(text):
    try:
        return int(text)
    except ValueError:
        return float(text)


def _changes(record, key, value):
    fields = _coordinates(record)
    if key not in fields:
        raise ValueError("Unknown coordinate. Use glyph ID to list available fields.")
    row, index = fields[key]
    if row[index] == value:
        return []
    paths = [key]
    if isinstance(row, list):
        name = key.split("/")[0]
        part = next(p for p in record["primitives"] if p["id"] == name)
        last = part["segments"][-1]
        if part["start"] == last[-1]:
            pair = [
                f"{name}/start/{index}",
                f"{name}/segments/{len(part['segments']) - 1}/{len(last) - 1}/{index}",
            ]
            if key in pair:
                paths = pair
    return [
        {"path": f"/glyphs/{record['id']}/{path}", "value": value} for path in paths
    ]


def _render(session, style, letter, edits):
    record = deepcopy(session.records[letter])
    recipe = deepcopy(session.styles[style])
    fields = _coordinates(record)
    for edit in edits:
        if edit["path"] == f"/{style}/stroke/stem_width":
            recipe["stroke"]["stem_width"] = edit["value"]
        else:
            key = edit["path"].removeprefix(f"/glyphs/{letter}/")
            row, index = fields[key]
            row[index] = edit["value"]
    if not 1 <= recipe["stroke"]["stem_width"] <= 2000:
        raise ValueError("Stem width must be between 1 and 2000")
    glyph = ufoLib2.Font().newGlyph(letter)
    draw(glyph, record, recipe)
    return glyph, record, recipe


def _terminal_preview(session, style, letter, edits):
    glyph, _, _ = _render(session, style, letter, edits)
    ink = pathops.Path()
    glyph.draw(ink.getPen())
    print(f"{letter} · {style} · advance {glyph.width} · {len(ink)} contours")
    left, bottom, right, top = ink.bounds
    step = max((right - left) / 44, (top - bottom) / 36, 1)
    for row in range(18):
        y = top - (row * 2 + 1) * step
        if y < bottom - step:
            break
        print(
            "".join(
                "#" if ink.contains((left + (col + 0.5) * step, y)) else " "
                for col in range(44)
            ).rstrip()
        )


class _Session:
    def __init__(self, root, workspace):
        self.root = root
        self.workspace = workspace
        self.projects = _projects(root)
        self.open(self.projects[0])

    def open(self, name):
        self.workspace.inspect_project(name)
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
        letter = next(iter(session.records))
        print("Projects:", ", ".join(session.projects))
        print(
            "open PROJECT | text | display | stem WIDTH | bridge Y | proof [WORDS] | undo | reload | quit"
        )
        print("glyph ID | preview [FIELD VALUE] | set FIELD VALUE")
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
                    letter = next(iter(session.records))
                elif cmd == "glyph":
                    if arg not in session.records:
                        raise ValueError("Unknown glyph ID")
                    letter = arg
                    for key, (row, index) in _coordinates(
                        session.records[letter]
                    ).items():
                        print(f"{key} = {row[index]}")
                    _terminal_preview(session, style, letter, [])
                elif cmd in ("preview", "set"):
                    if not arg and cmd == "preview":
                        _terminal_preview(session, style, letter, [])
                        continue
                    key, value = arg.split()
                    edits = _changes(session.records[letter], key, _number(value))
                    _terminal_preview(session, style, letter, edits)
                    if cmd == "set" and edits:
                        proposal = workspace.propose_change(
                            session.project, session.revision, edits
                        )
                        for change in proposal.diff:
                            print(
                                f"{change['path']} {change['old']} → {change['value']}"
                            )
                        if input("Save for both styles? [y/N] ").lower() == "y":
                            session.save(edits)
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


def _handle(record, recipe, key):
    """Return a design-space handle in the glyph's final, translated frame."""
    part_id, field = key.split("/", 1)
    part = next(p for p in record["primitives"] if p["id"] == part_id)
    row, index = _coordinates(record)[key]
    if isinstance(row, list):
        x, y = row
        axis = index
    elif part["type"] == "ring":
        x = part["cx"] + (part["rx"] if field == "rx" else 0)
        y = part["cy"] + (part["ry"] if field == "ry" else 0)
        axis = int(field.endswith("y"))
    else:
        endpoint = field[1:]
        x = part.get("x" + endpoint, part.get("x"))
        y = part.get("y" + endpoint, part.get("y"))
        if x is None:
            x = (part["x0"] + part["x1"]) / 2
        if y is None:
            y = (part["y0"] + part["y1"]) / 2
        axis = int(field.startswith("y"))
    left = min(
        _expand(p, recipe, record["id"]).bounds[0]
        for p in record["primitives"]
        if not p.get("hole")
    )
    carve = recipe["carve"]
    shift = carve["baseline_jitter"] * _noise(carve["seed"], record["id"])
    return x + recipe["spacing"]["left_sb"] - left, y + shift, axis


def _desktop(window, session):
    import tkinter as tk
    from tkinter import messagebox, ttk

    window.title("Font Forge · Control letters")
    window.minsize(760, 560)
    panel = ttk.Frame(window, padding=18)
    panel.pack(expand=True, fill="both")
    project = tk.StringVar(value=session.project)
    style = tk.StringVar(value="text")
    letter = tk.StringVar(value=next(iter(session.records)))
    stem, coord, status = tk.StringVar(), tk.StringVar(), tk.StringVar()
    field = tk.StringVar()
    drag = {}
    busy = refreshing = False
    row = ttk.Frame(panel)
    row.pack(fill="x")
    selectors = []
    for title, variable, choices, width in (
        ("Project", project, session.projects, 20),
        ("Style", style, list(session.styles), 9),
        ("Glyph", letter, list(session.records), 14),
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
    ttk.Label(fields, text="Style stem").pack(side="left", padx=6)
    stem_box = ttk.Entry(fields, textvariable=stem, width=7)
    stem_box.pack(side="left", padx=(0, 14))
    ttk.Label(fields, text="Shared coordinate").pack(side="left", padx=6)
    picker = ttk.Combobox(fields, textvariable=field, width=32, state="readonly")
    picker.pack(side="left", padx=(0, 8))
    value_box = ttk.Entry(fields, textvariable=coord, width=8)
    value_box.pack(side="left")
    selectors.append(picker)
    actions = ttk.Frame(panel)
    actions.pack(fill="x", pady=12)
    ttk.Label(panel, textvariable=status, wraplength=630).pack(anchor="w")

    def changes():
        edits = _changes(
            session.records[letter.get()], field.get(), _number(coord.get())
        )
        path, old = session.field(style.get(), "stem")
        value = int(stem.get())
        if value != old:
            if edits:
                raise ValueError("Save the style and shared drawing separately")
            edits.append({"path": path, "value": value})
        return edits

    def preview(event=None):
        nonlocal handle
        if refreshing or busy:
            return
        handle = None
        canvas.delete("all")
        dirty = True
        try:
            edits = changes()
            dirty = bool(edits)
            glyph, record, recipe = _render(session, style.get(), letter.get(), edits)
            hx, hy, axis = _handle(record, recipe, field.get())
            w, h = canvas.winfo_width(), canvas.winfo_height()
            top = max(800, hy + 60)
            bottom = min(-220, hy - 60)
            half = max(glyph.width / 2, abs(hx - glyph.width / 2)) + 70
            scale = min(h / (top - bottom), w / (half * 2))
            baseline = top * scale
            offset = (w - glyph.width * scale) / 2
            for y, label in ((0, "Baseline"), (recipe["metrics"]["cap_height"], "Cap")):
                cy = baseline - y * scale
                canvas.create_line(0, cy, w, cy, fill="#d7c6ad")
                canvas.create_text(12, cy - 12, text=label, anchor="w", fill="#75634b")
            glyph.draw(_CanvasPen(canvas, scale, offset, baseline))
            x, y = offset + hx * scale, baseline - hy * scale
            canvas.create_oval(
                x - 6,
                y - 6,
                x + 6,
                y + 6,
                fill="#c44913",
                outline="white",
                width=2,
                tags="handle",
            )
            handle = (axis, scale)
            direction = "vertically" if axis else "horizontally"
            status.set(
                f"{record['id']} · advance {glyph.width} · drag {direction} · "
                f"{'unsaved' if dirty else session.revision[:12]}"
            )
        except (ValueError, ForgeError) as exc:
            status.set(str(exc))
        for selector in selectors:
            selector.state(["disabled" if dirty else "!disabled"])

    handle = None

    def begin(event):
        if handle is not None and "handle" in canvas.gettags("current"):
            drag.update(
                x=event.x,
                y=event.y,
                value=_number(coord.get()),
                axis=handle[0],
                scale=handle[1],
            )

    def move(event):
        if drag and not busy:
            delta = drag["y"] - event.y if drag["axis"] else event.x - drag["x"]
            coord.set(str(drag["value"] + round(delta / drag["scale"])))

    canvas.bind("<ButtonPress-1>", begin)
    canvas.bind("<B1-Motion>", move)
    canvas.bind("<ButtonRelease-1>", lambda _event: drag.clear())

    def refresh(event=None):
        nonlocal refreshing
        if project.get() != session.project:
            try:
                session.open(project.get())
            except ForgeError as exc:
                project.set(session.project)
                status.set(str(exc))
                return
        refreshing = True
        selectors[2].configure(values=list(session.records))
        if letter.get() not in session.records:
            letter.set(next(iter(session.records)))
        options = _coordinates(session.records[letter.get()])
        picker.configure(values=list(options))
        if field.get() not in options:
            field.set("bridge/y" if "bridge/y" in options else next(iter(options)))
        row, index = options[field.get()]
        coord.set(str(row[index]))
        stem.set(str(session.field(style.get(), "stem")[1]))
        refreshing = False
        preview()

    def perform(action):
        nonlocal busy
        try:
            if action == "Save":
                edits = changes()
                if not edits:
                    status.set("No changes")
                    return
                proposal = session.workspace.propose_change(
                    session.project, session.revision, edits
                )
                details = "\n".join(
                    f"{item['path']} {item['old']} → {item['value']}"
                    for item in proposal.diff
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
                busy = True
                status.set("Building HERO STONE…")
                for control in [*selectors, *buttons, stem_box, value_box]:
                    control.state(["disabled"])
                task = pool.submit(session.proof, style.get(), "HERO STONE")

                def finish():
                    nonlocal busy
                    if not task.done():
                        window.after(100, finish)
                        return
                    busy = False
                    for control in [*selectors, *buttons, stem_box, value_box]:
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
    for selector in selectors:
        selector.bind("<<ComboboxSelected>>", refresh)
    canvas.bind("<Configure>", preview)
    for var in (stem, coord):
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
