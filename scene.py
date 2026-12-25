import bpy, math, numpy as np, random
from mathutils import Vector as V, Matrix, Euler, Quaternion
random.seed(3); rng=np.random.default_rng(3)
C=bpy.context; D=bpy.data
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)+(1,)
def mat(name,col='#888888',rough=.5,**k):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=srgb(col) if isinstance(col,str) else col
    b.inputs['Roughness'].default_value=rough
    names=dict(metal='Metallic',sss='Subsurface Weight',coat='Coat Weight',crough='Coat Roughness',sheen='Sheen Weight',trans='Transmission Weight',ior='IOR',alpha='Alpha',emis='Emission Strength',film='Thin Film Thickness',spec='Specular IOR Level')
    for a,v in k.items():
        if a=='ecol': b.inputs['Emission Color'].default_value=srgb(v)
        elif a in names: b.inputs[names[a]].default_value=v
    if 'sss' in k:
        b.inputs['Subsurface Radius'].default_value=(1,.35,.2); b.inputs['Subsurface Scale'].default_value=.8
    return m
def N(m): return m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']
def bump(m,scale,strength,dist=.1,detail=3,coord='Object'):
    n,l,b=N(m); tc=n.new('ShaderNodeTexCoord'); no=n.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=scale; no.inputs['Detail'].default_value=detail
    bu=n.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=strength; bu.inputs['Distance'].default_value=dist
    l.new(tc.outputs[coord],no.inputs['Vector']); l.new(no.outputs['Fac'] if 'Fac' in no.outputs else no.outputs[0],bu.inputs['Height']); l.new(bu.outputs[0],b.inputs['Normal'])
def link(o,par=None):
    C.collection.objects.link(o)
    if par: o.parent=par
    return o
def empty(name,par=None,loc=(0,0,0)):
    o=D.objects.new(name,None); link(o,par); o.location=loc; return o
def mesh(name,v,f,m=None,par=None,smooth=True,loc=(0,0,0)):
    me=D.meshes.new(name); me.from_pydata([tuple(map(float,x)) for x in v],[],[tuple(map(int,x)) for x in f]); me.update()
    if m: me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=D.objects.new(name,me); link(o,par); o.location=loc; return o
def sph(nu=32,nv=20):
    v=[(0,0,1)];f=[]
    for j in range(1,nv):
        p=math.pi*j/nv
        for i in range(nu):
            a=2*math.pi*i/nu; v.append((math.sin(p)*math.cos(a),math.sin(p)*math.sin(a),math.cos(p)))
    v.append((0,0,-1)); L=len(v)-1
    for i in range(nu): f.append((0,1+i,1+(i+1)%nu)); f.append((L,L-nu+(i+1)%nu,L-nu+i))
    for j in range(nv-2):
        for i in range(nu):
            a=1+j*nu+i;b=1+j*nu+(i+1)%nu; f.append((a,a+nu,b+nu,b))
    return np.array(v),f
def ell(name,c,r,m,par=None,nu=32,nv=20,rot=None):
    v,f=sph(nu,nv); o=mesh(name,v*np.array(r),f,m,par,loc=c)
    if rot: o.rotation_euler=rot
    return o
def tube(pts,rad,ns=12,caps=True):
    pts=[V(p) for p in pts]; v=[];f=[]
    if not hasattr(rad,'__len__'): rad=[rad]*len(pts)
    if caps:
        d0=(pts[0]-pts[1]).normalized(); d1=(pts[-1]-pts[-2]).normalized(); P=[];Rr=[]
        for a in (90,65,40,20): P.append(pts[0]+d0*rad[0]*math.sin(math.radians(a)));Rr.append(max(1e-4,rad[0]*math.cos(math.radians(a))))
        P+=pts;Rr+=list(rad)
        for a in (20,40,65,90): P.append(pts[-1]+d1*rad[-1]*math.sin(math.radians(a)));Rr.append(max(1e-4,rad[-1]*math.cos(math.radians(a))))
        pts,rad=P,Rr
    t=(pts[1]-pts[0]).normalized(); u=t.orthogonal().normalized()
    for i,p in enumerate(pts):
        a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)];nt=(b-a).normalized()
        u=(u-nt*u.dot(nt)).normalized(); w=nt.cross(u)
        for k in range(ns):
            an=2*math.pi*k/ns; v.append(p+(u*math.cos(an)+w*math.sin(an))*rad[i])
    for i in range(len(pts)-1):
        for k in range(ns):
            a=i*ns+k;b=i*ns+(k+1)%ns; f.append((a,b,b+ns,a+ns))
    return v,f
def spline(pts,n=8):
    pts=[V(p) for p in pts]; out=[]
    q=[pts[0]*2-pts[1]]+pts+[pts[-1]*2-pts[-2]]
    for i in range(1,len(q)-2):
        for k in range(n):
            t=k/n; a,b,c,d=q[i-1:i+3]
            out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    out.append(pts[-1]); return out
def limb(name,pts,rad,m,par=None,ns=20,n=6):
    p=spline(pts,n); 
    r=np.interp(np.linspace(0,1,len(p)),np.linspace(0,1,len(rad)),rad) if hasattr(rad,'__len__') else rad
    v,f=tube(p,list(r) if hasattr(r,'__len__') else r,ns); return mesh(name,v,f,m,par)
