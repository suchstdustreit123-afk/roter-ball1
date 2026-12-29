import numpy as np, world
from rig import *
G=world.hpoint
def hh(t,a=1.,s=0): return a*np.array([np.sin(1.1*t+s)+.5*np.sin(2.7*t+1.3+s),.8*np.sin(1.4*t+2+s)+.4*np.sin(3.1*t+s),.7*np.sin(1.7*t+4+s)+.35*np.sin(3.9*t+s)])
def gz(x,y,yaw,b=.35):
    c,s=np.cos(yaw),np.sin(yaw); a=G(x+c*b,y+s*b);d=G(x-c*b,y-s*b); return (a+d)/2,np.arctan2(a-d,2*b)
def run(x0,y0,yaw,v,f,ph,gait,b=.35,wob=0.,**kw):
    def fn(t):
        c,s=np.cos(yaw),np.sin(yaw); lat=wob*np.sin(.9*t+ph*6); x=x0+c*v*t-s*lat;y=y0+s*v*t+c*lat; z,sl=gz(x,y,yaw,b); dy=np.arctan2(wob*.9*np.cos(.9*t+ph*6),max(v,.1))
        k=dict(pos=np.array([x,y,z]),yaw=yaw+dy,phase=ph+f*t,speed=v,freq=f,gait=gait,slope=sl*.8)
        for a,q in kw.items(): k[a]=q(t) if callable(q) else q
        return k
    return fn
def stand(x,y,yaw,**kw):
    def fn(t):
        X,Yy=(x(t) if callable(x) else x),(y(t) if callable(y) else y); yw=yaw(t) if callable(yaw) else yaw; z,sl=gz(X,Yy,yw)
        k=dict(pos=np.array([X,Yy,z]),yaw=yw,phase=.08*np.sin(t*1.3),speed=0,freq=1,gait='walk',feet_static=True,amp=.3,slope=sl)
        for a,q in kw.items(): k[a]=q(t) if callable(q) else q
        return k
    return fn
def circle(cx,cy,r,a0,om,f,ph,gait='trot',**kw):
    def fn(t):
        a=a0+om*t; R=r+.5*np.sin(t*.9+ph*7); x=cx+R*np.cos(a);y=cy+R*np.sin(a); yaw=a+np.sign(om)*np.pi/2; z,sl=gz(x,y,yaw); v=abs(om)*R
        k=dict(pos=np.array([x,y,z]),yaw=yaw,phase=ph+f*t,speed=v,freq=f,gait=gait,slope=sl*.8,turn=np.sign(om)*.18,heady=np.sign(om)*.65)
        for p,q in kw.items(): k[p]=q(t) if callable(q) else q
        return k
    return fn
W=lambda fn,**k: dict(kind='wolf',fn=fn,**k); Mm=lambda fn,**k: dict(kind='mammoth',fn=fn,**k)
A=np.radians
def dirv(az): return np.array([np.cos(A(az)),np.sin(A(az)),0])
S={}
# 1 -------- establishing
c1=np.array([-18.,-32.]); 
def cam1(t):
    p=c1+dirv(158)[:2]*(-.14*t)+dirv(68)[:2]*.12*t; q=np.array([*p,G(*c1)+1.30+.03*t]); tg=np.array([*(c1+dirv(67.5)[:2]*40),G(2,4)+1.55]); return q,tg+hh(t,.03),46,None,2.8
def at(az,d): return c1+dirv(az)[:2]*d
_a,_b,_c=at(81.5,6.6),at(52.5,7.6),at(57.5,10.5); _m=at(74.5,44)
S['s1']=dict(dur=5.0,ts=1.,cam=cam1,ext=(-22,16,-34,12),h=.08,mist=1.25,fill=0,snow=1.,
 act=[Mm(run(_m[0],_m[1],A(-20),1.25,.46,.1,'walk',.9,trsw=lambda t:.6*np.sin(t*.8)),n=130000),
  W(stand(*_a,A(52),headp=lambda t:.04+.03*np.sin(t),heady=lambda t:-.10-.55*sstep(t,1.6,2.6)+.55*sstep(t,3.6,4.5),jaw=.12,earb=-.05,tailp=-6),n=90000,bright=.8,w=1.1),
  W(stand(*_b,A(98),headp=lambda t:-.12-.10*sstep(t,1.5,3.),crouch=lambda t:.03+.08*sstep(t,1.5,3.),heady=.05,jaw=.1,tailp=-3),n=80000,seed=3,bright=1.15,w=1.1),
  W(run(_c[0],_c[1],A(80),.75,.75,.3,'walk',headp=-.18,jaw=.12,crouch=.06),n=50000,seed=5,bright=.65,w=1.25)])
