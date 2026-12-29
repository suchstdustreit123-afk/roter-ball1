import numpy as np,bpy,bl,os
from noise import fbm
from rig import sstep
CA=os.path.dirname(os.path.abspath(__file__))+'/../cache/'
def sunvec(az,el): az,el=np.radians(az),np.radians(el); return np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)])
SUN_AZ,SUN_EL=62.,9.   # azimuth from +x towards +y
SUN=sunvec(SUN_AZ,SUN_EL)
def sky(d,clouds=True):
    """HDR radiance for direction array (...,3)"""
    z=d[...,2]; c=np.clip((d*SUN).sum(-1),-1,1); zz=np.clip(z,0,1)
    zen=np.array([.085,.17,.38]); mid=np.array([.30,.40,.56]); hzc=np.array([.74,.52,.42]); hzs=np.array([1.75,.88,.38])
    a=(np.clip(c,0,1)**3)[...,None]; hz=hzc*(1-a)+hzs*a
    t1=np.exp(-zz*7.5)[...,None]; t2=np.exp(-zz*2.0)[...,None]
    s=hz*t1+(1-t1)*(mid*t2+zen*(1-t2))
    glow=.55*np.exp(-(1-c)*28)+.35*np.exp(-(1-c)*5)+2.2*np.exp(-(1-c)*400)
    s=s+glow[...,None]*np.array([1.9,1.0,.42])
    if clouds:
        den=zz+.055; u=d[...,0]/den; v=d[...,1]/den
        n=fbm(u*.55+3,v*1.15+9,6,5); n2=fbm(u*1.7+n*2,v*2.6,5,11)
        cov=sstep(n*.72+n2*.28,.47,.70)*sstep(zz,.015,.07)
        su=u-SUN[0]*.35;sv=v-SUN[1]*.35; nl=fbm(su*.55+3,sv*1.15+9,5,5)
        lit=np.clip(.55+(n-nl)*5.,0,1)[...,None]
        near=np.clip(c,0,1)[...,None]**4
        dark=np.array([.27,.27,.36])*(1-near*.4)+np.array([.55,.26,.15])*near; bright=np.array([.95,.66,.54])*(1-near)+np.array([2.9,1.45,.62])*near
        cl=dark*(1-lit)+bright*lit; k=(cov*.86)[...,None]; s=s*(1-k)+cl*k
    return s.astype(np.float32)
def sky_image(w=4096):
    f=CA+'sky.exr'; h=w//2
    if not os.path.exists(f):
        import OpenEXR
        lon=(.5-(np.arange(w)+.5)/w)*2*np.pi; lat=(.5-(np.arange(h)+.5)/h)*np.pi
        lo,la=np.meshgrid(lon,lat); d=np.stack([np.cos(lo)*np.cos(la),np.sin(lo)*np.cos(la),np.sin(la)],-1)
        im=sky(d); OpenEXR.File({'type':OpenEXR.scanlineimage},{'RGB':im}).write(f)
    return bpy.data.images.load(f)
def set_world(strength=1.):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; nt=w.node_tree; nt.nodes.clear()
    o=nt.nodes.new('ShaderNodeOutputWorld');b=nt.nodes.new('ShaderNodeBackground');e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=sky_image(); 
    try: e.image.colorspace_settings.name='Linear Rec.709'
    except Exception as x: print(x)
    nt.links.new(e.outputs[0],b.inputs[0]);nt.links.new(b.outputs[0],o.inputs[0]); b.inputs[1].default_value=strength; w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=512
def height(x,y):
    x=np.asarray(x,float);y=np.asarray(y,float); r=np.abs(y)
    h=(fbm(x*.035,y*.035,3,1)-.5)*1.3+(fbm(x*.16+5,y*.16,3,2)-.5)*.34
    h=h+(fbm(x*.55+y*.25,y*1.6-x*.2,3,3)-.5)*.085+(fbm(x*2.6,y*3.4,2,4)-.5)*.022
    far=sstep(np.hypot(x-20,y),60,420); return h+far*(fbm(x*.006+7,y*.006,4,8)-.42)*34
