import numpy as np
def Rx(a): c,s=np.cos(a),np.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=np.cos(a),np.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=np.cos(a),np.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
D=np.pi/180
def aff(R,jw,jr): M=np.eye(4); M[:3,:3]=R; M[:3,3]=jw-R@jr; return M
def ap(M,p): return M[:3,:3]@p+M[:3,3]
def ik(A,P,F,a,b,c):
    """two-bone IK in parent's sagittal plane; returns world rots R1,R2 rel. to rest"""
    d=P.T@(F-A); dy0=c[1]-a[1]
    r=np.hypot(d[1],d[2]); h=np.sqrt(max(r*r-dy0*dy0,1e-6))
    phi=np.arctan2(d[2],d[1])-np.arctan2(-h,dy0)
    v1=(b-a)[[0,2]]; v2=(c-b)[[0,2]]; l1=np.hypot(*v1); l2=np.hypot(*v2)
    Dm=np.hypot(d[0],h); dc=np.clip(Dm,abs(l1-l2)*1.02+1e-4,(l1+l2)*.997)
    al=np.arctan2(-h,d[0]); cs=np.clip((l1*l1+dc*dc-l2*l2)/(2*l1*dc),-1,1); be=np.arccos(cs)
    sg=np.sign(v1[0]*v2[1]-v1[1]*v2[0])   # rest bend
    a1=al-sg*be
    k=np.array([np.cos(a1),np.sin(a1)])*l1; e=np.array([np.cos(al),np.sin(al)])*dc-k; a2=np.arctan2(e[1],e[0])
    B=P@Rx(phi)
    return B@Ry(np.arctan2(v1[1],v1[0])-a1), B@Ry(np.arctan2(v2[1],v2[0])-a2)
def sstep(x,a=0.,b=1.): x=np.clip((x-a)/(b-a),0,1); return x*x*(3-2*x)
def legcycle(ph,duty,L,lift,slope=.55):
    """returns fx (rel. to centre), z lift, stance s or None, swing u"""
    ph=ph%1.
    if ph<duty:
        s=ph/duty; return L*(.5-s),0.,s,None
    u=(ph-duty)/(1-duty); m=-L/duty*(1-duty)*slope
    h00=2*u**3-3*u**2+1;h10=u**3-2*u**2+u;h01=-2*u**3+3*u**2;h11=u**3-u**2
    fx=h00*(-L/2)+h10*m+h01*(L/2)+h11*m
    return fx,lift*np.sin(np.pi*u**.85)**1.0,None,u
def interp(x,xs,ys):
    return np.interp(x,xs,ys)
