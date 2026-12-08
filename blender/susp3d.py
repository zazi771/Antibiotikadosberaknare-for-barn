import bpy, math, sys, os, bmesh
from mathutils import Vector, Matrix, Euler
A = sys.argv[sys.argv.index('--')+1:]
OUT = A[0]; SAMPLES = int(A[1]); NF = int(A[2]); FR = [int(x) for x in A[3].split(',')] if len(A) > 3 else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
sc.render.resolution_x = int(os.environ.get("RX",800)); sc.render.resolution_y = int(os.environ.get("RX",800))*9//8
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
sc.cycles.max_bounces = 12; sc.cycles.transmission_bounces = 12

def mat(name, base, rough=0.3, trans=0.0, ior=1.5, sss=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Coat Weight'].default_value = coat
    return m, b
GLASS, _ = mat('glass', (0.93, 0.72, 0.48), rough=0.05, trans=1.0, ior=1.5)
CLEAR, _ = mat('clear', (0.97, 0.98, 1.0), rough=0.05, trans=1.0, ior=1.46)
WAT, WB = mat('liq', (0.93, 0.96, 1.0), rough=0.03, trans=1.0, ior=1.33)
POW, _ = mat('powder', (0.98, 0.96, 0.92), rough=0.95, sss=0.2)
MILK, _ = mat('milk', (0.98, 0.95, 0.9), rough=0.25, sss=0.6)
CAPM, _ = mat('cap', (0.97, 0.97, 0.97), rough=0.4, coat=0.2)
LAB, _ = mat('label', (0.97, 0.97, 0.96), rough=0.5)
BAND, _ = mat('band', (0.0, 0.36, 0.78), rough=0.4)
INK, _ = mat('ink', (0.15, 0.15, 0.17), rough=0.6)
PLU, _ = mat('plunger', (0.55, 0.45, 0.85), rough=0.35, coat=0.3)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def lathe(name, prof, m, seg=96, solid=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=seg)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.data.materials.append(m); sel(o); bpy.ops.object.shade_smooth()
    if solid: s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = solid; s.offset = -1
    return o
def cyl(r, d, loc, m, v=64):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc); o = bpy.context.object
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o

# --- flaska (cm): kropp r=2, höjd 5.6, axel, hals r=0.85 ---
R, H = 2.0, 5.6
prof = [(0.001, 0), (R - 0.25, 0), (R - 0.05, 0.08), (R, 0.35), (R, H), (R - 0.15, H + 0.45), (1.3, H + 0.95), (0.95, H + 1.2), (0.85, H + 1.35), (0.85, H + 2.1), (0.8, H + 2.15)]
bottle = lathe('bottle', prof, GLASS, solid=0.09)
piv = bpy.data.objects.new('piv', None); sc.collection.objects.link(piv); bottle.parent = piv
NECK = H + 2.15
# etikett (bakre halvan, så innehållet syns framifrån)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R + 0.012, depth=2.4, location=(0, 0, 1.6), end_fill_type='NOTHING'); lab = bpy.context.object
bm = bmesh.new(); bm.from_mesh(lab.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < 0.35], context='FACES'); bm.to_mesh(lab.data); bm.free()
lab.data.materials.append(LAB); bpy.ops.object.shade_smooth(); lab.parent = piv
s = lab.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.01
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R + 0.02, depth=0.4, location=(0, 0, 2.3), end_fill_type='NOTHING'); bd = bpy.context.object
bm = bmesh.new(); bm.from_mesh(bd.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y < 0.4], context='FACES'); bm.to_mesh(bd.data); bm.free()
bd.data.materials.append(BAND); bpy.ops.object.shade_smooth(); bd.parent = piv
# påfyllningsstreck (fram)
MARK = 4.5
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=R + 0.015, depth=0.05, location=(0, 0, MARK), end_fill_type='NOTHING'); mk = bpy.context.object
bm = bmesh.new(); bm.from_mesh(mk.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > -0.9 or abs(f.calc_center_median().x) > 0.9], context='FACES'); bm.to_mesh(mk.data); bm.free()
mk.data.materials.append(INK); mk.parent = piv
s = mk.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.02
# innehåll
RI = R - 0.11
POWH = 1.9
powd = cyl(RI, POWH, (0, 0, 0.1 + POWH / 2), POW); powd.parent = piv
liq = cyl(RI, 1, (0, 0, 0), WAT); liq.parent = piv
# lock
cap = lathe('cap', [(0.001, 0.75), (0.95, 0.75), (1.0, 0.7), (1.02, 0.05), (0.98, 0), (0.88, 0), (0.88, 0.65), (0.001, 0.65)], CAPM)
for k in range(48):
    a = 2 * math.pi * k / 48
    bpy.ops.mesh.primitive_cube_add(size=1, location=(1.02 * math.cos(a), 1.02 * math.sin(a), 0.38), rotation=(0, 0, a)); o = bpy.context.object
    o.scale = (0.04, 0.05, 0.55); o.data.materials.append(CAPM); o.parent = cap