# 2 -------- alpha close-up
hp=dirv(250)
def cam2(t):
    import wolf
    E=[ap(wolf.pose(ground=G,**wolf2(u))[0]['head'],wolf.hd(.13,0,-.012)) for u in np.linspace(max(t-.35,0),t+.35,5)]; e=.75*np.mean(E,0)+.25*_e2(); c=_e2()+dirv(214)*(1.50-.08*t)+np.array([0,0,-.10+.012*t]); return c+hh(t,.003),e+dirv(250)*.07+dirv(124)*-.06+np.array([0,0,-.03])+hh(t,.003,2),62,float(np.linalg.norm(c-e))-.05,4.0
wolf2=stand(0,0,A(250),crouch=lambda t:.03+.04*sstep(t,.4,1.8),headp=lambda t:.17-.10*sstep(t,.3,1.6)+.012*np.sin(5*t),heady=lambda t:.16-.40*sstep(t,.2,1.3),jaw=lambda t:.10+.42*sstep(t,.9,1.5)+.05*np.sin(17*t)*sstep(t,1.,1.5),earb=lambda t:.1+.4*sstep(t,.8,1.6))
def _e2():
    import wolf
    return ap(wolf.pose(ground=G,**wolf2(1.2))[0]['head'],wolf.hd(.13,0,-.012))
S['s2']=dict(dur=2.75,ts=1.,cam=cam2,ext=(-6,6,-6,8),h=.05,mist=1.1,fill=42,snow=.8,breath=[1],nolod=True,
 act=[W(stand(0,0,A(250),crouch=lambda t:.05+.05*sstep(t,.4,1.8),headp=lambda t:-.10-.10*sstep(t,.3,1.6)+.015*np.sin(5*t),heady=lambda t:.18-.14*sstep(t,.2,1.3),jaw=lambda t:.10+.42*sstep(t,.9,1.5)+.06*np.sin(17*t)*sstep(t,1.,1.5),earb=lambda t:.1+.5*sstep(t,.8,1.6)),n=230000,w=.82,bright=.95),
  W(stand(-1.0,2.3,A(245),headp=-.1,jaw=.2,crouch=.05),n=50000,seed=4,bright=.7,w=1.3),W(stand(3.0,2.6,A(235),headp=0,jaw=.35),n=50000,seed=6,bright=1.2,w=1.3)])
# 3 -------- pack towards camera
yw3=242; d3=dirv(yw3); n3=dirv(yw3+90); O3=np.array([20.,30.])
def p3(f,l): return O3+d3[:2]*f+n3[:2]*l
def cam3(t):
    p=p3(6.0+8.*t-.55*t,-1.35+.5*t); g=G(*p); q=np.array([*p,g+.42]); a=p3(8.*t,.05); return q+hh(t*2,.012),np.array([*a,G(*a)+.60])+hh(t*2,.02,3),36,None,2.8
S['s3']=dict(dur=3.75,ts=.5,cam=cam3,ext=(-6,26,-4,36),h=.07,mist=1.1,fill=34,snow=1.,
 act=[W(run(*p3(1.2,.1),A(yw3),8.,2.5,.0,'gallop',wob=.06,jaw=.75,headp=.02),n=85000,w=1.05),W(run(*p3(-.7,1.35),A(yw3),8.,2.45,.35,'gallop',wob=.1,jaw=.6),n=60000,seed=2,bright=.65,w=1.2),W(run(*p3(-.3,-1.55),A(yw3),8.,2.55,.62,'gallop',wob=.1,jaw=.9),n=70000,seed=3,bright=1.3,w=1.15),
  W(run(*p3(-3.0,.35),A(yw3),8.,2.5,.8,'gallop',jaw=.5),n=45000,seed=4,bright=.9,w=1.4),W(run(*p3(-3.4,-2.5),A(yw3),8.,2.5,.2,'gallop',jaw=.5),n=40000,seed=5,bright=.75,w=1.4),W(run(*p3(-4.0,2.7),A(yw3),8.,2.5,.5,'gallop',jaw=.5),n=40000,seed=6,bright=1.1,w=1.4)])