def fuse(objs,name,vox,sm=6,fac=.6):
    for o in C.selected_objects: o.select_set(False)
    C.view_layer.update()
    par=objs[0].parent
    vs=[];fs=[];off=0;m=objs[0].data.materials[0]
    for o in objs:
        M=o.matrix_basis
        vs+=[tuple(M@v.co) for v in o.data.vertices]; fs+=[tuple(i+off for i in p.vertices) for p in o.data.polygons]; off=len(vs); 
    for o in objs: D.objects.remove(o)
    o=mesh(name,vs,fs,m,par)
    r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=vox; r.use_smooth_shade=True
    s=o.modifiers.new('s','SMOOTH'); s.iterations=sm; s.factor=fac
    dg=C.evaluated_depsgraph_get(); me=D.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data=me
    me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def strands(name,roots,dirs,length,r0,m,par,curl=.2,grav=(0,0,0),ns=4,seg=4):
    vs=[];fs=[]
    for p,d in zip(roots,dirs):
        L=length*random.uniform(.7,1.2); d=V(d).normalized(); pts=[V(p)]; c=V([random.gauss(0,curl) for _ in range(3)])
        for k in range(seg): d=(d+c/seg+V(grav)/seg).normalized(); pts.append(pts[-1]+d*L/seg)
        v,f=tube(pts,[r0*(1-k/seg*.85) for k in range(seg+1)],ns,False); o=len(vs); vs+=v; fs+=[tuple(i+o for i in q) for q in f]
    return mesh(name,vs,fs,m,par)
def img(name,a):
    h,w,_=a.shape; im=D.images.new(name,w,h,float_buffer=False); b=np.ones((h,w,4),np.float32); b[...,:3]=a; im.pixels.foreach_set(b[::-1].ravel()); im.pack(); return im
def hexc(h): h=h.lstrip('#'); return np.array([int(h[i:i+2],16)/255 for i in (0,2,4)],np.float32)

# ---------------- slipper
def swidth(t): # t 0 heel..1 toe -> half width, center offset
    w=np.interp(t,[0,.02,.06,.13,.25,.42,.6,.74,.86,.94,.985,1],[0,1.5,2.7,3.5,3.75,3.45,4.35,4.95,4.7,3.6,1.9,0])
    return w
def slipper(par):
    S=empty('slipper',par)
    rub=mat('rubber','#D27A3A',.55,coat=.15); bump(rub,3,.15,.05)
    side=mat('side','#3B2A22',.7)
    nx,ny=300,110; v=[];f=[]
    for i in range(nx+1):
        t=.5-.5*math.cos(math.pi*i/nx); x=-14+28*t; w=float(swidth(t)); cy=.7*math.sin((t-.3)*2.2)*t
        for j in range(ny+1):
            s=-1+2*j/ny; y=s*w; edge=min((1-abs(s))*w, 14-abs(x)+.3)
            z=0.
            if edge<.35: z+=.35*(1-max(edge,0)/.35)**2
            if edge>.55:
                if abs(x-1.0)<2.6 and ((x-1.0)/2.6)**2+(y/2.4)**2<1: z+=.22
                elif abs(x-1.0)<3.2 and ((x-1.0)/3.1)**2+(y/2.9)**2<1: z+=0
                else:
                    ph=(x+1.1*abs(((y/1.5+50)%2)-1)*1.2)/1.15
                    g=abs((ph%1)-.5)*2
                    z+=.42*min(1,max(0,(.52-g)/.16))
            z+= .5*max(0,(x-9)/5)**2 
            v.append((x,y+cy,z))
    for i in range(nx):
        for j in range(ny):
            a=i*(ny+1)+j; f.append((a,a+1,a+ny+2,a+ny+1))
    mesh('sole',v,f,rub,S)
    # side wall + footbed
    v=[];f=[];n=160
    prof=[(1.0,.33),(1.05,.8),(1.03,1.6),(.98,1.9),(.9,2.0),(0,1.95)]
    ring=[]
    for k in range(n):
        a=2*math.pi*k/n; t=.5+.5*math.cos(a); w=float(swidth(t)); cy=.7*math.sin((t-.3)*2.2)*t
        ring.append((-14+28*t,math.copysign(w,math.sin(a)) if abs(math.sin(a))>1e-6 else 0,cy,t))
    for sc,z in prof:
        for x,y,cy,t in ring: v.append((x*(1 if sc>.9 else sc)+ (0),y*sc+cy,z+.5*max(0,(x-9)/5)**2))
    for p in range(len(prof)-1):
        for k in range(n):
            a=p*n+k;b=p*n+(k+1)%n; f.append((a,b,b+n,a+n))
    mesh('wall',v,f,side,S)
    fl=mat('fleece','#E9D9B8',.95,sheen=.6); bump(fl,6,1,.25,6)
    v=[(x*.95,y*.93+cy,2.05) for x,y,cy,t in ring]+[(0,0,2.15)]; mesh('bed',v,[(k,(k+1)%n,n) for k in range(n)],fl,S)
    # upper
    pl=512; a=np.zeros((pl,pl,3),np.float32); base,dk,lt,yl=[hexc(h) for h in('#A3262A','#3A1418','#D8473F','#F0C25A')]
    q=(np.arange(pl)%128)/128
    band=lambda q:(q<.36).astype(float)
    X,Y=np.meshgrid(q,q); w=((np.arange(pl)[:,None]+np.arange(pl)[None])%6<3)
    a[:]=base; mk=np.where(w,band(X),band(Y)); a=a*(1-mk[...,None])+dk*mk[...,None]
    for lo,hi,c in((.62,.66,yl),(.80,.83,lt)):
        m1=np.where(w,(X>lo)&(X<hi),(Y>lo)&(Y<hi)); a[m1]=c
    im=img('plaid',a); pm=mat('plaid','#a02020',.9,sheen=.5); n_,l_,b_=N(pm); tx=n_.new('ShaderNodeTexImage'); tx.image=im; l_.new(tx.outputs[0],b_.inputs['Base Color']); bump(pm,40,.5,.05,2)
    nu,nv=60,40; v=[];f=[];uv=[]
    for i in range(nu+1):
        s=i/nu; x0=-2.5+16.3*s
        for j in range(nv+1):
            th=math.pi*j/nv
            x=x0-2.2*(1-s)*(1-math.sin(th)); t=(x+14)/28; w_=float(swidth(min(t,.995)))*1.02; cy=.7*math.sin((t-.3)*2.2)*t
            h=6.3*(1-s**2.6)**.5*(1-.28*s)+.4
            y=math.cos(th); y=math.copysign(abs(y)**.8,y); z=math.sin(th)**.75
            v.append((x,y*w_+cy,1.5+.5*max(0,(x-9)/5)**2+h*z)); uv.append((x/11,j/nv*1.35))
    for i in range(nu):
        for j in range(nv): a_=i*(nv+1)+j; f.append((a_,a_+1,a_+nv+2,a_+nv+1))
    up=mesh('upper',v,f,pm,S); lay=up.data.uv_layers.new(name='uv')
    for lp in up.data.loops: lay.data[lp.index].uv=uv[lp.vertex_index]
    so=up.modifiers.new('s','SOLIDIFY'); so.thickness=.35
    trim=[v[j] for j in range(0,nv+1)]; tv,tf=tube(trim,.85,14); mesh('trim',tv,tf,fl,S)
    # fur on trim
    roots=[];dirs=[]
    for _ in range(2600):
        d=V((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1))).normalized(); k_=random.randrange(nv); p=V(trim[k_]).lerp(V(trim[k_+1]),random.random())
        roots.append(p+d*.8); dirs.append(d)
    strands('fur',roots,dirs,.75,.05,fl,S,.9,ns=3,seg=3)
    # 43 embossed
    cu=D.curves.new('t','FONT'); cu.body='43'; cu.size=3.6; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.16; cu.bevel_depth=.04
    cu.font=D.fonts.load(FONT); to=D.objects.new('t43',cu); link(to,S); to.location=(1,0,.12); to.rotation_euler=(math.pi,0,math.pi/2); cu.materials.append(mat('num','#FFE9B8',.5))
    # hand
    sk=D.materials['skin']; H=empty('hand',S); P=[]
    P.append(ell('p',(-16.8,0,1.6),(3.9,4.5,2.9),sk,H)); P.append(ell('p',(-15,-1.5,3.3),(2.8,2.6,1.6),sk,H))
    for y,l in((-3.2,.86),(-1.05,1),(1.1,.97),(3.1,.8)):
        P.append(limb('f',[(-17.6,y,.2),(-15.6,y*1.12,-1.75),(-11.4*l-1.2,y*1.1,-1.75),(-9.0*l-1.2,y*1.02,-.95)],[1.2,1.17,1.0,.88],sk,H))
    P.append(limb('f',[(-18,-2.6,3.2),(-13.8,-2.2,4),(-10.2,-.9,3.6)],[1.7,1.45,1.15],sk,H)); P.append(limb('w',[(-17.5,0,2),(-23,0,2.4)],[3.3,3.0],sk,H))
    fuse(P,'handm',.24,4,.5)
    nl=mat('nail','#F2C6B2',.25,coat=.5)
    ell('n',(-10.6,-.95,4.72),(1.0,.75,.22),nl,H,rot=(0,.25,0))
    roots=[];dirs=[]
    for _ in range(90): roots.append((random.uniform(-22,-17.5),random.uniform(-2.4,2.4),4.7+random.uniform(-.3,.2))); dirs.append((.6,random.gauss(0,.5),.5))
    strands('hh',roots,dirs,1.6,.045,D.materials['hair'],H,.5)
    return S

