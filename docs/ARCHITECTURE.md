# Local architecture

One local workspace contains several families. A short-lived process is sufficient for batch jobs. Interactive clients keep a session open. The desktop submits proof jobs to a background thread. A model is an optional client of MCP.

```mermaid
flowchart TD
  CLI --> API
  TUI --> API
  MCP[Local MCP over stdio] --> API
  GUI[Desktop editor] --> API
  Web[Browser] --> Local[Loopback gateway]
  Local --> API[Python application API]
  API --> Policy[Capabilities and revision checks]
  Policy --> Store[Project store]
  Policy --> Jobs[Validated source snapshot]
  Jobs --> Worker[PathOps and fontmake subprocess]
  Worker --> QA[Independent binary checks]
  QA --> Artifacts[Immutable build store]
  Artifacts --> Proof[Local proof renderer]
  Proof --> API
```

## Component responsibilities

1. Adapters decode requests and present errors. The browser only sees workspace-relative IDs. The gateway holds the filesystem capability. An MCP process has no interactive approval capability.
2. The application layer resolves project identity, checks permissions and captures a validated snapshot. The domain layer contains coordinates, primitive expansion, metrics, coverage and patch semantics. It imports no client framework.
3. The project store hashes canonical JSON for the shared drawing and both recipes. The editable files form the working copy. Each reviewed edit changes one file under a project directory lock. The writer saves the prior bytes to persistent undo and redo history described in [editing](EDITING.md), rechecks the revision and replaces the target atomically. Other writers must respect advisory locks. Packaging checks rights against the resulting revision.
4. The application expands paths, checks geometry, emits [UFO 3](https://unifiedfontobject.org/versions/ufo3/) with ufoLib2 and invokes [fontmake](https://github.com/googlefonts/fontmake) for TTF. Keep curve conversion tolerance and overlap policy versioned. Reopen with fontTools and shape samples with HarfBuzz. Separate [WOFF2 packaging](https://fonttools.readthedocs.io/en/latest/ttLib/woff2.html) follows binary acceptance.
5. Stage under the output filesystem. Publish a complete directory by atomic rename after checks. The manifest lists paths, sizes and hashes. Its SHA-256 digest is the build ID. Proofs and validation reports reference immutable builds and are stored separately. The renderer uses only verified local assets.

## State, concurrency and failure

A revision identifies canonical source bytes. A build key adds style, engine, compiler versions, options, platform and fixed timestamp policy. Use stable sorted serialization, normalized LF and SHA-256. Preserve path order within contours. Exclude wall time and absolute paths from products. Record timing separately.

Builds run synchronously in the Python API. The web server serializes workspace calls, and the stdio adapter uses an asynchronous lock. Independent processes may compile the same revision simultaneously. Every compiler invocation has its own staging directory and a 60-second timeout. A repeated result reuses the published directory only after its hashes verify. Failures leave prior outputs available. The service has no persistent job queue or telemetry.

## Decisions to test

* Parametric JSON and YAML preserve intent. UFO interchange preserves outlines. Editing both as authorities would require a merge algorithm for expanded curves. Treat generated UFOs as exports and warn before regeneration.
* A Python library keeps headless tests inexpensive and avoids a required daemon. A loopback gateway adds origin and session tests but lets the browser share the engine. Tk provides the desktop canvas and numeric controls. Screen reader review is still pending.
* Two static cuts allow different topology. A variable family needs compatible contour order, point types, components, axes, names and intermediate-instance proofs. Budget separate interpolation tests.
* Prefer a filesystem workspace over a database for Git review. Crash recovery, lock contention and filesystem portability need explicit tests before supporting concurrent writers. Start on local disks with one writer.

See [contracts](CONTRACTS.md), [format](FORMAT.md) and [security](SECURITY.md).

## Starter families and letter profiles

The [registry](../src/nibfire/families.py) maps stable starter IDs to trusted Python factories. Creation materializes the same editable drawing and two recipes for every family. Reopening a project reads its saved files without regenerating geometry. This keeps local edits independent of starter updates. Family identity drives attribution while recipe names drive font menus. Old projects implicitly select the original notice.

Coverage operates on a single snapshot of the shared Unicode mappings. The CLI, web and MCP adapters all use the same [profile logic](COVERAGE.md). This keeps letter counts independent of alternate glyphs and separates inventory checks from shaping and rendering tests.
