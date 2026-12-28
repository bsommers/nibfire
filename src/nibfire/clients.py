"""Interactive local clients. Tk is optional for all other entry points."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pathops
import ufoLib2
from fontTools.pens.basePen import BasePen

from . import Workspace, engine, marks, source
from .drawing import _expand, _noise, bearings, draw
from .errors import ForgeError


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
    raise ForgeError("NOT_FOUND", "Create a project first with nibfire init")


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
        value = int(text)
    except ValueError:
        value = float(text)
    if not -4096 <= value <= 4096:
        raise ValueError("Use a finite coordinate between -4096 and 4096")
    return value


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


def _snap(value, interval):
    if not 0 <= interval <= 1000:
        raise ValueError("Use a snap interval between 0 and 1000")
    return round(value / interval) * interval if interval else value


def _pair(key):
    """Keep both axes of one control point in the same review."""
    if "/start/" in key or "/segments/" in key:
        base = key.rsplit("/", 1)[0]
        return [base + "/0", base + "/1"]
    return [key] if key else []


def _component_edit(record, items):
    if items == record.get("components", []):
        return []
    return [{"path": "/components/" + record["id"], "value": items}]


def _anchor_edit(record, name, value):
    if value is not None and not marks.valid_position(value):
        raise ValueError("Use anchor coordinates between -4096 and 4096")
    if record.get("anchors", {}).get(name) == value:
        return []
    return [{"path": f"/anchors/{record['id']}/{name}", "value": value}]


def _anchor_sample(records, letter, name):
    """Show attachment on a base and, for stacking anchors, on a mark."""
    record = records[letter]
    char = chr(record["unicode"]) if record["unicode"] is not None else "E"
    if char in marks.CHARACTERS:
        base = "x" if "x" in records else "H"
        return f"{base} {base}{char}" + (
            "" if name.startswith("_") else f" {base}{char}{char}"
        )
    samples = [
        char + chr(item["unicode"])
        for item in records.values()
        if "_" + name in marks.anchor_names(item)
    ]
    if not samples:
        raise ValueError(f"No matching combining marks for {name}")
    return " ".join([char, *samples])


def _component(items, command):
    result = list(items)
    if command.startswith("remove "):
        index = int(command.split(maxsplit=1)[1])
        if not 1 <= index <= len(items):
            raise ValueError("Select a listed component number")
        result.pop(index - 1)
    else:
        name, dx, dy = command.split()
        result.append({"glyph": name, "dx": int(dx), "dy": int(dy)})
    return result


def _render(session, style, letter, edits):
    record = deepcopy(session.records[letter])
    recipe = deepcopy(session.styles[style])
    fields = _coordinates(record)
    for edit in edits:
        if edit["path"] == f"/components/{letter}":
            record["components"] = edit["value"]
        elif edit["path"].startswith("/anchors/"):
            # Positioning anchors move independently of the preview ink.
            continue
        elif edit["path"] == f"/{style}/stroke/stem_width":
            recipe["stroke"]["stem_width"] = edit["value"]
        else:
            key = edit["path"].removeprefix(f"/glyphs/{letter}/")
            row, index = fields[key]
            row[index] = edit["value"]
    if not 1 <= recipe["stroke"]["stem_width"] <= 2000:
        raise ValueError("Stem width must be between 1 and 2000")
    preview = ufoLib2.Font()
    preview.info.unitsPerEm = session.document["upm"]
    glyph = preview.newGlyph(letter)
    glyph.unicode = record["unicode"]
    if record.get("components"):
        # Resolve only for composite previews. Ordinary node drags stay local.
        document = dict(session.document)
        document["glyphs"] = [
            record if g["id"] == letter else g for g in session.document["glyphs"]
        ]
        resolved = source.resolve(document)
        record = next(g for g in resolved["glyphs"] if g["id"] == letter)
    draw(glyph, record, recipe)
    if glyph.unicode is not None and chr(glyph.unicode) in marks.CHARACTERS:
        marks.attach(preview)
    return glyph, record, recipe


def _terminal_preview(session, style, letter, edits, guide=None):
    glyph, _, _ = _render(session, style, letter, edits)
    ink = pathops.Path()
    glyph.draw(ink.getPen())
    print(f"{letter} · {style} · advance {glyph.width} · {len(ink)} contours")
    left, bottom, right, top = ink.bounds
    step = max((right - left) / 44, (top - bottom) / 36, 1)
    if guide is not None:
        print(f"Horizontal guide at {guide}")
    for row in range(18):
        y = top - (row * 2 + 1) * step
        if y < bottom - step:
            break
        blank = "-" if guide is not None and abs(guide - y) < step else " "
        print(
            "".join(
                "#" if ink.contains((left + (col + 0.5) * step, y)) else blank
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
        revision, self.document, styles = source.load(self.root, name)
        self.project, self.revision, self.styles = name, revision, styles
        self.records = {record["id"]: record for record in self.document["glyphs"]}
        self._automatic = {}

    def anchors(self, style, letter, *, automatic=False):
        """Cache the generated positions per recipe until the next revision."""
        if style not in self._automatic:
            document = deepcopy(self.document)
            for record in document["glyphs"]:
                record.pop("anchors", None)
            font = engine.make_ufo(document, self.styles[style])
            self._automatic[style] = {
                glyph.name: {a.name: [a.x, a.y] for a in glyph.anchors}
                for glyph in font
            }
        positions = self._automatic[style][letter]
        if automatic:
            return positions
        return positions | self.records[letter].get("anchors", {})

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

    def redo(self):
        self.workspace.redo(self.project, self.revision)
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
        interval = 0
        guide = None
        letter = next(iter(session.records))
        print("Projects:", ", ".join(session.projects))
        print(
            "open PROJECT | text | display | stem WIDTH | bridge Y | proof [WORDS] | undo | reload | quit"
        )
        print("glyph ID | preview [FIELD VALUE] | set FIELD VALUE")
        print("anchor | anchor NAME X Y | anchor NAME auto")
        print(
            "point PATH X Y | snap STEP | guide Y/off | component [GLYPH DX DY / remove N] | redo"
        )
        while True:
            try:
                print(
                    f"{session.project}  {session.revision[:12]}  glyph {letter}  snap {interval}"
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
                elif cmd == "glyph" and not arg:
                    print(" ".join(session.records))
                elif cmd == "snap":
                    step = int(arg)
                    _snap(0, step)
                    interval = step
                elif cmd == "guide":
                    guide = None if arg == "off" else int(arg)
                    _terminal_preview(session, style, letter, [], guide)
                elif cmd == "glyph":
                    if arg not in session.records:
                        raise ValueError("Unknown glyph ID")
                    letter = arg
                    for key, (row, index) in _coordinates(
                        session.records[letter]
                    ).items():
                        print(f"{key} = {row[index]}")
                    _terminal_preview(session, style, letter, [], guide)
                elif cmd in ("preview", "set", "point", "component", "anchor"):
                    record = session.records[letter]
                    if not arg and cmd == "preview":
                        _terminal_preview(session, style, letter, [], guide)
                        continue
                    if cmd == "anchor":
                        anchors = session.anchors(style, letter)
                        if not arg:
                            for name, (x, y) in anchors.items():
                                manual = name in record.get("anchors", {})
                                print(name, x, y, "manual" if manual else "auto")
                            if not anchors:
                                print("No positioning anchors on this glyph")
                            continue
                        name, *parts = arg.split()
                        if name not in anchors:
                            raise ValueError("Use anchor to list available positions")
                        if parts == ["auto"]:
                            value = None
                        elif len(parts) == 2:
                            value = [int(n) for n in parts]
                        else:
                            raise ValueError("Use anchor NAME X Y or anchor NAME auto")
                        edits = _anchor_edit(record, name, value)
                        if not edits:
                            print("No changes")
                            continue
                        for cut in session.styles:
                            old = session.anchors(cut, letter)[name]
                            new = (
                                value
                                or session.anchors(cut, letter, automatic=True)[name]
                            )
                            print(f"{cut} {name} {old} → {new}")
                    elif cmd == "component":
                        items = record.get("components", [])
                        if not arg:
                            for number, item in enumerate(items, 1):
                                print(number, item)
                            if not items:
                                print("No components")
                            continue
                        edits = _component_edit(record, _component(items, arg))
                    elif cmd == "point":
                        base, x, y = arg.split()
                        edits = []
                        for axis, value in enumerate((x, y)):
                            edits.extend(
                                _changes(
                                    record,
                                    f"{base}/{axis}",
                                    _snap(_number(value), interval),
                                )
                            )
                    else:
                        key, value = arg.split()
                        edits = _changes(record, key, _snap(_number(value), interval))
                    if cmd != "anchor":
                        _terminal_preview(session, style, letter, edits, guide)
                    if cmd != "preview" and edits:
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
                elif cmd in ("undo", "redo"):
                    if input(f"{cmd.title()} the last edit? [y/N] ").lower() == "y":
                        (session.undo if cmd == "undo" else session.redo)()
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


def _handle(record, key):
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
    return x, y, axis


def _origin(record, recipe):
    """Source-to-drawn offset for a selected primitive and its control polygon."""
    left = min(
        _expand(p, recipe, record["id"]).bounds[0]
        for p in record["primitives"]
        if not p.get("hole")
    )
    carve = recipe["carve"]
    shift = carve["baseline_jitter"] * _noise(carve["seed"], record["id"])
    return bearings(record, recipe)[0] - left, shift


def _nodes(record):
    """Return selectable points and anchor/control pairs in native coordinates."""
    nodes, handles = {}, []
    for part in record["primitives"]:
        if "start" not in part:
            continue
        name = part["id"]
        first = previous = part["start"]
        nodes[f"{name}/start/0"] = first, "anchor"
        for i, segment in enumerate(part["segments"]):
            end = segment[-1]
            base = f"{name}/segments/{i}"
            if len(segment) == 3:
                handles.extend(((previous, segment[0]), (end, segment[1])))
                for j in (0, 1):
                    nodes[f"{base}/{j}/0"] = segment[j], "control"
            if end != first or i != len(part["segments"]) - 1:
                nodes[f"{base}/{len(segment) - 1}/0"] = end, "anchor"
            previous = end
    return nodes, handles


def _overlay(canvas, record, selection, transform):
    nodes, handles = _nodes(record)
    for start, end in handles:
        canvas.create_line(
            *transform(*start), *transform(*end), fill="#2889a8", width=1.5
        )
    for key, (point, kind) in nodes.items():
        x, y = transform(*point)
        if selection in _pair(key):
            continue
        painter = canvas.create_rectangle if kind == "anchor" else canvas.create_oval
        painter(
            x - 4,
            y - 4,
            x + 4,
            y + 4,
            fill="#0e7e95" if kind == "anchor" else "#fffdf7",
            outline="#0e7e95",
            width=2,
            tags=(kind, key),
        )


def _guides(canvas, w, h, baseline, scale, offset, width, metrics, extra):
    # Grid lines are anchored to the font origin, independent of canvas size.
    for x in range(round(offset % (100 * scale)), w, max(1, round(100 * scale))):
        canvas.create_line(x, 0, x, h, fill="#f0ece3")
    for step in range(-2, 9):
        y = baseline - step * 100 * scale
        canvas.create_line(0, y, w, y, fill="#f0ece3")
    for x in (offset, offset + width * scale):
        canvas.create_line(x, 0, x, h, fill="#c2d4cf", dash=(4, 4))
    lines = [("CAP", metrics["cap_height"]), ("X", metrics["x_height"]), ("BASE", 0)]
    if extra:
        if not -4096 <= int(extra) <= 4096:
            raise ValueError("Guide Y must be between -4096 and 4096")
        lines.append(("GUIDE", int(extra)))
    for title, value in lines:
        y = baseline - scale * value
        color = "#b45b33" if title == "GUIDE" else "#57787b"
        canvas.create_line(
            0,
            y,
            w,
            y,
            fill="#db9164" if title == "GUIDE" else "#afc7c4",
            dash=() if title == "BASE" else (6, 4),
        )
        canvas.create_text(
            14,
            y - 10,
            text=f"{title}  {value}",
            anchor="w",
            fill=color,
            font=("DejaVu Sans Mono", 9),
        )


def _skin(window, ttk):
    style = ttk.Style(window)
    style.theme_use("clam")
    window.option_add("*Font", "TkDefaultFont")
    window.option_add("*TCombobox*Listbox.background", "#132834")
    window.option_add("*TCombobox*Listbox.foreground", "#f3f7fb")
    style.configure(
        ".",
        background="#12232f",
        foreground="#f3f7fb",
        font=("DejaVu Sans", 10),
        bordercolor="#304452",
        lightcolor="#304452",
        darkcolor="#304452",
        fieldbackground="#0b1923",
        insertcolor="white",
        arrowcolor="#94c6d7",
    )
    style.configure(
        "TButton", padding=(10, 7), background="#203846", anchor="center", width=0
    )
    style.map("TButton", background=[("active", "#375561")])
    style.configure(
        "Save.TButton",
        background="#ff9d62",
        foreground="#10212e",
        font=("DejaVu Sans", 10, "bold"),
    )
    style.map("Save.TButton", background=[("active", "#ffc693")])
    style.configure("TEntry", padding=6)
    style.configure("TCombobox", padding=6)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", "#0b1923")],
        foreground=[("disabled", "#8496a2"), ("readonly", "#f3f7fb")],
        selectbackground=[("readonly", "#0b1923")],
        selectforeground=[("readonly", "#f3f7fb")],
    )
    style.configure(
        "Caption.TLabel", foreground="#95b7c5", font=("DejaVu Sans Mono", 9)
    )
    style.configure(
        "Accent.TLabel", foreground="#ffae76", font=("DejaVu Sans Mono", 10, "bold")
    )
    style.map("TCheckbutton", background=[("active", "#203846")])


def _desktop(window, session):
    import tkinter as tk
    from tkinter import messagebox, ttk

    window.title("Nibfire · Glyph studio")
    window.minsize(930, 650)
    window.geometry("1120x740")
    _skin(window, ttk)
    project = tk.StringVar(value=session.project)
    style = tk.StringVar(value="text")
    letter = tk.StringVar(
        value="S" if "S" in session.records else next(iter(session.records))
    )
    field, stem, status, metrics = (tk.StringVar() for _ in range(4))
    coord = [tk.StringVar(), tk.StringVar()]
    snap = tk.StringVar(value="1")
    extra = tk.StringVar()
    guides, show_points = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
    component = tk.StringVar(value="O")
    dx, dy = tk.StringVar(value="0"), tk.StringVar(value="0")
    drag, pending = {}, []
    busy = refreshing = dirty = False
    axis, scale = 0, 1
    reset_position = None

    header = tk.Frame(window, bg="#081321", padx=18, pady=12)
    header.pack(fill="x")
    tk.Label(
        header,
        text="Nibfire",
        font=("DejaVu Sans", 18, "bold"),
        fg="#ffac72",
        bg="#081321",
    ).pack(side="left")
    tk.Label(
        header,
        text="  /  GLYPH STUDIO",
        font=("DejaVu Sans Mono", 10),
        fg="#a6b9c7",
        bg="#081321",
    ).pack(side="left")
    main = ttk.Frame(window)
    main.pack(fill="both", expand=True)
    sidebar = ttk.Frame(main, padding=(18, 12))
    sidebar.pack(side="right", fill="y")
    desk = ttk.Frame(main)
    desk.pack(side="left", fill="both", expand=True)
    row = ttk.Frame(desk, padding=(14, 12))
    row.pack(fill="x")
    selectors = []
    for title, variable, choices, width in (
        ("Project", project, session.projects, 15),
        ("Style", style, list(session.styles), 8),
        ("Glyph", letter, list(session.records), 10),
    ):
        ttk.Label(row, text=title, style="Caption.TLabel").pack(side="left", padx=6)
        combo = ttk.Combobox(
            row, textvariable=variable, values=choices, width=width, state="readonly"
        )
        combo.pack(side="left", padx=(0, 8))
        selectors.append(combo)
    canvas = tk.Canvas(desk, width=490, height=390, bg="#fffdf7", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    footer = ttk.Frame(desk, padding=(16, 10))
    footer.pack(fill="x")
    ttk.Label(footer, textvariable=metrics, style="Caption.TLabel").pack(side="left")
    ttk.Label(
        footer, text="■ Node   ○ Control   ● Selected", style="Caption.TLabel"
    ).pack(side="right")
    tk.Label(
        window,
        textvariable=status,
        fg="#b1d1df",
        bg="#081321",
        height=2,
        font=("DejaVu Sans Mono", 9),
        anchor="w",
        justify="left",
        wraplength=890,
        padx=16,
    ).pack(fill="x")

    def section(title):
        ttk.Label(sidebar, text=title, style="Accent.TLabel").pack(
            anchor="w", pady=(14, 7)
        )

    def line():
        box = ttk.Frame(sidebar)
        box.pack(fill="x", pady=3)
        return box

    entries = []

    def entry(parent, label, var, width):
        ttk.Label(parent, text=label, style="Caption.TLabel").pack(
            side="left", padx=(0, 5)
        )
        widget = ttk.Entry(parent, textvariable=var, width=width)
        widget.pack(side="left", padx=(0, 7))
        entries.append(widget)
        return widget

    section("01   SHARED DRAWING")
    picker = ttk.Combobox(sidebar, textvariable=field, width=31, state="readonly")
    picker.pack(fill="x", pady=(0, 5))
    selectors.append(picker)
    positions = line()
    x_box = entry(positions, "X", coord[0], 7)
    y_box = entry(positions, "Y", coord[1], 7)
    reset_button = ttk.Button(positions, text="Auto", command=lambda: reset_anchor())
    stem_box = entry(line(), "Style stem width", stem, 8)
    section("02   CANVAS")
    view = line()
    ttk.Checkbutton(
        view, text="Guides", variable=guides, command=lambda: preview()
    ).pack(side="left")
    ttk.Checkbutton(
        view, text="Nodes", variable=show_points, command=lambda: preview()
    ).pack(side="right")
    rules = line()
    entry(rules, "Snap", snap, 5)
    entry(rules, "Guide Y", extra, 6)
    section("03   COMPONENTS")
    refs = tk.Listbox(
        sidebar,
        height=3,
        exportselection=False,
        background="#0b1923",
        foreground="#d7e7ec",
        selectbackground="#24637b",
        highlightthickness=0,
        borderwidth=0,
        font=("DejaVu Sans Mono", 10),
    )
    refs.pack(fill="x", pady=(0, 6))
    source_row = line()
    ttk.Label(source_row, text="Source glyph", style="Caption.TLabel").pack(side="left")
    comp_picker = ttk.Combobox(
        source_row, textvariable=component, width=14, state="readonly"
    )
    comp_picker.pack(side="right")
    offsets = line()
    entry(offsets, "ΔX", dx, 8)
    entry(offsets, "ΔY", dy, 8)
    actions = line()
    component_buttons = []
    for label in ("Add", "Remove"):
        button = ttk.Button(
            actions, text=label, command=lambda label=label: reuse(label)
        )
        button.pack(side="left", fill="x", expand=True, padx=2)
        component_buttons.append(button)

    def anchor_name():
        prefix, _, name = field.get().partition("/")
        if prefix == "anchor" and name in marks.anchor_names(
            session.records[letter.get()]
        ):
            return name
        return None

    def reset_anchor():
        nonlocal refreshing, reset_position
        name = anchor_name()
        reset_position = session.anchors(style.get(), letter.get(), automatic=True)[
            name
        ]
        refreshing = True
        for var, value in zip(coord, reset_position, strict=True):
            var.set(str(value))
        refreshing = False
        preview()

    def changes():
        name = anchor_name()
        if name:
            xy = [int(var.get()) for var in coord]
            current = session.anchors(style.get(), letter.get())[name]
            if xy == reset_position:
                xy = None
            elif xy == current:
                return []
            return _anchor_edit(session.records[letter.get()], name, xy)
        paths = _pair(field.get())
        if len(paths) == 1:
            edits = _changes(
                session.records[letter.get()], paths[0], _number(coord[axis].get())
            )
        else:
            edits = []
            for i, key in enumerate(paths):
                edits.extend(
                    _changes(
                        session.records[letter.get()], key, _number(coord[i].get())
                    )
                )
        edits.extend(_component_edit(session.records[letter.get()], pending))
        path, old = session.field(style.get(), "stem")
        value = int(stem.get())
        if value != old:
            if edits:
                raise ValueError("Save the style and shared drawing separately")
            edits.append({"path": path, "value": value})
        return edits

    def preview(event=None):
        nonlocal dirty, scale
        if refreshing or busy:
            return
        canvas.delete("all")
        dirty = True
        try:
            edits = changes()
            dirty = bool(edits)
            glyph, record, recipe = _render(session, style.get(), letter.get(), edits)
            w, h = canvas.winfo_width(), canvas.winfo_height()
            # Keep high and low translated components visible without moving
            # ordinary letters relative to the baseline.
            bounds = glyph.getControlBounds()
            top = max(805, bounds.yMax + 30)
            bottom = min(-255, bounds.yMin - 30)
            span = glyph.width or (bounds.xMax - bounds.xMin)
            name = anchor_name()
            if name:
                ax, ay = (int(var.get()) for var in coord)
                top, bottom = max(top, ay + 65), min(bottom, ay - 65)
                span = max(span, abs(2 * ax - glyph.width))
            scale = min(h / (top - bottom), w / (span + 230))
            baseline = (h + (top + bottom) * scale) / 2
            offset = (w - glyph.width * scale) / 2
            if guides.get():
                _guides(
                    canvas,
                    w,
                    h,
                    baseline,
                    scale,
                    offset,
                    glyph.width,
                    recipe["metrics"],
                    extra.get(),
                )
            glyph.draw(_CanvasPen(canvas, scale, offset, baseline))
            if name:
                x, y = offset + ax * scale, baseline - ay * scale
                canvas.create_line(x, y, x, baseline, fill="#ab592c", dash=(4, 4))
                canvas.create_oval(
                    x - 8,
                    y - 8,
                    x + 8,
                    y + 8,
                    fill="#ef7736",
                    outline="#163437",
                    width=2,
                    tags="handle",
                )
                override = (
                    edits[0]["value"] if edits else record.get("anchors", {}).get(name)
                )
                mode = "auto" if override is None else "manual"
                canvas.create_text(x, y - 19, text=f"{name} · {mode}", fill="#163437")
            elif show_points.get() and field.get():
                ox, oy = _origin(record, recipe)
                if glyph.width == 0:
                    ox += glyph.getBounds().xMin - bearings(record, recipe)[0]

                def screen(x, y):
                    return offset + (x + ox) * scale, baseline - (y + oy) * scale

                native = dict(
                    record,
                    primitives=record["primitives"][
                        : len(session.records[letter.get()]["primitives"])
                    ],
                )
                _overlay(canvas, native, field.get(), screen)
                hx, hy, _ = _handle(native, field.get())
                x, y = screen(hx, hy)
                canvas.create_oval(
                    x - 7,
                    y - 7,
                    x + 7,
                    y + 7,
                    fill="#ef7736",
                    outline="white",
                    width=2,
                    tags="handle",
                )
            metrics.set(f"{letter.get()}   /   {glyph.width} advance   /   1000 UPM")
            status.set(
                f"{'Unsaved draft' if dirty else 'Saved'}    {session.revision[:12]}    ·    "
                + (
                    "Drag the anchor or enter X and Y. Save for both cuts."
                    if name
                    else "Drag a node or edit its coordinates. Save to review."
                )
            )
        except (ValueError, ForgeError) as exc:
            status.set(str(exc))
        for selector in selectors:
            selector.state(["disabled" if dirty else "!disabled"])

    def select(key):
        nonlocal refreshing, axis, reset_position
        refreshing = True
        reset_position = None
        field.set(key)
        record = session.records[letter.get()]
        name = anchor_name()
        for widget in (stem_box, *component_buttons):
            widget.state(["disabled" if name else "!disabled"])
        if name:
            reset_button.pack(side="left")
            values = [str(n) for n in session.anchors(style.get(), letter.get())[name]]
        else:
            reset_button.pack_forget()
            selected = _pair(key)
            axis = _handle(record, key)[2] if key else 0
            values = ["", ""]
            for i, path in enumerate(selected):
                row, index = _coordinates(record)[path]
                values[i if len(selected) == 2 else axis] = str(row[index])
        for var, value, widget in zip(coord, values, (x_box, y_box), strict=True):
            var.set(value)
            widget.state(["!disabled" if value else "disabled"])
        refreshing = False
        preview()

    def begin(event):
        if busy or (not show_points.get() and not anchor_name()):
            return
        tags = canvas.gettags("current")
        if "anchor" in tags or "control" in tags:
            if dirty:
                status.set("Save or reload before selecting a different point.")
                return
            select(tags[1])
        elif "handle" not in tags:
            return
        drag.update(x=event.x, y=event.y, scale=scale, values=[v.get() for v in coord])

    def move(event):
        nonlocal refreshing
        if not drag or busy:
            return
        try:
            step = int(snap.get())
            _snap(0, step)
        except ValueError:
            status.set("Snap must be an integer from 0 to 1000.")
            return
        refreshing = True
        for i, delta in enumerate((event.x - drag["x"], drag["y"] - event.y)):
            value = drag["values"][i]
            if value:
                coord[i].set(
                    str(_snap(_number(value) + round(delta / drag["scale"]), step))
                )
        refreshing = False
        preview()

    def show_refs():
        refs.delete(0, "end")
        for part in pending:
            refs.insert("end", f" {part['glyph']}   ({part['dx']}, {part['dy']})")
        if not pending:
            refs.insert("end", " No linked glyphs")

    def reuse(label):
        try:
            if label == "Add":
                command = f"{component.get()} {dx.get()} {dy.get()}"
            else:
                if not refs.curselection() or not pending:
                    raise ValueError("Select a component to remove")
                command = f"remove {refs.curselection()[0] + 1}"
            proposed = _component(pending, command)
            _render(
                session,
                style.get(),
                letter.get(),
                _component_edit(session.records[letter.get()], proposed),
            )
            pending[:] = proposed
            show_refs()
            preview()
        except (ForgeError, ValueError) as exc:
            status.set(str(exc))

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
        choices = [name for name in session.records if name != letter.get()]
        comp_picker.configure(values=choices)
        if component.get() not in choices:
            component.set(choices[0] if choices else "")
        record = session.records[letter.get()]
        pending[:] = record.get("components", [])
        show_refs()
        options = list(_coordinates(record))
        options.extend(
            f"anchor/{name}" for name in session.anchors(style.get(), letter.get())
        )
        picker.configure(values=options)
        key = field.get()
        if key not in options:
            key = "bridge/y" if "bridge/y" in options else next(iter(options), "")
        stem.set(str(session.field(style.get(), "stem")[1]))
        select(key)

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
            elif action in ("Undo", "Redo"):
                if dirty:
                    status.set("Save or reload before navigating history.")
                    return
                if not messagebox.askyesno(
                    action, f"{action} the last saved edit?", parent=window
                ):
                    return
                (session.undo if action == "Undo" else session.redo)()
            elif action == "Reload":
                session.open(session.project)
            else:
                if changes():
                    status.set("Save or reload before proofing")
                    return
                name = anchor_name()
                sample = (
                    _anchor_sample(session.records, letter.get(), name)
                    if name
                    else "HERO STONE"
                )
                status.set(f"Building {sample}…")
                busy = True
                controls = [
                    *selectors,
                    *buttons,
                    *entries,
                    *component_buttons,
                    comp_picker,
                    reset_button,
                ]
                for control in controls:
                    control.state(["disabled"])
                task = pool.submit(session.proof, style.get(), sample)

                def finish():
                    nonlocal busy
                    if not task.done():
                        window.after(100, finish)
                        return
                    busy = False
                    for control in controls:
                        control.state(["!disabled"])
                    refresh()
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
    for label in ("Save", "Build proof", "Reload", "Redo", "Undo"):
        button = ttk.Button(
            header,
            text=label,
            command=lambda action=label: perform(action),
            style="Save.TButton" if label == "Save" else "TButton",
        )
        button.pack(side="right", padx=4)
        buttons.append(button)
    for selector in selectors:
        selector.bind("<<ComboboxSelected>>", refresh)
    canvas.bind("<Configure>", preview)
    canvas.bind("<ButtonPress-1>", begin)
    canvas.bind("<B1-Motion>", move)
    canvas.bind("<ButtonRelease-1>", lambda _event: drag.clear())
    for var in (stem, *coord, extra):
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
