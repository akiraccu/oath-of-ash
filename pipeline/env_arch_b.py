# second half of the architecture kit (exec'd by env_arch.py)
def slope_box(mb,x0,x1,yb,yf,z0,z1,zs,mat='wall',top='stone',step=1.):
    """pier block against y=yb whose top slopes down from (yb,zs) to (yf,z1) - front is yf < yb"""
    c=((x0+x1)/2); w=x1-x0
    m=MB(3); m.panel([(x0,z0),(x1,z0),(x1,z1),(x0,z1)],[],yf,mat,step,True,.01,x0); mb.merge(m)
    for x,s in((x0,-1),(x1,1)):
        k=max(1,int((z1-z0)/step)); d=max(1,int((yb-yf)/step)); P=np.array([[(x,yb+(yf-yb)*j/d,z0+(z1-z0)*i/k) for j in range(d+1)] for i in range(k+1)]); uv=np.stack([P[...,1]*s,-P[...,2]],-1)/TILE[mat]; mb.grid(P,uv,mat,flip=s<0)
        mb.poly([(x,yf,z1),(x,yb,z1),(x,yb,zs)][::(1 if s>0 else -1)],mat)
    o=.07; P=np.array([(x0-o,yf-o,z1-.02),(x1+o,yf-o,z1-.02),(x1+o,yb,zs+.03),(x0-o,yb,zs+.03)]); mb.poly(P,top); 
    mb.poly([(x0-o,yf-o,z1-.14),(x1+o,yf-o,z1-.14),P[1],P[0]],top); mb.poly([P[0],P[3],(x0-o,yb,zs-.10),(x0-o,yf-o,z1-.14)],top); mb.poly([P[2],P[1],(x1+o,yf-o,z1-.14),(x1+o,yb,zs-.10)],top); mb.poly([(x0-o,yf-o,z1-.14),(x0-o,yb,zs-.1),(x1+o,yb,zs-.1),(x1+o,yf-o,z1-.14)],top)
CHEAP=[0]
def crocket(mb,p,out,s=.22,up=(0,0,1)):
    """curled leaf knob on a gable / spire arris"""
    out=unit(np.array(out,float)); up=np.array(up,float); side=unit(np.cross(up,out)); L=[(0,-.35),(.38,-.1),(.75,.28),(.98,.62),(.80,.95),(.42,.88)]; W=[.42,.40,.36,.33,.24,.08]; P=np.array([[np.array(p)+out*a*s+up*b*s+side*w*s*k for k in(-1,0,1)] for (a,b),w in zip(L,W)]); P[:,1]+=out*s*.10
    if CHEAP[0]: P=P[[0,2,4]]; mb.grid(P,np.stack(np.meshgrid(np.arange(3)*.1,np.arange(3)*.05,indexing='ij'),-1),'stone',flip=True); mb.grid(P[:,[0,2]],np.zeros((3,2,2))+np.arange(3)[:,None,None]*.1,'stone'); return
    uv=np.zeros((6,3,2)); uv[...,0]=np.arange(3)*.05; uv[...,1]=np.arange(6)[:,None]*.05; mb.grid(P,uv+mb.rng.random(2),'stone',flip=True); Q=P.copy(); Q[:,1]-=out*s*.22; mb.grid(Q,uv,'stone')
def finial(mb,c,s=.5):
    x,y,z=c; mb.lathe([(.16*s,z),(.14*s,z+.25*s),(.34*s,z+.42*s),(.34*s,z+.5*s),(.13*s,z+.62*s),(.11*s,z+1.0*s),(.26*s,z+1.18*s),(.2*s,z+1.4*s),(0,z+1.62*s)],6,'stone',(x,y,0))
    for i in range(4): a=math.pi/2*i+math.pi/4; crocket(mb,(x+.13*s*math.cos(a),y+.13*s*math.sin(a),z+.55*s),(math.cos(a),math.sin(a),0),.36*s)
def pinnacle(mb,c,w,h0,h1,crock=True,mat='stone'):
    """square shaft with gablets and a crocketed spirelet; c = base centre"""
    x,y,z=c; h=w/2; mb.block((x,y,z+h0/2),(w,w,h0),mat,.03,.006,skip=('-z','+z'),chip=.2)
    for i in range(4):
        R=rotz(math.pi/2*i); m=MB(5); m.poly([(-h*1.08,-h*1.1,h0-.12*w),(h*1.08,-h*1.1,h0-.12*w),(0,-h*1.1,h0+w*1.0)],'stone'); m.sweep(np.array([(-h*1.15,-h*1.1,h0-.12*w),(0,-h*1.1,h0+w*1.02),(h*1.15,-h*1.1,h0-.12*w)]),[(0,-.04*w),(.06*w,-.04*w),(.08*w,0),(.06*w,.10*w),(0,.10*w)],'stone',up=(0,1,0),side=frames2d([(-h*1.15,h0-.12*w),(0,h0+w*1.02),(h*1.15,h0-.12*w)]))
        a=arch_pts(w*.52,h0*.62,3,1.); m.panel([(-w*.26,h0*.2),(w*.26,h0*.2)]+a[::-1],[],-h-.004,'stone',2.) if False else None; mb.merge(m,R=R,t=(x,y,z))
    s=h*.92; b=mb.verts([(x-s,y-s,z+h0),(x+s,y-s,z+h0),(x+s,y+s,z+h0),(x-s,y+s,z+h0),(x,y,z+h0+h1)])
    for i in range(4): L=h1/TILE['stone']; mb.face([b+i,b+(i+1)%4,b+4],[(0,0),(w/2,0),(w/4,-L)],'stone')
    if crock:
        n=max(3,int(h1/.62))
        for i in range(4):
            a=math.pi/4+math.pi/2*i; e=np.array([math.cos(a),math.sin(a),0])
            for k in range(1,n): t=k/n; crocket(mb,np.array([x,y,z+h0+h1*t])+e*s*1.414*(1-t),e,.20*min(1.2,w)*(1.1-.5*t))
        finial(mb,(x,y,z+h0+h1-.1*w),.55*w)
