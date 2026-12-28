"""Model strawberries. Pass -- --sprout or -- --young to export one stage and its source."""
from math import cos, pi, sin
from pathlib import Path
import runpy
import sys

import bpy
from mathutils import Matrix, Vector


STAGES=("StrawberrySprout","StrawberryFlower","StrawberryYoung","StrawberryRipe")
FRUIT_STAGES={
    "StrawberryYoung":(.72,("8da453","a9bf63","c3d578","b6cb6c","d0dd85","97ab54"),"e1dea3"),
    "StrawberryRipe":(1.,("bb454f","d4474e","ee5554","e95050","ef6059","db4d48"),"ffd08b"),
}


def leaf(part, xyz, origin, angle, length, width, rise, tint):
    x,y,z = origin
    dx,dz = cos(angle), sin(angle)
    rows = []
    # Eight notches read as a strawberry leaf at farm-camera scale.
    outline = (.035,.48,.43,.88,.72,1,.81,.94,.72,.76,.51,.48,.22,.025)
    for i,spread in enumerate(outline):
        t=i/(len(outline)-1)
        center=(x+dx*t*length, y+rise*t+.027*sin(pi*t), z+dz*t*length)
        start=len(part.verts)
        for side in (-1,0,1):
            lateral=side*width*spread
            ridge=(1-abs(side))*.013*sin(pi*t)
            part.verts.append(xyz((center[0]-dz*lateral,center[1]+ridge,center[2]+dx*lateral)))
        rows.append(start)
    for a,b in zip(rows,rows[1:]):
        for j in range(2):
            part.face((a+j,a+j+1,b+j+1,b+j),tint[j])


def crown(part, xyz):
    # Three joined leaflets share a raised petiole. All adult stages reuse this crown.
    groups = ((.62,1), (2.10,.94), (3.52,1.04), (5.16,.92), (4.12,.61))
    for i,(a,k) in enumerate(groups):
        origin=(.075*k*cos(a),(.16+.015*(i%2))*k,.075*k*sin(a))
        part.beam((0,.006,0),origin,.012*k,"648750",.009*k,6)
        palette=(("518555","6b9d5b"),("648d4f","88a65b"),("507e55","6e985a"))[i%3]
        for offset,reach in ((-.65,.145),(0,.204),(.65,.145)):
            leaf(part,xyz,origin,a+offset,reach*k,.046*k,.026*k,palette)


