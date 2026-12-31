# Relaygrid Mono

A slashed zero, a broad-footed 1 and a hooked lowercase l keep identifiers readable. The lettering pairs the clipped corners of a vintage instrument panel with smooth returns. Regular and Bold share a 1,233-unit grid on a 2,048-unit em. Start at 14 pt with normal spacing.

## Install

Unpack RelaygridMono.zip and install both TTF files. On macOS, open them in Font Book and choose Install. On Linux, copy both into `~/.local/share/fonts/` and run `fc-cache -f`. Restart your terminal after installing.

- **Bilterm** — Run `bilterm -G --font "Relaygrid Mono" --font-size 14`. To preview without installing, run `bilterm -G --font-file "$PWD/RelaygridMono-Regular.ttf" --font-size 14` from the extracted directory.
- **iTerm2** — In Settings → Profiles → Text, choose Relaygrid Mono for your profile and enable bold fonts. Use the same face for non-ASCII characters to see the private symbols.
- **aibterm** — Run `aibterm tui` in a terminal using Relaygrid Mono. The tested native GUI has a fixed font list.
- **Alacritty** — Set `family = "Relaygrid Mono"` under `[font.normal]`. Keep built-in box drawing enabled to avoid hairline gaps at some sizes.

Try this in a UTF-8 shell to check both weights and the private symbols.

```bash
printf '0Oo  1Il|i  5S  8B  != =>  ┌──┬──┐  ⣀⣤⣶⣿   main   ~/src\n'
printf '\033[1m0Oo  1Il|i  5S  8B  != =>  └──┴──┘  ⣿⣶⣤⣀   ready\033[0m\n'
```

The private set includes branch, line number and lock (U+E0A0–E0A2), four Powerline separators (U+E0B0–E0B3), knot, bolt, folder, battery and home (U+E100–E104). Prompts using other Nerd Fonts symbols may need fallback fonts.

## Rebuild from Nibfire

With DejaVu Sans Mono 2.37 installed, run these commands at the checkout root. Add `--base DIRECTORY` to the build command to select a directory containing DejaVuSansMono.ttf and DejaVuSansMono-Bold.ttf.

```sh
uv run --locked python examples/relaygrid/build.py
uv run --locked python examples/relaygrid/proof.py
```

The faces, ZIP kit and specimen appear in `output/relaygrid/`. The Latin ASCII letters, digits and selected punctuation are new drawings. DejaVu Sans Mono supplies the rest of the base repertoire. The terminal symbols and Braille designs are shared with Torc Mono.

Relaygrid Mono modifications © 2026 Nibfire contributors. Bitstream Vera is a trademark of Bitstream, Inc. DejaVu changes are in the public domain. Keep the upstream notice and license in LICENSE-DejaVu.txt with the fonts. The build and proof scripts use Nibfire’s Apache-2.0 license.