@reg
def buttress():
    """stepped wall buttress, 1.6 x 2.3 m foot, 15 m; set against the outer face (its back plane y=0)"""
    mb=MB(31); slope_box(mb,-.95,.95,0,-2.3,0,1.1,1.55); slope_box(mb,-.8,.8,0,-2.05,1.0,5.6,6.9); slope_box(mb,-.72,.72,0,-1.45,5.6,10.2,11.3); slope_box(mb,-.62,.62,0,-.9,10.2,13.7,14.6)
    # niche gablet on the first stage
    p=np.array([(-.98,5.35),(0,6.9),(.98,5.35)]); mb.sweep(np.stack([p[:,0],np.full(3,-2.07),p[:,1]],1),[(0,-.12),(.10,-.12),(.15,-.04),(.12,.05),(0,.05)],'stone',up=(0,1,0),side=frames2d(p)); mb.poly([(-.95,-2.10,5.4),(.95,-2.10,5.4),(0,-2.10,6.85)],'stone'); mb.poly([(-.95,-2.02,5.4),(0,-2.02,6.85),(0,-1.2,6.85),(-.95,-1.2,5.4)][::-1],'stone'); mb.poly([(.95,-2.02,5.4),(0,-2.02,6.85),(0,-1.2,6.85),(.95,-1.2,5.4)],'stone')
    for t in(.3,.65):
        for s in(-1,1): crocket(mb,(s*.98*(1-t),-2.1,5.35+1.55*t+.1),(s*.8,0,.6),.26)
    finial(mb,(0,-2.08,6.95),.6); proud(mb,7,-.75,.75,1.5,5,-2.05); proud(mb,4,-.68,.68,7,10,-1.45)
    piece('buttress',mb,[((0,-1.1,3.2),(1.7,2.2,6.4)),((0,-.72,8),(1.45,1.45,6.5)),((0,-.45,12.6),(1.25,.9,3.4)),((0,-1.15,.55),(1.9,2.3,1.1))])
@reg
def buttress_fly():
    """free pier + raking flyer; origin at the wall face (y=0), pier centre at y=-7.2"""
    mb=MB(32); yc=-7.2; mb2=MB(33); slope_box(mb2,-.95,.95,1.7,-1.7,0,1.2,1.2); slope_box(mb2,-.8,.8,1.35,-1.45,1.1,6.4,7.1); slope_box(mb2,-.72,.72,1.2,-1.1,6.9,11.8,12.2)
    for z0,z1,yb,x in((0,1.2,1.7,.95),(1.1,7.0,1.35,.8),(6.9,12.1,1.2,.72)): mb2.panel([(-x,z0),(x,z0),(x,z1),(-x,z1)],[],yb,'wall',1.2,False,.01)
    pinnacle(mb2,(0,0,12.1),1.3,1.7,4.2); proud(mb2,5,-.75,.75,1.5,6,-1.45); mb.merge(mb2,t=(0,yc,0))
    # flyer: quarter arch from the pier (z 7.6) up to the wall (z 12.6)
    n=10; y0,z0=yc+1.2,7.3; y1,z1=0.,12.4; L=[]
    for i in range(n+1): a=math.pi/2*(i/n)*.93; L.append((y0+(y1-y0)*(1-math.cos(a))/(1-math.cos(math.pi/2*.93)),z0+(z1-z0)*math.sin(a)/math.sin(math.pi/2*.93)))
    top=lambda y: 10.2+(y-y0)/(y1-y0)*3.9
    for s in(-1,1):
        P=np.array([[(s*.34,y,z),(s*.34,y,(z+top(y))/2),(s*.34,y,top(y))] for y,z in L]); uv=np.stack([P[...,1]*s,-P[...,2]],-1)/2.; mb.grid(P,uv,'stone',flip=s<0)
    A=np.array([(0,y,z) for y,z in L]); mb.sweep(A,[(-.34,.02),(-.42,-.02),(-.40,-.16),(-.22,-.24),(0,-.20),(.22,-.24),(.40,-.16),(.42,-.02),(.34,.02)],'stone',side=(1,0,0),flip=True)
    T=np.array([(0,y,top(y)) for y,z in L]); mb.sweep(T,[(-.34,-.12),(-.46,-.06),(-.46,.08),(0,.26),(.46,.08),(.46,-.06),(.34,-.12)],'stone',side=(1,0,0),flip=False)
    for i in range(2,n,2): crocket(mb,(0,L[i][0],top(L[i][0])+.24),(0,-.5,.85),.26,up=(0,.85,.5))
    piece('buttress_fly',mb,[((0,yc,3.3),(1.7,2.9,6.8)),((0,yc,9.4),(1.5,2.4,5.6)),((0,yc,.6),(1.9,3.4,1.2)),np.array([(x,y,z) for x in(-.4,.4) for y,z in((y0,7.6),(y0,10.2),(-3.,11.),(-3.,12.1))]),np.array([(x,y,z) for x in(-.4,.4) for y,z in((-3.,11.),(-3.,12.1),(0,12.6),(0,14.1))])])
