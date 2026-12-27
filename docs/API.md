# Python API guide

**Proposed usage only.** No Python package has been published by this project. The module name below is provisional. Use a dedicated workspace root containing projects and output. Do not install a similarly named package to run this example.

## Compare two cuts in a batch job

```python
from pathlib import Path
from font_forge import Workspace, ForgeError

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

The final print runs only for a complete comparison. Archive both manifests with the reviewed revision. If another editor saves mid-run and the snapshot is unavailable, inspect again and repeat both builds. A previous proof remains historical evidence.

## Request a change without writing

```python
from pathlib import Path
from font_forge import Workspace

with Workspace(Path("/work/fonts")) as forge:
    project = "mythic-uncial"
    current = forge.inspect_project(project)
    proposal = forge.propose_change(
        project, current.revision,
        changes=[{"path": "/display/stroke/stem_width", "value": 120}],
    )
    print(proposal.diff, proposal.affected_styles)
```

Starting from the [recipe](FORMAT.md), expect 118 → 120 and only Display affected. Recompute the proposal if the revision changes. Open the local editor for approval. A batch script has no implicit approval.

## Integration checklist

* Run against a disposable copy. Confirm an unknown project raises NOT_FOUND without creating it.
* Request RIVER from a pilot build. Assert MISSING_GLYPHS with I and V before displaying a proof.
* Cancel a compile, reopen the workspace and verify that the preceding build still validates.
* Use [versioned results](CONTRACTS.md) for automation. Keep human-readable messages out of program control flow. The [proof fixture](../examples/proof.json) supplies positive and negative inputs.
