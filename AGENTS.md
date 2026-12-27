# Engineering instructions

Start with docs/INDEX.md. Reconcile docs/STATE.md against Git and observed checks.
Follow approved SPEC, SECURITY and CONTRACTS before ARCHITECTURE and PLAN.
Report contradictions. Keep changes scoped, test failure paths and run codex-harness verify.
Record evidence, decisions, blockers and next work before handoff. Never weaken gates,
send secrets, publish, deploy or change public contracts without authorization.

## Python projects

Prefer uv for new Python projects. Use `uv init --bare` only when starting a
Python project without a manifest. Use `uv add` for dependencies, `uv add --dev`
for development tools, and `uv run` for tests and scripts. Commit `uv.lock` and
keep `.venv/` out of Git. Use `uv sync --locked` to reproduce a committed lockfile.
Respect existing tooling and lockfiles. Ask before migrating package managers.
If uv is unavailable, use the project's documented setup or a virtual environment
for a new unlocked project. Report missing uv for locked checks.

<!-- CODEGRAPH_START -->
## CodeGraph

In repositories indexed by CodeGraph (a `.codegraph/` directory exists at the repo root), reach for it BEFORE grep/find or reading files when you need to understand or locate code:

- **MCP tool** (when available): `codegraph_explore` answers most code questions in one call — the relevant symbols' verbatim source plus the call paths between them, including dynamic-dispatch hops grep can't follow. Name a file or symbol in the query to read its current line-numbered source. If it's listed but deferred, load it by name via tool search.
- **Shell** (always works): `codegraph explore "<symbol names or question>"` prints the same output.

If there is no `.codegraph/` directory, skip CodeGraph entirely — indexing is the user's decision.
<!-- CODEGRAPH_END -->
