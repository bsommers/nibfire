"""Original Keelthorn ornaments. One square tile spans 700 design units."""

import pathops

ORNAMENTS = {
    "\ue000": "braidHorizontal",
    "\ue001": "braidVertical",
    "\ue002": "cornerNW",
    "\ue003": "cornerNE",
    "\ue004": "cornerSW",
    "\ue005": "cornerSE",
    "\ue006": "dragonLeft",
    "\ue007": "dragonRight",
    "\ue008": "dividerDiamond",
    "\ue009": "dividerArrow",
    "\ue00a": "staveCompass",
    "\ue00b": "staveStag",
    "\ue00c": "staveProw",
    "\ue00d": "knotShield",
    "\ue00e": "braidClasp",
}

# Ribbon, edge rule and the clearance on each side of an overpass.
_WEIGHTS = {
    "Regular": (60, 22, 24),
    "Iron": (78, 34, 25),
    "Elder": (48, 18, 28),
    "Storm": (70, 26, 32),
}


def _join(*parts):
    ink = parts[0]
    for other in parts[1:]:
        ink = pathops.op(ink, other, pathops.PathOp.UNION)
    return ink


def _cut(ink, tool):
    return pathops.op(ink, tool, pathops.PathOp.DIFFERENCE)


def _shape(points, width=0):
    path = pathops.Path()
    path.moveTo(*points[0])
    for pt in points[1:]:
        path.lineTo(*pt)
    if not width or points[0] == points[-1]:
        path.close()
    if width:
        path.stroke(width, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, 2)
    return pathops.simplify(path)


def _diamond(x, y, radius):
    return _shape([(x - radius, y), (x, y + radius), (x + radius, y), (x, y - radius)])


def _mirror(path, flip_x=False, flip_y=False):
    return pathops.simplify(
        path.transform(
            scaleX=-1 if flip_x else 1,
            scaleY=-1 if flip_y else 1,
            translateX=700 if flip_x else 0,
            translateY=700 if flip_y else 0,
        )
    )


def _rails(rule):
    return _join(*(_shape([(0, y), (700, y)], rule) for y in (125, 575)))


def _braid(width, rule, gap):
    # Two overpasses per repeat retain the phase at either end.
    ribbon = [(0, 220), (45, 220), (305, 480), (395, 480), (655, 220), (700, 220)]
    opposite = [(x, 700 - y) for x, y in ribbon]
    tool = _shape([(100, 275), (250, 425)], width + 2 * gap)
    return _join(
        _cut(_shape(opposite, width), tool),
        _cut(_shape(ribbon, width), tool.transform(translateX=350)),
        _rails(rule),
        _diamond(350, 350, width - 6),
    )


def _corner(width, rule):
    # Upper left turn. Its right and lower faces match the straight tiles.
    return _join(
        _shape([(125, 0), (125, 335), (365, 575), (700, 575)], rule),
        _shape([(220, 0), (220, 288), (412, 480), (700, 480)], width),
        _shape([(480, 0), (480, 128), (572, 220), (700, 220)], width),
        _shape([(575, 0), (575, 72), (628, 125), (700, 125)], rule),
        _diamond(418, 282, width + 5),
    )


def _dragon(width, rule):
    # A swept horn, pierced brow and two tapered jaws.
    head = _shape(
        [
            (700, 480 + width / 2),
            (488, 480 + width / 2),
            (574, 674),
            (347, 545),
            (269, 545),
            (193, 448),
            (43, 397),
            (16, 277),
            (104, 309),
            (128, 249),
            (156, 325),
            (264, 362),
            (299, 318),
            (237, 249),
            (79, 201),
            (167, 158),
            (291, 197),
            (408, 342),
            (481, 480 - width / 2),
            (700, 480 - width / 2),
        ]
    )
    head = _cut(head, _shape([(264, 420), (375, 481), (344, 409)]))
    head = _cut(head, _diamond(88, 364, 19))
    return _join(
        head,
        _shape([(700, 220), (475, 220), (408, 158)], width),
        _shape([(700, 125), (510, 125), (414, 37)], rule),
        _shape([(700, 575), (615, 575), (678, 654)], rule),
        _diamond(550, 350, width - 6),
    )


