import numpy as np, numba as nb
@nb.njit(cache=True,fastmath=True)
def _h(x,y,s):
    n=(x*374761393+y*668265263+s*1274126177)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffffff)/16777215.
@nb.njit(parallel=True,cache=True,fastmath=True)
def vnoise(x,y,seed):
    o=np.empty(x.shape[0],np.float64)
    for i in nb.prange(x.shape[0]):
        X=int(np.floor(x[i]));Y=int(np.floor(y[i])); a=x[i]-X;b=y[i]-Y; a=a*a*a*(a*(a*6-15)+10); b=b*b*b*(b*(b*6-15)+10)
        o[i]=(_h(X,Y,seed)*(1-a)+_h(X+1,Y,seed)*a)*(1-b)+(_h(X,Y+1,seed)*(1-a)+_h(X+1,Y+1,seed)*a)*b
    return o
def fbm(x,y,oct=5,seed=0,ridge=False,gain=.5,lac=2.03):
    sh=np.shape(x); x=np.asarray(x,float).ravel();y=np.asarray(y,float).ravel(); s=np.zeros(len(x));a=1.;t=0.;w=1.
    c,sn=np.cos(.6),np.sin(.6)
    for o in range(oct):
        n=vnoise(x,y,seed+o*17)
        if ridge: n=(1-np.abs(2*n-1))**2; s+=a*n*w; w=np.clip(n*1.6,0,1)
        else: s+=a*n
        t+=a;a*=gain; x,y=(x*c-y*sn)*lac+3.1,(x*sn+y*c)*lac+1.7
    return (s/t).reshape(sh)
