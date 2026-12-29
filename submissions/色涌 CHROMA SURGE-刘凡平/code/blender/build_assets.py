# -*- coding: utf-8 -*-
"""
CHROMA SURGE / 色涌 — procedural asset builder.
Run:  blender -b --python blender/build_assets.py -- <project_root> [--preview]

Generates (game coordinates: X right, Y up, Z toward Beta base):
  public/models/gloop.glb    character parts (Body, Eyes, EarL/R, HandL/R, FootL/R, Tank, TankInk)
  public/models/gear.glb     Blaster, Blob (dive form), Bomb, SpawnPad
  public/models/arena.glb    full arena + skyline decoration
  public/data/arena.json     collision / paint layout (same data used to build arena.glb)
"""
import bpy, bmesh, math, json, os, sys, random
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ROOT = argv[0] if argv else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW = '--preview' in argv
MODELS = os.path.join(ROOT, 'public', 'models')
DATA = os.path.join(ROOT, 'public', 'data')
PREV = os.path.join(ROOT, 'blender', 'previews')
for d in (MODELS, DATA, PREV):
    os.makedirs(d, exist_ok=True)

MATS = {}


# ----------------------------------------------------------------------------- utils
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, color='#ffffff', rough=0.5, metal=0.0, emit=None, es=0.0, alpha=1.0, coat=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get('Principled BSDF')

    def s(k, v):
        if b and k in b.inputs:
            try:
                b.inputs[k].default_value = v
            except Exception:
                pass
    s('Base Color', (*srgb(color), 1.0))
    s('Roughness', rough)
    s('Metallic', metal)
    s('Alpha', alpha)
    s('Coat Weight', coat)
    if emit:
        s('Emission Color', (*srgb(emit), 1.0))
        s('Emission Strength', es)
    m.diffuse_color = (*srgb(color), alpha)
    MATS[name] = m
    return m


def link(o):
    bpy.context.scene.collection.objects.link(o)


def select(o):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def apply_tf(o):
    select(o)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def apply_mods(o):
    select(o)
    for m in list(o.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=m.name)
        except Exception as e:
            print('modifier apply failed', o.name, m.name, e)


def smooth(o, on=True):
    for p in o.data.polygons:
        p.use_smooth = on


def assign(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)


def prim(kind, name, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), m=None, **kw):
    getattr(bpy.ops.mesh, 'primitive_' + kind + '_add')(location=loc, rotation=rot, **kw)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    apply_tf(o)
    if m:
        assign(o, m)
    return o


def bevel(o, w, segs=2, harden=True):
    md = o.modifiers.new('bev', 'BEVEL')
    md.width = w
    md.segments = segs
    md.limit_method = 'ANGLE'
    try:
        md.harden_normals = harden
    except Exception:
        pass
    apply_mods(o)
    smooth(o, True)
    return o


def subsurf(o, lv=2):
    md = o.modifiers.new('sub', 'SUBSURF')
    md.levels = lv
    md.render_levels = lv
    apply_mods(o)
    smooth(o, True)
    return o


def rbox(name, loc, size, m, bev=0.03, segs=2):
    o = prim('cube', name, loc=loc, scale=(size[0] / 2, size[1] / 2, size[2] / 2), m=m)
    if bev > 0:
        bevel(o, bev, segs)
    return o


def sphere(name, loc, r, m, scale=(1, 1, 1), seg=32, ring=16, rot=(0, 0, 0)):
    o = prim('uv_sphere', name, loc=loc, scale=(r * scale[0], r * scale[1], r * scale[2]), rot=rot,
             m=m, segments=seg, ring_count=ring)
    smooth(o)
    return o


def cyl(name, loc, r, depth, m, rot=(0, 0, 0), verts=32, bev=0.0, scale=(1, 1, 1)):
    o = prim('cylinder', name, loc=loc, rot=rot, m=m, vertices=verts, radius=r, depth=depth, scale=scale)
    if bev > 0:
        bevel(o, bev, 2)
    else:
        # smooth sides, flat caps
        for p in o.data.polygons:
            p.use_smooth = len(p.vertices) == 4
    return o


def torus(name, loc, R, r, m, rot=(0, 0, 0), scale=(1, 1, 1), maj=48, mn=12):
    o = prim('torus', name, loc=loc, rot=rot, m=m, major_radius=R, minor_radius=r,
             major_segments=maj, minor_segments=mn, scale=scale)
    smooth(o)
    return o


def tube(name, pts, radii, depth, m, res=12):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = depth
    cu.bevel_resolution = 5
    cu.resolution_u = res
    try:
        cu.use_fill_caps = True
    except Exception:
        pass
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = Vector(p)
        bp.handle_left_type = 'AUTO'
        bp.handle_right_type = 'AUTO'
        bp.radius = r
    o = bpy.data.objects.new(name, cu)
    link(o)
    select(o)
    bpy.ops.object.convert(target='MESH')
    o = bpy.context.active_object
    assign(o, m)
    smooth(o)
    return o


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    o.data.name = name
    return o


def set_origin(o, pivot):
    bpy.context.scene.cursor.location = Vector(pivot)
    select(o)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.context.scene.cursor.location = Vector((0, 0, 0))


def hull(name, pts, m):
    bm = bmesh.new()
    seen = []
    for p in pts:
        v = Vector(p)
        if all((v - s).length > 1e-4 for s in seen):
            seen.append(v)
            bm.verts.new(v)
    bmesh.ops.convex_hull(bm, input=bm.verts[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    link(o)
    assign(o, m)
    return o


def extrude_poly(name, pts, depth, m, bev=0.015, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0)):
    """2D outline (XY) extruded along Z, then rotated (default: stands upright in XZ)"""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -depth / 2)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]:
        v.co.z += depth
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    link(o)
    assign(o, m)
    o.rotation_euler = rot
    apply_tf(o)
    o.location = Vector(loc)
    if bev > 0:
        bevel(o, bev, 2)
    return o


def export(path):
    bpy.ops.object.select_all(action='DESELECT')
    kw = dict(filepath=path, export_format='GLB', export_apply=True, export_yup=True,
              use_selection=False, export_cameras=False, export_lights=False)
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        kw.pop('export_lights', None)
        bpy.ops.export_scene.gltf(**kw)
    print('EXPORTED', path, os.path.getsize(path))


def render_preview(path, cam_loc, target, lens=50, size=(900, 900)):
    sc = bpy.context.scene
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'BLENDER_WORKBENCH'):
        try:
            sc.render.engine = eng
            break
        except Exception:
            continue
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('W')
    sc.world = w
    try:
        w.use_nodes = True
        w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.62, 0.75, 1)
        w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
    except Exception:
        pass
    cam_d = bpy.data.cameras.new('Cam')
    cam_d.lens = lens
    cam = bpy.data.objects.new('Cam', cam_d)
    link(cam)
    cam.location = Vector(cam_loc)
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    sun_d = bpy.data.lights.new('Sun', 'SUN')
    sun_d.energy = 3.5
    sun = bpy.data.objects.new('Sun', sun_d)
    link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
    sc.render.filepath = path
    try:
        bpy.ops.render.render(write_still=True)
        print('PREVIEW', path)
    except Exception as e:
        print('preview failed', e)


