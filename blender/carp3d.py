import bpy, math, sys, os, json, bmesh
from mathutils import Vector
A = sys.argv[sys.argv.index('--')+1:]
OUT = A[0]; SAMPLES = int(A[1]); ONLY = A[2].split(',') if len(A) > 2 else None
W = int(os.environ.get('W', 1800))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12

def hx(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
def mat(name, base, rough=0.3, metal=0.0, trans=0.0, ior=1.5, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Subsurface Weight'].default_value = sss
    return m
STEEL = mat('steel', (0.86, 0.87, 0.89), 0.16, metal=1.0)
STEEL2 = mat('steel2', (0.8, 0.81, 0.83), 0.32, metal=1.0)
GLASS = mat('glass', (0.92, 0.96, 1.0), 0.04, coat=1.0)
GLASS.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.28
LIQ = mat('liq', hx('#4fb0ff'), 0.08, coat=1.0, sss=0.0)
LIQ.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.78
RUB = mat('rub', hx('#3a3f4a'), 0.55)
CAPM = mat('capm', (0.82, 0.83, 0.86), 0.25, metal=1.0)
SEPT = mat('sept', hx('#d9d4c8'), 0.6)
HUB = mat('hub', hx('#ffcc00'), 0.35, coat=0.4)

COL = []
def link(o, col):
    for c in o.users_collection: c.objects.unlink(o)
    col.objects.link(o); return o
def newcol(n):
    c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
def act(): return bpy.context.object
def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def sm(o, bev=0.0):
    sel(o)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3; b.limit_method = 'ANGLE'
    bpy.ops.object.shade_smooth(); return o
def xcyl(r, x0, x1, m, col, v=64, bev=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=x1 - x0, location=((x0 + x1) / 2, 0, 0), rotation=(0, math.pi / 2, 0))
    o = act(); o.data.materials.append(m); sm(o, bev); return link(o, col)
def xlathe(name, prof, m, col, seg=64):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((x, 0, r)) for x, r in prof]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(1, 0, 0), angle=2 * math.pi, steps=seg)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); col.objects.link(o); o.data.materials.append(m); sm(o); return o

# ---- mått (cm), nålen åt höger ----
CR = 0.43                      # ampullens radie
C0, C1 = -3.2, 3.3             # ampullens bakände (propp) / främre ände (kapsyl)
STOP_L = 0.7
LIQ0, LIQ1 = C0 + STOP_L, 3.0
STROKE = LIQ1 - LIQ0 - 0.55    # proppens slaglängd vid full injektion
ROD_TIP_RET = -3.45            # kolvspetsen i tillbakadraget läge
TIP = 8.6                      # kanylspets

cB = newcol('body'); cR = newcol('rod'); cG = newcol('glass'); cL = newcol('liq'); cS = newcol('stop')
# --- sprutkropp ---
tube = xcyl(0.62, -4.25, 3.75, STEEL, cB, v=96)
s = tube.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.1; s.offset = -1
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.05, 0, 0)); cut = act(); cut.scale = (6.5, 3, 0.86); link(cut, cB)
b = tube.modifiers.new('bo', 'BOOLEAN'); b.object = cut; b.operation = 'DIFFERENCE'; cut.hide_render = True
bv = tube.modifiers.new('bv', 'BEVEL'); bv.width = 0.03; bv.segments = 2; bv.limit_method = 'ANGLE'
# räfflade ringar bak och fram
for x0, x1 in [(-4.35, -3.4), (3.4, 3.95)]:
    r = xcyl(0.66, x0, x1, STEEL2, cB, v=96, bev=0.04)
    for k in range(int((x1 - x0) / 0.1)):
        g = xcyl(0.67, x0 + 0.05 + k * 0.1, x0 + 0.08 + k * 0.1, STEEL, cB, v=96)
