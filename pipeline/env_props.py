"""Own props of the world kit. blender -b --factory-startup --python env_props.py -- [name ...]"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from env_lib import *
exec(compile(open(HERE+'/env_arch.py',encoding='utf8').read().split("if __name__=='__main__':")[0],'env_arch.py','exec'),globals())
exec(compile(open(HERE+'/env_arch_b.py',encoding='utf8').read(),'env_arch_b.py','exec'),globals())
REG.clear()
MATS.update(ember=dict(tex='coal',emit=(1,1,1),emit_tex='coal_e'),wax=dict(notex=1,color=(.60,.47,.30,1),rough=.45),banner=dict(alpha='MASK',double=True),grassblade=dict(notex=1,color=(1,1,1,1),rough=.9,double=True),leather=dict(notex=1,color=(.045,.030,.022,1),rough=.75))
TILE.update(ember=.8,wax=1.,leather=1.,banner=1.,grassblade=1.)
def P(name,mb,cols=(),nodes=(),**kw):
    """like piece(), plus extra nodes: (name, mb|None, t author, parent) - None = empty marker"""
    g=GLB(); sd=(seed_of(name)%97)/7.; g.add(name,finish(mb,seed=sd,**kw))
    for nm,m,t,par in nodes: g.add(nm,finish(m,seed=sd+1,**{**kw,'ground':False}) if m else None,t=(t[0],t[2],-t[1]),parent=par)
    for k,c in enumerate(cols): g.col_hull(name,c,k) if isinstance(c,np.ndarray) else g.col_box(name,c[0],c[1],k,Rz=c[2] if len(c)>2 else 0.)
    g.save(ENV+name+'.glb')
def loose(mb,n,rx,ry,smin=.12,smax=.4,z=0.,mat='stone',hole=0.):
    r=mb.rng
    for _ in range(n):
        a=r.uniform(0,6.283); q=math.sqrt(r.uniform(hole**2,1)); s=r.uniform(smin,smax)*r.uniform(.6,1.2,3); mb.block((q*rx*math.cos(a),q*ry*math.sin(a),z+s[2]*.25),s,mat,.04,.03,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.5,.5))@roty(r.uniform(-.4,.4)),chip=.6)
def mound(mb,rx,ry,h,mat='ash',seg=20,rg=5,seed=1.,flat=.3,noise_=.35,z0=-.04):
    """low irregular heap"""
    P_=[]
    for j in range(rg+1):
        t=j/rg; row=[]
        for i in range(seg):
            a=2*math.pi*i/seg; e=1+.16*n3((math.cos(a)*1.3,math.sin(a)*1.3,seed),1.,seed); x,y=rx*t*e*math.cos(a),ry*t*e*math.sin(a); z=h*(1-ss_(flat,1.,t))*(1+noise_*n3((x*2.2,y*2.2,seed),1.,seed))+z0*t; row.append((x,y,z))
        P_.append(row)
    A=np.array(P_); uv=np.zeros((rg+1,seg+1,2)); uv[:,:-1]=A[...,:2]*V(1,-1)/TILE[mat]; uv[:,-1]=uv[:,0]; mb.grid(A,uv,mat,close_v=True)
def ss_(a,b,x): t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
SD=-1
def tomb(mb,w,h,t,shape,R=None,off=(0,0,0),tre=True,mat='stone',broken=False):
    m=MB(int(mb.rng.integers(9999))); r=m.rng; H=h-w*.5
    if shape=='point': top=arch_pts(w,h-w*.80,5,.95)[::-1]
    elif shape=='round': top=[(w/2*math.cos(a),h-w/2+w/2*math.sin(a)) for a in np.linspace(0,math.pi,9)]
    elif shape=='shoulder': top=[(w/2,h*.72),(w*.36,h*.74),(w*.34,h*.80)]+[(w*.34*math.cos(a),h-w*.34+w*.34*math.sin(a)) for a in np.linspace(.25,math.pi-.25,7)]+[(-w*.34,h*.80),(-w*.36,h*.74),(-w/2,h*.72)]
    else: top=[(w/2,h),(-w/2,h)]
    O=[(-w/2,-.35),(w/2,-.35)]+list(top); br=[]
    if broken: O=[(-w/2,-.35),(w/2,-.35),(w/2,h*.38),(w*.30,h*.50),(w*.12,h*.47),(-w*.08,h*.66),(-w*.27,h*.70),(-w/2,h*.83)]
    c=np.array(O); ce=c.mean(0); inn=[tuple(ce+(q-ce)*V(1-.07/w*1.2,1-.07/h*1.2)) for q in c]
    for f in(-1,1):
        m.panel(inn,[],f*t/2,mat,.35,f<0,.012,r.random()*9)
    n=len(O)
    for i in range(n):
        a,b=O[i],O[(i+1)%n]; ia,ib=inn[i],inn[(i+1)%n]; d=t/2-.035
        m.poly([(a[0],-d,a[1]),(b[0],-d,b[1]),(b[0],d,b[1]),(a[0],d,a[1])][::SD],mat,w=.2 if not broken else .7); m.poly([(ia[0],-t/2,ia[1]),(ib[0],-t/2,ib[1]),(b[0],-d,b[1]),(a[0],-d,a[1])][::SD],mat,w=1.); m.poly([(a[0],d,a[1]),(b[0],d,b[1]),(ib[0],t/2,ib[1]),(ia[0],t/2,ia[1])][::SD],mat,w=1.)
    y=-t/2
    if tre and not broken:
        c=h-w*.52; f=foil(0,c,w*.27,w*.15,3 if shape!='round' else 4,math.pi/2,4)[::-1]; arch_sweep(m,f,[(0,.0),(-.0,-.012),(.018,-.028),(.036,-.012),(.04,0)],y,True,closed=True,chip=.0) if False else m.sweep(np.stack([f[:,0],np.full(len(f),y),f[:,1]],1),[(-.03,0),(-.02,-.022),(.01,-.022),(.02,0)],mat,up=(0,1,0),side=frames2d(f,True),closed=True,flip=True)
    for k,zz in enumerate((.62,.52,.42) if not broken else (.3,.2)):    # weathered inscription bands
        ww=w*.70; z=h*zz-.02; m.face([m.verts([(-ww/2,y-.004,z-.035),(ww/2,y-.004,z-.035),(ww/2,y-.004,z+.035),(-ww/2,y-.004,z+.035)])+q for q in range(4)],[(.13*k,TR['runes'][1]-.012),(.13*k+ww/1.1,TR['runes'][1]-.012),(.13*k+ww/1.1,TR['runes'][0]+.012),(.13*k,TR['runes'][0]+.012)],'trim')
    mb.merge(m,R=R,t=off); return O
@reg
def tomb_b(): mb=MB(201); tomb(mb,.78,1.35,.17,'point',R=rotx(-.05)@roty(.03)); mb.block((0,.0,.04),(.98,.42,.24),'stone',.05,.02,skip=('-z',),chip=.5); P('tomb_b',mb,[((0,0,.6),(.8,.3,1.25))])
@reg
def tomb_c(): mb=MB(202); tomb(mb,.85,1.45,.16,'shoulder',R=rotx(.09)@roty(-.06)); mound(mb,.8,.5,.12,'soil'); P('tomb_c',mb,[((0,0,.6),(.85,.3,1.35))])
@reg
def tomb_d(): mb=MB(203); tomb(mb,.62,.92,.14,'round',R=rotx(-.20)@roty(.10)); mound(mb,.6,.42,.09,'soil',seed=3.); P('tomb_d',mb,[((0,.05,.42),(.62,.3,.9))])
@reg
def tomb_e():
    """snapped headstone, upper half lying in front"""
    mb=MB(204); tomb(mb,.80,1.35,.17,'point',broken=True,R=rotx(.04)); m=MB(4); tomb(m,.80,1.0,.17,'point'); p=m.pts(); o=MB(5); o.merge(m); 
    keep=[i for i,f in enumerate(o.F) if o.pts()[f][:,2].min()>.12]; o.F=[o.F[i] for i in keep]; o.UV=[o.UV[i] for i in keep]; o.M=[o.M[i] for i in keep]; o.W=[o.W[i] for i in keep]; mb.merge(o,R=rotz(.5)@rotx(-1.47),t=(.18,-.42,.10)); loose(mb,6,.7,.7,.06,.16); P('tomb_e',mb,[((0,0,.3),(.8,.3,.8)),((.1,-.8,.1),(.9,1.,.2))])
@reg
def tomb_ledger():
    """flat ledger slab, cracked across, sunk in earth"""
    mb=MB(205); mb.block((0,-.48,.07),(.92,1.02,.18),'stone',.035,.012,R=rotx(.035),skip=('-z',),chip=.5); mb.block((.02,.52,.06),(.92,.92,.18),'stone',.035,.012,R=rotx(-.05)@roty(.03),skip=('-z',),chip=.6); b=mb.verts([(-.36,-.85,.185),(.36,-.85,.185),(.36,-.60,.177),(-.36,-.60,.177)]); a0,a1=TR['diaper']; mb.face(range(b,b+4),[(0,a1),(.72/2,a1),(.72/2,a0),(0,a0)],'trim'); mound(mb,1.05,1.55,.05,'soil',flat=.6); P('tomb_ledger',mb,[((0,0,.05),(.95,2.,.24))])
@reg
def cross_b():
    """ringed stone cross 2.3 m on a stepped base, leaning"""
    mb=MB(206); m=MB(7); r=m.rng
    for s,a,b in((.86,-.2,.22),(.62,.22,.42)): m.block((0,0,(a+b)/2),(s,s*.8,b-a),'stone',.04,.012,skip=('-z',),chip=.4)
    m.block((0,0,1.20),(.24,.17,1.60),'stone',.035,.006,chip=.2); m.block((0,0,2.13),(.24,.17,.36),'stone',.035,.006,skip=('-z',),chip=.3); 
    for s in(-1,1): m.block((s*.31,0,1.80),(.40,.17,.24),'stone',.035,.006,chip=.3)
    c=np.array([(.33*math.cos(t),1.80+.33*math.sin(t)) for t in np.linspace(0,2*math.pi,16,endpoint=False)]); m.sweep(np.stack([c[:,0],0*c[:,0],c[:,1]],1),[(-.05,-.055),(.05,-.055),(.05,.055),(-.05,.055)],'stone',up=(0,1,0),side=np.stack([c[:,0]/.33,0*c[:,0],(c[:,1]-1.8)/.33],1),closed=True,pclosed=True,flip=True)
    for f in(-1,1):
        q=[(-.09,f*.09,.5),(.09,f*.09,.5),(.09,f*.09,1.5),(-.09,f*.09,1.5)]; b=m.verts(q if f<0 else q[::-1]); a0,a1=TR['leaf']; uv=[(0,a0+.02),(0,a1-.02),(.5,a1-.02),(.5,a0+.02)]; m.face(range(b,b+4),uv if f<0 else uv[::-1],'trim')
    mb.merge(m,R=rotx(.05)@roty(-.07)); mound(mb,.85,.8,.10,'soil',seed=5.); P('cross_b',mb,[((0,0,.2),(.86,.7,.5)),((0,0,1.2),(.5,.25,2.2))])
@reg
def cross_wood():
    """poor man's grave: lashed branches"""
    mb=MB(207); mb.tube([(0,0,-.2),(.01,.01,.5),(-.01,0,1.05),(.02,.01,1.32)],[.040,.038,.034,.026],6,'wood'); mb.tube([(-.36,-.035,.93),(0,-.045,.97),(.38,-.03,1.02)],[.026,.032,.024],6,'wood')
    for k in range(5): a=.93+.016*k; mb.tube([(.05*math.cos(t),-.02+.058*math.sin(t),a+.05*math.cos(t)*(1 if k%2 else -1)) for t in np.linspace(0,2*math.pi,8,endpoint=False)],.007,4,'cloth',closed=True)
    mound(mb,.42,.75,.16,'soil',seed=8.,flat=.1); loose(mb,6,.45,.75,.07,.16); P('cross_wood',mb,[((0,0,.6),(.2,.2,1.3))])
