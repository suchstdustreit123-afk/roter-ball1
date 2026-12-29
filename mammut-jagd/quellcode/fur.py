import numpy as np
from scipy.spatial import cKDTree
def nrm(v): return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-9)
def make(V,F,N,W,col,Len,flow,n,seed=0,K=5,lift=.35,clump=.55,clump_n=20,grav=0.,dens=None,lenvar=.25,curl=.06,uniform=None):
    """returns dict: rest strand points (n,K,3), W (n,B), col, len"""
    r=np.random.default_rng(seed)
    fa=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)
    fl=Len[F].mean(1); d=fa*(fl>.002)
    if dens is not None: d=d*dens[F].mean(1)
    f=r.choice(len(F),n,p=d/d.sum()); a,b=r.random((2,n)); m=a+b>1; a[m]=1-a[m]; b[m]=1-b[m]
    B=np.stack([1-a-b,a,b],1).astype(np.float32); T=F[f]
    q=lambda X: np.einsum('ij,ij...->i...',B,X[T])
    P=q(V);No=nrm(q(N));w=q(W);c=q(col);L=q(Len)*(1+lenvar*r.normal(0,1,n)).clip(.45,1.6)
    fd=nrm(w@flow); fd=fd-(fd*No).sum(1,keepdims=True)*No; fd=nrm(fd+r.normal(0,.13,(n,3)))
    lf=lift*(1+r.normal(0,.25,n))[:,None]
    pts=np.empty((n,K,3),np.float32); p=P-No*.0015; pts[:,0]=p
    t=np.linspace(0,1,K); dn=np.array([0,0,-1.])
    cph=r.random((n,2))*6.28; side=nrm(np.cross(fd,No))
    gv=grav if np.ndim(grav) else np.full(n,grav)
    if uniform is not None: gv=q(uniform)
    for k in range(1,K):
        tm=(t[k]+t[k-1])/2
        d=fd*(1-lf*(.0))+No*lf*(1.25-tm)
        g=(gv*np.clip(tm*1.6,0,1))[:,None]
        d=nrm(nrm(d)*(1-g)+dn*g)
        d=d+side*(np.cos(cph[:,:1]+tm*7)*curl)
        p=p+nrm(d)*(L*(t[k]-t[k-1]))[:,None]; pts[:,k]=p
    # clumping
    nc=max(n//clump_n,1); ci=r.choice(n,nc,replace=False); _,j=cKDTree(P[ci]).query(P); g=ci[j]
    cs=clump*(t**1.3)[None,:,None]*(1+.3*r.normal(0,1,(n,1,1))).clip(.2,1.4)
    tgt=pts[g]*1.; ok=(np.abs(L[g]-L)<.6*L)[:,None,None]
    pts=np.where(ok,pts*(1-cs)+(tgt+(P-P[g])[:,None]*.12)*cs,pts)
    v=(.80+.40*r.random(n))*(1+.16*np.sin(g*12.9898)); c=(c*v[:,None]).clip(0,1)
    return dict(P=pts.astype(np.float32),W=w.astype(np.float32),col=c.astype(np.float32),L=L.astype(np.float32),t=t.astype(np.float32),rnd=r.random((n,3)).astype(np.float32))
def mats(M,bones): return np.stack([M[b][:3] for b in bones]).astype(np.float32)
import numba as nb
@nb.njit(parallel=True,fastmath=True,cache=True)
def _sk(V,W,M,out):
    n,K=V.shape[0],V.shape[1]; B=W.shape[1]
    for i in nb.prange(n):
        A=np.zeros(12,np.float32)
        for b in range(B):
            w=W[i,b]
            if w>1e-5:
                for j in range(12): A[j]+=w*M[b,j]
        for k in range(K):
            x,y,z=V[i,k,0],V[i,k,1],V[i,k,2]
            for r in range(3): out[i,k,r]=A[4*r]*x+A[4*r+1]*y+A[4*r+2]*z+A[4*r+3]
@nb.njit(parallel=True,fastmath=True,cache=True)
def _bd(P,f,t):
    n,K=P.shape[0],P.shape[1]; o=np.empty_like(P)
    for i in nb.prange(n):
        for r in range(3): o[i,0,r]=P[i,0,r]
        for k in range(1,K):
            tm=(t[k]+t[k-1])*.5; a=P[i,k,0]-P[i,k-1,0];b=P[i,k,1]-P[i,k-1,1];c=P[i,k,2]-P[i,k-1,2]; l=np.sqrt(a*a+b*b+c*c)+1e-9
            a=a/l+f[i,0]*tm;b=b/l+f[i,1]*tm;c=c/l+f[i,2]*tm; m=l/np.sqrt(a*a+b*b+c*c+1e-9)
            o[i,k,0]=o[i,k-1,0]+a*m;o[i,k,1]=o[i,k-1,1]+b*m;o[i,k,2]=o[i,k-1,2]+c*m
    return o
def skin(V,W,MM):
    W=np.ascontiguousarray(W/W.sum(1,keepdims=True),np.float32); V=np.ascontiguousarray(V,np.float32); U=V[:,None] if V.ndim==2 else V; o=np.empty_like(U); _sk(U,W,np.ascontiguousarray(MM.reshape(len(MM),12),np.float32),o); return o[:,0] if V.ndim==2 else o
def bend(P,H,force):
    f=np.ascontiguousarray(np.broadcast_to(np.asarray(force,np.float32),(len(P),3)),np.float32); return _bd(P,f,H['t'])
