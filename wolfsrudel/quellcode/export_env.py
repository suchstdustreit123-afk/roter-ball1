import sys,os,json,numpy as np,bpy,bl,world,OpenEXR
from PIL import Image
from rig import *
from noise import fbm
OUT=sys.argv[1]; what=sys.argv[2].split(',')
def cyc(w,h,spp):
    s=bl.cycles(w,h,spp); im=s.render.image_settings; im.file_format='OPEN_EXR'; im.color_depth='32'; return s
def rd(f):
    F=OpenEXR.File(f); ch=F.channels(); k=list(ch)[0]; return ch[k].pixels.astype(np.float32)
enc=lambda x:(np.clip(x/8,0,1)**(1/2.6)*255+.5).astype(np.uint8)
if 'pano' in what:
    # Berge: Cycles-Panorama, Kamera im Revierzentrum, mit Filmdunst
    bl.clear(); W,Hf=8192,4096; s=cyc(W,Hf,24); world.set_world(1.22); bl.sun(world.SUN,9.5,(1,.60,.32),.8); cam=bl.camera(); world.mountains()
    c=cam.data; c.type='PANO'
    try: c.panorama_type='EQUIRECTANGULAR'
    except Exception: c.cycles.panorama_type='EQUIRECTANGULAR'
    from mathutils import Euler
    cam.location=(0,0,8); cam.rotation_quaternion=Euler((np.pi/2,0,-np.pi/2)).to_quaternion()   # Blick +x
    e0,e1=-4.,26.; s.render.use_border=True; s.render.use_crop_to_border=True; s.render.border_min_x=0;s.render.border_max_x=1;s.render.border_min_y=(e0+90)/180;s.render.border_max_y=(e1+90)/180
    vl=s.view_layers[0]; vl.use_pass_z=True; s.render.film_transparent=True
    s.render.image_settings.media_type='MULTI_LAYER_IMAGE'; s.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    s.render.filepath='../out/pano.exr'; bpy.ops.render.render(write_still=True)
    F=OpenEXR.File('../out/pano.exr',separate_channels=True); d={}
    for p in F.parts:
        for k,v in p.channels.items(): d['.'.join(k.split('.')[-2:])]=v.pixels.astype(np.float32)
    im=np.stack([d['Combined.'+q] for q in'RGB'],-1); a=d['Combined.A']; z=np.minimum(d['Depth.Z'],8000); H,W=a.shape
    lon=(.5-(np.arange(W)+.5)/W)*2*np.pi; el=np.radians(e1-(np.arange(H)+.5)/H*(e1-e0)); lo,la=np.meshgrid(lon,el); D=np.stack([np.cos(lo)*np.cos(la),np.sin(lo)*np.cos(la),np.sin(la)],-1); cs=np.clip(D@world.SUN,0,1)
    warm=(cs**4)[...,None];hot=(cs**24)[...,None]; fc=np.array([.37,.40,.50])*(1-warm)+np.array([1.05,.62,.38])*warm+np.array([1.0,.52,.22])*hot*.7
    q=(1-np.exp(-z*.00021*1.1))[...,None]*.93; im=(im/np.maximum(a,1e-3)[...,None])*(1-q)+fc*q; sk=world.sky(D)*1.0
    out=im*a[...,None]+sk*(1-a[...,None]); print('max',out.max()); Image.fromarray(enc(out)).save(f'{OUT}/berge.webp',quality=88,method=6)
    Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).resize((2048,H//4)).save('../out/pano_a.png')
if 'sky' in what:
    w,h=2048,512; lon=(.5-(np.arange(w)+.5)/w)*2*np.pi; el=np.radians(90-(np.arange(h)+.5)/h*92); lo,la=np.meshgrid(lon,el); D=np.stack([np.cos(lo)*np.cos(la),np.sin(lo)*np.cos(la),np.sin(la)],-1); Image.fromarray(enc(world.sky(D))).save(f'{OUT}/himmel.webp',quality=92,method=6)
    # Umgebungslicht als Kugelfunktionen (Himmel oben, Schnee unten)
    r=np.random.default_rng(1); d=r.normal(size=(200000,3)); d/=np.linalg.norm(d,axis=1,keepdims=True); L=world.sky(np.where(d[:,2:]>0,d,d*[1,1,-1]))*1.22; E=(L[d[:,2]>0]*d[d[:,2]>0,2:]).mean(0)*2*np.pi+9.5*np.array([1,.6,.32])*world.SUN[2]*.8; L[d[:,2]<0]=np.array([.80,.84,.90])*E/np.pi*.75
    x,y,z=d.T; Y=np.stack([.282095+0*x,.488603*y,.488603*z,.488603*x,1.092548*x*y,1.092548*y*z,.315392*(3*z*z-1),1.092548*x*z,.546274*(x*x-y*y)],1); A=np.array([np.pi]+[2.094395]*3+[.785398]*5); c=(Y[:,:,None]*L[:,None,:]).mean(0)*4*np.pi*A[:,None]
    json.dump(dict(sh=np.round(c,4).tolist(),sun=world.SUN.tolist()),open(f'{OUT}/licht.json','w')); print(c[0]*.282)
if 'ast' in what:
    # Tannenast von oben, neutral ausgeleuchtet
    bl.clear(); s=cyc(512,256,64); s.cycles.max_bounces=3; bl.world((1,1,1),1.); s.render.film_transparent=True; cam=bl.camera(); cam.data.type='ORTHO'; r=np.random.default_rng(3); S=[];C=[];Ra=[];K=5;t=np.linspace(0,1,K)
    S.append(np.stack([t*1.9+.02,0*t,0*t],1));C.append([.05,.034,.024]);Ra.append(.022*(1-t*.8)+.003)
    for i in range(150):
        u=r.random()**.8;sd=r.choice([-1,1]);ll=(.16+.42*(1-u)**.8)*r.uniform(.7,1.15);dd=np.array([.62,sd*.85,-.12]);p=np.array([u*1.85+.03,0,0])+dd*ll*t[:,None];p[:,2]-=.1*ll*t**2;p[:,2]+=r.normal(0,.03);S.append(p);C.append(np.array([.030,.055,.034])*r.uniform(.6,1.5));Ra.append(np.array([.6,1,1,.8,.2])*.013)
        for j in range(5):
            q=r.random();b=p[0]+(p[-1]-p[0])*q;e=b+np.array([.6,sd*r.uniform(-.3,1),0])*ll*.35*t[:,None];S.append(e);C.append(np.array([.030,.055,.034])*r.uniform(.6,1.7));Ra.append(np.array([.8,1,.9,.6,.1])*.008)
        if r.random()<.55: S.append(p*[1,1,1]+[0,0,.03]);C.append([.80,.85,.92]);Ra.append(np.array([.6,1,.9,.5,.1])*.022)
    o=bl.hair_obj('ast',np.array(S,np.float32),np.array(Ra,np.float32),np.array(C),world.straw()); bl.look(cam,(1.0,0,5),(1.0,1e-4,0),50); cam.rotation_quaternion=(1,0,0,0); cam.data.ortho_scale=2.
    s.render.image_settings.color_mode='RGBA'; s.render.filepath='../out/ast.exr'; bpy.ops.render.render(write_still=True); F=OpenEXR.File('../out/ast.exr'); im=list(F.channels().values())[0].pixels; a=np.clip(im[...,3],0,1); rgb=im[...,:3]/np.maximum(a,.02)[...,None]
    from scipy import ndimage as ndi
    m=a>.3; i=ndi.distance_transform_edt(~m,return_distances=False,return_indices=True); rgb=rgb[i[0],i[1]]; g=lambda x:(np.clip(x,0,1)**(1/2)*255+.5).astype(np.uint8); Image.fromarray(np.dstack([g(rgb),(a*255).astype(np.uint8)])).save(f'{OUT}/ast.webp',quality=90,method=6,exact=True)
if 'puff' in what:
    import post; T=post.mktex(8,128); A=np.concatenate([np.concatenate(T[:4],1),np.concatenate(T[4:],1)],0); Image.fromarray((A*255).astype(np.uint8)).save(f'{OUT}/schnee.webp',quality=90)