@reg
def sarcophagus():
    """chest tomb with quatrefoil sides, lid pushed askew"""
    mb=MB(208); mb.block((0,0,.09),(1.25,2.45,.22),'stone',.04,.008,skip=('-z',),chip=.3); 
    for sx,L,rot in((.98,2.14,0),):
        for k in range(4):
            w=(sx if k%2==0 else L); d=(L if k%2==0 else sx)/2; m=MB(k+3); m.sweep(np.array(dens_line((-w/2,-d,.20),(w/2,-d,.20),.6)),[(.05,0),(.05,.05),(0,.09),(0,.13),(0,.38),(0,.63),(.03,.66),(.05,.70),(.05,.74)],'stone',up=(0,0,1),side=(0,-1,0),rows=[None,None,None,('quatre',0,1),('leaf',0,1),None,None,None],caps=False); mb.merge(m,R=rotz(math.pi/2*k))
    m=MB(9); m.poly([(-.50,-1.08,.78),(.50,-1.08,.78),(.50,1.08,.78),(-.50,1.08,.78)][::-1],'iron') if False else None
    ins=[(-.36,-.94),(.36,-.94),(.36,.94),(-.36,.94)]; out=[(-.54,-1.12),(.54,-1.12),(.54,1.12),(-.54,1.12)]
    for i in range(4): a,b=out[i],out[(i+1)%4]; c,d=ins[(i+1)%4],ins[i]; mb.poly([(*a,.94),(*b,.94),(*c,.94),(*d,.94)],'stone'); mb.poly([(*d,.94),(*c,.94),(*c,.38),(*d,.38)],'stone')
    mb.poly([(*q,.40) for q in ins],'soil'); l=MB(10); l.block((0,0,.08),(1.18,2.36,.16),'stone',.035,.008,chip=.35); H=[(-.40,-1.0),(.40,-1.0),(.40,1.0),(-.40,1.0)]; T=[(-.10,-.82),(.10,-.82),(.10,.82),(-.10,.82)]
    for i in range(4): a,b=H[i],H[(i+1)%4]; c,d=T[(i+1)%4],T[i]; l.poly([(*a,.158),(*b,.158),(*c,.29),(*d,.29)],'stone')
    l.poly([(*q,.29) for q in T],'stone'); mb.merge(l,R=rotz(.20)@roty(.0),t=(.20,.10,.945)); P('sarcophagus',mb,[((0,0,.5),(1.25,2.45,1.))])
def coffin_pts(L=2.0,w=.66,h=.42): return [(-w*.32,-L/2),(w*.32,-L/2),(w/2,L*.16),(w*.36,L/2),(-w*.36,L/2),(-w/2,L*.16)]
def coffin_mesh(mb,h=.40,t=.03):
    O=coffin_pts(); n=6
    for i in range(n):
        a,b=np.array(O[i]),np.array(O[(i+1)%n]); L=np.linalg.norm(b-a); a2,b2=a*.90,b*.90; 
        for lo,hi,(p,q),fl in((0,h,(a,b),0),(.03,h,(b2,a2),0)): uv=np.array([(0,0),(L,0),(L,-h),(0,-h)])[:,::-1]/2.; mb.face([mb.verts([(*p,lo),(*q,lo),(*q,hi),(*p,hi)])+k for k in range(4)],uv+mb.rng.random(2),'wood')
        mb.poly([(*a,h),(*b,h),(*b2,h),(*a2,h)],'wood',w=1.)
    mb.poly([(x*.9,y*.9,.03) for x,y in O],'wood')
    for y in(-.72,.30,.86):   # iron straps
        w=.33 if y>.2 else .25; w={-.72:.255,.30:.325,.86:.262}[y]; mb.block((-w-.004,y,h/2),(.012,.05,h+.01),'iron',.003,.001); mb.block((w+.004,y,h/2),(.012,.05,h+.01),'iron',.003,.001)
def lid_mesh(mb,split=False):
    O=coffin_pts(2.06,.71)
    for i in range(6): a,b=O[i],O[(i+1)%6]; mb.poly([(*a,0),(*b,0),(*b,.035),(*a,.035)],'wood')
    H=[(x*.62,y*.86) for x,y in O]
    for i in range(6): a,b=O[i],O[(i+1)%6]; c,d=H[(i+1)%6],H[i]; mb.poly([(*a,.035),(*b,.035),(*c,.10),(*d,.10)],'wood')
    mb.poly([(*q,.10) for q in H],'wood'); mb.poly([(*q,0) for q in O][::-1],'wood'); mb.block((0,-.1,.108),(.05,1.1,.016),'iron',.004,.001); mb.block((0,-.38,.110),(.30,.05,.016),'iron',.004,.001)
