"""Original private-use terminal symbols on Torc's 1233 by 2384 cell."""

from fontTools.pens.ttGlyphPen import TTGlyphPen


def _glyph(outer, *holes):
    """Trace a clockwise polygon with optional counter-clockwise counters."""
    pen = TTGlyphPen(None)
    for i, points in enumerate((outer, *holes)):
        area = sum(
            x * v - y * u
            for (x, y), (u, v) in zip(points, points[1:] + points[:1], strict=True)
        )
        if (area > 0) != (i > 0):
            points = points[::-1]
        pen.moveTo(points[0])
        for point in points[1:]:
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


def _join(*parts):
    pen = TTGlyphPen(None)
    for part in parts:
        part.draw(pen, None)
    return pen.glyph()


def _knot(bold):
    # A strand runs from the underpass, around a point and over the
    # next crossing. Quarter turns close both interwoven loops.
    w = 81 if bold else 65
    stop = w + 45
    strand = [
        (-230 - w, 230 + stop),
        (-230 - w, 403 + w // 2),
        (0, 526 + w),
        (230 + w, 403 + w // 2),
        (230 + w, -230 + stop),
        (230 - w, -230 + stop),
        (230 - w, 403 - w // 2),
        (0, 526 - w),
        (-230 + w, 403 - w // 2),
        (-230 + w, 230 + stop),
    ]
    parts = []
    for _ in range(4):
        parts.append(_glyph([(616 + x, 709 + y) for x, y in strand]))
        strand = [(y, -x) for x, y in strand]
    return _join(*parts)


def tiles(bold):
    """Return unhinted simple glyphs indexed by Unicode code point."""
    stroke = 210 if bold else 160
    # Solid separators extend all the way to the line box.
    solid = [(0, -483), (1233, 709), (0, 1901)]
    thin = [
        (90, -483),
        (90 + stroke, -483),
        (1200, 709),
        (90 + stroke, 1901),
        (90, 1901),
        (1200 - stroke, 709),
    ]
    result = {
        0xE0B0: _glyph(solid),
        0xE0B1: _glyph(thin),
        0xE0B2: _glyph([(1233 - x, y) for x, y in solid]),
        0xE0B3: _glyph([(1233 - x, y) for x, y in thin]),
    }

    # Branch, line number and padlock.
    h = stroke // 2
    result[0xE0A0] = _glyph(
        [
            (315, 1480),
            (540, 1255),
            (315 + h, 1030 + h),
            (315 + h, 670),
            (855 - h, 935),
            (855 - h, 1030 + h),
            (630, 1255),
            (855, 1480),
            (1080, 1255),
            (855 + h, 1030 + h),
            (855 + h, 835),
            (315 + h, 470),
            (315 + h, 405 - h),
            (540, 180),
            (315, -45),
            (90, 180),
            (315 - h, 405 - h),
            (315 - h, 1030 + h),
            (90, 1255),
        ]
    )
    s = 140 if bold else 115
    result[0xE0A1] = _join(
        _glyph(
            [
                (65, 240),
                (65, 1200),
                (65 + s, 1200),
                (65 + s, 240 + s),
                (450, 240 + s),
                (450, 240),
            ]
        ),
        _glyph(
            [
                (550, 240),
                (550, 1200),
                (550 + s, 1200),
                (1168 - s, 600),
                (1168 - s, 1200),
                (1168, 1200),
                (1168, 240),
                (1168 - s, 240),
                (550 + s, 840),
                (550 + s, 240),
            ]
        ),
    )
    result[0xE0A2] = _glyph(
        [
            (130, 0),
            (130, 830),
            (245, 830),
            (245, 1250),
            (450, 1455),
            (782, 1455),
            (987, 1250),
            (987, 830),
            (1102, 830),
            (1102, 0),
        ],
        [
            (245 + stroke, 830),
            (245 + stroke, 1160),
            (535, 1290),
            (697, 1290),
            (987 - stroke, 1160),
            (987 - stroke, 830),
        ],
        [
            (530, 175),
            (530, 395),
            (433, 492),
            (616, 675),
            (799, 492),
            (702, 395),
            (702, 175),
        ],
    )
    result[0xE100] = _knot(bold)
    result[0xE101] = _glyph(
        [
            (590, 1500),
            (1050, 1500),
            (680, 890),
            (1140, 890),
            (300, -100),
            (535, 565),
            (95, 565),
        ]
    )
    result[0xE102] = _glyph(
        [(55, 175), (55, 1280), (505, 1280), (665, 1120), (1177, 1120), (1177, 175)],
        [
            (55 + stroke, 175 + stroke),
            (55 + stroke, 1120 - stroke),
            (1177 - stroke, 1120 - stroke),
            (1177 - stroke, 175 + stroke),
        ],
    )
    result[0xE103] = _glyph(
        [
            (190, 0),
            (190, 1280),
            (440, 1280),
            (440, 1450),
            (792, 1450),
            (792, 1280),
            (1042, 1280),
            (1042, 0),
        ],
        [
            (190 + stroke, 690),
            (190 + stroke, 1280 - stroke),
            (1042 - stroke, 1280 - stroke),
            (1042 - stroke, 690),
        ],
    )
    result[0xE104] = _glyph(
        [
            (30, 740),
            (616, 1390),
            (1202, 740),
            (1040, 740),
            (1040, 85),
            (755, 85),
            (755, 570),
            (477, 570),
            (477, 85),
            (192, 85),
            (192, 740),
        ]
    )
    return result


def braille(bold):
    """Eight-dot patterns for terminal plots, spinners and sparklines."""
    radius = 198 if bold else 162
    for mask in range(256):
        pen = TTGlyphPen(None)
        for bit, (column, row) in enumerate(
            ((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (0, 3), (1, 3))
        ):
            if mask & (1 << bit):
                x, y = 322 + 589 * column, 1595 - 590 * row
                pen.moveTo((x, y + radius))
                pen.lineTo((x + radius, y))
                pen.lineTo((x, y - radius))
                pen.lineTo((x - radius, y))
                pen.closePath()
        yield 0x2800 + mask, pen.glyph()
