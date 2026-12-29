import sys,os,json,time,numpy as np,bpy,bl,actors,world,shots,importlib
from rig import *
a=sys.argv; name=a[1]; W,H,spp=int(a[2]),int(a[3]),int(a[4]); outd=a[5]; frames=a[6] if len(a)>6 else 'all'; thr=int(a[7]) if len(a)>7 else 0
sh=shots.S[name]; FPS=24; N=int(round(sh['dur']*FPS)); ts=sh['ts']; os.makedirs(outd,exist_ok=True)
T=lambda f:f/FPS*ts
fl=list(range(N)) if frames=='all' else [int(x) for x in frames.split(',')] if ':' not in frames else list(range(*[int(x) if x else (0 if i==0 else N) for i,x in enumerate(frames.split(':'))]))
fl=[f for f in fl if f<N and not os.path.exists(f'{outd}/{name}_{f:04d}.exr')]
# --- simulate feet
defs=sh['act']; mods=[importlib.import_module(d['kind']) for d in defs]; ev=[]; prints=[]
t0=-2.2; step=1/120.; prev=[{} for _ in defs]
for t in np.arange(t0,T(N)+.1,step):
    for i,(d,C) in enumerate(zip(defs,mods)):
        k=d['fn'](t)
        if k.get('feet_static') : 
            M,info=None,None
            if abs(t-t0)<1e-6 or abs(k['pos'][:2]-prev[i].get('p',k['pos'][:2])).max()>1e-4: 
                M,info=C.pose(ground=world.hpoint,**k)
            prev[i]['p']=k['pos'][:2]
            if info and k.get('air',0)<.02:
                for q,(w,ss,p) in info.items(): prints.append((t,w[0],w[1],k['yaw'],.052,.05,i))
                if abs(t-t0)>1e-3 and prev[i].get('air',0)>=.02: [ev.append((t,*info[q][0],0,0,.6,0,i)) for q in info]
            prev[i]['air']=k.get('air',0); continue
        M,info=C.pose(ground=world.hpoint,**k); v=k['speed']; yw=k['yaw']; big=d['kind']=='mammoth'
        for q,(w,ss,p) in info.items():
            pr=prev[i].get(q,'x'); on=ss is not None
            g=world.hpoint(w[0],w[1]) if (pr!='x' and on!=pr) or pr=='x' else 0
            if big and k.get('feet') is not None: on=w[2]-(world.hpoint(w[0],w[1])-.1)<.02
            if (on and pr is False) or (pr=='x' and on): prints.append((t,w[0],w[1],yw,.23 if big else .052,.13 if big else .055,i))
            if on and pr is False: ev.append((t,w[0],w[1],world.hpoint(w[0],w[1]),yw,v,1.0 if not big else 5.,0,i))
            if (not on) and pr is True: ev.append((t,w[0],w[1],world.hpoint(w[0],w[1]),yw,v,1.2 if not big else 4.,1,i))
            prev[i][q]=on
prints.sort(key=lambda p:p[0]); print('events',len(ev),'prints',len(prints),flush=True)
cams=[sh['cam'](T(f)) for f in range(-1,N+1)]
heads=[]
if sh.get('breath'):
    for f in range(N):
        k=defs[0]['fn'](T(f)); M,_=mods[0].pose(ground=world.hpoint,**k); m=mods[0]; heads.append([*ap(M['head'],m.hd(.235,0,-.055)),*(M['head'][:3,:3]@m.HR@[1,0,-.35])])
json.dump(dict(cam=[[list(map(float,c[0])),list(map(float,c[1])),float(c[2])] for c in cams],ev=[[float(x) for x in e] for e in ev],heads=np.array(heads).tolist(),N=N,ts=ts,W=W,H=H,mist=sh['mist'],snow=sh['snow']),open(f'{outd}/{name}.json','w'))
if not fl: sys.exit()
# --- build
bl.clear(); s=bl.cycles(W,H,spp,motion=False); s.render.fps=FPS; s.frame_start=-1;s.frame_end=N+1; world.set_world(1.22); bl.sun(world.SUN,9.5,(1,.60,.32),.8); cam=bl.camera()
if thr: s.render.threads_mode='FIXED'; s.render.threads=thr
vl=s.view_layers[0]; vl.use_pass_vector=True; vl.use_pass_mist=True; ms=s.world.mist_settings; ms.start=0;ms.depth=8000;ms.falloff='LINEAR'
im=s.render.image_settings
try: im.media_type='MULTI_LAYER_IMAGE'
except Exception as e: print(e)
im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; im.exr_codec='ZIP'
TR=world.Terrain(*sh['ext'],sh['h']); world.mountains()
x0,x1,y0,y1=sh['ext']; cx,cy=(x0+x1)/2,(y0+y1)/2
def ok(x,y): 
    az=np.degrees(np.arctan2(y-cams[0][0][1],x-cams[0][0][0])); return not(abs((az-world.SUN_AZ+180)%360-180)<9 and name in('s1','s7','s2','s3'))
