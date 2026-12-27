# Review a change and undo it

Use a dedicated, trusted local workspace on a POSIX filesystem. Install the [development build](../README.md) and create the project once with `font-forge init mythic-uncial`. Run the remaining commands from the same workspace. Use Git or another backup for long-term history.

## Raise the H crossbar

Inspect the current design and copy its revision into the shell variable. Substitute the actual revision for the placeholder.

```sh
font-forge inspect mythic-uncial
REV='REPLACE_WITH_CURRENT_REVISION'
PATCH='[{"path":"/glyphs/H/bridge/y","value":350}]'
font-forge propose mythic-uncial --revision "$REV" --changes "$PATCH" --json
```

The starter crossbar sits at 336 design units. A proposal should report a change to 350 and identify **both** styles. It writes nothing. Check the paths, old values and proposed values. To decline, stop here. To accept, run the next command using the same reviewed input.

```sh
font-forge apply mythic-uncial --revision "$REV" --changes "$PATCH" --confirm
```

Use the returned **revision** for the next build. The **undo_reference** is the revision that undo would restore.

```sh
NEW='REPLACE_WITH_RETURNED_REVISION'
font-forge build mythic-uncial --style text --revision "$NEW"
font-forge build mythic-uncial --style display --revision "$NEW"
```

Review both cuts with the [proof workflow](USER-GUIDE.md). To restore the original crossbar, use the current revision.

```sh
font-forge undo mythic-uncial --revision "$NEW" --confirm
```

## Try a single-cut change from Python

The following program asks for confirmation before changing a starter project. Run it in an interactive terminal. An application embedding this API must supply its own local confirmation step.

```python
from pathlib import Path
from font_forge import Workspace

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

## Limits and recovery

- Each review replaces 1–64 distinct existing numeric fields in **one** file. Use `/text/<group>/<field>`, `/display/<group>/<field>` or `/glyphs/<letter>/<primitive-id>/<field>`. Cubic point arrays and identity fields cannot be edited this way. The pilot requires H, O, E, N, A, R, T and S, with their matching uppercase code points.
- The edit service validates both outlines before saving. Rebuild and inspect the binaries separately. Saving normalizes JSON or YAML formatting and removes comments in the edited file. Undo restores the original bytes.
- Revisions hash parsed sources. Whitespace and comments do not change a revision. A stale revision rejects the transaction. Reload, inspect and review again. The service uses an advisory directory lock and atomic replacement. Avoid concurrent external writes from editors that ignore the lock.
- The most recent undo for a given revision lives in a private `.undo-*` file beside the source. Undo itself records the reverse edit, so a second undo toggles back. This is single-step recovery. Keep these files private and exclude them from version control. They can accumulate with distinct revisions.
- After interruption, run inspect before retrying. An orphan `.forge-*` staging file is never used as source. If the matching undo entry is missing or damaged, use your backup. Do not manually apply recovery files from untrusted projects.
