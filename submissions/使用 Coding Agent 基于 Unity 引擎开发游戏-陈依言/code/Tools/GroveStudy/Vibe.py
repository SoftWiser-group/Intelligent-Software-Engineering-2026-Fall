"""Willow and alder from the natural-language brief."""
from math import cos, pi, sin
from random import Random


def build_crown(tree, species):
    if species not in ("willow", "alder"):
        raise ValueError(f"Unsupported tree species: {species}")

    rng = Random(1704 if species == "willow" else 2809)

    def branch(start, end, radius, tint):
        tree.beam(start, end, radius, tint, radius * 0.72, 7)

    def cluster(center, scale, tint):
        tree.ell(center, scale, tint, n=10, rings=5, soft=True)

    if species == "willow":
        # A bowed leader and uneven crown give the tree a clear shoreward lean.
        branch((0, 1.38, 0), (0.18, 2.10, 0.04), 0.085, "795d45")
        branch((0.03, 1.72, 0), (0.47, 2.20, 0.02), 0.052, "86694b")
        branch((0.10, 1.84, 0.02), (-0.32, 2.20, 0.14), 0.049, "86694b")
        branch((0.15, 1.91, 0.01), (0.15, 2.23, -0.40), 0.044, "86694b")
        branch((0.18, 1.96, 0.03), (0.37, 2.18, 0.43), 0.043, "86694b")

        for center, scale, tint in (
            ((0.40, 2.18, 0.02), (0.49, 0.34, 0.47), "83a96b"),
            ((-0.30, 2.18, 0.12), (0.43, 0.32, 0.43), "91b474"),
            ((0.15, 2.28, -0.34), (0.42, 0.34, 0.42), "789d63"),
            ((0.36, 2.22, 0.39), (0.41, 0.32, 0.42), "86aa6c"),
            ((0.10, 2.49, 0.02), (0.40, 0.34, 0.39), "9ab879"),
        ):
            cluster(center, scale, tint)

        for i in range(9):
            angle = 2 * pi * i / 9
            x, z = 0.12 + 0.58 * cos(angle), 0.58 * sin(angle)
            end = (x, 1.92 + rng.uniform(-0.08, 0.12), z)
            branch((0.12, 2.05, 0), end, 0.025, "90704d")
            cluster((x, end[1] - 0.17, z),
                    (rng.uniform(0.105, 0.15), rng.uniform(0.25, 0.34),
                     rng.uniform(0.11, 0.16)),
                    rng.choice(("91ae6d", "a0b879", "82a365")))
    else:
        # Branches fan out into a broad, low-domed crown.
        branch((0, 1.40, 0), (0, 2.12, 0), 0.087, "795d45")
        for i in range(6):
            angle = 2 * pi * i / 6 + 0.18
            dx, dz = cos(angle), sin(angle)
            end = (dx * 0.78, 2.15 + rng.uniform(-0.04, 0.10), dz * 0.72)
            branch((0, 1.70, 0), end, 0.047, "86694b")
            branch(end, (dx * 0.91, end[1] + 0.12, dz * 0.84),
                   0.027, "90704d")

        for i in range(8):
            angle = 2 * pi * i / 8
            radius = rng.uniform(0.59, 0.76)
            cluster((radius * cos(angle), 2.17 + rng.uniform(-0.02, 0.10),
                     radius * 0.88 * sin(angle)),
                    (rng.uniform(0.34, 0.43), rng.uniform(0.28, 0.34),
                     rng.uniform(0.32, 0.40)),
                    rng.choice(("789b61", "86a96a", "94b274")))
        cluster((0, 2.39, 0), (0.53, 0.39, 0.50), "9ab879")
        cluster((-0.12, 2.24, -0.10), (0.40, 0.31, 0.38), "a4bd80")
