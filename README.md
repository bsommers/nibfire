# Font Forge

Design a family once, then proof two different cuts from the same letterforms. Font Forge is a proposed local, open-source type design workbench for humans and AI assistants. It is independent of the [FontForge editor](https://fontforge.org/).

**Status · Specification and onboarding.** This repository contains the design, examples and executable documentation checks. There is no installable font editor, MCP server or font release yet. Commands beginning with `font-forge` illustrate the intended interface.

Imagine a designer opening the counter of an **O** in a desktop editor. An assistant can compare the same revision in Text and Display, suggest a change to Display weight, and return a diff. The designer reviews the proof before saving. A script can reproduce the accepted build without a model or a running editor.

| Start here | What you can learn |
| --- | --- |
| [Designer walkthrough](docs/USER-GUIDE.md) | Draw, compare and recover work in the CLI, TUI, GUI and browser |
| [API guide](docs/API.md) | Automate a proof with Python and inspect results |
| [MCP clients](docs/MCP.md) | Connect an assistant and limit its authority |
| [Design brief](docs/SPEC.md) | Understand the pilot family and success criteria |
| [Architecture](docs/ARCHITECTURE.md) and [research](docs/RESEARCH.md) | Review the tradeoffs and evidence |
| [Contributing](CONTRIBUTING.md) and [documentation index](docs/INDEX.md) | Verify this checkout or choose a milestone |

## Try the documentation checks today

With Git and Python 3.11 or newer, run these commands from a terminal.

```sh
git clone https://github.com/bsommers/font-forge.git
cd font-forge
python3 tests/check_docs.py
```

For the full contributor workflow see [verification](docs/VERIFICATION.md). Start a design review by comparing the [example](examples/proof.json) with the [source format](docs/FORMAT.md). Can the same H keep its crossbar while the verticals thicken?

## License

Original project work uses [Apache License 2.0](LICENSE). See [NOTICE](NOTICE) for inherited tooling. Font inputs and generated families need their own rights records. No third-party font ships here.
