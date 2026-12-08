import bpy, math, sys, os, bmesh
from mathutils import Vector, Matrix, Euler
A = sys.argv[sys.argv.index('--')+1:]
OUT = A[0]; SAMPLES = int(A[1]); ONLY = A[2].split(',') if len(A) > 2 else None; RES = int(os.environ.get('RES', 384))
os.makedirs(OUT, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.render.film_transparent = True; sc.cycles.film_transparent_glass = True
    sc.render.resolution_x = sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'
    sc.cycles.max_bounces = 10
    return sc

def mat(name, base, rough=0.35, metal=0.0, trans=0.0, ior=1.5, sss=0.0, coat=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Transmission Weight'].default_value = trans; b.inputs['IOR'].default_value = ior
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m

def hx(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)
def act():
    return bpy.context.object
def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def smooth(o, bev=0.0, seg=3, sub=0):
    sel(o)
    if bev: b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'
    if sub: s = o.modifiers.new('s', 'SUBSURF'); s.levels = sub; s.render_levels = sub
    bpy.ops.object.shade_smooth(); return o
def box(sx, sy, sz, loc, m, bev=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = act(); o.scale = (sx, sy, sz)
    sel(o); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(m); return smooth(o, bev)
def cyl(r, d, loc, m, rot=(0, 0, 0), v=48, bev=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); o = act(); o.data.materials.append(m); return smooth(o, bev)
def sph(r, loc, m, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r, location=loc); o = act(); o.scale = scale; o.data.materials.append(m); return smooth(o)
def lathe(name, prof, m, seg=64, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    for a, b in zip(vs, vs[1:]): bm.edges.new((a, b))
    bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * math.pi, steps=seg)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot; o.data.materials.append(m); return smooth(o)

def stage(sc, view=(1.0, -1.5, 0.95), pad=1.18, key=1.0):
    bpy.context.view_layer.update()
    objs = [o for o in sc.objects if o.type == 'MESH' or o.type == 'FONT']
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    c = (mn + mx) / 2; d = Vector(view).normalized()
    bpy.ops.mesh.primitive_plane_add(size=500, location=(0, 0, mn.z)); pl = act(); pl.is_shadow_catcher = True
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.location = c + d * 60
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    # passa in vyn: projicera hörn på kamerans plan
    iv = cam.matrix_world.inverted(); pr = [iv @ p for p in pts] + [iv @ Vector((p.x, p.y, mn.z)) for p in pts]
    w = max(p.x for p in pr) - min(p.x for p in pr); h = max(p.y for p in pr) - min(p.y for p in pr)
    cx = (max(p.x for p in pr) + min(p.x for p in pr)) / 2; cy = (max(p.y for p in pr) + min(p.y for p in pr)) / 2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0)); cam.data.ortho_scale = max(w, h) * pad
    S = max(w, h)
    wo = bpy.data.worlds.new('w'); sc.world = wo; wo.use_nodes = True
    bg = wo.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.92, 0.94, 0.97, 1); bg.inputs['Strength'].default_value = 0.55
    tgt = bpy.data.objects.new('tgt', None); tgt.location = c; sc.collection.objects.link(tgt)
    def area(name, off, size, energy, color=(1, 1, 1)):
        l = bpy.data.lights.new(name, 'AREA'); l.size = size * S; l.energy = energy * S * S * key; l.color = color
        o = bpy.data.objects.new(name, l); o.location = c + Vector(off) * S; sc.collection.objects.link(o)
        k = o.constraints.new('TRACK_TO'); k.target = tgt; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
    area('key', (-1.2, -1.4, 2.2), 1.6, 55)
    area('rim', (1.4, 1.8, 1.2), 1.0, 30, (0.95, 0.97, 1))
    area('fill', (1.8, -1.6, 0.5), 1.4, 14)

def render(sc, name):
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)

