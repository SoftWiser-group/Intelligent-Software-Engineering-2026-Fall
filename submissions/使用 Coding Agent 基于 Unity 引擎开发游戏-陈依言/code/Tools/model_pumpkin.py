"""One-mesh pumpkin stages for the Harbor workshop. Positions are in Unity metres."""
from math import cos, sin, pi
from mathutils import Vector


def make_plant(stage, Part, unity, picked=False):
    class PaintedPlant(Part):
        alpha = 1.0

        def __init__(self, name):
            super().__init__(name)
            self.alphas = []
            self.skin_colors = {}

        def face(self, ids, col, soft=False):
            super().face(ids, col, soft)
            self.alphas.append(self.alpha)

        def mesh(self, scene, parent, mat):
            obj = super().mesh(scene, parent, mat)
            pigments = obj.data.color_attributes["Pigment"]
            for poly, alpha in zip(obj.data.polygons, self.alphas):
                for i in poly.loop_indices:
                    tint = self.skin_colors.get(obj.data.loops[i].vertex_index)
                    if tint is not None:
                        pigments.data[i].color_srgb = (*tint, 1)
                    elif alpha < 1:
                        color = pigments.data[i].color_srgb
                        pigments.data[i].color_srgb = (*color[:3], alpha)
            return obj

    plant = PaintedPlant("Pumpkin"+stage+"Body")

    def point(p):
        plant.verts.append(unity(p))
        return len(plant.verts)-1

    def face(indices, pigment, outward, smooth=False):
        a,b,c = (Vector(plant.verts[i]) for i in indices[:3])
        if (b-a).cross(c-a).dot(Vector(unity(outward))) < 0:
            indices = tuple(reversed(indices))
        plant.face(indices,pigment,smooth)

    def blade(base, angle, length, width, tilt, light=False, seed_leaf=False):
        # One continuous blade with a folded centre and broad, separated palmate lobes.
        # A small smooth cotyledon uses the same construction without the side lobes.
        dx,dz = cos(angle),sin(angle)
        def cp(u,v,height):
            return (base[0]+dx*u*length-dz*v*width,
                    base[1]+tilt*length*u + height,
                    base[2]+dz*u*length+dx*v*width)
        if seed_leaf:
            outline=[(0,0),(.11,-.55),(.36,-.88),(.66,-.95),(.87,-.66),
                     (1,-.17),(.98,.30),(.81,.76),(.54,.94),(.26,.80),(.06,.36)]
        else:
            side=[(-.04,-.10),(-.09,-.55),(.05,-.61),(.08,-.95),(.22,-.85),
                  (.32,-.68),(.42,-.90),(.52,-.72),(.59,-.67),(.64,-.52),(.65,-.30)]
            outline=[(0,0),*side,(1,0),*((u,-v) for u,v in reversed(side))]
        top = []; bottom=[]
        centre=(.34,0)
        ridge=.075*length
        centre_world=cp(*centre,ridge)
        tc=point(centre_world)
        bc=point(cp(*centre,ridge-.004))
        coords=[]
        for u,v in outline:
            lift=length*(.035*sin(u*pi)-.081*abs(v)-.077*u*u)
            coords.append(cp(u,v,lift))
            top.append(point(coords[-1]));bottom.append(point(cp(u,v,lift-.004)))
        main,bright,under=("7fa15d","90ac67","628650") if light else ("628c56","78a061","50764a")
        plant.alpha=.30 if not seed_leaf else .36
        for i,(u,v) in enumerate(outline):
            j=(i+1)%len(outline)
            face((tc,top[i],top[j]),bright if (v+outline[j][1])<-.1 else main,(0,1,0))
            face((bc,bottom[i],bottom[j]),under,(0,-1,0))
            qu=(u+outline[j][0])*.5-.34;qv=(v+outline[j][1])*.5
            face((top[i],bottom[i],bottom[j],top[j]),under,(dx*qu-dz*qv,0,dz*qu+dx*qv))
        plant.alpha=1
        targets=[max(range(len(outline)),key=lambda i:outline[i][0])]
        if not seed_leaf:
            targets += [min(range(len(outline)),key=lambda i:outline[i][1]),max(range(len(outline)),key=lambda i:outline[i][1])]
        for k in targets:
            a=Vector(centre_world);b=Vector(coords[k]);b=a+(b-a)*.84
            lift=Vector((0,.0018,0))
            plant.beam(tuple(a+lift),tuple(b+lift),length*.015,"a3b47b",length*.005,5)

    def stem(a,b,c,r, col="709052"):
        plant.beam(a,b,r,col,r*.88,n=7)
        plant.beam(b,c,r*.88,col,r*.66,n=7)

    def tendril(at,angle):
        dx,dz=cos(angle),sin(angle);last=at
        for j in range(1,12):
            t=j/11; theta=pi*2.45*t
            q=(at[0]+dx*(.065*t+.021*sin(theta)), at[1]+.026*t+.018*(1-cos(theta)),at[2]+dz*(.065*t+.021*sin(theta)))
            plant.beam(last,q,.0045*(1-t*.45),"94aa68",n=5)
            last=q

    def blossom(at,radius, spent=False):
        # Five connected trumpet lobes form a flared corolla. Its open centre faces the sky.
        golden = ["c78036","efab40","ffcf58","f8bd49"]
        dried = ["896047","a87547","bb8b4b","bf9455"]
        colors = dried if spent else golden
        segments=30
        rings=[]
        for lev,(rr,yy) in enumerate(((.13,.00),(.26,.25),(.51,.53),(1.,.74))):
            ring=[]
            for i in range(segments):
                ang=2*pi*i/segments+.24
                lobe=(.5+.5*cos(5*(ang-.24)))**.78
                spread=rr*((.59+.41*lobe) if lev==3 else (1-.05*(1-lobe)))
                lift=yy+(.16*lobe if lev==3 else .035*lobe)
                x=radius*spread*cos(ang);z=radius*spread*sin(ang)
                ring.append(point((at[0]+x,at[1]+radius*(lift-.26*x/radius+.24*z/radius),at[2]+z)))
            rings.append(ring)
        underside=[]
        for idx in rings[-1]:
            bx,by,bz=plant.verts[idx]
            underside.append(point((bx,bz-.004,-by)))
        plant.alpha=.38
        for j in range(3):
            for i in range(segments):
                nxt=(i+1)%segments
                face((rings[j][i],rings[j+1][i],rings[j+1][nxt],rings[j][nxt]),
                     colors[j if j<2 else 2+(i//3)%2],(0,1,0))
        lower=point(at)
        for i in range(segments):
            nxt=(i+1)%segments
            face((lower,underside[i],underside[nxt]),colors[0],(0,-1,0))
            ang=2*pi*(i+.5)/segments+.24
            face((rings[-1][i],rings[-1][nxt],underside[nxt],underside[i]),colors[1],(cos(ang),0,sin(ang)))
        plant.alpha=1
        plant.ell((at[0],at[1]+radius*.29,at[2]),(radius*.22,radius*.27,radius*.21),"ec9d39" if not spent else "926a43",10,5)
        if not spent:
            for a in (.3,2.44,4.52):
                plant.ell((at[0]+cos(a)*radius*.1,at[1]+radius*.48,at[2]+sin(a)*radius*.1),
                          (radius*.083,radius*.12,radius*.08),"ffe49a",7,4)

    def pumpkin(young):
        # Single ten-rib envelope. The stylized lobes share vertices around the fruit.
        cx,cz=.09,-.072
        rx,rz,ry=(.144,.128,.109) if young else (.263,.237,.189)
        cy=ry+.007
        rows=[]; rings=12; segments=60
        # Paint the shared vertices rather than alternating colours at each longitude.
        # Most of the value shift runs from the shoulder to the ground. Faint pale
        # marks fade in the upper quarter of the green skin and break between ribs.
        def skin(index, a, lat):
            height = (sin(lat)+1)*.5
            ridge = .5 + .5*cos(10*a+.42)
            broad = .5 + .5*cos(3*a-.65+lat*.35)
            if young:
                shoulder = max(0,1-abs(height-.78)/.25)
                interrupted = max(0,.45+.55*sin(3*a+height*5.3))
                light = .16 + .48*height + .075*broad + .06*ridge + .23*shoulder*interrupted*ridge
                low, high = (89,132,79),(135,169,104)
            else:
                # Stay within the ripe crop's authored accent range in SceneLooks.json.
                light = .08 + .56*height + .12*broad + (.04+.18*height)*ridge
                low, high = (220,148,80),(230,162,81)
            t = min(1,max(0,light))
            plant.skin_colors[index] = tuple((l+(h-l)*t)/255 for l,h in zip(low,high))

        bottom=point((cx,cy-ry,cz))
        skin(bottom,0,-pi/2)
        for j in range(1,rings):
            lat=-pi/2+j*pi/rings
            row=[]
            for i in range(segments):
                a=2*pi*i/segments
                lobe=.5+.5*cos(10*a+.42)
                radius=cos(lat)**.78*(.89+.11*lobe+.017*sin(3*a+.23))
                y=cy+ry*sin(lat)*(.94+.047*lobe)
                index=point((cx+rx*radius*cos(a),y,cz+rz*radius*sin(a)))
                row.append(index)
                skin(index,a,lat)
            rows.append(row)
        top=point((cx,cy+ry*.928,cz))
        skin(top,0,pi/2)
        for i in range(segments):
            n=(i+1)%segments
            a=2*pi*(i+.5)/segments
            col = "739c5b" if young else "e6a251"
            face((bottom,rows[0][i],rows[0][n]),col,(0,-1,0),True)
            for j in range(len(rows)-1):
                face((rows[j][i],rows[j][n],rows[j+1][n],rows[j+1][i]),col,(cos(a),0,sin(a)),True)
            face((rows[-1][i],top,rows[-1][n]),col,(0,1,0),True)
        height=cy+ry*.94
        stem((cx,height-.02,cz),(cx-.017,height+.046,cz+.013),(cx-.056,height+.072,cz+.038),
             .025 if young else .032, "7b9151" if young else "9c8453")

    if picked:
        pumpkin(False)
        return plant

    origin=(-.072,.018,.055); crown=(-.05,.04,.055)
    if stage=="Sprout":
        for a,le,wi in ((.55,.131,.048),(3.79,.142,.055),(2.1,.14,.072)):
            base=(crown[0]+.035*cos(a),.088,crown[2]+.035*sin(a))
            stem(origin,(crown[0],.062,crown[2]),base,.012)
            blade(base,a,le,wi,.25,True,seed_leaf=a!=2.1)
        return plant

    # The vine, fruiting node, and three leaf bases stay in place through the adult stages.
    vine=[origin,(-.13,.029,.087),(-.19,.023,.152),(-.21,.032,.215)]
    stem(*vine[:3],.013)
    plant.beam(vine[2],vine[3],.009,"819853",.006,n=6)
    tendril(vine[3],2.1)
    stem(origin,(.009,.038,-.005),(.068,.048,-.057),.014)
    leaves=[((-.141,.175,.122),2.68,.227,.116,.12),((-.018,.191,.179),1.04,.213,.107,.24),
            ((-.139,.124,-.024),3.98,.19,.105,.11),((.153,.098,.066),.12,.168,.085,.10)]
    for i,(base,a,l,w,t) in enumerate(leaves):
        stem(origin,((base[0]+origin[0])*.5,base[1]*.68,(base[2]+origin[2])*.5),base,.011)
        blade(base,a,l,w,t,i%2==1)
    if stage=="Flower":
        stem((.06,.043,-.05),(.084,.09,-.065),(.09,.14,-.072),.014)
        blossom((.09,.139,-.072),.149)
        stem((-.07,.03,.06),(-.112,.10,.218),(-.121,.157,.249),.010)
        plant.ell((-.121,.177,.249),(.024,.044,.021),"c6ad54",9,5)
    else:
        pumpkin(stage=="Young")
        if stage=="Young":
            blossom((.178,.074,-.155),.046,True)
    return plant
