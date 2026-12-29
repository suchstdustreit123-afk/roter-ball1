import sys,json,numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve
from scipy.io import wavfile
SR=48000; D=sys.argv[1]; DUR=dict(s1=5.,s2=2.75,s3=3.75,s4=4.75,s5=3.5,s6=6.,s7=5.25); st={};a=0
for k,v in DUR.items(): st[k]=a;a+=v
TOT=a+1.0; N=int(TOT*SR); r=np.random.default_rng(1); T=np.arange(N)/SR
bus={k:np.zeros((N,2)) for k in('dry','wet','mus')}
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def add(b,x,t,g=1.,pan=0.):
    i=int(t*SR); 
    if i<0: x=x[-i:];i=0
    x=x[:max(N-i,0)]; a=(pan+1)*np.pi/4; bus[b][i:i+len(x),0]+=x*g*np.cos(a)*1.414; bus[b][i:i+len(x),1]+=x*g*np.sin(a)*1.414
def env(n,at,re,p=1.): t=np.arange(n)/SR; d=n/SR; return np.clip(t/at,0,1)**p*np.clip((d-t)/re,0,1)**1.5
def cur(n,xs,ys): 
    x=np.interp(np.arange(n)/n,xs,ys); k=int(.03*SR); return np.convolve(np.pad(x,(k,k),'edge'),np.hanning(2*k+1)/k,'valid')[:n]
# wind
for ch in(0,1):
    w=r.normal(0,1,N); g=lambda f,p: .5+.5*np.sin(2*np.pi*f*T+p); lo=lp(w,420)*2.2; mid=bp(w,380,900)*(g(.13,ch)*g(.31,ch*2+1)); hi=bp(w,1100,2300,3)*(g(.17,2+ch)*g(.41,ch))**2
    e=np.interp(T,[0,1.5,5,7.75,11.5,19.75,25.75,TOT],[0,1,.8,1.1,1.0,.8,.9,1.1]); bus['dry'][:,ch]+=(lo*.17+mid*.32+hi*.19)*e
def voice(n,f0,form,rough=0.,noise=.05,tilt=1.2,vib=.0,nh=30):
    t=np.arange(n)/SR; f=f0*(1+vib*np.sin(2*np.pi*5.2*t)*np.clip(t/1.,0,1)+.004*lp(r.normal(0,1,n),12)*20); ph=2*np.pi*np.cumsum(f)/SR; x=np.zeros(n)
    for h in range(1,nh):
        F=f*h; amp=h**-tilt*sum(g*np.exp(-((F-c)/b)**2) for c,b,g in form)*(F<9000); x+=amp*np.sin(ph*h+h*h*.7)
    if rough: x*=1+rough*np.sign(np.sin(ph/2))*.5+rough*lp(r.normal(0,1,n),90)*6
    return x/np.abs(x).max()+noise*bp(r.normal(0,1,n),400,3500)
