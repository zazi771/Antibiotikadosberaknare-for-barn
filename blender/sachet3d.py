import bpy, math, sys, os, random
from mathutils import Vector, Matrix, Euler
A = sys.argv[sys.argv.index('--')+1:]
OUT = A[0]; SAMPLES = int(A[1]); NF = int(A[2]); FR = [int(x) for x in A[3].split(',')] if len(A) > 3 else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
sc.render.resolution_x = 1000; sc.render.resolution_y = 860
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
sc.cycles.max_bounces = 16; sc.cycles.transmission_bounces = 16

def mat(name, base, rough=0.3, trans=0.0, ior=1.5, sss=0.0, coat=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Coat Weight'].default_value = coat; b.inputs['Metallic'].default_value = metal
    return m, b
CUP, _ = mat('cup', (0.97, 0.98, 1.0), rough=0.06, trans=1.0, ior=1.46)
WAT, WB = mat('water', (0.92, 0.96, 1.0), rough=0.02, trans=1.0, ior=1.33)
FOIL, _ = mat('foil', (0.96, 0.96, 0.95), rough=0.35, metal=0.0, coat=0.3)
BAND, _ = mat('band', (0.0, 0.36, 0.78), rough=0.35, coat=0.3)
POW, _ = mat('powder', (0.98, 0.97, 0.95), rough=0.9, sss=0.2)
INK, _ = mat('ink', (0.3, 0.3, 0.33), rough=0.6)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def bevel(o, w, seg=3):
    b = o.modifiers.new('bev', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; return o

# --- medicinbägare med 5 ml vatten (cm) ---
bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=1.45, radius2=1.85, depth=3.4, location=(0, 0, 1.7), end_fill_type='NGON')
cup = bpy.context.object; cup.data.materials.append(CUP)
sel(cup); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
import bmesh
bm = bmesh.new(); bm.from_mesh(cup.data)
top = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=top, context='FACES'); bm.to_mesh(cup.data); bm.free()
s = cup.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.07; s.offset = -1; bevel(cup, 0.03, 2); bpy.ops.object.shade_smooth()
WH = 0.95
bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=1.37, radius2=1.37 + 0.4 * WH / 3.4, depth=WH, location=(0, 0, 0.08 + WH / 2))
water = bpy.context.object; water.data.materials.append(WAT); bpy.ops.object.shade_smooth()

# --- dospåse: platt påse med avrivningsremsa överst ---
SW, SH, ST = 3.0, 4.2, 0.12
def slab(w, h, t, m, loc):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = (w, t, h); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m); bevel(o, min(t * 0.45, 0.05), 3); bpy.ops.object.shade_smooth(); return o
piv = bpy.data.objects.new('sachet', None); sc.collection.objects.link(piv)
body = slab(SW, SH, ST, FOIL, (0, 0, 0)); body.parent = piv
band = slab(SW + 0.004, 0.7, ST + 0.006, BAND, (0, 0, -0.9)); band.parent = piv
for k, (z, w) in enumerate([(0.55, 1.8), (0.25, 1.4), (-0.05, 1.6), (-1.6, 1.0)]):
    o = slab(w, 0.09, ST + 0.008, INK, (-0.4 + (1.8 - w) / 2 * 0 - 0.2, 0, z)); o.parent = piv
strip = bpy.data.objects.new('stripP', None); sc.collection.objects.link(strip)
st = slab(SW, 0.55, ST, FOIL, (0, 0, 0)); st.parent = strip
# tandad rivkant (små trianglar)
for k in range(10):
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=0.16, radius2=0, depth=ST * 0.9, location=(-SW / 2 + 0.15 + k * 0.3, 0, -0.3), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; o.data.materials.append(FOIL); o.parent = strip
    o = bpy.context.object
# öppning (mörk spalt) syns när remsan är borta
OPEN, _ = mat('open', (0.12, 0.12, 0.12), rough=0.8)
gap = slab(SW - 0.2, 0.06, ST * 0.6, OPEN, (0, 0, SH / 2 + 0.005)); gap.parent = piv

# pulverkorn
random.seed(7); NP = 520
grains = []
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.05)
g0 = bpy.context.object; g0.data.materials.append(POW)
for i in range(NP):
    g = g0.copy(); sc.collection.objects.link(g); g.hide_render = True
    grains.append(dict(o=g, b=random.uniform(0, 1), v=Vector((random.gauss(-0.35, 0.18), random.gauss(0, 0.16), -random.uniform(0.0, 0.8))), s=random.uniform(0.6, 1.5), sx=random.gauss(0, 0.45), sy=random.gauss(0, 0.45)))