fo=[p for p in world.forest(1500,1,(cx-240,cx+260),(cy-230,cy+230),.50) if max(abs(p[0]-cx)-(x1-x0)/2,abs(p[1]-cy)-(y1-y0)/2)>24 and ok(p[0],p[1])][:650]
world.trees(fo)
pp=np.array([p[1:3] for p in prints]); cp=np.array([c[0][:2] for c in cams])
from scipy.spatial import cKDTree
kt=cKDTree(pp); kc=cKDTree(cp)
def avoid(x,y): q=np.stack([x,y],1); return (kt.query(q)[0]<.30)|(kc.query(q)[0]<1.1)
world.grass(1500,x0-14,x1+14,y0-10,y1+16,avoid=avoid)
r=np.random.default_rng(4); rk=[]
while len(rk)<16:
    p=np.array([r.uniform(x0-12,x1+14),r.uniform(y0-8,y1+22)]); 
    if kt.query(p)[0]>2.4 and kc.query(p)[0]>3.5: rk.append((*p,r.uniform(.25,1.)))
world.rocks(rk)
fill=None
if sh['fill']:
    L=bpy.data.lights.new('fill','AREA'); L.energy=sh['fill']; L.size=2.5; L.color=(1,.86,.74); fill=bpy.data.objects.new('fill',L); s.collection.objects.link(fill); fill.rotation_mode='QUATERNION'
AC=[actors.Actor(d['kind'],f'a{i}',d['n'],seed=d.get('seed',1),bright=d.get('bright',1. if d['kind']=='wolf' else 1.3),width=d.get('w',1.),lod='' if (d['kind']=='mammoth' or (sh.get('nolod') and i==0)) else '_lo') for i,d in enumerate(defs)]
for f in range(-1,N+1):
    p,t,ln,dof,fs=cams[f+1]; bl.look(cam,p,t,ln,0,dof,fs)
    if f>-1 and cam.rotation_quaternion.dot(pq)<0: cam.rotation_quaternion.negate()
    pq=cam.rotation_quaternion.copy(); cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_quaternion',frame=f)
wind=np.array([-.10,-.05,0])
def geo(A,d,t):
    k=d['fn'](t); M,_=A.C.pose(ground=world.hpoint,**k); v=k['speed']; dr=np.array([np.cos(k['yaw']),np.sin(k['yaw']),0])*-v*(.030 if d['kind']=='wolf' else .085)
    g=1+.5*np.sin(1.9*t)+.3*np.sin(4.3*t+1); big=d['kind']=='mammoth'
    def force(P,h):
        q=.5+.5*np.sin(P[:,0]*3.1+P[:,2]*2.3-t*6.5)*np.sin(P[:,1]*2.7+t*3.7); o=(dr+wind*g*(2.2 if big else 1.4))[None]*(.6+.8*q[:,None]); 
        if big and v>0: o=o+np.array([0,0,1.])*(.22*np.sin(2*np.pi*(2*k['phase'])-P[:,2]*1.2))[:,None]
        return o
    return A.eval(M,force)
dt=1/96
for f in fl:
    tt=time.time(); t=T(f)
    for A,d in zip(AC,defs): A.set(geo(A,d,t),geo(A,d,t+dt*ts),dt)
    TR.stamp([p[1:6] for p in prints if p[0]<=t]); s.frame_set(f)
    if fill:
        from mathutils import Vector
        p,tg=Vector(cams[f+1][0]),Vector(cams[f+1][1]); fill.location=p+Vector((0,0,1.5)); fill.rotation_quaternion=(tg-fill.location).to_track_quat('-Z','Y')
    s.render.filepath=f'{outd}/_{name}_{f:04d}.exr'; g=time.time(); bpy.ops.render.render(write_still=True); os.rename(s.render.filepath,f'{outd}/{name}_{f:04d}.exr'); print(f'FRAME {name} {f}/{N} geo {g-tt:.1f} render {time.time()-g:.1f}',flush=True)
