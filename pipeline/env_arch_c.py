# ward, ramparts, bridge, balustrades, cathedral front (exec'd by env_arch.py)
WT=.7
PL2=[(.16,0),(.16,.42),(.10,.50),(.03,.55),(0,.62)]
def wcope(mb,x0,x1,z,t=WT,o=.10):
    """weathered saddle coping along x"""
    h=t/2+o; mb.sweep(np.array(dens_line((x0,0,z),(x1,0,z),.9)),[(h-.06,-.02),(h,.04),(h,.14),(h*.35,.34),(-h*.35,.34),(-h,.14),(-h,.04),(-h+.06,-.02)],'stone',up=(0,0,1),side=(0,-1,0),chip=.05,caps=True)
def wdress(mb,x0=-2.,x1=2.,cope=4.5):
    for f in(True,False): hm(mb,x0,x1,-WT/2 if f else WT/2,0,PL2,front=f)
    if cope: wcope(mb,x0,x1,cope)
@reg
def ward_wall():
    mb=MB(71); solid(mb,ccw([(2,4.5),(-2,4.5)],-2,2),WT,'block'); wdress(mb); proud(mb,7,-1.9,1.9,.8,4.2,-.35,size=(.3,.6),h=(.2,.3)); proud(mb,5,-1.9,1.9,.8,4.2,.35,front=False,size=(.3,.6),h=(.2,.3)); piece('ward_wall',mb,[((0,0,2.35),(4,.75,4.7))])
@reg
def ward_win():
    mb=MB(72); W=1.7; h=window(mb,W,1.5,2.5,WT,k=1.); H=[(x*(1-.0) ,z) for x,z in h]; 
    solid(mb,ccw([(2,5.3),(-2,5.3)],-2,2),WT,'block',holes=[h]); wdress(mb,cope=5.3); B=bar(.05,.09); arch_sweep(mb,np.array(dens_line((0,1.5),(0,2.55),1.)),B,0,True,pclosed=True,caps=True)
    for q in(-1,1): arch_sweep(mb,np.array(arch_pts(W/2,2.5,5,1.,q*W/4)),B,0,True,pclosed=True,caps=True)
    arch_sweep(mb,np.array([(.20*math.cos(t),3.50+.20*math.sin(t)) for t in np.linspace(0,2*math.pi,10,endpoint=False)]),bar4(.04,.08),0,True,pclosed=True,closed=True)
    piece('ward_win',mb,[((-1.55,0,2.7),(.9,.75,5.4)),((1.55,0,2.7),(.9,.75,5.4)),((0,0,.7),(2.3,.75,1.4)),((0,0,4.9),(2.3,.75,1.))])
@reg
def ward_door():
    """2.4 m wide pointed doorway"""
    mb=MB(73); W=2.2; p=np.array(jamb_path(W,0,2.1,7,1.,1.1)); J=[(0,.35),(0,.20),(.07,.17),(.07,.09),(.15,.06),(.22,.0),(.34,0)]; h=off2(p,.30); h[0,1]=h[-1,1]=0
    O=[(-2,0)]+[tuple(q) for q in h]+[(2,0),(2,5.3),(-2,5.3)]; solid(mb,O,WT,'block')
    for f in(True,False): arch_sweep(mb,p,J,-.35 if f else .35,f); q=off2(p,.34); m=q[:,1]>=2.09; arch_sweep(mb,q[m],[(0,0),(0,-.07),(.04,-.12),(.10,-.10),(.13,0)],-.35 if f else .35,f)
    for a,b in((-2,-1.42),(1.42,2)):
        for f in(True,False): hm(mb,a,b,-.35 if f else .35,0,PL2,front=f)
    wcope(mb,-2,2,5.3); mb.block((0,0,.02),(2.3,.8,.12),'stone',.03,.01)
    piece('ward_door',mb,[((-1.56,0,2.7),(.88,.75,5.4)),((1.56,0,2.7),(.88,.75,5.4)),((0,0,4.8),(2.3,.75,1.2))])
@reg
def ward_ruin_a():
    mb=MB(74); T=jag((2,1.5),(-2,4.6),mb.rng,.3,(.35,.7)); O=ccw(T,-2,2); solid(mb,O,WT,'block',broken=range(2,len(O)-1),ch=.3); wdress(mb,cope=None); proud(mb,5,-1.9,0,.8,2.5,-.35,size=(.3,.6),h=(.2,.3)); piece('ward_ruin_a',mb,[np.array([(x,y,z) for y in(-.37,.37) for x,z in((-2,0),(2,0),(2,1.4),(-2,4.3))])])
@reg
def ward_ruin_b():
    mb=MB(75); r=mb.rng; T=jag((2,1.0),(.2,1.9),r,.3,(.3,.6))[:-1]+jag((.2,1.9),(-2,.7),r,.3,(.3,.6)); O=ccw(T,-2,2); solid(mb,O,WT,'block',broken=range(2,len(O)-1),ch=.3); wdress(mb,cope=None)
    for i in range(7): x=r.uniform(-1.8,1.8); y=r.choice([-1,1])*r.uniform(.6,1.3); s=r.uniform(.18,.45,3); mb.block((x,y,s[2]*.3),s,'stone',.04,.04,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.5,.5)),chip=.6)
    piece('ward_ruin_b',mb,[((0,0,.75),(4,.75,1.5))])
