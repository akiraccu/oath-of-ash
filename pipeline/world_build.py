"""THE LEVEL. Writes game/world/layout.json (pieces, colliders, lights, marks, encounters) and game/world/world.bin (terrain, masonry, scatter). Fixed seeds.
   python pipeline/world_build.py [--map out.png]     Godot space: +Y up, the whole path runs towards -Z, the eclipse hangs over -Z.
   Levels: grave +15 | Oathflame I +1 | bridge 0 | ward -4 | first terrace 0 | forecourt and rampart walk +4 | upper terrace +6 | cathedral floor +8 | ravine -38"""
import numpy as np, json, math, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from world_lib import *
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.environ.get('WORLD_OUT') or os.path.join(HERE,'..','game','world'); R=np.random.default_rng(1303)
clamp=lambda v,a,b: max(a,min(b,v)); lerp=lambda a,b,t: a+(b-a)*t
# ------------------------------------------------------------------ path and terrain
PATH=np.array([(3,166,15.8),(3,156,15.0),(2.2,149,14.6),(-3.5,140,12.4),(-7.5,131,10.0),(-4,122,7.4),(3.5,115,5.0),(4,108,2.9),(1,101,1.25),(0,94,1.0),(0,87,.35),(0,82,0.0),(0,78,0.0)],float)[::-1]
_px=PchipInterpolator(PATH[:,1],PATH[:,0]); _py=PchipInterpolator(PATH[:,1],PATH[:,2])
def px(z): return _px(np.clip(z,78,166))
def py(z): return _py(np.clip(z,78,166))
GRAVE=(3.0,156.0); FLAME1=(-3.2,96.5); FLAME2=(-11.5,-80.0); ARENA=(0.,8.,-132.); TREE=(-6.2,-10.5)
def rdist(x,z,x0,x1,z0,z1): dx=np.maximum(np.maximum(x0-x,x-x1),0); dz=np.maximum(np.maximum(z0-z,z-z1),0); return np.hypot(dx,dz)
DRIFT=[] # (x0,z0,x1,z1,height,width) ash blown against walls
def seg(x,z,a): x0,z0,x1,z1=a; vx,vz=x1-x0,z1-z0; t=np.clip(((x-x0)*vx+(z-z0)*vz)/(vx*vx+vz*vz+1e-9),0,1); return np.hypot(x-x0-t*vx,z-z0-t*vz)
def hill(x,z):
    p=px(z); d=x-p; L=np.maximum(-d,0); r=np.maximum(d,0); n=fbm(x*.09,z*.09,1); n2=fbm(x*.31,z*.31,2)
    h=py(z)+.10*np.minimum(L,14)+2.4*S(5,15,L)+11*S(17,33,L+4*n)+1.5*S(4,10,r)-2.6*S(11,24,r)
    h=h+7.5*S(163,178,z+3*n)+n*(.12+1.15*S(2.5,10,np.abs(d)))+n2*(.05+.22*S(1.5,5,np.abs(d)))
    w=1-S(7.5,14,np.hypot(x-FLAME1[0]-1,(z-FLAME1[1])*1.05)); h=lerp(h,1.0+.10*n2,w)
    w=1-S(0,3.5,rdist(x,z,9.5,28.5,89,99.5)); h=lerp(h,1.0+.03*n2,w)
    w=(1-S(5,11,np.abs(x)))*(1-S(84,91,z)); h=lerp(h,.02+.05*n2,w)
    # the opening grave: a flat shoulder
    w=1-S(3.4,6.5,np.hypot(x-GRAVE[0],(z-GRAVE[1]+.6)*.85)); h=lerp(h,15.0+.05*n2,w)
    return h