# ---------------- guy
def guy():
    G=empty('guy'); Hd=empty('head',G)
    sk=mat('skin','#E3A181',.45,sss=.25,coat=.12,crough=.35); bump(sk,1.4,.12,.15,6)
    n,l,b=N(sk); tc=n.new('ShaderNodeTexCoord')
    fs=mat('face','#E3A181',.42,sss=.25,coat=.18,crough=.3); bump(fs,1.6,.14,.15,6)
    n,l,b=N(fs); tc=n.new('ShaderNodeTexCoord'); prev=None; mixc=srgb('#E3A181')
    def spot(c,r,col,prev):
        d=n.new('ShaderNodeVectorMath'); d.operation='DISTANCE'; d.inputs[1].default_value=c; l.new(tc.outputs['Object'],d.inputs[0])
        mr=n.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; mr.inputs[1].default_value=r*.3; mr.inputs[2].default_value=r; mr.inputs[3].default_value=.75; mr.inputs[4].default_value=0; l.new(d.outputs['Value'],mr.inputs[0])
        mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; l.new(mr.outputs[0],mx.inputs[0]); 
        if prev: l.new(prev,mx.inputs[6])
        else: mx.inputs[6].default_value=mixc
        mx.inputs[7].default_value=srgb(col); return mx.outputs[2]
    prev=spot((9,0,-13),12,'#A98A80',prev)
    for c,r,col in(((14.5,0,-1.5),6,'#D8584A'),((8,6.5,-3),6,'#DE7460'),((8,-6.5,-3),6,'#DE7460'),((-1,12.5,0),5,'#DB6E5C'),((-1,-12.5,0),5,'#DB6E5C')): prev=spot(c,r,col,prev)
    l.new(prev,b.inputs['Base Color'])
    hair=mat('hair','#2A1A12',.45,coat=.2)
    P=[]; E=lambda c,r,rot=None:P.append(ell('e',c,r,fs,Hd,rot=rot))
    E((-1,0,3.5),(11.6,10.4,11.6));E((1.2,0,-6.5),(9.6,9.9,8));E((6.2,5.2,-3.6),(4.6,4.3,4.1));E((6.2,-5.2,-3.6),(4.6,4.3,4.1))
    E((13,0,-1.2),(4.3,3.7,3.5));E((11.8,2.7,-2.3),(2.3,1.7,1.8));E((11.8,-2.7,-2.3),(2.3,1.7,1.8));E((3.4,0,-13),(6.6,7.4,4.2));E((8.5,0,-12),(3,3.6,2.6))
    P.append(limb('b',[(9.2,0,6.5),(11.2,0,3.2),(12.6,0,0)],[1.6,1.7,2.3],fs,Hd))
    P.append(limb('b',[(7.6,-6.8,5.6),(9.7,-3,6.4),(10,0,6),(9.7,3,6.4),(7.6,6.8,5.6)],2.0,fs,Hd))
    for s in(1,-1):
        v,f=tube(spline([(.5,s*10.2,-3),(1.4,s*11.8,-.5),(.6,s*12.9,2.6),(-1.6,s*13.2,3.6),(-3.2,s*12.8,1.4),(-2.2,s*11.8,-1.8),(-.6,s*10.8,-3.6)],6),1.05,12); P.append(mesh('ear',v,f,fs,Hd)); E((-1.2,s*11.3,.2),(2.3,1.0,3.0))
    P.append(limb('n',[(-2,0,-6),(-4,0,-26)],[7.6,8.6],fs,Hd))
    fuse(P,'headm',.42,7,.55)
    dark=mat('dark','#1A0B0A',.6)
    for s in(1,-1): ell('nos',(13.6,s*1.55,-4.15),(1.15,.75,.75),dark,Hd,rot=(0,.35,0))
    white=mat('eyew','#F4EFE6',.12,coat=1,sss=.1); iris=mat('iris','#4F7FA6',.2,coat=1); pup=mat('pup','#050505',.1,coat=1)
    for s,nm in((1,'L'),(-1,'R')):
        o=empty('eye'+nm,Hd,(8.6,s*4.05,2.0)); ell('ew',(0,0,0),(3.35,)*3,white,o,48,32)
        for ang,r,m in((27,3.40,iris),(13,3.44,pup)):
            v=[(r,0,0)];f=[];K=32;J=8
            for j in range(1,J+1):
                a=math.radians(ang)*j/J
                for k in range(K): v.append((r*math.cos(a),r*math.sin(a)*math.cos(2*math.pi*k/K),r*math.sin(a)*math.sin(2*math.pi*k/K)))
            for k in range(K): f.append((0,1+k,1+(k+1)%K))
            for j in range(J-1):
                for k in range(K): a=1+j*K+k;b_=1+j*K+(k+1)%K; f.append((a,a+K,b_+K,b_))
            mesh('ir',v,f,m,o)
        for nm2,sg in(('lidU',1),('lidD',-1)):
            le=empty(nm2+nm,Hd,(8.6,s*4.05,2.0)); v,f=sph(40,24); v=v*3.62; f=[q for q in f if all(v[i][2]*sg>-.02 for i in q)]
            lo=mesh('lid',v,f,fs,le); so=lo.modifiers.new('s','SOLIDIFY'); so.thickness=.28; so.offset=1
            lsk=mat('lid','#D98E72',.45,sss=.2); lo.data.materials[0]=lsk
        be=empty('brow'+nm,Hd,(10.6,s*4.4,7.0)); roots=[];dirs=[]
        for _ in range(420):
            t=random.random(); roots.append((-abs(t-.35)*2.2+random.gauss(0,.3),s*(-3.6+7.4*t),math.sin(t*2.6)*1.1+random.gauss(0,.5))); dirs.append((.55,s*.9,.35))
        strands('br',roots,dirs,2.0,.12,hair,be,.45)
    roots=[];dirs=[]
    for _ in range(1500):
        s=random.choice((1,-1)); t=random.random()**.8; roots.append((13.2-3.6*t**1.6+random.gauss(0,.35),s*(t*5.2),-5.1-.9*t**2+random.gauss(0,.45))); dirs.append((.5-.3*t,s*(.25+.9*t),-.95+.55*t))
    strands('must',roots,dirs,3.1,.12,hair,Hd,.35,(0,0,-.25))
    mo=empty('mouth',Hd,(10.2,0,-9.6)); ell('mc',(0,0,0),(1.4,3.6,1.7),dark,mo)
    lip=mat('lip','#C4584E',.3,sss=.2,coat=.3)
    v,f=tube([(.55+.5*math.cos(a)*0-.03*(3.6*math.cos(a))**2,3.7*math.cos(a),1.75*math.sin(a)) for a in np.linspace(0,2*math.pi,33)],.6,10,False); mesh('lips',v,f,lip,mo)
    te=mat('teeth','#F3E9CF',.2,coat=.6)
    for i in range(-3,4): ell('tt',(.55-.05*i*i*.6,i*.95,.75),(.5,.47,.75),te,mo,16,10)
    tg=empty('tongue',mo,(.8,-2.2,-.6)); ell('tng',(1.0,0,-.5),(2.4,1.45,.75),mat('tng','#E0566B',.25,coat=.6,sss=.3),tg,rot=(0,.5,0))
    roots=[];dirs=[]
    for _ in range(2600):
        a=random.uniform(.42*math.pi,1.58*math.pi); z=random.uniform(-6,7.5); r=math.sqrt(max(0,1-((z-3.5)/12)**2)); 
        roots.append((-1+11.3*r*math.cos(a),10.2*r*math.sin(a),z)); dirs.append((math.cos(a)*.8+.0,math.sin(a)*.9,.15))
    strands('hr',roots,dirs,3.0,.12,hair,Hd,.6,(0,0,-.5))
    for k in range(7):
        a=random.uniform(-1,1); v,f=tube(spline([(-2,a*3,14.8),(-1+a,a*4,18),(2+a*2,a*6,19.5+a),(5,a*7,18)],6),.1,6); mesh('lone',v,f,hair,Hd)
    # torso, sailor shirt
    st=mat('stripe','#F5F1E8',.85,sheen=.3); n,l,b=N(st); tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'],sx.inputs[0])
    w=n.new('ShaderNodeMath');w.operation='MULTIPLY';w.inputs[1].default_value=1/4.2; l.new(sx.outputs[2],w.inputs[0]); fr=n.new('ShaderNodeMath');fr.operation='FRACT'; l.new(w.outputs[0],fr.inputs[0]); lt=n.new('ShaderNodeMath');lt.operation='LESS_THAN';lt.inputs[1].default_value=.45; l.new(fr.outputs[0],lt.inputs[0])
    mx=n.new('ShaderNodeMix');mx.data_type='RGBA';l.new(lt.outputs[0],mx.inputs[0]);mx.inputs[6].default_value=srgb('#F3EEE2');mx.inputs[7].default_value=srgb('#1D3F78');l.new(mx.outputs[2],b.inputs['Base Color']); bump(st,30,.3,.05,2)
    P=[ell('t',(-7,0,-46),(15,21,26),st,G),ell('t',(-1,0,-60),(19,21,20),st,G),ell('t',(-6,19,-31),(9,9,8.5),st,G),ell('t',(-6,-19,-31),(9,9,8.5),st,G),ell('t',(-5,0,-28),(11,17,8.5),st,G)]
    fuse(P,'shirt',.8,6,.5)
    v,f=tube([(-3.6+9.2*math.cos(a),9.6*math.sin(a),-20.8-1.6*math.cos(a)) for a in np.linspace(math.pi,3*math.pi,40)],1.1,10,False); mesh('collar',v,f,mat('collar','#1D3F78',.85),G)
    for nm in('up','fo','sl','lup','lfo','lsl'):
        r={'up':(5.2,4.6),'lup':(5.2,4.6),'fo':(4.6,3.1),'lfo':(4.6,3.1),'sl':(7.4,7.6),'lsl':(7.4,7.6)}[nm]; Ln={'up':30,'lup':30,'fo':29,'lfo':29,'sl':15,'lsl':15}[nm]
        zs=np.linspace(0,Ln,9); rr=np.interp(zs,[0,Ln*.4,Ln],[r[0],r[0]*1.08,r[1]])
        v,f=tube([(0,0,z) for z in zs],list(rr),28); mesh(nm,v,f,st if 's' in nm else sk)
    roots=[];dirs=[]
    for _ in range(500):
        a=random.uniform(0,6.28);z=random.uniform(3,27);r=np.interp(z,[0,11.6,29],[4.6,4.95,3.1]); roots.append((r*math.cos(a),r*math.sin(a),z));dirs.append((math.cos(a),math.sin(a),1.2))
    strands('ah',roots,dirs,1.8,.05,hair,D.objects['fo'],.5)
    # left hand on table
    LH=empty('lhand'); P=[ell('p',(0,0,1.8),(5,4.6,2.1),sk,LH)]
    for y,l_ in((-3.2,.85),(-1.05,1),(1.1,.97),(3.2,.8)): P.append(limb('f',[(1.5,y,2),(5.5*l_+1,y*1.15,2.2),(9.5*l_+.5,y*1.3,1.05)],[1.3,1.15,.95],sk,LH))
    P.append(limb('f',[(-1,-3.2,2),(2.5,-6.2,1.7),(5.2,-7,1.1)],[1.6,1.35,1.1],sk,LH)); P.append(limb('f',[(-3,0,2.2),(-9,0,4)],[3,3.1],sk,LH)); fuse(P,'lh',.36,5,.5)
    return G
