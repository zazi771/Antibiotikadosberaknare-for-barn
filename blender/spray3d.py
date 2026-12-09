"""Fluorspray (natriumfluorid munhålelösning 0,02 %): vit HDPE-flaska 100 ml med spraypump.
Bildsekvens: pumpen trycks ned och en dimma sprutas ut åt höger, pumpen går tillbaka.
Generisk förpackning utan märkeslogga.
Körs: python spray3d.py -- OUT SAMPLES NF [frame]"""
import bpy, bmesh, math, sys, os, json, random
from mathutils import Vector
A = sys.argv[sys.argv.index('--')+1:]
OUT = A[0]; SAMPLES = int(A[1]); NF = int(A[2]); ONLY = int(A[3]) if len(A) > 3 else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = 1000; sc.render.resolution_y = 640
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 400

def mat(name, base, rough=0.3, trans=0.0, sss=0.0, coat=0.0, metal=0.0, ior=1.5):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Coat Weight'].default_value = coat; b.inputs['Metallic'].default_value = metal
    return m
HDPE = mat('hdpe', (0.93, 0.93, 0.91), rough=0.42, sss=0.25)
PUMP = mat('pump', (0.97, 0.97, 0.96), rough=0.3, coat=0.3)
LABEL = mat('label', (0.98, 0.98, 0.97), rough=0.6)
BLUE = mat('blue', (0.05, 0.32, 0.68), rough=0.45)
GREEN = mat('green', (0.10, 0.55, 0.45), rough=0.45)
INK = mat('ink', (0.18, 0.2, 0.25), rough=0.6)
HOLE = mat('hole', (0.05, 0.05, 0.05), rough=0.8)
# Dimma: ljust blå, utan skuggning (emission + transparens), alfa per droppe via attribut "a"
MIST = bpy.data.materials.new('mist'); MIST.use_nodes = True
nt = MIST.node_tree; nt.nodes.clear()
outp = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
mx = nt.nodes.new('ShaderNodeMixShader'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'a'
em.inputs['Color'].default_value = (0.45, 0.66, 0.95, 1); em.inputs['Strength'].default_value = 1.3
nt.links.new(at.outputs['Fac'], mx.inputs['Fac']); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], outp.inputs['Surface'])

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def bevel(o, w, seg=4):
    m = o.modifiers.new('bev', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; return o
def cyl(r, z0, z1, m, verts=96, loc=(0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=z1-z0, location=(loc[0], loc[1], (z0+z1)/2))
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def band(r, z, w, m, front_w, cx=0.0):
    """tryckt rad/fält på etiketten, bara på framsidan (mot kameran, -Y)"""
    o = cyl(r, z - w/2, z + w/2, m, verts=160)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, -r, z)); cut = bpy.context.object; cut.scale = (front_w, r * 1.2, w * 2)
    bo = o.modifiers.new('b', 'BOOLEAN'); bo.operation = 'INTERSECT'; bo.object = cut; sel(o); bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut)
    bpy.ops.object.shade_smooth(); return o

# Mått i cm (100 ml HDPE-flaska)
R = 1.95; H = 8.6
body = cyl(R, 0, H, HDPE, verts=128); bevel(body, 0.45, 6)
sh = cyl(1.2, H - 0.2, H + 0.75, HDPE); bevel(sh, 0.3, 5)   # axel
col = cyl(1.3, H + 0.65, H + 1.45, PUMP)                     # skruvlock/krage
bevel(col, 0.08, 3)
for k in range(14):                                          # räfflor på kragen
    a = 2 * math.pi * k / 14
    bpy.ops.mesh.primitive_cube_add(size=1, location=(1.31 * math.cos(a), 1.31 * math.sin(a), H + 1.05)); g = bpy.context.object
    g.scale = (0.08, 0.08, 0.62); g.rotation_euler = (0, 0, a); g.data.materials.append(PUMP)
ring = cyl(0.62, H + 1.45, H + 1.75, PUMP)                   # pumpens hals
# Etikett (generisk): vit med blått fält, grön rand och textrader
lab = cyl(R + 0.015, 1.3, 6.9, LABEL, verts=160)
band(R + 0.03, 5.9, 1.05, BLUE, 3.6)
band(R + 0.03, 1.75, 0.22, GREEN, 3.6)
for z, w, fw, cx in [(3.55, 0.1, 2.6, -0.2), (3.2, 0.1, 2.4, -0.3), (2.85, 0.1, 2.0, -0.5), (2.5, 0.1, 2.5, -0.25)]:
    band(R + 0.035, z, w, INK, fw, cx)

# Text på etiketten (projicerad på flaskan)
def label_text(s, z, size, m, x=-1.35):
    bpy.ops.object.text_add(location=(x, -R - 0.3, z), rotation=(math.pi/2, 0, 0)); t = bpy.context.object
    t.data.body = s; t.data.size = size; t.data.extrude = 0.004; t.data.materials.append(m)
    sel(t); bpy.ops.object.convert(target='MESH')
    sw = t.modifiers.new('sw', 'SHRINKWRAP'); sw.target = lab; sw.wrap_method = 'PROJECT'; sw.use_project_y = True; sw.use_negative_direction = True; sw.use_positive_direction = True; sw.offset = 0.05
    return t
