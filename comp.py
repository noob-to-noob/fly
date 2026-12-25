import numpy as np, cv2, os, sys, subprocess, math
from PIL import Image, ImageDraw, ImageFont
W,H=1080,1920; FT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','Montserrat.ttf')
YEL=(255,214,40); WHT=(255,255,255)
def font(sz,w=900):
    f=ImageFont.truetype(FT,sz); f.set_variation_by_axes([w]); return f
# segments: name, frames
SEG=[('S1',list(range(0,35))),('FZ',list(range(25))),('S2',list(range(0,41))),('S3',list(range(0,198))),('S4',list(range(0,18))),('S5',list(range(0,62))+list(range(68,84)))]
ST={};n=0
for k,f in SEG: ST[k]=n; n+=len(f)
TOT=n
CAP=[
 (ST['S1'],ST['S1']+31,[('WHAT A FLY SEES',WHT,100),('WHEN YOU TRY',WHT,100),('TO SWAT IT',YEL,132)],1130),
 (ST['FZ']+1,ST['FZ']+25,[("FOR YOU, IT'S",WHT,96),('0.2 SECONDS',YEL,128)],1130),
 (ST['S2']+3,ST['S2']+31,[('FOR THE FLY…',WHT,118)],420),
 (ST['S3']+6,ST['S3']+38,[('YOU SEE',WHT,88),('60 FRAMES',WHT,118),('PER SECOND',WHT,88)],1330),
 (ST['S3']+38,ST['S3']+76,[('A FLY SEES',WHT,92),('250',YEL,230)],1330),
 (ST['S3']+80,ST['S3']+118,[('SO YOUR SLIPPER',WHT,92),('JUST CRAWLS',YEL,122)],1330),
 (ST['S3']+122,ST['S3']+156,[('IT ALREADY KNOWS',WHT,92),('WHERE TO JUMP',YEL,112)],1400),
 (ST['S3']+160,ST['S3']+194,[('IT EVEN READ',WHT,96),('YOUR SHOE SIZE',YEL,112)],1420),
 (ST['S5']+27,ST['S5']+60,[('MISSED.',YEL,170)],1400)]
def capimg(lines):
    hs=[int(s*1.06) for _,_,s in lines]; im=Image.new('RGBA',(W,sum(hs)+80),(0,0,0,0)); d=ImageDraw.Draw(im); y=40; mask=Image.new('L',im.size,0); dm=ImageDraw.Draw(mask)
    for (t,c,s),h in zip(lines,hs):
        f=font(s); 
        while d.textlength(t,font=f)>960: s-=2; f=font(s)
        d.text((W/2,y+h/2+7),t,font=f,anchor='mm',fill=(0,0,0,255),stroke_width=13,stroke_fill=(0,0,0,255)); d.text((W/2,y+h/2),t,font=f,anchor='mm',fill=c+(255,),stroke_width=11,stroke_fill=(0,0,0,255)); d.text((W/2,y+h/2),t,font=f,anchor='mm',fill=c+(255,)); y+=h
    a=np.array(im); a[...,:3]=a[...,2::-1]; return a
CI=[(a,b,capimg(l),cy) for a,b,l,cy in CAP]
def over(fr,im,cx,cy,sc,al=1):
    if sc!=1: im=cv2.resize(im,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA if sc<1 else cv2.INTER_LINEAR)
    h,w=im.shape[:2]; x=int(cx-w/2);y=int(cy-h/2); x0,y0=max(0,x),max(0,y);x1,y1=min(W,x+w),min(H,y+h)
    s=im[y0-y:y1-y,x0-x:x1-x]; a=(s[...,3:].astype(np.float32)/255*al); r=fr[y0:y1,x0:x1]; r[:]=(r*(1-a)+s[...,:3]*a).astype(np.uint8)
def caps(fr,n):
    for a,b,im,cy in CI:
        if a<=n<b:
            k=n-a; sc=[.72,1.10,1.05,1.0][min(3,k)] if a>0 else 1.0; over(fr,im,W/2,cy,sc*(1+.0009*k),1 if b-n>2 else (b-n)/3)
