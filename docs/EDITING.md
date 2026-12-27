# Review a change and undo it

Use a dedicated, trusted local workspace on a POSIX filesystem. Install the [development build](../README.md) and create the project once with `nibfire init mythic-uncial`. Run the remaining commands from the same workspace. Use Git or another backup for long-term history.

## Raise the H crossbar

Inspect the current design and copy its revision into the shell variable. Substitute the actual revision for the placeholder.

```sh
nibfire inspect mythic-uncial
REV='REPLACE_WITH_CURRENT_REVISION'
PATCH='[{"path":"/glyphs/H/bridge/y","value":350}]'
nibfire propose mythic-uncial --revision "$REV" --changes "$PATCH" --json
```

The starter crossbar sits at 336 design units. A proposal should report a change to 350 and identify **both** styles. It writes nothing. Check the paths, old values and proposed values. To decline, stop here. To accept, run the next command using the same reviewed input.

```sh
nibfire apply mythic-uncial --revision "$REV" --changes "$PATCH" --confirm
```

Use the returned **revision** for the next build. The **undo_reference** is the revision that undo would restore.

```sh
NEW='REPLACE_WITH_RETURNED_REVISION'
nibfire build mythic-uncial --style text --revision "$NEW"
nibfire build mythic-uncial --style display --revision "$NEW"
```

Review both cuts with the [proof workflow](USER-GUIDE.md). To restore the original crossbar, use the current revision.

```sh
nibfire undo mythic-uncial --revision "$NEW" --confirm
```

## Try a single-cut change from Python

The following program asks for confirmation before changing a starter project. Run it in an interactive terminal. An application embedding this API must supply its own local confirmation step.

```python
from pathlib import Path
from nibfire import Workspace

with Workspace(Path.cwd()) as workspace:
    project = "mythic-uncial"
    revision = workspace.inspect_project(project).revision
    changes = [{"path": "/display/stroke/stem_width", "value": 120}]
    review = workspace.propose_change(project, revision, changes)
    print(review.diff, review.affected_styles)
    if input("Apply these changes? [y/N] ").strip().lower() == "y":
        result = workspace.apply_change(project, revision, changes)
        print(result.revision, result.undo_reference)
```

## Move a control point

Curve and stroke edits address a single numeric coordinate. Look up the glyph ID and primitive ID in `glyphs.json`. Use zero-based decimal indices without a sign or leading zeros. Coordinate 0 is x and 1 is y.

| Example path | Target |
| --- | --- |
| `/glyphs/R/bowl/start/0` | x of the starting point |
| `/glyphs/R/bowl/segments/0/0/1` | y of the first control point in the first cubic segment |
| `/glyphs/R/bowl/segments/2/2/0` | x of the endpoint in the third cubic segment |

A cubic segment stores two controls followed by its endpoint. A straight stroke segment stores just its endpoint at index 0. For closed contours, moving the start also requires an explicit change to the last endpoint in the same transaction. The following JSON moves the start of the starter R bowl two units right and raises its first control four units.

```json
[
  {"path": "/glyphs/R/bowl/start/0", "value": 102},
  {"path": "/glyphs/R/bowl/segments/2/2/0", "value": 102},
  {"path": "/glyphs/R/bowl/segments/0/0/1", "value": 704}
]
```

Review the entire change list before applying it. Both cuts share the updated shape. Rebuild both and inspect the join of the bowl and stem.

## Adjust kerning

In an extended project, try `[{"path":"/kerning/AV","value":-54}]` as the changes list. The existing value is −62. This adds eight design units of space between A and V in both cuts. Review the diff and proof AVATAR before and after. Only existing pairs can be changed through this interface.

## Add Q using O as a component

On the eight-letter starter, add Q by reusing the round form of O and drawing a separate tail. The following change list works with `nibfire propose`, the Python API and assistant review tools. Save it to a local file named `q.json` outside the project source directory.

```json
[
  {"path": "/components/Q", "value": [{"glyph": "O", "dx": 0, "dy": 0}]},
  {"path": "/drawing/Q", "value": [
    {"id": "tail", "type": "diagonal", "x0": 400, "y0": 160, "x1": 600, "y1": -50}
  ]}
]
```

