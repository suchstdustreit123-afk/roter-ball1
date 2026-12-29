"""Filmmodelle -> kompakte Spielmodelle (dezimiert, quantisiert)"""
import sys,json,numpy as np,bpy,bl,os
from scipy.spatial import cKDTree
import wolf,mammoth,quad,actors
from rig import *
OUT=sys.argv[1];os.makedirs(OUT,exist_ok=True)
def decim(V,F,imp,tris):
    bl.clear();o=bl.mesh_obj('m',V,F);g=o.vertex_groups.new(name='g')
    q=np.round(np.clip(imp,0,1)*.74*20).astype(int)   # nie 1: volle Gewichte wuerden den Rest des Tieres wegkuerzen
    for k in np.unique(q): g.add(np.nonzero(q==k)[0].tolist(),float(k/20),'REPLACE')
    m=o.modifiers.new('d','DECIMATE');m.ratio=tris/len(F);m.use_collapse_triangulate=True
    if imp.max()>0: m.vertex_group='g';m.vertex_group_factor=1.;m.invert_vertex_group=True
    dg=bpy.context.evaluated_depsgraph_get();e=o.evaluated_get(dg).to_mesh();v=np.empty(len(e.vertices)*3,np.float32);e.vertices.foreach_get('co',v);e.calc_loop_triangles();f=np.empty(len(e.loop_triangles)*3,np.int32);e.loop_triangles.foreach_get('vertices',f)
    v,f=v.reshape(-1,3),f.reshape(-1,3)
    assert len(f)<tris*1.08 and np.abs(v.min(0)-V.min(0)).max()<.06*np.ptp(V,axis=0).max(),'Tier unvollstaendig'
    return v,f
def tube(P,r0,r1,n=5,m=5):
    from scipy.interpolate import CubicSpline
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];k=3+2*len(P);t=np.linspace(0,s[-1],k);c=CubicSpline(s,P) if len(P)>2 else (lambda q:np.stack([np.interp(q,s,P[:,i]) for i in range(3)],1));Q=c(t);T=np.gradient(Q,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);V=[]
    u=np.cross(T[0],[.3,.9,.1])
    for i in range(k):
        u=u-T[i]*(u@T[i]);u/=np.linalg.norm(u);v=np.cross(T[i],u);a=np.arange(m)/m*6.2832;r=r0+(r1-r0)*i/(k-1);V.append(Q[i]+r*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*v))
    V=np.concatenate(V+[Q[-1:]+T[-1]*r1]);F=[[i*m+j,i*m+(j+1)%m,(i+1)*m+j] for i in range(k-1) for j in range(m)]+[[i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(k-1) for j in range(m)]+[[(k-1)*m+j,(k-1)*m+(j+1)%m,k*m] for j in range(m)]
    return V,np.array(F)
def normals(V,F):
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);N=np.zeros_like(V,dtype=float)
    for i in range(3): np.add.at(N,F[:,i],fn)
    return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
def rigid(n,b,bones): W=np.zeros((n,len(bones)));W[:,bones.index(b)]=1;return W
def pack(name,bones,parts,J,lods):
    """parts per lod: (V,N,col,fdir,len,W,F, nfur)"""
    man=dict(bones=bones,joints={k:[round(float(x),5) for x in v] for k,v in J.items()},lods=[]);blob=bytearray()
    for V,N,col,fd,L,W,mat,F,nf in lods:
        lo,hi=V.min(0),V.max(0);n=len(V);order=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,order,1);w/=w.sum(1,keepdims=True);w8=np.round(w*255).astype(int);w8[:,0]+=255-w8.sum(1)
        A=np.zeros(n,dtype=[('p','<u2',4),('n','i1',4),('f','i1',4),('c','u1',4),('b','u1',4),('w','u1',4)])
        A['p'][:,:3]=np.round((V-lo)/(hi-lo)*65535);Lm=max(L.max(),1e-3);A['p'][:,3]=np.round(L/Lm*65535);A['n'][:,:3]=np.round(N*127);A['n'][:,3]=mat;A['f'][:,:3]=np.round(fd*127);A['c'][:,:3]=np.round(np.sqrt(np.clip(col,0,1))*255);A['c'][:,3]=255;A['b']=order;A['w']=w8
        while len(blob)%4: blob.append(0)
        vo=len(blob);blob+=A.tobytes();io=len(blob);blob+=F.astype('<u2').tobytes();assert n<65536
        man['lods'].append(dict(n=n,vo=vo,io=io,ni=int(F.size),nfur=int(nf*3),lo=lo.tolist(),hi=hi.tolist(),len=float(Lm)));print(name,'verts',n,'tris',len(F),'fur tris',nf)
    import base64;json.dump(dict(base64=base64.b64encode(blob).decode()),open(f'{OUT}/{name}.json','w'));return man