# timer
TF=font(104); TL=font(40,800)
def timer(fr,ms):
    im=Image.new('RGBA',(620,230),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle((50,16,570,214),44,fill=(8,8,16,190)); d.text((310,62),'TIME TO IMPACT',font=TL,anchor='mm',fill=(190,200,220,255))
    t='0.%03d'%ms; col=(255,74,60,255) if ms<60 else (255,255,255,255); xs=[104,154,206,280,354]
    for ch,xx in zip(t,xs): d.text((xx,142),ch,font=TF,anchor='mm',fill=col)
    d.text((416,152),'sec',font=font(56,800),anchor='lm',fill=col); a=np.array(im); a[...,:3]=a[...,2::-1]; over(fr,a,W/2,330,1)
# hex eye
hw=20.0; hr=hw/math.sqrt(3); yy,xx=np.mgrid[0:H,0:W].astype(np.float32); 
def hexmap():
    dy=1.5*hr; best=np.full((H,W),1e9,np.float32); ex=np.zeros((H,W),np.float32);ey=ex.copy()
    for off in(0,1):
        row=np.round((yy/dy-off)/2)*2+off; cxo=(row%2)*hw/2; col=np.round((xx-cxo)/hw); cx=col*hw+cxo; cy=row*dy; d=(xx-cx)**2+(yy-cy)**2; m=d<best; best[m]=d[m]; ex[m]=cx[m]; ey[m]=cy[m]
    return ex,ey
HX,HY=hexmap(); dx=(xx-HX)/(hw/2);dy_=(yy-HY)/(hw/2)
ed=np.maximum.reduce([abs(dx),abs(dx*.5+dy_*.866),abs(dx*.5-dy_*.866)])
shade=np.clip((1.0-ed)/.16,0,1); shade=shade*shade*(3-2*shade); dome=1.10-.38*ed**2-.16*(dx*.45+dy_*.75); SHD=(.10+.90*shade)*dome
spec=np.exp(-(((dx+.30)**2+(dy_+.42)**2)/.055))*shade*.30
rnd=np.random.default_rng(1).random((400,400)).astype(np.float32); RI=rnd[(np.round(HY/(1.5*hr)).astype(int))%400,(np.round(HX/(hw/2)).astype(int))%400]
rx=(xx-W/2)/(W*.60); ry=(yy-H/2)/(H*.565); rr=np.sqrt(np.abs(rx)**2.6+np.abs(ry)**2.6); RH=np.sqrt(np.abs((HX-W/2)/(W*.60))**2.6+np.abs((HY-H/2)/(H*.565))**2.6); VIG=np.clip((1.06-RH)/.42,0,1); VIG=.04+.96*VIG*VIG*(3-2*VIG)
M3=lambda a:cv2.merge([a.astype(np.float32)]*3)
A3=M3(SHD*VIG*(.94+.12*RI)*1.12); S3_=M3(spec*VIG)
HXm,HYm=HX.astype(np.float32),HY.astype(np.float32)
CM=np.array([[1.06,.16,.06],[.02,.98,-.02],[.10,.36,.36]],np.float32) # B,G,R rows
def eye(src,dt=.14):
    s=cv2.resize(src,(270,480),interpolation=cv2.INTER_AREA); s=cv2.blur(s,(5,5)).astype(np.float32)/255
    s=cv2.transform(s,CM); l=s.mean(2,keepdims=True); s=l+(s-l)*1.45; hi=np.clip((l-.72)/.28,0,1); s=s+hi*np.array([.22,-.12,.10],np.float32); s=np.clip((s-.06)*1.12,0,1.2)
    m=cv2.remap(s,HXm/4-.4,HYm/4-.4,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    det=cv2.resize(s,(W,H),interpolation=cv2.INTER_LINEAR); m=m*(1-dt)+det*dt
    o=m*A3+S3_*(m*.8+.25); return np.clip(o*255,0,255).astype(np.uint8)
VG=M3(1-.26*np.clip((np.hypot((xx-W/2)/(W*.72),(yy-H/2)/(H*.62))-.45)/.7,0,1)**1.5)
G=[cv2.resize(np.random.default_rng(i).normal(0,4.2,(H//1,W//1)).astype(np.float32),(W,H)) for i in range(6)]
def fin(s,n):
    u=cv2.resize(s,(W,H),interpolation=cv2.INTER_LANCZOS4); b=cv2.GaussianBlur(u,(0,0),1.6); u=cv2.addWeighted(u,1.45,b,-.45,0); f=u.astype(np.float32); l=f.mean(2,keepdims=True); f=(l+(f-l)*1.14); f=(f-128)*1.06+130; f=f*VG+G[n%6][...,None]; return np.clip(f,0,255).astype(np.uint8)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
def raw(name,f,cache={}):
    p='r/%s/%04d.png'%(name,f); 
    if os.path.exists(p): return cv2.imread(p)
    a,b=[cv2.imread('r/%s/%04d.png'%(name,g)) for g in(f-1,f+1)]
    if a is None or b is None: raise SystemExit('missing %s %d'%(name,f))
    ga,gb=[cv2.cvtColor(x,cv2.COLOR_BGR2GRAY) for x in(a,b)]; F=dis.calc(ga,gb,None); B=dis.calc(gb,ga,None); h,w=ga.shape; Y,X=np.mgrid[0:h,0:w].astype(np.float32)
    A=cv2.remap(a,X-F[...,0]*.5,Y-F[...,1]*.5,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); Bb=cv2.remap(b,X-B[...,0]*.5,Y-B[...,1]*.5,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); o=cv2.addWeighted(A,.5,Bb,.5,0); return cv2.addWeighted(o,1.16,cv2.GaussianBlur(o,(0,0),1.0),-.16,0)
def zoom(im,z,dx=0,dy=0):
    h,w=im.shape[:2]; return cv2.warpAffine(im,np.float32([[z,0,(1-z)*w/2+dx],[0,z,(1-z)*h/2+dy]]),(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def frame(seg,f,clean=False):
    n=ST[seg]+(f-6 if seg=='S5' and f>=68 else f)
    if seg=='S1': o=fin(raw('S1',f),n)
    elif seg=='FZ':
        s=cv2.imread('r/FZ.png') if os.path.exists('r/FZ.png') else raw('S1',35); k=f/24; o=fin(zoom(s,1.0+.10*(1-(1-k)**3)),n); g=o.mean(2,keepdims=True); o=np.clip(g*.45+o*.55+np.array([14,4,-6]),0,255).astype(np.uint8)
        if f<2: o=cv2.addWeighted(o,.55,np.full_like(o,255),.45,0)
    elif seg=='S2':
        o=fin(raw('S2',f),n)
        if f>=31:
            k=(f-30)/10; z=eye(raw('S3',0)); th=np.hypot(HX-W/2,HY-H/2)/1100*.75+RI*.25; m=np.clip((k*1.12-th)/.10,0,1); g=np.exp(-((k*1.12-th-.05)/.07)**2)*.55; o=zoom(o,1+.35*k*k)*(1-M3(m))+z*M3(m)+M3(g*SHD)*np.array([255,235,190],np.float32); o=np.clip(o,0,255).astype(np.uint8)
    elif seg=='S3':
        s=raw('S3',f); k=max(0,(f-150)/48); a=2.0*k*k
        o=eye(zoom(s,1.02+.03*math.sin(f*.21)*0,a*math.sin(f*2.1),a*math.cos(f*2.7)),.14+.26*min(1,max(0,(f-150)/18)))
        if f<172 and False: pass
    else: o=fin(raw(seg,f),n)
    if seg=='S4' and f in(6,7): o=cv2.addWeighted(o,[.6,.85][f-6],np.full_like(o,255),[.4,.15][f-6],0)
    if not clean:
        if seg=='S3' and f>=0: timer(o,max(1,int(round(200*(1-f/202)))))
        caps(o,n)
    return o
def enc(seg,clean=False):
    d='c_clean' if clean else 'c'; os.makedirs(d,exist_ok=True); out='%s/%s.mp4'%(d,seg); fr=dict(SEG)[seg]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','%dx%d'%(W,H),'-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','fast','-b:v','24M','-maxrate','34M','-bufsize','48M','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-g','30',out+'.tmp.mp4'],stdin=subprocess.PIPE)
    for f in fr: p.stdin.write(frame(seg,f,clean).tobytes())
    p.stdin.close(); assert p.wait()==0; os.rename(out+'.tmp.mp4',out)
if __name__=='__main__':
    print(ST,TOT,TOT/30)
    for s in sys.argv[1:]: enc(s); print(s,flush=True)