def hpoint(x,y): return float(height(np.array([x]),np.array([y]))[0])
def axis(a,b,h,far,g=1.09):
    m=np.arange(a,b+h/2,h); e=[];s=h;p=0
    while p<far: s*=g;p+=s;e.append(p)
    e=np.array(e); return np.concatenate([a-e[::-1],m,b+e])
class Terrain:
    def __init__(s,x0,x1,y0,y1,h=.06,far=1500):
        X,Y=axis(x0,x1,h,far),axis(y0,y1,h,far); s.X,s.Y=X,Y; nx,ny=len(X),len(Y); s.n=(nx,ny)
        gx,gy=np.meshgrid(X,Y,indexing='ij'); s.z0=height(gx,gy); i=np.arange(nx*ny).reshape(nx,ny)
        F=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); s.V=np.stack([gx,gy,s.z0],-1).astype(np.float32)
        print('terrain',nx,ny,nx*ny); s.o=bl.mesh_obj('snow',s.V.reshape(-1,3),F,mat=snowmat()); s.applied=0
    def stamp(s,prints):
        """prints: list of (x,y,yaw,r,depth) ; cumulative"""
        new=prints[s.applied:]
        if not new: return
        for x,y,yaw,r,dep in new:
            R=r*3.2; a,b=np.searchsorted(s.X,[x-R,x+R]);c,d=np.searchsorted(s.Y,[y-R,y+R])
            if b-a<2 or d-c<2: continue
            gx,gy=np.meshgrid(s.X[a:b]-x,s.Y[c:d]-y,indexing='ij'); u=(gx*np.cos(yaw)+gy*np.sin(yaw));v=-gx*np.sin(yaw)+gy*np.cos(yaw)
            q=np.sqrt((u/1.15)**2+v**2)/r+(fbm((gx+x)*9/ (r*8),(gy+y)*9/(r*8),2,31)-.5)*.35
            dent=-dep*(1-sstep(q,.75,1.15))+dep*.38*np.exp(-((q-1.38)/.27)**2)*(1+.5*np.clip(-u/r,-1,1)); tr=-dep*.35*np.exp(-(v/r/.8)**2)*sstep(-u/r,.3,1.)*(1-sstep(-u/r,1.6,3.))
            z=s.V[a:b,c:d,2]; s.V[a:b,c:d,2]=np.where(dent<0,np.minimum(z,s.z0[a:b,c:d]+dent),z+dent)+tr*.6
        s.applied=len(prints); bl.set_verts(s.o,s.V.reshape(-1,3))
