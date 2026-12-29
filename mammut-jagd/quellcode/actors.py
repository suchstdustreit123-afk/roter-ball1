import numpy as np,bpy,bl,fur,importlib,os
CA=os.path.dirname(os.path.abspath(__file__))+'/../cache/'
_m={}
def base(name,lod=''):
    key=name+lod
    if key not in _m:
        C=importlib.import_module(name); z=np.load(CA+name+'_mesh%s.npz'%lod); d={k:z[k] for k in 'VFNW'}; d['col'],d['L']=C.color(d['V'],d['W']); _m[key]=(C,d)
    return _m[key]
def ico(n=2):
    import bmesh; b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=n+1,radius=1); b.verts.ensure_lookup_table()
    V=np.array([v.co[:] for v in b.verts]);F=np.array([[v.index for v in f.verts] for f in b.faces]); b.free(); return V,F
MATS={}
def getmat(k):
    if k in MATS: return MATS[k]
    if k=='skin': m=bl.principled(k,rough=.55,attr='Cd')
    elif k=='hair': m=bl.hair_mat(k)
    elif k=='hairM': m=bl.hair_mat(k,rough=.42,tipmul=1.5,rootmul=.5)
    elif k=='eyeW':
        m,nt,out=bl.mat(k); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0],out.inputs[0]); b.inputs['Roughness'].default_value=.05; b.inputs['Coat Weight'].default_value=1; a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name='Cd'; nt.links.new(a.outputs['Vector'],b.inputs['Base Color'])
    elif k=='ivory': m=bl.principled(k,rough=.32,attr='Cd',Coat_Weight=.3,Coat_Roughness=.3,Subsurface_Weight=0.)
    elif k=='tongue': m=bl.principled(k,(.42,.10,.10),.25)
    MATS[k]=m; return m
class Part:
    """rigid/skinned extra piece"""
    def __init__(s,o,V,W): s.o=o;s.V=V;s.W=W
class Actor:
    def __init__(s,kind,name,nhair,seed=0,tint=(1,1,1),bright=1.,width=1.,lod=''):
        C,d=base(kind,lod); s.C=C;s.kind=kind;s.bones=C.BONES; s.parts=[]
        col=np.clip(d['col']*np.array(tint)*bright,0,.95)
        s.parts.append(Part(bl.mesh_obj(name,d['V'],d['F'],col=col*.55 if kind=='wolf' else col*.6,mat=getmat('skin')),d['V'],d['W']))
        s.H=C.hair(d,col,nhair,seed,width); 
        for h in s.H: h['o']=bl.hair_obj(name+'_fur',h['P'],h['rad'],h['col'],getmat('hair' if kind=='wolf' else 'hairM'))
        for V,F,W,colr,m in C.extras(s.bones): s.parts.append(Part(bl.mesh_obj(name+'_x',V,F,col=colr,mat=getmat(m)),V,W))
    def hide(s,h):
        for o in [p.o for p in s.parts]+[h['o'] for h in s.H]: o.hide_render=h
    def eval(s,M,force):
        MM=fur.mats(M,s.bones)
        out=[fur.skin(p.V,p.W,MM) for p in s.parts]
        for h in s.H:
            P=fur.skin(h['P'],h['W'],MM); f=np.asarray(force(P[:,0],h) if callable(force) else force,np.float32)
            out.append(fur.bend(P,h,f*(h['flop'][:,None] if 'flop' in h else 1.)))
        return out
    def set(s,A,B=None,dt=None):
        """A geometry at t, B at t+dt (for velocity, units per FRAME)"""
        k=0
        for p in s.parts: bl.set_verts(p.o,A[k],None if B is None else (B[k]-A[k])/dt); k+=1
        for h in s.H: bl.set_hair(h['o'],A[k],None if B is None else (B[k]-A[k])/dt); k+=1