# ----------------------------------------------------------------------------- shared materials
def char_mats():
    return dict(
        team=mat('M_Team', '#ff3fa4', rough=0.18, coat=1.0),
        ink=mat('M_TeamInk', '#ff3fa4', rough=0.1, emit='#ff3fa4', es=0.6),
        glass=mat('M_Glass', '#dff6ff', rough=0.05, alpha=0.35),
        white=mat('M_EyeWhite', '#fbfbff', rough=0.25),
        pupil=mat('M_Pupil', '#1a1530', rough=0.15),
        shine=mat('M_Shine', '#ffffff', rough=0.1, emit='#ffffff', es=3.0),
        mouth=mat('M_Mouth', '#5a1030', rough=0.4),
        blush=mat('M_Blush', '#ff8fb8', rough=0.6),
        glove=mat('M_Glove', '#f4f4f8', rough=0.45),
        sole=mat('M_Sole', '#f6f3ea', rough=0.6),
        shoe=mat('M_Shoe', '#262838', rough=0.5),
        strap=mat('M_Strap', '#2b2d42', rough=0.55),
        band=mat('M_Band', '#fdfdfd', rough=0.4),
        metal=mat('M_Metal', '#b8bcc8', rough=0.25, metal=1.0),
        dark=mat('M_DarkMetal', '#3a3d4c', rough=0.35, metal=0.8),
        accent=mat('M_TeamAccent', '#ff3fa4', rough=0.3),
        gun=mat('M_GunBody', '#eef0f5', rough=0.3),
        rubber=mat('M_Rubber', '#22232c', rough=0.8),
    )


# ----------------------------------------------------------------------------- character
BODY_C = Vector((0, 0, 0.74))
BODY_R = Vector((0.44, 0.42, 0.53))


def body_surface_y(x, z, push=0.0):
    """front surface (-Y) of the egg body at x,z (blender coords)"""
    zr = (z - BODY_C.z) / BODY_R.z
    widen = 1 + 0.12 * max(0.0, -zr)
    xr = x / (BODY_R.x * widen)
    t = max(0.0, 1 - xr * xr - zr * zr)
    return -(BODY_R.y * widen) * math.sqrt(t) - push


def build_character():
    reset()
    M = char_mats()
    # ---- body (egg / gumdrop) ----
    body = sphere('BodyCore', BODY_C, 1.0, M['team'], seg=48, ring=32)
    for v in body.data.vertices:
        zr = v.co.z
        widen = 1 + 0.12 * max(0.0, -zr)
        v.co.x *= BODY_R.x * widen
        v.co.y *= BODY_R.y * widen
        v.co.z = zr * BODY_R.z
        if v.co.z < -0.42:           # flatten bottom slightly
            v.co.z = -0.42 + (v.co.z + 0.42) * 0.35
    body.location = BODY_C
    apply_tf(body)
    subsurf(body, 1)
    parts = [body]

    # mouth & cheeks
    zy = 0.66
    parts.append(sphere('Mouth', (0, body_surface_y(0, zy, -0.005), zy), 0.055, M['mouth'], scale=(1.25, 0.35, 0.7)))
    parts.append(sphere('Tongue', (0, body_surface_y(0, zy - 0.018, -0.012), zy - 0.018), 0.03, M['blush'], scale=(1.2, 0.3, 0.6)))
    for sx in (-1, 1):
        x, z = 0.27 * sx, 0.72
        parts.append(sphere('Cheek', (x, body_surface_y(x, z, -0.012), z), 0.05, M['blush'], scale=(1.2, 0.28, 0.7),
                            rot=(0, 0, 0.7 * sx)))
    # head band
    zb = 1.02
    zr = (zb - BODY_C.z) / BODY_R.z
    f = math.sqrt(1 - zr * zr)
    band = torus('Band', (0, 0, zb), 1.0, 0.05, M['band'], scale=(BODY_R.x * f + 0.012, BODY_R.y * f + 0.012, 0.75))
    parts.append(band)
    plate = rbox('BandPlate', (0, -(BODY_R.y * f) - 0.02, zb), (0.16, 0.03, 0.08), M['accent'], bev=0.012)
    parts.append(plate)
    # belt
    zb = 0.5
    zr = (zb - BODY_C.z) / BODY_R.z
    widen = 1 + 0.12 * max(0.0, -zr)
    f = math.sqrt(1 - zr * zr) * widen
    parts.append(torus('Belt', (0, 0, zb), 1.0, 0.04, M['strap'], scale=(BODY_R.x * f + 0.01, BODY_R.y * f + 0.01, 0.8)))
    parts.append(rbox('Buckle', (0, -(BODY_R.y * f) - 0.035, zb), (0.12, 0.03, 0.08), M['metal'], bev=0.01))
    body_obj = join(parts, 'Body')
    set_origin(body_obj, (0, 0, 0))

    # ---- eyes ----
    eparts = []
    for sx in (-1, 1):
        x, z = 0.15 * sx, 0.88
        y = body_surface_y(x, z)
        eparts.append(sphere('EyeW', (x, y + 0.035, z), 0.125, M['white'], scale=(0.95, 0.42, 1.28), rot=(0, 0, -0.38 * sx)))
        eparts.append(sphere('Pupil', (x + 0.012 * sx, y - 0.006, z - 0.01), 0.072, M['pupil'], scale=(0.95, 0.38, 1.25),
                             rot=(0, 0, -0.38 * sx)))
        eparts.append(sphere('Shine', (x + 0.03 * sx - 0.012, y - 0.03, z + 0.045), 0.024, M['shine']))
        eparts.append(sphere('Shine2', (x - 0.012 * sx, y - 0.028, z - 0.04), 0.011, M['shine']))
    eyes = join(eparts, 'Eyes')
    set_origin(eyes, (0, -0.37, 0.88))

    # ---- ear tendrils ----
    for sx, nm in ((-1, 'EarL'), (1, 'EarR')):
        base = Vector((0.14 * sx, 0.04, 1.18))
        pts = [base + Vector(p) for p in ((0, 0, -0.06), (0.06 * sx, 0.04, 0.12), (0.2 * sx, 0.1, 0.22),
                                          (0.34 * sx, 0.16, 0.16), (0.4 * sx, 0.2, 0.04))]
        t = tube(nm + 'T', pts, [1.5, 1.25, 1.0, 0.8, 0.65], 0.05, M['team'])
        tip = sphere(nm + 'Tip', tuple(pts[-1] + Vector((0.015 * sx, 0.01, -0.05))), 0.085, M['team'], scale=(1, 1, 1.25))
        drip = sphere(nm + 'Drip', tuple(pts[-1] + Vector((0.02 * sx, 0.01, -0.15))), 0.035, M['team'], scale=(1, 1, 1.4))
        ear = join([t, tip, drip], nm)
        set_origin(ear, tuple(base))

    # ---- hands ----
    for sx, nm in ((-1, 'HandL'), (1, 'HandR')):
        h = sphere(nm, (0, 0, 0), 0.095, M['glove'], scale=(1, 1.1, 0.92))
        cuff = torus(nm + 'Cuff', (0, 0.07, 0), 0.07, 0.025, M['band'], rot=(math.pi / 2, 0, 0))
        thumb = sphere(nm + 'Thumb', (-0.07 * sx, -0.03, 0.03), 0.04, M['glove'])
        hh = join([h, cuff, thumb], nm)
        hh.location = (0.44 * sx, -0.1, 0.58)

    # ---- feet (sneakers) ----
    for sx, nm in ((-1, 'FootL'), (1, 'FootR')):
        x = 0.19 * sx
        p = []
        p.append(rbox(nm + 'Sole', (x, -0.04, 0.035), (0.2, 0.36, 0.07), M['sole'], bev=0.03, segs=3))
        up = sphere(nm + 'Up', (x, -0.02, 0.1), 1.0, M['shoe'], scale=(0.1, 0.165, 0.085))
        p.append(up)
        p.append(sphere(nm + 'Toe', (x, -0.13, 0.075), 1.0, M['sole'], scale=(0.085, 0.07, 0.05)))
        p.append(torus(nm + 'Stripe', (x + 0.065 * sx, -0.01, 0.1), 0.06, 0.012, M['accent'], rot=(0, math.pi / 2, 0),
                       scale=(1, 1.5, 0.6)))
        for i in range(3):
            p.append(rbox(nm + 'Lace', (x, -0.06 + i * 0.045, 0.178 - i * 0.004), (0.1, 0.02, 0.016), M['sole'], bev=0.006))
        p.append(cyl(nm + 'Collar', (x, 0.04, 0.17), 0.075, 0.05, M['sole'], bev=0.01))
        f = join(p, nm)
        set_origin(f, (x, 0.0, 0.16))

    # ---- tank (backpack) ----
    ty = 0.52
    tp = []
    tp.append(cyl('TankGlass', (0, ty, 0.74), 0.15, 0.36, M['glass'], verts=40))
    tp.append(cyl('TankCapT', (0, ty, 0.94), 0.165, 0.07, M['dark'], bev=0.015, verts=40))
    tp.append(cyl('TankCapB', (0, ty, 0.54), 0.165, 0.07, M['dark'], bev=0.015, verts=40))
    tp.append(cyl('TankNoz', (0, ty, 1.0), 0.05, 0.07, M['metal'], bev=0.01))
    tp.append(torus('TankRing', (0, ty, 1.04), 0.045, 0.014, M['accent']))
    tp.append(rbox('TankPlate', (0, ty - 0.12, 0.74), (0.2, 0.05, 0.3), M['strap'], bev=0.015))
    for z in (0.66, 0.82):
        tp.append(torus('TankBand', (0, ty, z), 0.153, 0.01, M['metal']))
    # hose from tank down & around to the right side
    tp.append(tube('Hose', [(0.06, ty + 0.1, 0.52), (0.2, ty + 0.12, 0.42), (0.38, 0.25, 0.42), (0.47, 0.0, 0.5)],
                   [1, 1, 1, 1], 0.018, M['rubber']))
    tank = join(tp, 'Tank')
    set_origin(tank, (0, 0, 0))
    ink = cyl('TankInk', (0, ty, 0.74), 0.132, 0.34, M['ink'], verts=40)
    set_origin(ink, (0, ty, 0.57))

    export(os.path.join(MODELS, 'gloop.glb'))
    if PREVIEW:
        render_preview(os.path.join(PREV, 'gloop.png'), (1.6, -2.6, 1.3), (0, 0, 0.72), lens=60)


