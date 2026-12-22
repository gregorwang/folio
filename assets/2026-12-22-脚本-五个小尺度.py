# One zoom, six scenes. Every scene is rebuilt in its own unit so numbers stay between ~0.01 and ~100.
import bpy, sys, math, os, random, time
import numpy as np
from mathutils import Vector, Matrix
STAGE=sys.argv[1]; FR=[int(x) for x in sys.argv[2].split(',')]; SPP=int(sys.argv[3]); OUT=sys.argv[4]
# width of the picture in metres: start, end ; metres per local unit
ST={'B':(1.5,2.5e-3,1e-2),'C':(2.5e-3,6e-5,1e-4),'D':(6e-5,1.2e-6,1e-5),'E':(1.2e-6,1.2e-8,1e-7),'F':(1.2e-8,4.5e-10,1e-9)}
PER=16           # frames per factor of ten
w0,w1,U=ST[STAGE]
rng=np.random.default_rng(3); rnd=random.Random(3)
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; C=S.collection
def add(n,d): o=bpy.data.objects.new(n,d); C.objects.link(o); return o
def mk(n,V,F,m=None,smooth=True,col=None,uv=None):
    me=bpy.data.meshes.new(n); me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]); me.update()
    if m: me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if col is not None:
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype('f').ravel())
    return me
def pm(n,col=None,rough=.5,sss=0,trans=0,attr=False,spec=.5,coat=0,alpha=1):
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    if col: b.inputs['Base Color'].default_value=(*col,1)
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=spec; b.inputs['Coat Weight'].default_value=coat
    b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(.4,.5,.12); b.inputs['Alpha'].default_value=alpha
    c=None
    if attr: c=nt.nodes.new('ShaderNodeVertexColor'); c.layer_name='Col'; nt.links.new(c.outputs[0],b.inputs['Base Color'])
    if trans:
        t=nt.nodes.new('ShaderNodeBsdfTranslucent'); 
        if c: 
            g=nt.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value=.75; nt.links.new(c.outputs[0],g.inputs[0]); nt.links.new(g.outputs[0],t.inputs[0])
        else: t.inputs[0].default_value=(*[min(1,x*2) for x in col],1)
        x=nt.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value=trans; nt.links.new(b.outputs[0],x.inputs[1]); nt.links.new(t.outputs[0],x.inputs[2]); nt.links.new(x.outputs[0],nt.nodes['Material Output'].inputs[0])
    return m
def bump(m,scale,strength,detail=4):
    nt=m.node_tree; b=nt.nodes['Principled BSDF']; g=nt.nodes.new('ShaderNodeNewGeometry'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail
    q=nt.nodes.new('ShaderNodeBump'); q.inputs['Strength'].default_value=strength; q.inputs['Distance'].default_value=.3/scale
    nt.links.new(g.outputs['Position'],n.inputs['Vector']); nt.links.new(n.outputs[0],q.inputs['Height']); nt.links.new(q.outputs[0],b.inputs['Normal'])
def tube(P,r,k=8,V=None,F=None):
    P=np.asarray(P,float); n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]
    a=np.cross(T,[0.13,.31,.94]); a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(T,a); r=np.broadcast_to(r,(n,))
    b0=len(V)
    for i in range(n):
        for j in range(k):
            q=2*math.pi*j/k; V.append(P[i]+r[i]*(math.cos(q)*a[i]+math.sin(q)*b[i]))
    for i in range(n-1):
        for j in range(k): F.append((b0+i*k+j,b0+i*k+(j+1)%k,b0+(i+1)*k+(j+1)%k,b0+(i+1)*k+j))
