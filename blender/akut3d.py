import bpy, math, sys, os, bmesh
from mathutils import Vector
# hjälpfunktioner från icons3d.py (reset, mat, hx, box, cyl, sph, lathe …)
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icons3d.py')).read()
exec(_src[:_src.index('# ---------------- ikoner')])
RW = int(os.environ.get('RW', 1200))

def text(s, size, loc, m, rot=(math.pi/2, 0, 0), align='CENTER', bold=False, ext=0.004):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = ext
    if bold:
        f = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
        if os.path.exists(f): cu.font = bpy.data.fonts.load(f)
    else:
        f = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
        if os.path.exists(f): cu.font = bpy.data.fonts.load(f)
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); o.location = loc; o.rotation_euler = rot; o.data.materials.append(m); return o

def bend_on_cyl(o, R):
    """Text i xz-planet vid y=-R: böj runt x-axeln så att den följer cylinderytan."""
    sel(o); bpy.ops.object.convert(target='MESH'); o = act()
    for v in o.data.vertices:
        w = o.matrix_world @ v.co; z = w.z; a = z / R; r = R + (-(w.y) - R)
        w2 = Vector((w.x, -r * math.cos(a), r * math.sin(a)))
        v.co = o.matrix_world.inverted() @ w2
    return o

def stage2(sc, view, pad=1.08, key=1.0):
    stage(sc, view=view, pad=pad, key=key)
    cam = sc.camera; bpy.context.view_layer.update()
    objs = [o for o in sc.objects if o.type in ('MESH', 'FONT') and not o.is_shadow_catcher]
    iv = cam.matrix_world.inverted(); pts = [iv @ (o.matrix_world @ Vector(c)) for o in objs for c in o.bound_box]
    w = max(p.x for p in pts) - min(p.x for p in pts); h = max(p.y for p in pts) - min(p.y for p in pts)
    cx = (max(p.x for p in pts) + min(p.x for p in pts)) / 2; cy = (max(p.y for p in pts) + min(p.y for p in pts)) / 2
    cam.location = cam.matrix_world @ Vector((cx, cy, 0)); h = h * 1.12 + 0.06 * w   # plats för skugga
    cam.data.ortho_scale = max(w, h) * pad
    sc.render.resolution_x = RW if w >= h else round(RW * w / h); sc.render.resolution_y = round(RW * h / w) if w >= h else RW

# ---------------- adrenalinpenna ----------------
def pen(sc, col, dose):
    BL = mat('blue', hx('#2f63d6'), 0.35, coat=0.6); BLD = mat('blued', hx('#1d4aa8'), 0.4)
    WH = mat('body', hx('#eeeeee'), 0.38, coat=0.3); GR = mat('grey', hx('#9a9a9a'), 0.45)
    LB = mat('label', hx(col), 0.42, coat=0.4); OR = mat('orange', hx('#f07c1b'), 0.32, coat=0.6)
    INK = mat('ink', hx('#111111'), 0.5); WIN = mat('win', hx('#d9ecff'), 0.05, trans=0.7, ior=1.45)
    R = 1.0
    # blå säkerhetshatt
    lathe('cap', [(0, -0.05), (0.7, -0.05), (0.92, 0.12), (R*0.98, 0.5), (R*0.98, 1.9), (0.5, 1.95), (0, 1.95)], BL, rot=(0, math.pi/2, 0))
    cyl(0.62, 0.08, (-0.02, 0, 0), BLD, rot=(0, math.pi/2, 0))
    # kropp
    lathe('body', [(0, 1.85), (R*0.97, 1.85), (R, 2.0), (R, 12.0), (R*0.97, 12.2), (0, 12.2)], WH, rot=(0, math.pi/2, 0))
    # etikett
    lathe('lab', [(0, 3.2), (R+0.012, 3.2), (R+0.012, 10.6), (0, 10.6)], LB, rot=(0, math.pi/2, 0))
    # fönster
    w = box(1.6, 0.05, 0.42, (11.2, -R + 0.01, 0), WIN, bev=0.02)
    # orange spets
    lathe('tip', [(0, 12.1), (R*0.96, 12.1), (R*0.95, 13.2), (R*0.86, 14.0), (R*0.6, 14.35), (0, 14.42)], OR, rot=(0, math.pi/2, 0))
    # text på etiketten (böjd runt kroppen)
    t1 = text('ADRENALIN', 0.62, (6.9, -(R + 0.02), 0.26), INK, bold=True); bend_on_cyl(t1, R + 0.02)
    t2 = text(dose, 0.6, (6.9, -(R + 0.02), -0.46), INK, bold=True); bend_on_cyl(t2, R + 0.02)
    stage2(sc, view=(0.18, -1.0, 0.42))

