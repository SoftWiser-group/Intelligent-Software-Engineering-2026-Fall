"""Natural language arm: bend the original normal using a shallow relief field."""
import math


def shape_normal(position, normal):
    x, y, z = position
    nx, ny, nz = normal
    cheek = math.exp(-((abs(x) - 0.16) / 0.075) ** 2 - ((y + 0.045) / 0.085) ** 2)
    brow = math.exp(-(x / 0.17) ** 4 - ((y - 0.105) / 0.045) ** 2)
    chin = math.exp(-(x / 0.12) ** 4 - ((y + 0.205) / 0.045) ** 2)

    # The returned direction is normalized by the common import step.
    dfdx = (
        0.020 * math.copysign(1.0, x) * cheek * (-2.0 * (abs(x) - 0.16) / 0.075**2)
        + 0.012 * brow * (-4.0 * x**3 / 0.17**4)
        + 0.010 * chin * (-4.0 * x**3 / 0.12**4)
        + 0.0015 * (37.0 * math.cos(37.0 * x + 11.0 * z) * math.sin(31.0 * y - 9.0 * z)
                    + 31.95 * math.cos(71.0 * x - 17.0 * y) * math.sin(43.0 * z + 13.0 * y))
    )
    dfdy = (
        0.020 * cheek * (-2.0 * (y + 0.045) / 0.085**2)
        + 0.012 * brow * (-2.0 * (y - 0.105) / 0.045**2)
        + 0.010 * chin * (-2.0 * (y + 0.205) / 0.045**2)
        + 0.0015 * (-11.0 * math.cos(37.0 * x + 11.0 * z) * math.sin(31.0 * y - 9.0 * z)
                    - 17.0 * math.sin(71.0 * x - 17.0 * y) * math.sin(43.0 * z + 13.0 * y)
                    + 5.85 * math.sin(71.0 * x - 17.0 * y) * math.cos(43.0 * z + 13.0 * y))
    )
    dfdz = 0.0015 * (
        11.0 * math.cos(37.0 * x + 11.0 * z) * math.sin(31.0 * y - 9.0 * z)
        - 9.0 * math.sin(37.0 * x + 11.0 * z) * math.cos(31.0 * y - 9.0 * z)
        + 19.35 * math.sin(71.0 * x - 17.0 * y) * math.cos(43.0 * z + 13.0 * y)
    )
    return nx - dfdx, ny - dfdy, nz - dfdz