target=Vector((0,0,0)); view=Vector((0,-.25,1)).normalized(); worldc=(.5,.45,.35); ws=.8
key=((.5,.9,.55),(1,.80,.55),4.5); fill=((-.7,-.4,.8),(.6,.75,1),1.0); dof=None; cam_roll=0
if STAGE=='B':                                   # a redwood sprig, unit = 1 cm
    leaf=pm('leaf',rough=.62,trans=.38,attr=True,spec=.25); bark=pm('bark',(.10,.055,.025),.8)
    def needle(L,W):
        nx,ny=26,8; V=[];K=[]
        for i in range(nx+1):
            u=i/nx; w=W*min(1,(u*9)**.5+.25)*min(1,((1-u)*4.5)**.62)
            for j in range(ny+1):
                v=j/ny*2-1; V.append((u*L,v*w*.5,-.10*L*u*u+.09*W*abs(v)-.05*W*math.exp(-(v/.13)**2)))
                band=math.exp(-((abs(v)-.45)/.16)**2); base=np.array([.045,.115,.022]); base=base*(1+.25*math.sin(u*40+v*3)*.3)
                c=base*(1-.35*band)+np.array([.17,.24,.13])*band*.42+np.array([.10,.16,.03])*math.exp(-(v/.09)**2)*.7
                if u>.93: c=c*.5+np.array([.22,.13,.04])*.5
                K.append(c)
        F=[(a*(ny+1)+b,(a+1)*(ny+1)+b,(a+1)*(ny+1)+b+1,a*(ny+1)+b+1) for a in range(nx) for b in range(ny)]
        return V,F,K
    def sprig(seed,n=26,Ls=1.75):
        r=random.Random(seed); V=[];F=[];K=[]; LEN=n*.33
        ax=lambda s:np.array([s,.35*math.sin(s*.33),-.018*s*s])
        for i in range(n):
            s=.4+i*.33; pr=math.sin(min(1,(i+3)/8)*1.57)*(1-.55*max(0,(i-n*.6)/(n*.4)))
            for sd in(-1,1):
                v,f,k=needle(Ls*pr*r.uniform(.9,1.1),.205*r.uniform(.92,1.1)); b=len(V)
                ang=sd*math.radians(r.uniform(52,68)); M=Matrix.Translation(Vector(ax(s+(.16 if sd>0 else 0))))@Matrix.Rotation(ang,4,'Z')@Matrix.Rotation(r.uniform(-.28,.16),4,'Y')@Matrix.Rotation(r.gauss(0,.16),4,'X')
                V+=[tuple(M@Vector(p)) for p in v]; F+=[tuple(b+q for q in g) for g in f]; K+=[c*r.uniform(.8,1.2) for c in k]
        return mk('sprig',V,F,leaf,col=np.array(K)),ax,LEN
    m0,ax,LEN=sprig(1); 
    hero=add('hero',m0); tv=[];tf=[]; tube([ax(s) for s in np.linspace(-3,LEN+.2,40)],np.linspace(.075,.03,40),8,tv,tf); add('tw',mk('tw',tv,tf,bark))
    # the point we fall into: middle of a needle near the centre
    i=13; vs=m0.vertices; per=27*9; b=(i*2+1)*per; target=vs[b+14*9+6].co.copy()
    ms=[sprig(s)[0] for s in(2,3,4)]
    tw=bpy.data.meshes['tw']; TV=[];TF=[]
    def bough(ox,oy,oz,ang,L,seed):
        r=random.Random(seed); M=Matrix.Translation((ox,oy,oz))@Matrix.Rotation(ang,4,'Z')@Matrix.Rotation(r.gauss(0,.12),4,'X')
        s=np.linspace(0,L,30); P=[tuple(M@Vector((q,3*math.sin(q*.05+seed),-.0022*q*q))) for q in s]; tube(P,np.linspace(.75,.12,30)*L/110,8,TV,TF)
        q=6
        while q<L:
            sd=1 if r.random()<.5 else -1; l=(1-.6*q/L)*r.uniform(14,34)*L/110; base=Vector((q,3*math.sin(q*.05+seed),-.0022*q*q)); a2=sd*r.uniform(.7,1.05)
            P2=[tuple(M@(base+Vector((math.cos(a2)*t,math.sin(a2)*t,-.004*t*t)))) for t in np.linspace(0,l,10)]; tube(P2,np.linspace(.22,.07,10),6,TV,TF)
            t=3
            while t<l:
                p=base+Vector((math.cos(a2)*t,math.sin(a2)*t,-.004*t*t)); a3=a2+r.choice((-1,1))*r.uniform(.35,.9)
                o=add('bg',ms[r.randrange(3)]); o.matrix_world=M@Matrix.Translation(p)@Matrix.Rotation(a3,4,'Z')@Matrix.Rotation(r.gauss(.12,.2),4,'Y')@Matrix.Rotation(r.gauss(0,.35),4,'X')@Matrix.Scale(r.uniform(.8,1.3),4); o2=add('bt',tw); o2.matrix_world=o.matrix_world
                t+=r.uniform(3,5.2)
            q+=r.uniform(3.2,6)
    bough(target.x-46,target.y-9,-1.4,.12,105,1)
    for q in range(26):
        z=-rnd.uniform(9,95); k=1-z*.012; bough(rnd.uniform(-130,50)*k,rnd.uniform(-60,60)*k,z,rnd.gauss(.1,.5),rnd.uniform(80,140),q+5)
    add('T',mk('T',TV,TF,bark)); print('sprigs',len(S.collection.objects))
    key=((.30,.86,-.42),(1,.76,.45),9); fill=((-.3,.5,.8),(.80,.88,1),1.9); worldc=(.075,.085,.045); ws=1; dof=2.0