def arcade(mb,z0=9.,H=16.,w=6.2,t=1.3,cut=None,seed=0):
    """nave arch between piers at x=+-4 (use col_whole scaled .75 = 9 m)"""
    a=np.array(arch_pts(w,z0,10,1.)); d=t/2; J=[(0,.65),(0,.40),(.07,.34),(.17,.34),(.24,.24),(.20,.16),(.32,.12),(.46,.10),(.50,.03),(.58,0)]
    return a,d,J
@reg
def cath_arcade():
    mb=MB(34); a,d,J=arcade(mb); o=off2(a,.56); O=[(-4,9),(-o[0][0]*-1,9)]; O=[(-4,9)]+[tuple(q) for q in o]+[(4,9),(4,16),(-4,16)]; solid(mb,O,1.3,ends=True); 
    for f in(True,False):
        y=-d if f else d; arch_sweep(mb,a,J,y,f); arch_sweep(mb,off2(a,.60),[(0,0),(.0,-.10),(.05,-.17),(.12,-.17),(.18,-.08),(.20,0)],y,f); hm(mb,-4,4,y,16-1.12,CORN,CROWS,front=f)
    proud(mb,5,-3.9,3.9,13.4,14.8,-.65,[[tuple(q) for q in off2(a,.8)]]); mb.block((0,-.62,14.35),(.42,.5,.62),'stone',.04,.02)
    m=np.array([(x,y,z) for x,z in((-4,9),(-3.1,9),(-2.1,12.5),(-.9,14.2),(-4,16),(0,16),(0,14.6)) for y in(-.65,.65)]); mm=m*np.array([-1,1,1]); piece('cath_arcade',mb,[m,mm],ground=False)
@reg
def cath_arcade_b():
    """broken nave arch: springer on the left, void on the right"""
    mb=MB(35); r=mb.rng; a,d,J=arcade(mb); k=8; up=a[:k]; o=off2(a,.56)[:k]; T=jag((o[-1][0],o[-1][1]+.42),(-4,16.3),r); O=[(-4,9)]+[tuple(q) for q in o]+T; n0=len(O)-len(T)-1; solid(mb,O,1.3,broken=range(n0,len(O)-1),ends=True)
    for f in(True,False): y=-d if f else d; arch_sweep(mb,up,J,y,f,caps=False); arch_sweep(mb,off2(a,.60)[:k-1],[(0,0),(.0,-.10),(.05,-.17),(.12,-.17),(.18,-.08),(.20,0)],y,f)
    m=np.array([(x,y,z) for x,z in((-4,9),(-3.1,9),(-2.2,12.4),(-1.4,13.6),(-4,15.4)) for y in(-.65,.65)]); piece('cath_arcade_b',mb,[m],ground=False)