@reg
def coffin():
    mb=MB(209); coffin_mesh(mb); l=MB(3); lid_mesh(l); P('coffin',mb,[((0,0,.2),(.7,2.,.42))],nodes=[('coffin_lid',l,(0,0,.40),None)])
@reg
def grave_open():
    """the player's grave: pit liner (cut a 1.3 x 2.5 m hole in the terrain), coffin at the bottom with the lid thrown off, spoil heap, headstone"""
    mb=MB(210); r=mb.rng; w,L,d=.62,1.22,1.25; seg=28; A=[]
    for j,(k,z) in enumerate(((2.75,-.30),(2.1,-.03),(1.45,.09),(1.10,.07),(1.0,-.06),(.97,-.5),(.93,-.95),(.90,-d))):
        row=[]
        for i in range(seg):
            a=2*math.pi*i/seg; c,s=math.cos(a),math.sin(a); e=max(abs(c),abs(s)); e=1/(e**.75); x,y=w*c*e*.98,L*s*e*.98; g_=max(0,k-1.); q=1+min(0,k-1)+(.05*n3((c*2,s*2,z*2),1.,j))*(1+3*g_); u_=V(c,s,0)*g_*.72; row.append((x*q+u_[0],y*q+u_[1],z+(.05+.05*g_)*n3((c*3,s*3,0),1.,j+2)*(j<5)))
        A.append(row)
    A=np.array(A); uv=np.zeros((8,seg+1,2)); per=np.linspace(0,2,seg+1); uv[...,0]=per[None]; uv[...,1]=np.array([-.45,-.25,0,.1,.2,.42,.64,.8])[:,None]; top=A[:5]; tu=np.concatenate([top,top[:,:1]],1)[...,:2]*V(1,-1)/3.; mb.grid(top,tu,'soil',close_v=True,flip=True); mb.grid(A[4:],uv[4:],'soil',close_v=True,flip=True); mb.poly([tuple(q) for q in A[-1]],'soil'); c=MB(4); coffin_mesh(c); mb.merge(c,t=(0,0,-d+.02)); h=MB(5); mound(h,.75,1.5,.55,'soil',22,6,4.,.12,.5); mb.merge(h,R=rotz(.12),t=(1.62,.1,0)); l=MB(6); lid_mesh(l); mb.merge(l,R=rotz(.5)@roty(-.62),t=(-1.28,-.15,.30)); loose(mb,10,1.9,1.7,.06,.2,hole=.75); tomb(mb,.78,1.25,.16,'point',R=rotx(-.10),off=(0,1.62,0)); P('grave_open',mb,[((0,1.62,.5),(.8,.3,1.2)),((1.62,.1,.12),(1.,2.4,.4)),((-w-.06,0,-.7),(.1,2.4,1.3)),((w+.06,0,-.7),(.1,2.4,1.3)),((0,L+.06,-.7),(1.3,.1,1.3)),((0,-L-.06,-.7),(1.3,.1,1.3)),((0,0,-d-.02),(1.2,2.4,.1))],ground=False,grime_h=.5)
# ---------------- iron ----------------
def spear(mb,x,y,z,s=1.,mat='iron'): mb.lathe([(.013*s,z),(.026*s,z+.02*s),(.013*s,z+.045*s),(.034*s,z+.09*s),(0,z+.22*s)],4,mat,(x,y,0))
@reg
def fence_iron():
    """graveyard railing, 3 m, 1.55 m high, slightly bent"""
    mb=MB(221); n=15; r=mb.rng; f=lambda x: .05*math.sin(x*1.4)
    for z in(.22,1.18): mb.tube([(x,f(x),z) for x in np.linspace(-1.5,1.5,7)],.020,4,'iron')
    for i in range(n):
        x=-1.5+3*(i+.5)/n; b=r.normal(0,.012); h=1.36+.07*(i%2); 
        if i==9: mb.tube([(x,f(x),.0),(x+.02,f(x)-.06,.6),(x+.10,f(x)-.26,1.05)],.011,4,'iron'); continue
        mb.tube([(x,f(x),0),(x+b,f(x),h)],.011,4,'iron',caps=False); spear(mb,x+b,f(x),h)
    for x in(-1.5,1.5): mb.tube([(x,f(x),-.1),(x,f(x),1.52)],.03,6,'iron'); mb.lathe([(.03,1.52),(.05,1.55),(.05,1.6),(.02,1.64),(0,1.70)],6,'iron',(x,f(x),0))
    P('fence_iron',mb,[((0,0,.7),(3,.12,1.45))])
@reg
def portcullis():
    """3.0 x 3.6 m; raise node by +3.4 m"""
    mb=MB(222)
    for i in range(9): x=-1.4+.35*i; mb.block((x,0,1.85),(.065,.045,3.5),'iron',.008,.002); mb.lathe([(0,-.05),(.045,.14),(.03,.16)],4,'iron',(x,0,0))
    for j in range(8): mb.block((0,-.035,.32+.45*j),(2.94,.035,.06),'iron',.006,.002); [mb.block((-1.4+.35*i,-.06,.32+.45*j),(.035,.02,.035),'iron',.008,.001,skip=('+y',)) for i in range(0,9,2)]
    P('portcullis',mb,[((0,0,1.8),(3,.12,3.6))])
def torus_link(mb,c,R,L=.075,W=.045,r=.0095,seg=10):
    p=[]; 
    for t in np.linspace(0,2*math.pi,seg,endpoint=False): x=(W/2-r)*math.cos(t); z=(L/2-W/2+r)*(1 if math.sin(t)>=0 else -1)*(abs(math.sin(t))>1e-6)+(W/2-r)*math.sin(t); p.append((x,0,z))
    p=np.array(p)@np.asarray(R).T+np.asarray(c); mb.tube(p,r,4,'iron',closed=True)
def chain(mb,pts,L=.10,**k):
    """links along a polyline"""
    pts=np.asarray(pts,float); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]); n=max(2,int(s[-1]/(L*.74)))
    for i in range(n):
        t=(i+.5)/n*s[-1]; j=min(len(s)-2,np.searchsorted(s,t)-1); q=(t-s[j])/(s[j+1]-s[j]); c=pts[j]+(pts[j+1]-pts[j])*q; d=unit(pts[j+1]-pts[j]); a=np.cross((0,0,1.) if abs(d[2])<.95 else (1.,0,0),d); a=unit(a); b=np.cross(d,a); 
        if i%2: a,b=b,-a
        torus_link(mb,c,np.stack([a,b,d],1),L,L*.62,L*.125,8)
@reg
def chain_v(): mb=MB(223); chain(mb,[(0,0,0),(.02,0,-1.),(0,0,-2.)],.16); P('chain_v',mb,[],ground=False,rays=8)
@reg
def chain_sag(): mb=MB(224); chain(mb,[(x,0,.75*((x/2)**2-1)) for x in np.linspace(-2,2,13)],.16); P('chain_sag',mb,[],ground=False,rays=8)
def coals(mb,r,z,n,s=.09):
    q=mb.rng; mb.lathe([(r,z-.03),(r*.6,z+.01),(0,z+.03)],10,'ember')
    for _ in range(n): a=q.uniform(0,6.28); d=r*math.sqrt(q.random())*.88; mb.block((d*math.cos(a),d*math.sin(a),z+.02+s*.25*q.random()),q.uniform(s*.6,s*1.3,3),'ember',.02,.012,R=rotz(q.uniform(0,6))@rotx(q.uniform(-.8,.8)))
@reg
def brazier():
    """iron tripod fire basket, 1.35 m; marker fx_flame"""
    mb=MB(225)
    for k in range(3):
        a=2*math.pi*k/3+.5; R=rotz(a); m=MB(k); m.tube([(.46,0,0),(.40,0,.05),(.26,0,.45),(.13,0,.78),(.20,0,.98),(.36,0,1.12)],[.022,.026,.024,.022,.022,.020],6,'iron'); m.lathe([(0,0),(.05,.0),(.05,.03),(.02,.05)],6,'iron',(.46,0,0)); m.tube([(.36,0,1.12),(.44,0,1.20),(.46,0,1.33),(.40,0,1.42),(.36,0,1.37)],[.018,.016,.013,.009,.006],5,'iron'); mb.merge(m,R=R)
    for rr,z,t in((.235,.45,.016),(.14,.80,.018)): mb.tube([(rr*math.cos(t_),rr*math.sin(t_),z) for t_ in np.linspace(0,2*math.pi,16,endpoint=False)],t,5,'iron',closed=True)
    mb.lathe([(.10,.88),(.22,.92),(.33,1.02),(.38,1.14),(.40,1.16),(.40,1.19),(.36,1.18),(.30,1.06),(.0,1.0)],16,'iron')
    for i in range(12): a=2*math.pi*i/12; mb.tube([(.385*math.cos(a),.385*math.sin(a),1.17),(.43*math.cos(a),.43*math.sin(a),1.32)],.010,4,'iron'); spear(mb,.43*math.cos(a),.43*math.sin(a),1.31,.6)
    mb.tube([(.425*math.cos(t),.425*math.sin(t),1.28) for t in np.linspace(0,2*math.pi,18,endpoint=False)],.011,4,'iron',closed=True); coals(mb,.36,1.17,16); P('brazier',mb,[((0,0,.65),(.75,.75,1.3))],nodes=[('fx_flame',None,(0,0,1.24),None)])
