import numpy as np, numba as nb
from skimage import measure
# prim: dict(kind 'cone'|'ell', bone, a,b,r1,r2 | c,r,R , k)
@nb.njit(parallel=True,fastmath=True,cache=True)
def _cone(P,a,b,r1,r2):
    n=P.shape[0]; out=np.empty(n,np.float32)
    ba=b-a; l2=ba[0]**2+ba[1]**2+ba[2]**2; rr=r1-r2; a2=l2-rr*rr; il2=1/l2
    for i in nb.prange(n):
        p0=P[i,0]-a[0];p1=P[i,1]-a[1];p2=P[i,2]-a[2]
        y=p0*ba[0]+p1*ba[1]+p2*ba[2]; z=y-l2
        q0=p0*l2-ba[0]*y;q1=p1*l2-ba[1]*y;q2=p2*l2-ba[2]*y
        x2=q0*q0+q1*q1+q2*q2; y2=y*y*l2; z2=z*z*l2
        k=np.sign(rr)*rr*rr*x2
        if np.sign(z)*a2*z2>k: d=np.sqrt(x2+z2)*il2-r2
        elif np.sign(y)*a2*y2<k: d=np.sqrt(x2+y2)*il2-r1
        else: d=(np.sqrt(x2*a2*il2)+y*rr)*il2-r1
        out[i]=d
    return out
@nb.njit(parallel=True,fastmath=True,cache=True)
def _ell(P,c,r,R):
    n=P.shape[0]; out=np.empty(n,np.float32)
    for i in nb.prange(n):
        p0=P[i,0]-c[0];p1=P[i,1]-c[1];p2=P[i,2]-c[2]
        x=R[0,0]*p0+R[1,0]*p1+R[2,0]*p2
        y=R[0,1]*p0+R[1,1]*p1+R[2,1]*p2
        z=R[0,2]*p0+R[1,2]*p1+R[2,2]*p2
        k0=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2)
        k1=np.sqrt((x/r[0]**2)**2+(y/r[1]**2)**2+(z/r[2]**2)**2)
        out[i]=k0*(k0-1)/k1 if k1>1e-9 else -min(r[0],r[1],r[2])
    return out
def ev(P,p):
    f=lambda v:np.asarray(v,np.float64)
    if p['kind']=='cone': return _cone(P,f(p['a']),f(p['b']),float(p['r1']),float(p['r2']))
    return _ell(P,f(p['c']),f(p['r']),f(p['R']))
def smin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def field(P,prims,carves):
    d=None
    for p in prims:
        e=ev(P,p); d=e if d is None else smin(d,e,p['k'])
    for p in carves:
        e=ev(P,p); k=p['k']; d=-smin(-d,e,k)
    return d
def build(prims,carves,lo,hi,h,bones,s,iters=6):
    lo=np.array(lo,float);hi=np.array(hi,float)
    n=np.ceil((hi-lo)/h).astype(int)+1
    ax=[lo[i]+np.arange(n[i])*h for i in range(3)]
    G=np.stack(np.meshgrid(*ax,indexing='ij'),-1).reshape(-1,3).astype(np.float32)
    D=field(G,prims,carves).reshape(n)
    V,F,N,_=measure.marching_cubes(D,0,spacing=(h,)*3); V=(V+lo).astype(np.float32)
    # keep largest component
    import scipy.sparse as sp
    from scipy.sparse.csgraph import connected_components
    m=len(V); E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); A=sp.coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(m,m)); A=((A+A.T)>0).astype(np.float32).tocsr()
    nc,lab=connected_components(A); big=np.bincount(lab).argmax(); keep=lab==big
    print('verts',m,'comps',nc,'kept',keep.sum())
    idx=-np.ones(m,int); idx[keep]=np.arange(keep.sum()); V=V[keep]; F=idx[F[keep[F].all(1)]]; A=A[keep][:,keep]
    # weights
    bi={b:i for i,b in enumerate(bones)}; W=np.zeros((len(V),len(bones)),np.float32)
    for p in prims:
        W[:,bi[p['bone']]]+=np.exp(-np.clip(ev(V,p),-1,1)/p.get('s',s))*p.get('w',1)
    W/=W.sum(1,keepdims=True)
    deg=np.asarray(A.sum(1)).ravel(); L=sp.diags(1/deg)@A
    for _ in range(iters): W=.5*W+.5*(L@W)
    # light smoothing (Taubin)
    for _ in range(4):
        V=V+.5*(L@V-V); V=V-.52*(L@V-V)
    # orientation fix
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    vol=(V[F[:,0]]*fn).sum()
    if vol<0: F=F[:,::-1]; fn=-fn
    N=np.zeros_like(V); 
    for i in range(3): np.add.at(N,F[:,i],fn)
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    return V.astype(np.float32),F.astype(np.int32),N.astype(np.float32),W.astype(np.float32)