def aim(o,a,b):
    d=V(b)-V(a); o.location=a; o.rotation_mode='QUATERNION'; o.rotation_quaternion=V((0,0,1)).rotation_difference(d)
def arm(S,H,pre,bend):
    S=V(S);H=V(H);d=H-S;L=d.length;a,b=30,29
    if L>a+b-.2: S=H-d.normalized()*(a+b-.2); d=H-S; L=d.length
    x=(a*a-b*b+L*L)/(2*L); h=math.sqrt(max(0,a*a-x*x)); u=d.normalized(); n=V(bend)-u*V(bend).dot(u); n.normalize()
    E=S+u*x+n*h
    aim(D.objects[pre+'up'],S,E);aim(D.objects[pre+'fo'],E,H);aim(D.objects[pre+'sl'],S,E)

# ---------------- fly
def fly():
    F=empty('fly'); B=empty('fbody',F)
    blk=mat('fblk','#20242A',.35,coat=.4,metal=.3); n,l,b=N(blk)
    ab=mat('fab','#0E6E5C',.22,metal=.85,coat=.6); bump(ab,18,.25,.02)
    n,l,b=N(ab); lw=n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.45; cr=n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=srgb('#12A37A'); cr.color_ramp.elements[1].color=srgb('#4A3BC4'); e=cr.color_ramp.elements.new(.5); e.color=srgb('#1577B8'); l.new(lw.outputs['Facing'],cr.inputs[0]); l.new(cr.outputs[0],b.inputs['Base Color'])
    ell('th',(0,0,.44),(.33,.28,.27),blk,B,48,32); ell('ab',(-.56,0,.40),(.44,.31,.29),ab,B,48,32,rot=(0,-.12,0))
    Hh=empty('fhead',B,(.36,0,.46)); ell('hd',(.05,0,0),(.15,.24,.2),blk,Hh)
    base=mat('eb','#4A0A08',.4); dome=mat('ed','#8E0F0A',.16,coat=1,crough=.05,film=520); n,l,b=N(dome); lw=n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5; cr=n.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color=srgb('#7E0A08'); cr.color_ramp.elements[1].color=srgb('#E0481A'); l.new(lw.outputs['Facing'],cr.inputs[0]); l.new(cr.outputs[0],b.inputs['Base Color'])
    import bmesh
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=6,radius=1); pts=np.array([v.co[:] for v in bm.verts]); bm.free()
    dv,df=sph(10,6); dv=dv[:]; 
    keep=[i for i,p in enumerate(dv) if p[2]>-.05]
    for s in(1,-1):
        r=np.array((.185,.165,.235)); c=(.10,s*.185,.035); ell('eb',c,tuple(r*.985),base,Hh,48,32)
        P=pts*r; sel=pts[:,1]*s>-.8; P=P[sel]; NN=(pts[sel]/r); NN/=np.linalg.norm(NN,axis=1)[:,None]
        vs=[];fs=[]
        for p,nn in zip(P,NN):
            q=V((0,0,1)).rotation_difference(V(nn)).to_matrix(); M=np.array(q); o=len(vs)
            w=(dv*np.array((.0052,.0052,.0045)))@M.T+p*.99; vs+=w.tolist(); fs+=[tuple(i+o for i in g) for g in df[:0]]+[tuple(i+o for i in g) for g in df if min(dv[i][2] for i in g)>-.3]
        mesh('eye_d',vs,fs,dome,Hh,loc=c)
    for s in(1,-1):
        v,f=tube([(.2,s*.03,.04),(.25,s*.045,.01),(.27,s*.05,-.05)],[.016,.022,.018],8); mesh('an',v,f,blk,Hh); v,f=tube(spline([(.26,s*.05,-.02),(.32,s*.09,.03),(.36,s*.13,.09)],5),[.006]*11,5); mesh('ar',v,f,blk,Hh)
    v,f=tube(spline([(.12,0,-.14),(.16,0,-.25),(.2,0,-.33)],5),list(np.linspace(.05,.035,11)),10); mesh('pro',v,f,blk,Hh); ell('pp',(.21,0,-.35),(.07,.06,.03),mat('ppm','#5A3A2E',.4),Hh)
    leg=mat('leg','#15161A',.35,coat=.4)
    def Leg(nm,pts):
        g=empty(nm,B); 
        v,f=tube(spline(pts,5),list(np.interp(np.linspace(0,1,5*(len(pts)-1)+1),[0,.2,.45,.7,1],[.045,.055,.034,.024,.016])),8); mesh('l',v,f,leg,g)
        R=[];Dd=[]; sp=spline(pts,12)
        for _ in range(70): i=random.randrange(6,len(sp)-1); R.append(sp[i]); Dd.append((random.gauss(0,1),random.gauss(0,1),random.gauss(0,1)))
        strands('lb',R,Dd,.075,.004,leg,g,.1,ns=3,seg=2); return g
    for s in(1,-1):
        Leg('legF'+('L' if s>0 else 'R'),[(.18,s*.12,.28),(.36,s*.34,.42),(.50,s*.42,.12),(.58,s*.44,.015),(.70,s*.45,.012)])
        Leg('legM'+('L' if s>0 else 'R'),[(0,s*.15,.26),(.02,s*.52,.52),(.02,s*.74,.12),(.02,s*.80,.015),(.05,s*.92,.012)])
        Leg('legB'+('L' if s>0 else 'R'),[(-.16,s*.13,.27),(-.42,s*.40,.56),(-.72,s*.56,.14),(-.80,s*.60,.015),(-.93,s*.64,.012)])
    wm=mat('wing','#DCE9F2',.12,alpha=.22,film=420,coat=.5); vein=mat('vein','#2B2420',.5)
    for s,nm in((1,'wL'),(-1,'wR')):
        w=empty(nm,B,(-.02,s*.17,.66)); K=30; top=[];bot=[]
        for k in range(K+1):
            t=k/K; top.append((-1.25*t,s*(.05+.10*math.sin(t*3.0)-.0),.02*math.sin(t*3))); bot.append((-1.25*t,s*(.05+.10*math.sin(t*3.0)+.44*math.sin(math.pi*t**.75)**.8),.03*math.sin(t*5)))
        v=[];f=[]
        for a,b_ in zip(top,bot):
            for j in range(9): q=j/8; v.append(V(a).lerp(V(b_),q)+V((0,0,.012*math.sin(q*9+a[0]*6))))
        for k in range(K):
            for j in range(8): a=k*9+j; f.append((a,a+1,a+10,a+9))
        mesh('wm',v,f,wm,w)
        for j,(e0,e1) in enumerate(((0,1),(0,.93),(0,.86),(0,.7),(.0,.5))):
            pts=[V(top[k]).lerp(V(bot[k]),j/4*(min(1,k/K*2.2))) for k in range(K+1)][:int(e1*K)+1]; vv,ff=tube(pts,list(np.linspace(.013,.004,len(pts))),6); mesh('vn',vv,ff,vein,w)
        for k0 in(12,19): vv,ff=tube([V(top[k0]).lerp(V(bot[k0]),q) for q in(.25,.5,.75)],.004,5); mesh('vn',vv,ff,vein,w)
    R=[];Dd=[]
    for c,r,nn in(((0,0,.44),(.33,.28,.27),420),((-.56,0,.40),(.44,.31,.29),420)):
        for _ in range(nn):
            d=V((random.gauss(0,1),random.gauss(0,1),abs(random.gauss(0,1))*.9-.1)).normalized(); R.append(V(c)+V((d.x*r[0],d.y*r[1],d.z*r[2]))); Dd.append(d+V((-1.0,0,.1)))
    strands('hairs',R,Dd,.17,.0045,blk,B,.15,ns=3,seg=3)
    R=[];Dd=[]
    for _ in range(120): d=V((random.uniform(-.3,1),random.gauss(0,.35),random.gauss(0,.9))).normalized(); R.append((.05+d.x*.15,d.y*.24,d.z*.2)); Dd.append(d)
    strands('hh2',R,Dd,.09,.003,blk,Hh,.15,ns=3,seg=2)
    return F

