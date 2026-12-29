import sys,os,numpy as np,time
os.environ['NUMBA_NUM_THREADS']='1'; os.environ['OMP_NUM_THREADS']='1'
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import post,shots
D='../out/final';O='../out/png'; _s={}
st={};a=0
for k in shots.ORDER: st[k]=a;a+=int(round(shots.S[k]['dur']*24))
TOTAL=a; EXPO=dict(s1=.97,s2=1.12,s3=1.0,s4=1.0,s5=1.18,s6=1.0,s7=.95)
def title():
    f=ImageFont.truetype('../cache/Cinzel.ttf',92); f.set_variation_by_axes([500]); im=Image.new('L',(1920,816),0); d=ImageDraw.Draw(im); T='DIE JAGD'; sp=30; w=[d.textlength(c,font=f) for c in T]; x=(1920-sum(w)-sp*(len(T)-1))/2
    for c,q in zip(T,w): d.text((x,172),c,font=f,fill=255,anchor='ls'); x+=q+sp
    return im
def work(kf):
    k,f=kf; g=st[k]+f; out=f'{O}/{g:05d}.png'
    if os.path.exists(out): return
    if k not in _s: _s[k]=post.Shot(D,k)
    im=post.finish(_s[k].frame(f),f,EXPO[k],seed=st[k]).astype(np.float32)
    t=g/24
    if k=='s1' and 1.0<t<4.7:
        if 'title' not in _s: m=title(); _s['title']=np.asarray(m,np.float32)[...,None]/255; _s['sh']=np.asarray(m.filter(ImageFilter.GaussianBlur(16)),np.float32)[...,None]/255
        al=np.clip((t-1.0)/1.0,0,1)*np.clip((4.7-t)/.8,0,1); al=al*al*(3-2*al); im=im*(1-.50*al*np.clip(_s['sh']*1.5,0,1)); im=im*(1-_s['title']*al*.96)+np.array([255,250,238])*_s['title']*al*.96
    fade=np.clip(t/.9,0,1)*np.clip((TOTAL/24-.02-t)/1.3,0,1); im=im*fade**1.3
    Image.fromarray(np.clip(im+.5,0,255).astype(np.uint8)).save(out+'.tmp','PNG',compress_level=1); os.replace(out+'.tmp',out)
if __name__=='__main__':
    os.makedirs(O,exist_ok=True); ks=sys.argv[1].split(','); n=int(sys.argv[2]); J=[(k,f) for k in ks for f in range(int(round(shots.S[k]['dur']*24))) if os.path.exists(f'{D}/{k}_{f:04d}.exr')]
    if len(sys.argv)>3: J=J[::int(sys.argv[3])]
    t=time.time()
    with Pool(n) as p: 
        for _ in p.imap_unordered(work,J,chunksize=4): pass
    print('ok',len(J),'of',TOTAL,round(time.time()-t))
