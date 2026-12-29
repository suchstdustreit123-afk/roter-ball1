"""Filmklaenge als einzelne Spielklaenge und zwei nahtlose Musikschleifen"""
import sys,os,subprocess,re,numpy as np
OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); src=open('audio.py').read()
sys.argv=['x','x']; pre=src[:src.index("# wind")].replace("SR=48000; D=sys.argv[1];","SR=48000;"); exec(pre)
for a,b in (("def voice","add('wet',howl(3.4"),("def growl","add('dry',growl(1.95"),("def bark","for t,p,f in(("),("def trump","add('dry',trump(1.9"),("def thump","th=["),("def drum","def taiko"),("def pad","def addst"),("def ir","big=ir")): i=src.index(a); exec(src[i:src.index(b,i)])
from scipy.io import wavfile
big=ir(3.2,3200,.04); hall=ir(1.6,4200)
def wr(n,x,br='64k',peak=.85):
    x=np.asarray(x); x=x/np.abs(x).max()*peak; wavfile.write('/tmp/s.wav',SR,(x*32767).astype(np.int16)); subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/s.wav','-c:a','libmp3lame','-b:a',br,'-ar','44100',f'{OUT}/{n}.mp3'],check=True)
def wet(x,I,w,tail): x=np.concatenate([x,np.zeros(int(tail*SR))]); y=np.stack([x,x],1)+w*np.stack([fftconvolve(x,I[:,c])[:len(x)] for c in(0,1)],1); return y*np.clip((len(x)-np.arange(len(x)))/(SR*.3),0,1)[:,None]
wr('heulen1',wet(howl(3.2,392),big,2.2,2.)); wr('heulen2',wet(howl(2.7,465),big,3.,2.)); wr('heulen3',wet(howl(2.9,335),big,3.,2.))
wr('knurren',growl(1.7)); wr('knurren2',growl(1.3,74)); wr('bellen',wet(bark(230),hall,.8,.5)); wr('bellen2',wet(bark(260),hall,.8,.5)); wr('winseln',wet(voice(int(.7*SR),620*cur(int(.7*SR),[0,.2,.5,1],[1,1.35,1.1,.8]),[(900,500,1.),(1900,500,.3)],noise=.02)*env(int(.7*SR),.05,.4),hall,.6,.4))
wr('trompeten',wet(trump(1.9,330),big,1.4,1.8)); wr('trompeten2',wet(trump(1.2,300),big,1.4,1.5))
n=int(2.*SR); wr('brummen',voice(n,np.full(n,46.),[(90,80,1),(260,200,.4)],rough=.5,noise=.05,tilt=.7)*env(n,.2,.8))
n=int(1.6*SR); wr('baer',wet(np.tanh(3*voice(n,88*cur(n,[0,.2,.6,1],[.8,1.2,1.05,.7]),[(420,260,1.),(1000,400,.6),(2200,700,.25)],rough=.9,noise=.35,tilt=.5,nh=50))*env(n,.08,.6),hall,.8,.8))
n=int(.5*SR); wr('ren',wet(voice(n,150*cur(n,[0,.5,1],[1,1.1,.8]),[(500,250,1.),(1200,300,.3)],rough=.5,noise=.15)*env(n,.04,.3),hall,.7,.4))
wr('stampfen',thump()+.6*np.pad(crunch(.42,250,2600),(0,int(.55*SR)-int(.42*SR)))); 
for i in range(3): wr(f'schritt{i+1}',np.concatenate([crunch(.16,500,4200),np.zeros(2000)]),'48k')
n=int(.35*SR); t=np.arange(n)/SR; wr('biss',(bp(r.normal(0,1,n),200,2600)*np.exp(-t*26)*1.4+np.sin(2*np.pi*90*t)*np.exp(-t*18))); wr('wusch',bp(r.normal(0,1,n),500,2600)*np.sin(np.pi*np.clip(t/.3,0,1))**2)
n=int(1.2*SR); tt=np.arange(n)/SR; wr('treffer',np.sin(2*np.pi*(45*tt+5*(1-np.exp(-tt*9))))*np.exp(-tt*4)+.4*lp(r.normal(0,1,n),900)*np.exp(-tt*14)*2)
# Schleifen: Ueberhang vorne einmischen -> nahtlos
def loop(x,L): n=int(L*SR); y=x[:n].copy(); m=min(len(x)-n,n); y[:m]+=x[n:n+m]; return y
def wrap(n,y): # 0.25 s Vor- und Nachlauf, damit MP3-Raender ausserhalb der Schleife liegen
    k=int(.25*SR); wr(n,np.concatenate([y[-k:],y,y[:k]]),'80k',.8)
L=16; M=np.zeros((int(28*SR),2))
for ch in(0,1):
    w=r.normal(0,1,int(20*SR)); T=np.arange(len(w))/SR; g=lambda k,p:.5+.5*np.sin(2*np.pi*k/L*T+p); x=lp(w,420)*.17+bp(w,380,900)*g(2,ch)*g(5,ch*2+1)*.32+bp(w,1100,2300,3)*(g(3,2+ch)*g(7,ch))**2*.19; f=np.clip(T/2,0,1)*np.clip((18-T)/2,0,1); x=(x*f)[:int(18*SR)]; M[:len(x),ch]=x
wrap('wind',loop(M[:int(18*SR)],L))
Df,Fn,Gn,Aa,Bb,C=73.42,87.31,98.,110.,116.54,130.81
def mix(evs,L,tail): 
    X=np.zeros((int((L+tail)*SR)+SR,2))
    for t,x,g,p in evs:
        x=x if x.ndim==2 else np.stack([x*np.cos((p+1)*np.pi/4)*1.4,x*np.sin((p+1)*np.pi/4)*1.4],1); i=int(t*SR); x=x[:len(X)-i]; X[i:i+len(x)]+=x*g
    X=X+.25*np.stack([fftconvolve(X[:,c],hall[:,c])[:len(X)] for c in(0,1)],1); return loop(X,L)
E=[(i*8,pad(ch,9.5,2.5,2.5,520),.3,0) for i,ch in enumerate(([Df/2,Df,Aa],[Bb/2,Df,Fn*2],[Gn/2,Gn,Bb],[Aa/2,Aa,C*2]))]+[(i*8+2,pad(ch,8.,3.,3.,1700),.05,0) for i,ch in enumerate(([Df*4,Aa*4],[Fn*4,Bb*4],[Df*4,Gn*4],[C*4,Aa*4]))]
wrap('ruhe',mix(E,32,6))
sq=[Df*2,Df*2,Fn*2,Df*2,Gn*2,Fn*2,Df*2,C]; pat=[1,0,.45,.6,0,.7,.5,0]; E=[]
for i in range(64):
    t=i*.25; n=int(.24*SR); tt=np.arange(n)/SR; f=sq[i%8]*(1 if i<48 else 1.122); E.append((t,lp(((f*tt)%1*2-1)+((f*1.005*tt)%1*2-1),1300)*np.exp(-tt*11)*np.clip(tt/.004,0,1),.12,.35*(-1)**i))
    if pat[i%8]: E.append((t,drum(62 if i%8==0 else 84),pat[i%8]*.6,.3*(-1)**i))
    E.append((t+.125,drum(118,.6),.18+.1*(i%2),-.4*(-1)**i))
for i,ch in enumerate(([Df,Df*2,Aa*2],[Bb/2,Bb,Df*2,Fn*2],[C/2,C,Gn*2],[Gn/2,Gn,Bb*2,Df*2])): E.append((i*4,pad(ch,4.6,.12,.5,620),.26,0))
wrap('jagd',mix(E,16,2)); print('ok')
