# Python API guide

Install from [this checkout](../README.md#quick-start). Run scripts using the activated Python environment. Replace `/work/fonts` with a trusted directory containing your project or change it to `.` when running from the workspace root.

```python
from pathlib import Path
from nibfire import Workspace

with Workspace(Path.cwd()) as forge:
    print(forge.init("study", extended=True))
```

Use `Workspace.families()` to list starters. Select one with `forge.init("signs", family="rillmark", extended=True)` and check `forge.coverage("signs", "es")`. See the [batch family example](FAMILIES.md).

Initialization creates a new project and refuses to overwrite an existing one. The following recipes assume the project mythic-uncial from the CLI walkthrough.

## Compare two cuts in a batch job

```python
from pathlib import Path
from nibfire import Workspace, ForgeError

project = "mythic-uncial"
with Workspace(Path("/work/fonts")) as forge:
    snapshot = forge.inspect_project(project)
    proofs = {}
    for style in ("text", "display"):
        try:
            build = forge.build_font(project, style, revision=snapshot.revision)
            report = forge.validate_font(build.build_id)
            if not report.passed:
                raise RuntimeError(report.diagnostics)
            proof = forge.render_specimen(build.build_id, text="HERO STONE")
            proofs[style] = (build.build_id, proof.location)
        except ForgeError as error:
            print(style, error.code)
            raise
    print(snapshot.revision, proofs)
```

The final print runs only for a complete comparison. Archive both manifests with the reviewed revision. If another editor saves mid-run and the snapshot is unavailable, inspect again and repeat both builds. A previous proof remains historical evidence. Validation raises ForgeError for invalid builds. Successful results carry passed=True.

## Request a change without writing

```python
from pathlib import Path
from nibfire import Workspace

with Workspace(Path("/work/fonts")) as forge:
    project = "mythic-uncial"
    current = forge.inspect_project(project)
    proposal = forge.propose_change(
        project, current.revision,
        changes=[{"path": "/display/stroke/stem_width", "value": 120}],
    )
    print(proposal.diff, proposal.affected_styles)
```

Starting from the [recipe](FORMAT.md), expect 118 → 120 and only Display affected. Recompute the proposal if the revision changes. Open the local editor for approval. The Python API has write access. Call `apply_change` only after checking the exact changes with a local reviewer. The [editing guide](EDITING.md) includes a confirmation example.

## Integration checklist

* Run against a disposable copy. Confirm an unknown project raises NOT_FOUND without creating it.
* Request RIVER from a pilot build. Assert MISSING_GLYPHS with I and V before displaying a proof.
* Cancel a compile, reopen the workspace and verify that the preceding build still validates.
* Use [versioned results](CONTRACTS.md) for automation. Keep human-readable messages out of program control flow. The [proof fixture](../examples/proof.json) supplies positive and negative inputs.