# ---------------- syrgas ----------------
def o2(sc):
    WH = mat('wh', hx('#f4f4f4'), 0.3, coat=0.5); GRN = mat('grn', hx('#cfe6cf'), 0.35, coat=0.3)
    GR = mat('gr', hx('#6b6b6b'), 0.28, metal=0.9); INK = mat('ink', hx('#222222'), 0.5)
    TUBE = mat('tube', hx('#8cbfe6'), 0.15, trans=0.5, ior=1.4); MASK = mat('mask', hx('#e8f4ff'), 0.06, trans=0.85, ior=1.45)
    lathe('cyl', [(0, 0), (1.55, 0), (1.62, 0.2), (1.62, 6.6), (1.5, 7.6), (1.0, 8.4), (0.55, 8.7), (0, 8.7)], WH)
    lathe('band', [(0, 0.7), (1.635, 0.7), (1.635, 5.0), (0, 5.0)], GRN)
    cyl(0.5, 1.3, (0, 0, 9.3), GR); cyl(0.75, 0.35, (0, 0, 9.95), GR)
    cyl(0.18, 0.9, (0.55, 0, 9.35), GR, rot=(0, math.pi/2, 0))
    t = text('O', 1.1, (-0.15, -1.66, 2.9), INK, bold=True); bend_on_cyl_z(t, 1.66)
    t = text('2', 0.6, (0.3, -1.66, 2.5), INK, bold=True); bend_on_cyl_z(t, 1.66)
    # slang
    cu = bpy.data.curves.new('s', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.13; cu.bevel_resolution = 6
    sp = cu.splines.new('BEZIER'); pts = [(1.0, 0, 9.35), (4.5, -0.5, 11.5), (8.0, -1.0, 7.8)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts): bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    so = bpy.data.objects.new('slang', cu); sc.collection.objects.link(so); so.data.materials.append(TUBE)
    # mask: halv ellipsoid
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1, location=(9.0, -1.2, 6.6)); m = act()
    bm = bmesh.new(); bm.from_mesh(m.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < -0.05], context='VERTS'); bm.to_mesh(m.data); bm.free()
    m.scale = (1.1, 1.5, 1.9); m.rotation_euler = (0, 0, math.radians(-125)); m.data.materials.append(MASK)
    so2 = m.modifiers.new('so', 'SOLIDIFY'); so2.thickness = 0.06; smooth(m)
    stage2(sc, view=(0.35, -1.0, 0.5))

def bend_on_cyl_z(o, R):
    sel(o); bpy.ops.object.convert(target='MESH'); o = act()
    for v in o.data.vertices:
        w = o.matrix_world @ v.co; a = w.x / R; r = -w.y
        v.co = o.matrix_world.inverted() @ Vector((r * math.sin(a), -r * math.cos(a), w.z))
    return o

# ---------------- blister ----------------
def blister(sc, n, cols, tr, tint):
    FOIL = mat('foil', hx('#eceef1'), 0.22, metal=0.55, coat=0.3); BUB = mat('bub', hx('#ffffff'), 0.04, trans=0.92, ior=1.45)
    TAB = mat('tab', hx(tint), 0.55, sss=0.15); PR = mat('print', hx('#8a9099'), 0.4, metal=0.6)
    rows = math.ceil(n / cols); p = tr * 2 + 0.55
    W = cols * p + 0.4; H = rows * p + 0.4
    box(W, H, 0.06, (0, 0, 0.03), FOIL, bev=0.12)
    for i in range(n):
        c, r = i % cols, i // cols
        x = -W / 2 + 0.2 + p / 2 + c * p; y = H / 2 - 0.2 - p / 2 - r * p
        b = sph(tr + 0.12, (x, y, 0.06), BUB, scale=(1, 1, 0.42))
        bm = bmesh.new(); bm.from_mesh(b.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.01], context='VERTS'); bm.to_mesh(b.data); bm.free()
        t = cyl(tr, tr * 0.42, (x, y, 0.06 + tr * 0.21), TAB, v=64, bev=tr * 0.16)
        # brytskåra
        box(tr * 1.6, 0.03, 0.03, (x, y, 0.06 + tr * 0.43), mat('sk', hx('#d8d8d8'), 0.6))
    # perforering mellan raderna
    for r in range(1, rows):
        box(W - 0.3, 0.025, 0.07, (0, H / 2 - 0.2 - r * p, 0.035), PR)
    stage2(sc, view=(0.25, -1.0, 1.25))

JOBS = dict(
    pen015=lambda sc: pen(sc, '#5fbf5a', '0,15 mg'),
    pen03=lambda sc: pen(sc, '#ffcc00', '0,3 mg'),
    o2=o2,
    beta=lambda sc: blister(sc, 10, 5, 0.42, '#ffffff'),
    deslo=lambda sc: blister(sc, 4, 4, 0.62, '#f7f3ea'),
)
for k, fn in JOBS.items():
    if ONLY and k not in ONLY: continue
    sc = reset(); fn(sc); render(sc, k)
print('DONE')
