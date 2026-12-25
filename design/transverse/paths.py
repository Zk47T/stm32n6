"""Continuous planar return bends, in enclosure millimetres."""

from math import cos, pi, sin


def loop(path, offset=0, steps=36):
    """Return points on one conductor. Offset increases its bend radius."""
    x, y, z = path["start"]
    a, b, _ = path["end"]
    r, lane = path["radius"], path["lane"]
    sx, sy = (1 if lane > x else -1), (1 if b > y else -1)
    t = lane - sx * r
    assert (
        min(sx * (t - x), sx * (t - a), abs(b - y) - 2 * r) >= -1e-7 and r + offset > 0
    )
    yield x, y - sy * offset, z
    for i in range(steps + 1):
        phi = i * pi / 2 / steps
        yield (
            t + sx * (r + offset) * sin(phi),
            y + sy * (r - (r + offset) * cos(phi)),
            z,
        )
    for i in range(steps + 1):
        if not i and abs(abs(b - y) - 2 * r) < 1e-7:
            continue
        phi = i * pi / 2 / steps
        yield (
            t + sx * (r + offset) * cos(phi),
            b - sy * (r - (r + offset) * sin(phi)),
            z,
        )
    yield a, b + sy * offset, z