@reg
def brazier_stone():
    """monumental fire bowl on an octagonal gothic pedestal, 1.9 m"""
    mb=MB(226); O=lambda r:octo(r,24); rings(mb,[(O(.62),0),(O(.62),.22),(O(.54),.30),(O(.40),.38),(O(.36),.46),(O(.36),1.16),(O(.42),1.22),(O(.42),1.28)],'stone',rows=[None]*4+['arcade',None,None]); mb.lathe([(.30,1.28),(.55,1.36),(.78,1.52),(.88,1.70),(.92,1.72),(.92,1.80),(.84,1.80),(.72,1.64),(0,1.55)],20,'iron')
    for i in range(8): a=2*math.pi*i/8; e=V(math.cos(a),math.sin(a),0); mb.tube([e*.46+V(0,0,1.30),e*.80+V(0,0,1.46),e*.99+V(0,0,1.74),e*1.02+V(0,0,1.98)],[.03,.03,.024,.012],5,'iron')
    coals(mb,.80,1.70,30,.15); P('brazier_stone',mb,[((0,0,.65),(1.05,1.05,1.3)),((0,0,1.6),(1.7,1.7,.5))],nodes=[('fx_flame',None,(0,0,1.80),None)])
@reg
def torch_wall():
    """iron cresset on a wall bracket; back plane y=0 at the wall, basket centre .42 m out, z=0 at the fixing plate"""
    mb=MB(227); mb.block((0,-.02,0),(.14,.04,.52),'iron',.012,.003,skip=('+y',)); mb.tube([(0,-.03,-.18),(0,-.20,-.16),(0,-.36,-.02),(0,-.42,.14)],[.02,.02,.022,.022],6,'iron'); mb.tube([(0,-.03,.14),(0,-.18,.10),(0,-.33,.02)],.012,5,'iron'); c=(0,-.42,0); mb.lathe([(.03,.12),(.09,.17),(.12,.25),(.13,.27),(.10,.26),(0,.23)],10,'iron',c)
    for i in range(7): a=2*math.pi*i/7; e=V(math.cos(a),math.sin(a),0); p=V(*c); mb.tube([p+e*.10+V(0,0,.24),p+e*.165+V(0,0,.36),p+e*.17+V(0,0,.50)],.009,4,'iron'); spear(mb,*(p+e*.17)[:2],.49,.5)
    mb.tube([(.166*math.cos(t),-.42+.166*math.sin(t),.38) for t in np.linspace(0,2*math.pi,14,endpoint=False)],.010,4,'iron',closed=True); m=MB(2); coals(m,.12,.26,8,.07); mb.merge(m,t=c); P('torch_wall',mb,[],nodes=[('fx_flame',None,(0,-.42,.32),None)],ground=False)
@reg
def candles():
    """guttered candle cluster .5 m across; fx_flame_0..4 markers at the wicks"""
    mb=MB(228); r=mb.rng; N=[]
    for i,(x,y,h,R) in enumerate(((0,0,.30,.042),(.12,.05,.20,.036),(-.11,.07,.24,.034),(.05,-.12,.13,.040),(-.09,-.10,.09,.044),(.19,-.05,.06,.05),(-.2,0,.05,.045))):
        t=r.normal(0,.02,2); mb.lathe([(R*1.9,0),(R*1.5,.012),(R*1.12,.03),(R,.06*min(1,h/.1)),(R*1.03,h*.55),(R*.95,h-.012),(R*1.06,h),(R*.7,h-.006),(0,h-.016)],8,'wax',(x,y,0),wob=.006); 
        for k in range(3): a=r.uniform(0,6.28); e=V(math.cos(a),math.sin(a),0)*R; mb.tube([V(x,y,h-.005)+e*.98,V(x,y,h*.72)+e*1.08,V(x,y,h*r.uniform(.35,.6))+e*1.12],[.008,.009,.006],4,'wax')
        mb.tube([(x,y,h-.02),(x+.003,y,h+.016)],.0025,4,'leather')
        if i<5: N.append((f'fx_flame_{i}',None,(x+.003,y,h+.03),None))
    mb.lathe([(.27,0),(.24,.008),(0,.010)],14,'wax',wob=.05); P('candles',mb,[],nodes=N)
@reg
def candle_stand():
    """tall iron pricket stand with 7 candles, 1.55 m"""
    mb=MB(229); N=[]; 
    for k in range(3): m=MB(k); m.tube([(.26,0,.0),(.20,0,.05),(.06,0,.12),(.0,0,.24)],[.016,.018,.016,.014],5,'iron'); mb.merge(m,R=rotz(2*math.pi*k/3))
    mb.tube([(0,0,.2),(0,0,1.28)],.016,6,'iron'); [mb.lathe([(.016,z-.03),(.036,z),(.016,z+.03)],8,'iron') for z in(.45,.82,1.18)]; mb.tube([(.24*math.cos(t),.24*math.sin(t),1.28) for t in np.linspace(0,2*math.pi,18,endpoint=False)],.011,5,'iron',closed=True)
    for i in range(7):
        a=2*math.pi*i/6; e=V(math.cos(a),math.sin(a),0)*(.24 if i<6 else 0); z=1.29 if i<6 else 1.34
        if i<6: mb.tube([(0,0,1.22),e*.5+V(0,0,1.22),e+V(0,0,1.28)],.009,4,'iron')
        h=mb.rng.uniform(.07,.2); mb.lathe([(.01,z-.02),(.042,z),(.045,z+.012),(.02,z+.008)],8,'iron',e); mb.lathe([(.024,z+.005),(.021,z+.02),(.022,z+h),(.014,z+h-.006),(0,z+h-.01)],7,'wax',e); mb.tube([e+V(.02,0,z+h),e+V(.028,0,z+h*.5),e+V(.03,.004,z+.0)],[.006,.007,.004],4,'wax'); N.append((f'fx_flame_{i}',None,(e[0],e[1],z+h+.022),None))
    P('candle_stand',mb,[((0,0,.7),(.3,.3,1.4))],nodes=N)
# ---------------- cloth ----------------
def cloth(mb,w,h,nx,ny,y=0.,uv0=(0,0),uv1=(1,1),wav=.05,seed=0.,tear=0.):
    A=np.zeros((nx+1,ny+1,3)); U=np.zeros((nx+1,ny+1,2))
    for i in range(nx+1):
        for j in range(ny+1):
            u,v=i/nx,j/ny; A[i,j]=((u-.5)*w*(1-.05*v*math.sin(u*9+seed)),y+wav*(.25+v)*math.sin(u*2*math.pi*1.6+seed+v*.8)+wav*.6*math.sin(v*5+u*2+seed),-v*h); U[i,j]=(uv0[0]+(uv1[0]-uv0[0])*u,uv0[1]+(uv1[1]-uv0[1])*v)
    mb.grid(A,U,'banner',flip=True)
@reg
def banner_long():
    """hanging tattered banner 1.5 x 4.6 m; cloth node origin = pole centre; UV v=0 at the pole, 1 at the hem"""
    p=MB(231); p.tube([(-.95,0,0),(.95,0,0)],.028,7,'wood'); [p.lathe([(.028,0),(.05,.03),(.05,.07),(.02,.10),(0,.18)],7,'iron',(s*.93,0,0),R=roty(s*math.pi/2)) for s in(-1,1)] if False else None
    for s in(-1,1): m=MB(1); m.lathe([(.03,0),(.05,.03),(.05,.07),(.02,.10),(0,.18)],7,'iron'); p.merge(m,R=roty(s*math.pi/2),t=(s*.93,0,0))
    chain(p,[(-.8,0,.03),(0,0,.55)],.09); chain(p,[(.8,0,.03),(0,0,.55)],.09); c=MB(232); cloth(c,1.5,4.6,8,20,seed=.7); P('banner_long',p,[],nodes=[('banner_cloth',c,(0,0,0),None)],ground=False,rays=10)
