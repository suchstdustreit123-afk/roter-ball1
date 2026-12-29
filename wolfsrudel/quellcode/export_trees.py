"""Filmtannen mit fertigem Licht (Sonne steht im Spiel fest): 4 Baeume x 8 Blickrichtungen"""
import sys,os,numpy as np,bpy,bl,world,OpenEXR,actors
from PIL import Image
OUT,part=sys.argv[1],sys.argv[2]; CW,CH=256,512; H=[9,11,7,8.5]
if part!='fertig':
    v=int(part); bl.clear(); s=bl.cycles(CW,CH,48); s.cycles.max_bounces=5; s.render.film_transparent=True; world.set_world(1.22); bl.sun(world.SUN,9.5,(1,.60,.32),.8)
    z=np.load(actors.CA+f'tree{v}.npz'); o=bl.hair_obj('t',z['P'],z['R'],z['C'],world.straw())
    bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,.25)); p=bpy.context.object; p.visible_camera=False; p.data.materials.append(bl.principled('s',(.80,.84,.90),.7))
    c=bl.camera(); c.data.type='ORTHO'; c.data.sensor_fit='VERTICAL'; c.data.ortho_scale=H[v]*1.06; c.data.clip_end=500
    for k in range(8):
        a=k*np.pi/4; d=np.array([np.cos(a),np.sin(a),.035]); m=np.array([0,0,H[v]*.5]); bl.look(c,tuple(m+d*60),tuple(m),50); c.data.type='ORTHO'
        s.render.image_settings.file_format='OPEN_EXR'; s.render.image_settings.color_mode='RGBA'; s.render.filepath=f'../out/baum_{v}_{k}.exr'; bpy.ops.render.render(write_still=True)
else:
    from scipy import ndimage as ndi
    A=np.zeros((CH*4,CW*8,4),np.uint8)
    for v in range(4):
        for k in range(8):
            im=list(OpenEXR.File(f'../out/baum_{v}_{k}.exr').channels().values())[0].pixels; a=np.clip(im[...,3],0,1); rgb=im[...,:3]/np.maximum(a,.05)[...,None]; i=ndi.distance_transform_edt(~(a>.25),return_distances=False,return_indices=True); rgb=rgb[i[0],i[1]]
            A[v*CH:(v+1)*CH,k*CW:(k+1)*CW]=np.dstack([(np.clip(rgb/4,0,1)**(1/2.2)*255+.5),a*255])
    Image.fromarray(A).save(f'{OUT}/tannen.webp',quality=84,method=6,exact=True); B=Image.new('RGB',(2048,1024),(150,160,190)); t=Image.fromarray(A[:1024]); B.paste(t,(0,0),t); B.resize((1280,640)).save('../out/tannen.png'); print(os.path.getsize(f'{OUT}/tannen.webp'))