if STAGE=='C':                                   # leaf skin with breathing pores, unit = 0.1 mm
    nx,ny=900,540; W,H=84,52; x=np.linspace(-W/2,W/2,nx); y=np.linspace(-H/2,H/2,ny); X,Y=np.meshgrid(x,y)
    # finer grid near the centre
    X=np.sign(X)*np.abs(X/(W/2))**2.8*(W/2); Y=np.sign(Y)*np.abs(Y/(H/2))**2.8*(H/2)
    rh=.16; row=np.floor(Y/rh+.5); fy=Y/rh+.5-row                              # rows of long cells
    h1=np.sin(row*12.9898+1)*43758.5453; ph=h1-np.floor(h1); ln=1.05+.45*np.sin(row*3.1)
    t=X/ln+ph; cid=np.floor(t); fx=t-cid
    ex=np.minimum(fx,1-fx)*ln; ey=np.minimum(fy,1-fy)*rh; e=np.minimum(ex,ey)
    Z=.055*(1-np.exp(-(e/.032)**1.2)); h2=np.sin(cid*78.233+row*37.7)*43758.5453; tone=h2-np.floor(h2)
    K=np.array([.055,.135,.030])*(.75+.5*tone[...,None])*(.45+.55*(1-np.exp(-(e/.03)**2)))[...,None]
    band=np.exp(-((Y%9.0-0)/2.2)**2)+np.exp(-((Y%9.0-9.0)/2.2)**2)
    P=[(0.,0.)]
    for a in range(-16,17):
        for bb in np.arange(-32,32,1.15): P.append((bb+.4*math.sin(a*2.3)+rnd.gauss(0,.12),a*rh*5+rnd.gauss(0,.02)))
    for k,(px,py) in enumerate(P):
        if k and (px**2+py**2<.75 or abs(py)>14): continue
        ci=np.where(np.abs(X[0]-px)<.62)[0]; ri=np.where(np.abs(Y[:,0]-py)<.36)[0]
        if len(ci)<2 or len(ri)<2: continue
        w_=np.s_[ri[0]:ri[-1]+1,ci[0]:ci[-1]+1]; XX,YY,ZZ,KK=X[w_],Y[w_],Z[w_],K[w_]
        dx,dy=(XX-px)/.27,(YY-py)/.155; r=np.sqrt(dx*dx+dy*dy); near=r<2.2
        lip=.085*np.exp(-((r-.78)/.26)**2); slit=np.exp(-((dy/.17)**2+(dx/.62)**4)); sm=1/(1+np.exp((r-1.25)*9))
        Z[w_]=np.where(near,ZZ*(1-sm)+(lip+.03-.26*slit)*sm,ZZ)
        gc=np.array([.13,.235,.06])*(.55+.6*np.exp(-((r-.7)/.4)**2))[...,None]*(1-.93*slit)[...,None]
        K[w_]=np.where(near[...,None],KK*(1-sm[...,None])+gc*sm[...,None],KK)
    V=np.c_[X.ravel(),Y.ravel(),Z.ravel()]; I=np.arange(nx*ny).reshape(ny,nx)
    F=np.c_[I[:-1,:-1].ravel(),I[:-1,1:].ravel(),I[1:,1:].ravel(),I[1:,:-1].ravel()]
    m=pm('skin',rough=.42,sss=.12,attr=True,coat=.25); bump(m,28,.25); add('skin',mk('skin',V,F,m,col=K.reshape(-1,3)))
    # wax grains
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1); g=bpy.context.object; g.data.materials.append(pm('wax',(.75,.78,.62),.6,sss=.3)); gd=g.data; bpy.data.objects.remove(g)
    for q in range(1500):
        s=rnd.random()**1.6; a=rnd.uniform(0,6.28); d=s*7; px,py=math.cos(a)*d,math.sin(a)*d*.6
        if (px/.27)**2+(py/.155)**2<1.5: continue      # decide first, then create: a skipped grain used to stay at the origin at full size
        o=add('g',gd)
        ix=np.argmin((X[0]-px)**2); iy=np.argmin((Y[:,0]-py)**2); o.location=(px,py,Z[iy,ix]); o.scale=(rnd.uniform(.004,.011)*(1+d*.25),)*3
    view=Vector((0,-.25,1)).normalized(); key=((-.75,.55,.5),(1,.84,.6),5.5); target=Vector((0,0,-.05)); worldc=(.45,.5,.45); ws=.7
