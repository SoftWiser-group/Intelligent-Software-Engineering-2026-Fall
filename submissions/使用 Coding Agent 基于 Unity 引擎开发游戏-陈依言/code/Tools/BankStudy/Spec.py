"""Eroded root skirt, wet shelf and submerged apron from the structured brief."""
from math import pi, sin


def section(along):
    wave = .68 * sin(2 * pi * along / 7.2 + .4) + .32 * sin(2 * pi * along / 4.8 - .7)
    base = (
        (0, 0, "afbf80"),
        (.14, -.072, "91a16e"),
        (.50, -.28, "ac956b"),
        (1.03, -.52, "776b58"),
        (1.68, -.94, "536b6b"),
        (2.42, -1.48, "3f5964"),
    )
    variation = (0, .028, .074, .086, .085, .075)
    return tuple((offset + amplitude * wave, height, color)
                 for (offset, height, color), amplitude in zip(base, variation))
