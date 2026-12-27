# Architecture proposal

One local workspace contains several families. A short-lived process is sufficient for batch jobs. Interactive clients keep a session open and subscribe to job events. A model is an optional client of MCP.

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
  Policy --> Jobs[Snapshot and job queue]
  Jobs --> Worker[Isolated geometry and compiler worker]
  Worker --> QA[Independent binary checks]
  QA --> Artifacts[Immutable build store]
  Artifacts --> Proof[Local proof renderer]
  Proof --> API
```

## Component responsibilities

1. Adapters decode requests and present errors. The browser only sees workspace-relative IDs. The gateway holds the filesystem capability. An MCP process has no interactive approval capability.
2. The application layer resolves project identity, checks permissions and captures a validated snapshot. The domain layer contains coordinates, primitive expansion, metrics, coverage and patch semantics. It imports no client framework.
3. The project store fingerprints source content, including optional features and rights metadata. Store changes as versioned snapshots with a journal and a last-complete pointer. The editable files form the working copy. Detect external edits before saving. Acquire a per-project writer lock, recheck revision, stage and sync, then commit the pointer atomically. Recover interrupted writes from the journal or stop for conflict resolution. Never overwrite divergent external edits during recovery.
4. A worker expands paths, checks geometry, emits [UFO 3](https://unifiedfontobject.org/versions/ufo3/) with ufoLib2 and invokes [fontmake](https://github.com/googlefonts/fontmake) for TTF. Keep curve conversion tolerance and overlap policy versioned. Reopen with fontTools and shape samples with HarfBuzz. Separate [WOFF2 packaging](https://fonttools.readthedocs.io/en/latest/ttLib/woff2.html) follows binary acceptance.
5. Stage under the output filesystem. Publish a complete directory by atomic rename after checks. A manifest maps roles to actual files and hashes. Proofs and validation reports reference immutable builds and are stored separately. The renderer uses only verified local assets.

## State, concurrency and failure

A revision identifies canonical source bytes. A build key adds style, engine, compiler versions, options, platform and fixed timestamp policy. Use stable sorted serialization, normalized LF and SHA-256. Preserve path order within contours. Exclude wall time and absolute paths from products. Record timing separately.

Jobs progress from queued to running to checking to succeeded. Cancellation or failure is terminal. Limit concurrency per workspace, coalesce identical keys, and allow read-only jobs on old snapshots. Mark results stale when the editor advances. Kill timed-out worker trees, remove their staging files and preserve the last successful proof. On restart verify manifest hashes before cache reuse. Logs contain job IDs, durations and error codes locally. Avoid source text and file paths in default diagnostics.

## Decisions to test

* Parametric JSON and YAML preserve intent. UFO interchange preserves outlines. Editing both as authorities would require a merge algorithm for expanded curves. Treat generated UFOs as exports and warn before regeneration.
* A Python library keeps headless tests inexpensive and avoids a required daemon. A loopback gateway adds origin and session tests but lets the browser share the engine. Desktop toolkit selection remains open pending accessibility and packaging trials.
* Two static cuts allow different topology. A variable family needs compatible contour order, point types, components, axes, names and intermediate-instance proofs. Budget separate interpolation tests.
* Prefer a filesystem workspace over a database for Git review. Crash recovery, lock contention and filesystem portability need explicit tests before supporting concurrent writers. Start on local disks with one writer.

See [contracts](CONTRACTS.md), [format](FORMAT.md) and [security](SECURITY.md).