if STAGE=='D':                                   # green cells behind the pore, unit = 0.01 mm
    glass=bpy.data.materials.new('wall'); glass.use_nodes=True; nt=glass.node_tree; nt.nodes.remove(nt.nodes['Principled BSDF'])
    lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.28; tr=nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.90,.97,.84,1)
    pb=nt.nodes.new('ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value=(.50,.68,.33,1); pb.inputs['Roughness'].default_value=.3; mx=nt.nodes.new('ShaderNodeMixShader')
    pw=nt.nodes.new('ShaderNodeMath'); pw.operation='MULTIPLY_ADD'; pw.inputs[1].default_value=.75; pw.inputs[2].default_value=.10; nt.links.new(lw.outputs['Facing'],pw.inputs[0]); nt.links.new(pw.outputs[0],mx.inputs[0])
    nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(pb.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
    chl=pm('chl',(.045,.20,.025),.45,sss=.2,coat=.3); bump(chl,9,.35)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=28); sp=bpy.context.object.data; bpy.data.objects.remove(bpy.context.object)
    for p in sp.polygons: p.use_smooth=True
    big=sp.copy(); big.materials.append(glass); ch=sp.copy(); ch.materials.append(chl)
    cs=[(0,0,-1.45,1.45)]
    for _ in range(4000):
        r=rnd.uniform(1.1,1.7); p=(rnd.uniform(-9,9),rnd.uniform(-6,6),rnd.uniform(-7,-1.2)); 
        if all(math.dist(p,q[:3])>(r+q[3])*.93 for q in cs): cs.append((*p,r))
    print('cells',len(cs))
    for x,y,z,r in cs:
        o=add('cell',big); o.location=(x,y,z); o.scale=(r,r,r)
        for _ in range(34):
            d=Vector((rnd.gauss(0,1),rnd.gauss(0,1),rnd.gauss(0,1))).normalized()
            if x==0 and y==0 and d.z>.93: continue
            c=add('c',ch); c.location=Vector((x,y,z))+d*r*.84; c.rotation_mode='QUATERNION'; c.rotation_quaternion=d.to_track_quat('Z','Y'); s=rnd.uniform(.19,.27)*r/1.4; c.scale=(s,s*.82,s*.42)
    target=Vector((0,0,0)); view=Vector((.12,-.16,1)).normalized(); key=((.4,.6,.7),(1,.88,.62),6); worldc=(.16,.24,.10); ws=.9
if STAGE=='E':                                   # cellulose fibres in the wall, unit = 100 nm
    fm=pm('fib',(.42,.52,.24),.5,sss=.15,trans=.15); bump(fm,38,.45)
    V=[];F=[]
    for lay in range(7):
        th=[.15,1.25,-.5,.75,-1.1,.35,1.6][lay]; z=-lay*.15; n=[75,135,180,200,210,210,210][lay]
        for q in range(n):
            off=rnd.uniform(-20,20); s=np.linspace(-24,24,120); w=rnd.uniform(.05,.12); p1,p2=rnd.uniform(0,6),rnd.uniform(0,6)
            if lay==0 and q==0: off,w,p1,p2=0,.10,0,0
            sd=off+.16*np.sin(s*.55+p1)+.05*np.sin(s*1.7+p2); a=th+rnd.gauss(0,.10)*(q>0)
            zz=z+.05*np.sin(s*1.1+p2)-(.05*math.sin(p2) if q==0 and lay==0 else 0)
            tube(np.c_[s*math.cos(a)-sd*math.sin(a),s*math.sin(a)+sd*math.cos(a),zz],w,8,V,F)
    add('f',mk('f',V,F,fm)); target=Vector((0,0,.10)); worldc=(.10,.13,.07); ws=.6; key=((-.7,.35,.55),(1,.86,.6),5.5)
if STAGE=='F':                                   # atoms in cellulose chains, unit = 1 nm
    A={'C':[], 'O':[], 'H':[]}
    def ring(cx,flip):                            # simplified chair of one glucose unit, angstrom; schematic only
        L=[]
        for i in range(6):
            a=math.radians(60*i+30); z=.25*(-1)**i; e='O' if i==4 else 'C'; L.append((e,1.45*math.cos(a),1.45*math.sin(a),z))
            if e=='C':
                L.append(('H',1.5*math.cos(a),1.5*math.sin(a),z+1.05*(1 if z>0 else -1)))
                if i in(1,): L.append(('O',2.75*math.cos(a),2.75*math.sin(a),-z*.8)); L.append(('H',3.45*math.cos(a+.2),3.45*math.sin(a+.2),-z*.8))
                if i in(2,): L.append(('O',2.75*math.cos(a),2.75*math.sin(a),-z*.8)); L.append(('H',3.3*math.cos(a-.25),3.3*math.sin(a-.25),z))
                if i==5: L+= [('C',2.85*math.cos(a),2.85*math.sin(a),-z),('O',3.7*math.cos(a+.25),3.7*math.sin(a+.25),.3)]
        L.append(('O',2.62,0,0))
        return [(e,cx+x,(-y if flip else y),(-z if flip else z)) for e,x,y,z in L]
    for bx,by,bz,ang in[(0,0,0,0),(5.2,3.9,-2.5,.12),(-3,-4.3,-2.2,-.1),(2,8.6,-4,.05),(-4,4.6,-3.4,-.16),(3,-8.6,-4.5,.1)]:
        M=Matrix.Translation((bx*(0 if by==0 else 1),by,bz))@Matrix.Rotation(ang+.15,4,'Z')
        for iy in range(-2,3):
            for iz in range(0,5):
                if abs(iy)==2 and iz in(0,4): continue
                for k in range(-15 if by==0 else -20,16 if by==0 else 21):
                    for e,x,y,z in ring(k*5.2+(1.3 if iz%2 else 0)+.6*iy,k%2):
                        A[e].append(M@Vector(((x)*.1,(y+iy*8.1)*.1,(z-iz*3.9)*.1)))
    print({k:len(v) for k,v in A.items()})
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20); sp=bpy.context.object.data; bpy.data.objects.remove(bpy.context.object)
    for p in sp.polygons: p.use_smooth=True
    for e,r,c in[('C',.125,(.055,.06,.065)),('O',.118,(.62,.035,.025)),('H',.075,(.82,.82,.78))]:
        m=sp.copy(); m.materials.append(pm(e,c,.28,sss=.05,coat=.3)); ch=add(e,m); ch.scale=(r,r,r)
        me=bpy.data.meshes.new(e+'p'); me.from_pydata([tuple(v) for v in A[e]],[],[]); pa=add(e+'p',me); pa.instance_type='VERTS'; ch.parent=pa
    target=min(A['C'],key=lambda v:(v-Vector((0,0,.05))).length).copy(); view=Vector((0,-.25,1)).normalized(); worldc=(.05,.065,.06); ws=1; key=((-.55,.3,.8),(1,.88,.68),5); fill=((.7,-.5,.5),(.45,.7,1),1.8)
