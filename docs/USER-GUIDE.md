# Make a first proof of Mythic Uncial

[Project home](../README.md) · [Documentation](INDEX.md) · [Interface contracts](CONTRACTS.md)

**Local developer preview.** Follow the [installation steps](../README.md#quick-start) through virtual environment activation. For this exercise use a fresh directory and omit the extended option. If you already created the extended project, keep it and use a different workspace for the pilot.

Use eight original uppercase letters to decide whether one set of letter structures can support two styles. **Text** should stay clear at reading sizes. **Display** should have enough weight and carved detail for a title card. A proof is a sample rendered with the built font. Eight capitals can reveal spacing problems, but they cannot establish paragraph readability.

[Workspace](#prepare-the-workspace) · [CLI](#build-from-the-command-line) · [Proofing](#read-the-proofs) · [TUI](#work-in-a-terminal) · [Desktop](#edit-on-the-desktop) · [Web](#review-in-a-browser) · [AI](#review-an-ai-proposal) · [Recovery](#troubleshoot-and-recover)

## Prepare the workspace

Choose a writable folder for your projects. Run the examples from that folder throughout. Start with an unused project name and original drawings. Keep records of who created the source and which permissions cover it. The engine's Apache-2.0 license alone does not document a font's redistribution rights.

```sh
font-forge init mythic-uncial
font-forge inspect mythic-uncial
```

Check the project name, style list and coverage. For all printable ASCII and 22 precomposed accents, use `font-forge init study --extended` in the same workspace. The negative test below applies to the pilot. For this tutorial use the Mythic Uncial starter design with **H O E N A R T S** and space. If the inventory is incomplete, resolve missing drawings before comparing proofs.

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

Run `font-forge tui` after initializing a project. At the prompt type one command per line. Start with `open mythic-uncial` if the workspace contains multiple projects.

```text
display
stem 112
y
proof NORTH STAR
undo
y
text
proof HERO STONE
quit
```

Review the path, old value and new value before answering y. The proof command builds a fresh cut, checks it and prints a local HTML path. Open the file in a browser. If another session changes the project, use `reload` before repeating your review.

## Edit on the desktop

Run `font-forge gui` on a machine with Tk and a graphical display. Select the project, Text and H. Choose **bridge/y** in **Shared coordinate** and change 336 to 350 on the 700-unit cap height. Watch the canvas as you type. Check that both ends of the bar meet the stems.

Choose **Save**, inspect the paths and confirm. To discard unsaved adjustments choose **Reload**. Choose **Build proof** and open the reported HTML path. Switch to Display and repeat the proof. Use **Undo** to restore the prior source. For drag handles, curve controls and terminal previews see [the glyph editor guide](DESKTOP.md). Save changes to one file at a time.

## Review in a browser

Run `font-forge web` and open the one-time address in the terminal. Use **Build both cuts** and compare the same sample at 14 and 72 px. The **Build ID** and **Source revision** controls identify the comparison. See [the web guide](WEB.md) for reviewing changes and recovering a stale session.

![The browser comparing Text and Display at the same size](assets/web.png)

## Review an AI proposal

After [connecting an MCP client](MCP.md), ask for a narrow change.

> Inspect mythic-uncial. Propose reducing the Display stem width by six design units. Leave the shared glyphs and Text unchanged. Show me the current value, proposed value, affected file and proof checks. Stop before applying changes.

Check the source revision and diff locally. Reject a proposal that touches unrelated files or uses stale values. Apply the reviewed edit locally, then repeat the Display proof. The assistant can point out differences. The designer decides whether to keep them.

## Troubleshoot and recover

| Symptom | Next step |
| --- | --- |
| Command unavailable | Activate the checkout’s virtual environment and check `font-forge --help`. |
| Project missing or name already used | Check the workspace root and inspect the existing project before creating another. Preserve existing work. |
| Style file rejected | Locate the reported field, check indentation and units, and restore the last valid value. |
| Empty S, open R or filled O | Stop the review. Inspect the shared curve or counter geometry, then rebuild both cuts. |
| Proof shows familiar system lettering | Confirm the font loaded, its path resolves and all sample characters are covered. Compare against the validation report. |
| Build and style disagree | Copy the ID from the matching successful build. A source edit requires a fresh build for a current proof. |
| Build interrupted | Keep the last successful build. Check storage and diagnostics, then retry from saved source. Ignore incomplete output. |

When reporting an issue, include the style, build ID, smallest reproducible sample, proof size, expected appearance and actual result. Remove private paths and session credentials. Share source material only when authorized.
