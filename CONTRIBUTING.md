# Contributing

Start with [project state](docs/STATE.md) and [the plan](docs/PLAN.md). This is a developer preview with runnable clients and a shared Python engine. A useful first contribution is a small, original test case.

1. Fork and clone the repository. Create a topic branch with `git switch -c proof-spacing`.
2. Identify a requirement and an observable defect. For example, propose adding TOOTH to the proof samples to expose the T overhang and spacing between round forms.
3. Update the fixture, guide and acceptance criterion together. Describe the failure you expect and how to reproduce it. Keep source artwork, logs and conversations private unless cleared for publication.
4. Run the [checks](docs/VERIFICATION.md) and inspect `git diff --check`. Include verification results and any untested assumptions in the pull request.
5. Request review for new public behavior. Follow [governance](docs/GOVERNANCE.md) and retain [license notices](NOTICE).

For Codex sessions read [AGENTS.md](AGENTS.md) and [the index](docs/INDEX.md). Use project-discovery for evidence, architecture-design for alternatives and milestone-planning to scope work. Use milestone-execution for an agreed slice and verification before handoff. Update STATE with what changed, evidence and remaining risks. The repository includes the local skills. No hosted model or API key is needed for the checks.