def howl(d,b,s=0): n=int(d*SR); return voice(n,b*cur(n,[0,.10,.28,.6,.85,1],[.62,.92,1.12,1.06,.94,.70]),[(500,330,1.),(1150,300,.28),(2300,500,.05)],noise=.02,tilt=1.0,vib=.007)*env(n,.35,.9)
add('wet',howl(3.4,392),.9,.066,-.45); add('wet',howl(2.9,470),1.9,.038,.6); add('wet',howl(2.6,330),2.7,.030,.1)
add('wet',howl(3.0,415),st['s7']+2.3,.060,.5); add('wet',howl(2.8,350),st['s7']+3.0,.050,-.5)
# growl
def growl(d,f=62): n=int(d*SR); return np.tanh(2.2*voice(n,f*cur(n,[0,.3,.7,1],[.9,1.05,1.18,.95]),[(260,170,1.),(720,260,.65),(1500,500,.3),(2700,600,.12)],rough=.8,noise=.25,tilt=.55,nh=60))*env(n,.25,.4)*(1+.3*np.sin(np.arange(n)/SR*2*np.pi*7))
add('dry',growl(1.95),st['s2']+.75,.17,.1); add('wet',growl(1.9),st['s2']+.75,.06)
add('dry',growl(1.5,70),st['s6']+3.0,.09,-.4); add('dry',growl(1.7,58),st['s6']+4.2,.07,.5)
def bark(f=230): n=int(.20*SR); return np.tanh(2*voice(n,f*cur(n,[0,.3,1],[.8,1.3,.7]),[(600,350,1.),(1400,500,.6),(2600,700,.2)],rough=.5,noise=.3,tilt=.6))*env(n,.012,.14)
for t,p,f in((st['s4']+.7,-.6,230),(st['s4']+1.0,-.6,240),(st['s4']+2.9,-.3,200),(st['s6']+3.75,-.4,215),(st['s6']+4.0,-.4,225),(st['s6']+5.0,.4,250)): add('wet',bark(f),t,.09,p); add('dry',bark(f),t,.07,p)
# trumpet
def trump(d,b): n=int(d*SR); x=voice(n,b*cur(n,[0,.08,.25,.55,.8,1],[.55,.95,1.22,1.12,1.18,.62]),[(700,420,1.),(1500,500,.9),(2700,700,.55),(4200,900,.22)],rough=.42,noise=.22,tilt=.35,vib=.012,nh=36); return np.tanh(2.4*x)*env(n,.05,.45)
add('dry',trump(1.9,330),st['s6']+.62,.17,.05); add('wet',trump(1.9,330),st['s6']+.62,.22); add('dry',voice(int(2.*SR),np.full(int(2.*SR),46.),[(90,80,1),(260,200,.4)],rough=.5,noise=.05,tilt=.7)*env(int(2.*SR),.2,.6),st['s6']+.6,.22)
add('wet',trump(1.3,300),st['s5']+1.5,.17,.2); add('dry',trump(1.3,300),st['s5']+1.5,.10,.2); add('wet',trump(1.7,310),st['s7']+1.1,.14,0)
add('wet',trump(.9,350),st['s4']+2.0,.08,.4)
# footsteps
def thump(): n=int(.55*SR);t=np.arange(n)/SR; return np.sin(2*np.pi*(38*t+3.2*(1-np.exp(-t*22))))*np.exp(-t*8.5)+.30*lp(r.normal(0,1,n),700)*np.exp(-t*20)*3
def crunch(d,lo,hi): n=int(d*SR);t=np.arange(n)/SR; x=bp(r.normal(0,1,n)*(r.random(n)<.12)*3,lo,hi); return x*np.clip(t/.006,0,1)*np.exp(-t/d*5.5)
th=[thump() for _ in range(4)]; cr=[crunch(.16,500,4200) for _ in range(8)]; cb=[crunch(.42,250,2600) for _ in range(5)]
for k in DUR:
    m=json.load(open(f'{D}/{k}.json'))
    for e in m['ev']:
        t,x,y,z,yaw,v,sz,off,_=e; tv=t/m['ts']
        if tv<-.02 or tv>DUR[k]-.03: continue
        c=m['cam'][min(max(int(tv*24)+1,0),len(m['cam'])-1)]; p=np.array(c[0]);f=np.array(c[1])-p; f/=np.linalg.norm(f); rt=np.array([f[1],-f[0]]); d=np.array([x,y])-p[:2]; dist=np.hypot(*d); pan=float(np.clip(d@rt/(dist+1),-1,1))*.8; g=1/(1+dist/4.5); big=sz>2.5
        if big:
            if not off: add('dry',th[r.integers(4)],st[k]+tv,1.05*g,pan*.4)
            add('dry',cb[r.integers(5)],st[k]+tv,(.55 if not off else .3)*g,pan)
        else: add('dry',cr[r.integers(8)],st[k]+tv,(.62 if not off else .30)*g*min(1,.35+v/8),pan)
# --- music (120 bpm grid, D minor)
def drum(f=62,d=1.0,hard=1.): n=int(d*SR);t=np.arange(n)/SR; return (np.sin(2*np.pi*(f*t+f*.035*(1-np.exp(-t*30))))*np.exp(-t*5.2/d)+.35*hard*lp(r.normal(0,1,n),1500)*np.exp(-t*42)*2.)
def taiko(t,g=1.,f=62,p=0): add('mus',drum(f*(1+r.normal(0,.01))),t+r.normal(0,.003),g,p)
def pad(fs,d,at,re,cut,det=.004,g=1.):
    n=int(d*SR);t=np.arange(n)/SR;o=np.zeros((n,2))
    for f in fs:
        for ch in(0,1):
            for k in(-1,0,1): ph=r.random()*6.28; fr=f*(1+det*k+.0012*(ch-.5)); x=((fr*t+ph/6.28+.0007*np.sin(2*np.pi*4.6*t+ph)*f/100)%1)*2-1; o[:,ch]+=x
    e=(np.clip(t/at,0,1)**1.5*np.clip((d-t)/re,0,1)**1.3)[:,None]; o=np.stack([lp(lp(o[:,c],cut),cut*1.3) for c in(0,1)],1); return o/len(fs)*e*g
