import numpy as np, sdf
from rig import *
J={k:np.array(v,float) for k,v in dict(hips=(-.75,0,2.0),sp1=(-.25,0,2.05),sp2=(.25,0,2.15),neck=(1.0,0,2.40),head=(1.42,0,2.50),jaw=(1.58,0,2.10),tail1=(-1.56,0,2.15),tail2=(-1.72,0,1.75),tail3=(-1.75,0,1.35),
 tr1=(1.98,0,2.12),tr2=(2.16,0,1.76),tr3=(2.25,0,1.44),tr4=(2.29,0,1.14),tr5=(2.30,0,.86),tr6=(2.31,0,.60),tr7=(2.35,0,.38),tr8=(2.44,0,.22)).items()}
TR=['tr%d'%i for i in range(1,8)]
for s,y in(('L',1),('R',-1)):
    J['ear'+s]=np.array([1.42,y*.36,2.72])
    J['hum'+s]=np.array([.74,y*.40,1.95]);J['rad'+s]=np.array([.60,y*.42,1.22]);J['ff'+s]=np.array([.72,y*.42,.48]);J['ffe'+s]=np.array([.74,y*.42,.0])
    J['fem'+s]=np.array([-1.05,y*.36,1.80]);J['tib'+s]=np.array([-.90,y*.40,1.10]);J['hf'+s]=np.array([-1.12,y*.40,.46]);J['hfe'+s]=np.array([-1.08,y*.40,.0])
BONES=['hips','sp1','sp2','neck','head','jaw','earL','earR','tail1','tail2']+TR
for s in 'LR': BONES+=['hum'+s,'rad'+s,'ff'+s,'fem'+s,'tib'+s,'hf'+s]
TRR=[.215,.172,.145,.122,.102,.086,.074,.062]
EYES=[np.array([1.86,y*.268,2.53]) for y in(1,-1)]; EYER=.040
def prims():
    P=[];C=[]
    def cone(bone,a,b,r1,r2,k=.15,**kw): P.append(dict(kind='cone',bone=bone,a=a,b=b,r1=r1,r2=r2,k=k,**kw))
    def ell(bone,c,r,k=.15,R=np.eye(3),**kw): P.append(dict(kind='ell',bone=bone,c=c,r=r,R=R,k=k,**kw))
    ell('sp2',(.50,0,2.0),(.85,.62,.80),.2); ell('sp2',(.42,0,2.62),(.78,.38,.46),.30); ell('sp1',(-.30,0,1.86),(.95,.67,.74),.25); ell('hips',(-1.0,0,1.88),(.62,.56,.70),.25)
    cone('neck',(.90,0,2.32),(1.45,0,2.50),.56,.44,.2)
    ell('head',(1.60,0,2.72),(.40,.35,.50),.12); ell('head',(1.54,0,3.12),(.27,.23,.27),.14); ell('head',(1.80,0,2.38),(.27,.275,.40),.10)
    for i in range(7): cone(TR[i],J['tr%d'%(i+1)],J['tr%d'%(i+2)],TRR[i],TRR[i+1],.05)
    cone('jaw',(1.55,0,2.08),(1.88,0,1.80),.17,.075,.08)
    for i in(1,2): cone(f'tail{i}',J[f'tail{i}'],J[f'tail{i+1}'],[.09,.06][i-1],[.06,.03][i-1],.06)
    for s,y in(('L',1),('R',-1)):
        cone('head',(1.74,y*.19,2.36),(1.93,y*.25,1.93),.165,.128,.07); ell('head',(1.82,y*.215,2.62),(.13,.085,.07),.06)
        ell('ear'+s,(1.33,y*.43,2.56),(.15,.040,.23),.05,Rz(y*-22*D)@Ry(12*D),s=.03)
        ell('hum'+s,(.66,y*.36,1.70),(.36,.24,.52),.15); cone('hum'+s,J['hum'+s],J['rad'+s],.30,.225); cone('rad'+s,J['rad'+s],J['ff'+s],.215,.17,.10); cone('ff'+s,J['ff'+s],J['ffe'+s]+[0,0,.15],.172,.20,.06); ell('ff'+s,(.76,y*.42,.10),(.245,.225,.115),.05)
        ell('fem'+s,(-1.02,y*.33,1.60),(.40,.24,.50),.15); cone('fem'+s,J['fem'+s],J['tib'+s],.34,.225); cone('tib'+s,J['tib'+s],J['hf'+s],.215,.158,.10); cone('hf'+s,J['hf'+s],J['hfe'+s]+[0,0,.15],.16,.182,.06); ell('hf'+s,(-1.06,y*.40,.10),(.225,.205,.115),.05)
        C.append(dict(kind='ell',c=EYES[0 if y>0 else 1]+[0,y*.03,0],r=(.034,.05,.022),R=Rx(0)@Ry(12*D),k=.012))
    C.append(dict(kind='ell',c=(1.93,0,1.90),r=(.16,.075,.05),R=Ry(35*D),k=.03))
    return P,C