# --- mätbägare med vatten ---
cup = lathe('cup', [(0.001, 0), (1.05, 0), (1.12, 0.05), (1.4, 2.6), (1.45, 2.65)], CLEAR, solid=0.06)
cw = cyl(1.0, 1, (0, 0, 0), WAT); cw.parent = cup
stream = cyl(0.13, 1, (0, 0, 0), WAT, v=24)

# --- doseringsspruta 5 ml ---
SR, SL = 0.38, 6.0
syr = bpy.data.objects.new('syr', None); sc.collection.objects.link(syr)
barrel = lathe('barrel', [(0.12, -0.6), (0.14, -0.6), (0.14, 0), (SR, 0.05), (SR, SL), (0.7, SL), (0.7, SL + 0.08), (SR - 0.03, SL + 0.08)], CLEAR, solid=0.03); barrel.parent = syr
for k in range(11):
    z = 0.3 + k * 0.5
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -SR - 0.005, z)); o = bpy.context.object
    o.scale = (0.2 if k % 2 else 0.32, 0.01, 0.025); o.data.materials.append(INK); o.parent = syr
sliq = cyl(SR - 0.04, 1, (0, 0, 0), MILK, v=48); sliq.parent = syr
plg = bpy.data.objects.new('plg', None); sc.collection.objects.link(plg); plg.parent = syr
o = cyl(SR - 0.035, 0.25, (0, 0, 0.12), PLU, v=48); o.parent = plg
o = cyl(0.12, SL + 0.6, (0, 0, (SL + 0.6) / 2 + 0.2), PLU, v=24); o.parent = plg
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (SL + 0.6) / 2 + 0.2)); o = bpy.context.object; o.scale = (0.5, 0.06, SL + 0.4); o.data.materials.append(PLU); o.parent = plg
o = cyl(0.55, 0.12, (0, 0, SL + 0.85), PLU, v=48); o.parent = plg