def castle(x,z):
    n=fbm(x*.10,z*.10,11); n2=fbm(x*.33,z*.33,12); ax=np.abs(x)
    c=np.where(z>-29.6,-4.,np.where(z>-41.6,0.,np.where(z>-72.4,4.,np.where(z>-88.,6.,7.55))))
    c=np.where((z>11.8)&(z<15.4),-4.,c); c=np.where(z>=15.4,-.35,c)
    k=np.where(z>-29.6,.07,np.where(z>-72.4,.11,.06)); c=c+n2*k*(z>-88)+.10*n*(z>-88)
    # tree mound
    c=c+np.where(z>-29.6,.75*(1-S(1.2,4.6,np.hypot(x-TREE[0],z-TREE[1]))),0)
    # wells under the stairs
    line=lambda z0,y0: y0+(z0-z)*.5-.55
    c=np.where((ax<4.7)&(z<-29.3)&(z>-37.4),line(-29.,-4.),c); c=np.where((ax<4.7)&(z<-41.3)&(z>-49.2),line(-41.,0.),c); c=np.where((ax<8.7)&(z<-70.9)&(z>-74.2),line(-70.,4.),c); c=np.where((ax<8.7)&(z<-86.7)&(z>-90.2),line(-85.8,6.)-.1,c)
    # west: rock and ruins beyond the cloister, then the void further up; east: the rampart stands on the edge
    west=2.2+.33*np.maximum(-23-x,0)+2.2*n+.5*n2; west=west-46*S(46,66,-x+5*n); c=np.where((x<-22.3)&(z>-29.6)&(z<15.4),west,c)
    we=S(25.5,46,-x+3.5*n); c=np.where((x<-21)&(z<=-29.6),lerp(c,np.where(z>-41.6,2.4,c-.5)-30*S(33,60,-x+5*n),np.maximum(we,S(21,25,-x)*(z>-41.6))),c)
    ed=np.where(z<-88,30.5,26.6); c=np.where(x>ed-.4,lerp(np.where(z>-41.6,-1.2,c-.25),-38.,S(0,12,x-ed-.6+1.8*n)),c)
    c=np.where((x>ed-12)&(z>19.3),c,c); c=lerp(c,-38,S(163.5,176,-z+2*n)); return c
def H0(x,z):
    x=np.asarray(x,float); z=np.asarray(z,float); n=fbm(x*.13,z*.13,21); firm=np.maximum(1-S(5,9,np.abs(x)),1-S(5.5,9,np.abs(x-24)))
    a=hill(x,z); a=lerp(a,-38,S(0,14,x-30.5+3*n)); b=castle(x,z); f=1-firm
    e=np.minimum(81.2-z+1.9*n*f-1.2*f,z-19.6+1.6*n*f-.6*f); s=S(0,11,e); y=np.where(z>50,a,b); return lerp(y,-38+5*fbm(x*.05,z*.05,31),s)
def H(x,z):
    x=np.asarray(x,float); z=np.asarray(z,float); y=H0(x,z)
    for a in DRIFT: d=seg(x,z,a[:4]); y=y+a[4]*np.exp(-(d/a[5])**2)*(.75+.5*vnoise(x*.55,z*.55,77))*(d<a[5]*3)
    return y
def h1(x,z): return float(H(np.array([x]),np.array([z]))[0])
def nrm(x,z,e=.6): return np.array([h1(x-e,z)-h1(x+e,z),2*e,h1(x,z-e)-h1(x,z+e)])/np.linalg.norm([h1(x-e,z)-h1(x+e,z),2*e,h1(x,z-e)-h1(x,z+e)])
# ------------------------------------------------------------------ document
D=dict(pieces=[],boxes=[],ramps=[],walls=[],fires=[],candles=[],lights=[],decals=[],marks={},spawns=[],areas=[],messages=[],props={},geo=[],mm=[],col=[]); B=Bin(); G=Geo()
SOFT='tomb_a tomb_b tomb_c tomb_d tomb_e cross_a cross_b cross_wood tomb_ledger fence_iron st_cherub sword_field brazier brazier_stone candle_stand candelabra pew pew_b jar coffin banner_stand post_lantern balustrade balustrade_b stump_a log_a tree_hanged tree_gnarl_a tree_gnarl_b tree_gnarl_c tree_dead_a cart well pillory lever oathflame sarcophagus altar pedestal rock_c rock_set_c'.split()
NOSH='gravel branches brambles roots_b skull candle_a candles rubble_c chain_sag stones_s'.split()
VR=dict(skull=30,candle_a=35,candles=45,branches=45,brambles=55,roots_b=45,rubble_c=70,raven=60,lantern=60,corpse_lie=70,corpse_sit=95,jar=60,sword_stuck_a=90,sword_stuck_b=90,candelabra=70,candle_stand=80,pew=90,pew_b=90,tomb_a=120,tomb_d=130,tomb_e=130,stump_a=90,log_a=120,gravel=70,chain_v=110,chain_sag=90,balustrade=190,balustrade_b=190,fence_iron=150)
def A(n,x,y,z,yaw=0,s=1.,pitch=0,roll=0,col=None,vr=None,sh=None,tag=None):
    sc=np.array([s]*3 if np.isscalar(s) else s,float); M=rot(yaw,pitch,roll)*sc[None,:]
    d=dict(n=n,t=[round(float(q),4) for q in M.T.ravel()]+[round(float(x),3),round(float(y),3),round(float(z),3)]); c=(4 if n in SOFT else 1) if col is None else col
    if c!=1: d['c']=c
    v=VR.get(n) if vr is None else vr
    if v: d['v']=v
    if (n in NOSH) if sh is None else not sh: d['s']=0
    if tag: d['g']=tag
    D['pieces'].append(d); return d
