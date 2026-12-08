import bpy, math, sys, os, json
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--')+1:]
OUT = A[0]; SAMPLES = int(A[1]); NF = int(A[2]); ONLY = A[3] if len(A) > 3 else 'all'
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = 1200; sc.render.resolution_y = 548
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12

def mat(name, base, rough=0.3, trans=0.0, ior=1.5, sss=0.0, coat=0.0, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Coat Weight'].default_value = coat; b.inputs['Metallic'].default_value = metal
    return m
AMBER = mat('amber', (0.62, 0.26, 0.04), rough=0.12, trans=0.92, ior=1.5)
LABEL = mat('label', (0.95, 0.95, 0.93), rough=0.55)
BLUE = mat('blue', (0.0, 0.33, 0.75), rough=0.4)
INK = mat('ink', (0.25, 0.25, 0.28), rough=0.6)
PILL = mat('pill', (0.93, 0.93, 0.9), rough=0.55, sss=0.15)
CAPA = mat('capa', (0.85, 0.12, 0.12), rough=0.25, coat=0.4)
CAPB = mat('capb', (0.95, 0.93, 0.88), rough=0.25, coat=0.4)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def bevel(o, w, seg=4):
    b = o.modifiers.new('bev', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; return o
def cyl(r, z0, z1, m, verts=96, x=0, y=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=z1-z0, location=(x, y, (z0+z1)/2))
    o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

root = bpy.data.objects.new('bottle', None); sc.collection.objects.link(root)
def parent(o): o.parent = root
R = 2.2; H = 7.2
# flaska: rundad cylinder, ihålig (solidify)
body = cyl(R, 0, H, AMBER); bevel(body, 0.5, 6)
sel(body); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
s = body.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.14; s.offset = -1
parent(body)
neck = cyl(1.55, H - 0.1, H + 0.9, AMBER); s = neck.modifiers.new('sol', 'SOLIDIFY'); s.thickness = 0.14; s.offset = -1; bevel(neck, 0.08, 3); parent(neck)
for k in range(3):
    t = cyl(1.62, H + 0.15 + k*0.25, H + 0.27 + k*0.25, AMBER); bevel(t, 0.04, 2); parent(t)
lab = cyl(R + 0.02, 1.4, 5.6, LABEL, verts=128); parent(lab)
b1 = cyl(R + 0.03, 4.75, 5.35, BLUE, verts=128); parent(b1)
for k, (z, w) in enumerate([(3.9, 0.12), (3.45, 0.08), (3.05, 0.08), (2.65, 0.08), (2.2, 0.08)]):
    # tryckta rader på etiketten (korta bågar mot kameran)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=R + 0.035, depth=w, location=(0, 0, z))
    o = bpy.context.object; o.data.materials.append(INK)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.object.mode_set(mode='OBJECT')
    # behåll bara framsidan: boolesk skärning med låda
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.3 - k*0.25, -R, z)); cut = bpy.context.object; cut.scale = (2.6 - k*0.5, 2.0, 1); cut.hide_render = True
    bo = o.modifiers.new('b', 'BOOLEAN'); bo.operation = 'INTERSECT'; bo.object = cut; sel(o); bpy.ops.object.modifier_apply(modifier='b'); bpy.data.objects.remove(cut)
    bpy.ops.object.shade_smooth(); parent(o)

def tablet(name, loc=(0, 0, 0), rot=(0, 0, 0), half=False, score=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.55, depth=0.3, location=(0, 0, 0))
    o = bpy.context.object; o.name = name; o.data.materials.append(PILL); bevel(o, 0.13, 6); sel(o); bpy.ops.object.modifier_apply(modifier='bev')
    if score:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.17)); g = bpy.context.object; g.scale = (0.07, 1.4, 0.1)
        bo = o.modifiers.new('g', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = g; sel(o); bpy.ops.object.modifier_apply(modifier='g'); bpy.data.objects.remove(g)
    if half:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0.5 + 0.0, 0, 0)); c = bpy.context.object; c.scale = (1.0, 1.4, 1)
        bo = o.modifiers.new('h', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = c; sel(o); bpy.ops.object.modifier_apply(modifier='h'); bpy.data.objects.remove(c)
    bpy.ops.object.shade_smooth(); o.data.shade_auto_smooth(angle=math.radians(35)) if hasattr(o.data, 'shade_auto_smooth') else None
    o.location = loc; o.rotation_euler = rot
    return o
def capsule(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    parts = []
    for m, sgn, ln in [(CAPA, -1, 0.62), (CAPB, 1, 0.52)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.34 if sgn < 0 else 0.33, depth=ln, location=(sgn*ln/2, 0, 0), rotation=(0, math.pi/2, 0))
        c = bpy.context.object; c.data.materials.append(m); bpy.ops.object.transform_apply(rotation=True)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.34 if sgn < 0 else 0.33, location=(sgn*ln, 0, 0))
        e = bpy.context.object; e.data.materials.append(m)
        sel(c); e.select_set(True); bpy.ops.object.join(); bpy.ops.object.shade_smooth(); parts.append(bpy.context.object)
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    o = bpy.context.object; o.name = name; o.location = loc; o.rotation_euler = rot
    return o
# några tabletter inne i flaskan
import random; random.seed(3)
for k in range(9):
    t = tablet('in%d' % k, (random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2), 0.35 + k*0.28), (random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(0, 3)))
    t.parent = root