g0.hide_render = True
# pulverhög på ytan (löses upp)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.55, location=(0.0, 0, 0.08 + WH)); pile = bpy.context.object
pile.scale = (1, 1, 0.35); pile.data.materials.append(POW); bpy.ops.object.shade_smooth(); pile.hide_render = True

# skuggfångare, ljus, kamera
bpy.ops.mesh.primitive_plane_add(size=200); pl = bpy.context.object; pl.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.9, 0.92, 0.95, 1); bg.inputs['Strength'].default_value = 0.5
tgt = bpy.data.objects.new('tgt', None); tgt.location = (0.9, 0, 3.0); sc.collection.objects.link(tgt)
def area(name, loc, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    c = o.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
area('key', (-12, -14, 20), 22, 5200)
area('rim', (6, 16, 10), 10, 3200, (0.95, 0.97, 1))
area('fill', (12, -18, 6), 18, 1500)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 55; cam.location = (0.9, -26, 10.5)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'

def ease(a, b, f):
    k = min(1, max(0, (f - a) / (b - a))); return k * k * (3 - 2 * k)
def lerp(a, b, k): return a + (b - a) * k
G = Vector((0, 0, -9.0))
for f in range(NF):
    if FR and f not in FR: continue
    # 0–9: rivs upp; 8–17: vänds över bägaren; 17–27: häller; 27–(NF-1): löses upp
    tear = ease(2, 9, f); tilt = ease(9, 17, f)
    pos0 = Vector((3.4, 0.2, 4.4)); pos1 = Vector((1.8, 0.0, 6.9))
    piv.location = pos0.lerp(pos1, tilt)
    piv.rotation_euler = Euler((0, math.radians(lerp(10, -135, tilt)), 0))
    shake = math.sin(f * 2.1) * 0.03 * ease(17, 19, f) * (1 - ease(25, 27, f))
    piv.location.x += shake
    bpy.context.view_layer.update()
    M = piv.matrix_world
    top = M @ Vector((0, 0, SH / 2))
    strip.matrix_world = M @ Matrix.Translation((0, 0, SH / 2 + 0.3))
    if tear > 0:
        off = Vector((0.6 * tear, -0.3 * tear, 1.6 * tear + 1.2 * tear * tear))
        strip.matrix_world = Matrix.Translation(off) @ M @ Matrix.Translation((0, 0, SH / 2 + 0.3)) @ Euler((0, math.radians(-50 * tear), math.radians(25 * tear))).to_matrix().to_4x4()
    for ch in strip.children: ch.hide_render = tear > 0.98
    # pulverström
    t0, t1 = 17, 27; surf = 0.08 + WH
    for gdat in grains:
        g = gdat['o']; birth = t0 + gdat['b'] * (t1 - t0 - 2)
        if f < birth: g.hide_render = True; continue
        t = (f - birth) * 0.045
        p = top + gdat['v'] * t + 0.5 * G * t * t
        if p.z <= surf:
            # på ytan: spridning och upplösning
            age = (p.z - surf) * -1
            p = Vector((gdat['sx'] * 0.55, gdat['sy'] * 0.55, surf + 0.02))
            dis = ease(t1, NF - 3, f)
            g.hide_render = dis > 0.6 or random.random() < dis
            g.scale = (gdat['s'] * (1 - dis),) * 3
        else:
            g.hide_render = False; g.scale = (gdat['s'],) * 3
        g.location = p
    pr = ease(19, 27, f) * (1 - ease(27, NF - 4, f))
    pile.hide_render = pr < 0.03; pile.scale = (pr, pr, 0.35 * pr)
    # vattnet grumlas
    mk = ease(25, NF - 3, f)
    WB.inputs['Base Color'].default_value = (lerp(0.92, 0.97, mk), lerp(0.96, 0.93, mk), lerp(1.0, 0.9, mk), 1)
    WB.inputs['Transmission Weight'].default_value = lerp(1.0, 0.15, mk)
    WB.inputs['Subsurface Weight'].default_value = lerp(0.0, 0.8, mk)
    WB.inputs['Roughness'].default_value = lerp(0.02, 0.25, mk)
    sc.render.filepath = os.path.join(OUT, 's%02d.png' % f); bpy.ops.render.render(write_still=True)
print('DONE')
