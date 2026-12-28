"""Countertop seed packets, designed to fit the free front lip of the morning stall."""
from math import cos, radians, sin, tau


def make_tray(Part, unity):
    part = Part("MarketSeedEnvelopes")
    # The narrow rack leaves room for the two baskets of produce behind it.
    part.box((0,.026,0),(1.42,.052,.258),"93653e",.009)
    part.box((0,.102,.108),(1.41,.16,.035),"ad8050",.006)
    for x in (-.687,-.229,.229,.687):
        part.box((x,.103,0),(.037,.165,.25),"bd935f",.007)
    part.box((0,.083,-.113),(1.42,.102,.032),"b68653",.008)
    part.box((0,.132,-.114),(1.415,.014,.035),"e1ba80",.004)
    for x in (-.638,-.239,.239,.638):
        part.beam((x,.078,-.13),(x,.078,-.134),.009,"795538",n=6)

    def packet(x, roll, z, height, mark, accent, back=False):
        angle=radians(roll)
        def at(u,v,depth):
            # Yaw is shared with the stall. The slight backwards tilt is visible from above.
            y=v*cos(angle)+u*sin(angle)
            return (x+u*cos(angle)-v*sin(angle),height+y,z+y*.16+depth)
        def face(points, depth, color, front=True):
            area=sum(u*points[(i+1)%len(points)][1]-v*points[(i+1)%len(points)][0] for i,(u,v) in enumerate(points))
            ids=[]
            for u,v in points:
                ids.append(len(part.verts))
                part.verts.append(unity(at(u,v,depth)))
            if (area>0)==front: ids.reverse()
            part.face(ids,color)
        def oval(u,v,rx,ry,depth,color,sides=12):
            face([(u+rx*cos(tau*i/sides),v+ry*sin(tau*i/sides)) for i in range(sides)],depth,color)
        outline=[(-.167,0),(.168,0),(.196,.052),(.196,.386),(.184,.420),
                 (-.181,.420),(-.197,.388),(-.197,.048)]
        face(outline,0,"f6e6bf")
        face(outline,.028,"cea978",False)
        for i,corner in enumerate(outline):
            neighbour=outline[(i+1)%len(outline)]
            start=len(part.verts)
            part.verts.extend(unity(at(*p,d)) for p,d in ((neighbour,0),(corner,0),(corner,.028),(neighbour,.028)))
            part.face(tuple(reversed(range(start,start+4))),"d4b181")
        face([(-.196,.359),(.196,.359),(.187,.408),(-.184,.408)],-.0018,accent)
        face([(-.186,.408),(.186,.408),(.178,.423),(-.177,.423)],-.0028,"ead4a8")
        face([(-.196,.359),(-.172,.346),(.168,.346),(.196,.359)],-.0022,"d1ad81")
        if back: return
        face([(-.17,.05),(-.125,.075),(.159,.075),(.181,.05)],-.0018,accent)
        face([(-.177,.341),(-.135,.31),(-.15,.252)],-.002,"e5cea6")
        face([(.132,.087),(.181,.123),(.18,.093)],-.002,"e8d0a5")
        if mark=="radish":
            face([(-.059,.125),(-.047,.111),(-.064,.086),(-.09,.076),(-.074,.098)],-.006,"bd916d")
            face([(-.074,.105),(-.087,.133),(-.074,.172),(-.022,.227),(.027,.263),
                  (.059,.261),(.077,.24),(.074,.209),(.043,.17),(-.019,.117)],-.0052,"9d5958")
            face([(-.067,.112),(-.077,.135),(-.063,.162),(-.023,.187),(.012,.16),(-.017,.128)],-.007,"fff5d8")
            face([(-.066,.166),(-.018,.222),(.029,.254),(.056,.253),(.068,.234),
                  (.065,.208),(.031,.174),(.002,.151),(-.029,.149)],-.0082,"d66062")
            face([(-.057,.175),(-.025,.213),(.025,.247),(-.005,.214)],-.0093,"f89a83")
            face([(.034,.246),(.001,.262),(-.018,.299),(.013,.296),(.042,.263)],-.009,"769955")
            face([(.038,.246),(.049,.29),(.081,.317),(.073,.281)],-.0096,"548a65")
            face([(.046,.248),(.085,.276),(.114,.278),(.093,.257)],-.0104,"87a956")
        elif mark=="pumpkin":
            face([(-.007,.250),(-.009,.276),(.007,.303),(.041,.307),(.042,.292),
                  (.019,.283),(.014,.252)],-.005,"747849")
            oval(0,.192,.121,.067,-.0063,"af6d39",18)
            oval(-.06,.199,.055,.062,-.0074,"db8b43")
            oval(.063,.198,.053,.063,-.0077,"e29443")
            oval(0,.197,.058,.072,-.0088,"f6b357",14)
            face([(-.034,.193),(-.03,.223),(-.012,.241),(-.021,.211)],-.0102,"ffe399")
            face([(.016,.262),(.044,.283),(.085,.287),(.064,.263),(.031,.253)],-.009,"829d59")
        else:
            face([(-.095,.235),(-.087,.255),(-.055,.269),(0,.257),(.055,.27),(.091,.251),
                  (.097,.225),(.083,.192),(.036,.134),(.012,.115),(-.008,.113),(-.046,.142),(-.081,.189)],-.006,"be535b")
            face([(-.085,.231),(-.078,.249),(-.049,.26),(-.002,.245),(.053,.26),(.08,.244),
                  (.081,.22),(.056,.18),(.014,.131),(-.008,.124),(-.047,.157),(-.073,.196)],-.0078,"e67270")
            for u,v in ((-.051,.216),(-.004,.21),(.046,.22),(-.030,.177),(.020,.167)):
                face([(u-.006,v+.006),(u+.006,v+.004),(u,v-.010)],-.0095,"ffe3a5")
            face([(-.006,.254),(-.057,.26),(-.077,.283),(-.031,.278),(-.01,.294),
                  (.011,.319),(.025,.317),(.017,.281),(.059,.286),(.085,.277),(.039,.26),
                  (.042,.243),(.007,.256),(-.017,.241)],-.0105,"618b5f")

    for x,angle,mark,accent in ((-.452,2,"radish","809bb2"),(0,-2,"pumpkin","d39353"),(.452,1,"berry","b96f7e")):
        packet(x+.014,-angle,.006,.12,None,accent,True)
        packet(x,angle,-.070,.083,mark,accent)
    return [part]
