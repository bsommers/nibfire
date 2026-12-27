# Contributor verification

Use Python 3.11+ from the checkout root. No project dependencies are needed for the documentation check.

```sh
python3 tests/check_docs.py
```

For the full workflow install [codex-coding](https://github.com/bsommers/codex-coding) once with uv if the command is absent. Review the pinned source before installing.

```sh
uv tool install 'git+https://github.com/bsommers/codex-coding.git@83fa43a15e57e094f03f8ea5d2b9efd59d80f119'
uv sync --locked --extra qa --python 3.13
uv run --locked --extra qa python -m unittest discover -s tests -v
uv run --locked --extra qa python scripts/verify_fonts.py
codex-harness doctor
codex-harness validate-instructions --personal
codex-harness validate
codex-harness verify
```

Expect structure, documentation and product checks to pass. The product gate runs the prepared environment offline. Repeat the sync step after lockfile changes. The harness writes evidence under the ignored .harness directory. A missing check, nonzero exit or skipped required command blocks completion. Run the failing command directly to see details. CI runs the standalone documentation check and the product tests on Linux. Local harness validation additionally checks milestone dependencies and project structure.

The checker resolves local file links, parses fenced JSON, TOML and Python examples, compares the MCP proposal and checks positive and negative pilot samples. It does not fetch external links, validate YAML, execute product commands or assess typography. Manually review the [acceptance ledger](ACCEPTANCE.md). For packaging QA run `uv build --wheel` and test the wheel in an empty environment. Regenerate the gallery with Inkscape and `uv run python scripts/gallery.py`.
