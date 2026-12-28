"""Author the ground-anchored laurel and wildflower border for the farm camera."""
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
from runpy import run_path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[1]
shared = run_path(str(ROOT/"Tools/model_harbor.py"))
Part, unity = shared["Part"], shared["unity"]
UP = Vector((0,1,0))


class Plant(Part):
    def __init__(self, name):
        super().__init__(name)
        self.wind = []

    def vert(self, point, phase, bend):
        self.verts.append(Vector(unity(point)))
        self.wind.append((phase,bend))
        return len(self.verts)-1

    def outward(self, ids, color, normal, smooth=False):
        a,b,c = (self.verts[k] for k in ids[:3])
        if (b-a).cross(c-a).dot(Vector(unity(normal))) < 0:
            ids = tuple(reversed(ids))
        self.face(ids,color,smooth)

    def mesh(self, scene, parent, material):
        obj = super().mesh(scene,parent,material)
        uv = obj.data.uv_layers.new(name="PlantBend").data
        for corner in obj.data.loops:
            uv[corner.index].uv = self.wind[corner.vertex_index]
        return obj


def shoot(plant, path, phase, color, sides=5):
    """Tapered stem through (point, radius, weight) stations."""
    rings=[]
    for k,(center,radius,weight) in enumerate(path):
        along=(path[min(k+1,len(path)-1)][0]-path[max(0,k-1)][0]).normalized()
        tangent=along.cross(Vector((1,0,0))).normalized()
        side=along.cross(tangent).normalized()
        ring=[]
        for j in range(sides):
            a=tau*j/sides
            ring.append(plant.vert(center+radius*(cos(a)*tangent+sin(a)*side),phase,weight))
        rings.append(ring)
    plant.outward(rings[0],color,path[0][0]-path[1][0])
    for k,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(sides):
            j=(i+1)%sides
            normal=Vector(unity(path[k][0]))
            radial=plant.verts[a[i]]+plant.verts[a[j]]-2*normal
            plant.outward((a[i],a[j],b[j],b[i]),color,(radial.x,radial.z,-radial.y),True)
    plant.outward(rings[-1],color,path[-1][0]-path[-2][0])


def folded_blade(plant, base, direction, width, roll, palette, phase, fixed, free):
    """A closed pointed leaf with a rising midrib and a small curl at its edge."""
    length=direction.length
    axis=direction.normalized()
    side=Quaternion(axis,roll)@Vector((axis.z,0,-axis.x)).normalized()
    normal=axis.cross(side).normalized()
    points=((0,0,0),(.31,.84,.03),(.65,1,-.04),(1,0,-.09),
            (.68,-.86,-.06),(.29,-.70,.01),(.48,0,.13),(.49,0,-.09))
    ids=[]
    for t,s,h in points:
        point=base+t*direction+width*s*side+h*length*normal
        ids.append(plant.vert(point,phase,fixed+(free-fixed)*t))
    left,right,shadow=palette
    for j in range(6):
        k=(j+1)%6
        plant.outward((ids[j],ids[k],ids[6]),left if j<3 else right,normal)
        plant.outward((ids[j],ids[k],ids[7]),shadow,-normal)


