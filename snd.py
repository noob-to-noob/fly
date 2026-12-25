import numpy as np, sys; from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
SR=48000; import importlib.util,re
src=open('comp.py').read(); ns={}; exec(re.search(r"SEG=.*?TOT=n\n",src,re.S).group(0),ns); ST=ns['ST'];TOT=ns['TOT']
N=int(TOT/30*SR); mixb=np.zeros((N,2)); wet=np.zeros((N,2)); rg=np.random.default_rng(5)
T=lambda s,f=0:(ST[s]+f)/30
def add(x,t,g=1,pan=0,rv=0.):
    i=int(t*SR); L=x[:,None]*np.array([min(1,1-pan),min(1,1+pan)])*g if x.ndim==1 else x*g
    idx=(np.arange(len(L))+i)%N; np.add.at(mixb,idx,L); 
    if rv: np.add.at(wet,idx,L*rv)
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
t_=lambda d:np.arange(int(d*SR))/SR
def nz(d): return rg.normal(0,1,int(d*SR))
def env(d,a,r,c=1): t=t_(d); return np.minimum(1,t/a)*np.minimum(1,(d-t)/r).clip(0)**c
def whoosh(d,lo,hi,peak=.6,g=1):
    t=t_(d);n=nz(d);o=np.zeros_like(n);K=10
    for k in range(K):
        f=lo*(hi/lo)**(k/(K-1)); c=(k/(K-1)); w=np.exp(-((t/d-peak*c-.12)/.20)**2); o+=bp(n,f*.8,min(f*1.25,20000))*w
    e=np.sin(np.pi*np.minimum(1,t/d)**1.4)**1.5; return o*e*g
def buzz(d,f0=205,fm=None):
    t=t_(d); f=f0*(1+.03*np.sin(2*np.pi*7*t)+.012*np.cumsum(nz(d))/np.sqrt(len(t))) if fm is None else fm
    ph=2*np.pi*np.cumsum(f)/SR; x=sum(np.sin(k*ph+k)/k**.8 for k in range(1,16)); x=x*(.75+.25*np.sin(2*np.pi*23*t)); return hp(x,170)*.12
def pluck(f,d=.35,b=.996):
    p=int(SR/f); y=np.zeros(int(d*SR)); buf=lp(rg.uniform(-1,1,p),3500); 
    for i in range(len(y)): y[i]=buf[i%p]; buf[i%p]=b*.5*(buf[i%p]+buf[(i+1)%p])
    return y*np.exp(-t_(d)*7)
def slam(g=1):
    d=1.1;t=t_(d); th=np.sin(2*np.pi*(48*t+ (150-48)/38*(1-np.exp(-38*t))))*np.exp(-t*9); cr=bp(nz(d),700,7500)*np.exp(-t*55); bd=lp(nz(d),420)*np.exp(-t*16)*2.2; sn=np.zeros_like(t); sn[:60]=rg.uniform(-1,1,60); return np.tanh((th*1.5+cr*1.0+bd+sn)*1.7)*g
def clink(f,d=.7): t=t_(d); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r,a,k in((1,1,9),(2.32,.6,14),(3.9,.4,22),(5.7,.25,30)))*.25
def growl(d,f0,f1,form=((520,90),(1050,120),(2400,200)),rough=.35):
    t=t_(d); f=np.linspace(f0,f1,len(t))*(1+.02*np.sin(2*np.pi*4.3*t)); ph=np.cumsum(f)/SR; saw=2*(ph%1)-1; saw=saw*(1+rough*np.sin(np.pi*ph*2*.5)); saw+=nz(d)*.05
    return sum(bp(saw,c-b,c+b)*g for (c,b),g in zip(form,(1,.6,.25)))*env(d,.06*d+.02,.25*d)
# room
rm=lp(nz(TOT/30),300)*.02; add(rm,0,.5)
# S1 tiptoe
for i,(f,tt) in enumerate(((98,0),(116.5,.2),(98,.4),(138.6,.6))): add(pluck(f,.4)+.5*pluck(f*2,.4),tt,.62,rv=.25)
add(buzz(.16)*env(.16,.01,.08),.12,.28,.2); add(buzz(.2,215)*env(.2,.01,.1),.5,.28,.2)
add(growl(.40,95,150,((430,80),(900,120),(2300,200))),T('S1',23),.5)
add(whoosh(.42,250,5200,.8),T('S1',28),1.3,-.2)
# freeze
fz=T('FZ'); t=t_(.8); add(np.sin(2*np.pi*(120*np.exp(-t*5)+34)*t)*np.exp(-t*4.5),fz,.75,rv=.2); add(hp(nz(.05),3000)*np.exp(-t_(.05)*90),fz,.5,rv=.6)
for k in range(3): add(clink(2300 if k%2==0 else 1900,.09)*2,fz+.13+k*.24,.45,rv=.35)
# S2 dive
s2=T('S2'); d=41/30; add(buzz(.22,230)*env(.22,.01,.1),s2,.3); add(clink(1400,.12)*1.4,s2+.24,.3); 
t=t_(d); rs=np.zeros_like(t); nn=nz(d)
for k in range(12): f=200*2**(k*.5); rs+=bp(nn,f*.85,min(f*1.2,21000))*np.clip((t/d*13-k)/2,0,1)*np.exp(-((t/d*13-k-3)/5)**2)
add(rs*(t/d)**2.2,s2,1.1); add(np.sin(2*np.pi*np.cumsum(60+240*(t/d)**3)/SR)*(t/d)**2,s2,.28)
# S3 slow-mo
s3=T('S3'); D=198/30; t=t_(D); u=t/D
add(np.sin(2*np.pi*(95*np.exp(-t_(1.6)*4)+36)*t_(1.6))*np.exp(-t_(1.6)*2.6),s3,.95,rv=.2)
dr=sum(np.sin(2*np.pi*f*t+p)*a for f,p,a in((41.2,0,.5),(61.7,1,.3),(82.8,2,.25),(123.9,1,.16),(165,.5,.1),(174.6,2,.12*1)))*(.5+.5*u); add(dr*env(D,.4,.05),s3,.42)
sw=bp(nz(D),90,420)*(.15+.85*u**2)+bp(nz(D),400,1800)*.8*u**3.5; add(sw*(1+.35*np.sin(2*np.pi*np.cumsum(1.5+7*u**2)/SR)),s3,.85)
b=0.25;gap=.92
while b<D-.1:
    for o,g in((0,1),(.16,.65)):
        q=t_(.26); add(np.sin(2*np.pi*(46*q+1.6*(1-np.exp(-q*40))))*np.exp(-q*15),s3+b+o,.95*g)
    b+=gap; gap=max(.40,gap*.90)
