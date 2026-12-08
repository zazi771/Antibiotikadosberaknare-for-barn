import bpy, math, json, sys, os
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--')+1]
CAP = float(sys.argv[sys.argv.index('--')+2])
SAMPLES = int(sys.argv[sys.argv.index('--')+3]) if len(sys.argv) > sys.argv.index('--')+3 else 96
os.makedirs(OUT, exist_ok=True)
# Geometri (mm). Axel längs X, spetsen till vänster.
SPEC = {1: dict(r=3.4, G=56.0, minor=0.05, lab=0.1, mid=None),
        5: dict(r=7.0, G=60.0, minor=0.2, lab=1, mid=None),
        10: dict(r=8.6, G=66.0, minor=0.5, lab=1, mid=None)}[int(CAP)]
R = SPEC['r']; G = SPEC['G']; WALL = 0.9 if CAP > 1 else 0.7
RI = R - WALL
X0 = 0.0                    # 0 ml-linjen
XE = G + 12.0                # barrelns bakände
TILT = 0.0
YAW = math.radians(30)     # kamerans höjdvinkel

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.cycles.film_transparent_glass = True
sc.cycles.film_transparent_roughness = 0.2
sc.render.resolution_x = 1800
sc.render.resolution_y = 520
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Base Contrast'
sc.cycles.max_bounces = 16; sc.cycles.transmission_bounces = 16; sc.cycles.transparent_max_bounces = 16

def mat(name, base, rough=0.3, trans=0.0, ior=1.45, alpha=1.0, sss=0.0, coat=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = trans
    b.inputs['IOR'].default_value = ior
    b.inputs['Alpha'].default_value = alpha
    b.inputs['Subsurface Weight'].default_value = sss
    b.inputs['Coat Weight'].default_value = coat
    return m

M_BARREL = mat('barrel', (0.97, 0.98, 1.0), rough=0.04, trans=1.0, ior=1.49)
M_PRINT = mat('print', (0.02, 0.02, 0.025), rough=0.5)
M_LIQ = mat('liq', (0.98, 0.36, 0.52), rough=0.08, trans=0.1, ior=1.36, sss=0.5)
M_PLUNG = mat('plunger', (0.50, 0.30, 0.80), rough=0.35, coat=0.3)   # lila: oral spruta
M_RUBBER = mat('rubber', (0.05, 0.05, 0.06), rough=0.45)

def cyl(name, x0, x1, r, m, verts=96, cap=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=x1-x0, location=((x0+x1)/2, 0, 0), rotation=(0, math.pi/2, 0), end_fill_type='NGON' if cap else 'NOTHING')
    o = bpy.context.object; o.name = name; o.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    return o

def bevel(o, w=0.4, seg=4):
    b = o.modifiers.new('bev', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'
    return o

col = {}
def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); col[name] = c; return c
def move(o, c):
    for cc in o.users_collection: cc.objects.unlink(o)
    c.objects.link(o)

cB = coll('barrel'); cL = coll('liquid'); cP = coll('plunger')

# --- Barrel: rör (solidify), spets, fingergrepp ---
tube = cyl('tube', -4.0, XE, R, M_BARREL, cap=False)
s = tube.modifiers.new('sol', 'SOLIDIFY'); s.thickness = WALL; s.offset = -1; s.use_even_offset = True
bevel(tube, 0.25, 3); move(tube, cB)
front = cyl('front', -4.8, -3.4, R, M_BARREL); bevel(front, 0.6, 4); move(front, cB)
nose = cyl('nose', -4.8 - (9 if CAP > 1 else 7), -4.6, max(1.6, R*0.27), M_BARREL); bevel(nose, 0.35, 3); move(nose, cB)
# fingergrepp (rundad platta)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1, depth=1.6, location=(XE+0.8, 0, 0), rotation=(0, math.pi/2, 0))
fl = bpy.context.object; bpy.ops.object.transform_apply(rotation=True); fl.scale = (1, R*1.9, R*1.05); bpy.ops.object.transform_apply(scale=True)
fl.data.materials.append(M_BARREL); bevel(fl, 0.5, 4); bpy.ops.object.shade_smooth(); move(fl, cB)

# --- Tryck: graderingar (böjda remsor på röret) och siffror mot kameran ---
import bmesh
up = Vector((0, math.sin(TILT), math.cos(TILT)))
nvec = Vector((0, -math.cos(TILT), math.sin(TILT)))
def ring_pt(x, phi, rr):
    return Vector((x, -math.cos(phi) * rr, math.sin(phi) * rr))
def arc(x, wdt, p0, p1, rr, name):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); N = 16; vs = []
    for k in range(N + 1):
        ph = p0 + (p1 - p0) * k / N
        vs.append((bm.verts.new(ring_pt(x - wdt/2, ph, rr)), bm.verts.new(ring_pt(x + wdt/2, ph, rr))))
    for k in range(N):
        bm.faces.new((vs[k][0], vs[k][1], vs[k+1][1], vs[k+1][0]))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); cB.objects.link(o); o.data.materials.append(M_PRINT)
    so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.03
    return o