WHITE = mat('white', (1, 1, 1), rough=0.5)
label_text('NaF 0,02 %', 5.72, 0.5, WHITE, x=-1.3)
label_text('Munhålelösning', 4.55, 0.4, INK, x=-1.45)
label_text('Spray · 100 ml', 4.0, 0.32, INK, x=-1.45)

# Pumphuvud (rör sig): stam + aktuator med munstycke åt +X
pump = bpy.data.objects.new('pump', None); sc.collection.objects.link(pump)
stem = cyl(0.22, H + 1.7, H + 2.35, PUMP); stem.parent = pump
act = cyl(0.78, H + 2.25, H + 3.75, PUMP, verts=96); bevel(act, 0.28, 6); act.parent = pump
nz = cyl(0.2, 0, 0.5, PUMP, verts=32); nz.rotation_euler = (0, math.pi/2, 0); nz.location = (0.62, 0, H + 3.15); nz.parent = pump
hole = cyl(0.075, 0, 0.05, HOLE, verts=24); hole.rotation_euler = (0, math.pi/2, 0); hole.location = (0.86, 0, H + 3.15); hole.parent = pump
NOZ = Vector((0.9, 0, H + 3.15))

# Ljus, värld, kamera
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.9, 0.92, 0.95, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
def light(name, loc, energy, size, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = Vector((4, 0, 6)) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o
light('key', (-14, -16, 18), 5200, 10)
light('fill', (16, -12, 8), 1800, 12, (0.9, 0.95, 1))
light('rim', (6, 14, 16), 2600, 6)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 62; tgt = Vector((7.2, 0, 6.2)); cam.location = tgt + Vector((-6, -52, 12))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()

# Dimma: droppar med slumpad riktning i en kon kring +X, lätt uppåt; per bildruta byggs nätet om
random.seed(7)
DROPS = []
# fina droppar + mjuka moln (stora, nästan genomskinliga) som tillsammans ser ut som dimma
for kind, n, rr, aa in [('d', 1300, (0.011, 0.03), 0.5), ('c', 380, (0.3, 0.6), 0.03)]:
    for i in range(n):
        born = random.uniform(0.0, 1.0)                   # när i sprutfasen droppen lämnar munstycket
        ang = random.gauss(0, 0.13 if kind == 'd' else 0.09); el = random.gauss(0.02, 0.11 if kind == 'd' else 0.08)
        d = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el)))
        DROPS.append((born, d, random.uniform(0.7, 1.3), random.uniform(*rr), aa))
mo = bpy.data.objects.new('mist', bpy.data.meshes.new('mist')); sc.collection.objects.link(mo); mo.data.materials.append(MIST)

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def press_at(q):
    """pumpens nedtryckning 0..1 vid normaliserad tid q"""
    return ease((q - 0.12) / 0.12) * (1 - ease((q - 0.58) / 0.16))
SPR0, SPR1 = 0.2, 0.46                                      # sprutfas
def build_mist(q):
    bm = bmesh.new(); al = bm.loops.layers.float.new('a')
    for born, d, sp, r, a0 in DROPS:
        tb = SPR0 + born * (SPR1 - SPR0)
        age = q - tb
        if age <= 0: continue
        dist = 13.5 * sp * (1 - math.exp(-age * 6.5))       # bromsas av luften
        p = NOZ + d * dist + Vector((0, 0, -0.8 * age * age * 4))
        spread = 1 + (2.2 if a0 > 0.5 else 3.0) * age
        a = a0 * (1 - ease(age / 0.55)) * (0.6 + 0.4 * (1 - born)) * ease(dist / 0.8)
        if a < 0.02: continue
        m = bmesh.ops.create_icosphere(bm, subdivisions=1 if a0 > 0.5 else 2, radius=r * spread)
        for v in m['verts']: v.co += p
        for f in {f for v in m['verts'] for f in v.link_faces}:
            for l in f.loops: l[al] = a
    bm.to_mesh(mo.data); bm.free()
    # attributnamnet "a" måste finnas även när nätet är tomt
    if 'a' not in mo.data.attributes: mo.data.attributes.new('a', 'FLOAT', 'CORNER')
    for p in mo.data.polygons: p.use_smooth = True

meta = {'n': NF, 'w': sc.render.resolution_x, 'h': sc.render.resolution_y}
frames = [ONLY] if ONLY is not None else range(NF)
for f in frames:
    q = f / (NF - 1)
    pump.location = (0, 0, -0.55 * press_at(q))
    build_mist(q)
    sc.render.filepath = os.path.join(OUT, 's%02d.png' % f); bpy.ops.render.render(write_still=True)
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'))
print('DONE')