# ---------------- kitchen
def box(name,lo,hi,m,bev=.6,par=None):
    lo=np.array(lo,float);hi=np.array(hi,float); v=[(x,y,z) for x in(lo[0],hi[0]) for y in(lo[1],hi[1]) for z in(lo[2],hi[2])]
    f=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]; o=mesh(name,v,f,m,par,False)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3
    return o
def kitchen():
    n=768; a=np.ones((n,n,3),np.float32)*hexc('#F7F3E6'); q=(np.arange(n)%192)/192; X,Y=np.meshgrid(q<.5,q<.5); c=hexc('#2FA7A0')
    a=np.where((X&Y)[...,None],c,np.where((X|Y)[...,None],a*.5+c*.5,a)); 
    im=img('ging',a); tm=mat('cloth','#ffffff',.28,coat=.5,crough=.12); nn,l,b=N(tm); tc=nn.new('ShaderNodeTexCoord'); mp=nn.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/12,1/12,1); tx=nn.new('ShaderNodeTexImage'); tx.image=im; l.new(tc.outputs['Object'],mp.inputs[0]); l.new(mp.outputs[0],tx.inputs[0]); l.new(tx.outputs[0],b.inputs['Base Color']); bump(tm,9,.12,.02,4)
    box('table',(-46,-60,-4),(75,60,0),tm,1.2)
    wall=mat('wall','#E9C98F',.9); ceil=mat('ceil','#EFE8DA',.9); cab=mat('cab','#2E7F86',.35,coat=.3); wood=mat('wood','#8A5429',.5); metal=mat('met','#D9D9D9',.2,metal=1)
    box('ceil',(-190,-170,170),(190,170,174),ceil,0); box('w1',(-194,-170,-80),(-190,170,174),wall,0); box('w2',(190,-170,-80),(194,170,174),wall,0); box('w3',(-190,-174,-80),(190,-170,174),wall,0); box('floor',(-190,-170,-84),(190,170,-80),wood,0)
    for lo,hi in(((-190,170,-80),(190,174,20)),((-190,170,130),(190,174,174)),((-190,170,20),(-110,174,130)),((40,170,20),(190,174,130))): box('w4',lo,hi,wall,0)
    fr=mat('frame','#FFFFFF',.4)
    for lo,hi in(((-110,167,20),(40,172,25)),((-110,167,125),(40,172,130)),((-110,167,20),(-105,172,130)),((35,167,20),(40,172,130)),((-38,167,20),(-33,172,130))): box('fr',lo,hi,fr,.5)
    for y in range(-160,150,52):
        box('cabu',(-189,y,70),(-160,y+50,135),cab,1); ell('kn',(-158,y+6,78),(1.6,)*3,metal)
        box('cabl',(-189,y,-80),(-140,y+50,2),cab,1)
    box('top',(-189,-165,2),(-137,150,6),wood,1)
    cols=['#D9482B','#F0B429','#5B8C3A','#E8E1D0','#7A3E8E','#D9482B','#2E6FB0']
    for i,y in enumerate(range(-130,140,36)): 
        h=random.uniform(12,22); K=28; prof=[(0.01,0),(6.4,0),(7,.8),(7,h),(6,h+1.6),(6,h+2),(6.5,h+2),(6.5,h+4.6),(6,h+5),(.01,h+5)]; v=[];f=[]
        for r,z in prof:
            for k in range(K): v.append((-160+r*math.cos(2*math.pi*k/K),y+r*math.sin(2*math.pi*k/K),6+z))
        for p in range(9):
            for k in range(K): a_=p*K+k;b_=p*K+(k+1)%K; f.append((a_,b_,b_+K,a_+K))
        o=mesh('jar',v,f,mat('j%d'%i,cols[i%7],.25,coat=.6)); o.data.materials.append(metal)
        for q in o.data.polygons:
            if q.index>=5*K: q.material_index=1
    box('fridge',(-188,-168,-80),(-130,-118,110),mat('frg','#F1EDE2',.25,coat=.5),4)
    # pendant
    pe=empty('pend',None,(26,34,92)); K=48; prof=[(3,20),(5,17),(12,11),(19,4),(22,0)]; v=[];f=[]
    for r,z in prof:
        for k in range(K): v.append((r*math.cos(2*math.pi*k/K),r*math.sin(2*math.pi*k/K),z))
    for p in range(4):
        for k in range(K): a_=p*K+k;b_=p*K+(k+1)%K; f.append((a_,b_,b_+K,a_+K))
    o=mesh('shade',v,f,mat('shade','#E8642C',.35,coat=.4),pe); s=o.modifiers.new('s','SOLIDIFY'); s.thickness=.6; o.modifiers.new('ss','SUBSURF').render_levels=1
    ell('bulb',(0,0,5),(5,5,6.5),mat('bulb','#FFE2A8',.3,emis=9,ecol='#FFD28A'),pe); v,f=tube([(0,0,20),(0,0,80)],.4,6); mesh('cord',v,f,mat('cord','#222222'),pe)
    # props
    jam=mat('jam','#B3081C',.06,trans=.55,ior=1.4,coat=1); P=[ell('j',(-1.7,1.5,.0),(.85,.62,.30),jam),ell('j',(-2.4,1.1,.0),(.45,.5,.2),jam),ell('j',(-1.2,2.1,0),(.45,.35,.2),jam)]; 
    J=empty('jam'); 
    for p in P: p.parent=J
    fuse(P,'jamm',.05,4,.5)
    por=mat('porc','#FBF8F0',.15,coat=1); prof=[(0,.5),(6,.5),(8,1.2),(12,2.8),(12.4,3.0),(12,3.2),(8,1.7),(6,1.0),(0,1.0)]; v=[];f=[]
    for r,z in prof:
        for k in range(64): v.append((max(r,.001)*math.cos(2*math.pi*k/64),max(r,.001)*math.sin(2*math.pi*k/64),z))
    for p in range(len(prof)-1):
        for k in range(64): a_=p*64+k;b_=p*64+(k+1)%64; f.append((a_,b_,b_+64,a_+64))
    mesh('saucer',v,f,por,None,loc=(-6,21,0)); ell('jm2',(-6,21,1.2),(5,4.5,1.3),jam)
    prof=[(.01,0),(4.4,0),(4.8,.5),(5,9.6),(4.75,9.8),(4.5,9.6),(4.3,7.6),(.01,7.6)]; v=[];f=[]
    for r,z in prof:
        for k in range(48): v.append((r*math.cos(2*math.pi*k/48),r*math.sin(2*math.pi*k/48),z))
    for p in range(len(prof)-1):
        for k in range(48): a_=p*48+k;b_=p*48+(k+1)%48; f.append((a_,b_,b_+48,a_+48))
    o=mesh('mug',v,f,mat('mug','#F0B429',.2,coat=.8),None,loc=(-16,-25,0)); o.data.materials.append(mat('tea','#5A2408',.05,coat=1))
    for q in o.data.polygons:
        if q.index>=6*48: q.material_index=1
    cb=mat('crumb','#D9A25A',.9); bump(cb,8,1,.1)
    for i in range(16):
        x,y=random.uniform(-9,9),random.uniform(-9,9); 
        if math.hypot(x,y)<1.6: x+=3
        r=random.uniform(.07,.28); o=ell('cr%d'%i,(x,y,r*.5),(r,r*.8,r*.6),cb,None,8,6,rot=(random.random()*3,)*3)