base = TILT + math.radians(4)
n = int(round(CAP / SPEC['minor']))
for i in range(n + 1):
    v = i * SPEC['minor']; x = X0 + G * v / CAP
    major = abs(v / SPEC['lab'] - round(v / SPEC['lab'])) < 1e-6
    half = (not major) and abs((v*2) / SPEC['lab'] - round((v*2) / SPEC['lab'])) < 1e-6
    span = math.radians(62 if major else 44 if half else 30)
    arc(x, 0.24 if major else 0.17, base, base + span, R + 0.02, 't%d' % i)
    if major:
        bpy.ops.object.text_add()
        tx = bpy.context.object; tx.data.body = ('%g' % round(v, 2)).replace('.', ',')
        tx.data.align_x = 'CENTER'; tx.data.align_y = 'TOP'; tx.data.size = 3.0 if CAP > 1 else 2.0; tx.data.extrude = 0.02
        tx.location = ring_pt(x, TILT, R + 0.05) - up * 0.4
        tx.rotation_euler = (math.pi/2 - TILT, 0, 0)
        tx.data.materials.append(M_PRINT); move(tx, cB)
bpy.ops.object.text_add(); tx = bpy.context.object; tx.data.body = 'ml'; tx.data.size = 2.6 if CAP > 1 else 1.9; tx.data.align_x = 'LEFT'; tx.data.align_y = 'TOP'; tx.data.extrude = 0.02
tx.location = ring_pt(X0 + G + 1.8, TILT, R + 0.05) - up * 0.4; tx.rotation_euler = (math.pi/2 - TILT, 0, 0)
tx.data.materials.append(M_PRINT); move(tx, cB)

# --- Vätska: full kolumn 0..CAP (beskärs i webbläsaren) ---
liq = cyl('liq', -3.4, X0 + G, RI - 0.05, M_LIQ); bevel(liq, 0.3, 3); move(liq, cL)
# --- Kolv i nolläge: gummipropp + stång + tumplatta ---
rub = cyl('rubber', X0, X0 + 4.5, RI - 0.02, M_RUBBER); bevel(rub, 0.8, 5); move(rub, cP)
ROD = G + 14
bpy.ops.mesh.primitive_cube_add(size=1, location=(X0 + 4.5 + ROD/2, 0, 0)); r1 = bpy.context.object; r1.scale = (ROD, 1.4, RI*1.7); r1.data.materials.append(M_PLUNG); bevel(r1, 0.3, 3); move(r1, cP)
bpy.ops.mesh.primitive_cube_add(size=1, location=(X0 + 4.5 + ROD/2, 0, 0)); r2 = bpy.context.object; r2.scale = (ROD, RI*1.7, 1.4); r2.data.materials.append(M_PLUNG); bevel(r2, 0.3, 3); move(r2, cP)
th = cyl('thumb', X0 + 4.5 + ROD, X0 + 4.5 + ROD + 2.0, R*1.15, M_PLUNG); bevel(th, 0.6, 4); move(th, cP)
dk = cyl('disc', X0 + 4.5, X0 + 5.5, RI*0.92, M_PLUNG); move(dk, cP)

# --- Ljus: studiobelysning ---
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.75, 0.77, 0.8, 1); bg.inputs['Strength'].default_value = 0.6
def area(name, loc, rot, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); return o
area('key', (20, -60, 90), (math.radians(35), 0, math.radians(10)), 90, 260000)
area('rim', (40, 80, 50), (math.radians(-60), 0, math.radians(180)), 70, 120000, (0.9, 0.95, 1))
area('fill', (-40, -90, 10), (math.radians(85), 0, math.radians(-20)), 120, 60000)
area('top', (40, 0, 120), (0, 0, 0), 200, 90000)

# --- Kamera: ortografisk, lätt uppifrån ---
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
XL = -18.0; XR = X0 + 4.5 + ROD + G + 6   # plats för helt utdragen kolv
cx = (XL + XR) / 2; OS = (XR - XL)
cam.data.ortho_scale = OS*math.cos(YAW) + 2*R*2.6*math.sin(YAW) + 6
D = 300
cam.location = (cx + D*math.sin(YAW), -D*math.cos(YAW), 0)
cam.rotation_euler = (math.pi/2, 0, YAW)
bpy.context.view_layer.update()
from bpy_extras.object_utils import world_to_camera_view
W = sc.render.resolution_x; H = sc.render.resolution_y
a = world_to_camera_view(sc, cam, Vector((X0,0,0))); b = world_to_camera_view(sc, cam, Vector((X0+G,0,0)))
meta = dict(cap=CAP, w=W, h=H, x0=a.x, y0=1-a.y, dx=(b.x-a.x)/CAP, dy=-(b.y-a.y)/CAP)
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'))
print('META', meta)

# --- Rendera lager ---
layers = {'b': cB, 'l': cL, 'p': cP}
for key, c in layers.items():
    for name, cc in col.items():
        cc.hide_render = (cc is not c)
    # skuggor: låt övriga lager kasta skugga men vara osynliga? Enkelt: rendera separat
    sc.render.filepath = os.path.join(OUT, key + '.png')
    bpy.ops.render.render(write_still=True)
print('DONE')