# ---------------- ikoner ----------------
def ic_rx(sc):
    W = mat('white', (0.95, 0.95, 0.94), 0.35, sss=0.1, coat=0.2); RED = mat('red', hx('#e0262f'), 0.2, coat=0.8); CW = mat('cw', (0.93, 0.93, 0.9), 0.2, coat=0.8)
    # kapsel
    def caps(loc, rz):
        piv = bpy.data.objects.new('cp', None); sc.collection.objects.link(piv)
        a = cyl(0.5, 1.1, (0, 0, 0.55), RED, v=64); b = sph(0.5, (0, 0, 1.1), RED)
        c = cyl(0.51, 1.1, (0, 0, -0.55), CW, v=64); d = sph(0.51, (0, 0, -1.1), CW)
        for o in (a, b, c, d): o.parent = piv
        piv.rotation_euler = (0, math.pi / 2, rz); piv.location = loc
    caps((0.9, 0.9, 0.5), math.radians(-30))
    # tabletter med skåra
    for loc, rz in [((-1.4, -0.3, 0.22), 0.4), ((0.2, -1.5, 0.22), 1.2)]:
        t = cyl(0.85, 0.44, loc, W, v=64, bev=0.16); t.rotation_euler = (0, 0, rz)
        g = box(1.7, 0.05, 0.06, (loc[0], loc[1], 0.45), mat('gr', (0.75, 0.75, 0.74), 0.5), rot=(0, 0, rz + math.pi / 2))
    stage(sc)

def ic_akut(sc):
    YEL = mat('yel', hx('#f4f4f6'), 0.28, coat=0.7); GRN = mat('grn', hx('#e0103f'), 0.3, coat=0.7)
    GL = mat('glass', (0.03, 0.05, 0.08), 0.05, coat=1.0); TY = mat('tyre', (0.03, 0.03, 0.03), 0.7)
    RIM = mat('rim', (0.7, 0.7, 0.72), 0.25, metal=1.0); BLU = mat('blue', (0.05, 0.25, 1.0), 0.2, emit=(0.1, 0.35, 1.0), es=6)
    WH = mat('wh', (0.95, 0.95, 0.95), 0.3); RL = mat('rl', (0.9, 0.05, 0.03), 0.3, emit=(1, 0.1, 0.05), es=2)
    L, Wd = 6.0, 2.3
    box(3.9, Wd, 2.5, (-0.9, 0, 1.75), YEL, bev=0.12)   # sjukhytt
    box(1.9, Wd - 0.05, 1.5, (1.95, 0, 1.25), YEL, bev=0.12)  # motorhuv/hytt nedre
    # hytt övre med lutande vindruta
    bm = bmesh.new()
    pts = [(1.0, -Wd / 2 + 0.03, 2.0), (2.4, -Wd / 2 + 0.03, 2.0), (1.5, -Wd / 2 + 0.03, 2.95), (1.0, -Wd / 2 + 0.03, 2.95)]
    vs = [bm.verts.new(p) for p in pts]; f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, Wd - 0.06, 0), verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('cab'); bm.to_mesh(me); cab = bpy.data.objects.new('cab', me); sc.collection.objects.link(cab); cab.data.materials.append(YEL); smooth(cab, 0.06)
    # vindruta
    ws = box(0.06, Wd - 0.25, 1.05, (1.98, 0, 2.47), GL, rot=(0, math.radians(-43), 0))
    box(0.75, 0.04, 0.6, (1.55, -Wd / 2 - 0.01, 2.4), GL)  # sidoruta
    box(1.0, 0.04, 0.6, (-0.3, -Wd / 2 - 0.01, 2.45), GL)
    # Battenburg-rutor (grön/gul) i två rader längs sidan och fram
    n = 10; cw = 3.8 / n
    for row in range(2):
        for k in range(n):
            m = GRN if (k + row) % 2 == 0 else YEL
            box(cw, 0.03, 0.34, (-2.8 + cw / 2 + k * cw, -Wd / 2 - 0.02, 1.0 + row * 0.34), m)
    for k in range(5):
        box(0.35, 0.03, 0.34, (1.15 + k * 0.36, -Wd / 2 - 0.02, 1.0 + (k % 2) * 0.34), GRN if k % 2 == 0 else YEL)
    box(0.03, Wd - 0.2, 0.3, (2.92, 0, 1.0), GRN)
    # blåljus
    box(0.35, Wd - 0.3, 0.16, (1.25, 0, 3.05), BLU, bev=0.05)
    for y in (-0.8, 0.8): box(0.25, 0.3, 0.2, (-2.75, y, 3.1), BLU, bev=0.05)
    box(0.05, 0.45, 0.2, (2.92, -0.85, 1.55), WH); box(0.05, 0.45, 0.2, (2.92, 0.85, 1.55), WH)  # strålkastare
    box(0.05, 0.25, 0.5, (-2.88, -0.9, 1.3), RL); box(0.05, 0.25, 0.5, (-2.88, 0.9, 1.3), RL)
    for x in (-1.9, 1.9):
        for y in (-Wd / 2 + 0.1, Wd / 2 - 0.1):
            cyl(0.5, 0.36, (x, y, 0.5), TY, rot=(math.pi / 2, 0, 0), v=48, bev=0.08)
            cyl(0.28, 0.38, (x, y, 0.5), RIM, rot=(math.pi / 2, 0, 0), v=32)
    stage(sc, view=(1.15, -1.5, 0.7))

