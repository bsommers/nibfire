# Make a first proof of Mythic Uncial

[Project home](../README.md) · [Documentation](INDEX.md) · [Interface contracts](CONTRACTS.md)

**Design preview.** This guide describes the planned product. The repository currently contains specifications and development checks. There is no application to install yet. All commands, controls and expected results below are proposed user journeys.

Use eight original uppercase letters to decide whether one set of letter structures can support two styles. **Text** should stay clear at reading sizes. **Display** should have enough weight and carved detail for a title card. A proof is a sample rendered with the built font. Eight capitals can reveal spacing problems, but they cannot establish paragraph readability.

[Workspace](#prepare-the-workspace) · [CLI](#build-from-the-command-line) · [Proofing](#read-the-proofs) · [TUI](#work-in-a-terminal) · [Desktop](#edit-on-the-desktop) · [Web](#review-in-a-browser) · [AI](#review-an-ai-proposal) · [Recovery](#troubleshoot-and-recover)

## Prepare the workspace

Once the application ships, choose a writable folder for your projects. Run the examples from that folder throughout. Start with an unused project name and original drawings. Keep records of who created the source and which permissions cover it. The engine's Apache-2.0 license alone does not document a font's redistribution rights.

```sh
font-forge init mythic-uncial
font-forge inspect mythic-uncial
```

Check the project name, style list and coverage. For this tutorial use the Mythic Uncial starter design with **H O E N A R T S** and space. If the inventory is incomplete, resolve missing drawings before comparing proofs.

| Workspace path | What to do there |
| --- | --- |
| `projects/mythic-uncial/glyphs.json` | Edit shared structures, such as the height of the crossbar in H. Rebuild both styles after a shared change. |
| `projects/mythic-uncial/text.yaml` | Adjust the lighter cut, including its stroke widths. |
| `projects/mythic-uncial/display.yaml` | Tune the heavier cut independently. |
| `output/<build_id>/` | Review generated artifacts. Make lasting edits in the source files above. |

Keep a copy of your source before experimenting. Save the build ID alongside review notes so a second reviewer can identify the exact proof.

## Build from the command line

Build the Text cut first. Copy the returned `build_id` into the shell variable below, replacing the example placeholder. Stop on a failed command and read the diagnostic before proceeding.

```sh
font-forge build mythic-uncial --style text
TEXT_ID='REPLACE_WITH_TEXT_BUILD_ID'
font-forge validate mythic-uncial --style text --build-id "$TEXT_ID"
font-forge specimen mythic-uncial --style text --build-id "$TEXT_ID"
```

Repeat for Display using the second build's own ID.

```sh
font-forge build mythic-uncial --style display
DISPLAY_ID='REPLACE_WITH_DISPLAY_BUILD_ID'
font-forge validate mythic-uncial --style display --build-id "$DISPLAY_ID"
font-forge specimen mythic-uncial --style display --build-id "$DISPLAY_ID"
```

Expect a separate static font for each style. Open the proof locations returned by the specimen commands. Check that the reported project, style and build ID agree with your notes. Keep the generated files together so relative references still resolve.

## Read the proofs

Start at the intended size, then compare both styles at the same size to isolate design differences. Use these strings in the proof view or as a checklist for a reviewer.

| Sample | Inspect | A reason to revise |
| --- | --- | --- |
| `HHHOHHH` | At 14–18 px, compare straight stems with the round O. | O appears smaller or the enclosed white space closes. |
| `HEART STONE` | At 16 px, look at spacing within and between words. | The gap at T looks like a word break. |
| `NORTH STAR` | At 72 px, follow the N diagonal, R bowl and leg, and both bends of S. | A join has a seam, R is incomplete or S disappears. |
| `EARTH` | Compare both cuts at 72 px. | The heavier cut loses the opening inside A or fills the middle of E. |

Use only covered characters for the first comparison. As a negative test try `RIVER`. The proof should flag I and V as missing. A fallback font can make incomplete work look finished.

For a controlled experiment, change only Display's stem width, for example from 118 to 112 design units on a 1,000-unit grid. Build, validate and proof Display again. Compare the old and new A and O at the same zoom. Record the two IDs, the value changed and whether the openings improved. Keep Text as a reference. If the result gets worse, restore the original value.

## Work in a terminal

Launch `font-forge tui` from the workspace. This is the keyboard-oriented route for reviewing multiple builds.

1. Choose **mythic-uncial** in the project list. Check the workspace path before editing.
2. Select **Display**, then **A**. Read the numeric measurements and any warnings in the details pane.
3. Move focus to the style fields. Enter the trial stem width, check the old and new values in the change list, and save or cancel.
4. Choose **Build**, then select the completed build by ID. Run **Validate** and **Specimen** on that selection. If a check fails, navigate from its diagnostic to the affected glyph or field.
5. Open the proof in a graphics-capable viewer for the visual comparison. Keep the text report for coverage and metrics.

The intended keyboard path uses Tab and Shift+Tab between regions, arrows within lists, Enter to activate a control and Escape to dismiss a dialog. Each status should have a text label, including failures when terminal color is disabled.

## Edit on the desktop

Launch `font-forge gui`, open the project and select **H** in the shared glyph list. Try moving its crossbar.

1. Select the horizontal bar on the canvas or in the named primitive list. Confirm the inspector identifies the shared H rather than a style parameter.
2. On a 700-unit cap height, try raising the bar from 336 to 350 units. Use the numeric position field for a precise keyboard edit. The cap height is the distance from the baseline to the top of a flat capital.
3. Compare the space above and below the bar in both styles. At high zoom, check that both ends still meet the stems. Return to reading size before judging balance.
4. Review the diff. Only H should change in the shared source. Cancel unintended changes or save, then rebuild and validate both cuts.

Use the labeled list and numeric fields for a complete edit without dragging. The planned inspector should expose coordinates, units and validation results to assistive technology. A text description of the change lets another person review it without interpreting an overlay.

## Review in a browser

Run `font-forge web` from the workspace and open the local session address printed by the launcher. Keep that address private. Use the local launcher to end the session when finished.

1. Confirm the workspace and open **mythic-uncial**. Select the saved Text and Display builds by ID.
2. Set the same sample and size in both panes. Use browser zoom for navigation and check the proof's own size control before recording measurements.
3. With keyboard navigation, move between the proof, coverage list and diagnostic details. Each missing character should be named in text. Compare build IDs before acting on a warning.
4. If another client saved a change while the tab was open, keep a copy of your proposed values, reload the current source and review the difference before applying anything.

## Review an AI proposal

After [connecting an MCP client](MCP.md), ask for a narrow change.

> Inspect mythic-uncial. Propose reducing the Display stem width by six design units. Leave the shared glyphs and Text unchanged. Show me the current value, proposed value, affected file and proof checks. Stop before applying changes.

Check the source revision and diff locally. Reject a proposal that touches unrelated files or uses stale values. Apply the reviewed edit locally, then repeat the Display proof. The assistant can point out differences. The designer decides whether to keep them.

## Troubleshoot and recover

| Symptom | Next step |
| --- | --- |
| Command unavailable | This is expected during specification work. Check the [project status](STATE.md) before attempting an install. |
| Project missing or name already used | Check the workspace root and inspect the existing project before creating another. Preserve existing work. |
| Style file rejected | Locate the reported field, check indentation and units, and restore the last valid value. |
| Empty S, open R or filled O | Stop the review. Inspect the shared curve or counter geometry, then rebuild both cuts. |
| Proof shows familiar system lettering | Confirm the font loaded, its path resolves and all sample characters are covered. Compare against the validation report. |
| Build and style disagree | Copy the ID from the matching successful build. A source edit requires a fresh build for a current proof. |
| Build interrupted | Keep the last successful build. Check storage and diagnostics, then retry from saved source. Ignore incomplete output. |

When reporting an issue, include the style, build ID, smallest reproducible sample, proof size, expected appearance and actual result. Remove private paths and session credentials. Share source material only when authorized.