def shrub():
    plant=Plant("LowShrub")
    rng=Random(76254)
    palettes=(("81a163","74955c","628258"),("91ac6b","7c995d","658654"),
              ("85a771","739664","587d5d"),("a0b778","88a266","6a8a5b"))
    # Three heights of outward-growing spray leave gaps through which the lower
    # forks remain visible. Tip leaves overlap across sprays instead of sharing a hull.
    for layer,(count,reach,height) in enumerate(((8,.50,.42),(6,.32,.60),(3,.105,.70))):
        for j in range(count):
            angle=tau*(j+.29*layer)/count+rng.uniform(-.095,.095)
            radial=Vector((cos(angle),0,.80*sin(angle)))
            tangent=Vector((-sin(angle),0,cos(angle)))
            foot=radial*(.11+layer*.018)
            foot.y=-.010
            turn=reach*rng.uniform(.93,1.05)
            tip=radial*turn+tangent*rng.uniform(-.041,.041)+UP*(height+rng.uniform(-.028,.026))
            mid=foot.lerp(tip,.56)+UP*.057
            phase=(.19+.618034*(j+layer*8))%1
            shoot(plant,[(foot,.027,0),(foot.lerp(mid,.44),.021,0),
                  (mid,.014,.18),(tip,.005,.76)],phase,("7a634a","82694c","7a694d")[layer])
            for k,t in enumerate((.18,.40,.61,.82)):
                if t<=.56:
                    base=foot.lerp(mid,t/.56)
                    fixed=.18*max(0,(t-.2464)/.3136)
                else:
                    base=mid.lerp(tip,(t-.56)/.44)
                    fixed=.18+.58*(t-.56)/.44
                for side in (-1,1):
                    backleaf=radial*(.58+.14*t)+tangent*side*(.62-.13*t)+UP*(.05+.44*t)
                    blade=backleaf.normalized()*rng.uniform(.20,.32)*(1-.16*layer)
                    palette=palettes[(j+k+layer+(side>0))%len(palettes)]
                    folded_blade(plant,base,blade,rng.uniform(.063,.093)*(1-.08*layer),
                                 rng.uniform(-.52,.50),palette,phase,fixed,.69+.24*t)
            spear=(radial*.63+tangent*rng.uniform(-.16,.16)+UP*(.36+.12*layer)).normalized()
            folded_blade(plant,tip,spear*(.19 if layer<2 else .15),.058,.12,
                         palettes[(j+2)%len(palettes)],phase,.76,.97)
    return plant


def petal(plant, base, axis, across, up, length, width, palette, phase, pink):
    outline=((0,0,0),(.32,.60,.02),(.73,1,.10),(.96,.68,.21),
             (.96 if pink else 1.03,0,.23),(.94,-.67,.19),(.68,-.95,.07),(.28,-.58,.01))
    ids=[]
    for t,s,z in (*outline,(.54,0,-.02),(.54,0,-.09)):
        ids.append(plant.vert(base+axis*(length*t)+across*(width*s)+up*(length*z),
                              phase,.76+.19*t))
    for i in range(8):
        j=(i+1)%8
        tint=palette[0] if i in (0,7) else palette[1] if i<4 else palette[2]
        plant.outward((ids[i],ids[j],ids[8]),tint,up)
        plant.outward((ids[i],ids[j],ids[9]),palette[3],-up)


def disk_center(plant, center, x, z, up, phase):
    rings=[]
    for radius,lift in ((.031,-.005),(.030,.007),(.020,.014)):
        rings.append([plant.vert(center+radius*(x*cos(tau*k/10)+z*sin(tau*k/10))+lift*up,
                                 phase,.76) for k in range(10)])
    top=plant.vert(center+.016*up,phase,.76)
    for j in range(10):
        k=(j+1)%10
        for i,col in enumerate(("bf884d","efb95c")):
            plant.outward((rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]),col,
                          up+x*cos(tau*(j+.5)/10)+z*sin(tau*(j+.5)/10))
        plant.outward((rings[2][j],rings[2][k],top),"ffda7a" if j%3 else "eec365",up)