def mesh(h=.021): P,C=prims(); return sdf.build(P,C,(-1.95,-.82,-.03),(2.6,.82,3.5),h,BONES,.075,8)
def color(V,W):
    n=len(V);B={b:W[:,i] for i,b in enumerate(BONES)}; x,y,z=V.T
    g=lambda c:np.array(c,float); mix=lambda c,m,t: c*(1-m[:,None])+np.asarray(t)*m[:,None]; mm=lambda L,m,v: L*(1-m)+v*m
    brown=g((.105,.048,.021)); dark=g((.030,.015,.009)); ginger=g((.21,.095,.038)); skin=g((.055,.040,.034))
    col=np.tile(brown,(n,1)); col=mix(col,sstep(z,2.4,3.1)*.55,ginger); col=mix(col,(1-sstep(z,1.0,1.9))*.6,dark)
    tr=sum(B[t] for t in TR); head=B['head']+B['jaw']; legs=sum(B[k+s] for k in('rad','ff','tib','hf') for s in 'LR')
    col=mix(col,np.clip(tr,0,1)*.5,dark); ey=np.min([np.linalg.norm(V-e,axis=1) for e in EYES],0); col=mix(col,1-sstep(ey,.05,.12),skin*.6)
    tip=sstep(-z,-.42,-.30)*B['tr7']; col=mix(col,tip,skin)
    L=np.full(n,.30); L=mm(L,sstep(np.abs(y),.35,.55)*(1-sstep(z,2.0,2.5)),.62); L=mm(L,1-sstep(z,1.25,1.75),.75)
    L=mm(L,sstep(z,2.6,2.95)*(x<1.2),.36)
    L=mm(L,B['neck'],.48); L=mm(L,np.clip(head,0,1),.12); L=mm(L,np.clip(head,0,1)*sstep(z,2.9,3.2),.34); L=mm(L,B['jaw'],.42)
    L=mm(L,np.clip(tr,0,1),.085); up=sum(B[k+s] for k in('hum','fem') for s in 'LR'); L=mm(L,np.clip(up,0,1),.55); L=mm(L,np.clip(legs,0,1),.26); L=mm(L,sum(B[k] for k in('ffL','ffR','hfL','hfR')),.15)
    L=mm(L,B['earL']+B['earR'],.15); L=mm(L,B['tail1']+B['tail2'],.40)
    L=L*sstep(ey,.055,.17)*(1-tip)*(z>.05)
    return np.clip(col,0,1).astype(np.float32),L.astype(np.float32)
FLOW=dict(hips=(-.6,0,-1),sp1=(-.45,0,-1),sp2=(-.4,0,-1),neck=(-.35,0,-1),head=(-.35,0,-1),jaw=(-.1,0,-1),earL=(-.5,.1,-1),earR=(-.5,-.1,-1),tail1=(-.2,0,-1),tail2=(0,0,-1))
FLOW.update({t:(.1,0,-1) for t in TR})
for s in 'LR': FLOW.update({k+s:(-.12,0,-1) for k in('hum','rad','ff','fem','tib','hf')})
def hair(d,col,n,seed,width):
    import fur
    V,W,L=d['V'],d['W'],d['L']; B={b:W[:,i] for i,b in enumerate(BONES)}; fl=np.array([FLOW[b] for b in BONES],float)
    tr=sum(B[t] for t in TR); head=B['head']+B['jaw']; dens=1+tr*2.2+head*2.2
    h=fur.make(V,d['F'],d['N'],W,col,L,fl,n,seed,K=8,lift=.36,clump=.72,clump_n=34,dens=dens,uniform=np.clip((L-.08)*2.0,0,.55).astype(np.float32),curl=.10,lenvar=.28)
    r0=(.0011+.0042*np.clip(h['L'],0,.6))*width; h['rad']=r0[:,None]*np.array([.9,1,1,.95,.85,.7,.45,.08]); h['flop']=np.clip(h['L']/.4,.1,1.5)
    rr=h['rnd']; c=h['col']; c=np.where((rr[:,0]<.22)[:,None],c*.3,c); c=np.where((rr[:,1]<.18)[:,None],np.clip(c*1.7+[.03,.014,.005],0,.6),c); h['col']=c.astype(np.float32); return [h]
