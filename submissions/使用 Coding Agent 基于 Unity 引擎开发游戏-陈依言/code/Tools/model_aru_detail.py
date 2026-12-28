"""Aru's fur, river-market apron and brushed canvas cap in Unity metres."""
from math import atan2, cos, exp, pi, sin, sqrt, tau
from pathlib import Path
from runpy import run_path

import bpy
from mathutils import Matrix, Vector

shared = run_path(str(Path(__file__).with_name("model_harbor.py")))
Part, unity, srgb = (shared[name] for name in ("Part", "unity", "srgb"))
FUR, CAP, UNDERFUR, APRON = 1, 2, 3, 4
TEAL, LINING, BINDING, THREAD = "3c857e", "326d65", "6fa89a", "d2c18a"
TORSO = ((0,.11,0,.132,.147), (0,.19,0,.237,.210), (0,.32,.008,.317,.248),
         (0,.48,.003,.328,.266), (0,.62,-.009,.303,.245),
         (0,.741,-.008,.247,.192), (0,.844,0,.161,.143))


def tint(left, right, amount):
    a, b = srgb(left), srgb(right)
    return tuple(x + (y - x) * min(1, max(0, amount)) for x, y in zip(a, b))


class OtterPart(Part):
    def __init__(self, name, pivot=(0, 0, 0)):
        super().__init__(name, pivot)
        self.paint = (0, None, None)
        self.surface = []

    def face(self, ids, col, soft=False):
        super().face(ids, col, soft)
        self.surface.append(self.paint)

    def write_surface_roles(self, mesh):
        if [len(face.vertices) for face in mesh.polygons] != [len(face) for face in self.faces]:
            raise ValueError("Aru's surface tags must match the existing mesh topology")
        role_uv = mesh.uv_layers["SurfaceFamily"].data
        for face, (role, _, _) in zip(mesh.polygons, self.surface):
            for index in face.loop_indices:
                role_uv[index].uv = (role, 0)

    def mesh(self, scene, parent, material):
        obj = super().mesh(scene, parent, material)
        mesh = obj.data
        mesh.uv_layers.new(name="Coat and Cloth")
        mesh.uv_layers.new(name="SurfaceFamily", do_init=False)
        mesh.uv_layers.active_index = 0
        self.write_surface_roles(mesh)
        uv = mesh.uv_layers[0].data
        pigment = mesh.color_attributes["Pigment"].data
        for face, (role, uv_at, shade) in zip(mesh.polygons, self.surface):
            if not role:
                continue
            points = [mesh.vertices[mesh.loops[i].vertex_index].co for i in face.loop_indices]
            brush = [uv_at(p.x, p.z, -p.y) for p in points]
            # Split the cylinder seam per face before exporting the repeated brush.
            wrap = max(u for u, _ in brush) - min(u for u, _ in brush) > .5
            for index, (u, v), point in zip(face.loop_indices, brush, points):
                uv[index].uv = ((u+int(wrap and u < .5))*2, v)
                if shade:
                    pigment[index].color_srgb = shade(point.x, point.z, -point.y)
        return obj


def cylinder(x, y, z):
    return atan2(z, x)/tau + .5, y*1.9


def flat_face(x, y, z):
    return x*.86+.5, y*2.45


def along_tail(x, y, z):
    return x*1.7+.5, z*2.2


def band(part, rows, sections, point, palette):
    """Lay a cloth pattern across a curved form. U follows the width of the cloth."""
    previous = None
    for row in range(rows+1):
        start = len(part.verts)
        part.verts.extend(unity(point(i/sections, row/rows)) for i in range(sections+1))
        if previous is not None:
            for i in range(sections):
                color = palette[i % len(palette)]
                part.face((previous+i, previous+i+1, start+i+1, start+i), color, True)
        previous = start


def seams(part, path, color, dashed=False):
    for i, (a, b) in enumerate(zip(path, path[1:])):
        if dashed and i % 2:
            continue
        part.beam(a, b, .0029 if dashed else .008, color, n=5)