def _clasp(width, rule):
    ink = _join(
        _rails(rule),
        _shape([(0, 220), (164, 220), (350, 406), (536, 220), (700, 220)], width),
        _shape([(0, 480), (164, 480), (350, 294), (536, 480), (700, 480)], width),
    )
    # An upright lozenge binds both rails at their midpoint.
    ring = [(350, 61), (599, 350), (350, 639), (101, 350), (350, 61)]
    return _join(
        _cut(_cut(ink, _shape(ring)), _shape(ring, width + 38)),
        _shape(ring, width),
        _diamond(350, 350, width + 24),
    )


def _shield(width, gap):
    # Two closed lozenges interlock, crossing first above and then below.
    ring = _shape([(248, 548), (446, 350), (248, 152), (50, 350), (248, 548)], width)
    left = _cut(ring, _shape([(297, 393), (403, 499)], width + gap * 2))
    return _join(
        left,
        left.transform(-1, 0, 0, -1, 700, 700),
        _diamond(350, 644, 36),
        _diamond(350, 56, 36),
    )


def _symbol(name, w, r):
    stem = _shape([(350, 56), (350, 644)], w)
    if name == "dividerDiamond":
        return _join(
            _shape([(350, 166), (534, 350), (350, 534), (166, 350), (350, 166)], w),
            _diamond(350, 350, w - 4),
            _diamond(63, 350, r + 8),
            _diamond(637, 350, r + 8),
        )
    if name == "dividerArrow":
        return _join(
            _shape([(54, 350), (646, 350)], r),
            _shape([(180, 499), (33, 350), (180, 201), (133, 350)]),
            _shape([(520, 499), (667, 350), (520, 201), (567, 350)]),
            _diamond(350, 350, w + 12),
        )
    if name == "staveCompass":
        blade = _shape([(350, 22), (443, 149), (350, 101), (257, 149)])
        return _join(
            stem,
            blade,
            _mirror(blade, flip_y=True),
            _shape([(64, 350), (636, 350)], w),
            _shape(
                [(350, 165), (535, 350), (350, 535), (165, 350), (350, 165)], r + 10
            ),
        )
    if name == "staveStag":
        side = _join(
            _shape([(350, 269), (107, 464), (107, 619)], w),
            _shape([(225, 371), (225, 560)], r + 15),
            _shape([(107, 495), (28, 574)], r + 9),
            _shape([(350, 70), (211, 206), (211, 268)], r + 9),
        )
        return _join(stem, side, _mirror(side, flip_x=True), _diamond(350, 615, w - 8))
    if name == "staveProw":
        return _join(
            stem,
            _shape([(52, 272), (155, 140), (350, 68), (545, 140), (648, 272)], w),
            _shape(
                [
                    (158, 508),
                    (350, 647),
                    (542, 508),
                    (542, 282),
                    (350, 407),
                    (158, 282),
                    (158, 508),
                ],
                r + 18,
            ),
            _shape([(350, 262), (459, 332)], r),
            _shape([(350, 262), (241, 332)], r),
        )
    raise ValueError(name)


def draw(char, cut):
    """Return closed, overlap-free paths and square advances. No tracking."""
    name = ORNAMENTS[char]
    width, rule, gap = _WEIGHTS[cut]
    if name.startswith("corner"):
        tile = _mirror(_corner(width, rule), name.endswith("E"), name[-2] == "S")
    elif name.startswith("dragon"):
        tile = _mirror(_dragon(width, rule), name == "dragonRight")
    elif name == "braidClasp":
        tile = _clasp(width, rule)
    elif name == "knotShield":
        tile = _shield(width - 8, gap)
    elif name.startswith("braid"):
        tile = _braid(width, rule, gap)
        if name == "braidVertical":
            tile = tile.transform(0, 1, -1, 0, 700, 0)
    else:
        tile = _symbol(name, width, rule)
    return tile, 700