# ----------------------------------------------------------------------------- gear
def build_gear():
    reset()
    M = char_mats()
    # ---- Blaster ("Splotcher") origin at grip, forward = -Y (three +Z)
    p = []
    p.append(rbox('GBody', (0, -0.1, 0.07), (0.085, 0.3, 0.11), M['gun'], bev=0.025, segs=3))
    p.append(rbox('GTop', (0, -0.12, 0.13), (0.06, 0.22, 0.03), M['accent'], bev=0.012))
    p.append(rbox('GGrip', (0, 0.02, -0.04), (0.055, 0.07, 0.15), M['rubber'], bev=0.018, segs=2))
    p.append(torus('GGuard', (0, -0.04, -0.01), 0.04, 0.008, M['dark'], rot=(0, math.pi / 2, 0)))
    p.append(cyl('GBarrel', (0, -0.33, 0.07), 0.032, 0.2, M['metal'], rot=(math.pi / 2, 0, 0)))
    for i, y in enumerate((-0.28, -0.34, -0.4)):
        p.append(torus('GRing', (0, y, 0.07), 0.036, 0.009, M['dark'], rot=(math.pi / 2, 0, 0)))
    p.append(cyl('GNozzle', (0, -0.45, 0.07), 0.048, 0.06, M['accent'], rot=(math.pi / 2, 0, 0), bev=0.012))
    p.append(cyl('GTankG', (0, -0.08, 0.2), 0.042, 0.17, M['glass'], rot=(math.pi / 2, 0, 0)))
    p.append(cyl('GTankI', (0, -0.08, 0.2), 0.034, 0.16, M['ink'], rot=(math.pi / 2, 0, 0)))
    for y in (-0.165, 0.005):
        p.append(cyl('GTankCap', (0, y, 0.2), 0.046, 0.02, M['dark'], rot=(math.pi / 2, 0, 0), bev=0.005))
    p.append(rbox('GSight', (0, 0.02, 0.15), (0.03, 0.04, 0.04), M['dark'], bev=0.008))
    g = join(p, 'Blaster')
    g.scale = (1.35, 1.35, 1.35)
    apply_tf(g)
    g.location = (2, 0, 0)

    # ---- Blob (dive form) origin at ground center, front = -Y
    bp = []
    b = sphere('BlobCore', (0, 0, 0), 1.0, M['team'], seg=40, ring=24)
    for v in b.data.vertices:
        # teardrop in XY, flat dome in Z
        y = v.co.y
        tail = max(0.0, y)  # back (+Y)
        v.co.x *= 0.42 * (1 - 0.45 * tail)
        v.co.y = y * (0.42 + 0.28 * tail)
        v.co.z = max(v.co.z, -0.2) * 0.17
    b.location = (0, 0, 0.035)
    apply_tf(b)
    subsurf(b, 1)
    bp.append(b)
    for sx in (-1, 1):
        bp.append(sphere('BEye', (0.12 * sx, -0.2, 0.15), 0.07, M['white'], scale=(1, 0.8, 1.15)))
        bp.append(sphere('BPup', (0.125 * sx, -0.245, 0.15), 0.042, M['pupil'], scale=(1, 0.6, 1.15)))
        bp.append(sphere('BShine', (0.135 * sx, -0.275, 0.17), 0.012, M['shine']))
    for i in range(6):
        a = i / 6 * math.tau + 0.3
        bp.append(sphere('BDrop', (math.cos(a) * 0.5, math.sin(a) * 0.55, 0.02), 0.04 + 0.02 * (i % 2), M['team'],
                         scale=(1, 1, 0.5)))
    blob = join(bp, 'Blob')
    set_origin(blob, (0, 0, 0))
    blob.location = (-2, 0, 0)

    # ---- Bomb
    bb = []
    bb.append(sphere('BombG', (0, 0, 0), 0.17, M['ink'], seg=32, ring=16))
    bb.append(cyl('BombCap', (0, 0, 0.16), 0.08, 0.06, M['dark'], bev=0.012))
    bb.append(torus('BombRing', (0, 0, 0.22), 0.05, 0.012, M['metal'], rot=(math.pi / 2, 0, 0)))
    bb.append(torus('BombBand', (0, 0, 0), 0.172, 0.014, M['dark']))
    for i in range(4):
        a = i / 4 * math.tau
        bb.append(sphere('BombStud', (math.cos(a) * 0.17, math.sin(a) * 0.17, 0), 0.025, M['metal']))
    bomb = join(bb, 'Bomb')
    set_origin(bomb, (0, 0, 0))
    bomb.location = (0, 2, 0.3)

    # ---- Spawn pad
    sp = []
    pad = mat('M_PadGlow', '#ff3fa4', rough=0.3, emit='#ff3fa4', es=4.0)
    sp.append(cyl('PadBase', (0, 0, 0.08), 2.1, 0.16, M['dark'], verts=64, bev=0.04))
    sp.append(cyl('PadTop', (0, 0, 0.17), 1.75, 0.04, mat('M_PadPlate', '#d9dce6', rough=0.35, metal=0.6), verts=64))
    sp.append(torus('PadGlow1', (0, 0, 0.18), 1.92, 0.05, pad, maj=96))
    sp.append(torus('PadGlow2', (0, 0, 0.2), 0.9, 0.035, pad, maj=64))
    for i in range(12):
        a = i / 12 * math.tau
        rib = rbox('PadRib', (math.cos(a) * 1.35, math.sin(a) * 1.35, 0.2), (0.6, 0.08, 0.03), M['dark'], bev=0.01)
        rib.rotation_euler = (0, 0, a)
        apply_tf(rib)
        sp.append(rib)
    sp.append(cyl('PadHub', (0, 0, 0.21), 0.5, 0.06, pad, verts=48))
    spad = join(sp, 'SpawnPad')
    set_origin(spad, (0, 0, 0))
    spad.location = (0, -5, 0)

    build_props(M)
    export(os.path.join(MODELS, 'gear.glb'))
    if PREVIEW:
        render_preview(os.path.join(PREV, 'gear.png'), (0, -9, 6), (0, -1.5, 0), lens=35)