def lights():
    w=D.worlds.new('w'); C.scene.world=w; w.use_nodes=True; bg=w.node_tree.nodes['Background']; bg.inputs[0].default_value=(.55,.75,1,1); bg.inputs[1].default_value=1.0
    def area(n,loc,tgt,size,sy,e,col):
        L=D.lights.new(n,'AREA'); L.shape='RECTANGLE'; L.size=size; L.size_y=sy; L.energy=e; L.color=col; o=D.objects.new(n,L); link(o); o.location=loc; o.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
    area('win',(-35,160,78),(-35,0,20),140,100,5.2e5,(1,.93,.82))
    area('fill',(120,-120,120),(-40,0,40),120,120,1.3e5,(.72,.85,1))
    area('rim',(-150,-90,140),(-50,0,50),60,60,2.2e5,(1,.72,.45))
    s=D.lights.new('sun','SUN'); s.energy=3.2; s.angle=.02; s.color=(1,.86,.66); o=D.objects.new('sun',s); link(o); o.rotation_euler=(V((0,0,0))-V((-60,170,110))).to_track_quat('-Z','Y').to_euler()
import os
FONT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','InterDisplay-Black.otf')
def camera():
    c=D.cameras.new('cam'); o=D.objects.new('cam',c); link(o); C.scene.camera=o; c.clip_start=.02; c.clip_end=1000; return o
