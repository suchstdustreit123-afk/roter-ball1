import numpy as np, os, sdf
from rig import *
J={k:np.array(v,float) for k,v in dict(
 hips=(-.36,0,.71), sp1=(-.16,0,.735), sp2=(.10,0,.735), neck=(.33,0,.76), head=(.545,0,.868),
 tail1=(-.52,0,.74),tail2=(-.63,0,.655),tail3=(-.705,0,.53),tail4=(-.74,0,.40),tail5=(-.75,0,.27)).items()}
for s,y in (('L',1),('R',-1)):
    J['scap'+s]=np.array([.20,y*.05,.82]);J['hum'+s]=np.array([.335,y*.092,.60]);J['rad'+s]=np.array([.205,y*.10,.47]);J['mc'+s]=np.array([.235,y*.088,.185]);J['ftoe'+s]=np.array([.255,y*.088,.045]);J['fend'+s]=np.array([.33,y*.088,.03])
    J['fem'+s]=np.array([-.40,y*.075,.67]);J['tib'+s]=np.array([-.25,y*.105,.46]);J['mt'+s]=np.array([-.485,y*.09,.265]);J['htoe'+s]=np.array([-.435,y*.09,.045]);J['hend'+s]=np.array([-.36,y*.09,.03])
HP=-15*D; HR=Ry(-HP); H0=J['head']
HS=1.13
def hd(x,y,z): return H0+HR@np.array([x,y,z],float)*HS
J['jaw']=hd(.075,0,-.040)
for s,y in (('L',1),('R',-1)): J['ear'+s]=hd(.035,y*.045,.045)
BONES=['hips','sp1','sp2','neck','head','jaw','earL','earR','tail1','tail2','tail3','tail4']
for s in 'LR': BONES+=['scap'+s,'hum'+s,'rad'+s,'mc'+s,'ftoe'+s,'fem'+s,'tib'+s,'mt'+s,'htoe'+s]
EYES=[hd(.128,y*.0405,.014) for y in(1,-1)]; EYER=.0118
def prims():
    P=[];C=[]
    def cone(bone,a,b,r1,r2,k=.04,**kw): P.append(dict(kind='cone',bone=bone,a=a,b=b,r1=r1,r2=r2,k=k,**kw))
    def ell(bone,c,r,k=.04,R=np.eye(3),**kw): P.append(dict(kind='ell',bone=bone,c=c,r=r,R=R,k=k,**kw))
    ell('sp2',(.17,0,.645),(.24,.122,.180),.05); ell('sp1',(-.10,0,.668),(.26,.110,.140),.06)
    ell('hips',(-.37,0,.69),(.18,.105,.125),.06); cone('sp2',(-.08,0,.79),(.28,0,.795),.05,.06,.06)
    cone('hips',(-.45,0,.765),(-.12,0,.79),.05,.05,.06)
    cone('neck',(.27,0,.725),(.53,0,.845),.140,.098,.07); cone('sp2',(.33,0,.66),(.36,0,.60),.085,.07,.06)
    for i in range(1,5): cone(f'tail{i}',J[f'tail{i}'],J[f'tail{i+1}'],[.032,.030,.028,.022][i-1],[.030,.028,.022,.010][i-1],.03)
    for s,y in(('L',1),('R',-1)):
        ell('scap'+s,(.27,y*.075,.70),(.085,.045,.13),.05,Ry(-30*D))
        cone('hum'+s,J['hum'+s],J['rad'+s],.066,.046,.04)
        cone('rad'+s,J['rad'+s],J['mc'+s],.042,.024,.03); cone('mc'+s,J['mc'+s],J['ftoe'+s]+[0,0,.01],.0245,.022,.02)
        ell('ftoe'+s,(.285,y*.088,.032),(.055,.034,.028),.02)
        for t in(-1.5,-.5,.5,1.5): cone('ftoe'+s,(.30,y*.088+t*.014,.03),(.335-abs(t)*.008,y*.088+t*.017,.018),.013,.010,.008)
        ell('fem'+s,(-.345,y*.075,.585),(.105,.050,.15),.05,Ry(-32*D)); cone('fem'+s,J['fem'+s],J['tib'+s],.075,.052,.04)
        cone('tib'+s,J['tib'+s],J['mt'+s],.050,.024,.035); cone('mt'+s,J['mt'+s]+[-.012,0,.01],J['htoe'+s]+[0,0,.01],.024,.021,.02)
        ell('htoe'+s,(-.405,y*.09,.030),(.052,.031,.026),.02)
        for t in(-1.5,-.5,.5,1.5): cone('htoe'+s,(-.39,y*.09+t*.013,.03),(-.357-abs(t)*.008,y*.09+t*.016,.018),.012,.0095,.008)
    # head
    hk=dict(s=.010); E=lambda bone,c,r,k,R=np.eye(3),**kw: ell(bone,hd(*c),np.array(r)*HS,k,HR@R,**{**hk,**kw})
    Cn=lambda bone,a,b,r1,r2,k,**kw: cone(bone,hd(*a),hd(*b),r1*HS,r2*HS,k,**{**hk,**kw})
    E('head',(.055,0,.002),(.088,.066,.060),.04); E('head',(.112,0,.016),(.052,.050,.038),.02)
    Cn('head',(.14,0,-.002),(.238,0,-.014),.034,.0235,.022)
    for y in(1,-1):
        E('head',(.09,y*.040,-.018),(.060,.030,.036),.02)
        Cn('head',(.12,y*.022,-.024),(.228,y*.0135,-.029),.025,.0175,.014)
        E('head',(.112,y*.033,.029),(.028,.017,.010),.012); P.append(dict(kind='ell',bone='head',c=EYES[0 if y>0 else 1],r=np.full(3,EYER+.0035),R=np.eye(3),k=.007,s=.01))      # brow ridge
    E('head',(.256,0,-.007),(.0145,.0175,.0135),.006)
    a=24*D; jl=.136
    Cn('jaw',(.07,0,-.052),(.07+jl*np.cos(a),0,-.050-jl*np.sin(a)),.025,.0125,.010)
    for y in(1,-1): Cn('jaw',(.065,y*.026,-.045),(.07+jl*.9*np.cos(a),y*.008,-.050-jl*.9*np.sin(a)),.014,.010,.010)
    for s,y in(('L',1),('R',-1)):
        R=Rx(-y*16*D)@Ry(-8*D); 
        for q in(-1,-.5,0,.5,1): Cn('ear'+s,(.028-.004*abs(q),y*(.052+.025*q),.044-.012*q),(.019,y*(.066+.004*q),.124),.0145,.0055,.010)
        C.append(dict(kind='ell',c=hd(.0415,y*.058,.082),r=(.0125,.0195,.034),R=HR@Rx(-y*19*D)@Ry(-8*D),k=.005))
        ER=HR@Rz(y*50*D)@Rx(-y*0)@Ry(0); EA=ER@Rx(y*-14*D); C.append(dict(kind='ell',c=EYES[0 if y>0 else 1]+EA@np.array([.012,0,-.0005]),r=(.012,.0118,.0062),R=EA,k=.002))
        C.append(dict(kind='ell',c=hd(.269,y*.0085,-.007),r=(.005,.0035,.004),R=HR,k=.002))
    return P,C
