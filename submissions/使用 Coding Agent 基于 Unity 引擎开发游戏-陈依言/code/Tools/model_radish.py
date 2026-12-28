"""French Breakfast radish, with a continuous painted taproot beneath the soil plane."""
from math import sin, cos, pi
from mathutils import Vector


def make_plant(ripe, Part, unity, trimmed=False):
    class PaintedRadish(Part):
        def __init__(self, name):
            super().__init__(name)
            self.pigments = {}

        def mesh(self, scene, parent, material):
            obj = super().mesh(scene, parent, material)
            pigments = obj.data.color_attributes["Pigment"].data
            for loop in obj.data.loops:
                if loop.vertex_index in self.pigments:
                    pigments[loop.index].color_srgb = self.pigments[loop.vertex_index]
            return obj

    plant = PaintedRadish("RadishRipeBody" if ripe else "RadishSproutBody")

    def vertex(position, rgb, alpha=1.0):
        index = len(plant.verts)
        plant.verts.append(unity(position))
        plant.pigments[index] = tuple(channel/255 for channel in rgb) + (alpha,)
        return index

    def face(ids, outward, soft=False):
        a,b,c = (Vector(plant.verts[i]) for i in ids[:3])
        if (b-a).cross(c-a).dot(Vector(unity(outward))) < 0:
            ids = tuple(reversed(ids))
        plant.face(ids,"ffffff",soft)

    def mix(a,b,t):
        return tuple(x+(y-x)*t for x,y in zip(a,b))

    def taproot():
        # Top two thirds of the swollen root are scarlet. The cream root and its
        # hooked tip are visible only after the plant has cleared the bed.
        rings = [
            (.125,.025,0,0),(.117,.080,.001,0),(.096,.113,.002,0),
            (.065,.134,.001,-.002),(.018,.146,-.002,-.003),(-.055,.144,-.006,-.003),
            (-.12,.135,-.009,.001),(-.160,.126,-.009,.004),(-.174,.122,-.009,.006),
            (-.194,.116,-.009,.007),(-.235,.103,-.002,.009),(-.272,.077,.006,.009),
            (-.301,.044,.015,.009),(-.32,.023,.020,.008),(-.343,.014,.019,.007),
            (-.371,.009,.022,.005),(-.402,.005,.039,-.006),(-.432,.0019,.055,-.018)]
        sides=24
        rows=[]
        for j,(height,r,x,z) in enumerate(rings):
            ring=[]
            for k in range(sides):
                angle=2*pi*k/sides
                white_line=.009*sin(3*angle+.7)+.006*cos(5*angle-.5)
                fade=min(1,max(0,(-height-.154+white_line)/.042))
                fade=fade*fade*(3-2*fade)
                highlight=.46+.21*cos(angle*2+.3)+.1*sin(angle-.9)+.08*height
                red=mix((184,67,75),(229,100,101),highlight)
                cream=mix((223,197,159),(252,236,198),highlight)
                radius=r*(1+.024*sin(3*angle+j*.09)+.013*cos(5*angle))
                ring.append(vertex((x+radius*cos(angle),height,z+.96*radius*sin(angle)),mix(red,cream,fade)))
            rows.append(ring)
        for upper, lower in zip(rows,rows[1:]):
            for i in range(sides):
                j=(i+1)%sides
                a=(i+.5)*2*pi/sides
                face((upper[i],lower[i],lower[j],upper[j]),(cos(a),0,sin(a)),True)
        face(rows[0],(0,1,0));face(rows[-1],(0,-1,0))

    def leaf(angle, length, width, rise, stem_length, tone, cotyledon=False):
        dx,dz=cos(angle),sin(angle)
        crown=.119 if ripe else .027
        start=(dx*.006,crown,dz*.006)
        joint=(dx*.41*stem_length,crown+.045*(1 if ripe else .47),dz*.41*stem_length)
        base=(dx*stem_length, crown+(.085 if ripe else .045), dz*stem_length)
        thickness=.009 if ripe else .0045
        plant.beam(start,joint,thickness,"acc27e",thickness*.87,n=6)
        plant.beam(joint,base,thickness*.87,"95b56c",thickness*.72,n=6)
        # Side lobes have short separate necks and a broad terminal lobe. Cotyledons
        # share a notch at the tip between two round lobes, offset from the growing bud.
        if cotyledon:
            outline=[(0,.09),(.14,.46),(.34,.77),(.58,.99),(.79,.94),(.92,.74),(1,.34)]
        else:
            outline=[(0,.065),(.09,.16),(.155,.45),(.21,.53),(.265,.24),(.315,.29),
                     (.385,.62),(.435,.69),(.48,.42),(.535,.48),(.61,.82),(.70,1.0),
                     (.80,.93),(.89,.69),(.96,.41),(1,.045)]
        top=[]; bottom=[]
        green_dark,green_light=(((61,110,75),(125,166,98)) if tone==0 else
                               ((73,127,75),(153,177,99)) if tone==1 else ((63,120,80),(135,168,102)))
        alpha=.34 if cotyledon else .27
        sections=(-1.0,-.12,0,.12,1.0)
        for fraction,spread in outline:
            tr=[];br=[]
            for across in sections:
                # Irregular leaf teeth and a shallow fold vary from one side to the other.
                skew=sin(fraction*3*pi+angle)*fraction*.045*across
                halfway=cotyledon and fraction>.78
                u=fraction+skew - (.095*max(0,1-abs(across))*(fraction-.78)/.22 if halfway else 0)
                side=across*width*spread*(1+.10*sin(4*pi*fraction+angle)*across)
                side+=sin(u*pi)*.12*width*cos(angle)
                lift=rise*u + length*(.21*sin(pi*u)-.12*u*u)
                fold=length*.063*spread*(1-abs(across))
                position=(base[0]+dx*u*length-dz*side,base[1]+lift+fold,base[2]+dz*u*length+dx*side)
                top_rgb=mix(green_dark,green_light,.38+.30*(across+1)/2+.14*sin(pi*fraction))
                if across==0:
                    top_rgb=mix(top_rgb,(188,198,126),.62 if not cotyledon else .32)
                tr.append(vertex(position,top_rgb,alpha))
                under=mix(green_dark,(114,153,86),.13+.17*fraction)
                br.append(vertex((position[0],position[1]-.003,position[2]),under,alpha))
            top.append(tr);bottom.append(br)
        for i in range(len(outline)-1):
            for j in range(len(sections)-1):
                face((top[i][j],top[i+1][j],top[i+1][j+1],top[i][j+1]),(0,1,0),True)
                face((bottom[i][j],bottom[i+1][j],bottom[i+1][j+1],bottom[i][j+1]),(0,-1,0),True)
            for j,sign in ((0,-1),(-1,1)):
                face((top[i][j],bottom[i][j],bottom[i+1][j],top[i+1][j]),(-dz*sign,0,dx*sign))
        for j in range(len(sections)-1):
            face((top[-1][j],top[-1][j+1],bottom[-1][j+1],bottom[-1][j]),(dx,0,dz))

    if trimmed:
        taproot()
        for angle in (.24, 2.4, 4.72):
            plant.beam((0,.107,0),(.039*cos(angle),.188,.039*sin(angle)),.011,"91ab6a",.007,n=7)
        return plant
    if ripe:
        taproot()
        leaves=[(.22,.261,.066,.079,.083,0),(1.58,.229,.069,.125,.068,1),
                (2.75,.251,.069,.116,.079,2),(4.10,.234,.063,.066,.084,0),
                (5.29,.228,.062,.142,.067,1),(.88,.135,.040,.185,.031,2)]
        for args in leaves:
            leaf(*args)
    else:
        plant.beam((0,-.015,0),(0,.034,0),.009,"c88178",.006,n=7)
        leaf(.34,.110,.058,.025,.039,1,True)
        leaf(3.41,.10,.055,.035,.033,2,True)
        leaf(1.70,.07,.024,.067,.017,0)
    return plant