def look(o,loc,tgt,roll=0):
    o.location=loc; q=(V(tgt)-V(loc)).to_track_quat('-Z','Y'); o.rotation_mode='QUATERNION'; o.rotation_quaternion=q@Quaternion((0,0,1),roll)
def build():
    reset(); guy(); s=slipper(None); fly(); kitchen(); lights(); camera(); setup()
def setup():
    r=C.scene; r.render.engine='CYCLES'; c=r.cycles; c.device='CPU'; c.samples=24; c.use_adaptive_sampling=True; c.adaptive_threshold=.04; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=5; c.diffuse_bounces=2; c.glossy_bounces=3; c.transmission_bounces=4; c.transparent_max_bounces=6; c.caustics_reflective=False; c.caustics_refractive=False; c.sample_clamp_indirect=4
    r.render.use_persistent_data=True; r.render.threads_mode='FIXED'; r.render.threads=2; r.render.fps=30
    r.view_settings.view_transform='AgX'; r.view_settings.look='AgX - Medium High Contrast'
    r.render.image_settings.file_format='PNG'
# poses
def expr(look_at=None,cross=0,lid=.55,lidd=.25,brow=0,browh=0,mouth=1,tongue=True):
    C.view_layer.update()
    for s,nm in((1,'L'),(-1,'R')):
        e=D.objects['eye'+nm]; Hd=D.objects['head']
        if look_at is not None:
            M=Hd.matrix_world.inverted(); d=(M@V(look_at))-e.location; e.rotation_mode='QUATERNION'; e.rotation_quaternion=V((1,0,0)).rotation_difference(d)
        U=D.objects['lidU'+nm]; U.rotation_euler=(0,.15-lid*.75,0) ; Dn=D.objects['lidD'+nm]; Dn.rotation_euler=(0,(1-lidd)*1.0-.1,0)
        b=D.objects['brow'+nm]; b.rotation_euler=(s*brow,0,0); b.location.z=7.0+browh
    m=D.objects['mouth']; m.scale=(1,1,mouth); t=D.objects['tongue']; t.scale=(1,1,1) if tongue else (.01,.01,.01)
def guypose(x,y=0,z=62,pitch=0,hp=0,hr=0,hy=0,lean=0):
    g=D.objects['guy']; g.location=(x,y,z); g.rotation_euler=(0,lean,0); h=D.objects['head']; h.rotation_euler=(hr,hp,hy)
def armpose(bend=(0,-1,-.4)):
    C.view_layer.update(); g=D.objects['guy'].matrix_world; h=D.objects['slipper'].matrix_world
    arm(g@V((-6,-20,-31)),h@V((-21,0,2.3)),'',bend)
    LH=D.objects['lhand']; arm(g@V((-6,20,-31)),LH.matrix_world@V((-7,0,3.6)),'l',(-.3,1,.2))