def color(V,W):
    """returns fur root/tip colours & length, per vertex, linear rgb"""
    n=len(V); B={b:W[:,i] for i,b in enumerate(BONES)}
    hl=(V-H0)@HR/HS; hx,hy,hz=hl.T; x,y,z=V.T
    g=lambda c:np.array(c,float)
    grey=g((.20,.172,.142)); dark=g((.028,.025,.023)); cream=g((.50,.42,.32)); tan=g((.27,.18,.105)); white=g((.66,.60,.50)); black=g((.012,.011,.011))
    col=np.tile(grey,(n,1)); mix=lambda c,m,t: c*(1-m[:,None])+np.asarray(t)*m[:,None]
    head=B['head']+B['jaw']+B['earL']+B['earR']
    legs=sum(B[k+s] for k in('rad','mc','ftoe','tib','mt','htoe') for s in 'LR')
    body=1-np.clip(head,0,1)
    col=mix(col,sstep(z,.66,.80)*body*(x>-.6)*.82,dark)                      # saddle
    col=mix(col,(1-sstep(z,.54,.68))*body*(1-legs),cream)                    # belly
    col=mix(col,np.clip(legs,0,1)*.85,tan*.6+cream*.4)
    col=mix(col,sstep(np.abs(y),.115,.06)*sstep(x,.25,.36)*(1-sstep(z,.66,.80))*body,cream) # chest
    tl=sum(B[f'tail{i}'] for i in(1,2,3,4)); col=mix(col,tl*sstep(-x,.60,.68)*.35,dark); col=mix(col,B['tail4']*.9*sstep(-z,-.36,-.29),black)
    # head
    h=mix(np.tile(grey,(n,1)),sstep(hz,-.0,.05)*.45,dark)
    h=mix(h,sstep(hx,.12,.2)*sstep(hz,-.018,.004)*.6,tan*.7)                 # muzzle bridge
    cheek=(1-sstep(hz,-.030,-.004))*1.0; h=mix(h,cheek,white)
    spot=np.exp(-(((hx-.118)/.012)**2+((np.abs(hy)-.030)/.010)**2+((hz-.046)/.012)**2)); h=mix(h,np.clip(spot*1.2,0,1),cream)
    ey=np.min([np.linalg.norm(V-e,axis=1) for e in EYES],0); h=mix(h,1-sstep(ey,.0160,.0225),black)
    h=mix(h,sstep(hz,.06,.085)*.55,tan); h=mix(h,sstep(hz,.110,.130)*.35,black); h=mix(h,np.exp(-(((hx-.165)/.05)**2+((np.abs(hy)-.004)/.012)**2+((hz-.028)/.02)**2))*.55,dark); h=mix(h,np.exp(-(((hx-.075)/.03)**2+((np.abs(hy)-.062)/.018)**2+((hz-.012)/.022)**2))*.6,dark)
    earin=(B['earL']+B['earR']); 
    nose=1-sstep(np.linalg.norm((hl-g((.258,0,-.008)))/g((1,1,1)),axis=1),.017,.0215); h=mix(h,nose,black)
    # mouth inside
    jawup=B['jaw']; a=24*D
    jz=(hz+.050)*np.cos(a)+(hx-.07)*np.sin(a)          # height above jaw axis
    inside_l=jawup*sstep(jz,.002,.009)*(hx>.09); inside_u=(1-jawup)*(hz<-.040)*(hx>.09)*(np.abs(hy)<.021)*sstep(-hz,.040,.046)
    ins=np.clip(inside_l+inside_u,0,1); h=mix(h,ins,g((.10,.022,.022)))
    lip=np.clip(jawup*np.exp(-((jz+.001)/.004)**2)*(hx>.09)+(1-jawup)*np.exp(-((hz+.041)/.0045)**2)*(hx>.09)*(hx<.25),0,1); h=mix(h,lip*.9,black)
    col=mix(col,np.clip(head*1.2-.1,0,1),0*col)+h*np.clip(head*1.2-.1,0,1)[:,None]
    # length
    L=np.full(n,.042)
    L=np.where(z>.7,.048,L)
    mm=lambda L,m,v: L*(1-m)+v*m
    L=mm(L,B['neck'],.085); L=mm(L,sstep(x,.12,.3)*sstep(z,.72,.8)*body,.085)
    L=mm(L,np.clip(legs,0,1),.027); L=mm(L,sum(B[k+s] for k in('mc','ftoe','mt','htoe') for s in 'LR'),.011)
    L=mm(L,(1-sstep(z,.5,.62))*(1-legs)*body,.052)
    L=mm(L,tl,.105)
    hL=.012+.014*(1-sstep(hx,.06,.14)); hL=hL+.050*np.exp(-(((hx-.03)/.045)**2+((np.abs(hy)-.055)/.03)**2+((hz+.03)/.035)**2)) # ruff
    hL=np.where(hx>.15,.0105,hL); hL=mm(hL,np.clip(earin,0,1),.0095-.005*sstep(hz,.09,.135))
    hL=hL*(1-nose)*(1-ins)*sstep(ey,.0155,.022)
    L=mm(L,np.clip(head*1.2-.1,0,1),hL)
    return np.clip(col,0,1).astype(np.float32),L.astype(np.float32)
