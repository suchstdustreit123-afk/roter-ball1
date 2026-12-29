"""Rentier und Hoehlenbaer: gleiche Knochen wie wolf.py, andere Proportionen"""
import numpy as np, sdf
from rig import *
import wolf
BONES=wolf.BONES
def joints(d,legs):
    J={k:np.array(v,float) for k,v in d.items()}
    for s,y in(('L',1),('R',-1)):
        for k,(x,yy,z) in legs.items(): J[k+s]=np.array([x,y*yy,z])
    return J
class Animal:
    def __init__(s,J,hp,hs): s.J=J;s.HR=Ry(-hp*D);s.H0=J['head'];s.HS=hs;s.BONES=BONES
    def hd(s,x,y,z): return s.H0+s.HR@np.array([x,y,z],float)*s.HS
    def mk(s):
        P=[];C=[]
        def cone(b,a,c,r1,r2,k=.05,**kw): P.append(dict(kind='cone',bone=b,a=a,b=c,r1=r1,r2=r2,k=k,**kw))
        def ell(b,c,r,k=.05,R=np.eye(3),**kw): P.append(dict(kind='ell',bone=b,c=c,r=r,R=R,k=k,**kw))
        return P,C,cone,ell
def rentier():
    A=Animal(joints(dict(hips=(-.44,0,1.01),sp1=(-.18,0,1.03),sp2=(.12,0,1.03),neck=(.42,0,1.05),head=(.80,0,1.33),jaw=(.86,0,1.27),tail1=(-.68,0,1.03),tail2=(-.72,0,.98),tail3=(-.74,0,.93),tail4=(-.75,0,.89),tail5=(-.76,0,.85)),
      dict(scap=(.26,.055,1.14),hum=(.40,.10,.86),rad=(.26,.105,.68),mc=(.29,.09,.36),ftoe=(.31,.09,.075),fend=(.39,.09,.03),fem=(-.50,.08,.95),tib=(-.32,.115,.69),mt=(-.60,.095,.45),htoe=(-.54,.095,.075),hend=(-.46,.095,.03))),-34,1.)
    J,hd=A.J,A.hd
    for s,y in(('L',1),('R',-1)): J['ear'+s]=hd(-.005,y*.06,.05)
    A.EYES=[hd(.10,y*.064,.012) for y in(1,-1)];A.EYER=.018
    P,C,cone,ell=A.mk(); HR=A.HR
    ell('sp2',(.20,0,.93),(.30,.155,.215),.06);ell('sp1',(-.12,0,.94),(.34,.165,.19),.07);ell('hips',(-.46,0,.98),(.23,.145,.175),.07);cone('sp2',(-.1,0,1.06),(.30,0,1.10),.06,.07,.07)
    cone('neck',(.36,0,.99),(.76,0,1.27),.145,.088,.08); ell('neck',(.50,0,1.00),(.13,.075,.15),.07)
    for i in range(1,5): cone(f'tail{i}',J[f'tail{i}'],J[f'tail{i+1}'],.032-.004*i,.028-.004*i,.03)
    for s,y in(('L',1),('R',-1)):
        ell('scap'+s,(.31,y*.085,.96),(.11,.06,.17),.06,Ry(-30*D));cone('hum'+s,J['hum'+s],J['rad'+s],.085,.055,.05);cone('rad'+s,J['rad'+s],J['mc'+s],.050,.030,.03);cone('mc'+s,J['mc'+s],J['ftoe'+s],.030,.025,.02)
        cone('ftoe'+s,J['ftoe'+s],(.365,y*.09,.035),.030,.036,.02);ell('ftoe'+s,(.36,y*.072,.028),(.052,.017,.03),.008);ell('ftoe'+s,(.36,y*.108,.028),(.052,.017,.03),.008)
        ell('fem'+s,(-.44,y*.085,.86),(.14,.065,.20),.06,Ry(-32*D));cone('fem'+s,J['fem'+s],J['tib'+s],.09,.060,.05);cone('tib'+s,J['tib'+s],J['mt'+s],.058,.030,.035);cone('mt'+s,J['mt'+s],J['htoe'+s],.032,.025,.02)
        cone('htoe'+s,J['htoe'+s],(-.485,y*.095,.035),.030,.035,.02);ell('htoe'+s,(-.49,y*.077,.028),(.052,.017,.03),.008);ell('htoe'+s,(-.49,y*.113,.028),(.052,.017,.03),.008)
    hk=dict(s=.014); ell('head',hd(.03,0,.0),(.10,.075,.080),.05,HR,**hk);cone('head',hd(.08,0,-.005),hd(.30,0,-.03),.068,.043,.04,**hk);ell('head',hd(.315,0,-.03),(.045,.044,.040),.03,HR,**hk)
    cone('jaw',hd(.06,0,-.06),hd(.29,0,-.068),.040,.024,.02,**hk)
    for s,y in(('L',1),('R',-1)):
        cone('ear'+s,hd(-.01,y*.06,.045),hd(-.05,y*.165,.075),.026,.010,.015,**hk);C.append(dict(kind='ell',c=hd(-.02,y*.12,.063),r=(.012,.045,.015),R=HR@Rx(y*15*D),k=.008))
        P.append(dict(kind='ell',bone='head',c=A.EYES[0 if y>0 else 1],r=np.full(3,.021),R=np.eye(3),k=.012,s=.012));C.append(dict(kind='ell',c=A.EYES[0 if y>0 else 1]+HR@np.array([.003,y*.016,0]),r=(.017,.014,.0095),R=HR,k=.004))
        C.append(dict(kind='ell',c=hd(.345,y*.022,-.02),r=(.014,.007,.009),R=HR,k=.005))
    def mesh(h=.011): return sdf.build(P,C,(-.95,-.28,-.02),(1.25,.28,1.62),h,BONES,.022,5)
    def color(V,W):
        n=len(V);B={b:W[:,i] for i,b in enumerate(BONES)};x,y,z=V.T;hl=(V-A.H0)@HR;hx,hy,hz=hl.T;g=lambda c:np.array(c,float);mix=lambda c,m,t:c*(1-m[:,None])+np.asarray(t)*m[:,None];mm=lambda L,m,v:L*(1-m)+v*m
        brown=g((.17,.115,.075));dark=g((.060,.042,.032));cream=g((.60,.53,.44));white=g((.74,.70,.63))
        head=np.clip(B['head']+B['jaw'],0,1);legs=np.clip(sum(B[k+s] for k in('rad','mc','ftoe','tib','mt','htoe') for s in'LR'),0,1);tl=sum(B[f'tail{i}'] for i in(1,2,3,4))
        c=np.tile(brown,(n,1));c=mix(c,sstep(z,.98,1.12)*.5,dark);c=mix(c,(1-sstep(z,.76,.86))*(1-legs)*.8,cream);c=mix(c,legs*.75,dark);c=mix(c,sstep(-x,.60,.68)*(z>.8),white);c=mix(c,np.clip(tl*1.3,0,1),white)
        c=mix(c,B['neck']*.95,cream);c=mix(c,B['neck']*(1-sstep(z,.86,1.02))*.8,white);c=mix(c,head,brown*.75);c=mix(c,head*sstep(hx,.26,.31),cream);c=mix(c,(B['ftoeL']+B['ftoeR']+B['htoeL']+B['htoeR']),g((.02,.018,.016)))
        ey=np.min([np.linalg.norm(V-e,axis=1) for e in A.EYES],0);c=mix(c,1-sstep(ey,.022,.032),dark*.3)
        L=np.full(n,.035);L=mm(L,B['neck']*sstep(.95-z+1.2*(x-.4),-.1,.12),.13);L=mm(L,legs,.013);L=mm(L,tl,.05);L=mm(L,head,.011);L=mm(L,B['earL']+B['earR'],.013);L=L*sstep(ey,.021,.03)*(1-np.clip(sum(B[k+s] for k in('ftoe','htoe') for s in'LR'),0,1)*.9)
        return np.clip(c,0,1),L
    def extras():
        out=[]
        for y in(1,-1):
            beam=np.array([hd(.0,y*.045,.06),hd(-.09,y*.13,.20),hd(-.20,y*.24,.40),hd(-.18,y*.33,.62),hd(-.02,y*.36,.80),hd(.10,y*.33,.90)])
            def pt(t): i=min(int(t*5),4);f=t*5-i;return beam[i]*(1-f)+beam[i+1]*f
            out.append((beam,.017,.008))
            out.append((np.array([hd(.01,y*.05,.08),hd(.12,y*.055,.17),hd(.20,y*.05,.27)]),.012,.006))
            out.append((np.array([hd(.20,y*.05,.27),hd(.25,y*.05,.35)]),.008,.004));out.append((np.array([hd(.15,y*.05,.20),hd(.24,y*.045,.25)]),.008,.004))
            out.append((np.array([pt(.25),pt(.25)+HR@[.12,y*.02,.10],pt(.25)+HR@[.18,y*.0,.20]]),.011,.005))
            for q,d_ in((.62,(-.10,y*.03,.10)),(.80,(-.09,y*.05,.14)),(.90,(-.04,y*.06,.16)),(1.,(.09,-y*.02,.10))): out.append((np.array([pt(q),pt(q)+HR@np.array(d_)]),.010,.004))
        return out
    A.mesh,A.color,A.antlers=mesh,color,extras
    A.FLOW=dict(wolf.FLOW,neck=(-.45,0,-1),head=(-1,0,-.1),jaw=(-1,0,-.1),earL=(-.4,1,.3),earR=(-.4,-1,.3))
    for i in range(1,5): A.FLOW[f'tail{i}']=(-.3,0,-1)
    return A