@reg
def ward_ruin_c():
    """window bay torn open: tall left jamb with arch stump"""
    mb=MB(76); r=mb.rng; W=1.7; p=jamb_path(W,1.5,2.5,7,1.); kk=[i for i,q in enumerate(p) if q[1]>=2.5][0]; o=off2(p,.56)[:kk+5]; T=jag((o[-1][0],o[-1][1]+.3),(-2,5.0),r,.3,(.3,.6)); J1=jag((2,2.5),(W/2+.56,1.9),r,.3,(.3,.5)); O=[(-2,0),(2,0)]+J1+[(W/2+.56,1.1),(o[0][0],1.1)]+[tuple(q) for q in o]+T; k0=2+len(J1); 
    solid(mb,O,WT,'block',broken=list(range(2,k0+1))+list(range(len(O)-len(T)-1,len(O)-1)),ch=.3); 
    for f in(True,False): arch_sweep(mb,p[:kk+5],[(a,b*.35/.62) for a,b in JLO],-.35 if f else .35,f)
    wdress(mb,cope=None); mb.block((.1,0,1.14),(1.9,.8,.12),'stone',.04,.02,chip=.5); piece('ward_ruin_c',mb,[((-1.6,0,2.3),(.8,.75,4.6)),((.4,0,.6),(3.2,.75,1.2)),((1.7,0,1.2),(.6,.75,2.4))])
@reg
def ward_pier():
    """corner / end pier 1 x 1 m, 5.6 m, hides wall joints"""
    mb=MB(77); 
    for s,a,b in((1.24,0,.45),(1.0,.45,4.6)): mb.block((0,0,(a+b)/2),(s,s,b-a),'block' if a else 'stone',.04,.008,skip=('-z',),chip=.2)
    for s,a,b in((1.16,4.6,4.76),(1.3,4.76,4.96),(1.12,4.96,5.08)): mb.block((0,0,(a+b)/2),(s,s,b-a),'stone',.04,.008,chip=.3)
    b=mb.verts([(-.54,-.54,5.08),(.54,-.54,5.08),(.54,.54,5.08),(-.54,.54,5.08),(0,0,5.75)]); [mb.face([b+i,b+(i+1)%4,b+4],[(0,0),(.5,0),(.25,-.4)],'stone') for i in range(4)]; piece('ward_pier',mb,[((0,0,2.55),(1.05,1.05,5.1))])
def clo(mb,cut=0):
    """cloister bay: dwarf wall, two pointed lights on a twin column, 4 m"""
    y=.0
    for f in(True,False): hm(mb,-2,2,-.3 if f else .3,0,[(.10,0),(.10,.28),(.03,.36),(0,.40)],front=f)
@reg
def ward_cloister():
    mb=MB(78); clo(mb); solid(mb,ccw([(2,.75),(-2,.75)],-2,2),.6,'block'); mb.block((0,0,.82),(4,.8,.15),'stone',.03,.008,chip=.3)
    H=[]; A=[]
    for c in(-.92,.92): a=np.array(arch_pts(1.42,2.35,6,1.,c)); A.append(a); H.append(off2(a,.2))
    O=[(-2,2.35)]+[tuple(q) for q in H[0]]+[tuple(q) for q in H[1]]+[(2,2.35),(2,4.4),(-2,4.4)]; solid(mb,O,.6,'block')
    for a in A:
        for f in(True,False): arch_sweep(mb,a,[(0,.30),(0,.16),(.05,.10),(.12,.08),(.15,0),(.24,-.05),(.27,0)],-.3 if f else .3,f)
    for x,h in((0,1),(-1.82,1),(1.82,1)):
        for yy in(-.15,.15): column_shaft(mb,x,yy,.89,2.36,.085,8)
        mb.block((x,0,2.33),(.40,.62,.10),'stone',.02,.004)
    wcope(mb,-2,2,4.4,.6); q=np.array([(.30*math.cos(t),3.72+.30*math.sin(t)) for t in np.linspace(0,2*math.pi,12,endpoint=False)])
    for f in(True,False): arch_sweep(mb,q[::-1],[(0,0),(0,-.05),(.05,-.08),(.09,0)],-.3 if f else .3,f,closed=True)
    piece('ward_cloister',mb,[((0,0,.45),(4,.7,.9)),((0,0,3.9),(4,.62,1.2)),((0,0,1.7),(.4,.5,1.6)),((-1.82,0,1.7),(.36,.5,1.6)),((1.82,0,1.7),(.36,.5,1.6))])
@reg
def ward_cloister_b():
    """broken cloister bay: dwarf wall, column stumps, one arch springer"""
    mb=MB(79); r=mb.rng; clo(mb); solid(mb,ccw([(2,.75),(-2,.75)],-2,2),.6,'block'); mb.block((-.9,0,.82),(2.2,.8,.15),'stone',.03,.008,chip=.4); mb.block((1.5,0,.82),(.98,.8,.15),'stone',.05,.01,chip=.6)
    for x,yy,h in((-1.82,-.15,2.36),(-1.82,.15,2.36),(0,-.15,1.7),(0,.15,1.25),(1.82,.15,1.5)): column_shaft(mb,x,yy,.89,h,.085,8,cap=h>2.)
    mb.block((-1.82,0,2.33),(.40,.62,.10),'stone',.02,.004); a=np.array(arch_pts(1.42,2.35,6,1.,-.92))[:5]; o=off2(a,.2); T=jag((o[-1][0],o[-1][1]+.3),(-2,4.3),r,.3,(.25,.5)); O=[(-2,2.35)]+[tuple(q) for q in o]+T; solid(mb,O,.6,'block',broken=range(len(O)-len(T)-1,len(O)-1),ch=.3)
    for f in(True,False): arch_sweep(mb,a,[(0,.30),(0,.16),(.05,.10),(.12,.08),(.15,0),(.24,-.05),(.27,0)],-.3 if f else .3,f)
    for i in range(6): x=r.uniform(-1.5,1.8); s=r.uniform(.16,.4,3); mb.block((x,-r.uniform(.6,1.4),s[2]*.3),s,'stone',.04,.04,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.5,.5)),chip=.6)
    piece('ward_cloister_b',mb,[((0,0,.45),(4,.7,.9)),((-1.75,0,2.2),(.5,.6,2.6))])