add(growl(2.6,44,36,((360,70),(760,90),(1900,160)),.7),s3+1.5,.75,-.15,rv=.4); add(growl(2.0,40,62,((560,90),(980,120),(2100,180)),.8),s3+4.5,.95,.1,rv=.4)
for k,(f) in enumerate((1318,1760)): add(clink(f,.6),s3+160/30+k*.09,.42,rv=.5)
for k in range(4): add(pluck((330,392,466,622)[k],.2),s3+124/30+k*.075,.5,rv=.3)
fm=np.concatenate([np.linspace(120,300,int(.45*SR)),np.linspace(300,250,int(.3*SR))]); add(buzz(.75,fm=fm)*env(.75,.03,.1),s3+D-.72,1.1,.2)
add(whoosh(.7,180,3800,.8),s3+D-.62,1.3)
# S4
s4=T('S4'); hit=s4+6/30; fm=np.concatenate([np.linspace(215,290,int(.42*SR)),np.linspace(290,165,int(.40*SR))]); x=buzz(.82,fm=fm); q=t_(.82); add(x*np.exp(-((q-.42)/.15)**2),s4,2.0,.45)
add(slam(),hit,1.15,rv=.35)
for k in range(5): add(clink(rg.uniform(1500,3600),.5),hit+.03+k*.075+rg.uniform(0,.03),.30/(1+k*.5),rg.uniform(-.6,.6),rv=.4)
for k in range(16): add(hp(nz(.012),2500)*np.exp(-t_(.012)*300),hit+.24+rg.uniform(0,.4),.22,rg.uniform(-.7,.7))
# S5
s5=T('S5'); q=t_(.70); fm=210+45*np.sin(2*np.pi*3.1*q)+30*np.sin(2*np.pi*5.3*q); x=buzz(.70,fm=fm)*env(.70,.12,.02); pn=np.sin(q*7); st=np.stack([x*(1-.6*pn),x*(1+.6*pn)],1); add(st,s5,1.1)
add(clink(2900,.06)*1.2,s5+20/30,.5); add(pluck(880,.15),s5+20/30,.45)
q=t_(.55); add(np.sin(2*np.pi*np.cumsum(330+190*np.exp(-q*3)*np.sin(2*np.pi*11*q))/SR)*np.exp(-q*5),s5+23/30,.42,rv=.3)
for f,tt in((233,27),(220,34),(207.7,41)): add(sum(bp((2*((f*t_(.24)*(1))%1)-1),380,1300)*env(.24,.03,.08) for _ in(0,)),s5+tt/30,.42,rv=.3)
q=t_(.55); w=bp(2*(np.cumsum(196*(1+.03*np.sin(2*np.pi*6*q)))/SR%1)-1,350,1000)*env(.55,.03,.2); add(w,s5+48/30,.42,rv=.3)
add(growl(.62,78,128,((400,80),(850,110),(2200,200)),.5),s5+56/30,.6)
add(buzz(.3,fm=np.linspace(200,290,int(.3*SR)))*env(.3,.02,.12),s5+71/30,.7,.4)
add(whoosh(.26,300,6000,.8),s5+70/30,1.2,-.3); add(slam(),s5+76.5/30,1.05,rv=.3)
ir=nz(1.0)*np.exp(-t_(1.0)*6.5); ir=bp(ir,250,6000); ir/=np.sqrt((ir**2).sum())
w3=np.concatenate([wet,wet]); W=np.stack([fftconvolve(w3[:,c],np.roll(ir,c*331))[N:2*N] for c in(0,1)],1)
y=mixb+W*.8; y=hp(y.T,28).T; y/=np.percentile(abs(y),99.7); y=np.tanh(y*.95)*.93; wavfile.write('snd.wav',SR,(y*32767).astype(np.int16)); print(TOT/30,ST)