@reg
def banner_stand():
    """processional banner: 3.6 m pole stuck in the ground, 0.95 x 2.1 m cloth"""
    p=MB(233); p.tube([(0,0,-.3),(.02,0,1.5),(0,0,3.55)],[.026,.024,.02],7,'wood'); p.tube([(-.55,-.03,3.2),(.55,-.03,3.2)],.016,6,'wood'); p.lathe([(.02,3.5),(.045,3.56),(.02,3.62),(.06,3.72),(0,3.98)],4,'iron'); c=MB(234); cloth(c,.98,2.1,6,12,y=-.05,seed=2.1,uv0=(0,0),uv1=(1,1)); mound(p,.35,.3,.10,'soil'); m=MB(9); 
    P('banner_stand',p,[((0,0,1.5),(.12,.12,3.))],nodes=[('banner_cloth',c,(0,0,3.2),None)],rays=16)
# ---------------- debris ----------------
def pile(mb,n,rx,ry,h,smin,smax,base='rubble',extra=None):
    r=mb.rng; mound(mb,rx,ry,h,base,22,5,seed=r.random()*9,flat=.05,noise_=.5)
    for i in range(n):
        a=r.uniform(0,6.283); q=math.sqrt(r.random())*.98; z=h*(1-ss_(.05,1.,q)); s=r.uniform(smin,smax)*(1.15-.45*q)*r.uniform(.65,1.35,3); mb.block((q*rx*math.cos(a),q*ry*math.sin(a),z+s[2]*.12),s,'stone' if r.random()<.75 else 'wall',.05,.03,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.6,.6))@roty(r.uniform(-.5,.5)),chip=.55)
@reg
def rubble_a(): mb=MB(241); pile(mb,44,2.3,1.7,.85,.28,.85); p=mb.pts(); P('rubble_a',mb,[p[::9]])
@reg
def rubble_b():
    """slope of debris against a wall (wall plane y=+1.1)"""
    mb=MB(242); r=mb.rng
    for i in range(46): x=r.uniform(-1.9,1.9); t=r.random()**.8; y=1.0-2.0*t; z=max(0,(1-t)*1.15*(1-.35*abs(x)/1.9)); s=r.uniform(.25,.75)*r.uniform(.65,1.3,3); mb.block((x,y,z*.92),s,'stone' if r.random()<.7 else 'wall',.05,.03,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.6,.6)),chip=.5)
    A=np.array([[(x,1.1-2.3*t,max(-.05,(1-t)*1.0*(1-.35*abs(x)/2)*(1+.2*n3((x,t,0),1.7)))) for t in np.linspace(0,1,6)] for x in np.linspace(-2.1,2.1,9)]); mb.grid(A,A[...,:2]*V(1,-1)/2.5,'rubble',flip=True); P('rubble_b',mb,[np.array([(-2,1.1,0),(2,1.1,0),(-2,-1.1,0),(2,-1.1,0),(-1.5,1.1,1.05),(1.5,1.1,1.05)])])
@reg
def rubble_c(): mb=MB(243); loose(mb,22,1.5,1.3,.10,.42); P('rubble_c',mb,[])
@reg
def stones_s():
    """single loose stones for MultiMesh: nodes stone_a..d (44 tris each)"""
    g=GLB()
    for i,s in enumerate(((.34,.26,.20),(.22,.20,.15),(.46,.30,.18),(.15,.13,.11))): m=MB(250+i); m.block((0,0,s[2]*.35),s,'stone',.05,.03,R=rotx(.2),chip=.8); g.add(f'stone_{"abcd"[i]}',finish(m,seed=i+1.,rays=16),t=(i*.7,0,0))
    g.save(ENV+'stones_s.glb')
def blade(mb,L,w=.055,t=.010,broken=False,z0=0.,mat='iron'):
    """double-edged blade along +z with fuller"""
    zs=np.linspace(z0,z0+L,5); A=[]
    for k,z in enumerate(zs):
        q=1-.28*k/4; e=0 if not broken or k<4 else 1; A.append([(-w*q,0,z+e*.03),(-w*q*.35,-t,z+e*.07),(0,-t*.55,z-e*.02),(w*q*.35,-t,z+e*.05),(w*q,0,z-e*.05),(w*q*.35,t,z+e*.05),(0,t*.55,z-e*.02),(-w*q*.35,t,z+e*.07)])
    A=np.array(A); uv=np.zeros((5,9,2)); uv[...,0]=np.arange(9)*.03; uv[...,1]=zs[:,None]; mb.grid(A,uv+mb.rng.random(2),mat,close_v=True,flip=True)
    if broken: b=mb.verts(A[-1]); mb.face(list(range(b,b+8))[::-1],uv[0,:8],mat)
    else: b=mb.verts(np.vstack([A[-1],[(0,0,z0+L+w*2.4)]])); [mb.face([b+i,b+(i+1)%8,b+8][::-1],[(0,0),(.02,0),(.01,.1)],mat) for i in range(8)]
def hilt(mb,z,gw=.11,grip=.16,mat='iron',style=0):
    """guard at z, grip upward"""
    mb.tube([(-gw,0,z-.012*style),(0,0,z+.006),(gw,0,z-.012*style)],[.011,.014,.011],6,mat); [mb.lathe([(0,z-.02),(.017,z),(0,z+.02)],6,mat,(s*gw,0,-.012*style)) for s in(-1,1)]; mb.lathe([(.014,z+.01),(.016,z+grip*.3),(.0145,z+grip*.6),(.013,z+grip)],7,'leather'); mb.lathe([(.013,z+grip),(.026,z+grip+.014),(.028,z+grip+.03),(.016,z+grip+.046),(0,z+grip+.052)],8,mat)
def stuck(mb,x,y,h,rx,ry,rz,broken=False,up=True,style=0,k=1.):
    """blade standing in the ground point down; broken = snapped below the guard, jagged end up"""
    m=MB(int(mb.rng.integers(999))); w,t=.034+.006*style,.0085; zs=np.linspace(h,-.14,5); A=[]
    for i,z in enumerate(zs):
        q=1-.30*i/4*min(1,h/.7); j=(lambda d:d if broken and i==0 else 0.); A.append([(-w*q,0,z+j(.07)),(-w*q*.35,-t,z+j(.02)),(0,-t*.5,z-j(.03)),(w*q*.35,-t,z-j(.05)),(w*q,0,z-j(.11)),(w*q*.35,t,z-j(.05)),(0,t*.5,z-j(.03)),(-w*q*.35,t,z+j(.02))])
    A=np.array(A); uv=np.zeros((5,9,2)); uv[...,0]=np.arange(9)*.03; uv[...,1]=zs[:,None]; m.grid(A,uv+mb.rng.random(2),'iron',close_v=True)
    if broken: b=m.verts(A[0]); m.face(list(range(b,b+8)),uv[0,:8],'iron')
    else: hilt(m,h,.105+.025*style,.16+.05*style,style=style)
    mb.merge(m,R=rotz(rz)@rotx(rx)@roty(ry),t=(x,y,0),k=k); return
def stuck_old(mb,x,y,h,rx,ry,rz,broken=False,up=True,style=0,k=1.):
    m=MB(int(mb.rng.integers(999)))
    if broken: blade(m,h,z0=-.1,broken=True)          # snapped blade standing point-down without a hilt
    else: m2=MB(3); blade(m2,h+.1,z0=-(h+.0)); m.merge(m2,R=np.diag([1.,1,1])) ; hilt(m,.0,.10+.02*style,.15+.05*style,style=style); m.P=[p+V(0,0,h) for p in m.P]
    mb.merge(m,R=rotz(rz)@rotx(rx)@roty(ry),t=(x,y,0),k=k)