# 4 -------- side tracking
V4=6.6
def cam4(t):
    x=-.6+V4*t+.5*t; p=np.array([x-1.6,-12.2+.5*t,G(0,-12)+1.05]); return p+hh(t*2,.02),np.array([x-.25,0,G(x,0)*.5+1.62])+hh(t*2,.03,1),36,None,2.8
S['s4']=dict(dur=4.75,ts=.85,cam=cam4,ext=(-9,36,-13,6),h=.075,mist=1.,fill=160,snow=1.,
 act=[Mm(run(1.4,0,0,V4,1.32,.2,'run',.9,headp=lambda t:.03*np.sin(t*2),heady=lambda t:-.10*sstep(t,1.2,2.2),ear=.35,jaw=.35,trunk=lambda t:.10+.12*np.sin(t*1.7)),n=190000),
  W(run(-4.6,-1.7,0,V4+.95,2.45,.0,'gallop',wob=.12,jaw=.8,headp=.05),n=60000,w=1.2),W(run(-3.2,-3.3,0,V4+.55,2.35,.4,'gallop',wob=.15,jaw=.6),n=70000,seed=2,bright=.7,w=1.2),W(run(-6.4,.9,0,V4+.8,2.5,.7,'gallop',jaw=.7),n=40000,seed=3,bright=1.25,w=1.3),W(run(-7.4,-2.7,0,V4+1.0,2.5,.25,'gallop',jaw=.6),n=45000,seed=4,bright=1.,w=1.3)])
# 5 -------- thunder past a ground camera
V5=6.8
def cam5(t):
    x=-15.5+V5*t; p=np.array([0,-4.3,G(0,-4.3)+.45]); tx=x+1.4; a=np.array([tx,0,1.72]); 
    k=np.exp(-((x+.3)/4.)**2); return p+hh(t*9,.010+.022*k),a+hh(t*8,.03+.05*k,2),23,None,2.8
S['s5']=dict(dur=3.5,ts=1.,cam=cam5,ext=(-24,16,-6,6),h=.06,mist=1.1,fill=45,snow=1.,
 act=[Mm(run(-15.5,0,0,V5,1.34,.0,'run',.9,headp=lambda t:.05*np.sin(t*2),ear=.4,jaw=.4,trunk=lambda t:.15+.1*np.sin(t*2)),n=230000),
  W(run(-20.6,-1.75,0,V5+.75,2.45,.0,'gallop',wob=.1,jaw=.8),n=80000,w=1.05),W(run(-22.0,1.5,0,V5+.6,2.4,.45,'gallop',jaw=.7),n=50000,seed=3,bright=1.25,w=1.2),W(run(-23.4,-.4,0,V5+.6,2.5,.7,'gallop',jaw=.7),n=50000,seed=2,bright=.7,w=1.2)])
# 6 -------- stand and fight
trk=lambda t: sstep(t,.35,1.0)*(1-sstep(t,2.3,3.1))
swg=lambda t: -.55*sstep(t,2.7,3.3)+1.25*sstep(t,3.4,3.95)-.70*sstep(t,4.5,5.5)
def mam6(t):
    y0=A(236); z,_=gz(0,0,y0,.9); F={}; Yr=Rz(y0)
    import mammoth as m
    st=sstep(t,1.15,1.4)*(1-sstep(t,1.62,1.78))   # stomp
    for s_,yy in(('L',1),('R',-1)):
        for fr in(1,0):
            e=m.J[('ffe' if fr else 'hfe')+s_]; w=Yr@np.array([e[0]+(.16*yy if fr else -.14*yy),e[1]*1.02,0]); l=.55*st if(fr and yy>0) else 0; F[('f' if fr else 'h')+s_]=(w[0],w[1],G(w[0],w[1])-.10+l,40*st if l else 0)
    return dict(pos=np.array([0,0,z]),yaw=y0,phase=.12+.05*np.sin(1.6*t),speed=0,freq=1,gait='walk',amp=.4,feet=F,trunk=trk(t)*1.02-.0+.12*sstep(t,3.,3.6),headp=.30*trk(t)-.22*sstep(t,2.8,3.3)+.36*sstep(t,3.5,4.0)-.14*sstep(t,4.5,5.5),heady=swg(t),turn=swg(t)*.35,headr=-.25*swg(t)*sstep(t,3.,4.),jaw=.15+.85*trk(t),ear=.75*sstep(t,.2,.7),t=t,rear=.045*trk(t),sway=.03*np.sin(2.1*t),dz=-.05*sstep(t,2.8,3.3)+.05*sstep(t,3.6,4.1),trsw=.5*np.sin(1.5*t))
