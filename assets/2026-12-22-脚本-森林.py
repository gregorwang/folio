import bpy, sys, math, time, random
from mathutils import Vector
import numpy as np
# usage: python forest.py ROUND OUT [spp]
R=int(sys.argv[1]); OUT=sys.argv[2]; import os; FOG=float(os.environ.get('FOG','.09')); HAZE=float(os.environ.get('HAZE','.0001')); SPP=int(sys.argv[3]) if len(sys.argv)>3 else 48
rng=np.random.default_rng(7); random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; C=S.collection
def link(o): C.objects.link(o); return o
def mesh(name,v,f,mat=None):
    m=bpy.data.meshes.new(name); m.from_pydata([tuple(x) for x in v],[],f); m.update()
    if mat: m.materials.append(mat)
    return m
def mat(name,col,rough=.9,trans=0,var=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    if var:
        oi=nt.nodes.new('ShaderNodeObjectInfo'); hsv=nt.nodes.new('ShaderNodeHueSaturation')
        mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=1-var; mr.inputs['To Max'].default_value=1+var
        mh=nt.nodes.new('ShaderNodeMapRange'); mh.inputs['To Min'].default_value=.47; mh.inputs['To Max'].default_value=.52
        nt.links.new(oi.outputs['Random'],mr.inputs['Value']); nt.links.new(oi.outputs['Random'],mh.inputs['Value'])
        nt.links.new(mr.outputs['Result'],hsv.inputs['Value']); nt.links.new(mh.outputs['Result'],hsv.inputs['Hue'])
        hsv.inputs['Color'].default_value=(*col,1); nt.links.new(hsv.outputs['Color'],b.inputs['Base Color'])
    if trans:
        t=nt.nodes.new('ShaderNodeBsdfTranslucent'); t.inputs['Color'].default_value=(col[0]*2.2,col[1]*1.9,col[2]*.8,1)
        mx=nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=trans
        nt.links.new(b.outputs[0],mx.inputs[1]); nt.links.new(t.outputs[0],mx.inputs[2])
        nt.links.new(mx.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    return m
# ---- terrain: a height rule, everything else asks it
def fbm(x,y):
    h=0
    for a,fx,fy,p in [(1,.011,.007,.3),(.6,.023,.019,1.7),(.35,.047,.041,4.1),(.18,.09,.083,2.2)]:
        h=h+a*np.sin(x*fx+p+1.3*np.sin(y*fy*.7))*np.cos(y*fy+p*2+1.1*np.sin(x*fx*.6))
    return h
def height(x,y):
    if R<2: return np.zeros_like(np.asarray(x,float))
    c=18*np.sin(y*.008)                      # valley line wanders
    d=np.abs(x-c)
    side=np.where(x<c,1.0,.8)
    v=side*(95 if R>=5 else 70)*(1-np.exp(-(np.maximum(d-(70 if R>=5 else 30),0)/(170 if R>=5 else 115))**1.7))
    far=55*np.clip((y-330)/330,0,1)**1.4*(1+.5*np.sin(x*.012+1))
    return v+far+3.2*fbm(x,y)
n=260; xs=np.linspace(-420,420,n); ys=np.linspace(-60,900,n)
X,Y=np.meshgrid(xs,ys); Z=height(X,Y)
if R>=5: pass
V=np.stack([X.ravel(),Y.ravel(),Z.ravel()],1)
F=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)]
g=link(bpy.data.objects.new('ground',mesh('ground',V,F,mat('ground',(.05,.06,.02) if R>1 else (.1,.4,.08)))))
for p in g.data.polygons: p.use_smooth=True
# ---- trees
def cone_tree():
    v=[(math.cos(a)*2.2,math.sin(a)*2.2,1.5) for a in np.linspace(0,6.283,13)[:-1]]+[(0,0,14)]
    return v,[(i,(i+1)%12,12) for i in range(12)]
def conifer(seed,H=24):
    D=R>=5
    r=random.Random(seed); v=[];f=[];k=[]
    def tri(a,b,c,m): i=len(v); v.extend([a,b,c]); f.append((i,i+1,i+2)); k.append(m)
    s=7
    for i in range(s):                      # trunk
        a,b=2*math.pi*i/s,2*math.pi*(i+1)/s; q=.34
        tri((q*math.cos(a),q*math.sin(a),0),(q*math.cos(b),q*math.sin(b),0),(0,0,H*.97),1)
    z=H*r.uniform(.08,.18)
    while z<H*.985:
        t=z/H; L=(1-t)**.8*H*(.15 if D else .17)*r.uniform(.75,1.15)+.12
        for _ in range((r.randint(9,13) if D else r.randint(5,8))):
            if r.random()<.08: continue
            a=r.uniform(0,6.283); l=L*r.uniform(.6,1.15); dr=r.uniform(.12,.42)
            ca,sa=math.cos(a),math.sin(a)
            nseg=max(3,int(l/.34))
            for q in range(nseg):           # twigs along the branch
                u=(q+.6)/nseg; px,py=ca*l*u,sa*l*u; pz=z-dr*l*u*u+.10*l*u
                w=(.8 if D else .62)*(1-u*.6)*min(1,l/1.6)+.10
                for sd in(-1,1):
                    e=r.uniform(.55,1.15); dx,dy=-sa*sd*w*e+ca*w*.7,ca*sd*w*e+sa*w*.7
                    tri((px-ca*.12,py-sa*.12,pz+.05),(px+ca*.14,py+sa*.14,pz-.03),(px+dx,py+dy,pz-r.uniform(.1,.42)*w),0)
                tri((px-sa*.09,py+ca*.09,pz),(px+sa*.09,py-ca*.09,pz),(px+ca*w*.8,py+sa*w*.8,pz-.35*w),0)
        z+=H*(.0125 if D else .0165)*r.uniform(.7,1.3)*(1+.4*(1-t))
    return v,f,k