# ---------------- ramparts ----------------
def merlons(mb,x0,x1,y,z,t=.55,mh=1.75,ch=.95,mw=1.35,gap=.65,front=True,ruin=0.):
    """crenellated parapet; period mw+gap, starts with half a gap"""
    n=int(round((x1-x0)/(mw+gap))); w=(x1-x0)/n; 
    mb.block(((x0+x1)/2,y,z+ch/2),(x1-x0,t,ch),'block',.02,.006,skip=('-z',),chip=.1)
    for i in range(n):
        c=x0+(i+.5)*w; h=mh-ch
        if mb.rng.random()<ruin: h*=mb.rng.uniform(.1,.5); mb.block((c-.1,y,z+ch+h/2),(mw*.8,t*.96,h),'block',.06,.03,skip=('-z',),chip=.8); continue
        mb.block((c,y,z+ch+h/2),(mw,t,h),'block',.03,.008,skip=('-z','+z'),chip=.25); mb.block((c,y,z+mh+.05),(mw+.14,t+.16,.12),'stone',.03,.008,chip=.4); mb.block((c,y,z+mh+.15),(mw-.1,t-.12,.12),'stone',.05,.008,chip=.4)
def rampart(mb,x0,x1,H=5.,D=3.2,gate=None):
    y0,y1=-D/2,D/2; O=[(x0,0),(x1,0),(x1,H),(x0,H)] if gate is None else gate
    mb.panel(O,[],y0,'block',.9,True,.02,1.,tilt=lambda v: -.32*np.clip(1-v[:,1]/2.2,0,1)); mb.panel(O,[],y1,'block',.9,False,.02,2.)
    for x,s in((x0,-1),(x1,1)): mb.poly([(x,y0,0),(x,y1,0),(x,y1,H),(x,y0,H)][::s],'block')
    hm(mb,x0,x1,y1,H-.30,[(0,0),(.10,.05),(.14,.12),(.14,.22),(0,.30)],front=False)
    n=int(round((x1-x0)/.8))      # corbel table carrying the parapet
    for i in range(n): x=x0+(i+.5)*(x1-x0)/n; mb.block((x,y0-.17,H-.62),(.26,.36,.22),'stone',.05,.006,skip=('+y',)); mb.block((x,y0-.10,H-.86),(.26,.22,.26),'stone',.08,.006,skip=('+y',))
    mb.block(((x0+x1)/2,y0-.12,H-.40),(x1-x0,.50,.22),'stone',.03,.006,chip=.2)
    m=MB(8); flags(m,x0,x1,y0-.1,y1+.02,th=.16,jit=1.2,row=(.6,.9),lens=(.6,1.2)); mb.merge(m,t=(0,0,H+.01)); mb.poly([(x0,y0,H-.06),(x1,y0,H-.06),(x1,y1,H-.06),(x0,y1,H-.06)],'mud')
@reg
def ramp_wall(): mb=MB(81); rampart(mb,-4,4); merlons(mb,-4,4,-1.62,5.); proud(mb,10,-3.8,3.8,2.4,4.,-1.6,size=(.35,.7),h=(.22,.3)); piece('ramp_wall',mb,[((0,0,2.5),(8,3.3,5)),((0,-1.62,5.9),(8,.55,1.8))])
@reg
def ramp_wall_b(): mb=MB(82); rampart(mb,-4,4); merlons(mb,-4,4,-1.62,5.,ruin=.75); proud(mb,14,-3.8,3.8,2.4,4.,-1.6,size=(.35,.7),h=(.22,.3)); piece('ramp_wall_b',mb,[((0,0,2.5),(8,3.3,5)),((0,-1.62,5.5),(8,.55,1.))])
@reg
def ramp_gate():
    """gateway through the rampart: 3.0 m wide, 4.0 m to the crown; hang gate_leaf_l / _r at x=-+1.48, y=0"""
    mb=MB(83); W=3.; k=.62; p=np.array(jamb_path(W,0,2.2,7,k,1.1)); h=off2(p,.32); h[0,1]=h[-1,1]=0; O=[(-4,0)]+[tuple(q) for q in h]+[(4,0),(4,5),(-4,5)]; rampart(mb,-4,4,gate=O); J=[(0,1.6),(0,.40),(.08,.36),(.08,.20),(.18,.16),(.22,.04),(.36,0)]
    for f in(True,False): arch_sweep(mb,p,J,-1.62-.0 if f else 1.6,f); q=off2(p,.36); m=q[:,1]>=1.5; arch_sweep(mb,q[m],[(0,.02),(0,-.12),(.06,-.20),(.16,-.18),(.22,0)],-1.62 if f else 1.6,f)
    merlons(mb,-4,4,-1.62,5.); 
    for s in(-1,1): slope=MB(9); slope_box(slope,-.55,.55,0,-.75,0,3.9,4.5,'block'); mb.merge(slope,t=(s*3.1,-1.6,0))
    mb.block((0,-1.9,4.45),(.9,.3,.6),'stone',.05,.01); mb.block((0,0,.0),(3.0,3.2,.10),'stone',.02,.004); piece('ramp_gate',mb,[((-2.75,0,2.5),(2.5,3.3,5)),((2.75,0,2.5),(2.5,3.3,5)),((0,0,4.5),(3.0,3.3,1.0)),((0,-1.62,5.9),(8,.55,1.8))])
