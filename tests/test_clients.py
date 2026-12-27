"""Exercise the local editors without depending on a physical display."""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import MagicMock, patch

from font_forge import ForgeError, Workspace, source
from font_forge.clients import _CanvasPen, _Session, tui
from font_forge.engine import make_ufo


class ClientTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.workspace = Workspace(self.root)
        self.workspace.init("pilot")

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