# ----------------------------------------------------------------------------- v2 props
def build_breakable(name, cracked, M, at):
    W, H = 1.8, 1.5
    core = mat('M_BreakCore', '#f3e6cc', rough=0.55)
    lidm = mat('M_BreakLid', '#e9d7b5', rough=0.5)
    brace = mat('M_BreakBrace', '#ff8a1f', rough=0.45)
    warn = mat('M_BreakWarn', '#ffd21f', rough=0.4)
    crack = mat('M_BreakCrack', '#2a2430', rough=0.9)
    p = []
    p.append(rbox(name + 'Core', (0, 0, H / 2), (W - 0.12, W - 0.12, H - 0.12), core, bev=0.04))
    for cx in (-1, 1):
        for cy in (-1, 1):
            p.append(rbox(name + 'Post', (cx * (W / 2 - 0.08), cy * (W / 2 - 0.08), H / 2), (0.16, 0.16, H), M['dark'], bev=0.025))
    for z in (0.07, H - 0.07):
        for (x, y, w, d) in ((0, -W / 2 + 0.08, W, 0.14), (0, W / 2 - 0.08, W, 0.14), (-W / 2 + 0.08, 0, 0.14, W), (W / 2 - 0.08, 0, 0.14, W)):
            p.append(rbox(name + 'Frame', (x, y, z), (w, d, 0.12), M['dark'], bev=0.02))
    L = math.hypot(W - 0.3, H - 0.3)
    ang = math.atan2(H - 0.3, W - 0.3)
    for si, (nx, ny) in enumerate(((0, -1), (0, 1), (-1, 0), (1, 0))):
        if cracked and si == 1:
            continue  # brace snapped off
        extra = 0.22 if (cracked and si == 0) else 0.0
        if nx == 0:
            b = rbox(name + 'Brace', (0, 0, 0), (L, 0.06, 0.14), brace, bev=0.02)
            b.rotation_euler = (0, ang + extra, 0)
            apply_tf(b)
            b.location = (0.0 + extra * 0.3, ny * (W / 2 - 0.02), H / 2)
        else:
            b = rbox(name + 'Brace', (0, 0, 0), (0.06, L, 0.14), brace, bev=0.02)
            b.rotation_euler = (-ang * nx, 0, 0)
            apply_tf(b)
            b.location = (nx * (W / 2 - 0.02), 0, H / 2)
        p.append(b)
        # warning triangle sticker
        tri = extrude_poly(name + 'Warn', [(0, 0.17), (-0.19, -0.14), (0.19, -0.14)], 0.02, warn, bev=0.006,
                           rot=(math.pi / 2, 0, 0) if nx == 0 else (math.pi / 2, 0, math.pi / 2))
        off = W / 2 + 0.005
        tri.location = (0.45 * (1 if nx == 0 else 0), ny * off, H * 0.72) if nx == 0 else (nx * off, 0.45, H * 0.72)
        p.append(tri)
    lid = rbox(name + 'Lid', (0, 0, H + 0.03), (W - 0.2, W - 0.2, 0.08), lidm, bev=0.02)
    if cracked:
        lid.rotation_euler = (0.08, -0.06, 0.1)
        apply_tf(lid)
        for (cx, cy, cz, rx, ry, l) in ((0.3, -W / 2 - 0.005, 0.7, 0, 0.7, 0.7), (-0.35, -W / 2 - 0.005, 0.45, 0, -0.5, 0.5),
                                        (W / 2 + 0.005, 0.2, 0.9, 0.9, 0, 0.6), (-W / 2 - 0.005, -0.3, 0.6, -0.6, 0, 0.55)):
            c = rbox(name + 'Crack', (0, 0, 0), (l, 0.03, 0.04) if rx == 0 else (0.03, l, 0.04), crack, bev=0.0)
            c.rotation_euler = (rx, ry, 0)
            apply_tf(c)
            c.location = (cx, cy, cz)
            p.append(c)
    p.append(lid)
    o = join(p, name)
    set_origin(o, (0, 0, 0))
    o.location = at
    return o