def ic_blod(sc):
    R = mat('blood', hx('#c8001e'), 0.06, sss=0.15, coat=1.0)
    prof = []
    for i in range(41):
        t = i / 40; z = t * 3.2
        r = 1.0 * math.sin(math.acos(1 - min(t, 0.5) * 2)) if t < 0.5 else 1.0 * (1 - (t - 0.5) / 0.5) ** 1.35 * (1 + 0.4 * (t - 0.5))
        prof.append((max(r, 0.002), z))
    prof[0] = (0.001, 0); prof[-1] = (0.001, 3.2)
    o = lathe('drop', prof, R, loc=(0, 0, 0)); smooth(o, sub=1)
    stage(sc, view=(0.6, -1.6, 0.5))

def ic_la(sc):
    CR = mat('chrome', (0.85, 0.86, 0.88), 0.14, metal=1.0); GL = mat('glass', (0.96, 0.98, 1.0), 0.03, trans=1.0)
    LIQ = mat('liq', hx('#7cc4ff'), 0.05, trans=0.6, ior=1.33, sss=0.2); RUB = mat('rub', hx('#0a6fe0'), 0.45); ALU = mat('alu', hx('#0a6fe0'), 0.3, metal=0.6)
    piv = bpy.data.objects.new('p', None); sc.collection.objects.link(piv)
    parts = []
    # cylinder med fönster: två halvskal (övre/undre) av rör
    for z0, ln in [(0, 3.6)]:
        tube = cyl(0.36, ln, (0, 0, ln / 2), CR, v=64); s = tube.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.05
        cut = box(0.9, 0.4, 2.6, (0, -0.4, 1.8), CR)
        b = tube.modifiers.new('bo', 'BOOLEAN'); b.object = cut; b.operation = 'DIFFERENCE'; cut.hide_render = True; cut.hide_viewport = True
        parts.append(tube)
    car = cyl(0.29, 2.7, (0, 0, 1.75), GL, v=48); parts.append(car)
    parts.append(cyl(0.27, 2.0, (0, 0, 1.6), LIQ, v=48))
    parts.append(cyl(0.285, 0.25, (0, 0, 2.95), RUB, v=48))
    parts.append(cyl(0.3, 0.2, (0, 0, 0.3), ALU, v=48))
    # främre gänga + kanylfäste + kanyl
    parts.append(cyl(0.3, 0.45, (0, 0, -0.2), CR, v=48, bev=0.04))
    parts.append(cyl(0.18, 0.5, (0, 0, -0.6), mat('hub', hx('#0a6fe0'), 0.35), v=32))
    parts.append(cyl(0.025, 2.4, (0, 0, -2.0), CR, v=12))
    # bakre del, fingergrepp, kolvstång, tumring
    parts.append(cyl(0.38, 0.4, (0, 0, 3.75), CR, v=64, bev=0.04))
    fl = box(1.6, 0.5, 0.14, (0, 0, 4.0), CR, bev=0.06); parts.append(fl)
    parts.append(cyl(0.07, 1.6, (0, 0, 4.7), CR, v=24))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.09, location=(0, 0, 5.85), rotation=(math.pi / 2, 0, 0)); tr = act(); tr.data.materials.append(CR); smooth(tr); parts.append(tr)
    for o in parts: o.parent = piv
    piv.scale = (1.7, 1.7, 1.0); piv.rotation_euler = (0, math.radians(90), math.radians(-28)); piv.location = (0, 0, 0.8)
    stage(sc, view=(0.5, -1.6, 1.1))