def addst(x,t): i=int(t*SR);x=x[:N-i];bus['mus'][i:i+len(x)]+=x
Df,Fn,Gn,Aa,Bb,C=73.42,87.31,98.,110.,116.54,130.81
addst(pad([Df/2,Df,Aa],8.2,2.5,1.0,330,g=.30),0); addst(pad([Df*4,Fn*4],5,3.,1.5,900,g=.035),.5); addst(pad([Bb*2,Df*4],3.2,1.2,.4,800,g=.05),4.8)
for t0,ch,d in((7.75,[Df,Df*2,Aa*2],3.75),(11.5,[Bb/2,Bb,Df*2,Fn*2],2.5),(14.,[C/2,C,Gn*2],2.25),(16.25,[Gn/2,Gn,Bb*2,Df*2],2.),(18.25,[Aa/2,Aa,C*2*1.0595],1.5)): addst(pad(ch,d+.5,.12,.5,620,g=.24),t0)
# ostinato 8ths
sq=[Df*2,Df*2,Fn*2,Df*2,Gn*2,Fn*2,Df*2,C]; 
for i in range(48):
    t=7.75+i*.25; f=sq[i%8]*(1 if t<16.25 else 1.122); n=int(.24*SR);tt=np.arange(n)/SR; x=lp(((f*tt)%1*2-1)+((f*1.005*tt)%1*2-1),1300)*np.exp(-tt*11)*np.clip(tt/.004,0,1); add('mus',x,t,.10+.05*(i/48),.35*(-1)**i)
pat=[1,0,.45,.6,0,.7,.5,0]
for i in range(48):
    t=7.75+i*.25; g=pat[i%8]*(.55+.4*i/48)
    if g: taiko(t,g*.75,62 if i%8==0 else 84,.3*(-1)**i)
    if t>=11.5: taiko(t+.125,.22+.1*(i%2),118,-.4*(-1)**i)
def boom(t,g=1.): n=int(2.6*SR);tt=np.arange(n)/SR; add('mus',np.sin(2*np.pi*(33*tt+5.5*(1-np.exp(-tt*9))))*np.exp(-tt*1.7)+.25*lp(r.normal(0,1,n),900)*np.exp(-tt*9)*2,t,g)
def riser(t,d,g): n=int(d*SR);u=np.arange(n)/n; add('mus',(bp(r.normal(0,1,n),900,5200)*u**2.6+.3*lp(r.normal(0,1,n),500)*u**2),t-d,g)
for t,g in((0.05,.5),(5.,.55),(7.75,.95),(11.5,.8),(16.25,.8),(19.75,1.05),(23.35,.95),(25.75,.85)): boom(t,g)
riser(7.75,1.6,.16);riser(19.75,2.,.16);riser(16.25,.7,.10);riser(25.75,.9,.10)
# stand-off: braams + sparse drums; finale: open chord
for t,ch in((19.75,[Df/2,Df,Aa,Df*2]),(23.35,[Bb/2,Bb/2*1.003,Fn,Bb])): x=pad(ch,2.9,.04,1.6,900,.007,.42); addst(np.tanh(x*1.6)*.75,t)
for t in(21.75,22.25,22.5,22.75,23.,23.125,23.25,24.35,24.85,25.1,25.35,25.5,25.625): taiko(t,.55,70,r.uniform(-.4,.4))
addst(pad([Df/2,Df,Aa,Df*2,Fn*2],6.2,.5,3.2,700,g=.34),25.75); addst(pad([Aa*4,Df*8,Fn*8],5.6,1.6,3.,2400,g=.035),26.); addst(pad([Bb/2,Df*2,Fn*2],2.5,1.,1.2,600,g=.12),27.6)
for i,t in enumerate((26.75,27.75,28.75)): taiko(t,.55-.12*i,58)
# reverb
def ir(d,cut,pre=.02): n=int(d*SR);t=np.arange(n)/SR; x=np.stack([lp(r.normal(0,1,n),cut)*np.exp(-t*6.9/d) for _ in(0,1)],1); x/=np.sqrt((x**2).sum(0)); return np.concatenate([np.zeros((int(pre*SR),2)),x])
def rv(x,I): return np.stack([fftconvolve(x[:,c],I[:,c])[:N] for c in(0,1)],1)
big=ir(3.6,3200,.05); hall=ir(2.4,4200)
mix=bus['dry']+rv(bus['dry'],hall)*.16+bus['wet']*.35+rv(bus['wet'],big)*.95+bus['mus']*.62+rv(bus['mus'],hall)*.20
mix=np.stack([hp(mix[:,c],26) for c in(0,1)],1); mix*=np.interp(T,[0,.05,TOT-2.2,TOT-.05],[0,1,1,0])[:,None]
pk=np.percentile(np.abs(mix),99.7); mix=np.tanh(mix/pk*.72)*.88; mix=mix[:int((TOT)*SR)]
print('rms per shot',[(k,round(20*np.log10(np.sqrt((mix[int(st[k]*SR):int((st[k]+DUR[k])*SR)]**2).mean())),1)) for k in DUR]); wavfile.write(sys.argv[2],SR,(mix*32767).astype(np.int16))