FLOW=dict(hips=(-1,0,-.25),sp1=(-1,0,-.25),sp2=(-1,0,-.3),neck=(-.85,0,-.6),head=(-1,0,0),jaw=(-1,0,-.1),earL=(-.1,.1,1),earR=(-.1,-.1,1),
 tail1=(-.75,0,-.65),tail2=(-.5,0,-.85),tail3=(-.25,0,-1),tail4=(-.1,0,-1))
for s,y in(('L',1),('R',-1)): FLOW.update({'scap'+s:(-.7,0,-.8),'hum'+s:(-.6,0,-.9),'rad'+s:(-.15,0,-1),'mc'+s:(-.1,0,-1),'ftoe'+s:(.7,0,-.7),'fem'+s:(-.6,0,-1),'tib'+s:(-.5,0,-1),'mt'+s:(0,0,-1),'htoe'+s:(.7,0,-.7)})
def mesh(h=.0036):
    P,C=prims(); return sdf.build(P,C,(-.86,-.2,-.02),(.92,.2,1.16),h,BONES,.018,5)

GAITS=dict( # phases = touchdown time of LH RH LF RF ; duty
 gallop=dict(ph=dict(hL=0.,hR=.11,fL=.46,fR=.58),duty=.27,liftf=.17,lifth=.16),
 trot=dict(ph=dict(hL=0.,hR=.5,fL=.5,fR=0.),duty=.45,liftf=.11,lifth=.09),
 walk=dict(ph=dict(hL=0.,hR=.5,fL=.25,fR=.75),duty=.62,liftf=.09,lifth=.07))
