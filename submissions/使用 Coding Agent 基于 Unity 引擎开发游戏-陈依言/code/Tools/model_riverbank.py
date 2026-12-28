"""Model eroded sand shelves and uneven clusters of lithic stones, in Unity metres."""
from math import cos, hypot, pi, sin
from random import Random


def shape_coast(knots, round_corners):
    return round_corners(knots, .54)


def dress_bank(part, unity, coast):
    rng = Random(430)
    shades = ("a99b83","b0a38c","bfb094","978e7c","b4aa98")
    travelled = 0.0
    next_patch = .62
    for (ax,az),(bx,bz) in zip(coast,coast[1:]):
        dx,dz = bx-ax,bz-az
        length = hypot(dx,dz)
        # Positive outside points toward the water on this length of the coast.
        nx,nz = dz/length,-dx/length
        while next_patch < travelled+length:
            frac = (next_patch-travelled)/length
            x,z = ax+dx*frac,az+dz*frac
            for count in range(rng.choice((2,3,4))):
                # Smaller, flatter stones collect lower where the water reaches.
                radius = rng.uniform(.13,.34) if count==0 else rng.uniform(.065,.16)
                along = rng.uniform(-.36,.36) if count else 0
                level = rng.uniform(-.08,.11)-count*.055
                cross = rng.uniform(-.20,.13)+count*.065
                cx=x+along*dx/length+nx*cross
                cz=z+along*dz/length+nz*cross
                rock(part,cx,cz,level,radius,rng,shades)
            if rng.random() < .78:
                # Wind-bent reed leaves; a varied clump behind a rock, never a row.
                for _ in range(rng.randrange(5,9)):
                    angle=rng.uniform(0,2*pi)
                    tx=x-.34*nx+rng.uniform(-.21,.21)
                    tz=z-.34*nz+rng.uniform(-.21,.21)
                    height=rng.uniform(.17,.48)
                    leaf(part,unity,tx,tz,height,angle,rng.choice(("859960","8a9f63","748958","a8ad6d")))
            next_patch += rng.uniform(1.25,2.45)
        travelled += length


def rock(part,x,z,level,radius,rng,palette):
    sides = rng.choice((7,8,9))
    offset = rng.uniform(0,2*pi)
    outline = []
    for i in range(sides):
        angle = offset+i*2*pi/sides
        outline.append((cos(angle)*rng.uniform(.80,1.15), sin(angle)*rng.uniform(.72,1.0)))
    height = radius*rng.uniform(.48,.76)
    shift = radius*rng.uniform(-.22,.22)
    first = len(part.faces)
    part.profile(outline,[(x,level-height*.78,z,radius*.72,radius*.57),
                          (x,level-height*.32,z,radius,radius*.88),
                          (x+shift,level+height*.42,z,radius*.92,radius*.79),
                          (x+2*shift,level+height*.75,z+.16*radius,radius*.43,radius*.48)],
                 rng.choice(palette))
    part.mark(first,6)


def leaf(part,unity,x,z,height,angle,tint):
    # Two rows of curved ribbons provide both the fold and a taper to the tip.
    dx,dz=cos(angle),sin(angle)
    start=len(part.verts)
    for t in (0,.46,1):
        bulge=.019*(1-t*.9)
        bend=.15*t*t
        centre=(x+dx*bend,height*t,z+dz*bend)
        part.verts.extend(unity((centre[0]-dz*bulge*side,centre[1],centre[2]+dx*bulge*side)) for side in (-1,1))
    for j in (0,2):
        ids=(start+j,start+j+1,start+j+3,start+j+2)
        part.face(ids,tint,True)
        part.face(reversed(ids),tint,True)