@reg
def sword_stuck_a(): mb=MB(251); stuck(mb,0,0,.86,.12,.08,.4,style=1); mound(mb,.22,.2,.06,'soil'); P('sword_stuck_a',mb,[])
@reg
def sword_stuck_b(): mb=MB(252); stuck(mb,0,0,.45,-.18,.14,1.2,broken=True); stuck(mb,.35,.2,.70,.25,-.2,2.0,style=1); mound(mb,.3,.25,.06,'soil'); P('sword_stuck_b',mb,[])
@reg
def sword_field():
    """memorial of nine blades and two spears in a mound, 2.4 m across"""
    mb=MB(253); r=mb.rng; mound(mb,1.25,1.1,.30,'soil',22,5,2.,.05,.4)
    for i in range(9): a=2*math.pi*i/9+r.normal(0,.2); d=r.uniform(.25,.95); stuck(mb,d*math.cos(a),d*math.sin(a),r.uniform(.55,.95),r.normal(0,.2),r.normal(0,.2),r.uniform(0,6),broken=i%4==3,style=i%2)
    for x,y in((-.3,.5),(.5,-.2)): m=MB(5); m.tube([(0,0,-.2),(0,.01,2.05)],.016,6,'wood'); m.lathe([(.018,2.03),(.022,2.1),(.012,2.16),(.05,2.24),(0,2.5)],4,'iron'); mb.merge(m,R=rotx(r.normal(0,.12))@roty(r.normal(0,.15)),t=(x,y,.1))
    loose(mb,8,1.2,1.1,.08,.2); P('sword_field',mb,[((0,0,.3),(1.6,1.4,.6))])
# ---------------- shrine ----------------
def feather(mb,p,d,n,L,w,mat='iron'):
    """tapering plate with a mid-rib: root p, direction d, face normal n"""
    p,d,n=[np.array(x,float) for x in(p,d,n)]; d=unit(d); s=unit(np.cross(n,d)); n=np.cross(d,s); prof=[(0,.45),(.25,.95),(.6,.85),(.85,.45),(1,.02)]; F=np.array([[p+d*L*a-s*w*b,p+d*L*a+n*.007*(1-a*.8),p+d*L*a+s*w*b] for a,b in prof]); B=np.array([[p+d*L*a+s*w*b,p+d*L*a-n*.007*(1-a*.8),p+d*L*a-s*w*b] for a,b in prof]); uv=np.stack(np.meshgrid(np.array([a for a,b in prof])*L,np.arange(3)*w,indexing='ij'),-1); mb.grid(F,uv+mb.rng.random(2),mat); mb.grid(B,uv,mat)
@reg
def oathflame():
    """Oathflame: a greatsword whose blade is cleft into two strands coiled round an ember core, seraph-wing guard, eclipse pommel,
    standing in ash inside a ring of seven oath stones chained to the hilt. Markers fx_flame (core), fx_ash"""
    mb=MB(261); r=mb.rng; mound(mb,1.45,1.45,.26,'ash',30,7,3.,.0,.35); sw=MB(262); z0,z1=.12,1.30; n=26
    for s in(0,1):
        P_=[]; S=[]; U=[]
        for i in range(n+1):
            t=i/n; ph=math.pi*s+t*2*math.pi*1.75; A=.072*math.sin(math.pi*min(1,t*1.04))**.6*(1.15-.35*t); rd=V(math.cos(ph),math.sin(ph),0); P_.append(rd*A+V(0,0,z0+(z1-z0)*t)); S.append(rd); U.append(V(-math.sin(ph),math.cos(ph),0))
        w=[.030+.022*math.sin(math.pi*min(1,(i/n)*.8+.2)) for i in range(n+1)]; P_=np.array(P_); S=np.array(S); T=unit(np.gradient(P_,axis=0)); U=unit(np.cross(S,T)); 
        A=np.array([[P_[i]+U[i]*w[i],P_[i]+S[i]*.011,P_[i]-U[i]*w[i],P_[i]-S[i]*.011] for i in range(n+1)]); uv=np.zeros((n+1,5,2)); uv[...,0]=np.arange(5)*.05; uv[...,1]=np.linspace(0,1.3,n+1)[:,None]; sw.grid(A,uv+r.random(2),'iron',close_v=True,flip=False)
    sw.tube([(0,0,z0-.05),(.006,0,.5),(-.006,.004,.9),(0,0,1.26)],[.030,.026,.024,.014],6,'ember')
    # guard: collar + two folded wings of five feathers
    sw.lathe([(.035,1.25),(.058,1.28),(.060,1.33),(.040,1.37),(.024,1.38)],10,'iron')
    for s in(-1,1):
        for k,(a,L,wd) in enumerate(((-.62,.24,.030),(-.30,.33,.034),(0.02,.40,.036),(.32,.36,.032),(.62,.25,.026))):
            for f in(-1,1): feather(sw,(s*.035,f*.010,1.315),(s*math.cos(a),f*.05,math.sin(a)-.06),(0,f*1.,0),L,wd)
        sw.tube([(s*.03,0,1.315),(s*.18,0,1.36),(s*.33,0,1.44),(s*.41,0,1.56)],[.018,.015,.011,.004],6,'iron')
    sw.lathe([(.018,1.37),(.022,1.45),(.019,1.55),(.021,1.63),(.018,1.70)],8,'leather'); [sw.tube([(.0225*math.cos(t),.0225*math.sin(t),1.40+k*.058+.02*t/6.28) for t in np.linspace(0,6.28,9)],.0045,4,'iron') for k in range(5)]
    c=1.785; sw.tube([(.062*math.cos(t),0,c+.062*math.sin(t)) for t in np.linspace(0,2*math.pi,18,endpoint=False)],.014,6,'iron',closed=True); sw.lathe([(.017,1.70),(.026,1.715),(.016,1.735)],8,'iron')
    for k in range(9): a=math.pi*(k/8)*1.24-.12*math.pi; e=V(math.cos(a),0,math.sin(a)); feather(sw,V(0,0,c)+e*.07,e,(0,-1,0),.055 if k%2 else .085,.012); feather(sw,V(0,0,c)+e*.07,e,(0,1,0),.055 if k%2 else .085,.012)
    ds=[]; mb.merge(sw,R=rotx(.035)@roty(-.03))
    # seven oath stones
    for k in range(7):
        a=2*math.pi*k/7+.22; h=[.62,.44,.70,.50,.36,.66,.48][k]; R=rotz(a+math.pi/2+r.normal(0,.12)); m=MB(270+k); w=r.uniform(.30,.40); t=.17; m.block((0,0,h/2-.08),(w,t,h+.12),'stone',.045,.02,skip=('-z',),chip=.6); y=-t/2-.004; u=r.random(); 
        q=[(-w*.36,y,h*.42),(w*.36,y,h*.42),(w*.36,y,h*.42+.085),(-w*.36,y,h*.42+.085)]; b=m.verts(q); m.face(range(b,b+4),[(u,.618),(u+w*.72/1.6,.618),(u+w*.72/1.6,.568),(u,.568)],'trim'); e=V(math.cos(a),math.sin(a),0)*1.18; mb.merge(m,R=R@rotx(r.uniform(.05,.20)),t=e)
        e2=V(math.cos(a+.45),math.sin(a+.45),0)*r.uniform(1.10,1.3); s=r.uniform(.14,.30,3); mb.block(e2+V(0,0,s[2]*.25),s,'stone',.05,.03,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.3,.3)),chip=.6)
        if k in(0,2,5): A0=V(math.copysign(.10,e[0]),0,1.31); B0=e*1.10+V(0,0,h*.74); chain(mb,[A0+(B0-A0)*t_+V(0,0,-.34*4*t_*(1-t_)*.8) for t_ in np.linspace(0,1,9)],.085)
    for i in range(16): a=r.uniform(0,6.28); d=r.uniform(.07,.34); mb.block((d*math.cos(a),d*math.sin(a),.235-.12*d),r.uniform(.05,.12,3),'ember',.02,.015,R=rotz(r.uniform(0,6))@rotx(r.uniform(-.6,.6)))
    for i in range(7): a=r.uniform(0,6.28); d=r.uniform(.3,.85); m=MB(5); m.tube([(-.16,0,0),(0,.02,.02),(.17,0,.0)],[.022,.018,.012],5,'bark'); mb.merge(m,R=rotz(a),t=(d*math.cos(a),d*math.sin(a),.17*(1-d*.6)))
    P('oathflame',mb,[((0,0,.7),(.36,.36,1.4)),((0,0,.10),(1.6,1.6,.22))]+[((1.18*math.cos(2*math.pi*k/7+.22),1.18*math.sin(2*math.pi*k/7+.22),.25),(.36,.2,.5),2*math.pi*k/7+.22+math.pi/2) for k in range(7)],nodes=[('fx_flame',None,(0,0,.24),None),('fx_ember',None,(0,0,.8),None)],ao_dist=.5)