def T(n,x,z,yaw=0,s=1.,dy=0.,al=0.,pitch=0,roll=0,**k):
    """on the terrain; al = how far it leans with the slope"""
    if al>0: N=nrm(x,z); y=math.radians(yaw); f=np.array([math.sin(y),0,math.cos(y)]); r=np.array([math.cos(y),0,-math.sin(y)]); pitch+=al*math.degrees(math.atan2(np.dot(N,f),N[1])); roll-=al*math.degrees(math.atan2(np.dot(N,r),N[1]))
    return A(n,x,h1(x,z)+dy,z,yaw,s,pitch,roll,**k)
def xform(x,y,z,yaw=0,pitch=0,roll=0): m=np.eye(4); m[:3,:3]=rot(yaw,pitch,roll); m[:3,3]=[x,y,z]; return m
def box(x0,x1,y0,y1,z0,z1,layer=1,surf='stone',yaw=0): D['boxes'].append(dict(c=[(x0+x1)/2,(y0+y1)/2,(z0+z1)/2],s=[x1-x0,y1-y0,z1-z0],l=layer,m=surf,r=yaw))
def mason(mat,x0,x1,y0,y1,z0,z1,cope=0.,col=1,seed=0,step=.75,skip=(),surf='stone',cmat='stone',over=.08,amp=.035):
    """masonry block, optional coping course"""
    c=((x0+x1)/2,(z0+z1)/2); t=y1-(cope if cope else 0); G.mass(mat,(x1-x0,t-y0,z1-z0),xform(c[0],y0,c[1]),seed=seed,step=step,skip=skip,amp=amp)
    if cope: G.mass(cmat,(x1-x0+2*over,cope,z1-z0+2*over),xform(c[0],t,c[1]),step=.6,cham=.06,seed=seed+3,ao=.01,amp=amp*.8,faces=('-y',))
    if col: box(x0,x1,y0,y1,z0,z1,col,surf)
def slopewall(mat,x0,x1,z0,z1,yb,y0,y1,cope=.22,seed=0):
    """wall along z whose top runs from y0 at z0 to y1 at z1"""
    L=abs(z1-z0); w=x1-x0
    def shp(p,off=0.,h0=None): q=p.copy(); t=(q[:,2]+L/2)/L; t=np.clip(t if z1>z0 else 1-t,0,1); top=y0+(y1-y0)*t-yb; q[:,1]=np.where(True,q[:,1]/10.*(top-cope),0); return q
    G.mass(mat,(w,10.,L),xform((x0+x1)/2,yb,(z0+z1)/2),shape=shp,seed=seed)
    def shc(p): q=p.copy(); t=(q[:,2]+L/2)/L; t=np.clip(t if z1>z0 else 1-t,0,1); q[:,1]+=y0+(y1-y0)*t-cope; return q
    G.mass('stone',(w+.16,cope,L+.1),xform((x0+x1)/2,0,(z0+z1)/2),shape=shc,step=.6,cham=.06,seed=seed+5,ao=.01,faces=('-y',))
    D['ramps'].append(dict(x=[x0,x1],z=[z0,z1],y=[y0,y1],b=yb,l=1))