def build_props(M):
    build_breakable('Breakable', False, M, (5, 0, 0))
    build_breakable('BreakableCracked', True, M, (8, 0, 0))
    # debris
    rbox('DebrisPlank', (11, 0, 0), (0.85, 0.16, 0.07), mat('M_BreakBrace', '#ff8a1f'), bev=0.02)
    rbox('DebrisPanel', (12, 0, 0), (0.6, 0.5, 0.06), mat('M_BreakCore', '#f3e6cc'), bev=0.015)
    rbox('DebrisPost', (13, 0, 0), (0.16, 0.16, 0.7), M['dark'], bev=0.02)

    # jump pad: base (static) + top plate (animated)
    glow = mat('M_Bounce', '#ffe14f', rough=0.3, emit='#ffe14f', es=4.0)
    plate = mat('M_BouncePlate', '#2b2d42', rough=0.4, metal=0.5)
    jp = []
    jp.append(cyl('JPBase', (0, 0, 0.08), 1.1, 0.16, M['dark'], verts=48, bev=0.03))
    jp.append(torus('JPRing', (0, 0, 0.16), 1.02, 0.045, glow, maj=72))
    for i in range(3):
        jp.append(torus('JPSpring', (0, 0, 0.19 + i * 0.035), 0.55, 0.02, M['metal'], maj=40))
    base = join(jp, 'JumpPad')
    set_origin(base, (0, 0, 0))
    base.location = (0, 6, 0)
    tp = [cyl('JPTopPlate', (0, 0, 0.29), 0.88, 0.07, plate, verts=48, bev=0.02)]
    for k in range(3):
        chev = extrude_poly('JPChev', [(-0.32, -0.08), (0, 0.18), (0.32, -0.08), (0.32, -0.2), (0, 0.06), (-0.32, -0.2)],
                            0.03, glow, bev=0.0, rot=(0, 0, 0))
        chev.location = (0, -0.38 + k * 0.3, 0.34)
        tp.append(chev)
    top = join(tp, 'JumpPadTop')
    set_origin(top, (0, 0, 0))
    top.location = (0, 6, 0)

    # item pedestal
    ig = mat('M_ItemGlow', '#ffffff', rough=0.3, emit='#ffffff', es=3.0)
    pp = [cyl('PedBase', (0, 0, 0.15), 0.72, 0.3, M['dark'], verts=6, bev=0.03),
          cyl('PedTop', (0, 0, 0.31), 0.6, 0.03, M['metal'], verts=6),
          torus('PedRing', (0, 0, 0.31), 0.62, 0.025, ig, maj=6, mn=8)]
    ped = join(pp, 'Pedestal')
    set_origin(ped, (0, 0, 0))
    ped.location = (3, 6, 0)

    # item icons (centered at origin), glass orb shell
    orb = sphere('ItemOrb', (6, 6, 0), 0.42, M['glass'], seg=32, ring=16)
    set_origin(orb, (6, 6, 0))
    icons = {}
    m_speed = mat('M_ItemSpeed', '#ffd21f', rough=0.25, emit='#ffb800', es=1.2)
    icons['ItemSpeed'] = [extrude_poly('Bolt', [(0.02, 0.26), (0.15, 0.26), (0.05, 0.06), (0.14, 0.06), (-0.08, -0.27), (-0.01, -0.03), (-0.1, -0.03)],
                                        0.08, m_speed, bev=0.012)]
    m_shield = mat('M_ItemShield', '#3ff0ff', rough=0.25, emit='#18b8ff', es=1.0)
    sh = extrude_poly('Shield', [(0, 0.26), (0.19, 0.19), (0.18, 0.0), (0.1, -0.16), (0, -0.26), (-0.1, -0.16), (-0.18, 0.0), (-0.19, 0.19)],
                      0.08, m_shield, bev=0.015)
    cross = [rbox('ShX', (0, -0.05, 0.0), (0.2, 0.03, 0.06), M['white'], bev=0.008), rbox('ShY', (0, -0.05, 0.0), (0.06, 0.03, 0.2), M['white'], bev=0.008)]
    icons['ItemShield'] = [sh] + cross
    m_rapid = mat('M_ItemRapid', '#ff5a3c', rough=0.25, emit='#ff3a1c', es=1.0)
    rp = []
    for k in (-1, 0, 1):
        rp.append(cyl('RB', (k * 0.13, 0, -0.05 + abs(k) * -0.03), 0.05, 0.28, m_rapid, verts=16))
        tip = prim('cone', 'RT', loc=(k * 0.13, 0, 0.13 + abs(k) * -0.03), m=m_rapid, vertices=16, radius1=0.05, radius2=0.0, depth=0.12)
        smooth(tip)
        rp.append(tip)
        rp.append(cyl('RC', (k * 0.13, 0, -0.2 + abs(k) * -0.03), 0.056, 0.03, M['metal'], verts=16))
    icons['ItemRapid'] = rp
    m_ink = mat('M_ItemInk', '#b86bff', rough=0.08, emit='#8a3dff', es=0.8)
    drop = sphere('Drop', (0, 0, 0), 1.0, m_ink, seg=32, ring=20)
    for v in drop.data.vertices:
        if v.co.z > 0:
            k = v.co.z
            v.co.x *= (1 - k) ** 0.9 + 0.02
            v.co.y *= (1 - k) ** 0.9 + 0.02
            v.co.z = k * 1.7
    drop.scale = (0.17, 0.17, 0.17)
    drop.location = (0, 0, -0.08)
    apply_tf(drop)
    icons['ItemInk'] = [drop, sphere('DropShine', (0.06, -0.14, -0.02), 0.035, M['shine'])]
    m_star = mat('M_ItemSpecial', '#ffe14f', rough=0.2, metal=0.3, emit='#ffc21f', es=1.2)
    star = []
    for i in range(10):
        r = 0.27 if i % 2 == 0 else 0.115
        a = math.pi / 2 + i * math.pi / 5
        star.append((math.cos(a) * r, math.sin(a) * r))
    icons['ItemSpecial'] = [extrude_poly('Star', star, 0.09, m_star, bev=0.015)]
    for i, (nm, parts) in enumerate(icons.items()):
        o = join(parts, nm)
        set_origin(o, (0, 0, 0))
        o.location = (9 + i, 6, 0)


# ----------------------------------------------------------------------------- arena layout
# game coords: x, z (z<0 = Alpha base). heights in meters.
BOUNDS = dict(minX=-30.0, maxX=30.0, minZ=-56.0, maxZ=56.0)
WALL_T = 2.0


def B(x, z, w, d, h, style='block', color=None):
    return dict(type='box', x=x, z=z, w=w, d=d, h=h, style=style, color=color)


def R(x0, x1, z0, z1, axis, h0, h1):
    return dict(type='ramp', x0=x0, x1=x1, z0=z0, z1=z1, axis=axis, h0=h0, h1=h1)


def C(x, z, r, h):
    return dict(type='cyl', x=x, z=z, r=r, h=h, style='barrel')


HALF = [
    # spawn deck + exits
    B(0, -51, 22, 10, 2.0, 'platform'),
    R(-4, 4, -46, -41, 'z', 2.0, 0.0),
    R(11, 15, -52, -48, 'x', 2.0, 0.0),
    R(-15, -11, -54, -50, 'x', 0.0, 2.0),
    # near-spawn cover
    B(-7, -36, 4, 1.2, 1.1, 'block'),
    B(7, -36, 4, 1.2, 1.1, 'block'),
    B(0, -31, 2.4, 2.4, 2.4, 'crate', 'teal'),
    # left lane
    B(-22, -42, 5, 5, 5.5, 'pillar'),
    B(-16, -28, 1.2, 7, 1.4, 'block'),
    B(-24, -20, 6, 3, 2.2, 'crate', 'coral'),
    C(-27, -33, 0.6, 1.2),
    C(-26, -31.6, 0.6, 1.2),
    # right lane raised walkway
    B(25, -22, 10, 16, 1.5, 'platform'),
    R(22, 28, -34, -30, 'z', 0.0, 1.5),
    R(16, 20, -20.5, -15.5, 'x', 0.0, 1.5),
    B(26.5, -17, 2.4, 2.4, 2.9, 'crate', 'navy'),
    # mid field
    R(-3, 3, -11, -7, 'z', 0.0, 1.6),
    R(7, 11, -3, 3, 'x', 1.6, 0.0),
    B(-12, -8, 6, 1.2, 1.2, 'block'),
    B(-20, -4, 3, 3, 2.0, 'crate', 'mustard'),
    B(12, -14, 3.2, 1.2, 1.2, 'block'),
    B(-6, -18, 1.2, 5, 1.3, 'block'),
    B(6, -21, 2.6, 2.6, 2.0, 'crate', 'coral'),
    C(14, -26, 0.6, 1.2),
    # --- v2 verticality. tiers: 1.4 = single jump, 2.4 = double jump, 4.2 = jump pad only
    B(-15, -40, 5, 4, 2.4, 'platform'),          # sniper perch beside the spawn deck (double jump)
    B(-23, -11, 4, 4, 4.2, 'tower'),             # ink tower, reachable by jump pad, item on top
    B(-16, -18, 4, 4, 1.4, 'platform'),          # terrace lower step
    B(-16.6, -18.6, 2.2, 2.2, 2.4, 'block'),     # terrace upper step
]
# runtime props (mirrored like the terrain)
BREAK_HALF = [(0, -24), (-9, -31), (18, -7), (4.5, 3.5)]
PAD_HALF = [(-23, -15.6, -23, -11.2), (12, -41, 24, -24)]     # x, z -> landing tx, tz
PICK_HALF = [(14, 0), (-23, -11), (0, -20)]
CENTER = [
    B(0, 0, 14, 14, 1.6, 'platform'),
    B(0, 0, 2.6, 2.6, 3.4, 'monument'),
]