def ic_mun(sc):
    WH = mat('wh', (0.95, 0.95, 0.96), 0.3, coat=0.4); BL = mat('bl', hx('#1fa84f'), 0.25, coat=0.6)
    BR = mat('brist', (0.92, 0.95, 1.0), 0.5, sss=0.2); BR2 = mat('brist2', hx('#5ee08a'), 0.5)
    MW = mat('mw', hx('#1fa84f'), 0.05, trans=0.55, ior=1.34, sss=0.2); BOT = mat('bot', (0.96, 0.98, 1.0), 0.05, trans=1.0)
    PILL = mat('ft', (0.96, 0.93, 0.98), 0.45, sss=0.1); CAP = mat('cap', hx('#1fa84f'), 0.3, coat=0.4)
    # munskölj: flaska
    lathe('bottle', [(0.001, 0), (0.85, 0), (0.95, 0.1), (0.95, 2.6), (0.6, 3.2), (0.4, 3.35), (0.4, 3.6)], BOT, loc=(0.9, 1.0, 0))
    lathe('liq', [(0.001, 0.08), (0.88, 0.08), (0.88, 2.5)], MW, loc=(0.9, 1.0, 0))
    cyl(0.48, 0.55, (0.9, 1.0, 3.85), CAP, v=48, bev=0.05)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.965, depth=1.0, location=(0.9, 1.0, 1.35), end_fill_type='NOTHING'); lb = act()
    bm = bmesh.new(); bm.from_mesh(lb.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_center_median().y > -0.2], context='FACES'); bm.to_mesh(lb.data); bm.free()
    lb.data.materials.append(WH); smooth(lb)
    # tandborste liggande framför
    tb = bpy.data.objects.new('tb', None); sc.collection.objects.link(tb)
    h = box(4.2, 0.36, 0.2, (0, 0, 0), BL, bev=0.09); h.parent = tb
    nk = box(1.2, 0.22, 0.14, (2.6, 0, 0.02), BL, bev=0.06); nk.parent = tb
    hd = box(0.95, 0.38, 0.14, (3.55, 0, 0.04), BL, bev=0.06); hd.parent = tb
    gr = box(1.6, 0.42, 0.24, (-0.6, 0, 0.02), WH, bev=0.1); gr.parent = tb
    for i in range(6):
        for j in range(3):
            b = cyl(0.055, 0.42, (3.18 + i * 0.15, -0.12 + j * 0.12, 0.32), BR if (i + j) % 2 else BR2, v=10); b.parent = tb
    tb.scale = (1.2, 2.1, 2.1); tb.rotation_euler = (0, 0, math.radians(18)); tb.location = (-2.0, -1.3, 0.18)
    # fluortabletter
    for k, (x, y) in enumerate([(1.9, -0.9), (2.6, -0.5), (2.2, -0.1)]):
        cyl(0.34, 0.18, (x, y, 0.07), PILL, v=40, bev=0.05)
    stage(sc, view=(0.8, -1.6, 1.0))

def ic_sed(sc):
    BODY = mat('body', (0.95, 0.95, 0.96), 0.28, coat=0.5); TOP = mat('top', hx('#5243d6'), 0.25, coat=0.6)
    SCR = mat('scr', (0.01, 0.01, 0.02), 0.05, coat=1.0); GRN = mat('dig', hx('#ffcc00'), 0.3, emit=hx('#ffcc00'), es=8)
    RED = mat('red', (1.0, 0.2, 0.25), 0.3, emit=(1.0, 0.25, 0.3), es=6); GRAY = mat('gray', (0.55, 0.56, 0.6), 0.4)
    # nedre del
    box(3.0, 1.9, 0.9, (0, 0, 0.45), BODY, bev=0.4); box(2.9, 1.8, 0.1, (0, 0, 1.0), GRAY, bev=0.04)
    # övre del (blå) med skärm
    box(3.0, 1.9, 0.85, (0.05, 0, 1.5), TOP, bev=0.38)
    box(1.6, 1.15, 0.05, (0.2, 0, 1.94), SCR, bev=0.04)
    bpy.ops.object.text_add(location=(-0.45, -0.05, 1.975)); tx = act(); tx.data.body = '98'; tx.data.size = 0.62; tx.data.extrude = 0.004; tx.data.align_x = 'CENTER'; tx.data.align_y = 'CENTER'; tx.data.materials.append(GRN)
    bpy.ops.object.text_add(location=(0.62, -0.1, 1.975)); tx = act(); tx.data.body = '72'; tx.data.size = 0.38; tx.data.extrude = 0.004; tx.data.align_x = 'CENTER'; tx.data.align_y = 'CENTER'; tx.data.materials.append(GRN)
    bpy.ops.object.text_add(location=(0.62, 0.3, 1.975)); tx = act(); tx.data.body = '♥'; tx.data.size = 0.22; tx.data.align_x = 'CENTER'; tx.data.materials.append(RED)
    # knapp och fingeröppning
    cyl(0.16, 0.08, (-1.15, 0, 1.94), GRAY, v=32)
    box(0.2, 1.3, 0.36, (-1.5, 0, 1.0), mat('hole', (0.02, 0.02, 0.02), 0.8), bev=0.08)
    for o in list(sc.objects):
        pass
    stage(sc, view=(0.55, -1.5, 1.6))