@reg
def vault_bay():
    """quadripartite rib vault over 8 x 8 m, springing z=6, crown z=12.0, one web fallen in; stands on 4 corner piers (use col_whole*.5 or col_respond)"""
    mb=MB(37); S=7.2; sp=6.; h=S/2; A=lambda u: sp+math.sqrt(max(0,S*S-(abs(u)+h)**2)); n=14; g=np.linspace(-h,h,n+1); r=mb.rng
    Z=np.array([[max(A(x),A(y)) for y in g] for x in g]); hole=lambda x,y: (y-abs(x)*.9>.2 and y>.7+.35*n3((x,y,0),1.5) and x<1.9)
    b0=mb.verts([(x,y,Z[i,j]+.04) for i,x in enumerate(g) for j,y in enumerate(g)]); b1=mb.verts([(x,y,Z[i,j]+.34) for i,x in enumerate(g) for j,y in enumerate(g)]); K=n+1; keep=np.array([[not hole((g[i]+g[i+1])/2,(g[j]+g[j+1])/2) for j in range(n)] for i in range(n)])
    for i in range(n):
        for j in range(n):
            if not keep[i,j]: continue
            ix=[i*K+j,(i+1)*K+j,(i+1)*K+j+1,i*K+j+1]; alongx=abs((g[i]+g[i+1])/2)<abs((g[j]+g[j+1])/2); uv=[((g[a//K] if not alongx else g[a%K])/2.5,Z[a//K,a%K]/2.5) for a in ix]; mb.face([b0+a for a in ix][::-1],uv[::-1],'rubble'); mb.face([b1+a for a in ix],uv,'rubble')
            for di,dj,p,q in((-1,0,0,3),(1,0,2,1),(0,-1,1,0),(0,1,3,2)):
                I,J=i+di,j+dj
                if 0<=I<n and 0<=J<n and keep[I,J]: continue
                a,b=ix[p],ix[q]; mb.face([b0+a,b0+b,b1+b,b1+a],[(0,0),(.2,0),(.2,.12),(0,.12)],'stone',.5)
    prof=[(-.15,.10),(-.17,-.05),(-.10,-.14),(-.05,-.26),(.05,-.26),(.10,-.14),(.17,-.05),(.15,.10)]
    for s in(-1,1):
        L=[(u,s*u,A(u)) for u in np.linspace(-h,h,17)]
        if s==1: L=L[:13]
        mb.sweep(np.array(L),prof,'stone',side=unit(np.array([-s,1.,0])),flip=False,chip=.02)
    pts=np.array(arch_pts(S,sp,8,1.))
    for f in range(4): m=MB(4); m.sweep(np.stack([pts[:,0],np.full(len(pts),-h),pts[:,1]],1),[(a*1.35,b*1.3) for a,b in prof],'stone',side=(0,1,0),flip=False,chip=.02); mb.merge(m,R=rotz(math.pi/2*f))
    mb.lathe([(0,A(0)-.52),(.26,A(0)-.48),(.42,A(0)-.34),(.42,A(0)-.2),(.3,A(0)-.05)],12,'stone'); piece('vault_bay',mb,[],ground=False,ao_dist=2.5)
# ---------------- portal ----------------
def portal(mb,W=5.6,sp=5.2,n=5,st=.44,seg=9,hb=1.15,back=1.0):
    fy=-n*st; full=jamb_path(W,hb,sp,seg,1.,1.4); J0=[(0,st),(0,.10),(.05,.03),(.14,0),(st,0)]
    for i in range(n):
        p=off2(full,i*st); p[0,1]=p[-1,1]=hb; y=-i*st; rows=[None,None,None,[('leaf',.05,.95),('tooth',0,1),('runes',0,1),('leaf',.05,.95),('tooth',0,1)][i%5]]; arch_sweep(mb,p,J0 if i else [(0,back+st)]+J0[1:],y-st+0.,True,rows=rows,chip=.02)
        # order i: nook shaft + arch roll
        q=off2(full,i*st+.17); k=[j for j,v in enumerate(q) if v[1]>=sp-1e-6]; aq=q[k]; P=np.stack([aq[:,0],np.full(len(aq),y-st-.13),aq[:,1]],1); mb.tube(P,.105,6,'stone')
        for s in(-1,1): column_shaft(mb,s*(W/2+i*st+.17),y-st-.13,hb,sp+.05,.10,8)
        for s in(-1,1): mb.block((s*(W/2+i*st+.9-.04),y-st/2-st/2-.02,hb/2),(1.8,st+.24,hb),'stone',.05,.008,skip=('-z',),chip=.1)
    return fy
@reg
def portal_main():
    """monumental west portal, 16 x 17 m; opening 5.6 x 10.05 m clear; fog plane y=0 (author) / z=0 (Godot)"""
    mb=MB(41); W=5.6; sp=5.2; n=5; st=.44; fy=portal(mb,W,sp,n,st); a=np.array(jamb_path(W,0,sp,9,1.,1.4)); ho=off2(a,n*st-.02); ho[0,1]=ho[-1,1]=0; X=6.6; E=11.9; G=16.6
    O=[(-X,0)]+[tuple(q) for q in ho]+[(X,0),(X,E),(0,G),(-X,E)]; mb.panel(O,[],fy,'wall',1.2,True,.012,2.); bk=off2(a,.0); O=[(-X,0)]+[tuple(q) for q in bk]+[(X,0),(X,E),(0,G),(-X,E)]; mb.panel(O,[],1.,'wall',1.4,False,.012,3.)
    lo=[tuple(q) for q in a if q[1]<=1.2]; 
    for s in(-1,1): mb.poly([(s*W/2,1.,0),(s*W/2,-.44,0),(s*W/2,-.44,1.2),(s*W/2,1.,1.2)][::-s],'stone')
    # hood with crockets, gable coping, blind rose, side buttress towers
    h=off2(a,n*st+.02); k=[j for j,v in enumerate(h) if v[1]>=sp-1e-6]; arch_sweep(mb,h[k],[(0,0),(0,-.16),(.08,-.28),(.20,-.28),(.30,-.12),(.32,0)],fy,True)
    for t in np.linspace(.10,.90,9):
        if abs(t-.5)<.03: continue
        j=k[0]+t*(len(k)-1); i=int(j); q=h[i]+(h[min(i+1,len(h)-1)]-h[i])*(j-i); s=frames2d(h)[i]; crocket(mb,(q[0]+s[0]*.3,fy-.16,q[1]+s[2]*.3),s,.34)
    g=np.array([(-X-.3,E-.22),(0,G+.05),(X+.3,E-.22)]); ga=np.array(dens_line(g[0],g[1],1.6)[:-1]+dens_line(g[1],g[2],1.6)); mb.sweep(np.stack([ga[:,0],np.full(len(ga),-.6),ga[:,1]],1),[(-.22,-1.62),(-.06,-1.72),(.04,-1.95),(.22,-1.98),(.34,-1.80),(.34,1.55),(.10,1.7),(-.12,1.7)],'stone',up=(0,1,0),side=frames2d(ga),chip=.03)
    for s in(-1,1):
        for t in np.linspace(.12,.88,7): crocket(mb,(s*X*(1-t),-2.1,E+(G-E)*t+.34),(s*.58,0,.81),.42)
    finial(mb,(0,-2.1,G+.28),1.3); c=G-2.35; R0=.98
    for rr,pr in((R0,[(0,0),(0,-.10),(.06,-.16),(.15,-.13),(.20,0)]),): arch_sweep(mb,np.array([(rr*math.cos(t),c+rr*math.sin(t)) for t in np.linspace(2*math.pi,0,20,endpoint=False)][::-1]),pr,fy,True,closed=True,flipfix=True) if False else mb.sweep(np.array([(rr*math.cos(t),fy,c+rr*math.sin(t)) for t in np.linspace(2*math.pi,0,20,endpoint=False)]),pr,'stone',up=(0,1,0),side=np.array([(math.cos(t),0,math.sin(t)) for t in np.linspace(2*math.pi,0,20,endpoint=False)]),closed=True)
    f=foil(0,c,.92,.36,6,math.pi/6,4)[::-1]; mb.sweep(np.stack([f[:,0],np.full(len(f),fy),f[:,1]],1),[(-.05,0),(-.03,-.09),(.03,-.09),(.05,0)],'stone',up=(0,1,0),side=frames2d(f,True),closed=True)
    hm(mb,-X,-W/2-n*st-.25,fy,8.9,STRING,SROWS); hm(mb,W/2+n*st+.25,X,fy,8.9,STRING,SROWS)
    cols=[]
    for s in(-1,1):
        m=MB(43); [m.panel([(-x,z0),(x,z0),(x,z1),(-x,z1)],[],3.1,'wall',1.4,False,.01) for x,z0,z1 in((.85,0,1.3),(.7,1.2,7.2),(.6,6.4,12.3))]; slope_box(m,-.85,.85,3.1,-1.1,0,1.3,1.3); slope_box(m,-.7,.7,3.1,-.85,1.2,6.4,7.2); slope_box(m,-.6,.6,3.1,-.6,6.4,11.6,12.3); pinnacle(m,(0,.1,11.9),1.15,1.8,4.2); proud(m,5,-.65,.65,1.6,6,-.85)
        p=np.array(jamb_path(.72,1.9,4.5,5,1.,2.)); arch_sweep(m,p,[(0,.0),(0,-.08),(.07,-.14),(.15,-.10),(.18,0)],-.85); g2=np.array([(-.72,5.2),(0,6.75),(.72,5.2)]); m.sweep(np.stack([g2[:,0],np.full(3,-.88),g2[:,1]],1),[(0,-.12),(.06,-.12),(.11,-.06),(.08,.04),(0,.04)],'stone',up=(0,1,0),side=frames2d(g2)); m.panel([(-.72,1.2+4.),(.72,5.2),(0,6.75)],[],-.90,'stone',1.); finial(m,(0,-.9,6.8),.5)
        mb.merge(m,t=(s*7.2,fy+.1,0)); cols+=[((s*7.2,-1.1,7),(1.5,4.0,14))]
    proud(mb,8,-X,X,.9,8.6,fy,[[tuple(q) for q in off2(a,n*st+.5)]]); q=off2(a,1.1)
    cols+=[((s*(W/2+1.9),-.6,3.6),(3.8,3.2,7.2)) for s in(-1,1)]+[np.array([(s*x,y,z) for x,z in((6.6,6.2),(2.9,6.2),(1.5,9.1),(0,10.3),(0,16.4),(6.6,12)) for y in(-2.2,1.)]) for s in(-1,1)]
    piece('portal_main',mb,cols,rays=28,ao_dist=2.2)
@reg
def rose_ring():
    """broken rose window ring, 9 m outside diameter, 1.2 m deep; origin = centre bottom"""
    mb=MB(44); R0=3.55; c=4.55; N=36; th=np.linspace(0,2*math.pi,N,endpoint=False); lost=lambda t: .35<t%(2*math.pi)<1.25
    P=np.array([(math.cos(t),math.sin(t)) for t in th]); prof=[(0,.60),(0,.42),(.08,.36),(.20,.36),(.26,.24),(.20,.16),(.34,.10),(.52,.06),(.60,0),(.95,0)]
    def ring_(rr,pr,y,flip,skip=True,mat='stone'):
        idx=[i for i in range(N) if not (skip and lost(th[i]))]; k=idx.index(max(i for i in idx if th[i]<.4)) if skip else 0; idx=idx[k+1:]+idx[:k+1] if skip else idx; t=th[idx]; A=np.stack([rr*np.cos(t),np.full(len(t),y),c+rr*np.sin(t)],1); S=np.stack([np.cos(t),0*t,np.sin(t)],1); mb.sweep(A,pr,mat,up=(0,1,0) if not flip else (0,-1,0),side=S,closed=not skip,flip=not flip,chip=.03,caps=False)
    for f in(False,True): ring_(R0,prof,-.6 if not f else .6,f)
    t=np.array([x for x in np.concatenate([np.linspace(1.25,2*math.pi+.35,30)])]); A=np.stack([(R0+.95)*np.cos(t),0*t,c+(R0+.95)*np.sin(t)],1); mb.sweep(A,[(0,.6),(.05,-.2),(0,-.6)],'stone',up=(0,1,0),side=np.stack([np.cos(t),0*t,np.sin(t)],1),chip=.06)
    for q in(1.25,.35):   # broken faces
        e=np.array([math.cos(q),0,math.sin(q)]); a=np.array([0,0,c]); mb.poly([a+e*R0+V(0,-.05,0),a+e*(R0+.95)+V(0,-.6,0),a+e*(R0+.95)+V(0,.6,0),a+e*R0+V(0,.05,0)][::(1 if q>1 else -1)],'rubble')
        for k in range(3): mb.block(a+e*(R0+.25+.3*k)+V(0,mb.rng.uniform(-.3,.3),0),mb.rng.uniform(.3,.55,3),'stone',.05,.04,R=roty(-q),chip=.6)
    B=bar(.09,.16)
    def cs(pts,closed=False,pr=B): p=np.array(pts); mb.sweep(np.stack([p[:,0],0*p[:,0],p[:,1]],1),pr,'stone',up=(0,1,0),side=frames2d(p,closed),closed=closed,pclosed=True,caps=not closed)
    cs([(.78*math.cos(t),c+.78*math.sin(t)) for t in np.linspace(0,2*math.pi,16,endpoint=False)],True); cs(foil(0,c,.70,.30,6,0,3),True,bar4(.045,.10))
    for i in range(12):
        t=2*math.pi*i/12+.26; e=np.array([math.cos(t),math.sin(t)])
        if .30<t<1.35: 
            if i%2: cs([(e*.78+[0,c]),(e*1.7+[0,c])]); 
            continue
        cs(dens_line(e*.78+[0,c],e*2.55+[0,c],1.)); t2=t+math.pi/12*2; e2=np.array([math.cos(t2),math.sin(t2)])
        if .30<t2%(2*math.pi)<1.35: continue
        m=(t+t2)/2; em=np.array([math.cos(m),math.sin(m)]); r1=np.linalg.norm(e-e2)*2.55/2; cc=em*2.55*math.cos((t2-t)/2); L=[(cc+[0,c])+r1*(math.cos(q)*np.array([em[1],-em[0]])+math.sin(q)*em*1.25) for q in np.linspace(0,math.pi,7)]; cs(L); rc=.40; cs([(em*3.0+[0,c])+rc*.62*np.array([math.cos(q),math.sin(q)]) for q in np.linspace(0,2*math.pi,8,endpoint=False)],True,bar4(.045,.10))
    for i in(4,5,6,8,9): a0=2*math.pi*i/12+.30; mb.panel([(r_*math.cos(a),c+r_*math.sin(a)) for r_,a in((.85,a0),(2.5,a0-.02),(2.85,a0+.14),(2.85,a0+.30),(2.5,a0+.46),(.85,a0+.42))][::1],[],.02,'glass',1.2,True)
    piece('rose_ring',mb,[np.array([(4.5*math.cos(t),y,4.55+4.5*math.sin(t)) for t in(-2.6,-2.2,-1.8,-1.3,-.9,-.5) for y in(-.6,.6)])])
# ---------------- stairs / floors ----------------
def tread(mb,w,y,z,run,rise,rng,mat='stone',n=6,k=1.):
    """one worn step: nose at y, going back to y+run"""
    xs=np.linspace(-w/2,w/2,n+1); xs[1:-1]+=rng.normal(0,.05,n-1); d=lambda x: -.032*k*math.exp(-((x-cx)/(w*.22))**2); cx=rng.normal(0,w*.10); L=[]
    for x in xs: q=d(x)+rng.normal(0,.004); c=.022+abs(q)*.9+(rng.random()<.12)*rng.uniform(.02,.06); L.append([(x,y,z-rise-.01),(x,y+rng.normal(0,.004),z-c+q*.6),(x,y+c,z+q),(x,y+run*.6,z+q*.8),(x,y+run+.03,z+q*.25)])
    P=np.array(L); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(P[0],axis=0),axis=1))]); uv=np.zeros((n+1,5,2)); uv[...,0]=xs[:,None]/TILE[mat]; uv[...,1]=-s[None]/TILE[mat]; mb.grid(P,uv+rng.random(2),mat)
