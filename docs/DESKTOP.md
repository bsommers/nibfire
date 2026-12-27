# Edit a glyph on the desktop or in a terminal

Use a trusted local workspace with an existing project. Follow the [installation guide](../README.md) first. Both clients work on the same projects and save through the same revision checks. The desktop editor requires Tkinter and a display. The terminal editor works over a plain text session.

Run the following from the parent of `projects/`. Skip initialization if you already have a project.

```sh
font-forge init mythic-uncial --extended
font-forge gui
```

## Widen an O on the desktop

1. Choose your project, **text** and glyph **O**. The pale lines mark the baseline and cap height. The status line reports the advance, the horizontal space occupied by the glyph including its bearings.
2. Choose **bowl/rx** under **Shared coordinate**. Its initial value is 293 design units. Enter **310** in the adjacent box or drag the orange handle horizontally. The preview redraws immediately. The counter should remain open and the advance should increase by 34 units.
3. Choose **Save**. Check that the review shows `/glyphs/O/bowl/rx` moving from 293 to 310. Declining keeps the draft on screen. **Reload** discards it. The selectors stay locked until you save or return to the original value.
4. Switch to **display** and check the thicker ring. Shared coordinates affect both cuts. To try a heavier stem in Display only, change **Style stem** from 118 to 120 and save separately. The editor accepts one source file per review.
5. Choose **Build proof** to compile the selected cut and write an HTML specimen of HERO STONE. Wait for the build ID and workspace-relative file location. Open the file locally. For a custom sample use the terminal workflow below.

Use Tab and Shift+Tab to move between controls, arrows to select list entries, and the numeric box for precise edits. The orange handle follows one axis at a time. Select the other coordinate to move along the second axis. The canvas shows a sampled drawing. Always judge final spacing and shapes in the compiled proof.

## Try the same edit in the terminal

Run `font-forge tui`. Enter one command at each prompt. The following sequence assumes the original O.

```text
open mythic-uncial
text
glyph O
preview bowl/rx 310
set bowl/rx 310
y
proof NORTH SEA
display
proof NORTH SEA
quit
```

The `glyph` command selects a glyph by its case-sensitive source ID, lists its editable paths and prints an outline using text characters. `preview` with no arguments redraws the saved glyph. A trial value lasts only for that preview. The `set` command shows the proposed outline, validates both cuts and prints the old and new values. Answer **y** only after checking the paths. Any other response cancels the operation. The terminal outline is approximate and can miss very thin strokes.

The shortcuts `bridge 350` and `stem 120` still adjust the shared H crossbar and current style stem respectively. Use `reload` after an external change and select the glyph again.

## Reading coordinate names

The first component names a primitive within the selected glyph. Indices start at zero. Coordinates use a 1000-unit em with positive Y pointing up.

| Glyph | Shared coordinate | Meaning |
| --- | --- | --- |
| H | `bridge/y` | Height of the crossbar centerline |
| A | `left/x0` | Starting X of the left diagonal |
| O | `bowl/ry` | Outer vertical radius |
| S | `ribbon/start/0` | X of the contour start |
| S | `ribbon/segments/0/1/1` | Y of the second control of the first cubic segment |
| c | `part1/segments/0/1/0` | X of the second control of the first stroke segment in the extended starter |

For a segment, the three indices select segment, point and axis. Axis 0 is X and axis 1 is Y. A cubic has two controls and an endpoint. A straight segment has only its endpoint. Changing the start of a closed path also changes its final endpoint, and vice versa. Review both changes in the confirmation.

## Recovery and checks

* If an outline disappears while typing, complete the number and read the status. A radius smaller than the stroke can collapse the counter. Restore a valid value or reload.
* If another client saved first, copy your intended value, reload and check the new drawing before proposing it again. **Undo** in the GUI or `undo` in the terminal reverts the last saved edit after confirmation. Keep separate backups for longer history.
* If you see no project, verify the workspace directory. For missing Tk or a headless machine use the terminal editor.
* For a reproducible review, retain both build IDs and the source revision. See the [revision and undo guide](EDITING.md) for scripted changes.

Developers can run `uv run --locked python -m unittest discover -s tests -p test_clients.py`. The desktop smoke test starts an isolated Xvfb session when Tkinter, xvfb-run and xauth are available. It selects O, drags the radius, declines once and confirms the second review.
