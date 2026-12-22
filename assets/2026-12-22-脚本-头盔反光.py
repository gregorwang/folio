# reflections are computed, not drawn: only the head angle changes between frames
import bpy, math, sys, random
from mathutils import Vector
rnd=random.Random(5); bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def M(n,c,r=.5,metal=0,em=0):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=metal
    if em: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=em
    return m
def P(f,m,**k): f(**k); o=bpy.context.object; o.data.materials.append(m); return o
O=bpy.ops.mesh
P(O.primitive_plane_add,M('road',(.05,.05,.055),.25),size=200,location=(0,0,-1.2))
gr=[M('g%d'%i,(.03+.03*i,.09+.03*i,.02)) for i in range(3)]; br=M('br',(.09,.05,.03))
for i in range(170):                               # trees on both sides of the road, all behind the viewer's point of view of the visor
    sd=rnd.choice((-1,1)); x=sd*rnd.uniform(5,26); y=rnd.uniform(-45,14); h=rnd.uniform(5,12)
    P(O.primitive_cylinder_add,br,vertices=8,radius=.18,depth=h*.5,location=(x,y,h*.25-1.2))
    for k in range(4): P(O.primitive_cone_add,gr[i%3],vertices=9,radius1=(1.9-k*.4)*h/9,depth=h*.34,location=(x,y,h*(.32+k*.19)-1.2))
for y in range(-40,14,6): P(O.primitive_cube_add,M('post',(1,.75,.1),em=1.2),size=.35,location=(4,y,-.7))
bpy.ops.object.empty_add(); head=bpy.context.object
def put(o): o.parent=head; return o
sh=put(P(O.primitive_uv_sphere_add,M('shell',(.55,.03,.025),.28),segments=96,ring_count=64)); sh.scale=(1,1.22,1.12)
vi=put(P(O.primitive_uv_sphere_add,M('visor',(.42,.44,.48),.02,metal=1),segments=192,ring_count=96)); vi.scale=(.99,1.27,1.0); vi.location=(0,-.03,.05)
import bmesh
b=bmesh.new(); b.from_mesh(vi.data); bmesh.ops.delete(b,geom=[v for v in b.verts if not(v.co.y<-.25 and -.36<v.co.z<.44)],context='VERTS'); b.to_mesh(vi.data)
for o in(sh,vi):
    for p in o.data.polygons: p.use_smooth=True
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; g=W.node_tree.nodes['Background']; g.inputs[0].default_value=(.62,.72,.85,1); g.inputs[1].default_value=1
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(50),0,math.radians(-30))); bpy.context.object.data.energy=2.5
bpy.ops.object.camera_add(location=(1.2,-6.2,.5)); c=bpy.context.object; c.rotation_euler=(Vector((0,0,.02))-c.location).to_track_quat('-Z','Y').to_euler(); c.data.lens=62; S.camera=c
S.render.engine='CYCLES'; S.cycles.samples=40; S.cycles.use_denoising=True; S.render.resolution_x=560; S.render.resolution_y=520; S.view_settings.view_transform='AgX'
for i,a in enumerate((-32,0,32)): head.rotation_euler=(0,0,math.radians(a)); S.render.filepath=f'/home/user/zoom/keep/h{i}.png'; bpy.ops.render.render(write_still=True)