def apron_point(u, v, ease=.031):
    # Wrap the apron around the belly. The flare widens towards the hem.
    theta = (2*u-1)*(1.09-.48*v)
    y = .193+.455*v + .021*(2*u-1)**2
    rx = .322 + .012*sin(pi*v)
    z = .265*sqrt(max(.23, 1-((y-.46)/.41)**2))
    return rx*sin(theta), y, (z+ease)*cos(theta)+.016


def coat_depth(x, y, side):
    # Match the torso's cross-sections so the straps stay against the coat.
    for a,b in zip(TORSO,TORSO[1:]):
        if a[1] <= y <= b[1]:
            t=(y-a[1])/(b[1]-a[1])
            center=a[2]+(b[2]-a[2])*t
            rx=a[3]+(b[3]-a[3])*t
            rz=a[4]+(b[4]-a[4])*t
            return center+side*(rz*sqrt(max(.045,1-(x/rx)**2))+.010)
    return 0.0


def apron(part):
    part.paint = (APRON, flat_face, None)
    band(part, 10, 20, apron_point, (TEAL, TEAL, "3f8980", "3d867f"))

    def pocket(u, v):
        u=.28+.39*u
        return apron_point(u, .22+.39*v + .083*(2*(u-.28)/.39-1)**2*(1-v), .041+.004*sin(pi*v))

    band(part, 4, 11, pocket, ("58998c", "56968a", "58998c"))
    for edge in (lambda u:apron_point(u,0), lambda u:apron_point(u,1),
                 lambda v:apron_point(0,v), lambda v:apron_point(1,v)):
        seams(part, [edge(i/14) for i in range(15)], BINDING)
    p = lambda u: pocket(u, .94)
    seams(part, [p(i/14) for i in range(15)], LINING)
    for edge in (lambda u: pocket(u,.10), lambda v: pocket(.07,v), lambda v: pocket(.93,v)):
        seams(part, [edge(i/15) for i in range(16)], THREAD, dashed=True)

    # Two shoulder straps turn around the body. The waist ties meet under the tail.
    for s in (-1,1):
        anchors = ((.145,.628,1),(.172,.704,1),(.164,.774,1),(.146,.825,1),
                   (.126,.851,0),(.122,.831,-1),(.120,.771,-1),
                   (.130,.668,-1),(.141,.525,-1),(.164,.407,-1))
        def straps(u,v):
            section=v*(len(anchors)-1)
            start=min(len(anchors)-2,int(section))
            t=section-start
            vertices=[]
            for i in (start,start+1):
                shoulder,y,side=anchors[i]
                x=s*shoulder+(u-.5)*.042
                z=.257+(.145-abs(x))*.38 if i==0 else coat_depth(x,y,side)
                vertices.append(Vector((x,y,z)))
            return vertices[0].lerp(vertices[1],t)
        band(part, len(anchors)-1, 2, straps, (TEAL, BINDING))
        # The reverse face is needed when looking down onto the over-shoulder fold.
        band(part, len(anchors)-1, 2, lambda u,v: straps(1-u,v), (TEAL, BINDING))
        part.paint = (0, None, None)
        part.ell((s*.158,.655,.265),(.026,.028,.011),"ceab66",12,5)
        part.paint = (APRON, flat_face, None)
        waist = [(s*.339*sin(a),.40+.006*cos(a),.285*cos(a)) for a in
                 (1.0, 1.44, 1.83, 2.22, 2.69, pi)]
        seams(part,waist,LINING)
        part.ell((s*.050,.402,-.275),(.071,.028,.037),TEAL,12,6)
        part.beam((s*.022,.398,-.281),(s*.071,.321,-.321),.021,BINDING,.015,n=7)
    part.ell((0,.401,-.288),(.042,.035,.034),BINDING,12,5)


def tail(part):
    part.paint = (FUR, along_tail, lambda x,y,z: tint("865b3f","c58e62", .24+1.3*y+.17*(z+.7)))
    previous = None
    sections = 18
    for z,x,y,rx,ry in ((-.144,0,.248,.110,.086),(-.264,.013,.225,.156,.106),
                        (-.40,.046,.198,.165,.099),(-.54,.091,.180,.138,.074),
                        (-.674,.143,.178,.095,.049),(-.735,.179,.187,.055,.030),
                        (-.765,.196,.193,.013,.012)):
        first = len(part.verts)
        part.verts.extend(unity((x+rx*cos(k*tau/sections), y+ry*sin(k*tau/sections), z)) for k in range(sections))
        if previous is not None:
            for k in range(sections):
                next_k=(k+1)%sections
                part.face((previous+k, first+k, first+next_k, previous+next_k),"9d6f4c",True)
        previous=first
    part.face(reversed(range(first,first+sections)),"946145")