def build(name,V,F,N,W,col,L,flow,bones,imp,extras,lift,tr):
    fl=W@np.array([flow[b] for b in bones],float);lods=[];T=cKDTree(V)
    for tris,ex in zip(tr,(extras(1),extras(0))):
        v,f=decim(V,F,imp,tris);_,i=T.query(v,k=4);w=1/(np.linalg.norm(V[i]-v[:,None],axis=2)+1e-4);w/=w.sum(1,keepdims=True);q=lambda X:np.einsum('ij,ij...->i...',w,X[i]);n=normals(v,f);n0=q(N);n=np.where((n*n0).sum(1,keepdims=True)>0,n*.4+n0*.6,n0);n/=np.linalg.norm(n,axis=1,keepdims=True)
        d=q(fl);d-=(d*n).sum(1,keepdims=True)*n;d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;d=d+n*lift;d/=np.linalg.norm(d,axis=1,keepdims=True)
        Vs=[v];Ns=[n];Cs=[q(col)];Ds=[d];Ls=[q(L)];Ws=[q(W)];Ms=[np.zeros(len(v))];Fs=[f];o=len(v)
        for ev,ef,b,ec,m in ex:
            ef=np.asarray(ef);ef=np.concatenate([ef[:,[0,1,2]],ef[:,[0,2,3]]]) if ef.shape[1]==4 else ef
            Vs.append(ev);Ns.append(normals(np.asarray(ev,float),ef));Cs.append(np.broadcast_to(ec,(len(ev),3)));Ds.append(np.zeros((len(ev),3)));Ls.append(np.zeros(len(ev)));Ws.append(b if isinstance(b,np.ndarray) else rigid(len(ev),b,bones));Ms.append(np.full(len(ev),m));Fs.append(ef+o);o+=len(ev)
        lods.append((np.concatenate(Vs),np.concatenate(Ns),np.concatenate(Cs),np.concatenate(Ds),np.concatenate(Ls),np.concatenate(Ws),np.concatenate(Ms),np.concatenate(Fs),len(f)))
    return lods
EY,IV=100,50   # Materialkennung: Auge, Horn/Zahn
def eyes(E,r,ax,inner,outer,pw,iw,k):
    v,f=actors.ico(1 if k else 0);o=[]
    for e in E:
        y=np.sign(e[1]);a=ax(y);a=a/np.linalg.norm(a);c=v@a;o.append((v*r+e,f,'head',np.where((c>pw)[:,None],[.004]*3,np.where((c>iw)[:,None],inner,outer)),EY))
    return o
MAN={}
WAS=sys.argv[2:] or ['wolf','mammut','rentier','baer']
if 'wolf' in WAS:
    z=np.load(actors.CA+'wolf_mesh.npz');V,F,N,W=[z[k] for k in'VFNW'];col,L=wolf.color(V,W);B={b:W[:,i] for i,b in enumerate(wolf.BONES)}
    def wx(k):
        o=eyes(wolf.EYES,wolf.EYER,lambda y:wolf.HR@Rz(y*40*D)@np.array([1,0,0]),[1.,.58,.10],[.03,.025,.02],.90,.60,2 if k else 0)
        if k:
            X=wolf.extras(wolf.BONES)[2:]
            for v,f,w,c,m in X:
                if m=='tongue': iv,iff=actors.ico(1);t=v;o.append((t,f,w.astype(float),c*.7,IV))
                else: o.append((v,f,w.astype(float),c,IV))
        return o
    imp=np.clip(.12+B['head']*.9+B['jaw']*.8+B['earL']*.5+B['earR']*.5+.25*sum(B[k+s] for k in('mc','ftoe','mt','htoe') for s in'LR'),0,1)
    MAN['wolf']=pack('wolf',wolf.BONES,None,wolf.J,build('wolf',V,F,N,W,col*.62+.0,L,{**wolf.FLOW,'head':tuple(wolf.HR@[-1,0,0]),'jaw':tuple(wolf.HR@[-1,0,-.1])},wolf.BONES,imp,wx,.45,(8200,2400)))
