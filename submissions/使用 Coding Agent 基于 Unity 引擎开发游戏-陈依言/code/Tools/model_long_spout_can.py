"""Shape the enameled row watering can around the original farmer grip."""
from math import cos, sin, pi
from mathutils import Vector


def make_can(part_type):
    part = part_type("LongSpoutBody")
    blue, shade, glint = "598f9b", "386471", "93c3c7"
    brass, gold = "be925e", "f2cb85"
    circle = [(cos(i * 2*pi/20), sin(i * 2*pi/20)) for i in range(20)]

    # A pressed oval tank, raised foot and rolled rim. The open neck reads from above.
    part.profile(circle, [(0,-.167,.065,.129,.119), (0,-.15,.065,.163,.148),
                          (0,-.113,.065,.174,.158), (0,.058,.065,.165,.147),
                          (0,.085,.065,.145,.13), (0,.093,.065,.137,.124)], blue, True)
    part.disk((0,-.149,.065),.165,.012,.151,shade,20)
    part.disk((0,-.115,.065),.175,.008,.159,glint,20)
    part.disk((0,.087,.065),.15,.009,.136,gold,20)
    part.disk((0,.092,.072),.121,.006,.11,shade,20)
    part.disk((0,.099,.072),.102,.003,.091,"405e67",20)

    # The wood grip stays under the right hand. Brass mounts stand off the tank.
    for side in (-1,1):
        x=.127*side
        part.ell((x,.004,-.017),(.026,.028,.024),brass,10,5)
        part.beam((x,.004,-.017),(x,.087,-.079),.014,brass,n=9)
        part.beam((x,.087,-.079),(.09*side,.14,-.066),.014,gold,n=9)
    part.beam((-.096,.14,-.066),(.096,.14,-.066),.024,"996e4b",n=12)
    part.beam((-.066,.14,-.066),(.066,.14,-.066),.025,"c3925a",n=12)

    # A tapered swan-neck ends in a domed brass rose. Its perforations follow its plane.
    part.beam((0,-.088,.174),(0,-.025,.287),.065,shade,.044,16)
    part.beam((0,-.035,.274),(0,.126,.49),.047,blue,.034,16)
    part.beam((0,.084,.434),(0,.109,.466),.039,gold,.038,16)
    neck=Vector((0,.123,.485))
    normal=Vector((0,.70,.714)).normalized()
    horizontal=Vector((1,0,0))
    vertical=Vector((0,normal.z,-normal.y))
    def at(depth):
        return neck + depth*normal
    part.beam(at(0),at(.045),.039,brass,.083,20)
    part.beam(at(.045),at(.065),.083,gold,.085,20)
    part.beam(at(.065),at(.077),.08,brass,.073,20)
    for ring,count in ((0,1),(.031,6),(.057,10)):
        for i in range(count):
            angle=2*pi*i/count
            dot=at(.0774) + ring*(horizontal*cos(angle) + vertical*sin(angle))
            part.beam(dot,dot+.001*normal,.0065,"695949",n=6)
    # A small impressed sun on each shoulder breaks the uninterrupted enamel.
    for side in (-1,1):
        a=(side*.169,-.037,.064)
        b=(side*.177,-.037,.064)
        part.beam(a,b,.039,brass,.035,12)
        part.beam(b,(side*.179,-.037,.064),.025,gold,n=10)
    return [part]
