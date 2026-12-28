"""Soft sand shelves from the natural-language prompt."""
from math import sin


def section(along):
    cove = (.5 + .5 * sin(along * .43 + .6)) ** 2
    ripple = sin(along * 1.17 + 1.3) + .45 * sin(along * 2.31)
    width = .72 + .48 * cove + .10 * ripple
    return (
        (0, 0, "afbf80"),
        (.16 + .12 * cove, -.025, "c5b58a"),
        (.38 + .22 * cove, -.10, "b9a47a"),
        (width, -.23, "8f9b78"),
        (width + .46 + .18 * cove, -.34, "637f78"),
        (width + 1.08 + .22 * cove, -.42, "456b70"),
    )
