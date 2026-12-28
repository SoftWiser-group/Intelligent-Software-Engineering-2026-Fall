"""Structured brief arm: guide the face shading with a wider proxy ellipsoid."""
import math


def shape_normal(position, normal):
    def unit(vector, fallback):
        length = math.sqrt(sum(component * component for component in vector))
        if not math.isfinite(length) or length < 1e-12:
            return fallback
        return tuple(component / length for component in vector)

    def smoothstep(lower, upper, value):
        t = max(0.0, min(1.0, (value - lower) / (upper - lower)))
        return t * t * (3 - 2 * t)

    native = unit(normal, (0.0, 0.0, 1.0))
    if not all(math.isfinite(component) for component in position):
        return native

    x, y, z = position
    support = smoothstep(.06, .22, z)
    support *= 1 - smoothstep(.19, .29, abs(x))
    support *= smoothstep(-.21, -.09, y)
    rx, ry, rz = .47, .43, .254
    proxy = unit((x / (rx * rx), y / (ry * ry), z / (rz * rz)), native)
    alignment = sum(a * b for a, b in zip(proxy, native))
    if alignment < 0:
        proxy = unit(tuple(p - alignment * n for p, n in zip(proxy, native)), native)
    strength = .8 * support
    shaped = tuple((1 - strength) * n + strength * p for n, p in zip(native, proxy))
    return unit(shaped, native)