def mirror(s):
    s = dict(s)
    if s['type'] in ('box', 'cyl'):
        s['x'], s['z'] = -s['x'], -s['z']
    else:
        s['x0'], s['x1'] = -s['x1'], -s['x0']
        s['z0'], s['z1'] = -s['z1'], -s['z0']
        s['h0'], s['h1'] = s['h1'], s['h0']
    return s


def layout():
    shapes = []
    for s in HALF:
        shapes.append(s)
        shapes.append(mirror(s))
    shapes += CENTER
    b = BOUNDS
    walls = [
        dict(type='box', x=0, z=b['minZ'] - WALL_T / 2, w=b['maxX'] - b['minX'] + WALL_T * 2, d=WALL_T, h=20, style='wall'),
        dict(type='box', x=0, z=b['maxZ'] + WALL_T / 2, w=b['maxX'] - b['minX'] + WALL_T * 2, d=WALL_T, h=20, style='wall'),
        dict(type='box', x=b['minX'] - WALL_T / 2, z=0, w=WALL_T, d=b['maxZ'] - b['minZ'], h=20, style='wall'),
        dict(type='box', x=b['maxX'] + WALL_T / 2, z=0, w=WALL_T, d=b['maxZ'] - b['minZ'], h=20, style='wall'),
    ]
    return shapes, walls


# ----------------------------------------------------------------------------- arena build
def G(x, y, z):
    """game coords -> blender coords"""
    return (x, -z, y)


def arena_mats():
    return dict(
        ground=mat('M_Ground', '#c9ccd6', rough=0.75),
        block=mat('M_Block', '#e8e4ef', rough=0.6),
        platform=mat('M_Platform', '#b9bfd0', rough=0.6),
        ramp=mat('M_Ramp', '#d4d7e2', rough=0.6),
        trim=mat('M_Trim', '#3b3f52', rough=0.35, metal=0.7),
        metal=mat('M_Metal', '#b8bcc8', rough=0.25, metal=1.0),
        hazard=mat('M_Hazard', '#ffcc22', rough=0.5),
        wall=mat('M_Wall', '#8e93a8', rough=0.7),
        glass=mat('M_Glass', '#cfefff', rough=0.05, alpha=0.3),
        pillar=mat('M_Pillar', '#f1eef6', rough=0.5),
        neonA=mat('M_NeonCyan', '#3ff0ff', emit='#3ff0ff', es=5.0),
        neonB=mat('M_NeonPink', '#ff4fd8', emit='#ff4fd8', es=5.0),
        neonY=mat('M_NeonYellow', '#ffe14f', emit='#ffe14f', es=5.0),
        chrome=mat('M_Chrome', '#ffffff', rough=0.05, metal=1.0),
        barrel=mat('M_Barrel', '#2f8cff', rough=0.4, metal=0.2),
        plaza=mat('M_Plaza', '#9aa0b4', rough=0.85),
        building=mat('M_Building', '#6b7391', rough=0.7),
        building2=mat('M_Building2', '#a3a9c4', rough=0.6),
        window=mat('M_Window', '#ffe9b0', emit='#ffd98a', es=2.5),
        leaf=mat('M_Leaf', '#4cc96a', rough=0.7),
        leaf2=mat('M_Leaf2', '#2fa58a', rough=0.7),
        trunk=mat('M_Trunk', '#7a5238', rough=0.8),
        sign=mat('M_SignText', '#ffffff', emit='#ffffff', es=3.0),
        signbg=mat('M_SignBG', '#1d1b33', rough=0.4),
        water=mat('M_Water', '#3fa9d9', rough=0.05, metal=0.1),
    )


CRATE_COLORS = dict(teal='#1fb5a8', coral='#ff6f5e', navy='#3b4a8f', mustard='#f2b632')