def tusk(y,n=90,m=20):
    K=np.array([(1.80,.215,2.20),(1.96,.262,1.86),(2.16,.35,1.50),(2.48,.50,1.16),(2.92,.63,.98),(3.36,.60,1.12),(3.62,.42,1.50),(3.62,.22,1.86)]); K[:,1]*=y
    from scipy.interpolate import CubicSpline
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(K,axis=0),axis=1))]; c=CubicSpline(s,K); t=np.linspace(0,s[-1],n); P=c(t); T=c(t,1); T/=np.linalg.norm(T,axis=1,keepdims=True)
    u=np.cross(T[0],[0,1,0]);u/=np.linalg.norm(u); V=[];q=t/s[-1]; r=.098*(1-q**2.6*.86)*(1-np.clip((q-.965)/.035,0,1)**2*.95); a=np.arange(m)/m*2*np.pi; rg=np.random.default_rng(3).normal(0,1,n)
    for i in range(n):
        u=u-T[i]*(u@T[i]);u/=np.linalg.norm(u);v=np.cross(T[i],u); rr=r[i]*(1+.006*rg[i]); V.append(P[i]+rr*(np.cos(a)[:,None]*u+np.sin(a)[:,None]*v))
    V=np.concatenate(V); F=np.array([[i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(n-1) for j in range(m)])
    iv=np.array([.66,.55,.38]); st=np.array([.20,.12,.06]); w=np.repeat(np.clip(1-(q-.1)*3.2,0,1)*.75,m)[:,None]; band=(np.repeat(np.random.default_rng(1).random(n),m)*.18+.86)[:,None]; stre=(1-.22*(np.tile(np.random.default_rng(2).random(m),n))[:,None])
    return V,F,(iv*(1-w)+st*w)*band*stre
def extras(bones):
    import actors
    bi={b:i for i,b in enumerate(bones)}; out=[]
    def rig(n,b): W=np.zeros((n,len(bones)),np.float32);W[:,bi[b]]=1; return W
    sv,sf=actors.ico(2)
    for y in(1,-1): V,F,c=tusk(y); out.append((V,F,rig(len(V),'head'),c,'ivory'))
    for e in EYES:
        y=np.sign(e[1]); c=sv@np.array([.35,y*.93,-.05]); col=np.where((c>.9)[:,None],[.003,.003,.003],np.where((c>.66)[:,None],[.16,.06,.018],[.12,.09,.07])); out.append((sv*EYER+e-[0,y*.012,0],sf,rig(len(sv),'head'),col,'eyeW'))
    for s,y in(('L',1),('R',-1)):
        for b,cx,r in(('ff'+s,.76,.225),('hf'+s,-1.06,.205)):
            for a in(-52,-18,18,52): V=sv*[.030,.062,.075]@Rz(a*D).T+[cx+np.cos(a*D)*r,y*(.42 if b[0:2]=='ff' else .40)+np.sin(a*D)*r*.92,.075]; out.append((V,sf,rig(len(V),b),np.tile([.16,.12,.09],(len(V),1)),'ivory'))
    return out
GAITS=dict(walk=dict(ph=dict(hL=0.,fL=.22,hR=.5,fR=.72),duty=.62,lift=.22),run=dict(ph=dict(hL=0.,fL=.20,hR=.5,fR=.70),duty=.44,lift=.42))
def pose(pos,yaw,phase,speed,freq,gait='run',ground=None,jaw=.15,headp=0.,heady=0.,headr=0.,turn=0.,trunk=0.,trsw=0.,amp=1.,sink=.10,ear=0.,slope=0.,feet=None,t=0.,rear=0.,sway=0.,dz=0.):
    """trunk 0 hang ... 1 raised trumpeting ; feet: optional dict of world foot positions (static stance)"""
    g=GAITS[gait]; tp=2*np.pi; ph=phase
    if ground is None: ground=lambda x,y:0.
    run=gait=='run'; M={};Y=Rz(yaw)
    bob=(.075 if run else .03)*np.cos(2*tp*(ph-.12))*amp-(.09 if run else .05)+dz
    rol=(3.2 if run else 2.)*np.sin(tp*(ph-.05))*D*amp; pit=(2.4 if run else 1.0)*np.sin(2*tp*(ph-.05))*D*amp
    base=Y@Ry(pit-slope-rear)@Rx(rol+sway); org=np.asarray(pos,float)+[0,0,bob]
    def setb(b,par,R): M[b]=aff(R,ap(M[par],J[b]),J[b])
    piv=np.array([-.9,0,1.6]) if rear else J['sp1']
    c=org+Y@piv; M['sp1']=aff(base,c+base@(J['sp1']-piv),J['sp1']); ys=3*np.sin(tp*(ph-.1))*D*amp
    setb('sp2','sp1',base@Rz(turn*.4+ys)@Ry(-pit*.5)); M['hips']=aff(base@Rz(-turn*.4-ys),ap(M['sp1'],J['sp1']),J['sp1'])
    R2=M['sp2'][:3,:3]; hb=(4.5 if run else 2.5)*np.sin(2*tp*(ph-.22))*D*amp
    setb('neck','sp2',R2@Rz(turn*.3+heady*.45)@Ry(-headp*.45+hb*.5-rear*.0)@Rx(headr*.3)); setb('head','neck',Y@Rz(turn*.6+heady)@Ry(-headp+hb-rear*.4)@Rx(headr+rol*.4))
    RH=M['head'][:3,:3]; setb('jaw','head',RH@Ry(28*D*jaw))
    for s,y in(('L',1),('R',-1)): e=(ear+.22*np.sin(tp*2*(ph)-.8)*amp+.05*np.sin(1.7*t+y)); setb('ear'+s,'head',RH@Rz(-y*(.05+max(e,-.05)*.9)))
    # trunk
    hang=Rz(yaw+turn*.6+heady*.9)   # hanging trunk is vertical
    A0=np.array([8,2,-2,-5,-8,-12,-18.]); A1=np.array([-34,-72,-104,-124,-128,-114,-92.])
    a=A0*(1-trunk)+A1*trunk
    for i in range(7):
        lag=ph*2-.09*i; sw=(3.+2.2*i)*np.sin(tp*lag)*amp*(1-.6*trunk)*(1.2 if run else .7)+(2+1.2*i)*np.sin(1.3*t-.5*i)*(1-.5*trunk)
        lat=((2+1.6*i)*np.sin(tp*(ph-.10*i))*amp+trsw*(i+1)*4+(1.5+i)*np.sin(.9*t-.6*i+1))
        w=min(i/3,1.)*(1-trunk*.8) ; a_=a[i]*D+sw*D; Rr=hang@Rx(lat*D)@Ry(a_+(-headp+hb)*(1-w)*.8)
        setb(TR[i],'head' if i==0 else TR[i-1],Rr)
    Rt=M['hips'][:3,:3]
    for i in(1,2): Rt=Rt@Ry((6*np.sin(2*tp*(ph-.1*i))+(14 if run else 0))*D)@Rz(0)@Rx((10*np.sin(tp*ph-.6*i)+6*np.sin(1.1*t))*D); setb(f'tail{i}','hips' if i==1 else 'tail1',Rt)
    L=speed/freq*g['duty'] if freq>0 else 0; info={}
    for s,y in(('L',1),('R',-1)):
        for fr in(1,0):
            k=('f' if fr else 'h')+s; p=(phase-g['ph'][k])%1.; n=('hum','rad','ff') if fr else ('fem','tib','hf'); e=J[('ffe' if fr else 'hfe')+s]
            if feet is not None and k in feet:
                f=feet[k]; w=np.array(f[:3],float); a=f[3] if len(f)>3 else 0.; ss=.5; 
            else:
                fx,lz,ss,u=legcycle(p,g['duty'],L,g['lift']*amp*(1 if fr else .8),.45); w=np.asarray(pos)+Y@np.array([e[0]+fx,y*.36,0]); gz=ground(w[0],w[1]); w[2]=gz-sink+lz
                if ss is not None: a=interp(ss,[0,.55,1],[-6,0,26])
                else: a=interp(u,[0,.3,.7,1],[26,52 if fr else 38,8,-6])
            Rf=Y@Ry(a*D); pr=(M['sp2'] if fr else M['hips'])[:3,:3]; A=ap(M['sp2' if fr else 'hips'],J[n[0]+s]); jm=J[n[2]+s]
            tgt=w+Rf@(jm-e)
            Ra,Rb=ik(A,pr,tgt,J[n[0]+s],J[n[1]+s],jm); M[n[0]+s]=aff(Ra,A,J[n[0]+s]); setb(n[1]+s,n[0]+s,Rb); setb(n[2]+s,n[1]+s,Rf); info[k]=(w,ss,p)
    return M,info