# ---------------- mechanisms ----------------
def gear(mb,R,t,n,z=0.,mat='iron'):
    P_=[]; 
    for i in range(n*4): a=2*math.pi*i/(n*4); q=R if i%4 in(0,1) else R*.86; P_.append((q*math.cos(a),q*math.sin(a)))
    o=np.array(P_); mb.verts([]) if False else None; A=np.array([[(x*.45,y*.45,z-t/2),(x,y,z-t/2),(x,y,z+t/2),(x*.45,y*.45,z+t/2)] for x,y in o]); uv=np.zeros((n*4+1,4,2)); uv[...,0]=np.linspace(0,2,n*4+1)[:,None]; uv[...,1]=np.array([0,.1,.15,.25]); mb.grid(A,uv,mat,close_u=True)
@reg
def lever():
    """floor lever, stone housing with gears; node lever_handle pivots about X (Godot) from +35 to -35 deg"""
    mb=MB(281); mb.block((0,0,.10),(.72,.96,.24),'stone',.04,.01,skip=('-z',),chip=.4); mb.block((-.17,0,.40),(.16,.72,.40),'stone',.03,.008,skip=('-z',),chip=.3); mb.block((.17,0,.40),(.16,.72,.40),'stone',.03,.008,skip=('-z',),chip=.3)
    for s in(-1,1): m=MB(1); m.lathe([(0,0),(.10,0),(.10,.02),(.05,.04),(0,.05)],8,'iron'); mb.merge(m,R=roty(s*math.pi/2),t=(s*.25,0,.46))
    g=MB(2); gear(g,.17,.05,9); mb.merge(g,R=roty(math.pi/2),t=(0,.10,.44)); h=MB(3); h.tube([(0,0,-.05),(0,0,.45),(0,0,.86)],[.026,.021,.018],7,'iron'); h.lathe([(.018,.70),(.026,.72),(.024,.86),(.034,.90),(.02,.94),(0,.95)],8,'wood'); m=MB(4); m.lathe([(0,-.09),(.06,-.09),(.06,.09),(0,.09)],10,'iron'); h.merge(m,R=roty(math.pi/2)); P('lever',mb,[((0,0,.3),(.72,.96,.6))],nodes=[('lever_handle',h,(0,0,.46),None)])
@reg
def winch():
    """gate winch: oak frame, chain drum and spoked wheel (node winch_wheel turns about X)"""
    mb=MB(282)
    for s in(-1,1):
        mb.block((s*.55,0,.07),(.16,1.15,.14),'wood',.02,.005,chip=.2); mb.block((s*.55,0,.62),(.14,.20,1.0),'wood',.02,.005,chip=.2)
        for f in(-1,1): m=MB(1); m.block((0,0,.34),(.10,.10,.80),'wood',.015,.004); mb.merge(m,R=rotx(f*.62),t=(s*.55,f*.46,.05))
        mb.block((s*.55,0,1.0),(.19,.25,.07),'iron',.01,.002)
    mb.block((0,.42,.07),(1.0,.14,.12),'wood',.02,.005); w=MB(2); d=MB(3); d.lathe([(.05,-.78),(.05,-.44),(.20,-.44),(.20,-.40),(.13,-.38),(.13,.38),(.20,.40),(.20,.44),(.05,.44),(.05,.62)],12,'wood'); w.merge(d,R=roty(math.pi/2)); 
    for i in range(6): a=math.pi*i/3; e=V(0,math.cos(a),math.sin(a)); w.tube([V(-.72,0,0)+e*.04,V(-.72,0,0)+e*.62],[.022,.018],6,'wood')
    w.tube([(-.72,.44*math.cos(t),.44*math.sin(t)) for t in np.linspace(0,2*math.pi,20,endpoint=False)],.026,6,'iron',closed=True)
    for k in range(5): chain(w,[(-.26+.13*k,.165*math.cos(t),.165*math.sin(t)) for t in np.linspace(0,2*math.pi,13)],.14)
    chain(mb,[(0,-.16,1.0),(0,-.40,.4),(0,-.55,-.0)],.09); P('winch',mb,[((0,0,.6),(1.3,1.1,1.2))],nodes=[('winch_wheel',w,(0,0,1.0),None)])
# ---------------- furniture ----------------
@reg
def pew():
    mb=MB(283); 
    for s in(-1,1): m=MB(3); O=[(-.30,0),(.30,0),(.30,.55),(.20,.62),(.28,.74),(.27,.95),(.17,1.06),(.06,.98),(.04,.60),(-.30,.52)]; [m.panel(O,[],f*.035,'wood',.4,f<0) for f in(-1,1)]; [m.poly([(a[0],-.035,a[1]),(b[0],-.035,b[1]),(b[0],.035,b[1]),(a[0],.035,a[1])],'wood') for a,b in zip(O,O[1:]+O[:1])]; mb.merge(m,R=rotz(math.pi/2),t=(s*1.05,0,0))
    mb.block((0,-.10,.47),(2.05,.42,.05),'wood',.01,.004,chip=.2); mb.block((0,.17,.78),(2.05,.04,.42),'wood',.01,.004,R=rotx(-.12),chip=.2); mb.block((0,.05,.22),(2.05,.03,.24),'wood',.01,.004); P('pew',mb,[((0,0,.3),(2.2,.6,.55)),((0,.2,.75),(2.2,.1,.6))])
@reg
def pew_b():
    """overturned, split pew"""
    mb=MB(284); r=mb.rng; mb.block((.1,0,.25),(1.9,.05,.42),'wood',.01,.006,R=rotx(.25)@roty(.05),chip=.6); mb.block((.2,-.35,.06),(1.6,.42,.05),'wood',.01,.006,R=rotz(.2)@rotx(.12),chip=.8); m=MB(3); O=[(-.30,0),(.30,0),(.30,.55),(.20,.62),(.28,.74),(.27,.95),(.17,1.06),(.06,.98),(.04,.60),(-.30,.52)]; [m.panel(O,[],f*.035,'wood',.4,f<0) for f in(-1,1)]; [m.poly([(a[0],-.035,a[1]),(b[0],-.035,b[1]),(b[0],.035,b[1]),(a[0],.035,a[1])],'wood') for a,b in zip(O,O[1:]+O[:1])]; mb.merge(m,R=rotz(1.2)@rotx(1.35),t=(-1.05,-.3,.06))
    for i in range(6): mb.block((r.uniform(-1.2,1.2),r.uniform(-.8,.6),.03),(r.uniform(.2,.6),.06,.03),'wood',.008,.008,R=rotz(r.uniform(0,3)),chip=.8)
    P('pew_b',mb,[((.1,-.1,.2),(2.,.6,.4))])
@reg
def altar():
    """high altar 2.6 x 1.1 x 1.05 m, arcaded front"""
    mb=MB(285); mb.block((0,0,.07),(2.9,1.4,.20),'stone',.04,.008,skip=('-z',),chip=.3)
    for k,(w,d) in enumerate(((2.4,.46),(.92,1.2),(2.4,.46),(.92,1.2))): m=MB(k); m.sweep(np.array(dens_line((-w/2,-d,.16),(w/2,-d,.16),.5)),[(.07,0),(.07,.06),(0,.12),(0,.14),(0,.64),(.02,.66),(.08,.74)],'stone',up=(0,0,1),side=(0,-1,0),rows=[None,None,None,('arcade',0,1),None,None],caps=False); mb.merge(m,R=rotz(math.pi/2*k))
    mb.block((0,0,.97),(2.7,1.16,.16),'stone',.04,.008,chip=.35); P('altar',mb,[((0,0,.52),(2.7,1.2,1.05))])
@reg
def pedestal():
    """statue plinth 1.5 m square, 1.2 m high, traceried"""
    mb=MB(286); mb.block((0,0,.13),(1.7,1.7,.30),'stone',.05,.01,skip=('-z',),chip=.3); mb.block((0,0,.33),(1.5,1.5,.12),'stone',.05,.008,skip=('-z',))
    for k in range(4): m=MB(k); w,d=1.28,.64; m.sweep(np.array(dens_line((-w/2,-d,.38),(w/2,-d,.38),.4)),[(.06,0),(.0,.07),(0,.10),(0,.60),(.03,.63),(.10,.70),(.10,.80)],'stone',up=(0,0,1),side=(0,-1,0),rows=[None,None,('arcade',0,1),None,None,None],caps=False); mb.merge(m,R=rotz(math.pi/2*k))
    mb.block((0,0,1.17),(1.52,1.52,.10),'stone',.04,.01,chip=.4); P('pedestal',mb,[((0,0,.61),(1.6,1.6,1.22))])