def ic_bett(sc):
    BONE = mat('bone', hx('#ffa53a'), 0.5, sss=0.2)
    TO = mat('tooth', (0.97, 0.95, 0.9), 0.25, sss=0.3, coat=0.3)
    def arch(t):  # parameter -1..1 längs bågen (parabel)
        x = 2.2 * t; y = 2.4 * t * t - 0.9; return x, y
    # kropp: sektioner längs bågen, skin genom loft av ellipser
    bm = bmesh.new(); N = 40; rings = []
    for i in range(N + 1):
        t = -1 + 2 * i / N; x, y = arch(t)
        dx, dy = 2.2, 4.8 * t; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
        hgt = 1.25 if abs(t) < 0.35 else 1.1; wid = 0.5
        ring = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            u = math.cos(a) * wid; v = math.sin(a) * hgt / 2 + hgt / 2
            ring.append(bm.verts.new((x + nx * u, y + ny * u, v)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(24): bm.faces.new((r0[k], r0[(k + 1) % 24], r1[(k + 1) % 24], r1[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    me = bpy.data.meshes.new('body'); bm.to_mesh(me); bm.free(); body = bpy.data.objects.new('body', me); sc.collection.objects.link(body)
    body.data.materials.append(BONE); smooth(body, sub=1)
    # haka
    sph(0.55, (0, -0.95, 0.35), BONE, scale=(1.3, 0.5, 0.6))
    # rami: breda plattor bakåt-uppåt, med condylus och processus coronoideus
    OUT = [(0.6, 0.9), (1.4, 0.15), (2.1, 0.1), (2.42, 0.55), (2.36, 1.6), (2.22, 2.45), (2.3, 2.85), (2.0, 3.0), (1.82, 2.62), (1.5, 2.28), (1.2, 2.6), (1.02, 2.95), (0.85, 2.5), (0.66, 1.6)]
    for sgn in (-1, 1):
        x0 = sgn * 2.2; T = 0.38
        bm = bmesh.new(); vs = [bm.verts.new((x0 - T / 2, y - 0.75, z)) for y, z in OUT]; f = bm.faces.new(vs)
        ex = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(T, 0, 0), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new('ramus'); bm.to_mesh(me); bm.free(); r = bpy.data.objects.new('ramus', me); sc.collection.objects.link(r)
        r.data.materials.append(BONE); smooth(r, bev=0.12, seg=3, sub=2)
        sph(0.27, (x0, 2.12 - 0.75, 2.86), BONE, scale=(1.7, 0.85, 0.6))
    # tänder
    N = 14
    for i in range(N):
        t = -0.86 + 1.72 * i / (N - 1); x, y = arch(t)
        molar = abs(t) > 0.45
        if molar: box(0.42, 0.4, 0.42, (x, y, 1.18), TO, bev=0.13)
        else: sph(0.16, (x, y, 1.25), TO, scale=(1.05, 0.75, 1.6))
    stage(sc, view=(1.6, -1.0, 0.75))

ICONS = dict(rx=ic_rx, akut=ic_akut, blod=ic_blod, la=ic_la, mun=ic_mun, sed=ic_sed, bett=ic_bett)
for k, fn in ICONS.items():
    if ONLY and k not in ONLY: continue
    sc = reset(); fn(sc); render(sc, k)
print('DONE')