def stairs(mb,w,n,rise,run,mat='stone',side='wall',ruin=0.):
    r=mb.rng
    for i in range(n):
        ww=w
        if r.random()<ruin: # collapsed corner
            pass
        z=(i+1)*rise; y=i*run-n*run/2; m=MB(int(r.integers(1e6))); tread(m,w,y,z,run,rise,r,mat,max(4,int(w/.9))); mb.merge(m)
        jx=np.sort(r.uniform(-w/2+.5,w/2-.5,max(1,int(w/2.2))))
    H=n*rise; D=n*run
    for s in(-1,1):
        o=[(-D/2,0)]; 
        x=s*w/2; O=[(-D/2,0),(D/2,0),(D/2,H)]
        for i in range(n-1,-1,-1): O+=[(i*run-D/2,(i+1)*rise),(i*run-D/2,i*rise)] if i else [(-D/2,rise)]
        m=MB(1); m.panel([(a,b) for a,b in O],[],0,side,.9,True); mb.merge(m,R=rotz(math.pi/2*s) if s>0 else rotz(-math.pi/2)@np.diag([-1.,1,1]),t=(x,0,0),flip=s<0)
    mb.panel([(-w/2,0),(w/2,0),(w/2,H),(-w/2,H)],[],D/2,side,1.2,False)
