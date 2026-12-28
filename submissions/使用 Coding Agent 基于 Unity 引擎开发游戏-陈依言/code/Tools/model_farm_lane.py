"""Paint the farm lane onto the existing Meadow mesh, in Unity metres."""
from math import atan2, cos, hypot, pi, sin
from random import Random


def rounded_spine(knots, radius=.68):
    """Trim each corner and join its tangents with a quadratic arc."""
    spine = [knots[0]]
    for previous, corner, following in zip(knots, knots[1:], knots[2:]):
        def towards(other):
            dx, dz = other[0] - corner[0], other[1] - corner[1]
            portion = min(radius / hypot(dx, dz), .33)
            return corner[0] + dx * portion, corner[1] + dz * portion

        a, b = towards(previous), towards(following)
        for t in (0, .25, .5, .75, 1):
            u = 1 - t
            spine.append(tuple(u*u*a[i] + 2*u*t*corner[i] + t*t*b[i] for i in (0, 1)))
    return [*spine, knots[-1]]


def paint_lane(part, unity, knots, grass_pigment, blend):
    rng = Random(1821)
    spine = rounded_spine(knots)
    samples = []
    travelled = 0.0
    for a, b in zip(spine, spine[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]
        length = hypot(dx, dz)
        steps = max(1, round(length / .45))
        for step in range(steps):
            t = step / steps
            samples.append((a[0]+dx*t, a[1]+dz*t, travelled+length*t))
        travelled += length
    samples.append((*spine[-1], travelled))

    def polygon(coords, color, role, colors=None):
        first = len(part.verts)
        part.verts.extend(unity(point) for point in coords)
        part.face(range(first, len(part.verts)), color)
        index = len(part.faces)-1
        part.brush_faces[index] = (role, colors)
        if role == 5:
            part.trail_faces.add(index)

    def shade(rgb, drift):
        return "".join(f"{max(0, min(255, int(rgb[i:i+2], 16) + drift)):02x}" for i in (0, 2, 4))

    # Colour and shape ease into the verge. The centre stays lighter where feet
    # have worn through the loose earth. The two wheel-width shoulders collect grit.
    rows = []
    for i, (x, z, s) in enumerate(samples):
        a, b = samples[max(0, i-1)], samples[min(i+1, len(samples)-1)]
        dx, dz = b[0]-a[0], b[1]-a[1]
        length = hypot(dx, dz)
        nx, nz = -dz/length, dx/length
        left = .74 + .058*sin(2.7*s) + .037*cos(7.1*s)
        right = .71 + .060*sin(2.1*s+.6) + .028*sin(6.7*s)
        pinch = .84 + .16 * min(1, i / 4, (len(samples) - 1 - i) / 3)
        offsets = (left+.24, left+.09, left-.08, .40*left, .015, -.42*right,
                   -right+.08, -right-.08, -right-.23)
        heights = (.004, .009, .015, .021, .025, .021, .015, .009, .004)
        tints = ("ac9c72", "b4a074", "bba079", "c5ac84", "cab48f", "c3ad87",
                 "bba47a", "ada076", "ac9c72")
        dirt = (0, .16, .62, .94, 1, .94, .59, .14, 0)
        wash = round(4 * sin(s * 1.43) + 2 * cos(s * 2.8))
        row = []
        for d, y, tint, amount in zip(offsets, heights, tints, dirt):
            px, pz = x + nx * d * pinch, z + nz * d * pinch
            row.append(((px, y, pz), blend(grass_pigment(px, pz), shade(tint, wash), amount)))
        rows.append(row)

    for row, following in zip(rows, rows[1:]):
        for k in range(len(row) - 1):
            corners = (row[k], following[k], following[k+1], row[k+1])
            coords, colors = (tuple(values) for values in zip(*corners))
            role = 0 if k in (0, len(row) - 2) else 5
            polygon(coords, colors[0], role, colors)

    def flagstone(x, z, width, depth, angle, tint, height, dressed=False, base_y=.022):
        corners = [(-.84,-.63),(-.37,-.96),(.55,-.89),(.96,-.30),
                   (.89,.49),(.29,.92),(-.57,.84),(-.99,.27)]
        points = [(u*rng.uniform(.82,1.13),v*rng.uniform(.83,1.11)) for u,v in corners]
        wear = [rng.uniform(-.012,.011) for _ in points]
        base = []
        shoulder = []
        upper = []
        for i,(u,v) in enumerate(points):
            px,pz = u*width,v*depth
            dx,dz = px*cos(angle)-pz*sin(angle),px*sin(angle)+pz*cos(angle)
            base.append((x+dx*.97,base_y,z+dz*.97))
            shoulder.append((x+dx,height-(.021 if dressed else .012)+wear[i],z+dz))
            shrink = rng.uniform(.79,.94) if dressed else .89
            upper.append((x+dx*shrink,height+wear[i]*.46,z+dz*shrink))
        if not dressed:
            polygon(list(reversed(upper)),tint,6)
            for i in range(len(points)):
                j = (i+1)%len(points)
                polygon((base[i],upper[i],upper[j],base[j]),"ac9e80",6)
            return
        center = (x+.12*width,height+.006,z-.14*depth)
        for i in range(len(points)):
            j=(i+1)%len(points)
            polish = shade(tint, (7 if dressed else 3)+round(100*wear[i]))
            edge = shade(tint, -4+round(350*wear[i]))
            shaded = shade(tint, -30+round(360*wear[i]))
            polygon((base[i],shoulder[i],shoulder[j],base[j]), shaded,6)
            polygon((shoulder[i],upper[i],upper[j],shoulder[j]),edge,6)
            top = (upper[j],upper[i],center)
            top_tints = (edge,shade(tint,-2 if i not in (0,6) else -9),polish)
            polygon(top,tint,6,top_tints)

    # Hand set the main slabs. The two halves of the split stone leave an uneven
    # joint that reads even when the surface brush is reduced to a distant mip.
    stones = (
        (-5.26,1.01,.405,.223,-.14,"b9b8ab",.104),
        (-5.11,.569,.343,.201,.14,"bfbcac",.086),
        (-5.35,.204,.196,.160,-.16,"aeada4",.077),
        (-4.988,.202,.155,.145,.26,"bdb7a9",.066),
        (-5.00,-.192,.323,.196,.12,"b6b7a9",.088),
        (-4.91,-.603,.243,.156,-.23,"b6b5a5",.072),
        (-4.79,-.974,.205,.117,.27,"b1b3a6",.066),
    )
    for stone in stones:
        flagstone(*stone,dressed=True)
    for x,z,sz,a in ((-5.64,.802,.101,.55),(-4.814,.344,.077,-.32),(-5.41,-.311,.075,.8),
                     (-4.58,-.648,.060,.39),(-4.94,-1.169,.078,-.37)):
        flagstone(x,z,sz,sz*.63,a,"b0ac9c",.052)

    tops = ("d3c6a8","cabca0","d4c9af","c4ba9f","cdc4ad")
    for i in range(3,len(samples)-2,3):
        x,z,s = samples[i]
        prev = samples[i-1]
        angle = atan2(z-prev[1],x-prev[0])
        side = rng.choice((-1,1))
        lane_offset = side*rng.uniform(.52,.73)
        x -= sin(angle)*lane_offset
        z += cos(angle)*lane_offset
        for j in range(rng.choice((1,2,2,3))):
            stone = rng.uniform(.035,.081)
            flagstone(x+j*.104*cos(angle),z+j*.104*sin(angle),stone,stone*.67,
                      angle+rng.uniform(-.7,.7),rng.choice(tops),rng.uniform(.044,.054))
    # The stall stands on a small laid apron. Slabs widen as the lane reaches
    # the counter, with the inner ends hidden beneath the stall and its posts.
    apron = (
        (.75, 4.55, 5.86, 3, .182),
        (1.13, 4.25, 6.02, 4, .195),
        (1.53, 4.06, 6.31, 5, .199),
        (1.94, 4.03, 6.37, 5, .203),
        (2.35, 4.09, 6.40, 5, .192),
        (2.73, 4.27, 6.24, 4, .183),
    )
    stone_colors = ("a4a79f", "a9ada4", "b6b1a0", "9da39e", "afac9d",
                    "a9aba4", "b7b4a5", "9ca6a3")
    for row, (z, left, right, count, depth) in enumerate(apron):
        pitch = (right - left) / count
        cuts = [left, *(left + i * pitch + rng.uniform(-.11, .11) for i in range(1, count)), right]
        for column, (a, b) in enumerate(zip(cuts, cuts[1:])):
            x = (a + b) * .5
            tint = stone_colors[(row * 3 + column * 5) % len(stone_colors)]
            flagstone(x, z + rng.uniform(-.037, .037), (b - a) * .51, depth,
                      rng.uniform(-.21, .21), tint, rng.uniform(.057, .080), dressed=True, base_y=-.006)
    return spine