def baer():
    A=Animal(joints(dict(hips=(-.62,0,1.02),sp1=(-.25,0,1.08),sp2=(.18,0,1.12),neck=(.60,0,1.14),head=(.93,0,1.20),jaw=(1.02,0,1.10),tail1=(-.98,0,1.05),tail2=(-1.02,0,1.0),tail3=(-1.04,0,.96),tail4=(-1.05,0,.92),tail5=(-1.06,0,.88)),
      dict(scap=(.36,.10,1.28),hum=(.56,.20,.92),rad=(.38,.215,.62),mc=(.44,.20,.20),ftoe=(.47,.20,.07),fend=(.62,.20,.04),fem=(-.66,.17,.92),tib=(-.46,.21,.55),mt=(-.72,.19,.20),htoe=(-.66,.19,.07),hend=(-.50,.19,.04))),-14,1.75)
    J,hd=A.J,A.hd;HR=A.HR
    for s,y in(('L',1),('R',-1)): J['ear'+s]=hd(.0,y*.055,.05)
    A.EYES=[hd(.112,y*.040,.018) for y in(1,-1)];A.EYER=.019
    P,C,cone,ell=A.mk()
    ell('sp2',(.30,0,.98),(.46,.30,.36),.12);ell('sp2',(.30,0,1.24),(.30,.17,.20),.14);ell('sp1',(-.22,0,.92),(.50,.31,.34),.12);ell('hips',(-.64,0,.94),(.36,.27,.32),.12)
    cone('neck',(.50,0,1.08),(.92,0,1.17),.27,.185,.12)
    for i in range(1,5): cone(f'tail{i}',J[f'tail{i}'],J[f'tail{i+1}'],.05,.045,.05)
    for s,y in(('L',1),('R',-1)):
        ell('scap'+s,(.42,y*.18,1.02),(.17,.11,.27),.10,Ry(-28*D));cone('hum'+s,J['hum'+s],J['rad'+s],.165,.125,.08);cone('rad'+s,J['rad'+s],J['mc'+s],.120,.085,.06);cone('mc'+s,J['mc'+s],J['ftoe'+s],.088,.085,.04);ell('ftoe'+s,(.52,y*.20,.06),(.135,.095,.062),.04)
        ell('fem'+s,(-.58,y*.17,.78),(.22,.13,.30),.10,Ry(-30*D));cone('fem'+s,J['fem'+s],J['tib'+s],.185,.125,.08);cone('tib'+s,J['tib'+s],J['mt'+s],.120,.080,.06);cone('mt'+s,J['mt'+s],J['htoe'+s],.080,.080,.04);ell('htoe'+s,(-.61,y*.19,.055),(.150,.085,.058),.04)
    hk=dict(s=.022);S=1.75;E=lambda b,c,r,k,**kw:ell(b,hd(*c),np.array(r)*S,k,HR,**hk);Cn=lambda b,a,c,r1,r2,k:cone(b,hd(*a),hd(*c),r1*S,r2*S,k,**hk)
    E('head',(.045,0,.005),(.100,.080,.072),.05);E('head',(.10,0,.025),(.05,.055,.040),.03);Cn('head',(.13,0,-.005),(.215,0,-.018),.040,.031,.03);E('head',(.248,0,-.004),(.018,.024,.018),.012)
    for y in(1,-1): E('head',(.07,y*.05,-.02),(.065,.036,.045),.03);Cn('head',(.12,y*.022,-.030),(.21,y*.016,-.034),.028,.022,.02)
    a=20*D;Cn('jaw',(.06,0,-.055),(.06+.14*np.cos(a),0,-.055-.14*np.sin(a)),.034,.019,.014)
    for s,y in(('L',1),('R',-1)):
        E('ear'+s,(.0,y*.066,.072),(.014,.030,.034),.02);C.append(dict(kind='ell',c=hd(.016,y*.066,.076),r=np.array([.012,.020,.024])*S,R=HR,k=.01))
        e=A.EYES[0 if y>0 else 1];P.append(dict(kind='ell',bone='head',c=e,r=np.full(3,.023),R=np.eye(3),k=.015,s=.015));C.append(dict(kind='ell',c=e+HR@np.array([.010,y*.012,0]),r=(.018,.016,.011),R=HR@Rz(y*40*D),k=.004))
    def mesh(h=.016): return sdf.build(P,C,(-1.2,-.48,-.03),(1.5,.48,1.62),h,BONES,.04,6)
    def color(V,W):
        n=len(V);B={b:W[:,i] for i,b in enumerate(BONES)};x,y,z=V.T;hl=(V-A.H0)@HR/S;hx,hy,hz=hl.T;g=lambda c:np.array(c,float);mix=lambda c,m,t:c*(1-m[:,None])+np.asarray(t)*m[:,None];mm=lambda L,m,v:L*(1-m)+v*m
        br=g((.110,.062,.034));dk=g((.030,.019,.013));tn=g((.27,.17,.095));bl=g((.010,.009,.009));head=np.clip(B['head']+B['jaw']+B['earL']+B['earR'],0,1);legs=np.clip(sum(B[k+s] for k in('rad','mc','ftoe','tib','mt','htoe') for s in'LR'),0,1)
        c=np.tile(br,(n,1));c=mix(c,sstep(z,1.1,1.42)*.55,tn);c=mix(c,legs*.8,dk);c=mix(c,(1-sstep(z,.62,.85))*.5,dk);c=mix(c,head*.4,tn);c=mix(c,head*sstep(hx,.12,.18)*.6,tn)
        ey=np.min([np.linalg.norm(V-e,axis=1) for e in A.EYES],0);nose=1-sstep(np.linalg.norm(hl-g((.253,0,-.002)),axis=1),.022,.029);c=mix(c,nose,bl);c=mix(c,1-sstep(ey,.027,.04),bl)
        ins=np.clip(B['jaw']*sstep((hz+.055)*np.cos(a)+(hx-.06)*np.sin(a),.006,.014)*(hx>.09)+(1-B['jaw'])*(hz<-.050)*(hx>.10)*head,0,1);c=mix(c,ins,g((.09,.02,.02)))
        L=np.full(n,.10);L=mm(L,B['neck'],.13);L=mm(L,sstep(z,1.2,1.4),.12);L=mm(L,legs,.075);L=mm(L,sum(B[k+s] for k in('mc','ftoe','mt','htoe') for s in'LR'),.04);L=mm(L,head,.032-.018*sstep(hx,.1,.16));L=L*(1-nose)*(1-ins)*sstep(ey,.025,.04)
        return np.clip(c,0,1),L
    A.mesh,A.color=mesh,color;A.jawa=a
    A.FLOW=dict(wolf.FLOW,neck=(-.8,0,-.7),head=(-1,0,-.05))
    return A