def fire(x,y,z,s=1.,light=1,smoke=1,tag=None): D['fires'].append([x,y,z,s,light,smoke]+([tag] if tag else []))
def wall(pts,y0,y1,layer=4): D['walls'].append(dict(p=[[round(float(a),2),round(float(b),2)] for a,b in pts],y=[y0,y1],l=layer))
def mark(n,x,y,z,yaw=180): D['marks'][n]=[x,y,z,yaw]
exec(open(os.path.join(HERE,'world_areas.py'),encoding='utf8').read())
# ------------------------------------------------------------------ terrain mesh
CELL=.75; X=np.arange(-69,51.01,CELL); Z=np.arange(-180,180.01,CELL)
def terrain():
    x,z=np.meshgrid(X,Z,indexing='ij'); y=H(x,z); sp=splat(x,z,y); nx,nz=x.shape
    gx=np.gradient(y,CELL,axis=0); gz=np.gradient(y,CELL,axis=1); n=np.stack([-gx,np.ones_like(gx),-gz],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    i=np.arange(nx*nz).reshape(nx,nz); a,b,c,d=i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]; flip=np.abs(y[:-1,:-1]-y[1:,1:])>np.abs(y[1:,:-1]-y[:-1,1:])
    t1=np.where(flip[...,None],np.stack([a,b,d],-1),np.stack([a,b,c],-1)); t2=np.where(flip[...,None],np.stack([b,c,d],-1),np.stack([a,c,d],-1))
    keep=np.ones(a.shape,bool); cx=x[:-1,:-1]+CELL/2; cz=z[:-1,:-1]+CELL/2; keep&=~((np.abs(cx-GRAVE[0])<.95)&(np.abs(cz-GRAVE[1])<1.55)); keep&=~((np.abs(cx)<23.2)&(cz<-111)&(cz>-158.5)) # grave, arena
    deep=np.maximum.reduce([y[:-1,:-1],y[1:,:-1],y[1:,1:],y[:-1,1:]])<-37.9; P=np.stack([x,y,z],-1).reshape(-1,3); N=n.reshape(-1,3); C=np.concatenate([sp,],-1).reshape(-1,4); cs=32
    for ix in range(0,nx-1,cs):
        for iz in range(0,nz-1,cs):
            k=keep[ix:ix+cs,iz:iz+cs]
            if not k.any(): continue
            f=np.concatenate([t1[ix:ix+cs,iz:iz+cs][k],t2[ix:ix+cs,iz:iz+cs][k]]); u,inv=np.unique(f,return_inverse=True); f=inv.reshape(-1,3); v=P[u]
            m=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,1]; f=np.where((m>0)[:,None],f[:,[0,2,1]],f)
            D['geo'].append(dict(mat='terrain',v=B.put(v),n=B.put(N[u]),c=B.put(C[u]),i=B.put(f,'i4'),sh=1))
            # colliders by surface, only where somebody can stand
            tri=v[f]; mid=tri.mean(1); w=C[u][f].mean(1); ok=(mid[:,0]>-34)&(mid[:,0]<34)&(mid[:,1]>-30)
            stone=(w[:,1]+w[:,3]>.45); mud=(w[:,2]>.5)&~stone
            for s,q in(('stone',ok&stone),('water',ok&mud),('dirt',ok&~stone&~mud)):
                if q.any(): D['col'].append(dict(m=s,f=B.put(tri[q].reshape(-1,3))))
def ring():
    """far hills: silhouettes in the haze"""
    a=np.linspace(0,2*np.pi,145)[:-1]; rr=np.array([30,110,150,200,260,340,440,560,700,880]); aa,r_=np.meshgrid(a,rr,indexing='ij'); x=np.cos(aa)*r_*.9-8; z=np.sin(aa)*r_*1.15
    r2=np.hypot(x,z); y=-44+10*fbm(x*.012,z*.012,41)+S(180,420,r2)*(34+62*np.maximum(0,fbm(x*.006,z*.006,43,5))+30*fbm(x*.02,z*.02,44)); y=np.where(np.abs(np.arctan2(x,-z))<.5,np.minimum(y,-30+12*fbm(x*.01,z*.01,45)),y); y[:,-1]-=90; y[:,0]=-60
    n,m=x.shape; i=np.arange(n*m).reshape(n,m); j=np.roll(i,-1,0); q=np.stack([i[:,:-1],j[:,:-1],j[:,1:],i[:,1:]],-1).reshape(-1,4); f=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); P=np.stack([x,y,z],-1).reshape(-1,3)
    k=np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]])[:,1]; f=np.where((k>0)[:,None],f[:,[0,2,1]],f); N=normals(P,f); rad=np.tile(rr,n)[f].max(1)
    for mat,sel in(('terrain',rad<=200),('far',rad>200)): # near slopes take part in the fog, the hills behind are silhouettes
        u,inv=np.unique(f[sel],return_inverse=True); D['geo'].append(dict(mat=mat,v=B.put(P[u]),n=B.put(N[u]),c=B.put(np.tile([.35,0,0,0],(len(u),1))),i=B.put(inv.reshape(-1,3),'i4'),sh=0,far=1))
