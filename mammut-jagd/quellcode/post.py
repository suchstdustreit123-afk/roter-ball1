import sys,os,json,time,numpy as np,numba as nb,OpenEXR
from scipy import ndimage as ndi
from PIL import Image
import world
from noise import fbm
SUN=world.SUN; OW,OH=1920,816
def load(f):
    F=OpenEXR.File(f,separate_channels=True); d={}
    for p in F.parts:
        n=p.header.get('name','')
        for k,v in p.channels.items():
            if 'Combined' in k or 'Mist' in k or 'Vector' in k: d['.'.join(k.split('.')[-2:])]=v.pixels.astype(np.float32)
    return np.stack([d['Combined.'+c] for c in 'RGB'],-1),d['Mist.Z']*8000,np.stack([d['Vector.'+c] for c in 'XYZW'],-1)
def cambasis(p,t):
    f=np.array(t)-np.array(p); f/=np.linalg.norm(f); r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); return f,r,np.cross(r,f)
@nb.njit(parallel=True,fastmath=True,cache=True)
def mblur(im,dep,vec,scale,maxr,ns):
    h,w=dep.shape; T=16; th,tw=(h+T-1)//T,(w+T-1)//T; tv=np.zeros((th,tw,2),np.float32); vx=np.zeros((h,w),np.float32);vy=np.zeros((h,w),np.float32)
    for y in nb.prange(h):
        for x in range(w):
            a=vec[y,x,2]*scale;b=vec[y,x,3]*scale; m=np.sqrt(a*a+b*b)
            if not(m<1e5): a=0.;b=0.;m=0.
            if m>maxr: a*=maxr/m;b*=maxr/m
            vx[y,x]=a;vy[y,x]=-b
    for ty in nb.prange(th):
        for tx in range(tw):
            best=-1.
            for y in range(max(ty*T-T,0),min(ty*T+2*T,h),2):
                for x in range(max(tx*T-T,0),min(tx*T+2*T,w),2):
                    m=vx[y,x]**2+vy[y,x]**2
                    if m>best: best=m;tv[ty,tx,0]=vx[y,x];tv[ty,tx,1]=vy[y,x]
    out=np.empty_like(im)
    for y in nb.prange(h):
        for x in range(w):
            dx,dy=tv[y//T,x//T]; m=np.sqrt(dx*dx+dy*dy)
            if m<.6: out[y,x]=im[y,x]; continue
            j=((x*0.06711056+y*0.00583715)%1.*52.9829189)%1.-.5; d0=dep[y,x]; m0=np.sqrt(vx[y,x]**2+vy[y,x]**2)
            W=1./max(m0,.5)*1.0; r=im[y,x,0]*W;g=im[y,x,1]*W;b=im[y,x,2]*W
            for i in range(ns):
                t=((i+.5+j)/ns-.5); sx=x+dx*t;sy=y+dy*t; X=min(max(int(sx+.5),0),w-1);Y=min(max(int(sy+.5),0),h-1); dist=abs(t)*m; d1=dep[Y,X]; m1=np.sqrt(vx[Y,X]**2+vy[Y,X]**2)*.5
                fg=min(max(1-(d1-d0)/(.02*d0+.05),0.),1.); bg=min(max(1-(d0-d1)/(.02*d0+.05),0.),1.)
                c1=min(max(1-dist/max(m1,.5),0.),1.); c0=min(max(1-dist/max(m0*.5,.5),0.),1.); mn=min(m1,m0*.5); both=1. if dist<.95*mn else 0.
                k=fg*c1+bg*c0+both*2.; k*=1./max(1.,m/ns)
                r+=im[Y,X,0]*k;g+=im[Y,X,1]*k;b+=im[Y,X,2]*k;W+=k
            out[y,x,0]=r/W;out[y,x,1]=g/W;out[y,x,2]=b/W
    return out
@nb.njit(fastmath=True,cache=True)
def puffs(im,dep,P,tex):
    """P: x,y,r,depth,alpha,texid,rotc,rots,R,G,B,soft (sorted far->near)"""
    h,w=dep.shape; S=tex.shape[1]
    for i in range(P.shape[0]):
        x0,y0,r,d,al,ti,c,s,R,G,B,sf=P[i]; xa=max(int(x0-r),0);xb=min(int(x0+r)+2,w);ya=max(int(y0-r),0);yb=min(int(y0+r)+2,h); T=tex[int(ti)]
        for y in range(ya,yb):
            for x in range(xa,xb):
                u=(x-x0)/r;v=(y-y0)/r
                if u*u+v*v>=1: continue
                k=(dep[y,x]-d)/sf+.5
                if k<=0: continue
                if k>1:k=1.
                U=(u*c-v*s+1)*.5*(S-1);V=(u*s+v*c+1)*.5*(S-1); a=int(U);b=int(V);fu=U-a;fv=V-b;a1=min(a+1,S-1);b1=min(b+1,S-1)
                q=(T[b,a]*(1-fu)+T[b,a1]*fu)*(1-fv)+(T[b1,a]*(1-fu)+T[b1,a1]*fu)*fv
                q*=al*k; im[y,x,0]+=(R-im[y,x,0])*q;im[y,x,1]+=(G-im[y,x,1])*q;im[y,x,2]+=(B-im[y,x,2])*q
@nb.njit(fastmath=True,cache=True)
def streaks(im,dep,P):
    """x0,y0,x1,y1,width,depth,alpha,R,G,B"""
    h,w=dep.shape
    for i in range(P.shape[0]):
        x0,y0,x1,y1,wd,d,al,R,G,B=P[i]; rr=wd+1.; dx=x1-x0;dy=y1-y0;l2=dx*dx+dy*dy+1e-6
        for y in range(max(int(min(y0,y1)-rr),0),min(int(max(y0,y1)+rr)+2,h)):
            for x in range(max(int(min(x0,x1)-rr),0),min(int(max(x0,x1)+rr)+2,w)):
                if dep[y,x]<d: continue
                t=((x-x0)*dx+(y-y0)*dy)/l2; t=min(max(t,0.),1.); q=np.sqrt((x-x0-dx*t)**2+(y-y0-dy*t)**2)
                a=min(max((wd-q)/max(wd*.8,.6)+.2,0.),1.)*al
                if a>0: im[y,x,0]+=(R-im[y,x,0])*a;im[y,x,1]+=(G-im[y,x,1])*a;im[y,x,2]+=(B-im[y,x,2])*a
def mktex(n=10,S=128):
    a=np.linspace(-1,1,S);X,Y=np.meshgrid(a,a);R=np.hypot(X,Y);o=[]
    for i in range(n): f=fbm(X*2.2+i*13,Y*2.2+7,5,60+i); g=np.clip(1-R,0,1)**1.1; o.append(np.clip(g*1.5*np.clip((f-.30)*3.0+(1-R)*.25,0,1.3),0,1))
    return np.array(o,np.float32)
class Shot:
    def __init__(s,d,name):
        m=json.load(open(f'{d}/{name}.json')); s.m=m;s.name=name;s.tex=mktex(); s.ev=np.array(m['ev']) if m['ev'] else np.zeros((0,9)); r=np.random.default_rng(5); s.dir=d
        # emission tables
        pf=[];ck=[]
        for e in s.ev:
            t,x,y,z,yaw,v,sz,off,_=e; big=sz>2.5; n=int((16 if big else 7)*(1.3 if off else 1)*m['snow']); f=np.array([np.cos(yaw),np.sin(yaw)])
            for i in range(n):
                a=r.random()*6.28; sp=r.uniform(.3,1.)*(1.5 if big else 1.0)*(.45+.10*min(v,7)); bk=(-.10 if off else .22)*v
                vel=[np.cos(a)*sp+f[0]*bk,np.sin(a)*sp+f[1]*bk,r.uniform(.25,1.)*(1.9 if big else 1.35)*(.35+.10*min(v,7))]; pf.append([t,x+np.cos(a)*.1,y+np.sin(a)*.1,z+.04,*vel,(.17 if big else .075)*r.uniform(.6,1.4),(.55 if big else .28)*r.uniform(.6,1.4),r.uniform(.7,1.7)*(1.3 if big else 1.),r.uniform(.4,1.)*(.36 if big else .30),r.integers(10),r.random()*6.28])
            for i in range(int((75 if big else 34)*m['snow']*(.35+.09*min(v,8)))):
                a=r.random()*6.28; sp=abs(r.normal(0,1.))*(1.7 if big else 1.15)*(.3+.10*min(v,8)); bk=r.uniform(-.25,.35)*v if off else r.uniform(.0,.55)*v
                ck.append([t,x,y,z+.03,np.cos(a)*sp+f[0]*bk,np.sin(a)*sp+f[1]*bk,r.uniform(.4,1.)*(3.3 if big else 2.5)*(.3+.09*min(v,8)),r.uniform(.4,1.)**2*(.026 if big else .014)])
        s.pf=np.array(pf) if pf else np.zeros((0,13)); s.ck=np.array(ck) if ck else np.zeros((0,8))
        s.fl=r.random((int(9000*m['snow']),6)); s.dr=r.random((230,8))
    def frame(s,f,seedn=0):
        m=s.m; im,dep,vec=load(f'{s.dir}/{s.name}_{f:04d}.exr'); H,W=dep.shape; t=f/24*m['ts']; cam,tgt,lens=m['cam'][f+1]; cam=np.array(cam); F,R,U=cambasis(cam,tgt); fpx=W*lens/36
        dep=np.maximum(dep,.05); xx,yy=np.meshgrid((np.arange(W)+.5-W/2)/fpx,-(np.arange(H)+.5-H/2)/fpx); D=F+xx[...,None]*R+yy[...,None]*U; D/=np.linalg.norm(D,axis=-1,keepdims=True); cs=np.clip(D@SUN,0,1)
        # ---- fog
        warm=(cs**4)[...,None]; hot=(cs**24)[...,None]; fc=np.array([.37,.40,.50])*(1-warm)+np.array([1.05,.62,.38])*warm+np.array([1.0,.52,.22])*hot*.7
        skyc=sky_mask=np.clip((dep-7000)/900,0,1); g0=world.hpoint(cam[0],cam[1])
        dd=np.minimum(dep,8000); haze=1-np.exp(-dd*.00021*m['mist']); hs=5.5; dz=D[...,2]; hc=max(cam[2]-g0,0)
        k=np.where(np.abs(dz)<1e-3,1e-3,dz)/hs; od=.0030*m['mist']*np.exp(-hc/hs)*(1-np.exp(-np.clip(k*np.minimum(dd,900),-6,60)))/k; low=1-np.exp(-np.clip(od,0,9))
        wx=(cam[0]+D[...,0]*np.minimum(dd,300)); q=1-(1-haze*(1-sky_mask))*(1-low*.80); q=q[...,None]*.93; q=np.stack([ndi.gaussian_filter(q[...,0],2.6*W/1280)],-1) if m['cam'][f+1][2]>60 else q; im=im*(1-q)+fc*q
        # ---- motion blur
        if m['cam'][f+1][2]<60: im=mblur(im.astype(np.float32),dep.astype(np.float32),vec,.5,60.*W/1280,25)
        if m['cam'][f+1][2]>=60: dep=np.exp(ndi.gaussian_filter(np.log(dep),2.5*W/1280))
        amb=np.array([.50,.54,.66]); sunc=np.array([2.3,1.28,.62])
        def proj(P): d=P-cam; z=d@F; z_=np.maximum(z,.02); return W/2+(d@R)/z_*fpx,H/2-(d@U)/z_*fpx,z,np.linalg.norm(d,axis=-1),d
        def phase(d): c=np.clip((d/ (np.linalg.norm(d,axis=-1,keepdims=True)+1e-6))@SUN,-1,1); return .30+.95*np.clip(c,0,1)**5+.35*np.clip(c,0,1)**1.5
        L=[]
        if len(s.pf):
            P=s.pf; a=t-P[:,0]; ok=(a>0)&(a<P[:,9]); P=P[ok]; a=a[ok]; 
            if len(P):
                kd=3.0; q=(1-np.exp(-kd*a))/kd; X=P[:,1:4]+P[:,4:7]*q[:,None]; X[:,2]+=-.28*a*a*.6; X[:,0]-=.35*a*a*.5; u=a/P[:,9]; rad=P[:,7]+P[:,8]*(1-np.exp(-3.2*u)); al=P[:,10]*np.clip(u*14,0,1)*(1-u)**1.4
                x,y,z,d,dv=proj(X); ph=phase(dv); c=amb*.95+sunc*ph[:,None]*.62; k=(z>.25)&(np.abs(x-W/2)<W)&(np.abs(y-H/2)<H*1.5); near=np.clip((z-.3)/1.2,0,1)
                rp=np.minimum(rad*fpx/np.maximum(z,.1),W*.35); L.append(np.stack([x,y,rp,d,al*near,P[:,11],np.cos(P[:,12]+a*.5),np.sin(P[:,12]+a*.5),c[:,0],c[:,1],c[:,2],rad*.9+.02],1)[k])
        # wind drift near ground
        q=s.dr; span=46; X=np.stack([(q[:,0]*span-t*(1.7+1.5*q[:,3])*1.0)%span-span/2+cam[0]+F[0]*18,(q[:,1]*span-t*.6)%span-span/2+cam[1]+F[1]*18,np.zeros(len(q))],1); X[:,2]=world.height(X[:,0],X[:,1])+.10+.32*q[:,2]**2
        x,y,z,d,dv=proj(X); rad=.7+1.7*q[:,4]; c=amb*1.0+sunc*phase(dv)[:,None]*.45; al=.105*m['mist']*(.4+.6*np.sin(q[:,5]*6.28+t*1.3)**2)*np.clip((z-1.5)/3,0,1); k=(z>1.5); an=q[:,6]*6.28
        L.append(np.stack([x,y,np.minimum(rad*fpx/np.maximum(z,.1),W*.4),d,al,(q[:,7]*10)//1,np.cos(an),np.sin(an),c[:,0],c[:,1],c[:,2],rad*.6],1)[k])
        if m['heads']:   # breath
            n=26
            for j in range(4):
                for i in range(n):
                    tb=j*.95-.55+i*.018; a=t-tb; 
                    if a<=0 or a>1.5: continue
                    h=np.array(m['heads'][int(np.clip(tb/m['ts']*24,0,m['N']-1))]); rr=np.random.default_rng(i*31+j); v=h[3:]*rr.uniform(.6,1.1)+rr.normal(0,.10,3); qk=(1-np.exp(-2.6*a))/2.6; X=(h[:3]+v*qk+np.array([-.10,.0,.13])*a*a)[None]; x,y,z,d,dv=proj(X); u=a/1.5; rad=.018+.17*(1-np.exp(-2.2*u)); c=(amb*1.0+sunc*phase(dv)[:,None]*.6)[0]
                    L.append(np.array([[x[0],y[0],rad*fpx/z[0],d[0],.13*(1-u)**1.5*min(a*12,1),i%10,np.cos(i+a),np.sin(i+a),*c,.05]]))
        P=np.concatenate(L); P=P[np.argsort(-P[:,3])]; im=im.astype(np.float64); puffs(im,dep.astype(np.float64),P,s.tex)
        # chunks + flakes
        dt=.5/24*m['ts']; cam2,tgt2,_=m['cam'][min(f+2,len(m['cam'])-1)]; cam2=np.array(cam2); cm=(cam2-cam)*.5; L=[]
        def seg(X,Vv,r,al,cc=1.):
            x,y,z,d,dv=proj(X); F2,R2,U2=cambasis(cam2,tgt2); X2=X+Vv*dt; 
            # camera at half-shutter
            FF=F*.5+F2*.5;RR=R*.5+R2*.5;UU=U*.5+U2*.5; d2=X2-(cam+cm); z2=np.maximum(d2@FF,.02); xx2=W/2+(d2@RR)/z2*fpx;yy2=H/2-(d2@UU)/z2*fpx
            wd=r*fpx/np.maximum(z,.05); l=np.hypot(xx2-x,yy2-y); w2=np.clip(wd,.55,2.6*W/1280); a=al*np.minimum(1,(wd/w2)**1.2)*np.minimum(1,(1.8*w2/(l+1.8*w2))**1.05*np.clip(1.25-l/(34.*W/1280),.12,1)); k=(z>.3)&(z2>.3)&(x>-60)&(x<W+60)&(y>-60)&(y<H+60)&(l<220)
            c=(amb*1.05+sunc*phase(dv)[:,None]*.85)*cc; return np.stack([x,y,xx2,yy2,w2,d,a,c[:,0],c[:,1],c[:,2]],1)[k]
        if len(s.ck):
            P=s.ck;a=t-P[:,0];ok=(a>0)&(a<1.1);P=P[ok];a=a[ok]
            if len(P):
                kd=1.3;e=np.exp(-kd*a);X=P[:,1:4]+P[:,4:7]*((1-e)/kd)[:,None];X[:,2]-=4.0*a*a; V=P[:,4:7]*e[:,None];V[:,2]-=8.0*a; up=X[:,2]>world.height(X[:,0],X[:,1])-.02
                L.append(seg(X[up],V[up],P[up,7],np.clip((1.1-a[up])*4,0,1)*.9))
        q=s.fl; B=np.array([26,26,9.]); vz=.75+.5*q[:,3]; off=np.stack([-1.35*t+.25*np.sin(t*1.6+q[:,4]*6.28),-.45*t+.25*np.sin(t*1.3+q[:,5]*6.28),-vz*t],1); c0=cam+F*11; X=(q[:,:3]*B+off-c0+B/2)%B-B/2+c0
        L.append(seg(X,np.stack([-1.35+.4*np.cos(t*1.6+q[:,4]*6.28),-.45+.3*np.cos(t*1.3+q[:,5]*6.28),-vz],1),.0030+.0042*q[:,4]**2,np.full(len(q),.8)))
        P=np.concatenate(L);P=P[np.argsort(-P[:,5])]; streaks(im,dep.astype(np.float64),P)
        return s.grade(im,F,R,U,fpx,cam,dep,f)
    def grade(s,im,F,R,U,fpx,cam,dep,f):
        H,W=dep.shape; im=np.maximum(im,0)
        # sun disc glow, occluded softly
        z=SUN@F; add=np.zeros_like(im)
        if z>.1:
            sx,sy=W/2+(SUN@R)/z*fpx,H/2-(SUN@U)/z*fpx; Y,X=np.mgrid[0:H,0:W]; rr=np.hypot(X-sx,Y-sy)/W; xi,yi=int(np.clip(sx,0,W-1)),int(np.clip(sy,0,H-1)); w=int(W*.012)+1; vis=float(np.load(f'{s.dir}/vis_{s.name}.npy')[f])
            disc=np.clip((.0085-rr)/.0025,0,1)*(dep>7000); im=im+disc[...,None]*np.array([26,17,8.]); 
            add=(vis**.7)*(np.exp(-rr*20)*.55+np.exp(-rr*6)*.22)[...,None]*np.array([1.9,1.0,.42])
            for q,rad,a,c in((-.35,.020,.020,(.5,1.,.7)),(-.75,.045,.013,(1.,.6,.3)),(.45,.012,.028,(1.,.7,.4)),(-1.25,.085,.009,(.6,.7,1.))):
                gx,gy=W/2+(sx-W/2)*q,H/2+(sy-H/2)*q; rg=np.hypot(X-gx,Y-gy)/W; add=add+(vis*a*np.clip((rad-rg)/(rad*.18),0,1)*(.6+.4*rg/rad))[...,None]*np.array(c)
        lum=im.max(-1,keepdims=True); br=im*np.clip((lum-1.8)/2.,0,1); br=np.minimum(br,14); sm=br[::4,::4]; bl=sum(k*np.stack([ndi.gaussian_filter(sm[...,c],sg*W/1280/4) for c in range(3)],-1) for k,sg in((.12,5),(.08,16),(.06,48)))
        bl=np.stack([ndi.zoom(bl[...,c],(H/bl.shape[0],W/bl.shape[1]),order=1) for c in range(3)],-1); im=im+bl+add
        # upscale to output in log space
        if (W,H)!=(OW,OH):
            lg=np.log2(im+.02).astype(np.float32); lg=np.stack([np.asarray(Image.fromarray(lg[...,c]).resize((OW,OH),Image.LANCZOS)) for c in range(3)],-1); lg=lg+.45*(lg-np.stack([ndi.gaussian_filter(lg[...,c],1.3) for c in range(3)],-1)).clip(-.35,.35); im=np.exp2(lg)-.02
        return np.maximum(im,0)
def finish(im,f,expo=1.,seed=0,sat=1.12):
    H,W=im.shape[:2]; Y,X=np.mgrid[0:H,0:W]; v=1-.42*np.clip(np.hypot((X/W-.5)*1.0,(Y/H-.5)*.75)-.18,0,1)**1.5*2.2; x=im*(expo*.33)*v[...,None]
    M=np.array([[.84,.10,.06],[.05,.88,.07],[.03,.09,.88]]); x=x@M.T        # soft desaturating cross-talk for highlights
    a,b,c,d,e=2.51,.03,2.43,.59,.14; x=x+.035*np.exp(-x*9)*np.array([.75,.9,1.25])*0+0; x=np.clip(x*(a*x+b)/(x*(c*x+d)+e),0,1)
    L=(x@[.2126,.7152,.0722])[...,None]; x=L+(x-L)*sat; sh=(1-L)**3; hi=L**2; x=x+sh*np.array([-.012,.001,.022])+hi*np.array([.010,.002,-.004])
    x=np.clip(x,0,1)**(1/2.2); x=x+(x-.5)*x*(1-x)*.42; r=np.random.default_rng(1000*seed+f); g=ndi.gaussian_filter(r.normal(0,1,(H//1,W//1)).astype(np.float32),.7)*.019; x=x+g[...,None]*(1-.5*x)
    return (np.clip(x,0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    d,name,frames,out=sys.argv[1:5]; S=Shot(d,name); 
    for f in [int(q) for q in frames.split(',')]: t=time.time(); im=finish(S.frame(f),f); Image.fromarray(im).save(f'{out}/{name}_{f:04d}.png'); print(f,time.time()-t)
