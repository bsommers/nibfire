"""Exercise the local editors without depending on a physical display."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

from nibfire import ForgeError, Workspace, source
from nibfire.clients import _anchor_sample, _CanvasPen, _render, _Session, tui
from nibfire.engine import make_ufo


class ClientTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.workspace = Workspace(self.root)
        self.workspace.init("pilot")

    def test_mark_preview_matches_compiled_advance(self):
        self.workspace.init("extended", extended=True)
        session = _Session(self.root, self.workspace)
        session.open("extended")
        glyph, _, _ = _render(session, "display", "acutecomb", [])
        self.assertEqual(glyph.width, 0)
        self.assertEqual({a.name for a in glyph.anchors}, {"_top", "top"})
        self.assertIn("x\u0301", _anchor_sample(session.records, "x", "top"))
        self.assertEqual(_anchor_sample(session.records, "x", "bottom"), "x x\u0327")
        self.assertIn(
            "x\u0301\u0301", _anchor_sample(session.records, "acutecomb", "top")
        )
        self.assertNotIn(
            "x\u0301\u0301", _anchor_sample(session.records, "acutecomb", "_top")
        )

    def test_terminal_confirm_and_undo(self):
        output = io.StringIO()
        commands = ["display", "stem 120", "n", "bridge 350", "y", "undo", "y", "quit"]
        with patch("builtins.input", side_effect=commands), redirect_stdout(output):
            tui(self.root)
        self.assertIn("display stem 118 H bridge 350", output.getvalue())
        self.assertNotIn("display stem 120", output.getvalue())
        self.assertTrue(output.getvalue().rstrip().endswith("H bridge 336"))

    def test_terminal_recovers_from_invalid_input_and_eof(self):
        output = io.StringIO()
        with (
            patch(
                "builtins.input", side_effect=["stem bad", "open missing", EOFError()]
            ),
            redirect_stdout(output),
        ):
            tui(self.root)
        self.assertIn("Invalid input", output.getvalue())
        self.assertIn("NOT_FOUND", output.getvalue())

    def test_stale_edit_requires_reload(self):
        a = _Session(self.root, self.workspace)
        b = _Session(self.root, self.workspace)
        changes = [{"path": "/display/stroke/stem_width", "value": 120}]
        a.save(changes)
        with self.assertRaises(ForgeError) as error:
            b.save(changes)
        self.assertEqual(error.exception.code, "STALE_REVISION")
        b.open("pilot")
        self.assertEqual(b.field("display", "stem")[1], 120)

    def test_canvas_renders_ink_and_counters(self):
        _, doc, styles = source.load(self.root, "pilot")
        for recipe in styles.values():
            font = make_ufo(doc, recipe)
            for letter in "HOENARTS":
                with self.subTest(style=recipe["family"], letter=letter):
                    canvas = MagicMock()
                    font[letter].draw(_CanvasPen(canvas, 0.5, 0, 350))
                    colors = [
                        c.kwargs["fill"] for c in canvas.create_polygon.call_args_list
                    ]
                    self.assertEqual(
                        colors,
                        ["#163437", "#fffdf7"] if letter in "AOR" else ["#163437"],
                    )

    def test_terminal_scalar_preview_and_cancel(self):
        commands = ["glyph O", "preview bowl/rx 311", "set bowl/rx 319", "n", "quit"]
        output = io.StringIO()
        with patch("builtins.input", side_effect=commands), redirect_stdout(output):
            tui(self.root)
        self.assertIn("bowl/rx = 293", output.getvalue())
        self.assertIn("advance 732", output.getvalue())
        self.assertIn("/glyphs/O/bowl/rx 293 → 319", output.getvalue())
        current = _Session(self.root, self.workspace).records["O"]
        self.assertEqual(current["primitives"][0]["rx"], 293)

    def test_closed_contour_edit_preserves_both_endpoints(self):
        commands = ["glyph S", "set ribbon/start/0 459", "y", "quit"]
        output = io.StringIO()
        with patch("builtins.input", side_effect=commands), redirect_stdout(output):
            tui(self.root)
        self.assertIn("ribbon/segments/7/2/0 464 → 459", output.getvalue())
        curve = _Session(self.root, self.workspace).records["S"]["primitives"][0]
        self.assertEqual(curve["start"][0], 459)
        self.assertEqual(curve["start"], curve["segments"][-1][-1])

    def test_extended_control_point(self):
        self.workspace.init("extended", extended=True)
        commands = [
            "open extended",
            "glyph c",
            "set part1/segments/0/1/0 45",
            "y",
            "quit",
        ]
        with (
            patch("builtins.input", side_effect=commands),
            redirect_stdout(io.StringIO()),
        ):
            tui(self.root)
        session = _Session(self.root, self.workspace)
        session.open("extended")
        self.assertEqual(session.records["c"]["primitives"][0]["segments"][0][1][0], 45)

    def test_terminal_snap_guide_point_and_redo(self):
        output = io.StringIO()
        commands = [
            "glyph S",
            "guide 400",
            "snap 10",
            "point ribbon/segments/0/0 374 737",
            "y",
            "undo",
            "y",
            "redo",
            "y",
            "quit",
        ]
        with patch("builtins.input", side_effect=commands), redirect_stdout(output):
            tui(self.root)
        self.assertIn("Horizontal guide at 400", output.getvalue())
        self.assertIn("ribbon/segments/0/0/0 368 → 370", output.getvalue())
        record = _Session(self.root, self.workspace).records["S"]
        self.assertEqual(record["primitives"][0]["segments"][0][0], [370, 740])

    def test_terminal_component_preview_commit_and_remove(self):
        output = io.StringIO()
        commands = [
            "glyph H",
            "component H 0 0",
            "component O 650 0",
            "y",
            "component",
            "component remove 1",
            "y",
            "undo",
            "y",
            "quit",
        ]
        with patch("builtins.input", side_effect=commands), redirect_stdout(output):
            tui(self.root)
        self.assertIn("Circular", output.getvalue())
        self.assertIn("/components/H", output.getvalue())
        record = _Session(self.root, self.workspace).records["H"]
        self.assertEqual(record["components"], [{"glyph": "O", "dx": 650, "dy": 0}])

    def test_terminal_mark_anchors(self):
        self.workspace.init("marks", extended=True)
        commands = [
            "open pilot",
            "anchor",
            "open marks",
            "glyph acutecomb",
            "anchor",
            "anchor missing 10 20",
            "anchor _top -4097 20",
            "anchor _top 0 490",
            "n",
            "anchor _top -20 480",
            "y",
            "display",
            "anchor",
            "anchor _top auto",
            "y",
            "undo",
            "y",
            "quit",
        ]
        output = io.StringIO()
        with patch("builtins.input", side_effect=commands), redirect_stdout(output):
            tui(self.root)
        result = output.getvalue()
        self.assertIn("No positioning anchors", result)
        self.assertIn("Use anchor to list", result)
        self.assertIn("between -4096 and 4096", result)
        self.assertIn("_top -20 480 manual", result)
        self.assertIn("/anchors/acutecomb/_top [-20, 480] → None", result)
        session = _Session(self.root, self.workspace)
        session.open("marks")
        self.assertEqual(session.records["acutecomb"]["anchors"], {"_top": [-20, 480]})
        session.redo()
        self.assertNotIn("anchors", session.records["acutecomb"])

    def test_desktop_drag_and_confirm(self):
        """Run under xvfb-run when available. Never connect to the user's display."""
        import importlib.util
        import shutil
        import subprocess
        import sys

        if not (
            shutil.which("xvfb-run")
            and shutil.which("xauth")
            and importlib.util.find_spec("tkinter")
        ):
            self.skipTest("requires Tk, xvfb-run and xauth")
        self.workspace.init("studio", extended=True)
        subprocess.run(
            [
                "xvfb-run",
                "-a",
                sys.executable,
                str(Path(__file__).resolve()),
                str(self.root),
            ],
            check=True,
            timeout=20,
        )
        self.assertGreater(
            _Session(self.root, self.workspace).records["O"]["primitives"][0]["rx"], 293
        )


