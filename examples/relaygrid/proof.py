"""Render the Relaygrid Mono specimen using only the two built faces."""

from functools import cache
from math import isqrt
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path("output/relaygrid")
INK = "#080E1A"
PAPER = "#F2F3E7"
ICE = "#6EF3DB"
AMBER = "#FFBE67"
CORAL = "#FF7976"
MUTED = "#869FBD"
RULE = "#33465E"


@cache
def face(size, bold):
    weight = "Bold" if bold else "Regular"
    return ImageFont.truetype(OUT / f"RelaygridMono-{weight}.ttf", size)


def horizon():
    """A striped disk over a perspective grid for the masthead."""
    sky = Image.new("RGB", (420, 330), INK)
    draw = ImageDraw.Draw(sky)
    for y in range(202):
        half = isqrt(116**2 - (y - 116) ** 2)
        if y < 90 or (y - 90) % 17 > (y - 90) // 13:
            color = (255, 209 - y * 3 // 4, 99 + y // 6)
            draw.line((210 - half, y + 12, 210 + half, y + 12), color)
    for i in range(-10, 11):
        draw.line((210 + i * 20, 217, 210 + i * 84, 330), "#225065", 2)
    for y in (217, 222, 230, 243, 263, 293, 329):
        draw.line((0, y, 420, y), "#387B8D", 2)
    return sky


def proof():
    image = Image.new("RGB", (1800, 1200), INK)
    image.paste(horizon(), (1308, 24))
    draw = ImageDraw.Draw(image)

    def text(x, y, words, size=32, color=PAPER, bold=False):
        font = face(size, bold)
        draw.text((x, y), words, font=font, fill=color, anchor="ls")
        return x + font.getlength(words)

    for i, color in enumerate((CORAL, AMBER, ICE)):
        x = 76 + 23 * i
        draw.polygon([(x, 80), (x + 14, 51), (x + 30, 51), (x + 16, 80)], color)
    text(174, 77, "NIBFIRE   /   TERMINAL TYPE", 29, ICE, True)
    x = text(63, 258, "Relaygrid", 144, PAPER, True)
    text(x, 258, " Mono", 144, ICE)
    draw.line((72, 353, 1728, 353), RULE, 2)
    draw.line((1030, 410, 1030, 830), RULE, 2)
    text(72, 429, "01   /   SHELL", 25, MUTED)
    text(1090, 429, "02   /   CHARACTER CHECK", 25, MUTED)

    def row(y, *parts):
        x = 72
        for words, color in parts:
            x = text(x, y, words, 34, color)

    row(513, ("~/radio ", ICE), ("$ ", AMBER), ("cat pulse.py", PAPER))
    row(
        582,
        ("def ", CORAL),
        ("pulse", ICE),
        ("(tick, period=", PAPER),
        ("16", AMBER),
        ("):", PAPER),
    )
    row(
        634,
        ("    return ", CORAL),
        ("tick % period ", PAPER),
        ("== ", ICE),
        ("0", AMBER),
    )
    row(704, ("~/radio ", ICE), ("$ ", AMBER), ("./scope --live", PAPER))
    row(772, ("⣀⣀⣤⣶⣿⣦⣄⣀⣀⣤⣶⣿⣦⣄⣀⣀⣤⣶⣿⣦⣄⣀", ICE), ("   48 kHz", AMBER))
    row(823, ("~/radio ", ICE), ("$ ", AMBER), ("█", PAPER))

    text(1084, 582, "0O1Il|", 151)
    text(1090, 674, "[]{}() <> != =>", 62, AMBER)
    text(1090, 759, "░▒▓█ ┌┬┐ ╔╦╗ ←→", 56, ICE)
    text(1090, 829, "\ue0a0  \ue0a1  \ue0a2  \ue101  \ue102  \ue103  \ue104", 49, PAPER)

    draw.line((72, 896, 1728, 896), RULE, 2)
    text(72, 995, "REGULAR", 25, MUTED)
    text(72, 1101, "BOLD", 25, MUTED, True)
    text(281, 1002, "abcdefghijklmnopqrstuvwxyz 0123456789", 64)
    text(281, 1108, "ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789", 64, ICE, True)
    image.save(OUT / "RelaygridMono.png")


if __name__ == "__main__":
    proof()