def ramp_col(w,n,rise,run): D=n*run/2; H=n*rise; return np.array([(x,y,z) for x in(-w/2,w/2) for y,z in((-D-run*.5,0),(D,0),(D,H),(D-run*.5,H))])
@reg
def stair_4():
    mb=MB(51); stairs(mb,4,12,1/6,1/3); piece('stair_4',mb,[ramp_col(4,12,1/6,1/3)])
@reg
def stair_8():
    mb=MB(52); stairs(mb,8,12,1/6,1/3); piece('stair_8',mb,[ramp_col(8,12,1/6,1/3)])
@reg
def stair_2():
    """narrow rampart flight, 2 m wide, 3 m rise over 4.5 m"""
    mb=MB(53); stairs(mb,2,18,1/6,.25,'stone','block'); piece('stair_2',mb,[ramp_col(2,18,1/6,.25)])
@reg
def stair_ruin():
    """4 m flight with collapsed right flank and loose blocks"""
    mb=MB(54); r=mb.rng; n=12
    for i in range(n):
        w=4-(0 if i<2 else max(0,1.1+.9*math.sin(i*.55)+r.normal(0,.25))); m=MB(i+7); tread(m,w,i/3-2,(i+1)/6,1/3,1/6,r,'stone',4); mb.merge(m,t=(-(4-w)/2,0,0)); x=2-(4-w); mb.poly([(x,i/3-2,0),(x,i/3-2+.36,0),(x,i/3-2+.36,(i+1)/6),(x,i/3-2,(i+1)/6)],'rubble')
        if w<3.9 and r.random()<.8: s=r.uniform(.22,.5,3); mb.block((x+r.uniform(.1,.9),i/3-2+.1,max(.1,(i+1)/6*r.uniform(.1,.5))),s,'stone',.05,.04,R=rotz(r.uniform(0,3))@rotx(r.uniform(-.5,.5)),chip=.6)
    O=[(-2,0),(2,0),(2,2)]
    for i in range(n-1,-1,-1): O+=[(i/3-2,(i+1)/6),(i/3-2,i/6)] if i else [(-2,1/6)]
    m=MB(1); m.panel(O,[],0,'wall',.9,True); mb.merge(m,R=rotz(-math.pi/2)@np.diag([-1.,1,1]),t=(-2,0,0),flip=True); mb.panel([(-2,0),(1.2,0),(1.2,2),(-2,2)],[],2,'wall',1.2,False)
    c=ramp_col(4,12,1/6,1/3); c[:,0]=np.where(c[:,0]>0,1.1,c[:,0]); piece('stair_ruin',mb,[c])
