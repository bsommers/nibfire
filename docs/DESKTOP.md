# Edit a glyph on the desktop or in a terminal

Use a trusted local workspace with an existing project. Follow the [installation guide](../README.md) first. Both clients work on the same projects and save through the same revision checks. The desktop editor requires Tkinter and a display. The terminal editor works over a plain text session.

Run the following from the parent of `projects/`. Skip initialization if you already have a project.

```sh
nibfire init mythic-uncial --extended
nibfire gui
```

![Glyph Studio with Bézier handles and a coordinate inspector](assets/studio.png)

## Shape a curve in the glyph studio

1. Choose the project, **text** and **S**. The paper grid uses 100 design units per square. The two vertical dashed lines mark the advance boundaries. Horizontal guides mark the cap height, x-height and baseline.
2. Look for the filled square anchors and small circular Bézier controls. The lines between them show the tangent directions. Click the upper control near the top of S or select `ribbon/segments/0/0/0` in **Shared drawing**. The active point turns orange and its X and Y values appear in the inspector.
3. Set **Snap** to 10, then drag the point. The X and Y values round to multiples of 10. For an exact comparison, enter X **370** and Y **730** manually. Numeric input boxes preserve the values you type. A snap interval of 0 turns off grid rounding. Dragging still moves in whole design units.
4. Set **Guide Y** to 730 to check the handle height. Clear that box to remove the extra line. Toggle **Guides** to hide the entire grid and **Nodes** to see the ink without the editing overlay. These controls only affect the session.
5. Choose **Save**. Review both paths and their previous and proposed values. Confirm to save the shared outline in both cuts. To discard the preview, choose **Reload**. Finish or discard the current draft before selecting another point or glyph.
6. Try **Undo**, then **Redo**. Each action asks for local confirmation. A new saved change starts a new branch and discards the previous redo path.

Moving one control changes the curve leading into or away from the anchor. It leaves the opposite handle in place. Moving an anchor also leaves its handles in place. Inspect the join after a change and adjust the handles individually to restore a smooth tangent. If the draft breaks the drawing, correct the numeric values or reload.

## Widen an O on the desktop

1. Choose your project, **text** and glyph **O**. The pale lines mark the baseline and cap height. The status line reports the advance, the horizontal space occupied by the glyph including its bearings.
2. Choose **bowl/rx** under **Shared drawing**. Its initial value is 293 design units. Enter **310** in the X box or drag the orange handle horizontally. The preview redraws immediately. The counter should remain open and the advance should increase by 34 units.
3. Choose **Save**. Check that the review shows `/glyphs/O/bowl/rx` moving from 293 to 310. Declining keeps the draft on screen. **Reload** discards it. The selectors stay locked until you save or return to the original value.
4. Switch to **display** and check the thicker ring. Shared coordinates affect both cuts. To try a heavier stem in Display only, change **Style stem** from 118 to 120 and save separately. The editor accepts one source file per review.
5. Choose **Build proof** to compile the selected cut and write an HTML specimen of HERO STONE. Wait for the build ID and workspace-relative file location. Open the file locally. For a custom sample use the terminal workflow below.

Use Tab and Shift+Tab to move between controls, arrows to select list entries, and the numeric box for precise edits. A scalar handle such as a radius moves on one axis. A Bézier point moves on both axes. The canvas shows a sampled drawing. Always judge final spacing and shapes in the compiled proof.

## Position combining marks

Open a new extended project for this exercise. A positioning anchor tells the shaping engine where to join a combining mark to a letter or to another mark. Moving one leaves the outline unchanged. The original eight-letter pilot has no combining marks.

1. Select **text**, glyph **x** and **anchor/top** under **Shared drawing**. The orange handle shows the generated position in the final glyph coordinate system. Drag it upward or increase Y by 20. Dragging respects **Snap**. Numeric entries accept whole design units between −4096 and 4096.
2. Choose **Save** and review `/anchors/x/top`. A manual position fixes the same absolute X and Y in **both** cuts. Compare Text and Display after any change to weight, bearings or anchors.
3. With the anchor still selected, choose **Build proof**. The proof shows the base and attached marks. Look at x́ for clearance. A precomposed letter such as é can bypass mark placement entirely.
4. Select **acutecomb**. Its **anchor/_top** attaches the acute to a base. Its **anchor/top** holds a further mark above the acute. Build a proof with **anchor/top** selected to see a stack. For marks below a base, the corresponding names are **anchor/_bottom** and **anchor/bottom**.
5. Return to **x**, select **anchor/top**, choose **Auto** and **Save**. This removes the override so each cut regenerates its own position from its outlines. **Reload** discards a draft. **Undo** and **Redo** also work for saved anchor edits.

In `nibfire tui`, enter the following commands after opening an extended project. The first `anchor` lists the current coordinates and whether each is generated or manual. The edit shows the effect on both cuts before confirmation. Enter explicit integer coordinates in the terminal. The two proof samples use a combining acute after x.

```text
glyph x
anchor
anchor top 300 580
y
proof x x́
display
anchor
proof x x́
anchor top auto
y
```

## Reuse a drawing

Try this in a scratch project. Select **H** as the target and **O** in the **Source glyph** list. Enter 650 for ΔX and 0 for ΔY. Choose **Add**. The existing H remains visible, with the linked O to its right. Inspect the preview and choose **Save**. The change lists the complete component array under `/components/H`. The result is one composite glyph, so typing H now draws both shapes. To remove the link, select its row and choose **Remove**, then save.

Components refer to a source glyph by ID. The drawing resolves them at build time. Changing the source O therefore changes every glyph that uses it. A component has an integer translation in design units along each axis. To change the offset, remove that reference and add it again with the desired position. Edit the original source glyph to change its control points. The target inspector exposes only its own native primitives. Avoid circular references and keep offsets between −2000 and 2000. Recheck advance and spacing after any change to a component.

## Try a radius edit in the terminal

Run `nibfire tui`. Enter one command at each prompt. The following sequence assumes the original O.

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

### Terminal points, guides and components

Type `glyph` alone to see available IDs. Try the next sequence in a disposable starter. The terminal asks for confirmation before each write. The two coordinates in the point command round to 370 and 730.

```text
glyph S
guide 730
snap 10
point ribbon/segments/0/0 374 728
y
undo
y
redo
y
snap 0
guide off
glyph H
component O 650 0
y
component
component remove 1
y
quit
```

Use `point` with the path of a point, omitting its final axis index. Use `set` for a single coordinate. Terminal snapping applies to `preview`, `set` and `point`. Component offsets are always explicit integers. The `component` command alone lists references in order, starting at 1. The preview marks a guide with dashes when it falls inside the sampled drawing.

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

Developers can run `uv run --locked --extra qa python -m unittest discover -s tests -p test_clients.py`. The desktop smoke test starts an isolated Xvfb session when Tkinter, xvfb-run and xauth are available. It checks a radius edit, cancellation, a snapped two-axis Bézier drag, undo, redo, component addition and removal, anchor dragging and automatic placement restoration.