def _exercise_tk(root):
    import tkinter as tk
    from tkinter import ttk

    from nibfire.clients import _desktop

    def children(node):
        for child in node.winfo_children():
            yield child
            yield from children(child)

    with Workspace(root) as workspace:
        session = _Session(root, workspace)
        window = tk.Tk()
        errors = []
        window.report_callback_exception = lambda _, error, tb: errors.append(error)

        def exercise():
            try:
                widgets = list(children(window))
                field, component, project, _, letter = (
                    w for w in widgets if isinstance(w, ttk.Combobox)
                )
                for selector, name in ((letter, "O"), (field, "bowl/rx")):
                    selector.set(name)
                    selector.event_generate("<<ComboboxSelected>>")
                canvas = next(w for w in widgets if isinstance(w, tk.Canvas))
                x1, y1, x2, y2 = canvas.coords("handle")
                x, y = round((x1 + x2) / 2), round((y1 + y2) / 2)
                canvas.event_generate("<Motion>", x=x, y=y)
                canvas.event_generate("<ButtonPress-1>", x=x, y=y)
                canvas.event_generate("<B1-Motion>", x=x + 6, y=y)
                canvas.event_generate("<ButtonRelease-1>", x=x + 6, y=y)
                save = next(
                    w
                    for w in widgets
                    if isinstance(w, ttk.Button) and w["text"] == "Save"
                )
                with patch(
                    "tkinter.messagebox.askyesno", side_effect=[False, True]
                ) as review:
                    save.invoke()
                    if session.records["O"]["primitives"][0]["rx"] != 293:
                        raise AssertionError("Cancelled change was applied")
                    save.invoke()
                    if "/glyphs/O/bowl/rx" not in review.call_args.args[1]:
                        raise AssertionError("Unexpected review target")

                buttons = {w["text"]: w for w in widgets if isinstance(w, ttk.Button)}
                entries = [w for w in widgets if type(w) is ttk.Entry]
                _, _, _, snap, guide, dx, _ = entries
                letter.set("S")
                letter.event_generate("<<ComboboxSelected>>")
                snap.delete(0, "end")
                snap.insert(0, "10")
                guide.insert(0, "380")
                coords = canvas.coords("ribbon/segments/0/0/0")
                x, y = (
                    round((coords[0] + coords[2]) / 2),
                    round((coords[1] + coords[3]) / 2),
                )
                canvas.event_generate("<Motion>", x=x, y=y)
                canvas.event_generate("<ButtonPress-1>", x=x, y=y)
                canvas.event_generate("<B1-Motion>", x=x + 9, y=y + 6)
                canvas.event_generate("<ButtonRelease-1>", x=x + 9, y=y + 6)
                if field.get() != "ribbon/segments/0/0/0":
                    raise AssertionError("Click failed to select a Bézier handle")
                with patch("tkinter.messagebox.askyesno", return_value=True):
                    save.invoke()
                    curve = session.records["S"]["primitives"][0]
                    point = curve["segments"][0][0]
                    if point[0] % 10 or point[1] % 10 or point[1] >= 740:
                        raise AssertionError("Two-axis drag did not snap")
                    buttons["Undo"].invoke()
                    if session.records["S"]["primitives"][0]["segments"][0][0] != [
                        368,
                        740,
                    ]:
                        raise AssertionError("Undo failed")
                    buttons["Redo"].invoke()
                    if session.records["S"]["primitives"][0]["segments"][0][0] != point:
                        raise AssertionError("Redo failed")
                    component.set("O")
                    dx.delete(0, "end")
                    dx.insert(0, "600")
                    buttons["Add"].invoke()
                    save.invoke()
                    if session.records["S"]["components"] != [
                        {"glyph": "O", "dx": 600, "dy": 0}
                    ]:
                        raise AssertionError("Linked glyph was not saved")
                    refs = next(w for w in widgets if isinstance(w, tk.Listbox))
                    refs.selection_set(0)
                    buttons["Remove"].invoke()
                    save.invoke()
                    if session.records["S"].get("components"):
                        raise AssertionError("Component removal failed")
                    for selector, key in (
                        (project, "studio"),
                        (letter, "x"),
                        (field, "anchor/top"),
                    ):
                        if key not in selector["values"]:
                            raise AssertionError(f"Missing choice {key}")
                        selector.set(key)
                        selector.event_generate("<<ComboboxSelected>>")
                    initial = session.anchors("text", "x")["top"]
                    x1, y1, x2, y2 = canvas.coords("handle")
                    x, y = round((x1 + x2) / 2), round((y1 + y2) / 2)
                    canvas.event_generate("<Motion>", x=x, y=y)
                    canvas.event_generate("<ButtonPress-1>", x=x, y=y)
                    canvas.event_generate("<B1-Motion>", x=x + 15, y=y - 15)
                    canvas.event_generate("<ButtonRelease-1>", x=x + 15, y=y - 15)
                    save.invoke()
                    xy = session.records["x"]["anchors"]["top"]
                    if (
                        xy[0] <= initial[0]
                        or xy[1] <= initial[1]
                        or any(v % 10 for v in xy)
                    ):
                        raise AssertionError("Anchor drag did not snap in both axes")
                    if session.anchors("display", "x")["top"] != xy:
                        raise AssertionError("Override was not shared across styles")
                    buttons["Auto"].invoke()
                    save.invoke()
                    if (
                        session.anchors("text", "x")["top"] != initial
                        or "anchors" in session.records["x"]
                    ):
                        raise AssertionError("Automatic placement was not restored")
            finally:
                window.destroy()

        window.after(150, exercise)
        _desktop(window, session)
        if errors:
            raise errors[0]


if __name__ == "__main__":
    import sys

    _exercise_tk(Path(sys.argv[1]))