@reg
def stair_cheek():
    """stepped cheek wall with piers for either side of a 2 m rise flight; 4.6 long, .7 wide"""
    mb=MB(55); a=[(-2.3,0),(2.3,0),(2.3,2.75),(-2.3,.75)]; m=MB(2); solid(m,a,.6,'wall'); p=np.array([(2.35,2.78),(-2.35,.70)])[::-1]; m.sweep(np.stack([p[:,0],0*p[:,0],p[:,1]],1),[(-.40,-.10),(-.40,.06),(-.30,.14),(0,.20),(.30,.14),(.40,.06),(.40,-.10)][::-1],'stone',side=(0,-1,0),caps=True); mb.merge(m,R=rotz(math.pi/2))
    for y,h in((-2.3,1.25),(2.3,3.25)): mb.block((0,y,h/2),(.86,.86,h),'wall',.03,.01,skip=('-z',)); mb.block((0,y,h+.09),(1.04,1.04,.2),'stone',.05,.01); mb.block((0,y,h+.24),(.74,.74,.14),'stone',.06,.01); mb.block((0,y,.16),(1.02,1.02,.34),'stone',.05,.01,skip=('-z',))
    piece('stair_cheek',mb,[np.array([(x,y,z) for x in(-.35,.35) for y,z in((-2.3,0),(-2.3,.9),(2.3,2.9),(2.3,0))]),((0,-2.3,.65),(.9,.9,1.3)),((0,2.3,1.7),(.9,.9,3.4))])