def clearance():
    kit=json.load(open(os.environ['KIT'])) if 'KIT' in os.environ else {}; line=[(float(px(z)),z) for z in np.arange(153,79,-.5)]+[(0.,z) for z in np.arange(79,-107,-.5)]
    for p in D['pieces']:
        k=kit.get(p['n'])
        if not k or not k['c'] or p.get('c',1)==0 or p['n'] in('bridge_span','bridge_pier','stair_8','floor_a','floor_b','floor_c','grave_open','ramp_gate','cath_arcade','portal_main','front_center','vault_bay','cliff_d','cliff_a','cliff_b','cliff_c'): continue
        t=np.array(p['t']); M=t[:9].reshape(3,3).T; o=t[9:]; P=[]
        for c in k['c']:
            if 'pts' in c: q=np.array(c['pts']); T=np.array(c['t']); P.append((q@T[:9].reshape(3,3)+T[9:])@M.T+o)
        if not P: continue
        P=np.concatenate(P); lo,hi=P.min(0),P.max(0); y=[h1(x,z) for x,z in line[:1]]
        for x,z in line:
            if lo[0]-.5<x<hi[0]+.5 and lo[2]-.5<z<hi[2]+.5 and (abs(z)<1e9): 
                if hi[1]-(py(z) if z>79 else lo[1])>.35: print('  ON PATH',p['n'],[round(float(v),1) for v in o],'path',round(x,1),z); break
clearance(); terrain(); ring()
for (mat,*c),L in sorted(G.b.items(),key=lambda q:str(q[0])):
    o=0; V=[];N=[];U=[];C=[];F=[]
    for v,n,u,co,f in L: V.append(v);N.append(n);U.append(u);C.append(co);F.append(f+o); o+=len(v)
    V,N,U,C,F=map(np.concatenate,(V,N,U,C,F)); D['geo'].append(dict(mat=mat,v=B.put(V),n=B.put(N),u=B.put(U),t=B.put(tangents(V,N,U,F)),c=B.put(np.clip(C,0,1)),i=B.put(F,'i4'),sh=1))
B.write(os.path.join(OUT,'world.bin')); json.dump(D,open(os.path.join(OUT,'layout.json'),'w'),separators=(',',':'))
print('pieces',len(D['pieces']),'geo',len(D['geo']),'mm',[(m['mesh'],m['k']) for m in D['mm']][:6],len(D['mm']),'bin MB',round(B.o/1e6,2),'fires',len(D['fires']),'candles',len(D['candles']))
if '--map' in sys.argv:
    from PIL import Image,ImageDraw
    st=.25; xs=np.arange(-48,44,st); zs=np.arange(-170,176,st); x,z=np.meshgrid(xs,zs); y=H(x,z); gx=np.gradient(y,st,axis=1); gz=np.gradient(y,st,axis=0); sh=np.clip(.55-.35*gx-.35*gz,0.05,1)
    c=np.stack([sh*(.5+.5*S(-40,20,y))*k for k in(1,.95,.85)],-1); im=Image.fromarray((np.clip(c,0,1)*255).astype('u1')); d=ImageDraw.Draw(im); kit=json.load(open(os.environ['KIT'])); q=lambda a,b:((a+48)/st,(b+170)/st)
    for b in D['boxes']:
        if b['l']==1: a=b['s']; d.rectangle([q(b['c'][0]-a[0]/2,b['c'][2]-a[2]/2),q(b['c'][0]+a[0]/2,b['c'][2]+a[2]/2)],outline=(90,160,255))
    for p in D['pieces']:
        k=kit.get(p['n']); m=np.array(p['t']); M=m[:9].reshape(3,3).T; o=m[9:]
        if not k: continue
        aa=np.array([v['aabb'] for v in k['m']]); lo=aa[:,:3].min(0); hi=aa[:,3:].max(0); P=[M@np.array([a,0,b])+o for a,b in((lo[0],lo[2]),(hi[0],lo[2]),(hi[0],hi[2]),(lo[0],hi[2]))]; col=(255,200,90) if p.get('c',1)==1 else (120,255,140); d.polygon([q(v[0],v[2]) for v in P],outline=col)
        F=M@np.array([0,0,hi[2]])+o; d.line([q(o[0],o[2]),q(F[0],F[2])],fill=(255,90,60))
    for w in [q_ for q_ in D['walls'] if 'p' in q_]: d.line([q(*v) for v in w['p']],fill=(255,0,255),width=2)
    for s in D['spawns']: a=q(s['p'][0],s['p'][2]); d.ellipse([a[0]-5,a[1]-5,a[0]+5,a[1]+5],outline=(255,40,40),width=3)
    for n,m in D['marks'].items(): a=q(m[0],m[2]); d.text(a,n,fill=(255,255,255)); f=math.radians(m[3]); d.line([a,(a[0]+math.sin(f)*10,a[1]+math.cos(f)*10)],fill=(255,255,255),width=2)
    im=im.transpose(Image.Transpose.ROTATE_270) if '--rot' in sys.argv else im; im.save(sys.argv[sys.argv.index('--map')+1])
