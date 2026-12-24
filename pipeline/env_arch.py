"""Modular gothic architecture. Run: blender -b --factory-startup --python env_arch.py -- [piece ...]"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from env_lib import *
REG={}
def reg(f): REG[f.__name__]=f; return f
# ---------------- shared details ----------------
def hm(mb,x0,x1,y,z,prof,rows=None,front=True,mat='stone',step=.9,chip=.02,caps=True):
    """horizontal moulding on a wall face; prof (projection, height), bottom -> top"""
    a,b=(x0,x1) if front else (x1,x0); return mb.sweep(np.array(dens_line((a,y,z),(b,y,z),step)),prof,mat,up=(0,0,1),rows=rows,chip=chip,caps=caps)
PLINTH=[(.34,0),(.34,.62),(.27,.70),(.27,.92),(.30,.95),(.30,1.0),(.24,1.05),(.12,1.12),(.06,1.2),(0,1.24)]
STRING=[(0,0),(.07,.05),(.16,.09),(.18,.15),(.12,.20),(.05,.22),(.05,.47),(.12,.50),(.22,.56),(.22,.62),(0,.80)]
SROWS=[None]*5+[('quatre',0,1)]+[None]*4
CORN=[(0,0),(.10,.06),(.14,.12),(.12,.18),(.16,.20),(.34,.56),(.46,.60),(.50,.68),(.50,.86),(.40,.92),(0,1.12)]
CROWS=[None]*4+[('leaf',0,1)]+[None]*5
COPE=[(0,0),(.08,.02),(.12,.06),(.12,.14),(.02,.24)]
def jamb_path(w,sill,spring,seg=8,k=1.,st=1.1,x0=0.):
    a=arch_pts(w,spring,seg,k,x0); L=[tuple(p) for p in dens_line((x0-w/2,sill),(x0-w/2,spring),st)][:-1]+a+[tuple(p) for p in dens_line((x0+w/2,spring),(x0+w/2,sill),st)][1:]; return np.array(L)
def arch_sweep(mb,p2,prof,y,front=True,mat='stone',rows=None,chip=.02,closed=False,pclosed=False,caps=False):
    """prof (a outward from the opening, b depth from the face plane y, + into the wall), order back -> front -> outward"""
    S=frames2d(p2,closed); P=np.stack([p2[:,0],np.full(len(p2),y),p2[:,1]],1); up=(0,1,0) if front else (0,-1,0)
    return mb.sweep(P,prof,mat,up=up,side=S,rows=rows,chip=chip,flip=not front,closed=closed,pclosed=pclosed,caps=caps)
def off2(p2,a,closed=False): S=frames2d(p2,closed); return p2+S[:,[0,2]]*a
JAMB=[(0,.62),(0,.50),(.05,.44),(.12,.44),(.17,.36),(.12,.29),(.20,.26),(.29,.24),(.34,.15),(.29,.08),(.38,.05),(.52,.03),(.58,0)]
def bar(w=.075,d=.12): return [(-w,-d*.35),(-w*.35,-d),(w*.35,-d),(w,-d*.35),(w,d*.35),(w*.35,d),(-w*.35,d),(-w,d*.35)]
def bar4(w=.05,d=.09): return [(-w,0),(0,-d),(w,0),(0,d)]
def foil(cx,cz,R,r,n,a0=0.,seg=5):
    """cusped multi-foil outline: n lobes radius r at distance R-r"""
    d=R-r; L=[]; h=math.pi/n; 
    # lobe half-angle until neighbouring circles meet
    y=d*math.sin(h); t=math.pi-math.acos(max(-1,min(1,-0.0))) if False else None
    m=d*math.cos(h)+math.sqrt(max(r*r-y*y,0)) if r>y else None
    half=math.acos(max(-1,min(1,((m*math.cos(h)-d)/r)))) if m else math.pi*.72
    for i in range(n):
        c=a0+2*math.pi*i/n
        for j in range(seg+1):
            t=c-half+2*half*j/seg; L.append((cx+d*math.cos(c)+r*math.cos(t),cz+d*math.sin(c)+r*math.sin(t)))
    return np.array(L)
def column_shaft(mb,x,y,z0,z1,r=.09,seg=8,cap=True,base=True,ang=(0,2*math.pi),mat='stone'):
    if base: mb.lathe([(r*1.9,z0),(r*1.9,z0+r*.9),(r*1.35,z0+r*1.5),(r*1.6,z0+r*2.1),(r,z0+r*2.8)],seg,mat,(x,y,0),ang=ang)
    zb=z0+(r*2.8 if base else 0); zc=z1-(r*4.2 if cap else 0); mb.lathe([(r,zb),(r*.98,(zb+zc)/2),(r,zc)],seg,mat,(x,y,0),ang=ang)
    if cap: mb.lathe([(r,zc),(r*1.25,zc+r*.25),(r*1.05,zc+r*.6),(r*1.35,zc+r*2.),(r*2.05,zc+r*3.),(r*2.15,zc+r*3.2),(r*2.15,zc+r*4.2)],seg,mat,(x,y,0),ang=ang)
def proud(mb,n,x0,x1,z0,z1,y,holes=(),front=True,mat='stone',size=(.45,.95),h=(.3,.42)):
    """individual ashlars standing slightly proud of (or eroded out of) the face"""
    r=mb.rng; done=[]
    for _ in range(n*6):
        if len(done)>=n: break
        w=r.uniform(*size); hh=r.uniform(*h); x=r.uniform(x0+w/2,x1-w/2); z=round(r.uniform(z0,z1)/.4)*.4+.2
        if any(inside((x+dx*w*.62,z+dz*hh*.7),H) for H in holes for dx in(-1,0,1) for dz in(-1,0,1)) or any(abs(x-a)<(w+c)/2+.05 and abs(z-b)<.42 for a,b,c in done): continue
        done.append((x,z,w)); d=r.uniform(.025,.07); mb.block((x,y+(-1 if front else 1)*(d/2-.05),z),(w,d+.1,hh),mat,.022,.008,skip=('+y' if front else '-y',),chip=.35)
def jag(p0,p1,rng,ch=.42,st=(.45,.95)):
    """stepped masonry break from p0 to p1 (x,z)"""
    x0,z0=p0; x1,z1=p1; d=1 if x1>x0 else -1; n=max(1,int(abs(x1-x0)/((st[0]+st[1])/2))); xs=np.sort(rng.uniform(.15,.85,n)+np.arange(n))/n*abs(x1-x0); L=[(x0,z0)]; z=z0
    for i,x in enumerate(xs):
        t=(x/abs(x1-x0)); g=z0+(z1-z0)*t+rng.normal(0,.45)*ch*1.6; nz=z0+round((g-z0)/ch)*ch
        if i==len(xs)-1: nz=z1
        X=x0+d*x; 
        if abs(nz-z)>1e-6: L+=[(X,z),(X,nz)]; z=nz
    L.append((x1,z)); return L
def solid(mb,outline,t,mat='wall',holes=(),broken=(),y0=0.,step=.9,amp=.012,cap='stone',stones=True,back=True,ends=True,coremat='rubble',uvoff=(0,0),ch=.42):
    """wall slab from a CCW (x,z) outline (seen from the front), centred on y0. broken: indices i of edges (i,i+1) that are ruined: rubble core + loose stones"""
    r=mb.rng; f,b=y0-t/2,y0+t/2; O=[tuple(map(float,p)) for p in outline]
    mb.panel(O,holes,f,mat,step,True,amp,r.random()*9,uvoff=uvoff)
    if back: mb.panel(O,holes,b,mat,step,False,amp,r.random()*9,uvoff=uvoff)
    n=len(O)
    for i in range(n):
        a,c=np.array(O[i]),np.array(O[(i+1)%n]); L=np.linalg.norm(c-a)
        if L<1e-6 or (a[1]<1e-6 and c[1]<1e-6): continue
        br=i in broken; vert=abs(c[0]-a[0])<1e-6
        if not br and vert and not ends: continue
        m=coremat if br else cap; k=max(1,int(L/.8)); ny=3 if br else 1; Q=np.zeros((k+1,ny+1,3))
        for u in range(k+1):
            for v in range(ny+1):
                p=a+(c-a)*u/k; y=f+(b-f)*v/ny; Q[u,v]=(p[0],y,p[1])
                if br and 0<v<ny: q=r.uniform(.02,.16); nn=np.array([-(c-a)[1],(c-a)[0]])/L; Q[u,v,0]+=nn[0]*(-q if vert else 0); Q[u,v,2]+=-q if not vert else 0
        uv=np.zeros((k+1,ny+1,2)); uv[...,0]=np.linspace(0,L,k+1)[:,None]/TILE[m]; uv[...,1]=np.linspace(0,t,ny+1)[None]/TILE[m]; mb.grid(Q,uv+r.random(2),m,flip=True)
        if br and stones:
            if not vert and c[0]<a[0]:        # top edge (CCW outline runs right -> left on top)
                x=c[0]+.02; 
                while x<a[0]-.18:
                    w=min(r.uniform(.42,.95),a[0]-x-.02)
                    if w<.2: break
                    if r.random()<.80:
                        for sg,sk in((-1,'+y'),(1,'-y')):
                            if r.random()<.82:
                                dd=t*r.uniform(.30,.42); hh=ch*r.uniform(.72,1.0); mb.block((x+w/2,(f+dd/2-.012) if sg<0 else (b-dd/2+.012),a[1]+hh/2-.012),(w-.02,dd,hh),'stone',.03,.016,R=rotz(r.normal(0,.03)),chip=.45,skip=('-z',))
                        if t>.9 and r.random()<.6: hh=ch*r.uniform(.4,.8); mb.block((x+w/2,y0+r.uniform(-.08,.08),a[1]+hh/2-.05),(w*.8,t*.34,hh),coremat,.05,.03,R=rotz(r.normal(0,.3)),chip=.6,skip=('-z',))
                    x+=w
            elif vert and L>.25 and r.random()<.75:   # toothing on the vertical break
                sg=1 if c[1]>a[1] else -1
                z=min(a[1],c[1])+ch/2
                while z<max(a[1],c[1])-.1:
                    if r.random()<.6:
                        w=r.uniform(.25,.5); s2=-1 if r.random()<.5 else 1; dd=t*.42
                        mb.block((a[0]+sg*(w/2-.12),y0+s2*(t/2-dd/2+.01),z),(w,dd,ch*.9),'stone',.03,.014,chip=.45)
                    z+=ch
    return O
def ccw(top,x0,x1,z0=0.):
    """close an outline whose top polyline runs from x1 (right) to x0 (left)"""
    return [(x0,z0),(x1,z0)]+top
def blind_arcade(mb,x0,x1,n,z0,z1,y,front=True):
    """shallow wall arcade: columnettes, pointed moulded arches"""
    w=(x1-x0)/n; sg=-1 if front else 1; r=.075; spring=z1-w*.80; yc=y+sg*.13
    for i in range(n+1): column_shaft(mb,x0+i*w,yc,z0,spring,r,5,ang=(-math.pi,0) if front else (0,math.pi))
    for i in range(n):
        a=arch_pts(w-.12,spring,5,.95,x0+(i+.5)*w); arch_sweep(mb,np.array(a),[(-.0,.0),(-.02,-.10),(.02,-.17),(.06,-.20),(.11,-.14),(.16,-.06),(.20,0)],y,front,chip=.012)
def tracery(mb,W,sill,spring,y=0.,broken=0,r=None,k=1.,glass=True):
    """two-light window with a cusped rose; broken 0 = whole, 1 = damaged"""
    s=W/2; r=mb.rng; rr=W/4; zc=spring+math.sqrt((W-rr)**2-(W/2)**2); H=[]; B=bar(.085,.14)
    def sw(p2,prof,closed=False): arch_sweep(mb,np.array(p2),prof,y,True,pclosed=True,closed=closed,chip=.02,caps=not closed)
    def sector(p,a0,a1):
        a=np.degrees(np.arctan2(p[:,1]-zc,p[:,0]))%360; return p[(a>=a0)&(a<=a1)]
    if broken: 
        sw(dens_line((0,sill),(0,sill+(spring-sill)*.46),1.2),B); mb.block((0,y,sill+(spring-sill)*.46+.07),(.17,.26,.22),'stone',.03,.02)
        a=arch_pts(s,spring,7,1.,-s/2); sw(a[:9],B); a=arch_pts(s,spring,7,1.,s/2); sw(a[9:],B)
        c=np.array([(rr*math.cos(t),zc+rr*math.sin(t)) for t in np.radians(np.linspace(20,215,14))]); sw(c,B)
        f=foil(0,zc,rr-.06,(rr-.06)*.46,6,math.pi/6,4); sw(sector(f,30,205),bar4(.045,.10))
    else:
        sw(dens_line((0,sill),(0,spring),1.2),B)
        for q in(-1,1): sw(arch_pts(s,spring,6,1.,q*s/2),B)
        sw([(rr*math.cos(t),zc+rr*math.sin(t)) for t in np.linspace(0,2*math.pi,20,endpoint=False)],B,True)
        sw(foil(0,zc,rr-.06,(rr-.06)*.46,6,math.pi/6,4),bar4(.045,.10),True)
        for q in(-1,1):           # trefoil cusps in the light heads + thin sub-mullion
            z=spring+s*.10; f=foil(q*s/2,spring+s*.30,s*.40,s*.21,3,math.pi/2,4); g=np.degrees(np.arctan2(f[:,1]-spring-s*.30,f[:,0]-q*s/2))%360; o=np.argsort((g+120)%360); f=f[o]; g=g[o]; sw(f[(g<=215)|(g>=325)],bar4(.045,.10)); sw(dens_line((q*s/2,sill),(q*s/2,spring+s*.06),1.6),bar4(.045,.09))
        for z in(sill+(spring-sill)*.5,): sw([(-W/2,z),(-s/2,z),(0,z),(s/2,z),(W/2,z)],bar4(.03,.05))
    if glass:
        for q in(-1,1):
            a=arch_pts(s-.05,spring,6,1.,q*s/2); lo=sill+(spring-sill)*r.uniform(.45,.75) if not broken else spring-.4
            x0,x1=q*s/2-s/2+.03,q*s/2+s/2-.03; bot=[(x0+(x1-x0)*i/5,lo+r.uniform(-.7,.5)) for i in range(6)]
            mb.panel(bot+a[::-1],[],y+.02,'glass',.9,True)
        if not broken: mb.panel([(rr*.93*math.cos(t),zc+rr*.93*math.sin(t)) for t in np.linspace(0,2*math.pi,18,endpoint=False)],[],y+.02,'glass',.9,True)
JLO=[(0,.62),(0,.44),(.12,.40),(.14,.27),(.29,.22),(.34,.06),(.58,0)]
def window(mb,W,sill,spring,t,front=True,back=True,hood=True,k=1.):
    """moulded opening on both faces; returns the wall hole polygon"""
    p=jamb_path(W,sill,spring,7,k); d=t/2; 
    for f in ([True] if front else [])+([False] if back else []):
        y=-d if f else d; arch_sweep(mb,p,[(a,b*d/.62) for a,b in (JAMB if f else JLO)],y,f)
        if hood: q=off2(p,.62); m=(q[:,1]>=spring-.01); arch_sweep(mb,q[m],[(0,0),(.0,-.10),(.05,-.17),(.12,-.17),(.18,-.08),(.20,0)],y,f)
    h=off2(p,.58); S=[tuple(x) for x in h]; 
    # sloped sill
    for f in(True,False):
        y=-d if f else d; sg=-1 if f else 1; x=W/2+.58; q=[(-x,y+sg*.10,sill-.38),(x,y+sg*.10,sill-.38),(x,y+sg*.10,sill-.30),(-x,y+sg*.10,sill-.30)]
        P=np.array([[(-x+2*x*i/6,yy,zz) for yy,zz in((y,sill-.42),(y+sg*.12,sill-.40),(y+sg*.14,sill-.30),(0,sill+.02))] for i in range(7)]); uv=np.stack([P[...,0],-P[...,2]+np.abs(P[...,1])],-1)/2.; mb.grid(P,uv,'stone',flip=not f)
    return S+[(W/2+.58,sill-.40),(-W/2-.58,sill-.40)]
BW,BH,BT=8.,16.,1.5
def cath_dress(mb,x0=-4.,x1=4.,top=True,arc=True,front=(True,False)):
    for f in front:
        y=-BT/2 if f else BT/2; hm(mb,x0,x1,y,0,PLINTH,front=f)
        if arc and f: blind_arcade(mb,x0+.55,x1-.55,int(round((x1-x0-1.1)/1.38)),1.24,4.1,y,f); hm(mb,x0,x1,y,4.25,STRING,SROWS,front=f)
        if top: hm(mb,x0,x1,y,BH-1.12,CORN,CROWS,front=f)
@reg
def cath_win():
    mb=MB(11); W=4.2; h=window(mb,W,5.7,10.2,BT); tracery(mb,W,5.7,10.2); O=ccw([(4,16),(-4,16)],-4,4); solid(mb,O,BT,holes=[h],ends=True); cath_dress(mb); proud(mb,7,-3.9,3.9,5.4,14.4,-.75,[h]); proud(mb,5,-3.9,3.9,5.4,14.4,.75,[h],False)
    piece('cath_win',mb,[((-3.05,0,8),(1.9,BT,16)),((3.05,0,8),(1.9,BT,16)),((0,0,2.65),(4.2,BT,5.3)),((0,0,15),(4.2,BT,2)),((0,0,.6),(8,2.1,1.2))])
@reg
def cath_win_b():
    mb=MB(12); W=4.2; h=window(mb,W,5.7,10.2,BT); tracery(mb,W,5.7,10.2,broken=1,glass=False); T=jag((4,14.7),(-4,16.4),mb.rng); O=ccw(T,-4,4); solid(mb,O,BT,holes=[h],broken=range(2,len(O)-1),ends=True); cath_dress(mb,top=False); proud(mb,6,-3.9,3.9,5.4,13.6,-.75,[h])
    piece('cath_win_b',mb,[((-3.05,0,7.5),(1.9,BT,15)),((3.05,0,7.3),(1.9,BT,14.6)),((0,0,2.65),(4.2,BT,5.3)),((0,0,14.3),(4.2,BT,1)),((0,0,.6),(8,2.1,1.2))])
@reg
def cath_wall():
    mb=MB(13); O=ccw([(4,16),(-4,16)],-4,4); solid(mb,O,BT,ends=True); cath_dress(mb); proud(mb,16,-3.9,3.9,5.4,14.4,-.75); proud(mb,8,-3.9,3.9,1.6,14.4,.75,front=False)
    # tall blind lancets on the upper wall
    for x in(-2.2,0,2.2):
        p=jamb_path(1.5,6.2,11.2+(.8 if x==0 else 0),6,1.,1.6,x)
        for f in(True,False): arch_sweep(mb,p,[(0,0),(0,-.06),(.05,-.12),(.12,-.12),(.17,-.05),(.18,0)],-.75 if f else .75,f)
    piece('cath_wall',mb,[((0,0,8),(8,BT,16)),((0,0,.6),(8,2.1,1.2))])
@reg
def cath_ruin_a():
    """tall jagged remnant with half a window: left pier high, arch stump springing into the void"""
    mb=MB(14); W=4.2; sp=10.2; r=mb.rng; p=jamb_path(W,5.7,sp,9,1.); k=[i for i,q in enumerate(p) if q[1]>=sp][0]; up=p[:k+7]; tip=up[-1]; o=off2(p,.58); a=o[:k+7]
    d=BT/2; J=[(x,b*d/.62) for x,b in JAMB]
    for f in(True,False): arch_sweep(mb,up,J,-d if f else d,f); arch_sweep(mb,off2(p,.62)[k:k+6],[(0,0),(.0,-.10),(.05,-.17),(.12,-.17),(.18,-.08),(.20,0)],-d if f else d,f)
    top=jag((a[-1][0],a[-1][1]+.84),(-4,15.6),r); O=[(-4,0),(-W/2-.58,0),(-W/2-.58,5.3)]+[tuple(q) for q in a]+top; b=[len(O)-len(top)-1]+list(range(len(O)-len(top),len(O)-1)); solid(mb,O,BT,broken=b,ends=True)
    tr=jag((4,8.0),(W/2+.58,9.9),r); O=[(W/2+.58,0),(4,0)]+tr; solid(mb,O,BT,broken=range(2,len(O)-1),ends=True)
    q=p[::-1]; q=q[q[:,1]<=9.4][::-1]; q=q[q[:,0]>0]
    for f in(True,False): arch_sweep(mb,q,J,-d if f else d,f)
    zs=jag((W/2+.58,5.32),(-W/2-.58,5.32),r,.3); O=[(-W/2-.58,0),(W/2+.58,0)]+zs; solid(mb,O,BT,broken=range(2,len(O)-1),ends=True); cath_dress(mb,top=False); proud(mb,5,-3.9,-2.8,5.4,13,-.75)
    for x,z in((-1.05,5.6),(0,5.6)): mb.block((x,0,z+.3),(.17,.26,.9 if x else .5),'stone',.03,.03,R=rotx(.03))
    piece('cath_ruin_a',mb,[((-3.35,0,7.4),(1.3,BT,14.8)),((3.35,0,4.1),(1.3,BT,8.2)),((0,0,2.6),(5.4,BT,5.2)),((0,0,.6),(8,2.1,1.2))])
@reg
def cath_ruin_b():
    """collapsed bay: falls from 11 m to 2 m"""
    mb=MB(15); T=jag((4,2.1),(1.2,4.9),mb.rng)[:-1]+jag((1.2,4.9),(-1.4,8.4),mb.rng)[:-1]+jag((-1.4,8.4),(-4,11.8),mb.rng); O=ccw(T,-4,4); solid(mb,O,BT,broken=range(2,len(O)-1),ends=True); 
    for f in(True,False):
        y=-.75 if f else .75; hm(mb,-4,4,y,0,PLINTH,front=f); hm(mb,-4,.7,y,4.25,STRING,SROWS,front=f,caps=True)
    blind_arcade(mb,-3.45,.69,3,1.24,4.1,-.75); proud(mb,10,-3.9,-.6,5.4,8.0,-.75); proud(mb,8,-3.9,2.,1.5,4,.75,front=False)
    piece('cath_ruin_b',mb,[((-2.7,0,4.6),(2.6,BT,9.2)),((-.1,0,2.9),(2.6,BT,5.8)),((2.6,0,1.4),(2.8,BT,2.8)),((0,0,.6),(8,2.1,1.2))])
# ---------------- columns ----------------
def cluster(r0,rs,d,n=8,seg=5,rot=0.):
    """radial outline of a compound pier"""
    m=n*seg; L=[]
    for i in range(m):
        t=2*math.pi*(i+.5)/m; R=r0
        for k in range(n):
            a=t-2*math.pi*k/n-rot; q=rs*rs-(d*math.sin(a))**2
            if q>0 and math.cos(a)>0: R=max(R,d*math.cos(a)+math.sqrt(q))
        L.append((R*math.cos(t),R*math.sin(t)))
    return np.array(L)
def octo(r,m=40):
    L=[]
    for i in range(m): t=2*math.pi*(i+.5)/m; a=(t+math.pi/8)%(math.pi/4)-math.pi/8; R=r*math.cos(math.pi/8)/math.cos(a); L.append((R*math.cos(t),R*math.sin(t)))
    return np.array(L)
def rings(mb,sec,mat='stone',c=(0,0,0),rows=None,R=None,cap1=False,cap0=False,off=None,wob=.0):
    """stack of (outline (m,2), z) sections -> skin"""
    m=len(sec[0][0]); P=np.array([[(x,y,z) for x,y in o] for o,z in sec]).transpose(1,0,2)
    if wob:
        for i in range(P.shape[0]):
            for j in range(1,P.shape[1]-1): q=P[i,j]; e=n3(q,1.6,2.)*wob; P[i,j,:2]*=1+e
    per=np.linalg.norm(np.diff(np.vstack([sec[0][0],sec[0][0][:1]]),axis=0),axis=1).sum(); u=np.linspace(0,max(1,round(per/TILE[mat])),m+1); z=[0]
    for j in range(1,len(sec)): z.append(z[-1]+math.hypot(sec[j][1]-sec[j-1][1],np.linalg.norm(sec[j][0][0])-np.linalg.norm(sec[j-1][0][0])))
    Q=P if R is None else P@np.asarray(R).T; b=mb.verts((Q+np.asarray(c,float)).reshape(-1,3)); K=len(sec); o=mb.rng.random(2) if off is None else off
    for j in range(K-1):
        rw=rows[j] if rows else None
        for i in range(m):
            i2=(i+1)%m; q=[b+i*K+j,b+i2*K+j,b+i2*K+j+1,b+i*K+j+1]
            if rw: a0,a1=TR[rw]; up=np.linspace(0,max(1,round(per/2*2))/2,m+1); uv=[(up[i],a1),(up[i+1],a1),(up[i+1],a0),(up[i],a0)]; mb.face(q,uv,'trim')
            else: t=TILE[mat]; uv=np.array([(u[i],-z[j]/t),(u[i+1],-z[j]/t),(u[i+1],-z[j+1]/t),(u[i],-z[j+1]/t)])+o; mb.face(q,uv,mat)
    for fl,j in((cap0,0),(cap1,K-1)):
        if fl:
            ct=mb.verts((np.append(sec[j][0].mean(0),sec[j][1]+(.0 if j==0 else mb.rng.uniform(-.1,.05)))@(np.eye(3) if R is None else np.asarray(R).T)+np.asarray(c,float))[None])
            for i in range(m):
                i2=(i+1)%m; q=[ct,b+i*K+j,b+i2*K+j]; uv=[(0,0),sec[j][0][i]/TILE['rubble'],sec[j][0][i2]/TILE['rubble']]; mb.face(q if j else q[::-1],uv if j else uv[::-1],'stone' if j==0 else 'rubble')
    return P
def pier_base(mb,r=1.,c=(0,0,0)):
    O=lambda k:octo(1.32*r*k); C=cluster(.66*r,.20*r,.78*r); T=lambda k:C*(1+(k-1)) ; z=0
    rings(mb,[(O(1.),0),(O(1.),.55*r),(O(.96),.62*r),(O(.90),.66*r),(O(.90),.98*r),(O(.86),1.04*r),(C*1.16,1.08*r),(C*1.20,1.16*r),(C*1.16,1.24*r),(C*1.05,1.28*r),(C*1.09,1.35*r),(C*1.0,1.42*r)],'stone',c); return 1.42*r
def drums(mb,r,z0,z1,c=(0,0,0),dh=1.55,broken=False,R=None):
    """shaft of slightly shifted drums; joints are real grooves"""
    C=cluster(.66*r,.20*r,.78*r); z=z0; n=max(1,round((z1-z0)/dh)); h=(z1-z0)/n; g=.018
    for i in range(n):
        o=mb.rng.normal(0,.010,2) if i else np.zeros(2); a=z0+i*h; b=a+h; last=i==n-1
        if last and broken:
            m=len(C); sd=mb.rng.random()*9; cut=np.array([b-h*.55+h*.42*n3((x*.9,y*.9,0),1.,sd)+h*.12*n3((x*3.5,y*3.5,1),1.,sd)+.38*(x/r) for x,y in C]); P=[(C*.985+o,a),(C+o,a+g),(C*1.0+o,a+h*.12)]; ph=rings(mb,P,'stone',c,R=R)
            K=2; Q=np.zeros((m,3,3)); 
            for j in range(m): Q[j,0]=(*(C[j]+o),a+h*.12); Q[j,1]=(*(C[j]+o),(a+h*.12+cut[j])/2); Q[j,2]=(*(C[j]*.97+o),cut[j])
            u=np.linspace(0,3,m+1); uv=np.zeros((m+1,3,2)); uv[...,0]=u[:,None]; uv[:-1,:,1]=-Q[...,2]/2; uv[-1,:,1]=uv[0,:,1]; QQ=(Q if R is None else Q@np.asarray(R).T)+np.asarray(c,float); mb.grid(QQ,uv,'stone',close_u=True)
            # fractured top: two inner rings with relief
            I1=np.array([(C[j,0]*.62+o[0],C[j,1]*.62+o[1],cut[j]*.8+cut.mean()*.2+mb.rng.normal(-.06,.05)) for j in range(0,m,2)]); top=Q[:,2]; M=m//2; T=(I1 if R is None else I1@np.asarray(R).T)+np.asarray(c,float); TT=QQ[:,2]; b1=mb.verts(TT); b2=mb.verts(T); ce=I1.mean(0)-np.array([0,0,.08]); bc=mb.verts(((ce if R is None else ce@np.asarray(R).T)+np.asarray(c,float))[None]); U=lambda q:np.array(q)[:2]/2
            for j in range(M):
                a0,a1,a2=2*j,2*j+1,(2*j+2)%m; j2=(j+1)%M; mb.face([b1+a0,b1+a1,b2+j],[U(top[a0]),U(top[a1]),U(I1[j])],'stone',.6); mb.face([b1+a1,b1+a2,b2+j2,b2+j],[U(top[a1]),U(top[a2]),U(I1[j2]),U(I1[j])],'stone',.6); mb.face([b2+j,b2+j2,bc],[U(I1[j]),U(I1[j2]),U(ce)],'stone',.3)
        else: rings(mb,[(C*.983+o,a),(C+o,a+g),(C+o,b-g),(C*.983+o,b)],'stone',c,R=R,wob=.01)
def capital(mb,r,z,c=(0,0,0),R=None,leaves=True):
    C=cluster(.66*r,.20*r,.78*r); O=octo(1.34*r); mix=lambda t:C*(1-t)+O*t*.98
    rings(mb,[(C*1.0,z),(C*1.09,z+.05*r),(C*1.09,z+.11*r),(C*1.0,z+.16*r),(C*1.02,z+.30*r),(mix(.25),z+.62*r),(mix(.62),z+.92*r),(O*.93,z+1.0*r),(O*.93,z+1.04*r),(O*1.02,z+1.08*r),(O*1.02,z+1.30*r),(O*.97,z+1.36*r)],'stone',c,R=R,rows=[None]*4+['leaf',None]+[None]*5,cap1=True)
    if leaves:       # curled stiff-leaf crockets
        for i in range(16):
            a=2*math.pi*(i+.5)/16; lo=i%2; zz=z+(.42 if lo else .60)*r; rr=(.98 if lo else 1.03)*r; w=.17*r; L=[(rr-.13*r,-.22*r),(rr-.02*r,-.05*r),(rr+.10*r,.10*r),(rr+.20*r,.15*r),(rr+.22*r,.06*r),(rr+.15*r,.03*r)]; W=[.8,1.,.95,.65,.42,.15]; P=np.zeros((6,3,3))
            for j,((q,dz),ww) in enumerate(zip(L,W)):
                for k in range(3): s=(k-1)*w*ww; P[j,k]=(q-(.035*r if k!=1 else 0),s,dz)
            P=P@rotz(a).T; P[...,2]+=zz; P=P if R is None else P@np.asarray(R).T; uv=np.zeros((6,3,2)); uv[...,0]=np.arange(3)*.04+.1*i; uv[...,1]=.38+np.arange(6)[:,None]*.02
            mb.grid(P+np.asarray(c,float),uv,'stone',flip=True)
    return z+1.36*r
@reg
def col_whole():
    mb=MB(21); z=pier_base(mb); drums(mb,1.,z,10.64); capital(mb,1.,10.64); piece('col_whole',mb,[((0,0,.6),(2.4,2.4,1.2)),((0,0,6),(1.75,1.75,12)),((0,0,6),(1.75,1.75,12),math.pi/4)])
@reg
def col_broken_a():
    mb=MB(22); z=pier_base(mb); drums(mb,1.,z,7.4,broken=True); piece('col_broken_a',mb,[((0,0,.6),(2.4,2.4,1.2)),((0,0,3.4),(1.75,1.75,6.8)),((0,0,3.4),(1.75,1.75,6.8),math.pi/4)])
@reg
def col_broken_b():
    mb=MB(23); z=pier_base(mb); drums(mb,1.,z,3.5,broken=True); r=mb.rng
    for i in range(5): a=r.uniform(0,6.28); mb.block((1.5*math.cos(a),1.5*math.sin(a),.12),r.uniform(.25,.55,3),'stone',.05,.04,R=rotz(a)@rotx(r.uniform(-.4,.4)),chip=.6)
    piece('col_broken_b',mb,[((0,0,.6),(2.4,2.4,1.2)),((0,0,1.5),(1.75,1.75,3.0)),((0,0,1.5),(1.75,1.75,3.0),math.pi/4)])
@reg
def col_base(): mb=MB(24); z=pier_base(mb); drums(mb,1.,z,2.1,broken=True,dh=.7); piece('col_base',mb,[((0,0,.6),(2.4,2.4,1.2)),((0,0,.8),(1.7,1.7,1.6))])
@reg
def col_capital():
    """fallen capital lying on its side"""
    mb=MB(25); R=rotz(.5)@roty(1.93); capital(mb,1.,0,(0,0,1.02),R=R); C=cluster(.66,.20,.78); rings(mb,[(C*.93,-.22),(C,-.1),(C,0)],'stone',(0,0,1.02),R=R,cap0=True); p=mb.pts(); mb.P=[p-np.array([0,0,p[:,2].min()+.12])]
    p=mb.pts(); piece('col_capital',mb,[p[p[:,2]>0][::7]])
@reg
def col_drums():
    """fallen shaft: three drums rolled apart + shards"""
    mb=MB(26); r=mb.rng; C=cluster(.66,.20,.78); cols=[]
    for x,y,a,h,t in((-1.9,0,.12,1.5,1.571),(.15,.25,.42,1.5,1.55),(2.1,-.35,1.2,1.15,1.62)):
        R=rotz(a)@roty(t)@rotz(r.uniform(0,6)); m=MB(int(r.integers(99))); rings(m,[(C*.96,-h/2),(C,-h/2+.04),(C,0),(C,h/2-.05),(C*.95,h/2)],'stone',(0,0,0),R=R,cap0=True,cap1=True,wob=.03); p=m.pts(); d=np.array([x,y,-p[:,2].min()-.07]); mb.merge(m,t=d); q=p[::5]+d; cols.append(q[q[:,2]>-.05])
    for i in range(9): x=r.uniform(-3,3); y=r.uniform(-1.6,1.6); s=r.uniform(.14,.42,3); mb.block((x,y,s[2]*.3),s,'stone',.04,.04,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.5,.5)),chip=.7)
    piece('col_drums',mb,cols)
@reg
def col_respond():
    """half pier: hides bay seams on the nave wall, carries vault springers"""
    mb=MB(27); C=cluster(.42,.15,.52); H=C[np.arange(len(C))]; z=0; k=1.
    for yy in(0,):
        rings(mb,[(octo(.95),0),(octo(.95),.75),(octo(.86),.84),(octo(.86),1.1),(C*1.2,1.2),(C*1.24,1.28),(C*1.05,1.36),(C,1.44),(C,4.),(C*1.1,4.3),(C*1.14,4.42),(C*1.1,4.55),(C,4.7),(C,7.7),(C,10.6)],'stone',(0,-.75,0)); 
    m=MB(28); capital(m,.68,10.6); mb.merge(m,t=(0,-.75,0)); piece('col_respond',mb,[((0,-.75,5.8),(1.2,1.2,11.6)),((0,-.75,.55),(1.7,1.7,1.1))])
if __name__=='__main__':
    want=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for f in (__import__('glob').glob(HERE+'/env_arch_*.py')): exec(compile(open(f,encoding='utf8').read(),f,'exec'),globals())
    import time
    for k in (want or REG):
        ks=[x for x in REG if x.startswith(k[:-1])] if k.endswith('*') else [k]
        for x in ks:
            t=time.time()
            try: REG[x]()
            except Exception as e: import traceback; print('FAIL',x); traceback.print_exc()
            print('  t',x,round(time.time()-t,1),flush=True)
