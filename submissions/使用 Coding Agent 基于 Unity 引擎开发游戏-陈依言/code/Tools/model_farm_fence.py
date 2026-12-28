"""Pine boundary with pegged rails, weathered feet and a staggered silhouette."""
from pathlib import Path
from random import Random
from runpy import run_path


def make_fence(spans=11, spacing=1.32):
    workshop = run_path(str(Path(__file__).with_name("model_cottage_detail.py")))
    fence = workshop["House"]()
    fence.name = "GardenFence"
    rng = Random(431)
    posts = [
        (-(spans/2) * spacing + i*spacing, rng.uniform(-.032,.025), rng.uniform(.77,.91))
        for i in range(spans+1)
    ]
    for index, (x,z,height) in enumerate(posts):
        fence.grain(1,(0,1,0))
        corners = ((-.076,-.063),(.055,-.074),(.085,-.047),(.077,.054),
                   (.050,.083),(-.056,.077),(-.092,.050),(-.088,-.042))
        # Battered base, taper and an asymmetric top cut read from above.
        rings = [
            [(x+dx*scale+lean, y + tilt*dx, z+dz*scale) for dx,dz in corners]
            for y, scale, lean, tilt in ((-.008,1.15,0,0),(.125,1.03,-.007,0),
                                        (height-.043,.95,.013,0),(height-.009,.79,.015,.24))
        ]
        island={}
        colors = ("ae9368","c3a97f","c2a477","a68862")
        for row, (a,b) in enumerate(zip(rings,rings[1:])):
            for k, (dx,dz) in enumerate(corners):
                n=(k+1)%len(corners)
                shade = "99865f" if row==0 else colors[(index+k//3+row)%len(colors)]
                fence.panel((a[k],a[n],b[n],b[k]),shade,(dx,0,dz),island)
        fence.grain(0)
        fence.panel(rings[-1],"d0b88a",(0,1,0),island)

    for i, (left,right) in enumerate(zip(posts,posts[1:])):
        x0,z0,_=left
        x1,z1,_=right
        for tier in range(2):
            y0 = (.284,.572)[tier] + rng.uniform(-.029,.021)
            y1 = (.284,.572)[tier] + rng.uniform(-.025,.032)
            shade = ("ba9b69","c8ab7b","bda27a","d0ae7f")[(i+2*tier)%4]
            # Two joined lengths give each rail a modest sag and an off-center grain.
            ridge = ((x0+x1)*.5, (y0+y1)*.5-rng.uniform(.008,.030), (z0+z1)*.5+.007)
            fence.timber((x0,y0,z0),ridge,.100,.098,shade)
            fence.timber(ridge,(x1,y1,z1),.100,.098,shade)
            fence.grain(0)
            for x, y, z in ((x0+.041,y0,z0), (x1-.041,y1,z1)):
                fence.beam((x,y,z-.073),(x,y,z-.093),.014,"86684d",.009,n=7)
    return fence
