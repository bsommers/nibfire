"""Render a terminal specimen and package the local font kit after build.py."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from PIL import Image, ImageDraw, ImageFont

OUT = Path("output/torc")
HERE = Path(__file__).resolve().parent
PINE = "#092621"
INK = "#061916"
GOLD = "#efb76c"
CREAM = "#fff2d5"
MINT = "#7fe2ba"
TEAL = "#559587"
BLUE = "#92cde5"
PINK = "#f49485"


def font(size, bold):
    style = "Bold" if bold else "Regular"
    return ImageFont.truetype(OUT / f"TorcMono-{style}.ttf", size)


def proof():
    image = Image.new("RGB", (1440, 1080), PINE)
    draw = ImageDraw.Draw(image)

    def text(x, y, words, size=30, color=CREAM, bold=False):
        face = font(size, bold)
        draw.text((x, y), words, font=face, fill=color, anchor="ls")
        return x + face.getlength(words)

    text(58, 202, "\ue100", 214, GOLD)
    text(226, 190, "Torc Mono", 151)
    text(1112, 111, "REGULAR", 32, MINT)
    text(1112, 167, "+ BOLD", 32, MINT, True)
    draw.rounded_rectangle((62, 260, 1378, 775), radius=18, fill=INK)

    def row(y, *parts):
        x = 98
        for words, color in parts:
            x = text(x, y, words, 30, color)

    row(322, ("❯ ", GOLD), ("cat ", MINT), ("scripts/forge.py", CREAM))
    row(
        395,
        (" 1  ", TEAL),
        ("def ", PINK),
        ("weave", BLUE),
        ("(threads: ", CREAM),
        ("int", GOLD),
        (") -> ", CREAM),
        ("str", GOLD),
        (":", CREAM),
    )
    row(
        444,
        (" 2  ", TEAL),
        ("    return ", PINK),
        ('"Slán go fóill" ', MINT),
        ("* ", PINK),
        ("threads", CREAM),
    )
    row(520, ("❯ ", GOLD), ("make ", MINT), ("test", CREAM))
    for i, t in enumerate(
        [
            "╭─────────────┬─────────────────────╮",
            "│ glyphs      │ ████████████   100% │",
            "│ terminal    │ ━━━━━━━━━━━━   100% │",
            "╰─────────────┴─────────────────────╯",
        ]
    ):
        for j, ch in enumerate(t):
            text(98 + j * 18, 570 + i * 35, ch, 30, MINT if ch == "█" else BLUE)
    text(864, 603, "⣀⣤⣶⣿⡿⠛⣀⣴⣾⣿⣦⡀", 34, GOLD)
    text(864, 655, "✓  checks passed", 28, MINT)
    x = 62
    prior = INK
    for words, bg, fg in [
        (" \ue100 NORMAL ", GOLD, INK),
        ("  \ue0a0 main ", MINT, INK),
        ("  \ue102 ~/torc ", TEAL, INK),
        ("  forge.py ", PINE, CREAM),
    ]:
        end = x + len(words) * 18
        draw.rectangle((x, 724, end - 1, 759), fill=bg)
        if x != 62:
            text(x, 752, "\ue0b0", 30, prior)
        text(x, 752, words, 30, fg, True)
        prior = bg
        x = end
    text(x, 752, "\ue0b0", 30, prior)
    text(1130, 752, "UTF-8  2:16", 28, MINT)
    text(68, 861, "Aa Bb Cc Dd Ee Ff Gg Hh Ii Jj Kk Ll Mm", 52)
    text(68, 938, "Nn Oo Pp Qq Rr Ss Tt Uu Vv Ww Xx Yy Zz", 52)
    text(68, 1020, "0O  1Il|  {}[]()  =>  !=  ~/  #!  Ḃċḋ  áéíóú", 38, GOLD)
    text(1155, 1020, "\ue0a2 \ue101 \ue102 \ue103 \ue104", 39, MINT)
    image.save(OUT / "TorcMono.png")


def package():
    with ZipFile(OUT / "TorcMono.zip", "w") as archive:
        for path in [
            OUT / "TorcMono-Regular.ttf",
            OUT / "TorcMono-Bold.ttf",
            OUT / "LICENSE-DejaVu.txt",
            OUT / "TorcMono.png",
            HERE / "README.md",
        ]:
            archive.writestr(
                ZipInfo(path.name), path.read_bytes(), compress_type=ZIP_DEFLATED
            )


if __name__ == "__main__":
    proof()
    package()