def taper(r,z): return r
@reg
def ramp_tower():
    """round tower r 4.2 (foot 4.6), 13 m to the platform, crenellated; arrow slits; rampart abuts at z=5"""
    mb=MB(84); seg=28; R0=4.2; r=mb.rng; prof=[(4.75,0),(4.72,.9),(4.55,1.2)]+[(4.5-.3*min(1,(z-1.2)/2.5),z) for z in np.linspace(1.6,11.4,9)]; mb.lathe(prof,seg,'block',wob=.05); 
    mb.lathe([(4.2,7.2),(4.38,7.25),(4.42,7.4),(4.2,7.55)],seg,'stone'); mb.lathe([(4.2,12.1),(4.75,12.25),(4.8,12.5),(4.8,13.0)],seg,'stone'); mb.lathe([(4.2,11.2),(4.2,12.12)],seg,'block')
    for i in range(seg): a=2*math.pi*(i+.5)/seg; e=V(math.cos(a),math.sin(a),0); Rm=rotz(a+math.pi/2); mb.block(e*4.42+V(0,0,12.02),(.28,.5,.24),'stone',.05,.006,R=Rm); mb.block(e*4.32+V(0,0,11.74),(.28,.32,.34),'stone',.08,.006,R=Rm)
    mb.lathe([(4.8,13.0),(4.8,13.95),(4.3,13.95),(4.3,13.0)],seg,'block')
    n=11
    for i in range(n):
        a0=2*math.pi*(i+.18)/n; a1=2*math.pi*(i+.82)/n; h=1.05 if r.random()>.3 else r.uniform(.2,.6); m=MB(int(r.integers(999))); am=(a0+a1)/2; m.block((0,0,h/2),((a1-a0)*4.55,.5,h),'block',.05,.012,skip=('-z',),chip=.5); m.block((0,0,h+.05),((a1-a0)*4.55+.12,.64,.14),'stone',.04,.01,chip=.4) if h>1 else None; mb.merge(m,R=rotz(am+math.pi/2),t=(4.55*math.cos(am),4.55*math.sin(am),13.95))
    an=np.linspace(0,2*math.pi,seg,endpoint=False); b=mb.verts([(4.35*math.cos(a),4.35*math.sin(a),13.02) for a in an]); mb.face(range(b,b+seg),[(4.35*math.cos(a)/2.4,4.35*math.sin(a)/2.4) for a in an],'flag')
    for a,z in((-1.57,4.2),(-1.57,9.3),(-.5,6.3),(-2.7,8.6),(1.4,9.0),(2.6,5.)):
        rr=4.22; e=V(math.cos(a),math.sin(a),0); m=MB(5); m.block((0,0,0),(.62,.22,1.7),'stone',.05,.01,chip=.4); m.poly([(-.06,-.125,-.6),(.06,-.125,-.6),(.06,-.125,.6),(-.06,-.125,.6)],'iron'); m.poly([(-.22,-.125,-.05),(.22,-.125,-.05),(.22,-.125,.06),(-.22,-.125,.06)],'iron'); mb.merge(m,R=rotz(a+math.pi/2),t=e*rr+V(0,0,z))
    c=[np.array([(q*math.cos(a),q*math.sin(a),z) for a in np.linspace(0,2*math.pi,12,endpoint=False) for q,z in((4.7,0),(4.3,4),(4.3,12),(4.7,13.0))])]; c+=[((4.55*math.cos(a),4.55*math.sin(a),13.6),(2.4,.5,1.2),a+math.pi/2) for a in np.linspace(0,2*math.pi,12,endpoint=False)]; piece('ramp_tower',mb,c)
# ---------------- balustrade / bridge ----------------
def balus(mb,x0,x1,n,broken=()):
    """pierced gothic balustrade, 1.15 m; n trefoil-headed lights"""
    w=(x1-x0)/n; hm(mb,x0,x1,-.17,0,[(.10,0),(.10,.12),(.03,.18),(0,.20)]); hm(mb,x0,x1,.17,0,[(.10,0),(.10,.12),(.03,.18),(0,.20)],front=False)
@reg
def balustrade():
    mb=MB(91); L=4; n=5; w=L/n; H=[]
    for i in range(n): a=np.array(arch_pts(w-.16,.41,4,.85,-2+(i+.5)*w)); a=np.array([(a[0][0],.24)]+[tuple(q) for q in a]+[(a[-1][0],.24)]); H.append(a)
    solid(mb,ccw([(2,.98),(-2,.98)],-2,2),.26,'stone',holes=[[tuple(q) for q in off2(a,.05)] for a in H],step=.8); balus(mb,-2,2,n)
    for a in H:
        for f in(True,False): arch_sweep(mb,np.array(list(a)),[(0,.131),(0,.06),(.03,.02),(.055,0)],-.13 if f else .13,f,closed=True,chip=0)
    mb.sweep(np.array(dens_line((-2,0,.97),(2,0,.97),.8)),[(.13,-.02),(.22,.02),(.25,.08),(.22,.15),(.10,.20),(-.10,.20),(-.22,.15),(-.25,.08),(-.22,.02),(-.13,-.02)],'stone',up=(0,0,1),side=(0,-1,0),chip=.03,caps=True); piece('balustrade',mb,[((0,0,.6),(4,.4,1.2))])
@reg
def balustrade_b():
    mb=MB(92); r=mb.rng; O=[(-2,0),(2,0),(2,.45),(1.3,.45),(1.3,.30),(.2,.30),(.2,.55),(-.35,.55),(-.35,.98),(-2,.98)]; w=.8; a=np.array(arch_pts(w-.16,.41,4,.85,-1.6)); a=np.array([(a[0][0],.24)]+[tuple(q) for q in a]+[(a[-1][0],.24)]); b=a+V(.8,0); H=[a,b]; solid(mb,O,.26,'stone',holes=[[tuple(q) for q in off2(x,.05)] for x in H],broken=range(2,8),step=.8,coremat='stone',ch=.2,stones=False); balus(mb,-2,2,5)
    for x in H:
        for f in(True,False): arch_sweep(mb,x,[(0,.131),(0,.06),(.03,.02),(.055,0)],-.13 if f else .13,f,closed=True,chip=0)
    mb.sweep(np.array(dens_line((-2,0,.97),(-.42,0,.97),.8)),[(.13,-.02),(.22,.02),(.25,.08),(.22,.15),(.10,.20),(-.10,.20),(-.22,.15),(-.25,.08),(-.22,.02),(-.13,-.02)],'stone',up=(0,0,1),side=(0,-1,0),chip=.05,caps=True)
    for i in range(6): s=r.uniform(.14,.38,3); mb.block((r.uniform(-.3,1.9),-r.uniform(.3,.9),s[2]*.3),s,'stone',.04,.03,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.5,.5)),chip=.6)
    piece('balustrade_b',mb,[((-1.2,0,.6),(1.6,.4,1.2)),((.8,0,.25),(2.4,.4,.5))])