def flowers():
    plant=Plant("FlowerBorder")
    rng=Random(27903)
    leaves=(("86a766","76985a","628557"),("769b60","628c58","527c54"))
    for j in range(8):
        x,z=sin(j*5.3)*.50,cos(2.79*j)*.31
        h=.18+(j%3)*.039
        root=Vector((x,0,z))
        tilt=tau*(j*.382+.18)
        outward=Vector((cos(tilt),0,sin(tilt)))
        end=root+Vector((.008,h+.009,0))
        bend=root.lerp(end,.66)+outward*.016
        phase=(.11+j*.618034)%1
        shoot(plant,[(root,.0095,0),(root.lerp(bend,.42),.008,0),(bend,.0065,.23),(end,.005,.76)],
              phase,"6e9256")
        for k,t in enumerate((.22,.41,.58)):
            start=root.lerp(bend,t/.66)
            angle=tilt+k*2.45
            axis=Vector((cos(angle),.34+k*.13,sin(angle))).normalized()
            fixed=.23*max(0,(t-.2772)/.3828)
            folded_blade(plant,start,axis*(.102+.015*(j%2)),.026+(k%2)*.007,
                         rng.uniform(-.38,.38),leaves[(j+k)%2],phase,fixed,.64+.08*t)
        pink=j%3==0
        up=(UP+outward*(.15+.09*(j%3))).normalized()
        side=up.cross(Vector((0,0,1))).normalized()
        forward=side.cross(up).normalized()
        petals=6 if pink else 7
        palette=("cc8b78","e5a299","db9287","c6857c") if pink else (
                 "e5bd8c","fff0d2","f3dcb8","d7c2a4")
        for k in range(petals):
            angle=tau*k/petals+tilt
            ray=side*cos(angle)+forward*sin(angle)
            across=-side*sin(angle)+forward*cos(angle)
            petal(plant,end+.015*ray,ray,across,up,rng.uniform(.077,.088),
                  .032 if pink else .027,palette,phase,pink)
        disk_center(plant,end+up*.007,side,forward,up,phase)
    return plant


def make_plant(is_flowers):
    plant=flowers() if is_flowers else shrub()
    # The original border is repeatedly placed at fixed intervals in the farm.
    # Match its footprint on either side of the soil origin in Blender axes
    # (Unity X, -Z, Y) before the exporter's reflection. The root stays at zero.
    bounds=((-0.5509,.5897),(-.4063,.3873),(-.0011,.300)) if is_flowers else (
            (-.6983,.7587),(-.5450,.5794),(-.020,.820))
    for axis,(low,high) in enumerate(bounds):
        negative=low/min(v[axis] for v in plant.verts)
        positive=high/max(v[axis] for v in plant.verts)
        for vertex in plant.verts:
            vertex[axis]*=negative if vertex[axis]<0 else positive
    return plant


def build(output=ROOT):
    output=Path(output)
    assets=output/"Assets/_Game/Resources/HarborArt"
    source=output/"ArtSource/BorderPlants.blend"
    assets.mkdir(parents=True,exist_ok=True)
    source.parent.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    scene.name="Sprout Harbor Border Plants"
    mat=bpy.data.materials.new("Harbor Pigments")
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    paint=nodes.new("ShaderNodeVertexColor");paint.layer_name="Pigment"
    shader=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    mat.node_tree.links.new(paint.outputs["Color"],shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value=.86
    groups={}
    for key,location in (("Shrub",-.67),("Flowers",.75)):
        root=bpy.data.objects.new("SH_"+key,None)
        scene.collection.objects.link(root)
        body=make_plant(key=="Flowers").mesh(scene,root,mat)
        root.location.x=location
        groups[key]=(root,body)
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            view=area.spaces.active
            view.shading.color_type="VERTEX"
            view.region_3d.view_location=(0,0,.31)
            view.region_3d.view_rotation=Vector((-.4,-1.0,-.66)).to_track_quat('-Z','Y')
            view.region_3d.view_distance=3.1
            view.region_3d.view_perspective="ORTHO"
    bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True,copy=True)
    for key,(root,body) in groups.items():
        root.location=(0,0,0)
        body.data.transform(Matrix.Diagonal((-1.,1.,1.,1.)))
        body.data.flip_normals()
        body.data.update()
        for obj in scene.objects:obj.select_set(obj in (root,body))
        bpy.context.view_layer.objects.active=root
        bpy.context.view_layer.update()
        bpy.ops.export_scene.fbx(filepath=str(assets/(key+".fbx")),use_selection=True,
            object_types={"MESH","EMPTY"},axis_forward="-Z",axis_up="Y",apply_scale_options="FBX_SCALE_ALL",
            colors_type="SRGB",prioritize_active_color=True,bake_anim=False,add_leaf_bones=False)
        body.data.calc_loop_triangles()
        print(key,len(body.data.loop_triangles),"triangles")


if __name__=="__main__":
    import argparse
    import sys
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build(args.output)
