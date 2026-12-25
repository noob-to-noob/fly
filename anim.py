from scene import *
import scene
def ss(a,b,x):
    t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
def mix(a,b,t): return a+(b-a)*t
def mv(a,b,t): return V(a).lerp(V(b),t)
O=lambda n:D.objects[n]
UP=((-24,-15,57),(0,-.80,.28)); DN=((0,0,.1),(0,.02,.06))
def slap(s,extra=0):
    """s 0 raised .. 1 contact, arc about the elbow"""
    a=V(UP[0]);b=V(DN[0]); p=a.lerp(b,s); p.x+=9*math.sin(math.pi*s); p.z+=5*math.sin(math.pi*s)
    e=[mix(UP[1][i],DN[1][i],(s if s<0 else s**1.15)) for i in range(3)]; e[1]-=extra
    sl=O('slipper'); sl.location=p; sl.rotation_euler=e
def flypose(loc=(0,0,0),yaw=0,pitch=0,roll=0,head=(0,0,0),wing=.35,wz=0,rub=0,t=0,tuck=0):
    f=O('fly'); f.location=loc; f.rotation_euler=(roll,pitch,yaw); O('fhead').rotation_euler=head
    for s,n in((1,'L'),(-1,'R')):
        O('w'+n).rotation_euler=(s*wz,0,-s*wing)
        O('legF'+n).rotation_euler=((0,-.25*rub+rub*.16*math.sin(t*30+s*1.5),-s*.42*rub)); O('legF'+n).location=(0,0,.1*rub)
        for q,k in(('F',1),('M',.6),('B',.5)):
            if tuck: O('leg'+q+n).rotation_euler=(-s*tuck*.7*k,(.5 if q=='B' else -.3)*tuck,0)
def cam(loc,tgt,lens,roll=0,dof=None,fs=2.8):
    c=O('cam'); look(c,loc,tgt,roll); c.data.type='PERSP'; c.data.lens=lens; c.data.sensor_fit='VERTICAL'; c.data.sensor_height=36
    c.data.dof.use_dof=dof is not None
    if dof: c.data.dof.focus_distance=dof; c.data.dof.aperture_fstop=fs
def S1(f):
    t=f/30; w=.5*math.sin(t*22)*.02
    if f<24: s=-.0+.012*math.sin(t*17); ex=.0
    elif f<31: k=ss(24,31,f); s=-.13*k; ex=.12*k
    else: k=(f-31)/7; s=-.13+1.13*min(1.0,max(0,k))**1.5; ex=.12*(1-min(1,k))
    slap(s,ex); hit=max(0,min(1,(f-31)/6)); br=ss(24,31,f)
    guypose(-63-2*br+12*hit,1,64+1.5*br-4*hit,lean=.10-.05*br+.16*hit,hp=.30+.1*hit,hr=-.06+.05*math.sin(t*3))
    O('lhand').location=(-36,25,0); O('lhand').rotation_euler=(0,0,-.35)
    expr((0,0,0),lid=.62+.25*br,lidd=.4-.1*br,brow=.36,browh=-1.1+.9*br,mouth=.7+.5*br); armpose()
    flypose((0,0,0),yaw=math.pi+.42,wing=.32,rub=1 if f<30 else 0,t=t,head=(0,-.05,.06*math.sin(t*9)))
    k=ss(0,40,f); O('fly').scale=(1.8,)*3; cam(mv((4.9,2.0,1.95),(4.3,1.7,1.8),k),(-30,-5,14.6),16.5,dof=6,fs=1.2)
def S2(f): # 0..40 macro -> eye
    slap(.30+.002*f); guypose(-58,1,63,lean=.15,hp=.33); O('lhand').location=(-36,25,0); expr((0,0,0),lid=.8,lidd=.4,brow=.36,mouth=1); armpose()
    k=ss(5,11,f)-.12*ss(11,15,f); flypose((0,0,0),yaw=.0,wing=.32,rub=1-ss(3,6,f),t=f/30,head=(.0,-.62*k,.28*k),pitch=-.05*k)
    C.view_layer.update(); H=O('fhead').matrix_world; e=H@V((.24,.24,.09)); n=(H.to_3x3()@V((.75,.62,.22))).normalized()
    z=max(0,ss(15,40,f))**1.6; far=V((2.3,.85,.80)); near=e+n*.16; p=far.lerp(near,z); tg=V((.25,.03,.47)).lerp(e,ss(12,26,f)); cam(p,tg,mix(44,30,z),roll=.03,dof=max(.03,(p-e).length-.02),fs=mix(16,9,z))