def arm_mesh(part, side):
    ring=[(cos(i*tau/16),sin(i*tau/16)) for i in range(16)]
    part.profile(ring,[(side*.300,.291,.117,.025,.034),(side*.308,.319,.119,.062,.065),
                       (side*.308,.377,.105,.079,.079),(side*.300,.459,.076,.083,.090),
                       (side*.277,.538,.048,.086,.096),(side*.245,.593,.026,.078,.080),
                       (side*.222,.638,.015,.032,.038)],"a87954",True)


def add_receiving_arm(scene, parent, pigment):
    """Keep the coat continuous at the elbow with a two-joint skin."""
    part=OtterPart("OtterReceivingArm")
    part.paint=(FUR,flat_face,lambda x,y,z: tint("825e44","c38e62",.41+y*.57+z*.34))
    arm_mesh(part,1)
    mesh=part.mesh(scene,parent,pigment)
    mesh.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
    mesh.data.flip_normals()
    mesh.data.update()

    armature=bpy.data.armatures.new("Aru receiving arm")
    rig=bpy.data.objects.new("AruArmRig",armature)
    scene.collection.objects.link(rig)
    rig.parent=parent
    rig.show_in_front=True
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    start=None
    points=((.226,.641,.012),(.299,.459,.076),(.306,.304,.118),(.306,.278,.127))
    names=("AruShoulder", "AruElbow", "AruPaw")
    for name,a,b in zip(names,points,points[1:]):
        bone=armature.edit_bones.new(name)
        bone.head=unity((-a[0],a[1],a[2]))
        bone.tail=unity((-b[0],b[1],b[2]))
        if start:
            bone.parent=start
            bone.use_connect=True
        start=bone
    bpy.ops.object.mode_set(mode="OBJECT")
    upper,lower,paw=(mesh.vertex_groups.new(name=name) for name in names)
    for vertex in mesh.data.vertices:
        height=vertex.co.z
        bend=min(1,max(0,(height-.407)/.103))
        bend=bend*bend*(3-2*bend)
        # Weight the tip bone as well, so FBX optimization keeps the contact point.
        tip=1.0 if height<.30 else 0.0
        for joint,weight in ((upper,bend),(lower,1-bend-tip),(paw,tip)):
            if weight>0:
                joint.add([vertex.index],weight,"REPLACE")
    modifier=mesh.modifiers.new("Receiving paw skin","ARMATURE")
    modifier.object=rig
    return rig,mesh


def body():
    part=OtterPart("OtterBody")
    def coat(x,y,z):
        cream = exp(-(x/.185)**4)*min(1,max(0,(z-.11)*10))*min(1,max(0,(y-.49)*6.5))
        return tint("a57551","ecd1a8",.13+.68*cream+.18*y)
    part.paint=(FUR,cylinder,coat)
    points=[(cos(i*tau/24),sin(i*tau/24)) for i in range(24)]
    part.profile(points,TORSO,"a87953",True)
    tail(part)
    for s in (-1,1):
        part.paint=(FUR,flat_face,lambda x,y,z: tint("825e44","c38e62",.41+y*.57+z*.34))
        if s < 0:
            arm_mesh(part,s)
        part.ell((s*.164,.089,.083),(.125,.077,.175),"886547",14,7)
        part.paint=(0,None,None)
        for toe in (-.035,.019):
            part.beam((s*.164+toe,.101,.255),(s*.164+toe,.079,.257),.0046,"77503a",n=5)
    apron(part)
    return part