def pose(pos,yaw,phase,speed,freq,gait='gallop',ground=None,jaw=.5,headp=0.,heady=0.,turn=0.,tailp=0.,amp=1.,crouch=0.,sink=.03,slope=0.,earb=0.,roll=0.,feet_static=False,lunge=0.,air=0.,stance=0.):
    """pos: ground point below body centre. returns dict bone->4x4"""
    g=GAITS[gait]; tp=2*np.pi; ph=phase%1
    if ground is None: ground=lambda x,y:0.
    M={}; Y=Rz(yaw)
    if gait=='gallop':
        flex=np.cos(tp*(ph-.84))*amp           # +1 gathered, -1 extended
        bob=(.035*np.cos(tp*(ph-.30))+.018*np.cos(2*tp*(ph-.32)))*amp-.045
        pit=-(5.5*np.cos(tp*(ph-.20)))*D*amp   # nose up at hind push-off
        f1=(flex*15+2)*D
    elif gait=='trot': flex=0;bob=.014*np.cos(2*tp*(ph-.1))*amp-.03;pit=0;f1=1*D*np.sin(2*tp*ph)
    else: flex=0;bob=.006*np.cos(2*tp*ph)*amp-.02;pit=0;f1=0
    bob-=crouch
    base=Y@Ry(pit-slope)@Rx(roll)
    piv=np.array([-.03,0,.0]); org=np.asarray(pos,float)+np.array([0,0,bob+air])
    sway=(1.5*np.sin(tp*ph))*D*(gait!='gallop')
    # spine: sp1 is root
    def setb(b,par,R): M[b]=aff(R,ap(M[par],J[b]),J[b])
    R1=base; M['sp1']=aff(R1,org+Y@(J['sp1']+np.array([.03,0,flex*.022])),J['sp1'])
    setb('sp2','sp1',R1@Rz(turn*.5+sway)@Ry(f1*.9-lunge*.3))
    # hips hang off sp1 (joint at sp1 head -> rotate about sp1 joint)
    Rh=R1@Rz(-turn*.5-sway)@Ry(-f1*1.35); M['hips']=aff(Rh,ap(M['sp1'],J['sp1']),J['sp1'])
    nk=-(f1*.9)+pit*-.8; Rn=M['sp2'][:3,:3]@Rz(turn*.4+heady*.45)@Ry(nk*.7+(12*D if gait=='gallop' else 6*D)-headp*.55+3*D*np.sin(tp*(ph-.1))*amp-lunge*.4); setb('neck','sp2',Rn)
    # head: stabilise towards level
    lvl=Y@Rz(turn*.9+heady)@Ry(-headp-lunge*.2+ (2*D*np.sin(tp*(ph+.1))*amp)+ (6*D if gait=='gallop' else 0)); setb('head','neck',lvl)
    setb('jaw','head',M['head'][:3,:3]@Ry((24*D)*(jaw-1.)))
    for s,y in(('L',1),('R',-1)):
        e=(earb*55+3*np.sin(tp*ph+y))*D; setb('ear'+s,'head',M['head'][:3,:3]@Ry(-e)@Rx(y*e*.3))
    # tail
    ta=Rh
    base_t=(-52 if gait=='gallop' else -8 if gait!='trot' else -22)
    for i in range(1,5):
        w=(9 if gait=='gallop' else 4)*np.sin(tp*(ph-.1*i))*amp
        ta=ta@Ry(((-base_t if i==1 else (6 if gait=='gallop' else 0))*1.+w+(tailp if i==1 else tailp*.2))*D)@Rz((5*np.sin(tp*(ph*1-.15*i)+1)*D)+turn*-.2)
        setb(f'tail{i}','hips' if i==1 else f'tail{i-1}',ta)
    L=speed/freq*g['duty'] if freq>0 else 0.
    feet={}
    for s,y in(('L',1),('R',-1)):
        for fr in(1,0):
            k=('f' if fr else 'h')+s; p=(phase-g['ph'][k])%1.
            if feet_static: fx,lz,ss,u=stance*(1 if fr else -1)+.03*y*(1 if fr else -1),0.,.5,None
            else: fx,lz,ss,u=legcycle(p,g['duty'],L,(g['liftf'] if fr else g['lifth'])*amp)
            toeJ=J[('ftoe' if fr else 'htoe')+s]
            cx=(.30 if fr else -.36) if gait=='gallop' else (toeJ[0]+(.02 if fr else .02))
            yo=y*(.060 if gait=='gallop' else .072)
            loc=np.array([cx+fx+.03,yo,0]); w=np.asarray(pos)+Y@loc
            gz=ground(w[0],w[1]); w[2]=gz-sink+lz+.045+air
            # metapodial angle
            if gait=='gallop':
                if fr: a=interp(ss,[0,.5,1],[-22,8,42]) if ss is not None else interp(u,[0,.15,.42,.75,1],[42,85,118,35,-22])
                else:  a=interp(ss,[0,.5,1],[-2,12,48]) if ss is not None else interp(u,[0,.2,.5,.8,1],[48,72,62,14,-2])
            else:
                if fr: a=interp(ss,[0,.6,1],[-10,6,30]) if ss is not None else interp(u,[0,.35,.75,1],[30,75,15,-10])
                else:  a=interp(ss,[0,.6,1],[-6,4,28]) if ss is not None else interp(u,[0,.35,.8,1],[28,42,4,-6])
            if feet_static:a=2
            toe=interp(ss,[0,.7,1],[-8,0,18]) if ss is not None else interp(u,[0,.25,.7,1],[18,70,25,-8])
            Rm=Y@Ry(a*D); Rt=Y@Ry(toe*D)
            if fr:
                pr=M['sp2'][:3,:3]; sc=interp(fx,[-.45,.45],[16,-20])*D
                setb('scap'+s,'sp2',pr@Ry(sc)); A=ap(M['scap'+s],J['hum'+s])
                n=('hum','rad','mc','ftoe')
            else:
                pr=Rh; A=ap(M['hips'],J['fem'+s]); n=('fem','tib','mt','htoe')
            jm=J[n[2]+s]; jt=J[n[3]+s]
            tgt=w+Rm@(jm-jt)
            Ra,Rb=ik(A,pr,tgt,J[n[0]+s],J[n[1]+s],jm)
            M[n[0]+s]=aff(Ra,A,J[n[0]+s]); setb(n[1]+s,n[0]+s,Rb); setb(n[2]+s,n[1]+s,Rm); setb(n[3]+s,n[2]+s,Rt)
            feet[k]=(ap(M[n[3]+s],jt),ss,p)
    return M,feet