@reg
def post_lantern():
    """bridge / stair pier with a crocketed cap, 0.9 m square, 3.1 m high"""
    mb=MB(93); 
    for s,a,b,m in((1.0,0,.28,'stone'),(.86,.28,.42,'stone'),(.72,.42,1.25,'stone'),(.92,1.25,1.42,'stone')): mb.block((0,0,(a+b)/2),(s,s,b-a),m,.035,.006,skip=('-z',),chip=.3)
    pinnacle(mb,(0,0,1.40),.56,.55,1.15); piece('post_lantern',mb,[((0,0,.72),(.92,.92,1.44)),((0,0,2.),(.5,.5,1.2))])
@reg
def bridge_span():
    """12 m bridge span, 6 m wide; origin = deck centre, deck at y=0, pointed arch crown 1.2 m under the deck, springing 8.3 m down"""
    mb=MB(94); W=9.6; k=.76; sp=-8.3; a=np.array(arch_pts(W,sp,9,k)); o=off2(a,.62); hw=3.; O=[(-6,sp)]+[tuple(q) for q in o]+[(6,sp),(6,-.12),(-6,-.12)]
    mb.panel(O,[],-hw,'block',1.1,True,.02,1.); mb.panel(O,[],hw,'block',1.1,False,.02,2.)
    for f in(True,False): arch_sweep(mb,a,[(0,hw),(0,.10),(.05,.03),(.12,-.05),(.50,-.05),(.55,-.13),(.66,-.13),(.72,0)] if f else [(0,hw),(0,.10),(.05,.03),(.12,-.05),(.50,-.05),(.55,-.13),(.66,-.13),(.72,0)],-hw if f else hw,f); hm(mb,-6,6,-hw if f else hw,-.62,[(0,0),(.10,.06),(.16,.14),(.20,.34),(.26,.42),(.26,.60),(0,.61)],front=f)
    for x,s in((-6,-1),(6,1)): mb.poly([(x,-hw,sp),(x,hw,sp),(x,hw,-.12),(x,-hw,-.12)][::s],'block')
    m=MB(95); flags(m,-6,6,-hw,hw,th=.20,jit=1.6,row=(.7,1.1),lens=(.8,1.6)); mb.merge(m); mb.poly([(-6,-hw,-.09),(6,-hw,-.09),(6,hw,-.09),(-6,hw,-.09)],'mud'); proud(mb,8,-5.8,5.8,-3.4,-1.,-hw,[[tuple(q) for q in off2(a,.9)]],size=(.4,.8))
    piece('bridge_span',mb,[((0,0,-.5),(12,6,1.)),np.array([(-6,y,z) for y in(-3,3) for z in(-8.3,-.6)]+[(-4.8,y,-8.3) for y in(-3,3)]+[(-3.2,y,-3.6) for y in(-3,3)]+[(-1.,y,-1.2) for y in(-3,3)]),np.array([(6,y,z) for y in(-3,3) for z in(-8.3,-.6)]+[(4.8,y,-8.3) for y in(-3,3)]+[(3.2,y,-3.6) for y in(-3,3)]+[(1.,y,-1.2) for y in(-3,3)])],ground=False,grime_h=3.,rays=28)
@reg
def bridge_pier():
    """pier between spans: 2.4 m along the bridge, 7.6 m across with cutwaters, from y=0 (deck) down to -26 m; niche buttress + refuge bay"""
    mb=MB(96); 
    def hexa(l,w,c): return [(-l,-w),(0,-w-c),(l,-w),(l,w),(0,w+c),(-l,w)]
    def ex(p0,z0,p1,z1,mat='block',st=1.6):
        n=max(1,int((z1-z0)/st)); 
        for i in range(6):
            a0,b0,a1,b1=np.array(p0[i]),np.array(p0[(i+1)%6]),np.array(p1[i]),np.array(p1[(i+1)%6]); L=np.linalg.norm(b0-a0); kx=max(1,int(L/1.5)); P=np.zeros((kx+1,n+1,3))
            for u in range(kx+1):
                for v in range(n+1): q0=a0+(b0-a0)*u/kx; q1=a1+(b1-a1)*u/kx; q=q0+(q1-q0)*v/n; P[u,v]=(*q,z0+(z1-z0)*v/n)
            uv=np.zeros((kx+1,n+1,2)); uv[...,0]=np.linspace(0,L,kx+1)[:,None]+i*1.3; uv[...,1]=-P[...,2]; mb.grid(P,uv/TILE[mat],mat)
    A=hexa(1.75,3.3,1.7); B=hexa(1.5,3.1,1.4); C=hexa(1.25,3.0,1.0); ex(A,-26,A,-18); ex(A,-18,B,-17.2,'stone'); ex(B,-17.2,B,-9.6); ex(B,-9.6,C,-8.8,'stone'); ex(C,-8.8,C,-1.2); D=hexa(1.45,3.05,1.35); ex(C,-1.2,D,-.75,'stone'); ex(D,-.75,D,-.0,'stone'); b=mb.verts([(x,y,0.) for x,y in D]); mb.face(range(b,b+6),np.array(D)/4,'slab')
    piece('bridge_pier',mb,[np.array([(x,y,z) for x,y in D for z in(-1,0)]),np.array([(x,y,z) for x,y in C for z in(-9,-1)]),np.array([(x,y,z) for x,y in A for z in(-26,-9)])],ground=False,grime_h=8.)