# fingergrepp (vingar)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-4.6, 0, 0)); fl = act(); fl.scale = (0.32, 0.9, 3.0); link(fl, cB); fl.data.materials.append(STEEL); sm(fl, 0.13)
xcyl(0.42, -4.95, -4.3, STEEL, cB, bev=0.05)
# främre gänga, nålfäste, kanyl
xlathe('nose', [(3.95, 0.5), (4.2, 0.48), (4.45, 0.36), (4.55, 0.3), (4.55, 0.001)], STEEL, cB)
xlathe('hub', [(4.5, 0.001), (4.5, 0.34), (5.05, 0.34), (5.25, 0.22), (5.45, 0.12), (5.45, 0.001)], HUB, cB)
xcyl(0.022, 5.4, TIP, STEEL, cB, v=16)
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.022, radius2=0.002, depth=0.12, location=(TIP + 0.05, 0, 0), rotation=(0, math.pi / 2, 0)); cn = act(); cn.data.materials.append(STEEL); link(cn, cB)
# --- kolvstång med tumring (renderas i tillbakadraget läge) ---
xcyl(0.11, ROD_TIP_RET - 6.9, ROD_TIP_RET, STEEL, cR, v=32)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.15, radius2=0.03, depth=0.28, location=(ROD_TIP_RET + 0.05, 0, 0), rotation=(0, math.pi / 2, 0)); hp = act(); hp.data.materials.append(STEEL); link(hp, cR); sm(hp)
xcyl(0.2, ROD_TIP_RET - 7.1, ROD_TIP_RET - 6.8, STEEL, cR, bev=0.04)
bpy.ops.mesh.primitive_torus_add(major_radius=0.78, minor_radius=0.17, location=(ROD_TIP_RET - 7.92, 0, 0), rotation=(math.pi / 2, 0, 0), major_segments=96, minor_segments=24)
ring = act(); ring.data.materials.append(STEEL); sm(ring); link(ring, cR)
# --- ampull: glas + kapsyl + etikettband (färg per sort) ---
gl = xcyl(CR, C0, C1 - 0.35, GLASS, cG, v=64); s = gl.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.04; s.offset = -1
xlathe('neck', [(C1 - 0.36, CR), (C1 - 0.25, CR * 0.82), (C1 - 0.2, CR * 0.82)], GLASS, cG)
cap = xlathe('cap', [(C1 - 0.3, 0.001), (C1 - 0.3, CR * 0.95), (C1, CR * 0.95), (C1 + 0.02, CR * 0.75), (C1 + 0.02, 0.001)], CAPM, cG)
xcyl(CR * 0.55, C1 + 0.0, C1 + 0.03, SEPT, cG, v=32)
BAND = mat('band', (1, 0, 0), 0.35, coat=0.3)
band = xcyl(CR + 0.006, C1 - 1.1, C1 - 0.75, BAND, cG, v=64)
# vätska
LQ = xcyl(CR - 0.045, LIQ0, LIQ1, LIQ, cL, v=48)
xlathe('liqneck', [(LIQ1, CR - 0.045), (C1 - 0.25, CR * 0.78), (C1 - 0.2, 0.001)], LIQ, cL)
# propp
xlathe('stop', [(C0 + 0.02, 0.001), (C0 + 0.02, CR - 0.06), (C0 + 0.08, CR - 0.04), (C0 + 0.22, CR - 0.04), (C0 + 0.27, CR - 0.06), (C0 + 0.33, CR - 0.04), (C0 + 0.47, CR - 0.04), (C0 + 0.52, CR - 0.06), (C0 + 0.58, CR - 0.04), (C0 + STOP_L - 0.04, CR - 0.04), (C0 + STOP_L, CR - 0.08), (C0 + STOP_L, 0.001)], RUB, cS)

# --- ljus och värld (studio med reflexpaneler) ---
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); ramp = nt.nodes.new('ShaderNodeValToRGB')
nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], ramp.inputs['Fac'])
ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.12, 0.13, 0.15, 1)
ramp.color_ramp.elements[1].position = 0.62; ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
nt.links.new(ramp.outputs['Color'], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.9
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
def area(name, loc, sx, sy, energy):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = energy
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    c = o.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
area('top', (0, -3, 9), 22, 2.2, 2600)
area('front', (-2, -12, 1.5), 26, 1.2, 900)
area('low', (2, -8, -6), 20, 1.6, 500)
# kamera: ortografisk i 3/4-vy; alla positioner längs axeln exporteras som bildkoordinater
from bpy_extras.object_utils import world_to_camera_view
d = Vector((-0.5, -1.0, 0.55)).normalized()
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.location = d * 60; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
bpy.context.view_layer.update()
objs = [o for o in sc.objects if o.type == 'MESH' and not o.hide_render]
pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
iv = cam.matrix_world.inverted(); pr = [iv @ p for p in pts]
x0 = min(p.x for p in pr); x1 = max(p.x for p in pr); y0 = min(p.y for p in pr); y1 = max(p.y for p in pr)
pad = 0.04 * (x1 - x0)
cam.location = cam.matrix_world @ Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
cam.data.ortho_scale = (x1 - x0) + 2 * pad
H = int(W * ((y1 - y0) + 2 * pad + 1.2) / ((x1 - x0) + 2 * pad)) // 2 * 2
sc.render.resolution_x = W; sc.render.resolution_y = H; cam.data.sensor_fit = 'HORIZONTAL'
bpy.context.view_layer.update()
def P(x):
    v = world_to_camera_view(sc, cam, Vector((x, 0, 0))); return [round(v.x, 5), round(1 - v.y, 5)]
p0, p1 = P(0), P(1)
meta = dict(w=W, h=H, ax=[round(p1[0] - p0[0], 6), round(p1[1] - p0[1], 6)], p0=p0,
            cm=dict(c0=C0, c1=C1, liq0=LIQ0, liq1=LIQ1, tipRet=ROD_TIP_RET, tip=TIP + 0.1), stroke=round(STROKE, 4))
json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'))

LAYERS = {'body': [cB], 'rod': [cR], 'liq': [cL], 'stop': [cS]}
COLS = {'lido': '#c8102e', 'arti': '#1f6fd1', 'artif': '#123a7a', 'prilo': '#1e8a3a', 'mepi': '#9a6a2e'}
def show(cols):
    for c in [cB, cR, cG, cL, cS]:
        c.hide_render = c not in cols
for name, cols in LAYERS.items():
    if ONLY and name not in ONLY: continue
    show(cols); sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
for k, h in COLS.items():
    if ONLY and k not in ONLY: continue
    BAND.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*hx(h), 1)
    show([cG]); sc.render.filepath = os.path.join(OUT, 'g_' + k + '.png'); bpy.ops.render.render(write_still=True)
# förhandsbild: allt ihop
if not ONLY or 'all' in ONLY:
    BAND.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*hx(COLS['arti']), 1)
    show([cB, cR, cG, cL, cS]); sc.render.filepath = os.path.join(OUT, 'all.png'); bpy.ops.render.render(write_still=True)
print('DONE')