def cap():
    part = OtterPart("OtterDryCap", (0, .945, 0))

    def clay_canvas(x,y,z):
        brim=min(1,max(0,(.268-y)*47))
        return tint("9e523d","e29771",.22+1.75*y+.13*sin(x*11)-.24*brim)
    part.paint=(CAP,cylinder,clay_canvas)
    points=[(cos(i*tau/24),sin(i*tau/24)) for i in range(24)]
    part.profile(points,[(-.025,.249,-.010,.203,.171),(-.033,.249,.006,.244,.200),
                         (-.034,.263,.004,.249,.198),(-.038,.283,-.014,.174,.161),
                         (-.044,.309,-.043,.164,.145),(-.055,.348,-.046,.133,.117),
                         (-.064,.372,-.053,.079,.072),(-.068,.378,-.057,.024,.026)],"c77857",True)
    part.paint=(CAP,flat_face,None)
    for angle in (.36,1.93,3.50,5.08):
        path=[(x+rx*cos(angle),y+.002,z+rz*sin(angle)) for x,y,z,rx,rz in
              ((-.038,.285,-.014,.174,.161),(-.044,.312,-.043,.164,.145),
               (-.055,.350,-.046,.133,.117),(-.064,.374,-.053,.079,.072),
               (-.068,.380,-.057,.024,.026))]
        seams(part,path,"a0503c",dashed=True)
    part.ell((-.068,.382,-.057),(.025,.009,.021),"e3a675",12,5)
    return part


def head():
    part=OtterPart("OtterHead",(0,.945,0))

    def fur(x,y,z):
        cheeks = exp(-((abs(x)-.179)/.114)**2-((y+.105)/.103)**2)*max(0,z)*3.5
        return tint("946444","d49d6f",.38+.62*y+.41*cheeks+.23*z)

    part.paint=(FUR,cylinder,fur)
    points=[(cos(i*tau/32),sin(i*tau/32)) for i in range(32)]
    part.profile(points,[(0,-.302,.008,.036,.047),(0,-.275,.024,.152,.141),
                         (0,-.214,.025,.253,.184),(0,-.140,.021,.324,.222),
                         (0,-.061,.012,.369,.266),(0,.031,0,.366,.286),
                         (0,.120,-.013,.342,.260),(0,.200,-.016,.284,.218),
                         (0,.260,-.022,.189,.170),(0,.298,-.030,.097,.091),
                         (0,.308,-.035,.028,.030)],"ad8058",True)
    for s in (-1,1):
        part.paint=(FUR,flat_face,fur)
        # Nest the darker inner cup behind a rounded, light forward ear rim.
        part.ell((s*.306,.188,-.011),(.108,.105,.068),"a5714e",16,8)
        part.paint=(UNDERFUR,flat_face,None)
        part.ell((s*.321,.199,.043),(.068,.069,.021),"dda876",14,6)
        part.ell((s*.315,.185,.056),(.049,.046,.011),"bb8362",13,6)
        part.ell((s*.085,-.076,.263),(.116,.071,.069),"ebccaa",18,9)
        part.paint=(0,None,None)
        part.ell((s*.140,.027,.267),(.035,.043,.020),"3c302b",14,7)
        part.ell((s*.140-.009,.043,.284),(.010,.010,.005),"fff3d2",10,5)
        part.beam((s*.116,.098,.239),(s*.158,.103,.234),.009,"84563e",.006,n=6)
        for i,(x,y) in enumerate(((.138,-.060),(.152,-.085),(.119,-.100))):
            part.ell((s*x,y,.315-i*.002),(.006,.005,.004),"ba8b69",8,4)
        for i in range(2):
            a=Vector((s*.163,-.075-i*.025,.298))
            b=Vector((s*.258,-.058-i*.033,.282))
            c=Vector((s*(.336+.020*i),-.071-i*.043,.242))
            part.beam(a,b,.0047,"78614e",.0035,n=5)
            part.beam(b,c,.0035,"78614e",.0018,n=5)
    part.ell((0,-.029,.331),(.052,.029,.030),"593c32",16,8)
    part.ell((-.013,-.017,.356),(.019,.006,.004),"a47a62",9,4)
    part.beam((0,-.054,.348),(0,-.093,.336),.0059,"80563e",.0046,n=6)
    return part


def make_aru():
    return [body(), head(), cap()]