def hair(d,col,n,seed,width):
    import fur
    V,W=d['V'],d['W']; L=d['L']; B={b:W[:,i] for i,b in enumerate(BONES)}
    head=B['head']+B['jaw']+B['earL']+B['earR']; fl=np.array([FLOW[b] if b not in('head','jaw') else HR@np.array(FLOW[b],float) for b in BONES],float)
    thin=sum(B[k+s] for k in('mc','ftoe','mt','htoe') for s in 'LR')
    hx=((V-H0)@HR)[:,0]; dens=1+head*6.0+thin*2.0+head*22*sstep(hx,.11,.15)
    out=[]
    h=fur.make(V,d['F'],d['N'],W,col,L,fl,n,seed,K=5,lift=.33,clump=.50,clump_n=16,dens=dens,uniform=np.clip((L-.03)*4,0,.25).astype(np.float32))
    r0=(.00055+.0085*np.clip(h['L'],0,.075))*width*(.75 if n>90000 else 1.0)
    h['rad']=r0[:,None]*np.array([1,1,.9,.6,.12]); h['flop']=np.clip(h['L']/.06,0,1.3)
    z0=h['P'][:,0,2]; hd_=h['W']@np.array([b in('head','jaw','earL','earR') for b in BONES],float); rr=h['rnd']
    dk=(rr[:,0]<.30*sstep(z0,.52,.68)*(1-hd_)+.18*hd_*(h['L']>.008)); h['col']=np.where(dk[:,None],h['col']*.16,h['col']); lt=(rr[:,1]<.22)&(hd_<.5); h['col']=np.where((lt&~dk)[:,None],np.clip(h['col']*1.9+.03,0,.8),h['col']).astype(np.float32); out.append(h)
    return out