# ---- light + camera + render
W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; bg=W.node_tree.nodes['Background']; bg.inputs[0].default_value=(*worldc,1); bg.inputs[1].default_value=ws
for d,c,e in(key,fill):
    l=add('s',bpy.data.lights.new('s','SUN')); l.data.energy=e; l.data.color=c; l.data.angle=.08; l.rotation_euler=Vector(d).to_track_quat('Z','Y').to_euler()
cd=bpy.data.cameras.new('c'); co=add('c',cd); S.camera=co; cd.lens=50; cd.clip_start=.001; cd.clip_end=5000
S.render.engine='CYCLES'; cy=S.cycles; cy.device='CPU'; cy.samples=SPP; cy.use_denoising=True; cy.max_bounces=8; cy.transparent_max_bounces=24; cy.sample_clamp_indirect=4
S.render.resolution_x,S.render.resolution_y=int(os.environ.get('RX',640)),int(os.environ.get('RY',360)); S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'; S.view_settings.exposure=float(os.environ.get('EXP','.2'))
S.render.use_persistent_data=True
n=round(math.log10(w0/w1)*PER); t0=time.time()
XF=5                                               # extra frames before the nominal start for the hand-over
for f in FR:
    if f<-XF or f>n: continue
    w=w0*10**(-f/PER)/U; d=w/.72                   # picture width -> camera distance
    q=view.normalized()
    co.location=target+q*d; co.rotation_euler=q.to_track_quat('Z','Y').to_euler()
    if dof: cd.dof.use_dof=True; cd.dof.focus_distance=d; cd.dof.aperture_fstop=max(.02,dof/ max(1,d*.12)) if d>8 else dof*1.2
    S.render.filepath=f'{OUT}/{STAGE}_{f+XF:03d}.png'; bpy.ops.render.render(write_still=True)
print(STAGE,'n',n,'sec',round(time.time()-t0,1))