def build_box(s, M, idx):
    x, z, w, d, h, st = s['x'], s['z'], s['w'], s['d'], s['h'], s['style']
    nm = f'{st}_{idx}'
    if st == 'wall':
        h = 2.2
        rbox(nm, G(x, h / 2, z), (w, d, h), M['wall'], bev=0.08, segs=3)
        rbox(nm + '_cap', G(x, h + 0.08, z), (w + 0.1 if w > d else w + 0.1, d + 0.1, 0.16), M['trim'], bev=0.03)
        # neon strip on inner face
        horiz = w > d
        # glass fence with posts
        L = w if horiz else d
        n = int(L // 4)
        for i in range(n + 1):
            t = -L / 2 + i * (L / n)
            px, pz = (x + t, z) if horiz else (x, z + t)
            rbox(nm + f'_post{i}', G(px, h + 1.0, pz), (0.14, 0.14, 1.8), M['metal'], bev=0.02)
        rbox(nm + '_glass', G(x, h + 0.95, z), ((L, 0.05, 1.6) if horiz else (0.05, L, 1.6)), M['glass'], bev=0.0)
        rbox(nm + '_rail', G(x, h + 1.9, z), ((L, 0.12, 0.1) if horiz else (0.12, L, 0.1)), M['metal'], bev=0.02)
        return
    if st == 'platform':
        rbox(nm, G(x, h / 2, z), (w, d, h), M['platform'], bev=0.05, segs=2)
        # edge trims just below top
        t = 0.1
        for (ex, ez, ew, ed) in ((x, z - d / 2, w + t, t), (x, z + d / 2, w + t, t), (x - w / 2, z, t, d + t),
                                 (x + w / 2, z, t, d + t)):
            rbox(nm + '_trim', G(ex, h - 0.1, ez), (ew, ed, 0.16), M['trim'], bev=0.02)
        rbox(nm + '_haz', G(x, 0.12, z), (w + 0.06, d + 0.06, 0.24), M['hazard'], bev=0.02)
        # vertical side panels
        for side in range(4):
            horiz = side < 2
            L = w if horiz else d
            n = max(1, int(L // 2.0))
            for i in range(n):
                tt = -L / 2 + (i + 0.5) * L / n
                if horiz:
                    sz = z - d / 2 - 0.02 if side == 0 else z + d / 2 + 0.02
                    rbox(nm + '_pan', G(x + tt, h / 2 + 0.05, sz), (L / n - 0.25, 0.04, max(0.3, h - 0.65)), M['block'], bev=0.015)
                else:
                    sx = x - w / 2 - 0.02 if side == 2 else x + w / 2 + 0.02
                    rbox(nm + '_pan', G(sx, h / 2 + 0.05, z + tt), (0.04, L / n - 0.25, max(0.3, h - 0.65)), M['block'], bev=0.015)
        return
    if st == 'block':
        rbox(nm, G(x, h / 2, z), (w, d, h), M['block'], bev=0.08, segs=3)
        rbox(nm + '_haz', G(x, 0.1, z), (w + 0.05, d + 0.05, 0.2), M['hazard'], bev=0.02)
        rbox(nm + '_band', G(x, h - 0.22, z), (w + 0.04, d + 0.04, 0.1), M['trim'], bev=0.015)
        return
    if st == 'crate':
        cm = mat('M_Crate_' + (s.get('color') or 'teal'), CRATE_COLORS[s.get('color') or 'teal'], rough=0.45, metal=0.15)
        rbox(nm, G(x, h / 2, z), (w - 0.06, d - 0.06, h), cm, bev=0.03)
        # ribs on all 4 sides
        for side in range(4):
            horiz = side < 2
            L = w if horiz else d
            n = max(2, int(L / 0.32))
            for i in range(1, n):
                tt = -L / 2 + i * L / n
                if horiz:
                    sz = z - d / 2 if side == 0 else z + d / 2
                    rbox(nm + '_rib', G(x + tt, h / 2, sz), (0.08, 0.06, h - 0.3), cm, bev=0.015)
                else:
                    sx = x - w / 2 if side == 2 else x + w / 2
                    rbox(nm + '_rib', G(sx, h / 2, z + tt), (0.06, 0.08, h - 0.3), cm, bev=0.015)
        for cx in (-1, 1):
            for cz in (-1, 1):
                rbox(nm + '_post', G(x + cx * (w / 2 - 0.06), h / 2, z + cz * (d / 2 - 0.06)), (0.16, 0.16, h), M['trim'], bev=0.02)
        for yy in (0.08, h - 0.08):
            for (ex, ez, ew, ed) in ((x, z - d / 2 + 0.06, w, 0.14), (x, z + d / 2 - 0.06, w, 0.14),
                                     (x - w / 2 + 0.06, z, 0.14, d), (x + w / 2 - 0.06, z, 0.14, d)):
                rbox(nm + '_frame', G(ex, yy - (0.02 if yy > 1 else 0), ez), (ew, ed, 0.12), M['trim'], bev=0.015)
        return
    if st in ('pillar', 'monument', 'tower'):
        rbox(nm, G(x, h / 2, z), (w, d, h), M['pillar'], bev=0.1, segs=3)
        neon = M['neonA'] if st == 'pillar' else (M['neonB'] if st == 'tower' else M['neonY'])
        if st == 'tower':
            # horizontal neon bands + rungs so it reads as a climbable landmark
            for yy in (1.4, 2.8):
                rbox(nm + '_ring', G(x, yy, z), (w + 0.08, d + 0.08, 0.1), M['neonB'], bev=0.0)
            for k in range(6):
                rbox(nm + '_rung', G(x, 0.5 + k * 0.6, z - d / 2 - 0.06), (0.9, 0.08, 0.08), M['metal'], bev=0.01)
        for side in range(4):
            horiz = side < 2
            if horiz:
                sz = z - d / 2 - 0.02 if side == 0 else z + d / 2 + 0.02
                for k in (-1, 1):
                    rbox(nm + '_neon', G(x + k * w * 0.28, h * 0.5, sz), (0.12, 0.05, h * 0.7), neon, bev=0.0)
            else:
                sx = x - w / 2 - 0.02 if side == 2 else x + w / 2 + 0.02
                for k in (-1, 1):
                    rbox(nm + '_neon', G(sx, h * 0.5, z + k * d * 0.28), (0.05, 0.12, h * 0.7), neon, bev=0.0)
        rbox(nm + '_cap', G(x, h - 0.12, z), (w + 0.16, d + 0.16, 0.22), M['trim'], bev=0.04)
        rbox(nm + '_foot', G(x, 0.15, z), (w + 0.2, d + 0.2, 0.3), M['trim'], bev=0.04)
        if st == 'monument':
            # big glossy paint drop sculpture floating above (decor, no collision)
            drop = sphere('Drop', G(x, h + 1.6, z), 1.0, M['chrome'], seg=48, ring=32)
            for v in drop.data.vertices:
                if v.co.z > 0:
                    k = v.co.z
                    v.co.x *= (1 - k) ** 0.9 + 0.02
                    v.co.y *= (1 - k) ** 0.9 + 0.02
                    v.co.z = k * 1.8
            drop.location = G(x, h + 1.4, z)
            drop.scale = (0.8, 0.8, 0.8)
            apply_tf(drop)
            torus('Halo', G(x, h + 1.2, z), 1.4, 0.06, M['neonY'], maj=72)
            torus('Halo2', G(x, h + 1.2, z), 1.65, 0.03, M['neonB'], maj=72, rot=(0.25, 0, 0))
        return


def build_ramp(s, M, idx):
    x0, x1, z0, z1, h0, h1 = s['x0'], s['x1'], s['z0'], s['z1'], s['h0'], s['h1']
    pts = []
    for (xx, zz) in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
        pts.append(G(xx, 0, zz))
        t = ((zz - z0) / (z1 - z0)) if s['axis'] == 'z' else ((xx - x0) / (x1 - x0))
        hh = h0 + (h1 - h0) * t
        pts.append(G(xx, max(hh, 0.0), zz))
    o = hull(f'ramp_{idx}', pts, M['ramp'])
    # side rails
    if s['axis'] == 'z':
        for xx in (x0, x1):
            p2 = [G(xx + dx, 0, z0) for dx in (-0.08, 0.08)] + [G(xx + dx, 0, z1) for dx in (-0.08, 0.08)]
            p2 += [G(xx + dx, h0 + 0.12, z0) for dx in (-0.08, 0.08)] + [G(xx + dx, h1 + 0.12, z1) for dx in (-0.08, 0.08)]
            hull(f'ramp_{idx}_rail', p2, M['trim'])
    else:
        for zz in (z0, z1):
            p2 = [G(x0, 0, zz + dz) for dz in (-0.08, 0.08)] + [G(x1, 0, zz + dz) for dz in (-0.08, 0.08)]
            p2 += [G(x0, h0 + 0.12, zz + dz) for dz in (-0.08, 0.08)] + [G(x1, h1 + 0.12, zz + dz) for dz in (-0.08, 0.08)]
            hull(f'ramp_{idx}_rail', p2, M['trim'])


def build_cyl(s, M, idx):
    x, z, r, h = s['x'], s['z'], s['r'], s['h']
    cyl(f'barrel_{idx}', G(x, h / 2, z), r, h, M['barrel'], verts=32, bev=0.03)
    for yy in (0.25, h - 0.25):
        torus(f'barrel_{idx}_ring', G(x, yy, z), r + 0.005, 0.03, M['trim'])
    cyl(f'barrel_{idx}_lid', G(x, h + 0.01, z), r * 0.7, 0.02, M['metal'], verts=32)


def build_decor(M, rnd):
    b = BOUNDS
    # inner arena floor
    W, D = b['maxX'] - b['minX'], b['maxZ'] - b['minZ']
    g = prim('plane', 'Ground', loc=G(0, 0, 0), scale=(W / 2, D / 2, 1), m=M['ground'])
    # outer plaza
    pl = prim('plane', 'Plaza', loc=G(0, -0.6, 0), scale=(150, 150, 1), m=M['plaza'])
    # water ring far away
    prim('plane', 'Sea', loc=G(0, -1.6, 0), scale=(900, 900, 1), m=M['water'])
    # plaza curb around arena (outer side of walls)
    # curb ring around the arena (top kept below the arena floor to avoid z-fighting)
    for (cx, cz, cw, cd) in ((0, -(D / 2 + 2.25), W + 9, 4.5), (0, D / 2 + 2.25, W + 9, 4.5),
                             (-(W / 2 + 2.25), 0, 4.5, D), (W / 2 + 2.25, 0, 4.5, D)):
        rbox('Curb', G(cx, -0.33, cz), (cw, cd, 0.6), M['wall'], bev=0.08)

    # light towers at corners
    for cx in (-1, 1):
        for cz in (-1, 1):
            px, pz = cx * (b['maxX'] + 6), cz * (b['maxZ'] + 6)
            cyl('LTpole', G(px, 9, pz), 0.35, 18, M['trim'], verts=16)
            hd = rbox('LThead', G(px, 18.4, pz), (3.2, 0.6, 1.6), M['trim'], bev=0.08)
            hd.rotation_euler = (0, 0, math.atan2(-pz, px) + math.pi / 2)
            for i in range(3):
                for j in range(2):
                    l = rbox('LTlamp', G(px, 18.0 + j * 0.75, pz), (0.8, 0.2, 0.55), M['window'], bev=0.0)
                    off = (i - 1) * 0.95
                    ang = math.atan2(-pz, px) + math.pi / 2
                    l.location.x += math.cos(ang) * off
                    l.location.y += math.sin(ang) * off
                    l.location.x += -math.sin(ang) * -0.32
                    l.location.y += math.cos(ang) * -0.32
                    l.rotation_euler = (0, 0, ang)

    # trees along plaza
    def tree(x, z, s=1.0):
        cyl('Trunk', G(x, 1.2 * s - 0.6, z), 0.18 * s, 2.4 * s, M['trunk'], verts=10)
        for k in range(3):
            o = prim('ico_sphere', 'Canopy', loc=G(x + rnd.uniform(-0.5, 0.5) * s, (2.6 + k * 0.7) * s - 0.6,
                                                   z + rnd.uniform(-0.5, 0.5) * s),
                     scale=(1.3 * s - k * 0.25 * s,) * 3, m=M['leaf'] if (k % 2 == 0) else M['leaf2'], subdivisions=2)
            for p in o.data.polygons:
                p.use_smooth = False

    for side in (-1, 1):
        for i in range(9):
            tree(side * (b['maxX'] + 9 + rnd.uniform(0, 3)), -48 + i * 12 + rnd.uniform(-2, 2), rnd.uniform(0.9, 1.3))
        for i in range(5):
            tree(-24 + i * 12 + rnd.uniform(-2, 2), side * (b['maxZ'] + 9 + rnd.uniform(0, 3)), rnd.uniform(0.9, 1.3))

    # skyline buildings
    for i in range(70):
        ang = rnd.uniform(0, math.tau)
        dist = rnd.uniform(95, 170)
        x, z = math.cos(ang) * dist * 0.85, math.sin(ang) * dist
        w, d = rnd.uniform(8, 18), rnd.uniform(8, 18)
        h = rnd.uniform(14, 60) * (1.0 if dist > 120 else 0.7)
        m = M['building'] if i % 3 else M['building2']
        rbox('Bld', G(x, h / 2 - 0.6, z), (w, d, h), m, bev=0.3, segs=1)
        rbox('BldTop', G(x, h - 0.4, z), (w * 0.6, d * 0.6, 1.6), M['trim'], bev=0.1, segs=1)
        # window strips facing arena
        nf = int(h // 3.5)
        face_x = abs(x) * 0.6 > abs(z)
        for k in range(1, nf):
            yy = k * 3.5 - 0.6
            if rnd.random() < 0.25:
                continue
            if face_x:
                sx = x - math.copysign(w / 2 + 0.03, x)
                rbox('Win', G(sx, yy, z), (0.05, d * 0.8, 0.9), M['window'], bev=0.0)
            else:
                sz = z - math.copysign(d / 2 + 0.03, z)
                rbox('Win', G(x, yy, sz), (w * 0.8, 0.05, 0.9), M['window'], bev=0.0)

    # signage: big floating logo boards behind each base
    for sz, rotz in ((-1, 0.0), (1, math.pi)):
        z = sz * (b['maxZ'] + 7)
        rbox('SignBoard', G(0, 9.5, z), (26, 0.6, 6), M['signbg'], bev=0.15)
        for k in (-1, 1):
            cyl('SignLeg', G(k * 10, 3.4, z), 0.3, 8, M['trim'], verts=12)
        rbox('SignEdge', G(0, 12.6, z), (26.4, 0.7, 0.2), M['neonB'] if sz < 0 else M['neonA'], bev=0.0)
        rbox('SignEdge', G(0, 6.4, z), (26.4, 0.7, 0.2), M['neonB'] if sz < 0 else M['neonA'], bev=0.0)
        bpy.ops.object.text_add(location=G(0, 9.5, z - sz * 0.35))
        t = bpy.context.active_object
        t.data.body = 'CHROMA SURGE'
        t.data.align_x = 'CENTER'
        t.data.align_y = 'CENTER'
        t.data.size = 3.2
        t.data.extrude = 0.08
        t.data.bevel_depth = 0.02
        t.rotation_euler = (math.pi / 2, 0, rotz)
        bpy.ops.object.convert(target='MESH')
        t = bpy.context.active_object
        t.name = 'SignText'
        assign(t, M['sign'])

    # bleacher-ish stands on long sides
    for sx in (-1, 1):
        for row in range(5):
            x = sx * (b['maxX'] + 4.5 + row * 1.2)
            rbox('Stand', G(x, row * 0.7 + 0.0, 0), (1.2, 70, 0.7 + row * 1.4 if False else 0.7), M['building2'], bev=0.05)
            rbox('StandBase', G(x, row * 0.35 - 0.3, 0), (1.2, 70, row * 0.7 + 0.01), M['wall'], bev=0.0) if row > 0 else None
        rbox('StandRoof', G(sx * (b['maxX'] + 7.5), 7.2, 0), (7.5, 72, 0.3), M['trim'], bev=0.05)
        for i in range(7):
            cyl('StandCol', G(sx * (b['maxX'] + 10.5), 3.4, -33 + i * 11), 0.18, 7.6, M['metal'], verts=12)
        rbox('StandNeon', G(sx * (b['maxX'] + 3.8), 7.1, 0), (0.12, 72, 0.12), M['neonA'] if sx > 0 else M['neonB'], bev=0.0)


def build_arena():
    reset()
    M = arena_mats()
    rnd = random.Random(7)
    shapes, walls = layout()
    for i, s in enumerate(shapes + walls):
        if s['type'] == 'box':
            build_box(s, M, i)
        elif s['type'] == 'ramp':
            build_ramp(s, M, i)
        elif s['type'] == 'cyl':
            build_cyl(s, M, i)
    build_decor(M, rnd)

    data = dict(
        name='Neon Dockyard',
        bounds=BOUNDS,
        domain=dict(minX=BOUNDS['minX'] - WALL_T, maxX=BOUNDS['maxX'] + WALL_T,
                    minZ=BOUNDS['minZ'] - WALL_T, maxZ=BOUNDS['maxZ'] + WALL_T),
        shapes=[{k: v for k, v in s.items() if v is not None} for s in shapes],
        walls=walls,
        spawns=dict(alpha=dict(x=0, y=2.0, z=-51), beta=dict(x=0, y=2.0, z=51)),
        breakables=[dict(x=x, z=z, w=1.8, d=1.8, h=1.5) for (x, z) in BREAK_HALF] +
                   [dict(x=-x, z=-z, w=1.8, d=1.8, h=1.5) for (x, z) in BREAK_HALF],
        jumppads=[dict(x=x, z=z, tx=tx, tz=tz) for (x, z, tx, tz) in PAD_HALF] +
                 [dict(x=-x, z=-z, tx=-tx, tz=-tz) for (x, z, tx, tz) in PAD_HALF],
        pickups=[dict(x=x, z=z) for (x, z) in PICK_HALF] + [dict(x=-x, z=-z) for (x, z) in PICK_HALF],
    )
    with open(os.path.join(DATA, 'arena.json'), 'w') as f:
        json.dump(data, f, indent=1)
    print('WROTE arena.json with', len(shapes), 'shapes')
    export(os.path.join(MODELS, 'arena.glb'))
    if PREVIEW:
        render_preview(os.path.join(PREV, 'arena.png'), G(38, 34, -78), G(0, 0, -8), lens=28, size=(1400, 900))


if __name__ == '__main__':
    which = [a for a in argv[1:] if not a.startswith('--')] or ['character', 'gear', 'arena']
    if 'character' in which:
        build_character()
    if 'gear' in which:
        build_gear()
    if 'arena' in which:
        build_arena()
    print('ALL DONE')
