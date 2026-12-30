# Torc Mono

![Torc Mono terminal specimen](TorcMono.png)

Install both TTF files, select **Torc Mono** in your terminal and start at 15–18 px with normal line spacing. On Linux, copy the fonts into `~/.local/share/fonts/`, run `fc-cache -f` and restart the terminal. Use the real Bold face for emphasis. If your emulator draws its own box characters or adds padding, check adjacent rows before using full-height separators.

The curved d, rising e, diamond dots and flared capitals borrow from insular lettering. A dotted zero, distinct lowercase l and uncoupled ASCII operators keep code readable. Each weight uses a 1,233-unit advance on a 2,048-unit em. Both include the full Box Drawing, Block Elements and Braille Patterns ranges. The custom symbols use private codepoints. This is a small status set, not full Nerd Fonts coverage.

| Codepoints in order | Symbols |
| --- | --- |
| E0A0–E0A2 | Git branch, line number, lock |
| E0B0–E0B3 | Right solid, right outline, left solid, left outline |
| E100–E104 | Knot, bolt, folder, battery, home |

Try these in Bash after selecting the font.

```bash
printf '\uE100  \uE0A0 main  \uE102 ~/torc  \uE101  0O 1Il|  []{}  != =>\n'
printf '╭────────────╮\n│ ⣀⣤⣶⣿ ░▒▓█ ✓│\n╰────────────╯\n'
```

## Terminal demos

From the checkout, run `./scripts/torc-xterm --demo` to open a shell showing the icons. Use `./scripts/torc-xterm` for a plain shell. The launcher checks both local faces with Fontconfig and uses them only for that xterm window. Without an installation, a bare `xterm -fa "Torc Mono"` can silently load a fallback font with different private symbols.


From the Nibfire checkout, run `./scripts/torc-demo` for all samples or append `icons`, `tui` or `powerline` for one. After building the fonts, run `./scripts/torc-glyphs` or `./scripts/torc-glyphs bold` to browse each face. With less, use Space to advance, b to go back and q to quit. The scripts use your current terminal font.

## Rebuild

From the Nibfire checkout with DejaVu Sans Mono 2.37 installed, run the following. Pass `--base DIRECTORY` to build.py if the two upstream TTFs live outside `/usr/share/fonts/truetype/dejavu`.

```sh
uv run --locked python examples/torc/build.py
uv run --locked python examples/torc/proof.py
```

Find the kit in `output/torc/TorcMono.zip`. The sample terminal session in the specimen is illustrative.

Based on DejaVu Sans Mono 2.37. Copyright (c) 2003 by Bitstream, Inc. All Rights Reserved. Bitstream Vera is a trademark of Bitstream, Inc. DejaVu changes are in the public domain. Torc Mono modifications © 2026 Nibfire contributors. The fonts retain the upstream license included as LICENSE-DejaVu.txt in the kit. Keep that notice with the fonts. The Python scripts follow Nibfire’s Apache-2.0 license.