def young_leaf(plant, joint, angle, length, width, curl, phase, colors):
    axis = Vector((cos(angle),0,sin(angle)))
    side = Vector((-sin(angle),0,cos(angle)))
    up = Vector((0,1,0))
    # Sharper teeth at the outer third, a softer base and a rolled-off tip.
    outline = (.04,.36,.61,.56,.86,.74,1,.80,.91,.60,.46,.21,.025)
    across = (-1.0,-.10,.10,1.0)
    top,bottom = [],[]
    for row,spread in enumerate(outline):
        t = row/(len(outline)-1)
        lift = (.047*sin(pi*t)-curl*t*t)+.056*t
        center = joint + axis*(t*length) + up*lift
        upper,lower = [],[]
        for point in across:
            edge = point*width*spread*(1+.10*sin(t*9+angle)*point)
            ridge = .019*spread*(1-abs(point)) - .014*point*point*t
            at = center + side*edge + up*ridge
            bend = .23+.31*t
            upper.append(plant.vert(at,phase,bend))
            lower.append(plant.vert(at-up*.0032,phase,bend))
        top.append(upper)
        bottom.append(lower)

    for j in range(len(top)-1):
        for k in range(len(across)-1):
            color = colors[2] if k == 1 else colors[k//2]
            plant.outward((top[j][k],top[j+1][k],top[j+1][k+1],top[j][k+1]),color,up,True)
            plant.outward((bottom[j][k],bottom[j+1][k],bottom[j+1][k+1],bottom[j][k+1]),colors[0],-up,True)
        for k,sign in ((0,-1),(-1,1)):
            plant.outward((top[j][k],top[j+1][k],bottom[j+1][k],bottom[j][k]),colors[0],side*sign)
    for index,outward in ((0,-axis),(-1,axis)):
        for k in range(len(across)-1):
            plant.outward((top[index][k],bottom[index][k],bottom[index][k+1],top[index][k+1]),colors[0],outward)


def seedling():
    border = runpy.run_path(str(Path(__file__).with_name("model_border_plants.py")))
    part = border["Plant"]("StrawberrySprout")
    root=Vector((0,.002,0))
    fronds=(
        (.47,.087,.175,1.0,("629d57","89b76a","9dc56d")),
        (2.66,.072,.190,.89,("578c53","7aab62","96bf70")),
        (4.56,.040,.218,.62,("779e56","a3c475","b6d081")),
    )
    for i,(angle,reach,height,size,palette) in enumerate(fronds):
        heading=Vector((cos(angle),0,sin(angle)))
        joint=heading*reach+Vector((0,height,0))
        knee=heading*(reach*.42)+Vector((0,height*.52,0))
        phase=.12+i*.29
        border["shoot"](part,((root,.012,0),(knee,.010,.11),(joint,.007,.23)),phase,"9ab770",7)
        leaflets = ((0,.192,.059),) if i==2 else ((-.86,.146,.051),(0,.218,.064),(.86,.142,.049))
        for turn,length,width in leaflets:
            young_leaf(part,joint,angle+turn,length*size,width*size,.047 if turn else .038,phase,palette)
    return part

def flower(part, xyz, spot, radius):
    x,y,z=spot
    for i in range(5):
        a=2*pi*i/5+.22
        u,v=cos(a),sin(a)
        start=len(part.verts)
        center=(x+u*radius*.51, y+.009, z+v*radius*.51)
        part.verts.append(xyz(center))
        # Rounded petals with lifted tips around a warm central disk.
        for j in range(8):
            b=j*2*pi/8
            r=radius*(.51+.49*cos(b))
            t=radius*.30*sin(b)
            part.verts.append(xyz((x+u*r-v*t,y+.016*(r/radius)**2,z+v*r+u*t)))
        for j in range(8):
            part.face((start,start+1+(j+1)%8,start+1+j),"ffefce" if j<4 else "fff8e7")
    part.ell((x,y+.013,z),(radius*.29,.012,radius*.29),"e7af48",10,3)


def berry(part, xyz, at, size, pigments, flecks):
    x,y,z=at
    # The narrow tip and broad shoulders keep fruit distinct from round orchard oranges.
    profile=((-1,.05),(-.83,.36),(-.44,.77),(.08,1),(.52,.94),(.77,.68),(.85,.24))
    rings=[]
    for h,r in profile:
        first=len(part.verts)
        for j in range(12):
            a=2*pi*j/12
            part.verts.append(xyz((x+size*r*cos(a),y+size*h,z+size*r*sin(a))))
        rings.append(first)
    for i,(lower,upper) in enumerate(zip(rings,rings[1:])):
        for j in range(12):
            nxt=(j+1)%12
            part.face((lower+j,upper+j,upper+nxt,lower+nxt),pigments[i],True)
    part.face(tuple(rings[0]+j for j in range(12)),pigments[0])
    part.face(tuple(rings[-1]+j for j in reversed(range(12))),pigments[-1])
    # The small achene faces share the fruit mesh and its vertex-color material.
    for h,rad,offset in ((-.42,.80,0),(.02,.998,.50),(.44,.968,0)):
        for j in range(8):
            a=2*pi*(j+offset)/8
            u,v=cos(a),sin(a)
            center=(x+rad*size*u,y+h*size,z+rad*size*v)
            start=len(part.verts)
            for tangential,height in ((0,-.11),(-.055,0),(0,.10),(.055,0)):
                part.verts.append(xyz((center[0]-v*tangential*size,center[1]+height*size,
                                       center[2]+u*tangential*size)))
            part.face(tuple(start+k for k in (0,1,2,3)),flecks)
    for i in range(5):
        a=i*2*pi/5+.3
        leaf(part,xyz,(x,y+size*.87,z),a,size*.82,size*.17,-size*.29,("608449","87a050"))


def plant(shared, name):
    if name=="StrawberrySprout":
        return seedling()
    part=shared["Part"](name)
    xyz=shared["unity"]
    crown(part,xyz)
    fruit=FRUIT_STAGES.get(name)
    for i,(a,reach,height,size) in enumerate(((.02,.238,.322,.111),(2.52,.242,.163,.077),(4.47,.226,.172,.086))):
        x,z=reach*cos(a),reach*sin(a)
        elbow=(x*.58,height+.043,z*.58)
        tip=(x,height,z)
        part.beam((0,.025,0),elbow,.010,"648750",.008,6)
        part.beam(elbow,tip,.008,"748c53",.006,6)
        if i==0 and fruit:
            scale,pigments,flecks=fruit
            radius=size*scale
            berry(part,xyz,(x,height-radius*.85,z),radius,pigments,flecks)
        else:
            flower(part,xyz,tip,size*.91)
    return part


def build(project=None, output=None, stages=STAGES, source=None):
    project=Path(project) if project else Path(__file__).resolve().parents[1]
    target=Path(output) if output else project/"Assets/_Game/Resources/HarborArt"
    shared=runpy.run_path(str(project/"Tools/model_harbor.py"))
    scene=bpy.data.scenes.new("Strawberry Workshop")
    original=bpy.context.window.scene
    mat=bpy.data.materials.new("Strawberry Pigments")
    try:
        bpy.context.window.scene=scene
        mat.use_nodes=True
        shader=next(node for node in mat.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
        color=mat.node_tree.nodes.new("ShaderNodeVertexColor")
        color.layer_name="Pigment"
        mat.node_tree.links.new(color.outputs["Color"],shader.inputs["Base Color"])
        for name in stages:
            part=plant(shared,name)
            obj=part.mesh(scene,None,mat)
            obj.data.transform(Matrix.Diagonal((-1.0,1.0,1.0,1.0)))
            obj.data.flip_normals()
            obj.data.update()
            for item in scene.objects:
                item.select_set(item==obj)
            bpy.context.view_layer.objects.active=obj
            bpy.context.view_layer.update()
            bpy.ops.export_scene.fbx(filepath=str(target/(name+".fbx")),use_selection=True,
                object_types={"MESH"},axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",
                colors_type="SRGB",prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
            print(name, sum(len(p.vertices)-2 for p in obj.data.polygons),
                  "triangles, colours",len(set(part.tints)),"bounds",tuple(round(v,3) for v in obj.dimensions))
        if source:
            path=str(Path(source))
            if bpy.app.background and not bpy.data.filepath:
                for screen in bpy.data.screens:
                    for area in screen.areas:
                        if area.type=="VIEW_3D":
                            view=area.spaces.active
                            view.region_3d.view_location=Vector((0,0,.13))
                            view.region_3d.view_distance=1.02
                            view.shading.color_type="VERTEX"
                bpy.context.preferences.filepaths.save_version=0
                bpy.ops.wm.save_as_mainfile(filepath=path,compress=True,copy=True)
            else:
                bpy.data.libraries.write(path,{scene},compress=True)
    finally:
        bpy.context.window.scene=original
        for item in list(scene.objects):
            mesh=item.data
            bpy.data.objects.remove(item,do_unlink=True)
            bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(mat)


if __name__=="__main__":
    if "--sprout" in sys.argv:
        root=Path(__file__).resolve().parents[1]
        build(stages=("StrawberrySprout",),source=root/"ArtSource/StrawberrySprout.blend")
    elif "--young" in sys.argv:
        root=Path(__file__).resolve().parents[1]
        build(stages=("StrawberryYoung",),source=root/"ArtSource/StrawberryYoung.blend")
    else:
        build()
