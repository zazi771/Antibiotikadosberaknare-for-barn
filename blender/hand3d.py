import bpy, math, sys, os
from mathutils import Vector, Quaternion
OUT = sys.argv[sys.argv.index('--')+1]; SAMPLES = int(sys.argv[sys.argv.index('--')+2])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.film_transparent = True
sc.render.resolution_x = 1400; sc.render.resolution_y = 1000
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Base Contrast'

# Hand med skin-modifier: höger hand, handflatan nedåt, fingrarna mot -X. Enhet: cm.
import bmesh
V=[];E=[];RAD=[]
def v(p,r):
    V.append(p);RAD.append(r);return len(V)-1
def chain(a,pts):
    prev=a
    for p,r in pts:
        n=v(p,r);E.append((prev,n));prev=n
    return prev
arm=v((26,1.5,3.2),(2.9,2.5))
wr=chain(arm,[((12,0.6,2.4),(2.5,2.0)),((5.2,0,1.9),(2.5,1.45))])
pc=chain(wr,[((1.5,0,1.75),(3.7,1.45))])
pf=chain(pc,[((-2.6,0,1.55),(4.1,1.3))])
for y0,L,bend in [(-2.75,[3.7,2.5,2.1],[0.1,0.42,0.75]),(-0.9,[4.1,2.7,2.2],[0.15,0.48,0.8]),(0.95,[3.9,2.5,2.1],[0.2,0.55,0.9]),(2.7,[3.1,2.1,1.8],[0.28,0.65,1.0])]:
    kn=(-5.0+0.25*abs(y0),y0,1.45);k=v(kn,(1.0,0.95));E.append((pf,k))
    p=Vector(kn);ang=0;rr=0.92;pts=[]
    for Lx,bd in zip(L,bend):
        ang+=bd*0.5
        d=Vector((-math.cos(ang),-0.03*y0,-math.sin(ang))).normalized();p=p+d*Lx
        if p.z<rr*0.9:p.z=rr*0.9
        pts.append(((p.x,p.y,p.z),(rr,rr*0.92)));rr*=0.9
    chain(k,pts)
t0=v((2.2,-2.3,1.35),(1.5,1.2));E.append((pc,t0))
chain(t0,[((-0.4,-4.3,1.05),(1.15,1.0)),((-2.6,-5.2,0.95),(0.95,0.88)),((-4.3,-5.3,0.82),(0.78,0.72))])
me=bpy.data.meshes.new('hand');me.from_pydata(V,E,[]);me.update()
ob=bpy.data.objects.new('hand',me);sc.collection.objects.link(ob)
sk=ob.modifiers.new('skin','SKIN');sk.use_smooth_shade=True;sk.branch_smoothing=0.6
for i,r in enumerate(RAD):ob.data.skin_vertices[0].data[i].radius=r
ob.data.skin_vertices[0].data[arm].use_root=True
ss=ob.modifiers.new('sub','SUBSURF');ss.levels=3;ss.render_levels=3
# hud
m = bpy.data.materials.new('skin'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.88, 0.60, 0.47, 1)
b.inputs['Subsurface Weight'].default_value = 0.35
b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
b.inputs['Subsurface Scale'].default_value = 0.4
b.inputs['Roughness'].default_value = 0.5
b.inputs['Coat Weight'].default_value = 0.08
ob.data.materials.append(m)

# skuggfångare (pappret)
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0)); pl = bpy.context.object; pl.is_shadow_catcher = True

w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.85, 0.87, 0.9, 1); bg.inputs['Strength'].default_value = 0.5
def area(name, loc, size, energy, color=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.size = size; l.energy = energy; l.color = color
    o = bpy.data.objects.new(name, l); o.location = loc; sc.collection.objects.link(o)
    c = o.constraints.new('TRACK_TO'); c.target = ob; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
area('key', (-25, 20, 40), 25, 9000)
area('fill', (30, -30, 25), 30, 2500, (0.9, 0.95, 1))
area('rim', (10, 40, 10), 15, 1800)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 60
cam.location = (-2, -38, 48)
tgt = bpy.data.objects.new('tgt', None); tgt.location = (-1.5, 0, 0); sc.collection.objects.link(tgt)
c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
os.makedirs(OUT, exist_ok=True)
sc.render.filepath = os.path.join(OUT, 'hand.png'); bpy.ops.render.render(write_still=True)
print('DONE')