def cam6(t):
    a=A(218+15*sstep(t,-1,7)); r=10.2-.42*t; p=np.array([np.cos(a)*r,np.sin(a)*r]); return np.array([*p,G(*p)+.72+.06*t])+hh(t*1.5,.018),np.array([-.35,-.55,2.05+.35*trk(t)-.05*t])+hh(t*1.5,.02,2),28,None,2.8
def hop(t,t0,d=.5): u=np.clip((t-t0)/d,0,1); return u*u*(3-2*u),4*u*(1-u)
f6=lambda az,r:(r*np.cos(A(az)),r*np.sin(A(az)))
def bx(az,r0,r1,t0,i): return lambda t:(lambda q: f6(az,r0+(r1-r0)*q+.12*np.sin(1.7*t+i)*0)[i])(hop(t,t0)[0])
S['s6']=dict(dur=6.0,ts=.9,cam=cam6,ext=(-10,8,-11,8),h=.055,mist=1.1,fill=70,snow=1.,
 act=[Mm(mam6,n=230000),
  W(stand(bx(214,5.9,6.9,3.45,0),bx(214,5.9,6.9,3.45,1),A(214+180),air=lambda t:.38*hop(t,3.45)[1],stance=lambda t:.05+.12*hop(t,3.45)[1],crouch=lambda t:.10+.05*np.sin(3*t)*.4,headp=lambda t:-.05+.05*np.sin(2.3*t),jaw=lambda t:.55+.4*np.sin(6*t)*np.sin(1.3*t),lunge=lambda t:.10*np.sin(1.9*t),earb=.7,tailp=-15),n=80000,w=1.05),
  W(circle(0,0,5.6,A(262),.42,1.75,.1,jaw=.6,earb=.4),n=70000,seed=2,bright=.65,w=1.15),
  W(circle(0,0,6.4,A(150),-.36,1.75,.5,jaw=.5,earb=.4),n=60000,seed=3,bright=1.3,w=1.2),
  W(stand(*f6(296,5.4),A(296+180),crouch=.12,headp=-.02,jaw=lambda t:.5+.4*np.sin(5*t+1),lunge=lambda t:.12*np.sin(2.3*t+1),earb=.6),n=50000,seed=4,bright=.95,w=1.25),
  W(circle(0,0,7.2,A(20),.33,1.7,.8,jaw=.5),n=35000,seed=5,bright=.8,w=1.4)])
# 7 -------- final crane towards the sun
def mam7(t):
    k=dict(mam6(t*.0+.95)); y0=A(150); z,_=gz(0,0,y0,.9); import mammoth as m; F={}; Yr=Rz(y0)
    for s_,yy in(('L',1),('R',-1)):
        for fr in(1,0): e=m.J[('ffe' if fr else 'hfe')+s_]; w=Yr@np.array([e[0]+(.16*yy if fr else -.14*yy),e[1]*1.02,0]); F[('f' if fr else 'h')+s_]=(w[0],w[1],G(w[0],w[1])-.1)
    tr=sstep(t,.8,1.7)*(1-.55*sstep(t,3.6,4.8)); k.update(pos=np.array([0,0,z]),yaw=y0,feet=F,t=t,trunk=tr,headp=.30*tr-.02,heady=.35*np.sin(.9*t-.6),turn=.12*np.sin(.9*t-.6),jaw=.2+.7*tr,rear=.05*tr,sway=.03*np.sin(1.7*t),dz=0,headr=0); return k
def cam7(t):
    u=sstep(t,-1.5,6.2); r=10.5+9*u; p=dirv(238)[:2]*r+dirv(148)[:2]*(-1.5+1.2*u); return np.array([*p,1.1+G(0,0)+3.7*u**1.4]),np.array([0,0,2.0+1.9*u])+dirv(62)*3,34,None,2.8
S['s7']=dict(dur=5.25,ts=1.,cam=cam7,ext=(-13,9,-17,9),h=.075,mist=1.25,fill=0,snow=1.25,
 act=[Mm(mam7,n=170000)]+[W(circle(0,0,5.2+.5*(i%3),A(200+i*61),.40,1.75,.17*i,jaw=.5),n=45000,seed=i,bright=[1,.65,1.3,.9,1.1,.75][i],w=1.3) for i in range(6)])
ORDER=['s1','s2','s3','s4','s5','s6','s7']; FPS=24