# ---------------- plants ----------------
def tuft(name,n,h,R,seed,bend=.7,wd=.012,cols=((.23,.20,.14),(.30,.27,.20),(.16,.145,.11)),seg=3):
    """dead grass clump: real blades (no alpha). COLOR.rgb = tint * root darkening, COLOR.a = bend weight for a wind shader"""
    r=np.random.default_rng(seed); P_=[];N=[];U=[];C=[];I=[]
    for i in range(n):
        a=r.uniform(0,6.283); d=R*math.sqrt(r.random())*.55; o=V(d*math.cos(a),d*math.sin(a),0); L=h*r.uniform(.45,1.1); az=a+r.normal(0,.8); b=bend*r.uniform(.3,1.3); e=V(math.cos(az),math.sin(az),0); s=V(-math.sin(az),math.cos(az),0); w=wd*r.uniform(.6,1.4); c=np.array(cols[r.integers(len(cols))])*r.uniform(.8,1.2); b0=len(P_); kink=r.random()<.25; p=o-V(0,0,.03); th=.10*b; st=L/seg
        for k in range(seg+1):
            t=k/seg; ww=w*(1-t**1.6)
            nn=unit(np.cross(s,e*math.sin(th)+V(0,0,math.cos(th)))); nn=nn if nn[2]>0 else -nn; nn=unit(nn+V(0,0,.8))
            for q in((-1,1) if k<seg else (0,)): P_.append(p+s*ww*q); N.append(nn); U.append(((q+1)/2,1-t)); C.append([*(c*(.35+.75*t)),t])
            p=p+(e*math.sin(th)+V(0,0,math.cos(th)))*st; th+=b*(1.0 if not kink else 1.7)*.55
        for k in range(seg-1): j=b0+2*k; I+=[(j,j+1,j+3),(j,j+3,j+2)]
        j=b0+2*(seg-1); I.append((j,j+1,j+2))
    p=np.array(P_); n_=np.array(N); return {'grassblade':dict(P=np.stack([p[:,0],p[:,2],-p[:,1]],1),N=np.stack([n_[:,0],n_[:,2],-n_[:,1]],1),UV=np.array(U),C=np.clip(np.array(C),0,1),I=np.array(I))}
@reg
def grass():
    """grass_a..d: clumps for MultiMesh"""
    for nm,a in dict(grass_a=(46,.42,.34,1),grass_b=(34,.62,.30,2,.9),grass_c=(60,.24,.42,3,.8,.010),grass_d=(22,.95,.22,4,.55,.012,((.26,.225,.16),(.33,.30,.23)))).items(): g=GLB(); g.add(nm,tuft(nm,*a)); g.save(ENV+nm+'.glb')
@reg
def brambles():
    """arching thorn runners, 2 m across"""
    mb=MB(291); r=mb.rng
    for i in range(11):
        a=r.uniform(0,6.28); L=r.uniform(.8,1.6); h=r.uniform(.3,.85); o=V(*r.normal(0,.3,2),0); e=V(math.cos(a),math.sin(a),0); s=V(-e[1],e[0],0); wv=r.normal(0,.2); pts=[o+e*L*t+s*wv*math.sin(t*5)+V(0,0,h*math.sin(math.pi*t**.8)-.03) for t in np.linspace(0,1,8)]; mb.tube(pts,np.linspace(.016,.004,8),4,'bark')
        for k in range(1,7):
            for _ in range(2): d=unit(r.normal(0,1,3)); p=pts[k]+(pts[k+1]-pts[k])*r.random(); b=mb.verts([p+s*.007,p-s*.007,p+V(0,0,.008),p+d*.045]); mb.face([b,b+1,b+3],[(0,0),(.1,0),(0,.1)],'bark'); mb.face([b+1,b+2,b+3],[(0,0),(.1,0),(0,.1)],'bark'); mb.face([b+2,b,b+3],[(0,0),(.1,0),(0,.1)],'bark')
    P('brambles',mb,[],rays=10)
def tree(seed,H,r0,lean=.1,levels=4,spread=.75,gnarl=.32,droop=0.,kids=(4,4,3,3),tw=5):
    """procedural dead tree: recursive bent limbs with bark UVs (V along the limb)"""
    mb=MB(seed); r=mb.rng
    def limb(p,d,L,rad,lv):
        n=max(3,int(5-lv*.5)) if lv else 9; pts=[p]; rs=[rad*(1.0 if lv else 1.35)]; q=p.copy(); dd=unit(d)
        for i in range(n):
            dd=unit(dd+r.normal(0,gnarl*(.45 if not lv else 1.),3)*(.6 if lv else .35)+V(0,0,.10 if lv<2 else -.02-droop)); q=q+dd*L/n; pts.append(q.copy()); t=(i+1)/n; rs.append(rad*((1-t)**.85*.72+.28*(1-t)+(.12 if lv<levels-1 else .02)))
        rs=[max(q_,.012) for q_ in rs]; sg=[9,6,5,4,3][min(lv,4)]; mb.tube(pts,rs,sg,'bark',caps=False)
        if lv<levels:
            k=kids[lv]+int(r.random()<.4)
            for i in range(k):
                t=r.uniform(.45,.95) if lv==0 else r.uniform(.25,.95); t=(.42+.55*(i+.5)/k) if lv==0 else t; j=min(n-1,int(t*n)); p0=np.array(pts[j])+(np.array(pts[j+1])-pts[j])*(t*n-j); a=2*math.pi*(i/k)*1.62*2+r.normal(0,.5); u=unit(np.cross(dd,V(.3,.5,.8))); w=np.cross(unit(dd),u); out=math.cos(a)*u+math.sin(a)*w; ax=unit(np.array(pts[j+1])-pts[j]); nd=unit(ax*(1-spread*.72)+out*spread); limb(p0,nd,L*(.62 if lv==0 else .58)*r.uniform(.75,1.2),max(.004,rs[j]*r.uniform(.42,.62)),lv+1)
            limb(np.array(pts[-1]),dd,L*.5,rs[-1]*.95,min(lv+1,levels)) if lv<levels-1 else None
    limb(V(0,0,-.15),V(lean,lean*.4,1),H*.55,r0,0)
    for i in range(6): a=2*math.pi*i/6+r.normal(0,.25); e=V(math.cos(a),math.sin(a),0); L=r0*r.uniform(3.,5.5); mb.tube([e*r0*.35+V(0,0,r0*1.5),e*r0*1.15+V(0,0,r0*.55),e*L*.6+V(*r.normal(0,.08,2),.05),e*L+V(*r.normal(0,.15,2),-.10)],[r0*.55,r0*.48,r0*.27,r0*.07],6,'bark')
    return mb
@reg
def tree_gnarl_a(): mb=tree(301,9.5,.38,.16,gnarl=.38); P('tree_gnarl_a',mb,[((0,0,1.6),(.6,.6,3.4))],rays=8,ao_dist=.8,grime_h=2.)
@reg
def tree_gnarl_b(): mb=tree(305,7.,.33,-.30,spread=.95,gnarl=.46,droop=.06); P('tree_gnarl_b',mb,[((-.1,0,1.4),(.6,.5,3.))],rays=8,ao_dist=.8,grime_h=2.)
@reg
def tree_gnarl_c(): mb=tree(311,5.2,.19,.18,gnarl=.42,levels=3,kids=(5,4,3),spread=.7); P('tree_gnarl_c',mb,[((0,0,1.),(.4,.4,2.2))],rays=8,ao_dist=.8,grime_h=2.)
@reg
def tree_hanged():
    """broad hanging tree for the hero spot of the graveyard, 12 m wide"""
    mb=tree(322,10.5,.52,.10,spread=1.05,gnarl=.44,droop=.03,kids=(6,4,3,3)); P('tree_hanged',mb,[((0,0,1.6),(.95,.95,3.6))],rays=8,ao_dist=.9,grime_h=2.5)
def ossuary():
    """heap of skulls and long bones (uses the decimated CC0 skull)"""
    pass
if __name__=='__main__':
    import time
    want=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for k in (want or REG):
        for x in ([y for y in REG if y.startswith(k[:-1])] if k.endswith('*') else [k]):
            try: REG[x]()
            except Exception as e: import traceback; print('FAIL',x); traceback.print_exc()