def flags(mb,x0,x1,y0,y1,th=.18,skip=None,mat='slab',jit=1.,row=(.62,1.05),lens=(.7,1.5),gap=.012,bottom=False):
    """individually laid slabs, tops near z=0; outer joints stay on the grid"""
    r=mb.rng; y=y0
    while y<y1-1e-6:
        h=r.uniform(*row); h=y1-y if y1-y-h<row[0] else h; x=x0
        while x<x1-1e-6:
            w=r.uniform(*lens); w=x1-x if x1-x-w<lens[0] else w; c=(x+w/2,y+h/2)
            if not(skip and skip(*c)):
                t=r.normal(0,.0055*jit,2); R=rotx(t[0])@roty(t[1]); dz=r.normal(-.004,.007*jit); mb.block((c[0],c[1],-th/2+dz),(w-gap,h-gap,th),mat,.016,.004,R=R,chip=.22,skip=('-z',) if not bottom else ())
            x+=w
        y+=h
@reg
def floor_a(): mb=MB(61); flags(mb,-2,2,-2,2); mb.poly([(-2,-2,-.07),(2,-2,-.07),(2,2,-.07),(-2,2,-.07)],'mud'); piece('floor_a',mb,[((0,0,-.25),(4,4,.5))],ground=False,ao_dist=.4,grime_h=99.,grime=.7)
@reg
def floor_b(): mb=MB(62); flags(mb,-2,2,-2,2,jit=2.6,row=(.5,.8),lens=(.55,1.1),skip=lambda x,y: n3((x,y,3.),.9)>.20); mb.poly([(-2,-2,-.10),(2,-2,-.10),(2,2,-.10),(-2,2,-.10)],'mud'); piece('floor_b',mb,[((0,0,-.25),(4,4,.5))],ground=False,ao_dist=.4,grime_h=99.,grime=.9)
@reg
def floor_c():
    """broken patch, slabs heaved by roots"""
    mb=MB(63); flags(mb,-2,2,-2,2,jit=5.,row=(.7,1.1),lens=(.8,1.6)); p=mb.pts(); q=np.array([.10*math.exp(-((x-.3)**2+(y+.2)**2)/.9)+.03*n3((x,y,0),1.2) if max(abs(x),abs(y))<1.95 else 0 for x,y,z in p]); p=p+np.stack([0*q,0*q,q],1); mb.P=[p]; mb.poly([(-2,-2,-.08),(2,-2,-.08),(2,2,-.08),(-2,2,-.08)],'mud'); piece('floor_c',mb,[((0,0,-.25),(4,4,.5))],ground=False,ao_dist=.4,grime_h=99.,grime=.9)
@reg
def floor_edge():
    """4 x 4 patch whose front edge (+Z in Godot) is broken away: transitions stone floor -> earth / void"""
    mb=MB(64); flags(mb,-2,2,-2,2,th=.30,jit=2.,skip=lambda x,y: y<-1.0+.9*n3((x,1.,0),.8)-.2,bottom=True); 
    for i in range(7): x=mb.rng.uniform(-1.9,1.9); mb.block((x,-1.6+mb.rng.normal(0,.25),-.12),mb.rng.uniform(.2,.5,3)*V(1,1,.6),'stone',.04,.03,R=rotz(mb.rng.uniform(0,3)),chip=.6)
    piece('floor_edge',mb,[((0,.5,-.25),(4,3,.5))],ground=False,ao_dist=.4,grime_h=99.)
@reg
def floor_ward():
    """irregular ward paving 4x4 (cheap, textured)"""
    mb=MB(65); g=np.linspace(-2,2,13); P=np.array([[(x,y,.045*n3((x,y,0),.8)*min(1,(2-max(abs(x),abs(y)))/.5)) for y in g] for x in g]); mb.grid(P,P[...,:2]*V(1,-1)/2.4,'flag'); piece('floor_ward',mb,[((0,0,-.25),(4,4,.5))],ground=False,ao_dist=.4,grime_h=99.,grime=.5)
@reg
def floor_nave():
    """cheap 8x8 nave floor (slab texture, gently uneven) for large areas"""
    mb=MB(66); g=np.linspace(-4,4,17); P=np.array([[(x,y,.018*n3((x,y,0),.6)*min(1,(4-max(abs(x),abs(y)))/.5)) for y in g] for x in g]); mb.grid(P,P[...,:2]*V(1,-1)/4,'slab'); piece('floor_nave',mb,[((0,0,-.25),(8,8,.5))],ground=False,ao_dist=.4,grime_h=99.,grime=.5)