# skuggfångare
bpy.ops.mesh.primitive_plane_add(size=300); pl = bpy.context.object; pl.is_shadow_catcher = True

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.9, 0.91, 0.94, 1); bg.inputs['Strength'].default_value = 0.45
tgt = bpy.data.objects.new('tgt', None); tgt.location = (-9.0, -1.0, 2.2); sc.collection.objects.link(tgt)
def area(name, loc, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    c = o.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
area('key', (-14, -18, 26), 18, 9000)
area('rim', (6, 22, 16), 14, 5000, (0.95, 0.97, 1))
area('fill', (14, -24, 8), 24, 2500)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 58; cam.location = (-9.0, -41, 25)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view

PIV = Vector((-R + 0.35, 0, 0))   # vippar kring nedre vänstra kanten
AMAX = math.radians(104)
meta = {'frames': NF, 'w': sc.render.resolution_x, 'h': sc.render.resolution_y}
def pose(a):
    # rotation kring Y genom PIV (vänster = negativ x)
    M = Matrix.Translation(PIV) @ Matrix.Rotation(a, 4, 'Y').inverted() @ Matrix.Translation(-PIV)
    # rundad kant: lyft lite så botten rullar
    root.matrix_world = Matrix.Translation((0, 0, 0.35 * math.sin(a))) @ M
def uv(p):
    v = world_to_camera_view(sc, cam, Vector(p)); return [round(v.x, 5), round(1 - v.y, 5)]
pose(AMAX); bpy.context.view_layer.update()
mouth = root.matrix_world @ Vector((0, 0, H + 1.0))
meta['mouth'] = uv(mouth)
# landningsplatser på bordet framför flaskan (vänster)
slots = []
for i in range(10):
    x = mouth.x - 1.6 - (i % 5) * 1.75 + (0.6 if i >= 5 else 0); y = -1.2 - (i // 5) * 1.9 + (0.25 if i % 2 else 0)
    slots.append(uv((x, y, 0.15)))
meta['slots'] = slots
# tablettens storlek i bildens bredd (diameter 1.1 cm vid slot 0)
a = Vector(world_to_camera_view(sc, cam, Vector((mouth.x - 1.6 - 0.55, -1.2, 0.15)))); b = Vector(world_to_camera_view(sc, cam, Vector((mouth.x - 1.6 + 0.55, -1.2, 0.15))))
meta['pill_w'] = round(b.x - a.x, 5)
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w')); print('META', meta)

if ONLY in ('all', 'bottle'):
    for f in range(NF):
        k = f / (NF - 1); e = k * k * (3 - 2 * k)
        pose(AMAX * e); bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(OUT, 'b%02d.png' % f); bpy.ops.render.render(write_still=True)
if ONLY in ('all', 'pills'):
    # tabletter ensamma (utan flaska och utan skugga), sedda med samma kamera vid slot 0
    root.hide_render = True
    for o in root.children_recursive: o.hide_render = True
    pl.hide_render = True
    sc.render.resolution_x = 400; sc.render.resolution_y = 300
    cam.data.shift_x = 0; cam.data.shift_y = 0
    P = Vector((mouth.x - 1.6, -1.2, 0.15))
    tgt.location = P; cam.location = P + Vector((0, -40, 23.5)); cam.data.lens = 58 * 4
    for nm, mk in [('tab', lambda: tablet('T', P, (0, 0, 0.3))), ('half', lambda: tablet('H', P, (0, 0, 0.5), True)), ('cap', lambda: capsule('C', P + Vector((0, 0, 0.19)), (0, 0, 0.25))), ('odt', lambda: tablet('O', P, (0, 0, 0.3), score=False))]:
        o = mk(); bpy.context.view_layer.update()
        if nm == 'tab':
            a2 = world_to_camera_view(sc, cam, P - Vector((0.55, 0, 0))); b2 = world_to_camera_view(sc, cam, P + Vector((0.55, 0, 0))); meta['sprite_pw'] = round(b2.x - a2.x, 5); json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w')); print('SPW', meta['sprite_pw'])
        sc.render.filepath = os.path.join(OUT, nm + '.png'); bpy.ops.render.render(write_still=True)
        o.hide_render = True
        for ch in o.children_recursive: ch.hide_render = True
print('DONE')