def pov(loc,dirn,roll=0):
    c=O('cam'); d=V(dirn); look(c,loc,V(loc)+d,roll); c.data.type='PANO'; c.data.panorama_type='FISHEYE_EQUISOLID'; c.data.fisheye_lens=14.5; c.data.fisheye_fov=math.pi; c.data.sensor_fit='VERTICAL'; c.data.sensor_height=36; c.data.sensor_width=36; c.data.dof.use_dof=False
PN=224
def S3(f):
    t=f/(PN-1); O('fly').location=(0,0,-50)
    u=min(1,f/202)              # progress to contact
    s=-.13+1.13*(.42*u+.58*max(0,u)**2.1)
    if f<=202: slap(min(s,.985))
    else: slap(.985)
    guypose(-65+12*ss(0,1,u),1,64-4*u,lean=.06+.2*u,hp=.30+.12*u,hr=-.05+.07*math.sin(u*5)); O('lhand').location=(-36,25,0); O('lhand').rotation_euler=(0,0,-.35)
    expr((0,0,0),lid=.75+.25*u,lidd=.35,brow=.38,browh=-.6,mouth=.7+.9*u); armpose()
    e=ss(176,206,f); loc=V((.35,0,.75)).lerp(V((17,-13,4.5)),e**1.3); loc.z+=2.5*math.sin(math.pi*e)
    base=V((-.62,-.06,.72)).normalized(); d2=(V((0,0,2.2))-V((17,-13,4.5))).normalized()
    look_=ss(150,170,f)*(1-ss(182,196,f)); d=base.lerp(V((-.2,-.6,.62)),look_*.6).lerp(d2+V((0,0,.22)),ss(181,206,f)).normalized()
    if f>202:
        a=math.exp(-(f-202)/6)*math.sin((f-202)*2.3); d=(d+V((0,0,a*.06))).normalized()
    pov(loc,d,roll=.03*math.sin(f/19)+.35*math.sin(math.pi*ss(172,210,f)))
def S4(f): # slam from outside, 26f
    s=min(1,.40+.60*max(0,f/6)**1.4) if f<6 else 1
    slap(s); 
    if f>=6: O('slipper').location.z+=.5*math.exp(-(f-6)/3)*abs(math.sin((f-6)*1.1))
    h=min(1,f/6); guypose(-56+4*h,1,61-1*h,lean=.2+.06*h,hp=.40); O('lhand').location=(-36,25,0); O('lhand').rotation_euler=(0,0,-.35)
    expr((3,0,0),lid=.9,lidd=.2,brow=.38,browh=.2,mouth=1.6); armpose()
    k=(f+1.5)/14; p=V((0,0,0)).lerp(V((28.2,-15.2,5.4)),min(1.5,k)); p.z+=2.2*math.sin(min(3.1,k*3)); O('fly').scale=(1.5,)*3
    fl=math.sin(f*2.4); flypose(p,yaw=-.42,pitch=-.35,roll=.25*math.sin(f*.7),wing=1.35,wz=.9*fl,tuck=1,head=(0,-.1,0))
    for i in range(16):
        o=O('cr%d'%i); 
        if 'h' not in o: o['h']=list(o.location)
        q=V(o['h']); tt=max(0,f-6)/30; d=math.hypot(q.x,q.y)+.1; vz=95*(1+.5*math.sin(i*7)); z=max(q.z,q.z+vz*tt-.5*560*tt*tt); o.location=(q.x*(1+3.2*min(tt,.33)),q.y*(1+3.2*min(tt,.33)),z); o.rotation_euler=(tt*20*i,tt*14,0)
    sh=math.exp(-max(0,f-6)/4)*(f>=6); c=V((29,-17,4.4)); c.z+=.9*sh*math.sin(f*2.7); cam(c,(-10,0,13+1.0*sh*math.cos(f*3.1)),24,roll=.02*sh*math.sin(f*2.1)+.04,dof=30,fs=1.2)
