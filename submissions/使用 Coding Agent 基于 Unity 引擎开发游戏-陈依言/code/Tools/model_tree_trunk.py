"""Build exposed roots and curved scaffold branches, in Unity metres."""
from math import cos, pi, sin
from mathutils import Vector

BARK = ("956d51", "9a7356", "916a50", "a17a58", "8e674d", "967054")


def section(part, rings, phase, sides=16):
    # Each ring is perpendicular to the local growth axis. The texture follows
    # the branch even where it leans. The UV seam is behind the lower trunk.
    base = len(part.verts)
    centers = [Vector(center) for center, _ in rings]
    arcs = [0.0]
    for i, center in enumerate(centers):
        if i:
            arcs.append(arcs[-1] + (center - centers[i - 1]).length)
        direction = centers[min(i+1, len(rings)-1)] - centers[max(i-1, 0)]
        axis = direction.normalized()
        guide = Vector((0,0,1)) if abs(axis.z)<.85 else Vector((1,0,0))
        side = axis.cross(guide).normalized()
        back = axis.cross(side)
        for spoke in range(sides):
            a = 2*pi*spoke/sides + phase
            radius = rings[i][1] * (1 + .105*sin(3*a+.45) + .053*cos(7*a + i*.36))
            at = center + radius*(side*cos(a) + back*sin(a))
            part.verts.append((at.x, -at.z, at.y))

    part.grain(1)
    part.face(reversed(range(base, base+sides)), BARK[4])
    for row in range(len(rings)-1):
        lo = base + row*sides
        hi = lo + sides
        for spoke in range(sides):
            next_spoke = (spoke+1) % sides
            v0 = spoke / (sides*.84)
            v1 = (spoke+1) / (sides*.84)
            u0, u1 = (.67*distance + phase for distance in arcs[row:row+2])
            part.face_uvs[len(part.faces)] = ((u0,v0), (u0,v1), (u1,v1), (u1,v0))
            shade = BARK[(spoke//2 + spoke//5) % len(BARK)]
            part.face((lo+spoke, lo+next_spoke, hi+next_spoke, hi+spoke), shade, True)
    top = base + (len(rings)-1)*sides
    part.face(range(top, top+sides), BARK[1])
    part.grain(0)


def add_trunk(part):
    section(part, (
        ((-.045,-.057,.025), .326), ((-.04,.079,.018), .278),
        ((-.024,.225,-.008), .217), ((.022,.49,-.023), .175),
        ((.073,.87,-.045), .155), ((.069,1.27,.004), .148),
        ((.016,1.60,.036), .124), ((-.051,1.91,.045), .080),
        ((-.09,2.18,.04), .051),
    ), .44, sides=20)
    # Four asymmetric roots overlap the broad trunk foot, then disappear into
    # the ground one at a time. The narrow recesses between them stay visible.
    for phase, rings in (
        (.42, (((-.044,.274,-.010),.151),((-.258,.115,-.093),.132),
               ((-.408,.042,-.167),.082),((-.603,-.057,-.252),.028))),
        (1.36, (((.032,.262,-.020),.132),((.192,.142,.137),.117),
                ((.308,.036,.269),.082),((.412,-.052,.410),.021))),
        (3.07, (((.019,.120,-.003),.118),((.193,.044,-.201),.099),
                ((.334,.009,-.321),.059),((.452,-.054,-.419),.023))),
        (5.31, (((-.056,.167,.049),.133),((-.178,.085,.255),.122),
                ((-.229,.045,.364),.059),((-.357,-.050,.437),.019))),
    ):
        section(part, rings, phase, sides=10)
    for phase, rings in (
        (1.13, (((.048,.87,-.012),.112), ((-.12,1.18,.037),.103), ((-.41,1.51,.127),.084),
                ((-.62,1.85,.111),.057), ((-.67,2.14,.049),.031))),
        (2.61, (((.034,1.04,-.019),.122), ((.25,1.29,-.012),.106), ((.52,1.55,-.092),.078),
                ((.67,1.85,-.20),.049), ((.79,2.11,-.19),.026))),
        (4.18, (((.010,1.42,-.012),.081), ((-.04,1.62,.23),.065), ((-.19,1.90,.39),.052),
                ((-.34,2.14,.47),.026))),
    ):
        section(part, rings, phase, sides=10)