def snowmat():
    if 'snow' in bpy.data.materials: return bpy.data.materials['snow']
    m,nt,out=bl.mat('snow'); N=nt.nodes.new;l=nt.links.new
    b=N('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value=(.80,.84,.90,1); b.inputs['Roughness'].default_value=.62; b.inputs['Specular IOR Level'].default_value=.16
    b.inputs['Sheen Weight'].default_value=.0
    g=N('ShaderNodeNewGeometry'); n1=N('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=9;n1.inputs['Detail'].default_value=5; n2=N('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=70;n2.inputs['Detail'].default_value=2
    l(g.outputs['Position'],n1.inputs['Vector']);l(g.outputs['Position'],n2.inputs['Vector'])
    u1=N('ShaderNodeBump');u1.inputs['Strength'].default_value=.55;u1.inputs['Distance'].default_value=.05;l(n1.outputs[0],u1.inputs['Height'])
    u2=N('ShaderNodeBump');u2.inputs['Strength'].default_value=.35;u2.inputs['Distance'].default_value=.008;l(n2.outputs[0],u2.inputs['Height']);l(u1.outputs[0],u2.inputs['Normal']);l(u2.outputs[0],b.inputs['Normal'])
    l(b.outputs[0],out.inputs[0]); return m
def rockmat():
    if 'rock' in bpy.data.materials: return bpy.data.materials['rock']
    m,nt,out=bl.mat('rock'); N=nt.nodes.new;l=nt.links.new
    b=N('ShaderNodeBsdfPrincipled');b.inputs['Roughness'].default_value=.85; g=N('ShaderNodeNewGeometry');s=N('ShaderNodeSeparateXYZ');l(g.outputs['Normal'],s.inputs[0]); a=N('ShaderNodeAttribute');a.attribute_name='snowm'
    l(a.outputs['Fac'],(mx:=N('ShaderNodeMix')).inputs['Factor']); mx.data_type='RGBA'; mx.inputs[6].default_value=(.062,.055,.052,1);mx.inputs[7].default_value=(.80,.84,.90,1); l(mx.outputs[2],b.inputs['Base Color']);l(b.outputs[0],out.inputs[0]); return m
def mountains(R0=1900,R1=6500,H=1150,na=2600,nr=230,seed=21):
    a=np.linspace(0,2*np.pi,na,endpoint=False);r=np.linspace(0,1,nr); A,Rr=np.meshgrid(a,r,indexing='ij'); rad=R0+(R1-R0)*Rr; x=rad*np.cos(A);y=rad*np.sin(A)
    rg=fbm(x/1150,y/1150,8,seed,True,.52); big=fbm(x/3100+4,y/3100,3,seed+5)
    z=H*rg**1.25*(.35+1.4*big)*sstep(Rr,0,.42)*(1-.25*Rr)*(1-.80*np.exp(-(((np.degrees(A)-SUN_AZ+180)%360-180)/26)**2))-25
    V=np.stack([x,y,z],-1); i=np.arange(na*nr).reshape(na,nr); j=np.roll(i,-1,0); F=np.stack([i[:,:-1],i[:,1:],j[:,1:],j[:,:-1]],-1).reshape(-1,4)
    da=np.gradient(V,axis=0);dr=np.gradient(V,axis=1); n=np.cross(dr,da); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; nz=np.abs(n[...,2])
    sn=sstep(nz+(fbm(x/90,y/90,4,40)-.5)*.35,.60,.74)
    return bl.mesh_obj('mount',V.reshape(-1,3),F,mat=rockmat(),attrs=dict(snowm=('FLOAT',sn)))
def rocks(places,seed=0):
    import actors
    r=np.random.default_rng(seed); v,f=actors.ico(4)
    for x,y,s in places:
        o=r.random(3)*50; q=v*(1+.55*(fbm(v[:,0]*1.3+o[0],v[:,1]*1.3+v[:,2]*1.1+o[1],5,3)-.5)[:,None]*1.6); q=np.sign(q)*np.abs(q)**.85*np.array([1.25,1,.72])*s; a=r.random()*6.28;c,sn=np.cos(a),np.sin(a)
        q=np.stack([q[:,0]*c-q[:,1]*sn,q[:,0]*sn+q[:,1]*c,q[:,2]],1); n=v[:,2]; m=sstep(n+(fbm(q[:,0]*5/s,q[:,1]*5/s,3,9)-.5)*.5,.35,.55); q[:,2]+=m*.06*s
        bl.mesh_obj('rock',q+[x,y,hpoint(x,y)+.1*s],f,mat=rockmat(),attrs=dict(snowm=('FLOAT',m)))
def straw():
    m=bpy.data.materials.get('straw')
    if m: return m
    m,nt,out=bl.mat('straw');N=nt.nodes.new;l=nt.links.new; a=N('ShaderNodeAttribute');a.attribute_name='Cd'; d=N('ShaderNodeBsdfDiffuse');t=N('ShaderNodeBsdfTranslucent');x=N('ShaderNodeMixShader');x.inputs[0].default_value=.4
    l(a.outputs['Vector'],d.inputs[0]);l(a.outputs['Vector'],t.inputs[0]);l(d.outputs[0],x.inputs[1]);l(t.outputs[0],x.inputs[2]);l(x.outputs[0],out.inputs[0]); return m
def grass(n,x0,x1,y0,y1,seed=0,avoid=None,blades=30,hgt=.30,w=.0017,patch=.56):
    r=np.random.default_rng(seed); x=r.uniform(x0,x1,n*4);y=r.uniform(y0,y1,n*4); k=fbm(x*.13+2,y*.13,3,51)+r.normal(0,.03,n*4)>patch-.06
    if avoid is not None: k&=~avoid(x,y)
    x,y=x[k][:n],y[k][:n]; m=len(x); X=np.repeat(x,blades);Y=np.repeat(y,blades);a=r.random(m*blades)*6.28;sp=np.abs(r.normal(0,.05,m*blades)); hh=np.repeat(hgt*r.uniform(.45,1.25,m),blades)*r.uniform(.45,1.1,m*blades)
    bx,by=X+np.cos(a)*sp,Y+np.sin(a)*sp; z=height(bx,by)-.03; K=5;t=np.linspace(0,1,K)[None]; lean=r.uniform(.1,1.05,m*blades)
    dx=np.cos(a)*lean-.25;dy=np.sin(a)*lean; P=np.stack([bx[:,None]+dx[:,None]*hh[:,None]*t**1.8,by[:,None]+dy[:,None]*hh[:,None]*t**1.8,z[:,None]+hh[:,None]*(t-.25*lean[:,None]*t**2.4)],-1)
    c=np.array([.36,.24,.11])*r.uniform(.5,1.35,(m*blades,1)); o=bl.hair_obj('grass',P,w*np.array([1,1,.85,.6,.15])[None],c,straw()); return o
def conifer(seed,H=9.):
    r=np.random.default_rng(seed); S=[];C=[];Ra=[]
    K=5;t=np.linspace(0,1,K)
    # trunk
    tr=np.stack([np.cumsum(r.normal(0,.03,K)),np.cumsum(r.normal(0,.03,K)),t*H],1); S.append(tr);C.append([.045,.03,.022]);Ra.append(.013*H*(1-t*.95))
    nb=int(17*H)
    for i in range(nb):
        q=.10+.89*(i+r.random())/nb; z=q*H; L=(1-q)**.8*H*.23*r.uniform(.65,1.15)+.12; a=i*2.399+r.normal(0,.3); d=np.array([np.cos(a),np.sin(a)])
        b=np.array([[d[0]*L*u,d[1]*L*u,z-L*(.12*u+.42*u*u-.16*u**4)] for u in t]); S.append(b);C.append([.045,.03,.022]);Ra.append(np.full(K,.022)*(1-t*.8)+.004)
        nt_=int(12+L*32); u=r.random(nt_)**.75; bp=np.stack([np.interp(u,t,b[:,j]) for j in range(3)],1); sd=r.choice([-1,1],nt_)
        for m in range(nt_):
            ll=(.20+.30*L/2.2*(1-u[m]*.5))*r.uniform(.6,1.2); dd=np.array([d[0]*.65-d[1]*sd[m]*.8,d[1]*.65+d[0]*sd[m]*.8,-.35-.2*r.random()]); p=bp[m]+dd*ll*t[:,None]; p[:,2]-=.22*ll*t**2
            S.append(p);C.append(np.array([.022,.042,.026])*r.uniform(.6,1.5));Ra.append(np.array([.7,1,1,.8,.2])*.026)
            if r.random()<.62: S.append(p*1.0+[0,0,.030]);C.append([.74,.79,.87]);Ra.append(np.array([.8,1,.9,.6,.1])*.032)
    return np.array(S,np.float32),np.array(C,np.float32),np.array(Ra,np.float32)
def trees(places,seed=0,nvar=4):
    r=np.random.default_rng(seed); vs=[]
    f=CA+'trees.npz'
    for i in range(nvar):
        g=CA+f'tree{i}.npz'
        if not os.path.exists(g): P,C,R=conifer(100+i,[9,11,7,8.5][i]); np.savez(g,P=P,C=C,R=R)
        z=np.load(g); o=bl.hair_obj(f'tree{i}',z['P'],z['R'],z['C'],straw()); o.location=(0,0,-500); vs.append(o)
    for x,y,s in places:
        o=bpy.data.objects.new('t',vs[r.integers(nvar)].data); bpy.context.scene.collection.objects.link(o); o.location=(x,y,hpoint(x,y)-.25); o.rotation_euler=(r.normal(0,.03),r.normal(0,.03),r.random()*6.28); o.scale=(s*r.uniform(.9,1.1),)*2+(s,)
def forest(n,seed,xr,yr,thr=.52):
    r=np.random.default_rng(seed);x=r.uniform(*xr,n*6);y=r.uniform(*yr,n*6);k=fbm(x*.018,y*.018,3,71)>thr;x,y=x[k][:n],y[k][:n]; return [(a,b,r.uniform(.55,1.25)) for a,b in zip(x,y)]