@reg
def bridge_ruin():
    """broken-off half span (6 m) for vistas: deck ends in the air at +X"""
    mb=MB(97); r=mb.rng; W=9.6; k=.76; sp=-8.3; a=np.array(arch_pts(W,sp,9,k)); hw=3.; c=6; up=a[:c]; o=off2(a,.62)[:c]; T=jag((o[-1][0],o[-1][1]+.4),(1.2+o[-1][0],-.12),r,.42)[:-1]; O=[(-6,sp)]+[tuple(q) for q in o]+[(o[-1][0]+.1,o[-1][1]+.42),(o[-1][0]+.7,o[-1][1]+.84),(o[-1][0]+.7,-1.2),(o[-1][0]+1.5,-1.2),(o[-1][0]+1.5,-.12),(-6,-.12)]; n=len(O)
    solid(mb,O,6.,'block',broken=range(c+0,n-2),stones=False)
    for f in(True,False): arch_sweep(mb,up,[(0,hw),(0,.10),(.05,.03),(.12,-.05),(.50,-.05),(.55,-.13),(.66,-.13),(.72,0)],-hw if f else hw,f); hm(mb,-6,o[-1][0]+.9,-hw if f else hw,-.62,[(0,0),(.10,.06),(.16,.14),(.20,.34),(.26,.42),(.26,.60),(0,.61)],front=f)
    xe=o[-1][0]+1.5; m=MB(98); flags(m,-6,xe,-hw,hw,th=.24,jit=2.5,skip=lambda x,y: x>xe-1.1+.6*n3((y,2,0),.7),bottom=True); mb.merge(m); piece('bridge_ruin',mb,[((-3.3,0,-.5),(5.4,6,1.)),np.array([(-6,y,z) for y in(-3,3) for z in(-8.3,-.6)]+[(-4.8,y,-8.3) for y in(-3,3)]+[(-3.2,y,-3.6) for y in(-3,3)]+[(-1.6,y,-1.2) for y in(-3,3)])],ground=False,grime_h=3.)
# ---------------- cathedral west front ----------------
def lancet_face(mb,w,z0,z1,y,wins,back=False,mat='wall',hood=True,step=1.6,inner=None):
    """panel with moulded lancets [(x,W,sill,spring,open)]"""
    H=[]
    for x,W,si,sp,op in wins:
        p=jamb_path(W,si,sp,5,1.,3.,x); d=.55; arch_sweep(mb,p,[(a*.8,b/.62*d) for a,b in JLO],y,True,chip=.0); q=off2(p,.48); H.append([tuple(v) for v in q]+[(x+W/2+.48,si-.3),(x-W/2-.48,si-.3)]); 
        if hood: m=q[:,1]>=sp-.01; arch_sweep(mb,q[m],[(0,0),(0,-.12),(.10,-.20),(.20,-.12),(.22,0)],y,True,chip=0)
        P=np.array([[(x-W/2-.5+(W+1)*i,yy,zz) for yy,zz in((y,si-.36),(y-.14,si-.32),(y-.14,si-.2),(y+d,si+.02))] for i in range(2)]); mb.grid(P,np.stack([P[...,0],-P[...,2]],-1)/2,'stone')
        arch_sweep(mb,np.array([(x,si),(x,sp+W*.45)]),bar4(.09,.14),y+d*.7,True,pclosed=True)
        for q_ in(-1,1): arch_sweep(mb,np.array(arch_pts(W/2,sp,3,1.,x+q_*W/4)),bar4(.08,.13),y+d*.7,True,pclosed=True)
        if not op: a=[tuple(v) for v in p]; mb.panel(a[::-1],[],y+d*.8,'glass',3.,True)
    mb.panel([(-w/2,z0),(w/2,z0),(w/2,z1),(-w/2,z1)],H,y,mat,step,True,.0)
    if back: mb.panel([(-w/2,z0),(w/2,z0),(w/2,z1),(-w/2,z1)],H,y+.6,mat,step*1.5,False,.0)