if R==1:
    v,f=cone_tree(); T=[mesh('cone',v,f,mat('leaf',(.03,.25,.05)))]
else:
    leaf=mat('leaf',(.045,.075,.022) if R<5 else (.05,.10,.028),.75,trans=.35 if R>=3 else 0,var=.35 if R>=4 else 0); bark=mat('bark',(.09,.05,.03))
    T=[]
    for s in range(6):
        v,f,k=conifer(s); m=mesh(f'con{s}',v,f,leaf); m.materials.append(bark)
        m.polygons.foreach_set('material_index',k); T.append(m)
    print('tris per tree',[len(m.polygons) for m in T])
# scatter rule
cam=np.array([0,-6]); pts=[]; cell={}
N=700 if R==1 else 12000; mind=4.2
tries=0
while len(pts)<N and tries<200000:
    tries+=1
    y=rng.random()**1.45*760+6; x=rng.uniform(-1,1)*(40+y*.62)
    if R>=2:
        dens=.55+.45*math.sin(x*.05+1.7*math.sin(y*.03))*math.cos(y*.043)     # clumps and clearings
        c=18*math.sin(y*.008)
        if abs(x-c)<(95 if R>=5 else 34): dens*=(.20 if R>=5 else .42)
        if R>=5: dens*=.75
        if rng.random()>dens: continue
        if y<26 and abs(x)<9: continue
    key=(int(x//mind),int(y//mind))
    if any((x-a)**2+(y-b)**2<mind**2 for i in(-1,0,1) for j in(-1,0,1) for a,b in cell.get((key[0]+i,key[1]+j),[])): continue
    cell.setdefault(key,[]).append((x,y)); pts.append((x,y))
hz=height(np.array([p[0] for p in pts]),np.array([p[1] for p in pts]))
for (x,y),z in zip(pts,hz):
    o=link(bpy.data.objects.new('t',T[rng.integers(len(T))])); s=1 if R==1 else float(np.clip(rng.lognormal(-.12,.3),.35,1.45))
    o.location=(x,y,float(z)-.2); o.scale=(s*rng.uniform(.85,1.15) if R>1 else 1,)*2+(s,); o.rotation_euler=(rng.normal(0,.02) if R>1 else 0,rng.normal(0,.02) if R>1 else 0,rng.uniform(0,6.28))
print('trees',len(pts))
# ---- light
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; wn=W.node_tree; bg=wn.nodes['Background']
sun=link(bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')))
if R<3:
    bg.inputs[0].default_value=(.5,.7,1,1); bg.inputs[1].default_value=.9
    sun.data.energy=3; sun.rotation_euler=(math.radians(35),math.radians(20),0)
else:
    # warm gradient sky: bright near the sun, cooler away
    tc=wn.nodes.new('ShaderNodeTexCoord'); dot=wn.nodes.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'
    el,az=math.radians(13),math.radians(-9); sd=(math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el))
    dot.inputs[1].default_value=sd; cr=wn.nodes.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements
    e[0].position=.0; e[0].color=(.10,.13,.17,1); e[1].position=1; e[1].color=(1.9,1.35,.75,1)
    q=e.new(.72); q.color=(.30,.27,.22,1); q=e.new(.93); q.color=(.85,.62,.36,1); q=e.new(.985); q.color=(1.25,.92,.52,1)
    wn.links.new(tc.outputs['Generated'],dot.inputs[0]); wn.links.new(dot.outputs['Value'],cr.inputs[0]); wn.links.new(cr.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=.9
    sun.data.energy=6.5; sun.data.color=(1,.72,.42) if R<5 else (1,.80,.55); sun.data.angle=math.radians(1.2)

    sun.rotation_euler=Vector(sd).to_track_quat('Z','Y').to_euler()
    # fog box: thick near the ground, thin above, broken up by noise
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,420,60)); fb=bpy.context.object; fb.scale=(900,1000,170)
    fm=bpy.data.materials.new('fog'); fm.use_nodes=True; nt=fm.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    vs=nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value=(1,.95,.88,1); vs.inputs['Anisotropy'].default_value=.55
    geo=nt.nodes.new('ShaderNodeNewGeometry'); sp=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'],sp.inputs[0])
    def M(op,a,b):
        k=nt.nodes.new('ShaderNodeMath'); k.operation=op
        for i,z in enumerate((a,b)):
            if z is None: continue
            if isinstance(z,(int,float)): k.inputs[i].default_value=z
            else: nt.links.new(z,k.inputs[i])
        return k.outputs[0]
    low=M('EXPONENT',M('MULTIPLY',sp.outputs[2],-1/(float(os.environ.get('FH','6')) if R>=5 else 7.0)),None)
    d=M('MULTIPLY',low,.03 if R==3 else .05 if R==4 else FOG)
    if R>=4:
        no=nt.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=.035; no.inputs['Detail'].default_value=3
        nt.links.new(geo.outputs['Position'],no.inputs['Vector'])
        d=M('MULTIPLY',d,M('MAXIMUM',M('MULTIPLY',M('SUBTRACT',no.outputs[0],.42),6),.03))
    d=M('ADD',d,.0009 if R<5 else HAZE); nt.links.new(d,vs.inputs['Density']); nt.links.new(vs.outputs[0],nt.nodes['Material Output'].inputs['Volume'])
    fb.data.materials.append(fm)
# ---- camera
cd=bpy.data.cameras.new('c'); co=link(bpy.data.objects.new('c',cd)); S.camera=co; cd.clip_end=3000
gz=float(height(np.array([0.]),np.array([-6.]))[0])
if R==1: co.location=(0,-30,16); co.rotation_euler=(math.radians(84),0,0); cd.lens=35
elif R>=5: co.location=(-6,-30,gz+58); co.rotation_euler=(math.radians(81),0,math.radians(-1)); cd.lens=32
else: co.location=(4,-22,gz+38); co.rotation_euler=(math.radians(79),0,math.radians(1)); cd.lens=30
# ---- render
S.render.engine='CYCLES'; cy=S.cycles; cy.device='CPU'; cy.samples=SPP; cy.use_denoising=True; cy.max_bounces=6; cy.volume_bounces=1
cy.use_adaptive_sampling=True
for a in('volume_step_rate','volume_preview_step_rate'):
    if hasattr(cy,a): setattr(cy,a,2.0)
S.render.resolution_x=960; S.render.resolution_y=540; S.render.resolution_percentage=int(sys.argv[4]) if len(sys.argv)>4 else 100; S.render.filepath=OUT; S.render.image_settings.file_format='PNG'
S.view_settings.view_transform='AgX' if R>=3 else 'Standard'
if R>=4:
    try: S.view_settings.look='AgX - Medium High Contrast'
    except Exception as x: print(x)
    S.view_settings.exposure=.25 if R<5 else .55
if len(sys.argv)>5:
    fl=link(bpy.data.objects.new('fl',bpy.data.lights.new('fl','SUN'))); fl.data.energy=2.4; fl.data.color=(.75,.85,1); fl.data.angle=.6; fl.rotation_euler=Vector((-.3,-.8,.55)).to_track_quat('Z','Y').to_euler()
    #                          # fly into one tree, frames given as list
    cy.sample_clamp_indirect=4; S.render.use_persistent_data=True
    best=max([(o.scale[2],o) for o in C.objects if o.name.startswith('t') and -14<o.location.x<6 and 62<o.location.y<112],key=lambda q:q[0])[1]
    s=best.scale[2]; zt=24*s*.6; tg=best.location+Vector((.25*s,-1.55*s,zt)); print('hero',tuple(tg),s)
    p0=co.location.copy(); q0=co.rotation_euler.to_quaternion(); dv=(p0-tg); D0=dv.length; W0=D0*1.125; dv.normalize(); n=round(math.log10(W0/1.5)*16); print('n',n,'W0',W0)
    for o in list(C.objects):                # clear the flight path: no other tree within 5.5 m of the line
        if o.name.startswith('t') and o is not best:
            v=o.location-tg; v.z=0; l=Vector((dv.x,dv.y,0)); k=v.dot(l)/l.length_squared; 
            if -3<k<D0*.93 and (v-l*k).length<5.5: C.objects.unlink(o)
    co.rotation_mode='QUATERNION'; q1=dv.to_track_quat('Z','Y')
    for fr in [int(x) for x in sys.argv[5].split(',')]:
        if fr>n: continue
        d=D0*10**(-fr/16); u=min(1,fr/12); u=u*u*(3-2*u); co.location=tg+dv*d; co.rotation_quaternion=q0.slerp(q1,u); cd.clip_start=.02
        S.render.filepath=f'{OUT}/A_{fr:03d}.png'; bpy.ops.render.render(write_still=True)
    sys.exit()
t=time.time(); bpy.ops.render.render(write_still=True); print('render s',round(time.time()-t,1))