def S5(f): # 0..89 punchline
    t=f/30; g=O('guy'); hx=-58
    look_=ss(0,6,f); land=20
    guypose(hx,0,62,lean=.03,hp=.12-.05*ss(land,land+4,f)+.02*math.sin(t*2),hr=.06*(1-ss(land,land+5,f)),hy=-.32*(1-ss(land,land+6,f)))
    C.view_layer.update(); H=O('head').matrix_world; nose=H@V((16.6,.2,1.15))
    sl=O('slipper')
    # inspect sole, then drop, then raise by the ear, then smack
    a=((-37,-13,58),(1.15,-1.45,.35)); 
    insp=V((-37,-11.5,58)); low=V((-34,-27,34)); hi=V((-30,-19,65)); end=V((-40.5,0,60.5))
    ei=Euler((0,-1.30,2.55)).to_quaternion(); eh=Euler((0,-1.15,2.35)).to_quaternion(); ee=Euler((0,-1.5,math.pi-.0)).to_quaternion()
    k1=ss(land-2,land+8,f);k2=ss(46,60,f);k3=max(0,min(1,(f-78)/5))**1.6
    p=insp.lerp(low,k1).lerp(hi,k2).lerp(end,k3); q=ei.slerp(eh,k1).slerp(ee,k3); wob=.03*math.sin(f*1.9)*ss(60,64,f)*(1-k3)
    sl.location=p; sl.rotation_mode='QUATERNION'; sl.rotation_quaternion=q@Euler((0,wob,0)).to_quaternion()
    C.view_layer.update(); tgt=V((-36,-9,60)).lerp(nose,ss(land+1,land+4,f))
    wide=ss(land+1,land+5,f); mad=ss(46,56,f)
    expr(tgt,lid=mix(mix(.72,1.12,wide),.62,mad),lidd=mix(mix(.35,.0,wide),.45,mad),brow=mix(mix(.05,-.25,wide),.42,mad),browh=mix(mix(.3,2.4,wide),-1.2,mad),mouth=mix(mix(.5,1.05,wide),.6,mad),tongue=mad>.5)
    O('lhand').location=(-36,30,0); armpose((0,-1,-.6))
    # fly comes in and lands
    k=ss(4,land,f); n=(H.to_3x3()@V((1,0,.55))).normalized(); pth=V((-20,24,74)).lerp(nose,k)+V((3*math.sin(k*9),4*math.sin(k*7),2.5*math.sin(k*11)))*(1-k)
    fl=math.sin(f*2.4)
    if f<land: flypose(pth,yaw=math.pi+.5*(1-k),pitch=-.3,wing=1.35,wz=.9*fl,tuck=1); O('fly').scale=(1.7,)*3
    else: flypose(nose,yaw=.35,pitch=.45,wing=.32,rub=1 if f<77 else 0,t=t,head=(0,-.1,.12*math.sin(t*8))); O('fly').scale=(2.0,)*3
    if f>=77: flypose(nose+V((1.2,1.7,2.2))*(f-76)**1.2,yaw=.8,pitch=-.5,wing=1.35,wz=.9*fl,tuck=1)
    z=ss(land+4,60,f); cam((mix(-4,-9,z),mix(-1,-1,z),mix(60,61.5,z)),(-50,-3.5+1.5*z,61),mix(25,26,z),dof=mix(36,30,z),fs=1.0)
SH=dict(S1=(S1,38),S2=(S2,41),S3=(S3,PN),S4=(S4,24),S5=(S5,84))
def dyn():
    out=[]
    for o in D.objects:
        if o.type in('EMPTY','CAMERA') or o.name in('up','fo','sl','lup','lfo','lsl') or o.name.startswith('cr') : out.append(o)
    return out
def bake(name,frames,blur=.5):
    fn,_=SH[name]; ds=dyn()
    for f in frames:
        fn(f); prev={}
        for o in ds:
            o.keyframe_insert('location',frame=f+10); o.keyframe_insert('rotation_quaternion' if o.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f+10); o.keyframe_insert('scale',frame=f+10)
        c=O('cam').data
        for p in('lens',): c.keyframe_insert(p,frame=f+10)
        c.dof.keyframe_insert('focus_distance',frame=f+10); c.dof.keyframe_insert('aperture_fstop',frame=f+10)
    r=C.scene.render; r.use_motion_blur=blur>0; r.motion_blur_shutter=blur
RES=dict(S3=(270,480,20))
def res(name,w=720,h=1280,s=14):
    r=C.scene.render; w,h,s=RES.get(name,(w,h,s)); r.resolution_x=w; r.resolution_y=h; C.scene.cycles.samples=s