def cath_tower(seed,broken=False,w=11.):
    CHEAP[0]=1; mb=MB(seed); r=mb.rng; h=w/2; top=43. if not broken else 36.
    for k in range(4):
        m=MB(seed+k+1); lancet_face(m,w,0,14,-h,[(0,3.2,4.6,9.0,False)]); hm(m,-h,h,-h,0,[(a*1.8,b*1.5) for a,b in PLINTH],chip=0,step=3.); hm(m,-h,h,-h,13.4,[(a*1.6,b*1.5) for a,b in STRING],SROWS,chip=0,step=3.)
        lancet_face(m,w,14,26.5,-h,[(-1.9,1.9,16.3,21.6,False),(1.9,1.9,16.3,21.6,False)]); hm(m,-h,h,-h,26.,[(a*1.6,b*1.5) for a,b in STRING],SROWS,chip=0,step=3.)
        if not broken: lancet_face(m,w,26.5,43,-h,[(-1.95,2.3,28.2,36.2,True),(1.95,2.3,28.2,36.2,True)],back=True); hm(m,-h,h,-h,41.9,[(a*1.5,b*1.3) for a,b in CORN],CROWS,chip=0,step=3.)
        else:
            z0=[39.5,37.,33.,35.][k]; z1=[37.,33.,35.,39.5][k]; T=jag((h,z1),(-h,z0),r,.8,(.9,1.8)); O=[(-h,26.5),(h,26.5)]+T; H=[]
            for x in(-1.95,1.95):
                p=jamb_path(2.3,28.2,32.2,4,1.,3.,x); 
                if p[:,1].max()<min(z0,z1)-1: arch_sweep(m,p,[(a*.8,b/.62*.55) for a,b in JLO],-h,True,chip=0); H.append([tuple(v) for v in off2(p,.48)]+[(x+1.63,27.9),(x-1.63,27.9)])
            m.panel(O,H,-h,'wall',1.6,True,0.); m.panel(O,H,-h+.6,'rubble',2.4,False,0.)
            for a,b in zip(O[1:],O[2:]):
                a,b=np.array(a),np.array(b); L=np.linalg.norm(b-a); m.poly([(a[0],-h,a[1]),(b[0],-h,b[1]),(b[0],-h+.6,b[1]),(a[0],-h+.6,a[1])][::-1],'rubble') if L>1e-6 and a[1]>26.6 else None
            for a,b in zip(O[2:],O[3:]):
                if abs(a[1]-b[1])<1e-6 and r.random()<.8: ww=abs(a[0]-b[0]); m.block(((a[0]+b[0])/2,-h+.3,a[1]+.35),(ww*r.uniform(.5,.9),.7,r.uniform(.4,.9)),'stone',.08,.05,chip=.6)
        # angle buttresses
        for s in(-1,1):
            b=MB(seed+9); slope_box(b,-.8,.8,0,-2.6,0,13.,15.,step=3.); slope_box(b,-.7,.7,0,-1.9,13,25.5,27.2,step=3.); slope_box(b,-.6,.6,0,-1.2,25.5,38. if not broken else 31,39.5 if not broken else 32.4,step=3.)
            m.merge(b,t=(s*(h-.85),-h,0))
            if not(broken): g=MB(seed+5); pinnacle(g,(0,0,0),1.0,1.3,3.4,crock=True); m.merge(g,t=(s*(h-.85),-h-2.0,13.6)); m.merge(g,t=(s*(h-.85),-h-1.4,26.2),k=.8)
        mb.merge(m,R=rotz(math.pi/2*k))
    if not broken:
        for sx in(-1,1):
            for sy in(-1,1): pinnacle(mb,(sx*(h-.5),sy*(h-.5),42.6),1.7,3.0,7.2)
        R0=h*.88; zt=73.; b=mb.verts([(R0*math.cos(math.pi/8+math.pi/4*i),R0*math.sin(math.pi/8+math.pi/4*i),43.2) for i in range(8)]+[(0,0,zt)]); s=2*R0*math.sin(math.pi/8)
        for i in range(8): mb.face([b+i,b+(i+1)%8,b+8],[(0,0),(s/3,0),(s/6,-(zt-43)/3)],'roof')
        mb.poly([(-h,-h,43),(h,-h,43),(h,h,43),(-h,h,43)],'stone')
        for i in range(8):
            a=math.pi/8+math.pi/4*i; e=V(math.cos(a),math.sin(a),0); L=[e*R0*1.01*(1-t)+V(0,0,43.2+(zt-43.2)*t) for t in(0,.5,1)]; mb.tube(np.array(L),[.24,.2,.1],5,'stone')
            for k in range(1,17): t=k/17; crocket(mb,e*R0*(1-t)*1.03+V(0,0,43.2+(zt-43.2)*t),e,.62-.25*t)
        finial(mb,(0,0,zt-.4),2.4)
        for k in range(4):   # lucarnes
            m=MB(3); g=np.array([(-1.15,46.8),(0,50.6),(1.15,46.8)]); m.panel([(-1.05,43.2),(1.05,43.2),(1.05,46.9),(0,50.4),(-1.05,46.9)],[],-R0*.98,'stone',2.); m.panel([(-.45,43.9),(.45,43.9)]+arch_pts(.9,46.,3,1.)[::-1],[],-R0*.98-.02,'iron',2.); m.sweep(np.stack([g[:,0],np.full(3,-R0*.98),g[:,1]],1),[(0,-.18),(.16,-.18),(.22,-.05),(.2,.5),(0,2.4)],'stone',up=(0,1,0),side=frames2d(g)); m.poly([(-1.05,-R0*.98,43.2),(-1.05,-R0*.98,46.9),(-1.05,-R0*.5,46.9),(-1.05,-R0*.8,43.2)],'stone'); m.poly([(1.05,-R0*.98,43.2),(1.05,-R0*.8,43.2),(1.05,-R0*.5,46.9),(1.05,-R0*.98,46.9)],'stone'); mb.merge(m,R=rotz(math.pi/2*k))
    else:
        for sx,sy in((-1,-1),(1,1)): mb.block((sx*(h-.6),sy*(h-.6),38.4),(1.5,1.5,3.6),'stone',.15,.08,chip=.8)
        for i in range(10): mb.block((r.uniform(-4,4),r.uniform(-4,4),26.9),r.uniform(.8,2.0,3),'stone',.15,.1,R=rotz(r.uniform(0,3)),chip=.8)
        mb.poly([(-h,-h,26.6),(h,-h,26.6),(h,h,26.6),(-h,h,26.6)],'rubble')
    CHEAP[0]=0; return mb