if 'mammut' in WAS:
    z=np.load(actors.CA+'mammoth_mesh.npz');V,F,N,W=[z[k] for k in'VFNW'];col,L=mammoth.color(V,W);B={b:W[:,i] for i,b in enumerate(mammoth.BONES)}
    def mx(k):
        o=eyes(mammoth.EYES,mammoth.EYER,lambda y:np.array([.35,y*.93,-.05]),[.16,.06,.018],[.12,.09,.07],.9,.66,1)
        o=[(v-[0,np.sign(e[1])*.012,0],f,b,c,m) for (v,f,b,c,m),e in zip(o,mammoth.EYES)]
        for y in(1,-1): v,f,c=mammoth.tusk(y,34 if k else 16,10 if k else 6);o.append((v,f[:,::-1] if 0 else f,'head',c,IV))
        if k:
            v,f=actors.ico(0)
            for s,y in(('L',1),('R',-1)):
                for b,cx,r in(('ff'+s,.76,.225),('hf'+s,-1.06,.205)):
                    for a in(-52,-18,18,52): o.append((v*[.030,.062,.075]@Rz(a*D).T+[cx+np.cos(a*D)*r,y*(.42 if b[:2]=='ff' else .40)+np.sin(a*D)*r*.92,.075],f,b,[.16,.12,.09],IV))
        return o
    imp=np.clip(.15+B['head']*.8+sum(B[t] for t in mammoth.TR)*.7,0,1)
    MAN['mammut']=pack('mammut',mammoth.BONES,None,mammoth.J,build('mammut',V,F,N,W,col*1.15,L,mammoth.FLOW,mammoth.BONES,imp,mx,.40,(7800,2600)))
if 'rentier' in WAS:
    R=quad.rentier();V,F,N,W=R.mesh();col,L=R.color(V,W);B={b:W[:,i] for i,b in enumerate(wolf.BONES)}
    def rx(k):
        o=eyes(R.EYES,R.EYER,lambda y:R.HR@np.array([.3,y,0]),[.03,.018,.012],[.02,.015,.012],.8,.3,1)
        for P,a,b in R.antlers():
            v,f=tube(P,a,b,m=5 if k else 3);t=np.linspace(0,1,len(v))[:,None];o.append((v,f,'head',np.array([.13,.085,.055])*(1-t*.4)+np.array([.42,.33,.23])*t*.4,IV))
        return o
    imp=np.clip(.12+B['head']+B['jaw']+.3*sum(B[k+s] for k in('mc','ftoe','mt','htoe') for s in'LR')+B['earL']+B['earR'],0,1)
    MAN['rentier']=pack('rentier',wolf.BONES,None,R.J,build('rentier',V,F,N,W,col*.75,L,{**R.FLOW,'head':tuple(R.HR@[-1,0,0])},wolf.BONES,imp,rx,.42,(6000,2000)))
if 'baer' in WAS:
    R2=quad.baer();V,F,N,W=R2.mesh();col,L=R2.color(V,W);B={b:W[:,i] for i,b in enumerate(wolf.BONES)}
    def bx(k):
        o=eyes(R2.EYES,R2.EYER,lambda y:R2.HR@Rz(y*40*D)@np.array([1,0,0]),[.16,.07,.02],[.02,.015,.012],.88,.55,1);v,f=actors.ico(0)
        for s,y in(('L',1),('R',-1)):
            for i in range(5 if k else 0):
                q=(i-2)/2
                for b,cx,yy in(('ftoe'+s,.645,.20),('htoe'+s,-.475,.19)): o.append((v*[.045,.011,.014]+[cx-abs(q)*.025,y*yy+q*.075,.035],f,b,[.05,.04,.035],IV))
            if k:
                for x_,b,zz,sg in((.205,'head',-.062,-1),(.0,'jaw',0,1)):
                    p=R2.hd(.20,y*.018,-.058) if b=='head' else R2.hd(.06+.125*np.cos(R2.jawa),y*.014,-.035-.125*np.sin(R2.jawa));o.append((v*[.012,.010,.034]+p,f,b,[.75,.68,.52],IV))
        return o
    imp=np.clip(.12+B['head']+B['jaw'],0,1)
    MAN['baer']=pack('baer',wolf.BONES,None,R2.J,build('baer',V,F,N,W,col,L,{**R2.FLOW,'head':tuple(R2.HR@[-1,0,0])},wolf.BONES,imp,bx,.45,(6000,2000)))
for k in MAN: json.dump(MAN[k],open(f'{OUT}/{k}.teil.json','w'))
alle={k:json.load(open(f'{OUT}/{k}.teil.json')) for k in('wolf','mammut','rentier','baer') if os.path.exists(f'{OUT}/{k}.teil.json')}
json.dump(alle,open(f'{OUT}/tiere.json','w'),separators=(',',':'))