def extras(bones):
    import actors
    bi={b:i for i,b in enumerate(bones)}; out=[]
    def rig(n,b): W=np.zeros((n,len(bones)),np.float32);W[:,bi[b]]=1; return W
    sv,sf=actors.ico(2)
    for e in EYES:
        y=np.sign(e[1]); V=sv*EYER; ax=HR@Rz(y*40*D)@np.array([1,0,.0]); c=(sv@ax)/np.linalg.norm(ax)
        col=np.where((c>.90)[:,None],[.004,.004,.004],np.where((c>.60)[:,None],[1.,.58,.10],[.03,.025,.02])); out.append((V+e-HR@np.array([.001,0,0]),sf,rig(len(V),'head'),col,'eyeW'))
    # teeth
    TV=[];TF=[];TW=[];n0=0
    def tooth(p,d,l,r,b):
        nonlocal n0
        d=d/np.linalg.norm(d); u=np.cross(d,[0,1,0]);u/=np.linalg.norm(u);v=np.cross(d,u); a=np.arange(8)/8*2*np.pi
        ring=[p+(u*np.cos(q)+v*np.sin(q))*r for q in a]; ring2=[p+d*l*.55+(u*np.cos(q)+v*np.sin(q))*r*.7 for q in a]
        V=np.array(ring+ring2+[p+d*l]); F=[[i,(i+1)%8,8+(i+1)%8] for i in range(8)]+[[i,8+(i+1)%8,8+i] for i in range(8)]+[[8+i,8+(i+1)%8,16] for i in range(8)]
        TV.append(V);TF.append(np.array(F)+n0);TW.append(rig(17,b)); n0+=17
    a=24*D; JR=HR@Ry(a)
    for y in(1,-1):
        tooth(hd(.214,y*.0165,-.040),HR@np.array([.0,0,-1.]),.021,.0042,'head')
        tooth(hd(.07,0,-.050)+JR@np.array([.124,y*.0115,.004]),JR@np.array([.1,0,1.]),.018,.0038,'jaw')
        for i in range(5): tooth(hd(.198-.016*i,y*(.0195+.0018*i),-.040),HR@np.array([0,0,-1.]),.009,.0045,'head')
        for i in range(5): tooth(hd(.07,0,-.050)+JR@np.array([.107-.016*i,y*(.013+.002*i),.008]),JR@np.array([0,0,1.]),.009,.0042,'jaw')
        for i in range(2): tooth(hd(.229,y*(.004+.007*i),-.041),HR@np.array([0,0,-1.]),.008,.003,'head'); tooth(hd(.07,0,-.050)+JR@np.array([.137,y*(.003+.005*i),.008]),JR@np.array([0,0,1.]),.007,.0025,'jaw')
    V=np.concatenate(TV); out.append((V,np.concatenate(TF),np.concatenate(TW),np.tile([.75,.68,.52],(len(V),1)),'ivory'))
    # tongue
    V=sv*[.060,.0135,.0055]; V[:,2]+=.004-18*(V[:,0]-.0)**2*.35; V=(JR@(V+[.084,0,.020]).T).T+hd(.07,0,-.050); out.append((V,sf,rig(len(V),'jaw'),np.tile([.42,.1,.1],(len(V),1)),'tongue'))
    return out