```sh
nibfire inspect mythic-uncial
REV='REPLACE_WITH_CURRENT_REVISION'
PATCH=$(cat q.json)
nibfire propose mythic-uncial --revision "$REV" --changes "$PATCH" --json
```

On an extended starter this **replaces the existing Q design**. Inspect the old values before applying it. To see the proposed drawing without saving, use the following Python example in the same workspace.

```python
import json
from pathlib import Path
from nibfire import Workspace, edits, source

root = Path.cwd()
project = "mythic-uncial"
with Workspace(root) as workspace:
    revision = workspace.inspect_project(project).revision
changes = json.loads(Path("q.json").read_text(encoding="utf-8"))
candidate, document, styles = edits.preview(root, project, revision, changes)
expanded = source.resolve(document)
print(candidate, next(g for g in expanded["glyphs"] if g["id"] == "Q"))
```

The candidate revision matches what applying the same changes to the same revision would save. The editable document retains a reference to O. Each build expands the current O into Q and shifts its coordinates by the specified design units. Later edits to O therefore affect both letters. The final left bearing is calculated from the combined ink bounds, so translating an entire glyph horizontally may leave its appearance unchanged.

- `/drawing/<glyph-id>` replaces the native primitives of one glyph. `/components/<glyph-id>` replaces its reference list. The two lists are additive. Either can be empty provided the resulting glyph still draws ink.
- Use existing glyph IDs or create [supported glyphs](SCRIPTS.md) using their IDs, such as `Q`, `zero` or `alpha`. Space and special glyphs are generated separately. Use `/glyphs/...` to adjust native coordinates on an existing glyph. A single proposal cannot replace a drawing and patch individual coordinates of that same drawing.
- Each reference requires a glyph ID and integer `dx` and `dy` from −2,000 through 2,000. Reference at most 32 components directly. Expanded glyphs allow 256 primitives and 16 levels of nesting. Missing targets and cycles reject the entire edit.
- After approving the proposal, apply the same revision and changes as in the crossbar example. Rebuild both cuts and try QOQ. Review how the tail meets the ring. Check the family rights record before packaging an edited project.

## Undo and redo across sessions

Pass the **current** revision to each operation. Use the revision returned by undo to redo that edit.

```sh
nibfire inspect mythic-uncial
CURRENT='REPLACE_WITH_CURRENT_REVISION'
nibfire undo mythic-uncial --revision "$CURRENT" --confirm
RESTORED='REPLACE_WITH_REVISION_RETURNED_BY_UNDO'
nibfire redo mythic-uncial --revision "$RESTORED" --confirm
```

History persists after closing Nibfire and has no fixed step limit. Repeated undo walks earlier edits. Redo moves forward until the most recent save. Saving a new change after undo discards the redo branch. If a matching v0.2 single-step entry exists when history starts, it becomes the first undo entry.

## Limits and recovery

- A transaction accepts 1–64 distinct changes to **one** source file. Use `/text/<group>/<field>`, `/display/<group>/<field>`, `/glyphs/<glyph-id>/<primitive-id>/<field>` or the special drawing, component and kerning paths described above. The pilot requires H, O, E, N, A, R, T and S with matching uppercase code points.
- The edit service validates both outlines before saving. Rebuild and inspect the binaries separately. Saving normalizes JSON or YAML formatting and removes comments in the edited file. Undo restores the original bytes.
- Revisions hash parsed sources. Whitespace and comments do not change a revision. A stale revision rejects the transaction. Reload, inspect and review again. The service uses an advisory directory lock and atomic replacement. Avoid concurrent external writes from editors that ignore the lock.
- Private `.undo-history` and `.undo-node-*` files live beside the source. Each edit can retain a full source file. Storage grows with use, including abandoned branches. Keep these files private and exclude them from version control. Use a separate backup for long-term recovery.
- After interruption, run inspect before retrying. A saved history index covers the revisions before and after the atomic replacement, so either can be recovered. An orphan `.forge-*` staging file is ignored. A different external revision can leave history unavailable. If a history entry is missing or damaged, use your backup. Do not manually apply recovery files from untrusted projects.