# skuggfångare, ljus, kamera
bpy.ops.mesh.primitive_plane_add(size=200); pl = bpy.context.object; pl.is_shadow_catcher = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.9, 0.92, 0.95, 1); bg.inputs['Strength'].default_value = 0.5
tgt = bpy.data.objects.new('tgt', None); tgt.location = (0.6, 0, 7.6); sc.collection.objects.link(tgt)
def area(name, loc, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    c = o.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
area('key', (-12, -14, 22), 22, 5600)
area('rim', (6, 16, 12), 10, 3400, (0.95, 0.97, 1))
area('fill', (12, -18, 8), 18, 1600)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50; cam.location = (0.6, -40, 15.0)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'

def ease(a, b, f):
    k = min(1, max(0, (f - a) / (b - a))); return k * k * (3 - 2 * k)
def lerp(a, b, k): return a + (b - a) * k
def setcyl(o, z0, z1):
    h = max(z1 - z0, 0.001); o.location.z = (z0 + z1) / 2; o.scale.z = h; o.hide_render = z1 - z0 < 0.01
CAP_ON = Vector((0, 0, NECK - 0.68)); CAP_OFF = Vector((3.6, -0.6, 0.0))
LIQ_TOP0 = 0.1 + POWH
SYR_UP = Vector((0, 0, NECK + 3.5)); SYR_IN = Vector((0, 0, 3.4))
for f in range(NF):
    if FR and f not in FR: continue
    # 0–5 lock av | 5–9 bägare in | 9–18 häll till strecket | 18–21 bägare ut | 21–24 lock på
    # 24–31 skaka | 31–34 lock av | 34–38 spruta ner | 38–44 dra upp kolven | 44–NF spruta upp
    off1 = ease(0, 5, f); on1 = ease(21, 24, f); off2 = ease(31, 34, f)
    k = off1 * (1 - on1) + off2
    kk = min(k, 1)
    rise = ease(0, 0.35, kk); side = ease(0.3, 0.75, kk); dn = ease(0.7, 1.0, kk)
    cap.location = Vector((CAP_ON.x + (CAP_OFF.x - CAP_ON.x) * side, CAP_OFF.y * side, CAP_ON.z + 1.5 * rise - (CAP_ON.z + 1.5 - CAP_OFF.z) * dn))
    cap.rotation_euler = Euler((math.radians(-90 * min(k, 1)) * 0, 0, -k * 6.0))
    # skakning
    sh = ease(24, 25.5, f) * (1 - ease(29.5, 31, f))
    piv.rotation_euler = Euler((math.radians(10 * sh * math.sin(f * 2.4)), math.radians(14 * sh * math.sin(f * 1.9 + 0.7)), 0))
    piv.location = Vector((0, 0, 0.6 * sh * abs(math.sin(f * 1.2))))
    if 24 <= f < 31:
        bpy.context.view_layer.update(); cap.matrix_world = piv.matrix_world @ Matrix.Translation(CAP_ON)
    # hällning
    cin = ease(5, 9, f) * (1 - ease(18, 21, f)); tilt = ease(8, 11, f) * (1 - ease(17, 19, f))
    cup.hide_render = cin < 0.01; cw.hide_render = cin < 0.01
    cup.rotation_euler = Euler((0, math.radians(-100 * tilt), 0))
    lipL = Vector((-1.45, 0, 2.65))
    bpy.context.view_layer.update()
    lip_w = cup.rotation_euler.to_matrix() @ lipL
    target = Vector((0.15, 0, NECK + 1.4))
    cup.location = target - lip_w + Vector((6.0 * (1 - cin), 0, 3.0 * (1 - cin)))
    pour = ease(9, 18, f)
    top = lerp(LIQ_TOP0, MARK, pour)
    cwl = lerp(2.0, 0.15, pour)
    setcyl(cw, 0.08, 0.08 + cwl)
    if cin < 0.01: cw.hide_render = True
    if tilt > 0.3:  # vatten i lutande bägare: förenklat, mindre
        cw.scale.x = cw.scale.y = 0.85
    st_on = 9.5 <= f <= 17.5
    stream.hide_render = not st_on
    if st_on:
        bpy.context.view_layer.update(); lw = cup.matrix_world @ lipL
        z0 = top; z1 = lw.z
        stream.location = (lw.x, 0, (z0 + z1) / 2); stream.scale = (1, 1, max(z1 - z0, 0.01))
    # innehåll
    mix = ease(24, 30, f)
    setcyl(liq, 0.1 if mix > 0.5 else LIQ_TOP0 - 0.02, top)
    powd.hide_render = mix > 0.5
    if mix > 0.5: liq.data.materials[0] = MILK
    else: liq.data.materials[0] = WAT
    powd.scale.z = 1
    # spruta
    din = ease(34, 38, f); lift = ease(44, 48, f)
    for ch in [syr] + list(syr.children_recursive): ch.hide_render = f < 34
    syr.location = Vector((0, 0, lerp(lerp(NECK + 7, 3.4, din), NECK + 1.0, lift)))
    sdn = 1 if f >= 34 else 0; pull = ease(38, 44, f)
    VOL = 5.0
    sl = 0.05 + pull * VOL
    plg.location.z = sl
    setcyl(sliq, 0.06, sl) if pull > 0.01 else setattr(sliq, 'hide_render', True)
    if sdn < 0.01: sliq.hide_render = True
    drop = 0.25 * pull
    if mix > 0.5: setcyl(liq, 0.1, MARK - drop)
    sc.render.filepath = os.path.join(OUT, 'm%02d.png' % f); bpy.ops.render.render(write_still=True)
print('DONE')