@reg
def front_tower_l(): mb=cath_tower(101); piece('front_tower_l',mb,[((0,0,22),(11,11,44)),((0,0,7),(12.6,16,14)),((0,0,7),(16,12.6,14))],rays=14,ao_dist=3.5,grime_h=6.)
@reg
def front_tower_r(): mb=cath_tower(121,True); piece('front_tower_r',mb,[((0,0,18),(11,11,36)),((0,0,7),(12.6,16,14)),((0,0,7),(16,12.6,14))],rays=14,ao_dist=3.5,grime_h=6.)
@reg
def front_center():
    """central wall of the west front between the towers, 16 m wide, 36 m to the gable; stands behind portal_main (its opening matches); rose tracery included"""
    mb=MB(131); y=1.05; X=8.; c=23.4; R0=4.3; N=32; a=np.array(jamb_path(5.6,0,5.2,9,1.,1.4)); O=[(-X,0)]+[tuple(q) for q in a]+[(X,0),(X,30.2),(0,36.4),(-X,30.2)]; Rz=[((R0+.95)*math.cos(t),c+(R0+.95)*math.sin(t)) for t in np.linspace(0,2*math.pi,N,endpoint=False)]
    mb.panel(O,[Rz],y,'wall',1.5,True,.0); mb.panel(O,[Rz],y+1.5,'wall',1.8,False,.0); arch_sweep(mb,a,[(0,1.5),(0,0),(.05,-.02)],y,True)
    th=np.linspace(0,2*math.pi,N,endpoint=False); A=np.stack([R0*np.cos(th),np.full(N,y),c+R0*np.sin(th)],1); S=np.stack([np.cos(th),0*th,np.sin(th)],1); pr=[(0,.9),(0,.55),(.10,.48),(.22,.46),(.28,.30),(.24,.18),(.40,.10),(.50,-.06),(.70,-.22),(.90,-.22),(1.0,0)]
    mb.sweep(A,pr,'stone',up=(0,1,0),side=S,closed=True,flip=True,chip=.02); mb.sweep(A+V(0,1.5,0),[(0,.62),(.2,.5),(.3,.2),(1.0,0)],'stone',up=(0,-1,0),side=S,closed=True)
    B=bar(.10,.18); yt=y+.8
    def cs(pts,closed=False,pr=B): p=np.array(pts); mb.sweep(np.stack([p[:,0],np.full(len(p),yt),p[:,1]],1),pr,'stone',up=(0,1,0),side=frames2d(p,closed),closed=closed,pclosed=True)
    cs([(.95*math.cos(t),c+.95*math.sin(t)) for t in np.linspace(0,2*math.pi,14,endpoint=False)],True); cs(foil(0,c,.86,.36,6,0,3),True,bar4(.05,.12)); n=12
    for i in range(n):
        t=2*math.pi*i/n; t2=t+2*math.pi/n; e=V(math.cos(t),math.sin(t)); e2=V(math.cos(t2),math.sin(t2)); m=(t+t2)/2; em=V(math.cos(m),math.sin(m)); lost=i in(2,3)
        if not lost or i==2: cs([e*.95+[0,c],e*3.1+[0,c]])
        if lost: continue
        r1=np.linalg.norm(e-e2)*3.1/2; cc=em*3.1*math.cos(math.pi/n); cs([(cc+[0,c])+r1*(math.cos(q)*V(em[1],-em[0])+math.sin(q)*em*1.2) for q in np.linspace(0,math.pi,6)]); cs([(em*3.62+[0,c])+.34*V(math.cos(q),math.sin(q)) for q in np.linspace(0,2*math.pi,7,endpoint=False)],True,bar4(.05,.12))
        if i not in(1,4,9): mb.panel([(rr*math.cos(aa),c+rr*math.sin(aa)) for rr,aa in((1.0,t+.04),(3.1,t+.02),(3.75,t+.14),(3.75,t2-.14),(3.1,t2-.02),(1.0,t2-.04))],[],yt+.05,'glass',2.5,True)
    mb.panel([(.9*math.cos(q),c+.9*math.sin(q)) for q in np.linspace(0,2*math.pi,14,endpoint=False)],[],yt+.05,'glass',3.,True)
    hm(mb,-X,X,y,17.1,[(p*1.6,q*1.5) for p,q in STRING],SROWS,chip=0,step=2.); hm(mb,-X,X,y,29.4,[(p*1.4,q*1.2) for p,q in CORN],CROWS,chip=0,step=2.)
    # gallery of niches under the gable
    for i in range(7): x=(i-3)*2.0; arch_sweep(mb,np.array(jamb_path(1.1,30.9,31.9+(3-abs(i-3))*.55,3,1.,2.,x)),[(0,0),(0,-.12),(.08,-.22),(.18,-.12),(.2,0)],y,True) if abs(i-3)<3 else None
    g=np.array([(-X-.2,30.0),(0,36.5),(X+.2,30.0)]); mb.sweep(np.stack([g[:,0],np.full(3,y+.75),g[:,1]],1),[(-.25,-.95),(.05,-1.25),(.35,-1.1),(.42,0),(.35,1.1),(-.1,.9)],'stone',up=(0,1,0),side=frames2d(g))
    for s in(-1,1):
        for t in np.linspace(.07,.93,10): crocket(mb,(s*X*(1-t),y-.3,30.1+6.4*t+.35),(s*.62,0,.78),.62)
    # inner face (seen from the nave): pilasters, triforium arcade, string courses
    yb=y+1.5
    for s in(-1,1): mb.block((s*7.35,yb+.22,14.9),(1.25,.62,29.8),'block',.06,0.,skip=('-y','-z')); mb.block((s*7.35,yb+.30,30.0),(1.5,.85,.5),'stone',.06,.01,skip=('-y',)); mb.block((s*7.35,yb+.30,.5),(1.5,.85,1.),'stone',.08,.01,skip=('-y','-z'))
    blind_arcade(mb,-6.6,6.6,8,12.0,16.6,yb,False)
    for z_,k_ in((11.55,1.5),(17.1,1.6),(29.0,1.4)): hm(mb,-6.7,6.7,yb,z_,[(p*k_,q*k_) for p,q in STRING],SROWS,front=False,chip=0,step=2.)
    finial(mb,(0,y+.3,36.7),2.2); piece('front_center',mb,[((-5.4,1.8,15),(5.2,1.5,30)),((5.4,1.8,15),(5.2,1.5,30)),((0,1.8,23),(5.6,1.5,25))],rays=20,ao_dist=3.,grime_h=5.)
