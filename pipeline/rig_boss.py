"""rig_boss.py - VALZEIN, THE ASHEN SERAPH. Rebuilds the CC0 mint.gg 'armored-demon-lord' into a game character.
  source body armour (cut into rigid plates over a ball-jointed undersuit) + new claw hands, dragon wings, tattered cape and loincloth.
Stages (cached in SCRATCH/out/rig-boss/cache):  hand geom skin uv bake_body bake_wing bake_cloth export.   python rig_boss.py [stage ...]   (default: all)
Needs: numpy scipy numba pillow manifold3d scikit-image xatlas embreex opencv-python-headless (SCRATCH/tools/py). OOA_TS=1024 bakes quick half-size drafts."""
import sys,os,json,io; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gltf_kit import *
import manifold3d as mf
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from PIL import Image
OUT=SCRATCH+'/out/rig-boss'; CACHE=OUT+'/cache'; os.makedirs(CACHE,exist_ok=True)
SRC=SCRATCH+'/dl/mint/armored-demon-lord.glb'; GAME=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'game','char')
K=2.25; OFF=np.array([0,.9452,-.06])            # source units -> final metres (feet on y=0, skull top 3.70 m)
def M_(p): return (np.asarray(p,float)+OFF)*K
def ss(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)

# ================================================================ geometry helpers
def load_src():
    g=Glb(SRC); a=g.j['meshes'][0]['primitives'][0]; at=a['attributes']
    return [g.acc(at[k]).astype(float) for k in('POSITION','NORMAL','TEXCOORD_0')]+[g.acc(a['indices']).reshape(-1,3).astype(int)]
_SRC=[]
def src_manifold():
    if _SRC: return _SRC[0]
    P,N,UV,I=load_src(); u,inv=np.unique(np.round(P,6),axis=0,return_inverse=True); inv=inv.ravel(); vp=np.concatenate([u[inv],UV,N],1).astype('f4')
    first=np.full(len(u),-1); first[inv[::-1]]=np.arange(len(inv))[::-1]; mfrom=np.where(first[inv]!=np.arange(len(inv)))[0]
    m=mf.Manifold(mf.Mesh(vert_properties=vp,tri_verts=I.astype('u4'),merge_from_vert=mfrom.astype('u4'),merge_to_vert=first[inv[mfrom]].astype('u4'))).as_original(); _SRC.append(m); return m
def grid_solid(xs,ys,Z,zfar):
    """solid between the height field z=Z[iy,ix] and the plane z=zfar (either side)."""
    nx,ny=len(xs),len(ys); X,Y=np.meshgrid(xs,ys); A=np.stack([X,Y,Z],-1).reshape(-1,3); B=np.stack([X,Y,np.full_like(X,zfar)],-1).reshape(-1,3); n=nx*ny
    j,i=np.meshgrid(np.arange(ny-1),np.arange(nx-1),indexing='ij'); a=(j*nx+i).ravel(); b=a+1; c=a+nx+1; d=a+nx
    T=np.concatenate([np.stack(t,1) for t in((a,b,c),(a,c,d),(a+n,c+n,b+n),(a+n,d+n,c+n))]); q=lambda i,j:j*nx+i
    ring=np.array([q(i,0) for i in range(nx)]+[q(nx-1,j) for j in range(1,ny)]+[q(i,ny-1) for i in range(nx-2,-1,-1)]+[q(0,j) for j in range(ny-2,0,-1)]); r2=np.roll(ring,-1)
    T=np.concatenate([T,np.stack([ring,ring+n,r2+n],1),np.stack([ring,r2+n,r2],1)]); V=np.concatenate([A,B])
    if zfar>Z.max(): T=T[:,::-1]
    m=mf.Manifold(mf.Mesh(vert_properties=V.astype('f4'),tri_verts=T.astype('u4'))); assert m.volume()>0; return m
def ell(c,r,seg=24): return mf.Manifold.sphere(1.,seg).scale(tuple(np.broadcast_to(r,3).astype(float))).translate(tuple(np.asarray(c,float)))
def hull(*ms): return mf.Manifold.batch_hull(list(ms))
def biggest(m): return max(m.decompose(),key=lambda x:x.volume())
def inset(m,f=.955):
    """shrink a slab about its own centre in x/z so hulls built from it sit just under the skin (no z-fighting)"""
    b=m.bounding_box(); cx,cz=(b[0]+b[3])/2,(b[2]+b[5])/2; return m.translate((-cx,0,-cz)).scale((f,1,f)).translate((cx,0,cz))
def mirror(m): return m.mirror((1.,0.,0.))
def halfspace(n,d,size=4.):
    """solid {p: p.n >= d}"""
    n=np.asarray(n,float); n=n/np.linalg.norm(n); r=minrot([0,0,1.],n).as_matrix(); T=np.eye(4)[:3]; T[:,:3]=r; T[:,3]=n*d
    return mf.Manifold.cube((size,size,size),True).translate((0,0,size/2)).transform(T)
def _swap(m):
    me=m.to_mesh(); v=np.asarray(me.vert_properties)[:,[2,1,0]]; t=np.asarray(me.tri_verts)[:,::-1]; return mf.Manifold(mf.Mesh(vert_properties=v.astype('f4').copy(),tri_verts=t.astype('u4').copy()))

# ================================================================ 1. body: cut the fused statue into armour pieces (source units)
def back_cutter():
    """everything behind this height field (wings, cape) goes; the field itself becomes the new armoured back."""
    ax=np.array([0,.1,.17,.21,.26,.32,.42,.9]); ay=np.array([-1,-.8,-.45,-.05,.05,.15,.22,.3,.4,.45,.5,.56,.62,1])
    Z=np.array([[-.10,-.10,-.10,-.095,-.09,-.06,-.03,-.03]]*3+[[-.085,-.085,-.085,-.085,-.08,-.06,-.05,-.05],[-.080,-.080,-.080,-.080,-.08,-.06,-.05,-.05],[-.092,-.092,-.088,-.080,-.08,-.07,-.06,-.06],
     [-.099,-.100,-.094,-.086,-.084,-.08,-.07,-.07],[-.099,-.103,-.096,-.086,-.082,-.08,-.07,-.07],[-.084,-.092,-.086,-.078,-.076,-.07,-.06,-.06],[-.068,-.074,-.070,-.066,-.06,-.05,-.05,-.05],[-.044,-.050,-.048,-.05,-.05,-.05,-.05,-.05]]
     +[[-.02,-.03,-.04,-.05,-.05,-.05,-.05,-.05]]*3)
    xs=np.linspace(-.9,.9,91); ys=np.linspace(-1,1,101); f=PchipInterpolator(ay,Z,axis=0)(ys)
    return grid_solid(xs,ys,np.stack([PchipInterpolator(ax,r)(np.abs(xs)) for r in f]),-1.)
# landmarks in source units (left side, +X) - read off measuring grids and cross sections
SH=np.array([.215,.350,.030]); EL=np.array([.308,.105,.042]); WR=np.array([.374,-.108,.078]); HIP=np.array([.100,-.085,.055]); KN=np.array([.143,-.425,.062]); AN=np.array([.188,-.815,.005]); BALL=np.array([.222,-.930,.140])
SPINE=dict(pelvis=(0,-.09,.020),spine_01=(0,.03,.045),spine_02=(0,.14,.055),spine_03=(0,.26,.045),neck_01=(0,.43,.020),Head=(0,.515,.045))
def surf_x(ys,zs,f,xfar=.9):
    """solid x >= f(y,z)"""
    return _swap(grid_solid(np.asarray(zs,float),np.asarray(ys,float),np.array([[f(y,z) for z in zs] for y in ys],float),xfar))
def surf_y(xs,zs,f,yfar):
    """solid between y=f(x,z) and y=yfar"""
    m=grid_solid(np.asarray(xs,float),np.asarray(zs,float),np.array([[f(x,z) for x in xs] for z in zs],float),yfar); me=m.to_mesh()
    return mf.Manifold(mf.Mesh(vert_properties=np.asarray(me.vert_properties)[:,[0,2,1]].astype('f4').copy(),tri_verts=np.asarray(me.tri_verts)[:,::-1].astype('u4').copy()))
def cut_body():
    B=biggest(src_manifold()-back_cutter()); parts={}
    # loincloth: shave everything in front of the pelvis below the belt plate's V edge (a new one is hung there later)
    xs=np.linspace(-.0975,.0975,40); ys=np.linspace(-.95,-.010,189); X,Y=np.meshgrid(xs,ys); vee=-.013-.068*(1-np.abs(X)/.106)
    zf=np.interp(Y,[-.95,-.20,-.17,-.12,-.05,0],[.1745,.1735,.1690,.1600,.1560,.1560]); zf=np.where(Y>vee,.30,zf); B=biggest(B-grid_solid(xs,ys,zf,.5))
    def side(B):
        """left side pieces -> (remainder, {name: solid})"""
        out={}
        # hand off just under the cuff rim
        ax=(WR-EL)/np.linalg.norm(WR-EL); B=B-(halfspace(ax,float(ax@WR)+.004,1.)^ell(WR+ax*.12,(.14,.20,.16)))
        # --- pauldron: a shell sliding over the shoulder ball
        yt=[.15,.20,.25,.28,.30,.32,.34,.36,.38,.40,.42,.44,.46,.48,.50,.53,.60]
        ff=PchipInterpolator(yt,[.19,.19,.182,.180,.172,.140,.120,.1125,.112,.125,.133,.142,.150,.158,.166,.170,.172])   # groove against the breastplate
        fb=PchipInterpolator(yt,[.19,.19,.186,.182,.178,.176,.176,.176,.178,.180,.182,.184,.186,.188,.190,.190,.190])     # groove against the back
        R=surf_x(np.linspace(.15,.60,46),np.linspace(-.2,.35,45),lambda y,z:fb(y)+(ff(y)-fb(y))*ss(-.02,.09,z))^halfspace([0,1,0],.2185,2.)
        P0=biggest(B^R); arm_in=hull(ell([.246,.250,.031],(.074,.05,.079)),ell(EL,(.086,.05,.088)))
        cav=hull(ell(SH+[.010,-.020,.006],(.098,.095,.088)),ell([.245,.18,.031],(.080,.05,.084)),ell([.10,.33,.03],(.05,.085,.080)))
        out['pauldron']=biggest(P0-cav); B=B-P0
        # --- vambrace: cut along the groove behind the elbow fin, hollow top
        G=surf_y(np.linspace(.15,.55,81),np.linspace(-.2,.35,12),lambda x,z:np.interp(x,[.20,.245,.29,.345,.352,.5],[.066,.076,.092,.140,.24,.30]),-.6)
        V0=biggest(B^G^mf.Manifold.cube((.40,.55,.40)).translate((.232,-.25,-.12))); out['vambrace']=biggest(V0-hull(ell(EL,(.057,.050,.064)),ell(EL+[-.022,.10,0],(.074,.05,.080)))); B=B-V0
        # open gauntlet cuff: a hollow mouth with the wrist running into it (arm frame: x=e1, y=elbow->wrist, z=e2, origin = wrist)
        ax_=(np.array(WR)-EL)/np.linalg.norm(np.array(WR)-EL); e1=np.cross(ax_,[0,0,1.]); e1/=np.linalg.norm(e1); e2=np.cross(e1,ax_); fr=np.column_stack([e1,ax_,e2,WR]); disc=lambda x,t,z,rx,rz:ell((x,t,z),(rx,.002,rz),28)
        cav=hull(disc(-.008,.012,-.002,.062,.058),disc(-.0105,-.030,.0,.045,.050),disc(-.006,-.056,.0,.028,.030)).transform(fr); stub=hull(ell((0,-.070,0),(.023,.006,.024),20),ell((0,-.026,0),(.0215,.012,.0235),20)).transform(fr); out['vambrace']=biggest((out['vambrace']-cav)+stub)
        # --- upper arm (undersuit) with a ball at each end
        A0=biggest(B^surf_x(np.linspace(-.1,.42,30),[-.3,.4],lambda y,z:.1765)^halfspace([0,1,0],.05,2.)); B=B-A0
        A1=A0^arm_in; slab=mf.Manifold.cube((1.,.013,1.)).translate((-.2,.203,-.5)); out['arm']=A1+hull(ell(SH,(.069,.071,.071)),inset(biggest(A1^slab)))+ell(EL,(.054,.052,.058))
        # --- hip plate: lifted off along the notches in front of and behind the thigh
        yn=[-.30,-.24,-.20,-.16,-.12,-.08,-.05,-.02,.01,.06]; xf=PchipInterpolator(yn,[.215,.200,.180,.166,.151,.128,.110,.128,.150,.160]); xb=PchipInterpolator(yn,[.215,.205,.186,.168,.148,.126,.108,.136,.150,.160])
        xm=PchipInterpolator(yn,[.235,.2215,.206,.193,.183,.173,.167,.161,.1605,.162]); zf=PchipInterpolator(yn,[.137,.137,.150,.152,.155,.153,.155,.154,.14,.14]); zb=PchipInterpolator(yn,[.01,.0,-.008,-.018,-.026,-.036,-.047,-.024,-.01,-.01])
        def tc(y,z):
            a,b=float(zb(y)),float(zf(y)); u=(z-a)/(b-a); e=xb(y)+(xf(y)-xb(y))*np.clip(u,0,1)
            return e+(xm(y)-e)*np.sqrt(max(0,1-(2*u-1)**2))-.05*max(0,-u,u-1)
        T0=biggest(B^surf_x(np.linspace(-.30,.06,28),np.linspace(-.12,.22,32),tc)); out['tasset']=T0; B=B-T0
        # --- greave with a hollow, open knee; boot on an ankle ball
        half=mf.Manifold.cube((.5,1.,.8)).translate((0,-1.,-.35))
        up=surf_y(np.linspace(-.1,.45,40),np.linspace(-.3,.4,40),lambda x,z:-.373-.15*(.21-x)-.10*max(0,.05-z),-1.2); lo=surf_y(np.linspace(-.1,.45,40),np.linspace(-.3,.4,40),lambda x,z:-.8300+.29*(x-.22)+.27*z,-1.2)
        L0=biggest(B^half^up); B=B-L0; boot=biggest(L0^lo); G0=biggest(L0-lo)
        out['greave']=biggest(G0-hull(ell([.141,-.355,.068],(.090,.06,.0865)),ell(KN,(.082,.055,.082)))-hull(ell([.186,-.80,.010],(.052,.03,.056)),ell([.186,-.87,.012],(.068,.02,.070))))
        out['boot']=boot+ell(AN+[0,-.01,0],(.047,.06,.050))
        slab=mf.Manifold.cube((.5,.014,1.)).translate((.0,-.366,-.5)); out['knee']=hull(inset(biggest(B^slab)),ell(KN,(.077,.066,.0785)))
        # pointed knee cop riding between thigh and greave (its own half-following bone)
        pts=lambda k,dz:[[KN[0]+k*x,KN[1]+.004+k*y,z+dz] for x,y,z in ((-.088,.046,.085),(.092,.046,.085),(-.094,-.004,.080),(.100,-.004,.080),(-.066,-.062,.095),(.070,-.062,.095),(0,.078,.120),(0,-.098,.120),(0,.050,.176),(0,-.004,.192),(0,-.060,.176),(-.052,.036,.164),(.054,.036,.164),(-.060,-.008,.168),(.062,-.008,.168),(-.040,-.052,.164),(.042,-.052,.164))]
        hp=lambda q: mf.Manifold.hull_points(np.array(q,'f4')); cop=hull(*[ell([KN[0]+(q[0]-KN[0])*.86,KN[1]+(q[1]-KN[1])*.88,q[2]-.016],(.0165,.0125,.0165),14) for q in pts(1.,0)]); inner=hp(pts(.88,-.013))+hp(pts(.80,-.06)); fin=hp([[KN[0]+x,KN[1]+y,z] for x,y,z in((.085,.034,.10),(.088,-.040,.10),(.074,.0,.150),(.128,.062,.060),(.132,.018,.052),(.120,-.022,.066),(.110,.030,.092))])
        out['kneecop']=(cop-inner)+(fin-inner)
        return B,out
    T,L=side(B); T2,Rr=side(mirror(T)); T=biggest(mirror(T2))
    for k in L: parts[k+'_l']=L[k]; parts[k+'_r']=mirror(Rr[k])
    parts['greave_r']=biggest(parts['greave_r']-mf.Manifold.cube((.06,.150,.3)).translate((-.3125,-.585,-.1)))      # stray strap loop
    parts['torso']=T; return parts
def arr(m):
    me=m.to_mesh(); return np.asarray(me.vert_properties).astype(float),np.asarray(me.tri_verts).astype(int),me

# ---------------- mesh records.  A record = dict(name, P (final metres), N, F, SUV (source uv or -1), REG (per vertex material region), J, W)
def crease_normals(P,F,deg=42):
    """split vertices where faces meet sharper than deg -> (P2 index map, N, F2)"""
    u,w=np.unique(np.round(P,6),axis=0,return_inverse=True); w=w.ravel(); fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); a2=np.linalg.norm(fn,axis=1); un=fn/(a2[:,None]+1e-20); c=np.cos(np.radians(deg))
    order=np.argsort(w[F].ravel()); cv=w[F].ravel()[order]; fi=order//3; starts=np.r_[0,np.where(np.diff(cv))[0]+1,len(cv)]; CN=np.zeros((F.size,3))
    for s,e in zip(starts[:-1],starts[1:]):
        f=fi[s:e]; n=un[f]; m=(n@n.T)>c; CN[order[s:e]]=m@fn[f]
    CN/=np.linalg.norm(CN,axis=1,keepdims=True)+1e-20; return CN.reshape(-1,3,3)
def rec_from_manifold(m,name,src_id,region,crease=42):
    """explode a boolean result into corners, keep source normals/uv on original faces, weld identical corners again."""
    v,t,me=arr(m); ri=np.asarray(me.run_index); ro=np.asarray(me.run_original_id); isrc=np.zeros(len(t),bool)
    for k in range(len(ro)): isrc[ri[k]//3:ri[k+1]//3]=(ro[k]==src_id)
    P=M_(v[:,:3]); CN=crease_normals(P,t,36 if name.startswith('kneecop') else crease); 
    if v.shape[1]>=8:
        sn=v[:,5:8][t]; l=np.linalg.norm(sn,axis=2,keepdims=True); ok=isrc[:,None,None]&(l>.5); CN=np.where(ok,sn/np.maximum(l,1e-9),CN); uv=np.where(isrc[:,None,None],v[:,3:5][t],-1.)
    else: uv=np.full((len(t),3,2),-1.)
    C=np.concatenate([P[t],CN,uv],2).reshape(-1,8); key=np.round(C*[1e5]*1,0) if False else np.round(C*np.array([1e5]*3+[200]*3+[8192]*2)); u,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); C=C[ix]
    F=inv.ravel().reshape(-1,3); a=np.linalg.norm(np.cross(C[F[:,1],:3]-C[F[:,0],:3],C[F[:,2],:3]-C[F[:,0],:3]),axis=1); keep=a>1e-9; F=F[keep]
    return dict(name=name,P=C[:,:3],N=C[:,3:6]/np.linalg.norm(C[:,3:6],axis=1,keepdims=True),SUV=C[:,6:8],F=F,REG=np.full(len(C),region,'i4'),SRC=isrc[keep])

# ================================================================ 2. claw hands (signed distance field, left-hand local space, metres)
HS=1.95                          # canonical finger offsets are scaled by this
GRIP=np.array([.074,.166,-.004]) # weapon_l origin in hand_l space (mirrored X for the right hand): palm surface + radius of a 9 cm hilt
def canon_hand():
    s=load_skeleton(); P,Q=s.fk(); i=s.ix['hand_l']; iq=R.from_quat(Q[i]).inv(); return {n[:-2]:iq.apply(P[k]-P[i])*HS for k,n in enumerate(s.names) if n.endswith('_l') and any(f in n for f in('index','middle','ring','pinky','thumb'))}
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b+(a-b)*h-k*h*(1-h)
def sd_cone(p,a,b,ra,rb):
    a,b=np.asarray(a,float),np.asarray(b,float); d=b-a; t=np.clip((p-a)@d/(d@d),0,1); return np.linalg.norm(p-a-t[...,None]*d,axis=-1)-(ra+(rb-ra)*t)
def sd_ell(p,c,r,rot=None):
    q=p-np.asarray(c,float); r=np.asarray(r,float); q=q if rot is None else q@rot; k0=np.linalg.norm(q/r,axis=-1); k1=np.linalg.norm(q/(r*r),axis=-1); return k0*(k0-1)/(k1+1e-9)
FING=('index','middle','ring','pinky')
def hand_sdf(p):
    j=canon_hand(); d=np.full(p.shape[:-1],9.); X,Y,Z=p[...,0],p[...,1],p[...,2]
    # flesh: metacarpals melted together, flat palm side, thick heel
    for f,r in zip(FING,(.027,.029,.028,.025)): d=smin(d,sd_cone(p,[-.002,.02,j[f+'_01'][2]*.50],j[f+'_01']+[-.002,-.006,0],.036,r),.02)
    d=smin(d,sd_ell(p,[.004,.070,.026],[.026,.062,.030]),.02); d=smin(d,sd_ell(p,[.002,.080,-.050],[.026,.065,.026]),.02)
    d=np.maximum(d,-(sd_ell(p,[.062,.150,-.006],[.036,.060,.085])))              # hollow of the palm
    d=smin(d,sd_ell(p,[0,-.005,0],[.048,.075,.062]),.02)                          # wrist, runs up into the cuff
    # pitched steel plates on the back of the hand: a flared chevron over the metacarpals and a narrower lame at the wrist
    def roof(y0,y1,w0,w1,h,slope,chev,zc=0.,base=-.010):
        zz=Z-(-.012*np.clip(Y/.2,0,1)+zc); az=np.abs(zz); t=np.clip((Y-y0)/(y1-y0),0,1); w=w0+(w1-w0)*t
        return np.maximum.reduce([(-X-(h+.010*t-slope*az))*.94,az-w,(Y-(y1-chev*az))*.96,(y0-Y),X-base])
    d=np.minimum(d,roof(.030,.232,.056,.098,.046,.23,.42)); d=np.minimum(d,roof(-.030,.052,.062,.074,.058,.30,-.10)); d=np.minimum(d,np.maximum(roof(.05,.212,.012,.020,.060,.9,.2),X+.02))
    for f,(r1,r2,r3) in zip(FING,((.0220,.0200,.0172),(.0230,.0208,.0180),(.0222,.0200,.0172),(.0196,.0180,.0156))):
        a,b,c,e=[j[f'{f}_{k}'] for k in('01','02','03','04_leaf')]
        g=np.minimum(np.minimum(sd_cone(p,a,b,r1,r2),sd_cone(p,b,c,r2,r3)),sd_cone(p,c,e,r3,r3*.80)); d=smin(d,g,.006)
        for q0,q1,r in((a,b,r1),(b,c,r2),(c,e,r3)):                               # lobster-tail lames: each flares and ends in a step over the next joint
            L=np.linalg.norm(q1-q0); t=(Y-q0[1])/L; zz=np.abs(Z-(q0[2]+(q1[2]-q0[2])*np.clip(t,0,1))); w=r*(1.02+.26*np.clip(t,0,1))
            pl=np.maximum.reduce([(-(X-q0[0])-(w*1.16-.42*zz))*.92,zz-w,(t-1.06+.35*zz/r)*L,(-.10-t)*L,(X-q0[0])-.002]); d=np.minimum(d,pl)
        t=e-c; t/=np.linalg.norm(t); k0=e-t*.018; k1=e+t*.046+[.008,0,0]; k2=e+t*.098+[.044,0,0]
        d=np.minimum(d,smin(sd_cone(p,k0,k1,r3*1.02,r3*.70),sd_cone(p,k1,k2,r3*.70,.0010),.008))
        d=np.minimum(d,sd_cone(p,a+[-.018,-.016,0],a+[-.062,.020,0],.0165,.0010))      # knuckle spike
    a,b,c,e=[j[f'thumb_{k}'] for k in('01','02','03','04_leaf')]
    d=smin(d,sd_cone(p,a+[.0,.0,-.006],b,.034,.0265),.02); d=smin(d,np.minimum(sd_cone(p,b,c,.0245,.0215),sd_cone(p,c,e,.0215,.0170)),.008)
    t=(e-c)/np.linalg.norm(e-c); k1=e+t*.040+[.002,.006,-.006]; d=np.minimum(d,smin(sd_cone(p,e-t*.014,k1,.0190,.0130),sd_cone(p,k1,e+t*.080+[.010,.026,-.022],.0130,.0010),.008))
    n=np.array([-.62,.0,.78]); n=n-t*(n@t); n/=np.linalg.norm(n); m=np.cross(t,n)
    for q0,q1,r in((b,c,.0250),(c,e,.0215)):
        L=np.linalg.norm(q1-q0); q=p-q0; u=(q@t)/L; zz=np.abs(q@m); w=r*(1.02+.26*np.clip(u,0,1)); d=np.minimum(d,np.maximum.reduce([((q@n)-(w*1.16-.42*zz))*.92,zz-w,(u-1.06+.35*zz/r)*L,(-.10-u)*L,-(q@n)-.002]))
    return d
def make_hand(step=.0044):
    from skimage.measure import marching_cubes
    lo=np.array([-.095,-.095,-.135]); hi=np.array([.215,.56,.225]); n=np.ceil((hi-lo)/step).astype(int); ax=[lo[i]+np.arange(n[i])*step for i in range(3)]
    D=np.stack([hand_sdf(np.stack(np.meshgrid([x],ax[1],ax[2],indexing='ij'),-1))[0] for x in ax[0]]); V,F,_,_=marching_cubes(D,0,spacing=(step,)*3); V+=lo
    F=F[:,::-1]; v0=V[F]; 
    if np.einsum('ij,ij',v0[:,0],np.cross(v0[:,1],v0[:,2]))<0: F=F[:,::-1]
    m=mf.Manifold(mf.Mesh(vert_properties=V.astype('f4'),tri_verts=F.astype('u4').copy())); m=biggest(m).simplify(.0012)
    v,t,_=arr(m); return v[:,:3],t

# ================================================================ 3. dragon wings (metres, left side; the right one is mirrored). Modelled and bound FULLY SPREAD.
WG=dict(root=(.33,2.88,-.32),elbow=(.94,3.36,-.66),wrist=(2.00,4.14,-.72),a1=(3.44,4.70,-.62),a2=(5.00,4.26,-.46),b1=(3.20,3.40,-.80),b2=(4.28,2.06,-.72),c1=(2.44,2.82,-.88),c2=(2.74,1.20,-.86),low=(.44,2.36,-.60))
WG={k:np.array(v) for k,v in WG.items()}
WBONES=[('1','root','elbow'),('2','elbow','wrist'),('3a','wrist','a1'),('3a_tip','a1','a2'),('3b','wrist','b1'),('3b_tip','b1','b2'),('3c','wrist','c1'),('3c_tip','c1','c2')]
WPAR={'1':'spine_03','2':'1','3a':'2','3a_tip':'3a','3b':'2','3b_tip':'3b','3c':'2','3c_tip':'3c'}
class Curve:
    """arc-length curve through control points, corners rounded."""
    def __init__(s,pts,round_=.18,n=400):
        P=np.array(pts,float); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; t=np.linspace(0,L[-1],n); Q=np.stack([np.interp(t,L,P[:,k]) for k in range(3)],1)
        w=int(round_/L[-1]*n)
        for _ in range(3):
            c=np.cumsum(np.vstack([np.repeat(Q[:1]*1,w+1,0)+(np.arange(-w-1,0)[:,None])*(Q[1]-Q[0]),Q,np.repeat(Q[-1:],w,0)+np.arange(1,w+1)[:,None]*(Q[-1]-Q[-2])]),0); Q=(c[2*w+1:]-c[:-2*w-1])/(2*w+1)
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; s.len=d[-1]; s.u=d/d[-1]; s.Q=Q; s.joint=L/L[-1]
    def __call__(s,t): t=np.asarray(t,float); return np.stack([np.interp(t,s.u,s.Q[:,k]) for k in range(3)],-1)
def tube(cv,rad,nl,na,flat=1.,up=(0,0,1.),t0=0.,t1=1.,tt=None):
    """rad(t,theta)->radius; returns P,F,(t,theta/2pi). theta=0 points along `up`. Ends: last ring collapses if radius ~0"""
    tt=np.linspace(t0,t1,nl) if tt is None else tt; C=cv(tt); T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); up=np.asarray(up,float); X=up-T*(T@up)[:,None]; X/=np.linalg.norm(X,axis=1,keepdims=True); Y=np.cross(T,X)
    th=np.linspace(0,2*np.pi,na+1); P=np.zeros((nl,na+1,3)); A=np.zeros((nl,na+1,2))
    for j,h in enumerate(th): r=rad(tt,np.full(nl,h)); P[:,j]=C+(X*np.cos(h)*flat+Y*np.sin(h))*r[:,None]; A[:,j]=np.stack([tt,np.full(nl,h/(2*np.pi))],1)
    P[:,-1]=P[:,0]; i,j=np.meshgrid(np.arange(nl-1),np.arange(na),indexing='ij'); a=(i*(na+1)+j).ravel(); b=a+1; c=a+na+1; d=c+1; F=np.concatenate([np.stack([a,b,d],1),np.stack([a,d,c],1)]); V=P.reshape(-1,3)
    return V,F,A.reshape(-1,2)
def vnormals(P,F,tol=1e-5):
    u,w=np.unique(np.round(P/tol),axis=0,return_inverse=True); w=w.ravel(); fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); a=np.zeros((len(u),3)); [np.add.at(a,w[F[:,c]],fn) for c in range(3)]; a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-20; return a[w]
def clip_mesh(P,F,A,f):
    """keep f>0 (per-vertex field), cutting triangles along f=0. A: per-vertex attributes."""
    ins=f>0; k=ins[F].sum(1); D=np.concatenate([P,A],1); out=[F[k==3]]; new={}; nv=[D]; n=len(D); add=[]
    def cut(a,b):
        nonlocal n
        key=(min(a,b),max(a,b))
        if key not in new: t=f[a]/(f[a]-f[b]); add.append(D[a]+t*(D[b]-D[a])); new[key]=n; n+=1
        return new[key]
    T=[]
    for tri in F[(k>0)&(k<3)]:
        for r in range(3):
            a,b,c=np.roll(tri,-r)
            if ins[a] and not ins[b] and not ins[c]: T.append((a,cut(a,b),cut(a,c))); break
            if ins[a] and ins[b] and not ins[c]: x,y=cut(b,c),cut(a,c); T+=[(a,b,x),(a,x,y)]; break
    D2=np.vstack([D]+([np.array(add)] if add else [])); F2=np.vstack([out[0]]+([np.array(T)] if T else [])).astype(int); u,inv=np.unique(F2,return_inverse=True); D2=D2[u]; return D2[:,:3],inv.reshape(-1,3),D2[:,3:]
def shell(P,F,A,th):
    """thin two-sided sheet with a rim. returns P,N,F,A,side"""
    N=vnormals(P,F); n=len(P); e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); d=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); u,ix,c=np.unique(e,axis=0,return_index=True,return_counts=True); bd=d[ix[c==1]]
    t=np.broadcast_to(np.asarray(th,float),(n,))[:,None]/2; V=np.concatenate([P+N*t,P-N*t]); NN=np.concatenate([N,-N]); FF=np.concatenate([F,F[:,::-1]+n]); a,b=bd[:,0],bd[:,1]
    # rim gets its own vertices so it shades as an edge
    rp=np.concatenate([V[a],V[b],V[a+n],V[b+n]]); m=len(bd); rn=np.cross(P[b]-P[a],N[a]); rn/=np.linalg.norm(rn,axis=1,keepdims=True)+1e-12; o=2*n; i=np.arange(m)
    FF=np.concatenate([FF,np.stack([o+i,o+2*m+i,o+3*m+i],1),np.stack([o+i,o+3*m+i,o+m+i],1)]); return np.concatenate([V,rp]),np.concatenate([NN,np.tile(rn,(4,1))]),FF,np.concatenate([A,A,A[a],A[b],A[a],A[b]]),np.concatenate([np.ones(n),-np.ones(n),np.zeros(4*m)])
def W4(n,d):
    """dict bone->weights(n) -> J names array / W"""
    names=list(d); M=np.stack([np.broadcast_to(np.asarray(d[k],float),(n,)) for k in names],1); o=np.argsort(-M,1)[:,:4]; w=np.take_along_axis(M,o,1)
    if o.shape[1]<4: z=4-o.shape[1]; o=np.pad(o,((0,0),(0,z))); w=np.pad(w,((0,0),(0,z)))
    w[w<.004]=0; w/=w.sum(1,keepdims=True); return np.array(names,object)[o],w
def spike(base,mid,tip,r,nl=12,na=10,flat=1.):
    cv=Curve([base,mid,tip],.05); return tube(cv,lambda t,h:r*(1-t)**.82*(1+.05*np.cos(4*h))+.0012,nl,na,flat)
def make_wing(seed=5):
    """-> list of records (left wing). ATT per vertex: [kind, a, b, c]  kind 0..2 membrane patch (s,tau,-) / 3 bone (t, theta, id)"""
    rng=np.random.default_rng(seed); g=WG; recs=[]; J=lambda c,k: c.joint[k]
    ca=Curve([g['wrist'],g['a1'],g['a2']],.35); cb=Curve([g['wrist'],g['b1'],g['b2']],.35); cc=Curve([g['wrist'],g['c1'],g['c2']],.35); arm=Curve([g['wrist'],g['elbow'],g['root'],g['low']],.10)
    def fw(c,f): 
        def w(t): k=ss(J(c,1)-.07,J(c,1)+.07,t); return {f'wing_l_{f}':1-k,f'wing_l_{f}_tip':k}
        return w
    def aw(t): k=ss(J(arm,1)-.05,J(arm,1)+.05,t); return {'wing_l_2':1-k,'wing_l_1':k}
    UVS=5.12
    def planar(P): return np.stack([(P[:,0]-.22)/UVS,(4.82-P[:,1])/UVS],1)
    # --- membranes
    for pi,(A,B,wa,wb,sc,nu,nv,sag) in enumerate(((ca,cb,fw(ca,'3a'),fw(cb,'3b'),.20,33,26,.13),(cb,cc,fw(cb,'3b'),fw(cc,'3c'),.17,29,26,.12),(cc,arm,fw(cc,'3c'),aw,.16,33,28,.16))):
        s=np.linspace(0,1,nu); T=.985-sc*np.sin(np.pi*s)**.75
        for _ in range(9): c0,w0,d0=rng.uniform(.10,.90),rng.uniform(.030,.075),rng.uniform(.03,.13); T-=d0*np.clip(1-np.abs(s-c0)/w0,0,1)**1.15
        T+=rng.normal(0,.008,nu)*np.sin(np.pi*s); T[[0,-1]]=.985
        S,Tn=np.meshgrid(s,np.linspace(.012,1,nv),indexing='ij'); tau=Tn*T[:,None]; P=A(tau)*(1-S[...,None])+B(tau)*S[...,None]
        w=np.linalg.norm(A(tau)-B(tau),axis=-1); bill=np.sin(np.pi*S)**1.2*np.minimum(w,1.4)*sag; rip=.012*np.sin(S*np.pi*7+tau*5)*np.sin(np.pi*S)*ss(.2,.7,tau); P[...,2]-=bill+rip
        i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); a=(i*nv+j).ravel(); b=a+1; c=a+nv; d=c+1; alt=((i+j)%2).ravel()==0
        F=np.concatenate([np.stack([a,b,d],1)[alt],np.stack([a,d,c],1)[alt],np.stack([a,b,c],1)[~alt],np.stack([b,d,c],1)[~alt]]); V=P.reshape(-1,3); at=np.stack([S.ravel(),tau.ravel()],1)
        # tears: elongated along the finger direction
        f=np.full(len(V),1.)
        for _ in range(5):
            h=np.array([rng.uniform(.12,.88),0]); h[1]=(T[int(h[0]*(nu-1))])*rng.uniform(.58,.90); q=at-h; ww=np.interp(h[1],[0,1],[.3,1.6]); r=np.sqrt((q[:,0]*ww/rng.uniform(.025,.065))**2+(q[:,1]*2.9/rng.uniform(.10,.24))**2); ang=np.arctan2(q[:,1],q[:,0]); f=np.minimum(f,r-1+.22*np.sin(3*ang+rng.uniform(0,6))+.12*np.sin(7*ang))
        if pi==2: q=at[:,1]; f=np.minimum(f,((1-at[:,0])-.045*(1.2+np.sin(q*47)+.7*np.sin(q*103+1))*ss(J(arm,2)+.02,J(arm,2)+.12,q)+1e-4)*6)
        V,F,at=clip_mesh(V,F,at,f); n0=np.cross(V[F[0,1]]-V[F[0,0]],V[F[0,2]]-V[F[0,0]]); F=F if n0[2]>0 else F[:,::-1]
        th=.010+.030*(np.exp(-at[:,0]*w.max()/.05)+np.exp(-(1-at[:,0])*w.max()/.05)); V,N,F,at,side=shell(V,F,at,th)
        W={}; 
        for d_,k in((wa(at[:,1]),1-at[:,0]),(wb(at[:,1]),at[:,0])):
            for n_,v_ in d_.items(): W[n_]=W.get(n_,0)+v_*k
        Jn,Wt=W4(len(V),W); recs.append(dict(name=f'membrane{pi}',P=V,N=N,F=F,UV=planar(V),ATT=np.column_stack([np.full(len(V),pi),at,side]),J=Jn,W=Wt))
    # --- bones: horn-like shafts with knuckles, tapering into claws past the membrane edge
    def bone(cv,rad,wf,nl,na,row,idn,tt=None,ulen=None,flat=1.):
        V,F,at=tube(cv,rad,nl,na,flat,tt=tt); Jn,Wt=W4(len(V),wf(np.clip(at[:,0],0,1))); u0,v0,px,h=row; UV=np.stack([(u0+at[:,0]*cv.len*px)/2048,(v0+at[:,1]*h)/2048],1)
        recs.append(dict(name=f'wbone{idn}',P=V,N=vnormals(V,F),F=F,UV=UV,ATT=np.column_stack([np.full(len(V),3),at,np.full(len(V),idn)]),J=Jn,W=Wt))
    def claw_ext(c,L,drop):
        T=c(1.)-c(.97); T/=np.linalg.norm(T); e=c(1.); return Curve(list(c(np.linspace(0,1,14)))+[e+T*L*.5+np.array([0,-drop*.3,0.02]),e+T*L*.9+np.array([-drop*.5,-drop,.05])],.03)
    for k,(c,f,r0) in enumerate(((ca,'3a',.090),(cb,'3b',.076),(cc,'3c',.074))):
        e=claw_ext(c,.30,.10); m=c.len/e.len; j=c.joint[1]*m
        def rad(t,h,r0=r0,j=j,m=m): 
            x=t/m; r=r0*(1.05-.62*np.clip(x,0,1)); r=r+r0*.42*np.exp(-((t-j)/.022)**2)+r0*.18*np.exp(-((t-j-.05)/.02)**2)+r0*.45*np.exp(-(t/.03)**2)       # knuckles
            r=r*(1+.10*np.cos(2*h)+.05*np.sin(t*38+h)*np.clip(1-x,0,1)); u=np.clip((t-m*.955)/(1-m*.955),0,1); return r*(1+.25*np.exp(-((u-.06)/.09)**2)*(u>0))*(1-u)**.8*np.sqrt(np.clip(1-(1-np.clip(t/.020,0,1))**2,0,1))+.0012
        base=fw(c,f); tt=np.unique(np.r_[0,.0015,.006,.013,.020,np.linspace(.03,1,38),np.linspace(j-.04,j+.07,9),np.linspace(m*.95,1,9)]); bone(e,rad,lambda t,base=base,m=m:base(np.clip(t/m,0,1)),len(tt),10,(8,1572+k*122,366,112),k,tt=tt)
    # arm: from inside the back, over the elbow, to the clawed wrist
    d=(g['root']-g['elbow']); d/=np.linalg.norm(d); ac=Curve([g['root']+d*.10,g['root'],g['elbow'],g['wrist']],.09); jr,je=ac.joint[1],ac.joint[2]
    def arad(t,h):
        r=np.interp(t,[0,jr,jr+.10,je-.12,je,je+.10,je+.25,.93,1],[.155,.160,.150,.112,.118,.112,.104,.078,.092]); r=r+.022*np.exp(-((t-je)/.03)**2); m=.10*np.cos(2*h+.4)+.05*np.cos(3*h+9*t)+.03*np.sin(5*h-6*t); return r*(1+m)*np.sqrt(np.clip(1-(1-np.clip(np.minimum(t/.045,(1-t)/.018),0,1))**2,0,1))+.0012
    def awf(t): k=ss(je-.035,je+.035,t); return {'wing_l_1':1-k,'wing_l_2':k}
    at_=np.unique(np.r_[0,.003,.013,.028,.045,np.linspace(.065,.97,38),.982,.988,.994,.9985,1]); bone(ac,arad,awf,len(at_),14,(1290,1572,328,300),3,tt=at_)
    # horn claw on the wrist, a counter-claw, elbow spur and thorns along the leading edge
    w=g['wrist']; e=g['elbow']; k=0
    for base,mid,tip,r,wb in ((w+[-.03,-.03,.0],w+[-.02,.33,.06],w+[.34,.56,.10],.088,'2'),(w+[-.02,.0,.02],w+[-.10,.10,.16],w+[-.02,.22,.36],.046,'2'),(e+[.02,-.02,-.01],e+[-.13,.17,-.05],e+[-.10,.42,-.10],.062,'2'),
        *[(ac(t)+[0,.0,0],ac(t)+[-.055*q,.11*q,.01],ac(t)+[-.02*q,.24*q,.02],.034*q,'2') for t,q in((.60,1.),(.72,.85),(.84,.7))],
        *[(ca(t),ca(t)+[-.02*q,.10*q,.01],ca(t)+[.05*q,.21*q,.02],.030*q,'3a') for t,q in((.10,1.),(.20,.85),(.31,.7))],(g['a1']+[0,-.01,0],g['a1']+[-.01,.13,.02],g['a1']+[.10,.27,.04],.044,'3a_tip'),(g['b1'],g['b1']+[.05,.09,.06],g['b1']+[.14,.13,.13],.034,'3b_tip'),(g['c1'],g['c1']+[.07,.05,.06],g['c1']+[.16,.04,.13],.034,'3c_tip')):
        V,F,at=spike(np.asarray(base),np.asarray(mid),np.asarray(tip),r); n=len(V); Jn,Wt=W4(n,{f'wing_l_{wb}':1.}); big=k<3
        x0,y0=((8+k*330,1944) if big else (1000+((k-3)%6)*170,1944+((k-3)//6)*52)); UV=np.stack([(x0+at[:,0]*(320 if big else 160))/2048,(y0+at[:,1]*(98 if big else 46))/2048],1)
        recs.append(dict(name=f'wspike{k}',P=V,N=vnormals(V,F),F=F,UV=UV,ATT=np.column_stack([np.full(n,4),at,np.full(n,k)]),J=Jn,W=Wt)); k+=1
    r0=g['root']+[.0,-.005,-.005]; mm=ell(r0,(.185,.235,.150),28); v,F,_=arr(mm); dd=v[:,:3]-r0; ang=np.arctan2(dd[:,1],dd[:,0]); v[:,:3]=r0+dd*(1+.07*np.sin(5*ang)+.05*np.sin(9*dd[:,1]/.2))[:,None]; Jn,Wt=W4(len(v),{'wing_l_1':ss(-.10,.15,(dd@(-d)))*.65,'spine_03':1-ss(-.10,.15,(dd@(-d)))*.65})
    UV=np.stack([(1768+(dd[:,0]/.21+1)*130)/2048,(1290+(dd[:,1]/.27+1)*130)/2048],1); recs.append(dict(name='wmound',P=v[:,:3],N=vnormals(v[:,:3],F),F=F,UV=UV,ATT=np.column_stack([np.full(len(v),3),np.zeros(len(v)),ang/6.2832+.5,np.full(len(v),9)]),J=Jn,W=Wt))
    r0=g['wrist']+[-.004,.0,.0]; v,F,_=arr(ell(r0,(.150,.142,.128),24)); dd=v[:,:3]-r0; ang=np.arctan2(dd[:,1],dd[:,0]); v[:,:3]=r0+dd*(1+.06*np.sin(4*ang+.6)+.05*np.sin(dd[:,2]*60+2*ang))[:,None]; Jn,Wt=W4(len(v),{'wing_l_2':.6,'wing_l_3a':.25,'wing_l_3b':.15}); UV=np.stack([(14+(dd[:,0]/.165+1)*112)/2048,(14+(dd[:,1]/.158+1)*112)/2048],1)
    recs.append(dict(name='wknuckle',P=v[:,:3],N=vnormals(v[:,:3],F),F=F,UV=UV,ATT=np.column_stack([np.full(len(v),3),np.full(len(v),.5),ang/6.2832+.5,np.full(len(v),8)]),J=Jn,W=Wt))
    # outward orientation check for closed-ish tubes
    for r in recs:
        if r['name'].startswith('w'):
            c=r['P'][r['F']].mean(1); fn=np.cross(r['P'][r['F'][:,1]]-r['P'][r['F'][:,0]],r['P'][r['F'][:,2]]-r['P'][r['F'][:,0]]); 
            if (fn*r['N'][r['F'][:,0]]).sum()<0: raise SystemExit('normal bug')
            ctr=(ac if r['name']=='wbone3' else None)
    return recs

# ================================================================ 4. cloth: cape and loincloth (metres)
CAPE=dict(cols=5,rows=5); LOIN=dict(cols=3,rows=4)
def cloth_sheet(xw,yz,nu,nv,pleat,npl,seed,tatter,holes,thick,uvrect,prefix,cols,rows,jv,parent,phase=0.):
    """xw(v)->half width, yz(u,v)->(y,z); jv = v of each joint row. Bones sit on the smooth centre surface, columns at u=lerp(-.8,.8)."""
    rng=np.random.default_rng(seed); u=np.linspace(-1,1,nu); e=np.ones(nu)
    for _ in range(tatter): c0,w0,d0=rng.uniform(-1,1),rng.uniform(.03,.11),rng.uniform(.04,.26); e-=d0*np.clip(1-np.abs(u-c0)/w0,0,1)**1.1
    e=np.maximum(e,.55)+rng.normal(0,.007,nu); vv=np.linspace(0,1,nv); U=np.repeat(u[:,None],nv,1); V=vv[None]*np.where(vv[None]>.45,1+(e[:,None]-1)*ss(.45,1,vv[None]),1)
    def surf(U,V,pl=1.):
        y,z=yz(U,V); x=U*xw(V); a=np.interp(V,[0,.12,.3,1],[0,.018,np.atleast_1d(pleat)[0]*.62,np.atleast_1d(pleat)[-1]])*pl*(.72+.38*np.sin(4.3*U+1.7)); k=np.pi*npl; w=.8*np.sin(k*U+phase+.9*np.sin(2.1*U+1)+.5*np.sin(3*V))+.28*np.sin(2.3*k*U+2.*V+phase)*ss(.15,.7,V); z=z-a*(w-.35*np.abs(w)); x=x+a*.35*np.cos(k*U+phase+.6*np.sin(2.1*U+1)); return np.stack([x,y,z],-1)
    P=surf(U,V).reshape(-1,3); i,j=np.meshgrid(np.arange(nu-1),np.arange(nv-1),indexing='ij'); a=(i*nv+j).ravel(); b=a+1; c=a+nv; d=c+1; alt=((i+j)%2).ravel()==0
    F=np.concatenate([np.stack([a,b,d],1)[alt],np.stack([a,d,c],1)[alt],np.stack([a,b,c],1)[~alt],np.stack([b,d,c],1)[~alt]]); at=np.stack([U.ravel(),V.ravel()],1); f=np.ones(len(P))
    for _ in range(holes):
        h=np.array([rng.uniform(-.9,.9),rng.uniform(.62,.9)]); q=at-h; r=np.sqrt((q[:,0]/rng.uniform(.03,.075))**2+(q[:,1]/rng.uniform(.03,.10))**2); an=np.arctan2(q[:,1],q[:,0]); f=np.minimum(f,r-1+.25*np.sin(3*an+rng.uniform(0,6))+.12*np.sin(5*an))
    P,F,at=clip_mesh(P,F,at,f); P,N,F,at,side=shell(P,F,at,thick)
    # bones
    cu=np.linspace(-.8,.8,cols); names=[[f'{prefix}_{c}_{r}' for r in range(rows)] for c in range(cols)]; J=np.stack([surf(np.full(rows+1,c),np.array(jv),.0) for c in cu])
    ci=np.clip((at[:,0]-cu[0])/(cu[1]-cu[0]),0,cols-1); W={}
    rv=np.array(jv); x=np.interp(at[:,1],rv[:rows],np.arange(rows)); lead=ss(rv[0]-.05,rv[0]+.05,at[:,1])      # smooth hand-over at each joint
    for c in range(cols):
        wc=np.clip(1-np.abs(ci-c),0,1)
        for r in range(rows):
            up=np.ones(len(at)) if r==0 else ss(rv[r]-.075,rv[r]+.075,at[:,1]); dn=np.zeros(len(at)) if r==rows-1 else ss(rv[r+1]-.075,rv[r+1]+.075,at[:,1]); W[names[c][r]]=wc*(up-dn)*lead
    W[parent]=1-lead; Jn,Wt=W4(len(P),W); x0,y0,w,h=uvrect; UV=np.stack([(x0+(at[:,0]*.5+.5)*w)/2048,(y0+at[:,1]*h)/2048],1)
    return dict(name=prefix,P=P,N=N,F=F,UV=UV,ATT=np.column_stack([np.full(len(P),5 if prefix=='cape' else 6),at,side]),J=Jn,W=Wt),names,J
def make_cape():
    # from the trapezius, pinched between the wing roots, then fanning out to the heels
    w=PchipInterpolator([0,.05,.12,.20,.45,1],[.335,.318,.222,.250,.66,1.12]); y=PchipInterpolator([0,.05,.12,.2,1],[3.20,3.10,2.90,2.66,.17]); z=PchipInterpolator([0,.05,.12,.2,.45,1],[-.215,-.325,-.415,-.445,-.445,-.515]); curl=PchipInterpolator([0,.05,.12,.2,.5,1],[.12,.05,.0,.02,.05,.20])
    return cloth_sheet(w,lambda U,V:(y(V)-.03*U*U*(V<.1)+.06*U*U*ss(.5,1,V),z(V)+curl(V)*np.abs(U)**2.2),61,46,[.085,.115],3.7,11,40,8,.014,(10,10,1330,2028),'cape',5,5,[.17,.32,.48,.65,.82,1.],'spine_03')
def make_mantle():
    """charred cloth roll over the trapezius: hides the cape root and the seam between neck, cape and pauldrons"""
    H=np.array([[0,3.125,-.315],[.12,3.13,-.305],[.225,3.175,-.245],[.300,3.225,-.135],[.325,3.215,-.01],[.318,3.150,.105],[.300,3.055,.195],[.285,2.955,.245]]); C_=np.concatenate([(H*[-1,1,1])[:0:-1],H]); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C_,axis=0),axis=1))]; t/=t[-1]; ns,nt=97,29; sv=np.linspace(0,1,ns); c=PchipInterpolator(t,C_)(sv); T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)
    up=c-np.array([0,2.80,-.02]); up/=np.linalg.norm(up,axis=1,keepdims=True); up-=(up*T).sum(1,keepdims=True)*T; up/=np.linalg.norm(up,axis=1,keepdims=True); B=np.cross(T,up); m=np.abs(sv*2-1); wd=PchipInterpolator([0,.3,.6,.85,1],[.125,.108,.092,.078,.030])(m); hg=PchipInterpolator([0,.3,.6,.85,1],[.082,.074,.066,.052,.016])(m)
    th=np.linspace(-np.pi,np.pi,nt); S_,H_=np.meshgrid(sv,th,indexing='ij'); M=np.abs(S_*2-1); sg=np.sign(S_-.5); L=(S_-.5)*2.; q=np.stack([np.cos(H_)*.9,np.sin(H_)*.9,L*1.1],-1).reshape(-1,3); n=noise(q,1.7,5).reshape(S_.shape); f=np.sin(4*H_+5.5*L+2.6*n); f=1-np.abs(f)**.7; r=1+.20*(f-.45)+.16*n+.05*np.sin(23*L+2*H_)
    Pm=c[:,None]+B[:,None]*(wd[:,None]*np.cos(H_)*r)[...,None]+up[:,None]*(hg[:,None]*np.sin(H_)*r)[...,None]; Pm[:,-1]=Pm[:,0]; P=Pm.reshape(-1,3); i,j=np.meshgrid(np.arange(ns-1),np.arange(nt-1),indexing='ij'); a=(i*nt+j).ravel(); b=a+1; c2=a+nt; d=c2+1; F=np.concatenate([np.stack([a,c2,b],1),np.stack([b,c2,d],1)])
    fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); cen=np.repeat(c,nt,0)
    if ((P[F].mean(1)-cen[F].mean(1))*fn).sum()<0: F=F[:,::-1]; fn=-fn
    N=np.zeros_like(P); [np.add.at(N,F[:,k],fn) for k in range(3)]; N=N.reshape(ns,nt,3); e=N[:,0]+N[:,-1]; N[:,0]=e; N[:,-1]=e; N=N.reshape(-1,3); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
    cl=ss(.14,.32,np.abs(P[:,0]))*.25; Jn,Wt=W4(len(P),{'spine_03':1-cl,'clavicle_l':cl*(P[:,0]>0),'clavicle_r':cl*(P[:,0]<=0)}); UV=np.stack([(1390+M.ravel()*615)/2048,(1552+(H_.ravel()/(2*np.pi)+.5)*470)/2048],1)
    return dict(name='mantle',P=P,N=N,F=F,UV=UV,ATT=np.column_stack([np.full(len(P),7.),H_.ravel()/np.pi,np.full(len(P),.10),np.zeros(len(P))]),J=Jn,W=Wt)
def make_loin():
    y=PchipInterpolator([0,1],[2.17,.60]); vz=PchipInterpolator([0,.08,.12,.2,1],[.215,.262,.300,.314,.332]); w=PchipInterpolator([0,.12,.3,1],[.195,.212,.217,.185])
    return cloth_sheet(w,lambda U,V:(y(V)-.075*(1-np.abs(U))*(1-V),vz(V)-.055*np.abs(U)**2),27,30,.022,3.2  ,23,8,2,.011,(1380,10,640,1500),'cloth',3,4,[.13,.33,.55,.78,1.],'pelvis',.7)

# ================================================================ 5. skeleton + skin
TWIST={'pauldron':('clavicle','upperarm'),'tasset':('pelvis','thigh'),'kneecop':('thigh','calf')}     # helper bones: rest == driver's rest, game copies 50 % of the driver's local rotation
def frame(y,z):
    y=np.asarray(y,float)/np.linalg.norm(y); z=np.asarray(z,float); z=z-y*(z@y); z/=np.linalg.norm(z); return R.from_matrix(np.stack([np.cross(y,z),y,z],1))
def mx(v): return np.asarray(v,float)*[-1,1,1]
def make_skeleton(loin_J,cape_J,cape_n,loin_n):
    g={k:M_(v) for k,v in SPINE.items()}; base=load_skeleton(); P0,_=base.fk(); 
    wr=M_(WR); ax=(WR-EL)/np.linalg.norm(WR-EL); ms=g['pelvis'][1]/P0[base.ix['pelvis']][1]
    for t,sg in(('l',1),('r',-1)):
        m=np.array([sg,1,1]); sh=M_(SH); ci=P0[base.ix['clavicle_l']]-P0[base.ix['upperarm_l']]
        L=dict(clavicle=sh+ci*ms,upperarm=sh,lowerarm=M_(EL),hand=wr,middle_01=wr+ax*np.linalg.norm(P0[base.ix['middle_01_l']]-P0[base.ix['hand_l']])*HS,thigh=M_(HIP),calf=M_(KN),foot=M_(AN),ball=M_(BALL))
        for k,v in L.items(): g[f'{k}_{t}']=v*m
    g['_scale']=HS; sk=fit_skeleton(g); sk=add_sockets(sk,HS)
    sk.t[sk.ix['weapon_l']]=GRIP; sk.t[sk.ix['weapon_r']]=GRIP*[-1,1,1]; sk.t[sk.ix['shield_l']]=[0,.12,0]
    P,Q=sk.fk()
    for n,(par,dr) in TWIST.items():
        for t in 'lr': sk.add_bone(f'{n}_{t}',f'{par}_{t}' if par!='pelvis' else par,P[sk.ix[f'{dr}_{t}']],Q[sk.ix[f'{dr}_{t}']])
    for t,m in(('l',1),('r',-1)):
        for n,a,b in WBONES:
            y=WG[b]-WG[a]; q=frame(y*[m,1,1],[0,0,1]); par=WPAR[n]; sk.add_bone(f'wing_{t}_{n}',par if par=='spine_03' else f'wing_{t}_{par}',WG[a]*[m,1,1],q.as_quat())
    for J,names,par in((cape_J,cape_n,'spine_03'),(loin_J,loin_n,'pelvis')):
        for c,col in enumerate(names):
            for r,n in enumerate(col): y=J[c][r+1]-J[c][r]; sk.add_bone(n,par if r==0 else col[r-1],J[c][r],frame(y,[0,0,-1. if par=='spine_03' else 1.]).as_quat())
    return sk,ms
def lap_smooth(P,F,W,it,lam=.6,mask=None):
    from scipy.sparse import coo_matrix,diags
    u,w=np.unique(np.round(P,5),axis=0,return_inverse=True); w=w.ravel(); f=w[F]; e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); A=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(u),)*2).tocsr(); A.data[:]=1; A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    X=np.zeros((len(u),W.shape[1])); X[w]=W; mk=np.ones(len(u)); 
    if mask is not None: mk[w]=mask
    for _ in range(it): X=X+(A@X-X)*(lam*mk)[:,None]
    return X[w]
def skin_body(rec):
    """weights for one body piece. Plates are rigid; only the undersuit (belly, hips, neck) blends."""
    n=rec['name']; S=rec['P']/K-OFF; N=len(S); x,y,z=S.T; b,t=(n[:-2],n[-1]) if n[-2]=='_' else (n,'')
    rigid={'kneecop':'kneecop','pauldron':'pauldron','arm':'upperarm','vambrace':'lowerarm','tasset':'tasset','greave':'calf','knee':'thigh'}
    if b in rigid: return W4(N,{f'{rigid[b]}_{t}':1.})
    if b=='boot': k=ss(.085,.175,z)*ss(-.845,-.90,y); return W4(N,{f'foot_{t}':1-k,f'ball_{t}':k})
    # torso: spine chain by height, plates kept rigid by narrow hand-overs
    def up(c,w): return ss(c-w,c+w,y)
    a1,a2,a3,a4,a5=up(.040,.036),up(.095,.050),up(.205,.030),up(.440,.030),up(.520,.030)
    out=ss(.080,.118,np.abs(x))*(1-ss(.545,.575,y)); chin=ss(.112,.140,z)*ss(.445,.465,y)*(1-ss(.05,.09,np.abs(x))*(y<.50)); a4=a4*(1-out); a5=np.maximum(a5*(1-out),chin); a4=np.maximum(a4,a5)
    M=dict(pelvis=1-a1,spine_01=a1-a2*a1,spine_02=a1*a2*(1-a3),spine_03=a1*a2*a3*(1-a4),neck_01=a4-a5,Head=a5)
    for t_,sg in(('l',1),('r',-1)):
        d=(x*sg-HIP[0])*.35-(y-HIP[1])*.94; k=ss(-.070,.050,d)*np.where(y>-.20,ss(-.012,.045,x*sg)*(1-ss(-.165,-.20,y))+ss(-.165,-.20,y),1)*(x*sg>-.02); k=np.where(y<-.20,(x*sg>0)*1.,k); M[f'thigh_{t_}']=k*(1-a1)
    M['pelvis']=np.clip(M['pelvis']-M['thigh_l']-M['thigh_r'],0,1); names=list(M); W=np.stack([M[k] for k in names],1); W=lap_smooth(rec['P'],rec['F'],W,8,mask=(1-ss(.23,.27,y)*(1-ss(.40,.43,y))))
    return W4(N,{k:W[:,i] for i,k in enumerate(names)})
def skin_hand(V):
    """V in canonical hand space (scaled)"""
    j=canon_hand(); j['hand']=np.zeros(3); n=len(V); D=[];K=[]
    for f in FING+('thumb',):
        a,b,c,e=[j[f'{f}_{k}'] for k in('01','02','03','04_leaf')]; tip=e+(e-c)*1.6+([.03,0,0] if f!='thumb' else [0,0,0]); best=np.minimum.reduce([sd_cone(V,a,b,0,0),sd_cone(V,b,c,0,0),sd_cone(V,c,tip,0,0)]); D.append(best); K.append((a,b,c,e))
    D=np.array(D); f=np.argmin(D,0); W={}; hand=np.ones(n)
    for i,nm in enumerate(FING+('thumb',)):
        a,b,c,e=K[i]; m=f==i; ax=(e-a)/np.linalg.norm(e-a); s=(V-a)@ax; L1,L2=(b-a)@ax,(c-a)@ax; w=.010
        k1=ss(-.016,.010,s) if i<4 else ss(-.030,.022,s)*ss(.075,.045,D[i]); k2=ss(L1-w,L1+w,s); k3=ss(L2-w,L2+w,s)
        # lames are rigid: the step at each joint hands over right at the joint
        W[f'{nm}_01_l']=m*k1*(1-k2); W[f'{nm}_02_l']=m*k1*k2*(1-k3); W[f'{nm}_03_l']=m*k1*k3; hand=hand-m*k1
    W['hand_l']=np.clip(hand,0,1); return W4(n,W)
def swap_lr(J): return np.array([[ (q[:-2]+('_r' if q[-1]=='l' else '_l')) if q[-2:] in('_l','_r') else q.replace('wing_l_','wing_r_') for q in r] for r in J],object)
def mirror_rec(r,name):
    q=dict(r); q['name']=name; q['P']=mx(r['P']); q['N']=mx(r['N']); q['F']=r['F'][:,::-1]; q['J']=swap_lr(r['J']); return q
# ---------------- wing poses: bone directions + wing-plane normal in the actor's frame (left side)
def _p(h,f,a,at,b,bt,c,ct,n=(0,0,1.),nh=None): return dict(zip([w[0] for w in WBONES],[(h,nh or n),(f,n),(a,n),(at,n),(b,n),(bt,n),(c,n),(ct,n)]))
_d=lambda w: tuple((WG[w[2]]-WG[w[1]]))
WPOSE=dict(
 spread={w[0]:(_d(w),(0,0,1.)) for w in WBONES},
 fold=_p((.58,-.34,-.74),(.13,.975,.16),(.26,-.96,-.10),(-.02,-1.,.04),(.15,-.985,-.10),(-.04,-1.,.0),(.05,-.995,-.12),(-.05,-1.,-.03),n=(-.38,.04,.92)),
 half=_p((.62,.30,-.72),(.42,.90,-.08),(.90,-.42,-.10),(.45,-.89,.05),(.56,-.82,-.12),(.22,-.97,.0),(.20,-.97,-.14),(.0,-1.,-.05),n=(-.22,.0,.97)),
 flap_up=_p((.55,.68,-.48),(.55,.83,-.05),(.72,.69,.02),(.86,.51,.04),(.92,.35,-.18),(.88,.05,-.46),(.72,-.35,-.60),(.50,-.62,-.60),n=(-.12,.45,.88)),
 flap_down=_p((.90,.10,-.42),(.96,-.26,.06),(.86,-.44,.26),(.55,-.80,.22),(.52,-.82,.24),(.22,-.95,.20),(.12,-.96,.24),(-.10,-.98,.15),n=(.10,-.32,.94)))
def wing_local(pose,sk,t):
    """-> {bone: local quaternion} for wing side t (needs the spine_03 rest frame: poses are given relative to the un-posed body)."""
    P,Q=sk.fk(); m=1 if t=='l' else -1; G={'spine_03':R.from_quat(Q[sk.ix['spine_03']])}; out={}
    for n,_,_ in WBONES: y,z=pose[n]; G[n]=frame(np.asarray(y)*[m,1,1],np.asarray(z)*[m,1,1]); out[f'wing_{t}_{n}']=(G[WPAR[n]].inv()*G[n]).as_quat()
    return out

# ================================================================ stages
import pickle
def save(o,n): pickle.dump(o,open(f'{CACHE}/{n}.pkl','wb'))
def load(n): return pickle.load(open(f'{CACHE}/{n}.pkl','rb'))
def stage_hand(): V,F=make_hand(); save((V,F),'hand'); print('hand',len(V),len(F))
def stage_geom():
    src=src_manifold(); sid=src.original_id(); parts=cut_body(); recs=[]
    for k,m in parts.items(): r=rec_from_manifold(m,k,sid,0); recs.append(r)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    for r in recs:      # tiny cut islands inside a plate (cavity grazing the surface) are plate, not lining
        s=np.asarray(r['SRC']).astype(bool); 
        if s.all() or not s.any(): continue
        u,w=np.unique(np.round(r['P'],5),axis=0,return_inverse=True); F=w.ravel()[r['F']]; f=F[~s]; _,l=connected_components(coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(u),)*2),directed=False); lab=l[f[:,0]]; A=np.linalg.norm(np.cross(u[f[:,1]]-u[f[:,0]],u[f[:,2]]-u[f[:,0]]),axis=1)/2; ar=np.bincount(lab,A); k=np.where(~s)[0][ar[lab]<.01]
        if len(k): sv=np.unique(r['F'][s]); t=cKDTree(r['P'][sv]); q=np.unique(r['F'][k]); r['SUV'][q]=r['SUV'][sv[t.query(r['P'][q])[1]]]; s[k]=True; r['SRC']=s; print('healed',r['name'],len(k))
    T=[r for r in recs if r['name']=='torso'][0]; s=np.asarray(T['SRC']).astype(bool); q=T['P']/K-OFF; own=np.ones(len(q),bool); own[np.unique(T['F'][s])]=False; dd=cKDTree(T['P'][np.unique(T['F'][s])]).query(T['P'])[0]; k=own&(q[:,1]<-.005)&(q[:,1]>-.42)&(np.abs(q[:,0])>.05); T['P'][k]-=vnormals(T['P'],T['F'])[k]*(.026*ss(0,.05,dd[k]))[:,None]
    save(recs,'body'); print('body',sum(len(r['P']) for r in recs),sum(len(r['F']) for r in recs))
def stage_skin():
    body=load('body'); V,F=load('hand'); wings=make_wing(); cape,cn,cJ=make_cape(); loin,ln,lJ=make_loin(); sk,ms=make_skeleton(lJ,cJ,cn,ln); P,Q=sk.fk(); recs=[]
    for r in body: r['J'],r['W']=skin_body(r); r['MAT']=0; recs.append(r)
    hq=R.from_quat(Q[sk.ix['hand_l']]); hp=P[sk.ix['hand_l']]; J,W=skin_hand(V); CN=crease_normals(V,F,38); C=np.concatenate([V[F],CN],2).reshape(-1,6); idx=F.reshape(-1); key=np.concatenate([np.round(C[:,:3]*1e5),np.round(C[:,3:]*100)],1); u,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True)
    h=dict(name='hand_l',P=hp+hq.apply(C[ix,:3]),N=hq.apply(C[ix,3:]),F=inv.ravel().reshape(-1,3),SUV=np.full((len(ix),2),-1.),J=J[idx[ix]],W=W[idx[ix]],MAT=0,LOC=C[ix,:3]); recs+=[h,mirror_rec(h,'hand_r')]
    for r in wings: r['MAT']=1; recs+=[r]
    recs+=[mirror_rec(r,r['name']+'_r') for r in wings]; mantle=make_mantle(); cape['MAT']=loin['MAT']=mantle['MAT']=2; recs+=[cape,loin,mantle]
    save(dict(recs=recs,sk=sk,ms=ms,cape=cn,loin=ln),'skin'); print('skin: verts',sum(len(r['P']) for r in recs),'tris',sum(len(r['F']) for r in recs),'bones',len(sk.names),'motion_scale',round(ms,4),'pelvis_h',round(P[sk.ix['pelvis']][1],4))

# ================================================================ 6. body atlas (xatlas), rasteriser and noise
import numba as nb
nb.set_num_threads(2)
@nb.njit(cache=True)
def _raster(uv,F,W,H,tri,bar):
    for f in range(len(F)):
        x0,y0=uv[F[f,0]]; x1,y1=uv[F[f,1]]; x2,y2=uv[F[f,2]]; d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d)<1e-12: continue
        for j in range(max(0,int(np.floor(min(y0,y1,y2)-1))),min(H-1,int(np.ceil(max(y0,y1,y2)+1)))+1):
            for i in range(max(0,int(np.floor(min(x0,x1,x2)-1))),min(W-1,int(np.ceil(max(x0,x1,x2)+1)))+1):
                px=i+.5; py=j+.5; b=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d; c=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d; a=1-b-c; m=min(a,b,c)
                if m>=-1e-6 or (tri[j,i]<0 and m>-.6 and min(a,b,c)*abs(d)**.5>-.75):
                    if m<0: a=max(a,0.);b=max(b,0.);c=max(c,0.); q=a+b+c; a/=q;b/=q;c/=q
                    tri[j,i]=f; bar[j,i,0]=a; bar[j,i,1]=b; bar[j,i,2]=c
def raster(UV,F,size=2048):
    tri=np.full((size,size),-1,np.int32); bar=np.zeros((size,size,3),np.float32); _raster(UV.astype(np.float64)*size,F.astype(np.int64),size,size,tri,bar); return tri,bar
@nb.njit(cache=True)
def _h(i,j,k,s):
    n=(i*73856093)^(j*19349663)^(k*83492791)^(s*2654435761); n=(n^(n>>13))*1274126177; n=n&0x7fffffff; n=(n^(n>>16)); return n
@nb.njit(parallel=True,cache=True)
def _noise(P,s):
    out=np.empty(len(P),np.float32)
    for q in nb.prange(len(P)):
        x,y,z=P[q]; i,j,k=int(np.floor(x)),int(np.floor(y)),int(np.floor(z)); fx,fy,fz=x-i,y-j,z-k; u,v,w=fx*fx*fx*(fx*(fx*6-15)+10),fy*fy*fy*(fy*(fy*6-15)+10),fz*fz*fz*(fz*(fz*6-15)+10); r=0.
        for a in range(2):
            for b in range(2):
                for c in range(2):
                    h=_h(i+a,j+b,k+c,s); t=(h&1023)/1023.*6.2831853; e=((h>>10)&1023)/511.5-1.; m=np.sqrt(max(0.,1-e*e)); g=m*np.cos(t)*(fx-a)+m*np.sin(t)*(fy-b)+e*(fz-c)
                    r+=g*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
        out[q]=r*1.45
    return out
@nb.njit(parallel=True,cache=True)
def _worley(P,s,jit):
    """F1, F2-F1 border distance (true distance to the bisector plane), cell hash"""
    d=np.empty(len(P),np.float32); e=np.empty(len(P),np.float32); c=np.empty(len(P),np.float32)
    for q in nb.prange(len(P)):
        x,y,z=P[q]; i,j,k=int(np.floor(x)),int(np.floor(y)),int(np.floor(z)); b=9.; bx=by=bz=0.; bh=0
        for a1 in range(-1,2):
            for a2 in range(-1,2):
                for a3 in range(-1,2):
                    h=_h(i+a1,j+a2,k+a3,s); px=i+a1+.5+jit*((h&1023)/1023.-.5); py=j+a2+.5+jit*(((h>>10)&1023)/1023.-.5); pz=k+a3+.5+jit*(((h>>20)&1023)/1023.-.5); r=(px-x)**2+(py-y)**2+(pz-z)**2
                    if r<b: b=r;bx=px;by=py;bz=pz;bh=h
        m=9.
        for a1 in range(-2,3):
            for a2 in range(-2,3):
                for a3 in range(-2,3):
                    h=_h(i+a1,j+a2,k+a3,s); px=i+a1+.5+jit*((h&1023)/1023.-.5); py=j+a2+.5+jit*(((h>>10)&1023)/1023.-.5); pz=k+a3+.5+jit*(((h>>20)&1023)/1023.-.5); ux,uy,uz=px-bx,py-by,pz-bz; l=np.sqrt(ux*ux+uy*uy+uz*uz)
                    if l>1e-5: m=min(m,(((px+bx)/2-x)*ux+((py+by)/2-y)*uy+((pz+bz)/2-z)*uz)/l)
        d[q]=np.sqrt(b); e[q]=m; c[q]=(bh%1000)/1000.
    return d,e,c
def noise(P,f,s=0): return _noise(np.ascontiguousarray(P*f).astype(np.float64)+100.,int(s))
def fbm(P,f,o=4,s=0,g=.5):
    r=0;a=1;t=0
    for i in range(o): r=r+a*noise(P,f*2**i,s+i*17); t+=a; a*=g
    return r/t*1.5
def warp(P,f,amp,s=0): return P+amp*np.stack([noise(P,f,s+k*31) for k in range(3)],1)
def cracks(P,cell,s,w1=.35,jit=.95):
    """metres to the nearest line of an organic fissure network"""
    Q=warp(P,2.2/cell,.22*cell,s); Q=warp(Q,7/cell,.06*cell,s+5); return _worley(np.ascontiguousarray(Q/cell).astype(np.float64)+50.,s,jit)[1]*cell
def dilate(img,mask,it=24):
    """push colours outward over the gutter"""
    from scipy.ndimage import distance_transform_edt
    d,ix=distance_transform_edt(~mask,return_indices=True); return img[ix[0],ix[1]]
def stage_uv():
    """one atlas for armour + hands (the right hand shares the left hand's charts); hidden insides get few texels, the head more."""
    import xatlas
    d=load('skin'); at=xatlas.Atlas(); jobs=[]
    for i,r in enumerate(d['recs']):
        if r['MAT']!=0 or r['name']=='hand_r': continue
        P=r['P'].copy(); b=r['name'][:-2]; hid=np.zeros(len(r['F']),bool); sc=1.
        if b in('pauldron','vambrace','greave','arm','tasset','boot'): hid=~r['SRC']
        if r['name']=='torso': P=np.array([0,3.25,0])+(P-[0,3.25,0])*(1+.75*ss(3.22,3.45,P[:,1]))[:,None]
        if b in('hand','hand_'[:4]) or r['name']=='hand_l': sc=1.05
        if b=='knee': sc=.45
        for grp,k in((~hid,sc),(hid,sc*(.5 if b=='tasset' else .33))):
            if grp.any(): F=r['F'][grp]; u,inv=np.unique(F,return_inverse=True); jobs.append((i,u,inv.reshape(-1,3),grp)); at.add_mesh((P[u]*k).astype('f4'),inv.reshape(-1,3).astype('u4'),r['N'][u].astype('f4'))
    co=xatlas.ChartOptions(); co.max_iterations=2; co.normal_deviation_weight=1.6; co.max_cost=2.4; po=xatlas.PackOptions(); po.resolution=2048; po.padding=5; po.bilinear=True; po.create_image=False; po.max_chart_size=2000
    at.generate(co,po); print('xatlas',at.width,at.height,at.chart_count,at.atlas_count,np.round(at.utilization,3) if at.atlas_count else ''); S=max(at.width,at.height)
    new={}
    for k,(i,u,f,grp) in enumerate(jobs):
        vm,ix,uv=at[k]; new.setdefault(i,[]).append((u[vm],np.asarray(ix).astype(int),uv*[at.width/S,at.height/S],np.where(grp)[0]))
    uvhand=None; hid_i=[i for i,r in enumerate(d['recs']) if r['name']=='hand_l'][0]
    def apply(r,parts,mirror=False):
        V=np.concatenate([p[0] for p in parts]); UV=np.concatenate([p[2] for p in parts]); F=[];k=0;G=[]
        for v,f,_,g in parts: F.append(f+k); k+=len(v); G.append(g)
        for key in('P','N','SUV','J','W','LOC'): 
            if key in r and r[key] is not None: r[key]=r[key][V]
        F=np.concatenate(F); G=np.concatenate(G); r['F']=F[:,::-1] if mirror else F; r['UV']=UV
        if 'SRC' in r: r['SRC']=r['SRC'][G]
    for i,parts in new.items():
        apply(d['recs'][i],parts)
        if i==hid_i: r=[q for q in d['recs'] if q['name']=='hand_r'][0]; apply(r,parts,True)
    save(d,'uv')

# ================================================================ 7. texture bake (everything evaluated in 3D object space, so there are no seams)
import cv2
cv2.setNumThreads(2); TS=int(os.environ.get('OOA_TS',2048))
def lin2s(c): c=np.clip(c,0,1); return np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
def mixc(a,b,t): t=np.asarray(t)[...,None]; return a*(1-t)+np.asarray(b,float)*t
def C(*v): return np.array(v,float)
def bilinear(img,uv):
    H,W=img.shape[:2]; x=np.clip(uv[:,0]*W-.5,0,W-1.001); y=np.clip(uv[:,1]*H-.5,0,H-1.001); i=x.astype(int); j=y.astype(int); fx=(x-i)[:,None]; fy=(y-j)[:,None]
    return (img[j,i]*(1-fx)+img[j,i+1]*fx)*(1-fy)+(img[j+1,i]*(1-fx)+img[j+1,i+1]*fx)*fy
def gather(recs):
    """concatenate records -> arrays + per-face record index"""
    k=0; o=dict(P=[],N=[],UV=[],F=[],RI=[],SUV=[],SRC=[],ATT=[],J=[],W=[]); 
    for i,r in enumerate(recs):
        n=len(r['P']); m=len(r['F']); o['P'].append(r['P']); o['N'].append(r['N']); o['UV'].append(r['UV']); o['F'].append(r['F']+k); o['RI'].append(np.full(m,i)); k+=n
        o['SUV'].append(r['SUV'] if r.get('SUV') is not None else np.full((n,2),-1.)); o['SRC'].append(r.get('SRC',np.zeros(m,bool))); o['ATT'].append(r['ATT'] if 'ATT' in r else np.zeros((n,4))); o['J'].append(r['J']); o['W'].append(r['W'])
    return {a:np.concatenate(b) for a,b in o.items()}
def vertex_ao(P,N,F,occ_P,occ_F,rays=56,dist=.9,bias=.004):
    import trimesh
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    rm=RayMeshIntersector(trimesh.Trimesh(occ_P,occ_F,process=False)); rng=np.random.default_rng(1); u=rng.random((rays,2)); ph=2*np.pi*u[:,0]; ct=np.sqrt(1-u[:,1]*.96); st=np.sqrt(1-ct*ct); d=np.stack([st*np.cos(ph),st*np.sin(ph),ct],1)
    up=np.where(np.abs(N[:,2:3])<.9,[[0,0,1.]],[[1.,0,0]]); T=np.cross(up,N); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12; B=np.cross(N,T); ao=np.zeros(len(P))
    for q in d:
        D=T*q[0]+B*q[1]+N*q[2]; loc,ir,_=rm.intersects_location(P+N*bias,D,multiple_hits=False); h=np.zeros(len(P)); t=np.linalg.norm(loc-(P[ir]+N[ir]*bias),axis=1); h[ir]=np.clip(1-t/dist,0,1)**.7; ao+=h
    return 1-ao/rays
def vertex_curv(P,N,F):
    """signed mean-curvature-ish value per vertex in 1/m: + convex edge, - crease"""
    u,w=np.unique(np.round(P,5),axis=0,return_inverse=True); w=w.ravel(); f=w[F]; e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); n=np.zeros((len(u),3)); fn=np.cross(u[f[:,1]]-u[f[:,0]],u[f[:,2]]-u[f[:,0]]); [np.add.at(n,f[:,k],fn) for k in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-20
    d=u[e[:,1]]-u[e[:,0]]; l=np.linalg.norm(d,axis=1)+1e-9; c=-(d*n[e[:,0]]).sum(1)/l; a=np.zeros(len(u)); b=np.zeros(len(u)); np.add.at(a,e[:,0],c); np.add.at(b,e[:,0],1); return (a/np.maximum(b,1))[w]
def height_normal(h,mask,ppm,strength=1.):
    """height (metres) in UV space -> tangent normal map (OpenGL, +Y up)"""
    H=dilate(h,mask); gx=cv2.Sobel(H.astype('f4'),cv2.CV_32F,1,0,ksize=3)/8*ppm*strength; gy=cv2.Sobel(H.astype('f4'),cv2.CV_32F,0,1,ksize=3)/8*ppm*strength; n=np.stack([-gx,gy,np.ones_like(gx)],-1); return n/np.linalg.norm(n,axis=-1,keepdims=True)
def put(mask,v,fill=0.): 
    o=np.full(mask.shape+v.shape[1:],fill,np.float32); o[mask]=v; return o
def write_maps(tag,mask,alb,ao,ro,me,nrm,glow):
    A=dilate(put(mask,lin2s(alb)),mask); O=dilate(put(mask,np.stack([ao,ro,me],-1)),mask); G=dilate(put(mask,glow),mask); 
    Image.fromarray((np.clip(A,0,1)*255+.5).astype('u1')).save(f'{CACHE}/{tag}_albedo.png'); Image.fromarray((np.clip(O,0,1)*255+.5).astype('u1')).save(f'{CACHE}/{tag}_orm.png'); Image.fromarray(((nrm*.5+.5)*255+.5).astype('u1')).save(f'{CACHE}/{tag}_normal.png'); Image.fromarray((np.clip(G,0,1)*255+.5).astype('u1')).save(f'{CACHE}/{tag}_glow.png')
EYE=np.array([.0405,.5765])          # source units, front projection
def stage_bake_body():
    d=load('uv'); recs=[r for r in d['recs'] if r['MAT']==0]; g=gather(recs); names=[r['name'] for r in recs]; left=np.array([n!='hand_r' for n in names])[g['RI']]; F=g['F'][left]; RI=g['RI'][left]
    ao=vertex_ao(g['P'],g['N'],g['F'],g['P'],g['F']); cv=vertex_curv(g['P'],g['N'],g['F']); print('ao',ao.mean().round(3),'curv',np.percentile(cv,[2,50,98]).round(3))
    tri,bar=raster(g['UV'],F,TS); mask=tri>=0; T=tri[mask]; B=bar[mask].astype(float); f=F[T]; I=lambda a:(a[f]*(B[:,:,None] if a.ndim==2 else B)).sum(1); P=I(g['P']); N=I(g['N']); N/=np.linalg.norm(N,axis=1,keepdims=True); AO=I(ao); CV=I(cv); SUV=I(g['SUV']); src=g['SRC'][left][T]; nm=np.array(names,object)[RI[T]]; base=np.array([n[:-2] if n[-2:] in('_l','_r') else n for n in names],object)[RI[T]]
    area=np.linalg.norm(np.cross(g['P'][F[:,1]]-g['P'][F[:,0]],g['P'][F[:,2]]-g['P'][F[:,0]]),axis=1); uva=np.abs(np.cross(np.c_[g['UV'][F[:,1]]-g['UV'][F[:,0]],np.zeros(len(F))],np.c_[g['UV'][F[:,2]]-g['UV'][F[:,0]],np.zeros(len(F))])[:,2])*TS*TS; ppm_f=np.sqrt(uva/np.maximum(area,1e-12)); ppm=np.clip(ppm_f[T],50,3000); print('texels',mask.sum(),'px/m median',np.median(ppm).round())
    s=P/K-OFF; x,y,z=s.T; ax=np.abs(x); torso=nm=='torso'
    gs=Glb(SRC); st=np.asarray(Image.open(io.BytesIO(gs.image(0)[0])).convert('RGB')).astype('f4')/255; sc=bilinear(st,SUV); sc[~src]=.12
    s_crack=ss(.05,.22,sc[:,1]-sc[:,2])*ss(.30,.60,sc[:,0])*src; slum=sc.mean(1)
    # --- where is what
    skull=(x/.088)**2+((y-.60)/.115)**2+((z-.085)/.125)**2; horn=ss(1.0,1.45,skull)*(y>.565)*torso; face=torso*(y>.45)*(1-horn)*ss(.06,.11,z)*(ax<.085)
    cloth=torso*ss(.395,.415,y)*(1-ss(.535,.56,y))*ss(.088,.100,ax)*ss(-.02,.10,sc[:,0]-sc[:,1]-.035)*(1-ss(.03,.09,ax-.12)*0); cloth=np.where(~src,0,cloth)
    neck=torso*ss(.43,.45,y)*(1-ss(.545,.565,y))*(1-ss(.085,.10,ax))*(1-ss(.125,.145,z))
    belly=torso*ss(.055,.08,y)*(1-ss(.165+.32*ax,.185+.32*ax,y)); thigh=torso*(1-ss(-.10,-.07,y))
    hide=np.clip(np.maximum.reduce([(base=='arm')*1.,(base=='knee')*1.,neck,belly*.85,thigh*1.]),0,1)*(1-cloth); hand=base=='hand'; loc=np.zeros((len(P),3)); 
    hl=[r for r in recs if r['name']=='hand_l'][0]; hv=np.zeros((len(g['P']),3)); o=0
    for r in recs: 
        if r['name']=='hand_l': hv[o:o+len(r['P'])]=r['LOC']
        o+=len(r['P'])
    loc=I(hv); palm=hand*ss(-.012,.004,loc[:,0]); hide=np.maximum(hide,palm); steel=np.clip(1-np.maximum.reduce([hide,horn,cloth]),0,1); inner=(~src)&np.isin(base,['pauldron','vambrace','greave','tasset','boot']); 
    ax_=(np.array(WR)-EL)/np.linalg.norm(np.array(WR)-EL); inner&=~((base=='vambrace')&((np.stack([ax,y,z],1)-np.array(WR))@ax_>.0015))      # the cuff lip is plate, not lining
    # --- distance to plate rims (for the tarnished trim)
    rim=np.full(len(P),9.); o=0
    for i,r in enumerate(recs):
        b=r['name'][:-2]; n=len(r['P'])
        if b in('pauldron','vambrace','greave','tasset','kneecop'):
            u,w=np.unique(np.round(r['P'],5),axis=0,return_inverse=True); w=w.ravel(); ff=w[r['F']]; fn=np.cross(u[ff[:,1]]-u[ff[:,0]],u[ff[:,2]]-u[ff[:,0]]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-20; e=np.concatenate([ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]]); fi=np.tile(np.arange(len(ff)),3); k=np.sort(e,1); od=np.lexsort((k[:,1],k[:,0])); k=k[od]; fi=fi[od]; same=(k[1:]==k[:-1]).all(1); A=fi[:-1][same]; Bf=fi[1:][same]; ke=k[:-1][same]
            sr=r['SRC'] if b!='kneecop' else np.ones(len(ff),bool); dot=(fn[A]*fn[Bf]).sum(1); ce=u[ff].mean(1); convex=((ce[Bf]-ce[A])*fn[A]).sum(1)<0; L=np.linalg.norm(u[ke[:,0]]-u[ke[:,1]],axis=1); sel=((sr[A]!=sr[Bf]))|((dot<.74)&convex&sr[A]&sr[Bf]); E=ke[sel]; Le=L[sel]
            if len(E):      # keep only long connected rims, drop the short creases on spikes
                from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
                _,lab=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(len(u),)*2),directed=False); tl=np.bincount(lab[E[:,0]],Le,minlength=lab.max()+1); deg=np.bincount(E.ravel(),minlength=len(u)); E=E[(tl[lab[E[:,0]]]>.34)&((deg[E[:,0]]<5)&(deg[E[:,1]]<5))]
            if len(E): pts=np.concatenate([u[E[:,0]]*(1-t)+u[E[:,1]]*t for t in np.linspace(0,1,7)]); q=RI[T]==i; rim[q]=cKDTree(pts).query(P[q],distance_upper_bound=.2)[0]
        o+=n
    rim=np.minimum(rim,.5); plate=np.isin(base,['pauldron','vambrace','greave','tasset','kneecop'])&~inner
    # --- noises
    n1=fbm(P,2.2,4,3); n2=fbm(P,9,4,11); n3=fbm(P,40,3,23); n4=noise(P,160,41); dents=fbm(warp(P,6,.05,7),7,2,77)
    # fissures: big veins, fine branches; region strength decides how far they open
    d1=cracks(P,.33,5); d2=cracks(P,.115,9); heart=np.array([0,.292]); rh=np.sqrt((x-heart[0])**2+((y-heart[1])*1.0)**2); front=ss(.0,.35,N[:,2])
    chest=torso*front*np.exp(-(rh/.115)**2)*(y<.40); ribs=torso*ss(.04,.09,y)*(1-ss(.20,.25,y))*ss(-.2,.4,N[:,2])*(1-ss(.115,.15,ax)); spine=torso*ss(.2,.7,-N[:,2])*ss(.02,.12,y)*(1-ss(.44,.50,y))*np.exp(-(np.maximum(ax-.02,0)/.055)**2); wingr=torso*np.exp(-(((ax-.147)**2+(y-.335)**2+(z+.09)**2)/.055**2))
    armz=(base=='arm')*ss(.300,.215,y)*(.34+.34*ss(-.2,.5,N[:,2])); nk=neck*.62; pr=plate*np.exp(-np.maximum(rim-.015,0)/.045)*.46; helm=face*.25*ss(.53,.50,y); hnb=horn*np.exp(-np.maximum(np.sqrt(skull)-1.05,0)/.18)*.42; hb=hand*.46*(1-palm*.5); vb=(base=='vambrace')*.26; tq=(base=='tasset')*.20; tg=thigh*.12*ss(-.36,-.30,y); bo=(base=='boot')*.22*ss(-.93,-.86,y)*src; pd=(base=='pauldron')*.24; gv=(base=='greave')*.18; kc=(base=='kneecop')*.30
    reg=np.maximum.reduce([chest*1.0,ribs*.72,spine*.88,wingr*1.0,armz,nk,pr,helm,hnb,hb,vb,tq,tg,bo,pd,gv,kc,.10*torso*(1-face)*(1-horn)])*(1-cloth)*np.where(inner,0,1)
    # op = how far a fissure has opened here (0 closed .. 1.2); secondary branches only where the main ones gape
    op=np.clip(reg*1.10+.62*n1+.26*n2-.20,0,1.2)*ss(.03,.12,reg); w1=.0014+.0048*op; core=np.exp(-(d1/w1)**2)*ss(.14,.62,op); halo=np.exp(-d1/(.008+.016*op))*ss(.35,.95,op)*.22; op2=np.clip(op-.34+.45*n2,0,1)*np.exp(-d1/.075); core2=np.exp(-(d2/(.0011+.0034*op2))**2)*ss(.10,.45,op2)*.78; var=.55+.45*ss(-.5,.6,fbm(P,14,3,51)); glow=np.maximum.reduce([core*var,core2*var,halo*var])
    s_soft=np.asarray(cv2.GaussianBlur(put(mask,s_crack.astype('f4')),(0,0),1.2))[mask]; s_wide=np.asarray(cv2.GaussianBlur(put(mask,s_crack.astype('f4')),(0,0),6))[mask]; glow=np.maximum(glow,np.clip(np.maximum(s_soft*.85,s_wide*.38),0,1))
    # the devoured light: a broken sun engraved over the heart
    an=np.arctan2(x,y-heart[1]); rw=rh+.0025*n2; ring=np.exp(-((rw-.047)/.0021)**2)+.8*np.exp(-((rw-.0555)/.0011)**2); a16=np.abs((an/(2*np.pi)*16+.5)%1-.5)/16*2*np.pi*rh; ln=np.where((np.round(an/(2*np.pi)*16).astype(int)%2)==0,.128,.092); rays=np.exp(-(a16/(.0024*np.clip(1-(rh-.06)/(ln-.06),.05,1)))**2)*ss(.058,.064,rh)*(1-ss(ln-.008,ln,rh)); sun=np.clip(np.maximum(ring,rays),0,1)*torso*front*(y>.17)*(y<.405); sung=sun*ss(-.30,.35,n1+.8*n2+.35*n3+.08)*.60
    glow=np.maximum(glow*(1-.0*sun),sung)
    # eyes: slanted slits burning in their sockets
    ex=(ax-EYE[0]); ey=(y-EYE[1])-.50*ex; slit=np.exp(-((ex/.0135)**2+(ey/.0036)**2)**1.5)*torso*(z>.10)*ss(-.1,.2,N[:,2]); socket=np.exp(-((ex/.030)**2+(ey/.0125)**2)**1.3)*torso*(z>.10)*ss(-.1,.2,N[:,2]); eg=np.exp(-((ex/.019)**2+(ey/.0085)**2))*torso*(z>.10)*ss(-.1,.2,N[:,2]); glow=np.where(socket>.35,0,glow); glow=np.maximum.reduce([glow,slit,eg*.26])
    glow=np.clip(glow*np.where(inner,0,1),0,1); dmin=np.minimum(d1/np.maximum(ss(.2,.6,op),.02),d2/np.maximum(ss(.2,.6,op2),.02)); char=np.exp(-dmin/.018)*ss(.2,.7,op)
    # --- hide scales
    df,de,dc=_worley(np.ascontiguousarray(warp(P,12,.012,3)*[34,26,34]).astype(np.float64)+50.,7,.75); scale=ss(.02,.30,de)
    # --- height (metres)
    h=dents*.0016*steel+n3*.00022*steel; scr=np.maximum(0,1-np.abs(noise(warp(P,5,.03,2)@R.from_euler('xyz',[.5,.9,.3]).as_matrix()*[1,.045,1],150,61))*9)*ss(.05,.5,noise(P,6,66)); scr2=np.maximum(0,1-np.abs(noise(warp(P,4,.03,12)@R.from_euler('xyz',[1.9,-.4,1.1]).as_matrix()*[1,.05,1],120,71))*9)*ss(.0,.5,noise(P,5,67)); h-=(scr+scr2)*.00035*steel
    h+=hide*(scale*.0016+n3*.0003); h+=cloth*.0008*np.sin(y*K*900)*np.sin(x*K*900)+cloth*n2*.004
    hr=np.sin((y*1.0+.35*np.abs(z))*K*95+n1*3+2*n2); h+=horn*(.0016*np.maximum(hr,-.4)+n3*.0007+fbm(P*[3,.6,3],20,3,91)*.0022)
    trim=plate*(1-ss(.021,.025,rim)); groove=plate*np.exp(-((rim-.029)/.0030)**2)*.8; h+=trim*.0022-groove*.0024
    h-=np.clip(core*ss(.3,.7,op),0,1)*.0060+core2*.0030+sun*.0022+s_soft*.004+slit*.010+socket*.006
    # --- colour
    wear=np.clip(ss(.05,.24,CV+.05*n2+.05*n3)+.55*trim*0,0,1)*steel; wear=np.clip(wear+.5*(scr+scr2)*steel*ss(-.2,.5,n2),0,1); cav=1-ss(-.22,-.02,CV)
    al=np.tile(C(.062,.064,.070),(len(P),1))*(1+.55*n1+.30*n2+.12*n4)[:,None]*(.75+2.2*np.clip(slum,0,.4))[:,None]; al=mixc(al,C(.30,.285,.265),wear*.72)
    ro=.44+.13*n2+.09*n1+.06*n3-.10*wear; me=np.full(len(P),.92)
    gold=trim*ss(-.55,-.10,n1+.6*n2+.3*n3); al=mixc(al,C(.255,.150,.052)*1.0,gold*.88); al=mixc(al,C(.62,.44,.20),gold*wear*.55); ro=ro*(1-gold)+gold*(.40+.12*n2); 
    al=mixc(al,C(.020,.017,.016)*(1),hide*(1-.35*scale)); hc=mixc(np.tile(C(.030,.026,.025),(len(P),1)),C(.062,.040,.034),ss(-.4,.6,n2)*.7)*(1+.3*n3)[:,None]*(.55+.6*scale)[:,None]; al=al*(1-hide)[:,None]+hc*hide[:,None]; ro=ro*(1-hide)+hide*(.60+.14*n2-.16*scale*ss(.1,.5,n1)); me=me*(1-hide)
    ho=mixc(np.tile(C(.030,.028,.029),(len(P),1)),C(.135,.120,.105),ss(.0,.9,.5*np.maximum(hr,0)+.5*n2+.25*CV*8)*.55)*(1+.35*n3)[:,None]; tip=ss(1.6,4.2,np.sqrt(skull)); ho=mixc(ho,C(.20,.18,.16),tip*.35); al=al*(1-horn)[:,None]+ho*horn[:,None]; ro=ro*(1-horn)+horn*(.42+.16*n2); me=me*(1-horn)
    al=mixc(al,C(.085,.009,.008)*1.,cloth*.95)*(1+.35*cloth*n2)[:,None]; ro=ro*(1-cloth)+cloth*.90; me=me*(1-cloth)
    soot=np.clip(.75*char+.55*cav*steel+.25*ss(.1,.7,n1),0,1); al=mixc(al,C(.010,.009,.009),soot*.80); ro=ro*(1-soot*.6)+soot*.6*.86; me=me*(1-.75*char)
    ash=ss(.35,.85,N[:,1]+.35*n2+.15*n3)*ss(-.25,.45,n1+.3*n2)*(1-char)*(~inner)*(1-cloth)*.55; al=mixc(al,C(.165,.158,.150),ash*.8); ro=ro*(1-ash)+ash*.95; me=me*(1-ash); h+=ash*n3*.0004
    al=np.where(inner[:,None],C(.007,.0065,.0065),al); ro=np.where(inner,.95,ro); me=np.where(inner,0,me); al=mixc(al,C(.006,.005,.005),np.clip(socket*1.3,0,1)); al=mixc(al,C(.006,.004,.003),np.clip(np.maximum(core*ss(.3,.7,op),np.maximum(core2*.8,sun*.8)),0,1)*.9)
    ha=hand&(palm<.5); al=al*(.35+.65*AO)[:,None]
    ppmI=put(mask,ppm); nrm=height_normal(put(mask,h),mask,float(np.median(ppm)),1.15); 
    G=put(mask,glow); G=np.maximum(G,cv2.GaussianBlur(G,(0,0),3.*TS/2048)*.55); glow=G[mask]
    write_maps('body',mask,al,np.clip(.15+.85*AO,0,1),np.clip(ro,.16,1),np.clip(me,0,1),nrm,glow)

def grow_veins(mask,to_px,seeds,seed=3,step=.030,infl=.50,kill=.055,n=5200):
    """space colonisation in the wing plane: attraction points inside `mask`, trees start on the bones. -> segments (a,b), radius per segment"""
    rng=np.random.default_rng(seed); ys,xs=np.where(mask); k=rng.integers(0,len(xs),n); inv=to_px[1]; A=inv(np.stack([xs[k],ys[k]],1)+rng.random((n,2))); N=[tuple(p) for p in seeds]; par=[-1]*len(N); alive=np.ones(len(A),bool); P=np.array(N); ok=lambda q: (lambda u: 0<=u[0]<mask.shape[1] and 0<=u[1]<mask.shape[0] and mask[int(u[1]),int(u[0])])(to_px[0](q))
    for it in range(260):
        t=cKDTree(P); idx=np.where(alive)[0]
        if len(idx)==0: break
        dd,j=t.query(A[idx],distance_upper_bound=infl); m=np.isfinite(dd)
        if not m.any(): break
        dirs=np.zeros((len(P),2)); v=A[idx[m]]-P[j[m]]; v/=np.linalg.norm(v,axis=1,keepdims=True)+1e-9; np.add.at(dirs,j[m],v); g=np.where(np.abs(dirs).sum(1)>1e-6)[0]; new=[]
        for q in g:
            u=dirs[q]/np.linalg.norm(dirs[q])+rng.normal(0,.35,2); u/=np.linalg.norm(u); c=P[q]+u*step
            if ok(c): new.append((c,q))
        if not new: break
        NP=np.array([c for c,_ in new]); par+= [q for _,q in new]; P=np.vstack([P,NP]); d2,_=cKDTree(NP).query(A,distance_upper_bound=kill); alive&=~np.isfinite(d2)
        if len(P)>16000: break
    par=np.array(par); r=np.zeros(len(P)); kids=np.zeros(len(P))
    for i in range(len(P)-1,-1,-1):
        r[i]=max(r[i],1.)
        if par[i]>=0: r[par[i]]=(r[par[i]]**2.4+r[i]**2.4)**(1/2.4)
    i=np.where(par>=0)[0]; return P[par[i]],P[i],r[i]
def stage_bake_wing():
    d=load('uv'); recs=[r for r in d['recs'] if r['MAT']==1 and not r['name'].endswith('_r')]; g=gather(recs); F=g['F']; kind=g['ATT'][F].mean(1)[:,0].round(2)
    tri,bar=raster(g['UV'],F,TS); mask=tri>=0; T=tri[mask]; B=bar[mask].astype(float); f=F[T]; I=lambda a:(a[f]*(B[:,:,None] if a.ndim==2 else B)).sum(1); P=I(g['P']); AT=I(g['ATT']); kd=kind[T]; mem=kd<2.5; ppm=TS/5.12
    M=np.zeros((TS,TS),bool); M[mask]=mem; M=cv2.morphologyEx(M.astype('u1'),cv2.MORPH_CLOSE,np.ones((3,3),'u1'))>0; to=(lambda q:np.array([(q[0]-.22)/5.12*TS,(4.82-q[1])/5.12*TS]),lambda u:np.stack([u[:,0]/TS*5.12+.22,4.82-u[:,1]/TS*5.12],1))
    # distance to a real (free) edge: trailing edge and tears, not where the sheet meets a bone or the next patch
    dist=cv2.distanceTransform(M.astype('u1'),cv2.DIST_L2,5)/ppm; G=WG; ca=Curve([G['wrist'],G['a1'],G['a2']],.35); cb=Curve([G['wrist'],G['b1'],G['b2']],.35); cc=Curve([G['wrist'],G['c1'],G['c2']],.35); arm=Curve([G['wrist'],G['elbow'],G['root'],G['low']],.10); t=np.linspace(0,1,400)
    bones=np.concatenate([c(t[t<(m if c is arm else 1.)])[:,:2] for c,m in((ca,1),(cb,1),(cc,1),(arm,arm.joint[2]))]); db=cKDTree(bones).query(P[:,:2])[0]
    sm=[]
    for c,e in((ca,.96),(cb,.96),(cc,.96),(arm,arm.joint[2])):
        for q in np.arange(.05,e,.045): sm.append(c(np.array(q))[:2])
    a,b,r=grow_veins(M&(cv2.erode(M.astype('u1'),np.ones((5,5)))>0),to,np.array(sm)); print('veins',len(a)); V=np.zeros((TS,TS),np.float32); VB=np.zeros((TS,TS),np.float32); SH=8
    for lv in np.unique(np.clip((np.log2(r)*2).round(),0,14)):
        k=np.clip((np.log2(r)*2).round(),0,14)==lv; w=max(1,int(round((.0045+.0021*lv)*ppm))); im=np.zeros((TS,TS),'u1')
        for p,q in zip(a[k],b[k]): u=(to[0](p)*2**4).astype(int); v=(to[0](q)*2**4).astype(int); cv2.line(im,tuple(int(z) for z in u),tuple(int(z) for z in v),255,w,cv2.LINE_AA,4)
        V=np.maximum(V,im/255.*(.14+.86*min(1,lv/7)**1.3)); VB=np.maximum(VB,im/255.*min(1,lv/6))
    Vh=cv2.GaussianBlur(V,(0,0),1.1); Vs=cv2.GaussianBlur(VB,(0,0),5.); v0=Vh[mask]; vs=Vs[mask]; vb=cv2.GaussianBlur(VB,(0,0),.9)[mask]; de=dist[mask]
    n1=fbm(P,1.3,4,3); n2=fbm(P,6,4,11); n3=fbm(P,34,3,23); n4=noise(P,120,41); wr=noise(np.stack([AT[:,1]*26,AT[:,2]*5,AT[:,0]*9.],1),1.,77)
    free=np.exp(-np.maximum(de,0)/.10)*ss(.04,.12,db)*mem; edge=np.where(ss(.03,.09,db)>.0,de,9.)
    # membrane: charred leather, oxblood where it is thin
    thin=ss(.05,.55,db)*mem; al=mixc(mixc(np.tile(C(.020,.017,.017),(len(P),1)),C(.105,.018,.014),thin*(.65+.5*n1)),C(.030,.014,.013),ss(.0,.6,n2)*.55); al*=(1+.28*n3+.18*wr)[:,None]; al=mixc(al,C(.016,.009,.009),np.clip(v0*1.1,0,1)*.7); al=mixc(al,C(.010,.009,.009),free*.92); ashy=ss(.25,.7,n2+.3*n3)*ss(.0,.3,free)*.5; al=mixc(al,C(.12,.11,.105),ashy)
    ro=.62+.12*n2-.10*v0+.2*free; me=np.zeros(len(P)); h=v0*.0042+n3*.0011+wr*.0016+n2*.003+n4*.0002; hd=_worley(np.ascontiguousarray(P*[46,46,20]).astype(np.float64)+50.,3,.85)[1]; h+=ss(.0,.35,hd)*.0009; al*=(.72+.4*ss(.02,.3,hd))[:,None]
    # bones, claws, mound: horn
    bn=~mem; ang=AT[:,2]*2*np.pi; ln=np.where(kd<3.5,AT[:,1],AT[:,1]*.35); q=P*[7,7,7]; st=noise(np.stack([np.cos(ang)*2.2,np.sin(ang)*2.2,ln*16+AT[:,3]*7],1),1.,5); st2=noise(np.stack([np.cos(ang)*6,np.sin(ang)*6,ln*20+AT[:,3]*7],1),1.,9); hb=st*.004+st2*.0022+n3*.0009
    ba=mixc(np.tile(C(.036,.033,.033),(len(P),1)),C(.150,.132,.115),ss(.05,.75,.7*st2+.4*n2+.2*n3)*.65)*(1+.3*n3)[:,None]; tip=np.where(kd>3.5,AT[:,1],ss(.82,1.,AT[:,1])*(AT[:,3]<2.5)); ba=mixc(ba,C(.21,.19,.165),tip*.45); mound=(AT[:,3]>8.5)&bn; ba=np.where(mound[:,None],C(.030,.022,.021)*(1+.5*n2)[:,None],ba); ba*=.92
    al=np.where(bn[:,None],ba,al); ro=np.where(bn,.46+.16*n2-.08*st2,ro); h=np.where(bn,hb,h)
    # glow: veins fed from the bones, fissures along the bones, ember line eating the torn edges
    feed=np.exp(-db/.42); lit=ss(-.45,.35,n1+.5*n2+.75*feed-.25); gv=(np.maximum(vb*.95,v0*.42)+.28*np.clip(vs*2.2,0,1))*(.30+.70*feed)*lit*mem; fl=ss(-.35,.45,fbm(P,3.1,3,81)); ember=(np.exp(-(edge/.0075)**2)*.95+np.exp(-edge/.030)*.42)*fl*mem*ss(.05,.13,db); ember*=.55+.45*ss(-.4,.4,n3)
    dc=cracks(P,.25,15); dc2=cracks(P,.085,19); op=np.clip(.38+.75*n1+.45*n2,0,1)*bn; gb=np.maximum(np.exp(-(dc/(.0016+.0050*op))**2)*ss(.22,.85,op),np.exp(-(dc2/.0020)**2)*ss(.55,.95,op)*.6*np.exp(-dc/.05))*(1-tip*.9)*.88; gb=np.maximum(gb,np.exp(-dc/.016)*ss(.45,.95,op)*.20*bn)
    glow=np.clip(np.maximum.reduce([gv,ember,gb]),0,1); h-=np.where(bn,np.exp(-(dc/.006)**2)*ss(.25,.7,op)*.006,0)-gv*.001; al=mixc(al,C(.007,.005,.005),np.clip(np.where(bn,np.exp(-dc/.010)*ss(.25,.7,op),np.exp(-edge/.02)*fl*.9),0,1)*.85)
    ao=np.clip(np.where(mem,.55+.45*ss(.0,.22,db),.9),0,1); al*=ao[:,None]; nrm=height_normal(put(mask,h),mask,ppm,1.); Gm=put(mask,glow); Gm=np.maximum(Gm,cv2.GaussianBlur(Gm,(0,0),2.6)*.7); write_maps('wing',mask,al,ao,np.clip(ro,.2,1),me,nrm,Gm[mask])
def stage_bake_cloth():
    d=load('uv'); recs=[r for r in d['recs'] if r['MAT']==2]; g=gather(recs); tri,bar=raster(g['UV'],g['F'],TS); mask=tri>=0; f=g['F'][tri[mask]]; B=bar[mask].astype(float); I=lambda a:(a[f]*(B[:,:,None] if a.ndim==2 else B)).sum(1); P=I(g['P']); AT=I(g['ATT']); u,v=AT[:,1],AT[:,2]; cape=AT[:,0]<5.5; ppm=np.where(cape,TS*.80*1./3.0,TS*.73/1.55)
    M=cv2.morphologyEx(mask.astype('u1'),cv2.MORPH_CLOSE,np.ones((3,3),'u1')); de=cv2.distanceTransform(M,cv2.DIST_L2,5)[mask]/ppm; Y,X=np.where(mask); X=X*2048/TS; Y=Y*2048/TS
    n1=fbm(P,1.6,4,3); n2=fbm(P,7,4,11); n3=fbm(P,45,3,23); strk=noise(np.stack([u*60,v*4.,AT[:,0]],1),1.,5); strk2=noise(np.stack([u*170,v*9.,AT[:,0]],1),1.,15)
    wv=np.sin(X*np.pi/2.5)*.5+.5; wf=np.sin(Y*np.pi/2.5)*.5+.5; ck=((X//5+Y//5)%2)<1; weave=np.where(ck,wv,wf); h=weave*.0007+strk*.0022+strk2*.0008+n2*.004+n3*.0008
    low=ss(.30,1.,v); al=mixc(np.tile(C(.078,.0075,.0075),(len(P),1)),C(.032,.0045,.0055),ss(-.4,.5,n1+.35*strk)); al*=(1+.35*strk2+.25*n3+.25*n2)[:,None]*(.70+.42*weave)[:,None]; al=mixc(al,C(.022,.015,.014),ss(.05,.65,low*.9+.35*n2+.25*strk-.15)*.78)
    hem=np.exp(-de/.055)*ss(.12,.3,v); al=mixc(al,C(.009,.008,.008),np.clip(hem*1.2*(.6+.8*low),0,1)); ash=ss(.25,.7,n2+.3*n3)*ss(.4,1.,v)*.5; al=mixc(al,C(.125,.115,.108),ash)
    # threadbare gilded border, long since burnt through
    mant=AT[:,0]>6.5; bd=np.where(cape,(1-np.abs(u))*np.interp(v,[0,.2,.45,1],[.3,.25,.66,1.12]),(1-np.abs(u))*.21); yl=v*np.where(cape,3.03,1.57); q=np.abs((yl/.046)%1-.5)*2+np.abs(bd-.036)/.0115; pat=np.clip(1-ss(.72,1.,q)+np.exp(-((bd-.019)/.0024)**2)+np.exp(-((bd-.053)/.0024)**2),0,1); bz=ss(.10,.16,v)*(~mant); gd=bz*pat*ss(-.45,.15,n1+.6*n2-.7*low+.25)*.85; al=mixc(al,C(.150,.088,.030),gd); h+=gd*.0012
    ro=.90-.32*gd+.05*n2; me=gd*.55; fl=ss(-.25,.45,fbm(P,3.3,3,81)+.35*low-.12); em=(np.exp(-(de/.0050)**2)*.72+np.exp(-de/.018)*.26)*fl*ss(.45,.85,v)*(.6+.4*ss(-.4,.3,n3)); sp=ss(.62,.80,noise(P,38,91))*np.exp(-de/.10)*ss(.4,.7,v)*.8; glow=np.clip(np.maximum(em,sp),0,1); al=mixc(al,C(.006,.005,.005),np.clip(em*1.4,0,1)*.8)
    al=np.where(mant[:,None],al*(.62+.25*n3)[:,None],al); ma=mant*ss(.0,.6,n2+.4*n3)*.45; al=mixc(al,C(.12,.112,.106),ma); ao=np.clip(.80+.2*ss(-.3,.3,strk),0,1); nrm=height_normal(put(mask,h),mask,float(np.median(ppm)),.9); write_maps('cloth',mask,al,ao,np.clip(ro,.3,1),me,nrm,glow)

# ================================================================ 8. grip, hurtboxes, export
def grip_pose(sk,rad=.045,squeeze=.004):
    """close every finger around a cylinder of radius `rad` through the weapon socket (axis = hand Z). -> {bone: local quat} for both hands"""
    j=canon_hand(); P,Q=sk.fk(); out={}; c=GRIP; fr=dict(index=(.0215,.0195,.0165),middle=(.0225,.0202,.0172),ring=(.0216,.0195,.0165),pinky=(.0190,.0174,.0150)); H=R.from_quat(Q[sk.ix['hand_l']])
    def seg_d(a,b): # distance from segment a-b to the cylinder axis, in the XY plane
        a=a[:2]-c[:2]; b=b[:2]-c[:2]; d=b-a; t=np.clip(-(a@d)/(d@d),0,1); return np.linalg.norm(a+t*d)
    def store(names,rots):
        acc=R.identity(); par=H
        for n,r in zip(names,rots):
            i=sk.ix[n]; acc=acc*r if False else r*acc; G=H*acc*H.inv()*R.from_quat(Q[i]); out[n]=(par.inv()*G).as_quat(); par=G
    for f in FING:
        q=[j[f'{f}_{k}'] for k in('01','02','03','04_leaf')]; L=[q[k+1]-q[k] for k in range(3)]; p=q[0].copy(); tot=0; rots=[]
        for k,lim in enumerate((98,112,86)):
            best=0
            for a in np.arange(0,lim+1,1.):
                d=R.from_euler('z',-(tot+a),degrees=True).apply(L[k]); 
                if seg_d(p,p+d)>=rad+fr[f][k]-squeeze: best=a
                elif best>20: break
            tot+=best; rots.append(R.from_euler('z',-best,degrees=True)); p=p+R.from_euler('z',-tot,degrees=True).apply(L[k])
        store([f'{f}_0{k}_l' for k in(1,2,3)],rots)
    # thumb: swing it across the front of the hilt until it lies on the index finger side
    from scipy.optimize import minimize
    q=[j[f'thumb_{k}'] for k in('01','02','03','04_leaf')]; L=[q[k+1]-q[k] for k in range(3)]; tr=(.0265,.0230,.0195); ax=np.cross(L[0],[0,0,1.]); ax/=np.linalg.norm(ax)
    def fkth(v):
        r0=R.from_rotvec(v[:3]); u=np.cross(r0.apply(L[0]),[0,0,1.]); u/=np.linalg.norm(u); r1=R.from_rotvec(u*v[3]); r2=R.from_rotvec(u*v[4]); a=q[0]; b=a+r0.apply(L[0]); d=b+(r1*r0).apply(L[1]); e=d+(r2*r1*r0).apply(L[2]); return a,b,d,e,r0,r1,r2
    def cost(v):
        a,b,d,e,*_=fkth(v); w=0
        for (x,y),rr in zip(((b,d),(d,e)),tr[1:]): w+=60*(max(0,rad+rr-squeeze-seg_d(x,y)))**2*400+8*abs(np.linalg.norm(y[:2]-c[:2])-(rad+rr))
        return w+3*np.linalg.norm(e-np.array([c[0]+.048,c[1]+.055,.045]))+.10*(np.linalg.norm(v[:3])**2)+.05*(v[3]**2+v[4]**2)
    b=min((minimize(cost,x0,method='Nelder-Mead',options=dict(maxiter=4000,xatol=1e-4,fatol=1e-6)) for x0 in(np.zeros(5),np.array([.2,.2,-.4,.2,.2]),np.array([-.3,.3,-.6,-.3,-.3]))),key=lambda r:r.fun); _,_,_,_,r0,r1,r2=fkth(b.x); store(['thumb_01_l','thumb_02_l','thumb_03_l'],[r0,r1,r2])
    for n in list(out): v=np.asarray(out[n]); out[n[:-1]+'r']=mirror_local(sk,n,v)
    return out
def mirror_local(sk,n,q):
    """local rotation of a *_l bone -> the mirrored local rotation of its *_r twin (via the rest frames of both)"""
    P,Q=sk.fk(); m=n[:-1]+'r'; pl=sk.parent[sk.ix[n]]; pr=sk.parent[sk.ix[m]]; Gp=R.from_quat(Q[pl]); d=Gp*R.from_quat(q)*R.from_quat(Q[sk.ix[n]]).inv(); v=d.as_rotvec()*[1,-1,-1]; return (R.from_quat(Q[pr]).inv()*R.from_rotvec(v)*R.from_quat(Q[sk.ix[m]])).as_quat()
HURT=[('head','Head',(0,.565,.088),(0,.640,.092),.190),('neck','neck_01',(0,.44,.035),(0,.505,.055),.180),('chest','spine_03',(-.038,.320,.046),(.038,.320,.046),.330),('belly','spine_02',(0,.10,.062),(0,.20,.058),.315),('pelvis','pelvis',(-.022,-.045,.060),(.022,-.045,.060),.305)]
HURT_L=[('shoulder','upperarm',(.215,.345,.040),(.262,.290,.038),.255),('upperarm','upperarm',(.255,.215,.035),(.300,.125,.042),.168),('forearm','lowerarm',(.318,.085,.045),(.368,-.075,.070),.175),('thigh','thigh',(.102,-.130,.060),(.135,-.350,.066),.236),('calf','calf',(.145,-.430,.065),(.185,-.780,.010),.205),('foot','foot',(.192,-.870,-.010),(.222,-.878,.130),.145)]
def hurtboxes(sk):
    P,Q=sk.fk(); L=[]
    def add(name,bone,a,b,r): i=sk.ix[bone]; iq=R.from_quat(Q[i]).inv(); L.append(dict(name=name,bone=bone,a=iq.apply(a-P[i]).round(4).tolist(),b=iq.apply(b-P[i]).round(4).tolist(),r=r))
    for n,bn,a,b,r in HURT: add(n,bn,M_(a),M_(b),r)
    for t,sg in(('l',1),('r',-1)):
        for n,bn,a,b,r in HURT_L: add(f'{n}_{t}',f'{bn}_{t}',M_(a)*[sg,1,1],M_(b)*[sg,1,1],r)
        i=sk.ix[f'hand_{t}']; L.append(dict(name=f'hand_{t}',bone=f'hand_{t}',a=[0,.05,0],b=[0,.23,-.01],r=.095))
    return L
def jpg(path,q=93):
    b=io.BytesIO(); Image.open(path).convert('RGB').save(b,'JPEG',quality=q,subsampling=0); return b.getvalue()
def stage_export():
    d=load('uv'); sk=d['sk']; ms=d['ms']; P,Q=sk.fk(); ix=sk.ix; prims=[]; names=['boss_body','boss_wings','boss_cloth']; tags=['body','wing','cloth']
    for m in range(3):
        g=gather([r for r in d['recs'] if r['MAT']==m]); u,inv=np.unique(g['J'].astype(str),return_inverse=True); J=np.array([ix[a] for a in u])[inv.reshape(g['J'].shape)]; J=np.where(g['W']>0,J,0); prims.append(dict(P=g['P'],N=g['N'],UV=g['UV'],I=g['F'],J=J,W=g['W'],material=m,name=names[m]))
    imgs=[]; mats=[]
    for m,t in enumerate(tags):
        k=len(imgs); imgs+=[(jpg(f'{CACHE}/{t}_albedo.png'),'image/jpeg'),(jpg(f'{CACHE}/{t}_orm.png',92),'image/jpeg'),(jpg(f'{CACHE}/{t}_normal.png',95),'image/jpeg'),(open(f'{CACHE}/{t}_glow.png','rb').read(),'image/png')]
        mats.append(dict(name=names[m],pbrMetallicRoughness=dict(baseColorTexture=dict(index=k),metallicRoughnessTexture=dict(index=k+1),metallicFactor=1.,roughnessFactor=1.),occlusionTexture=dict(index=k+1),normalTexture=dict(index=k+2),emissiveTexture=dict(index=k+3),emissiveFactor=[1.,.20,.03],extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=2.2))))
    os.makedirs(GAME,exist_ok=True); path=GAME+'/boss.glb'; save_character(path,sk,prims,images=imgs,materials=mats)
    # texture names (Godot extracts them next to the glb) and REST pose = wings folded (bind pose stays spread: the skin's inverse binds are untouched)
    wl={n:{**wing_local(p,sk,'l'),**wing_local(p,sk,'r')} for n,p in WPOSE.items()}; g=Glb(path); j=g.j; j['extensionsUsed']=['KHR_materials_emissive_strength']
    for i,im in enumerate(j['images']): im['name']=f"{tags[i//4]}_{('albedo','orm','normal','glow')[i%4]}"
    for n in j['nodes']:
        if n.get('name') in wl['fold']: n['rotation']=[float(x) for x in wl['fold'][n['name']]]
    js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
    with open(path,'wb') as f: f.write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(g.bin))); f.write(struct.pack('<I4s',len(js),b'JSON')); f.write(js); f.write(struct.pack('<I4s',len(g.bin),b'BIN\0')); f.write(g.bin)
    for t,o in zip(tags,('boss_glow.png','boss_glow_wings.png','boss_glow_cloth.png')): open(f'{GAME}/{o}','wb').write(open(f'{CACHE}/{t}_glow.png','rb').read())
    # ---- meta
    q=lambda v:[round(float(x),5) for x in v]; hd=ix['Head']; iq=R.from_quat(Q[hd]).inv(); bone_at=lambda b,p:q(R.from_quat(Q[ix[b]]).inv().apply(np.asarray(p,float)-P[ix[b]])); body=[r for r in d['recs'] if r['name']=='torso'][0]; ey=M_([EYE[0],EYE[1],0])
    fr=body['P'][body['P'][:,2]>.05]; ez=float(np.sort(fr[np.argsort(np.hypot(fr[:,0]-ey[0],fr[:,1]-ey[1]))[:6]][:,2])[-3:].mean())+.012
    wlen={f'wing_l_{n}':round(float(np.linalg.norm(WG[b]-WG[a])),4) for n,a,b in WBONES}; hz=float(body['P'][(np.abs(body['P'][:,0])<.05)&(np.abs(body['P'][:,1]-M_([0,.292,0])[1])<.06)][:,2].max())
    meta=dict(height=3.70,height_with_horns=round(float(body['P'][:,1].max()),3),pelvis_h=round(float(P[ix['pelvis']][1]),4),motion_scale=round(float(P[ix['pelvis']][1])/.917,4),hurtboxes=hurtboxes(sk),chains=[c for c in d['cape']]+[c for c in d['loin']],chain_params=[dict(stiffness=3.0,drag=.4,gravity=1.5,radius=.07) for _ in d['cape']+d['loin']],cape_chains=d['cape'],loincloth_chains=d['loin'],
        eye_bone_offsets=dict(bone='Head',l=bone_at('Head',[ey[0],ey[1],ez]),r=bone_at('Head',[-ey[0],ey[1],ez])),anchors=dict(heart=dict(bone='spine_03',offset=bone_at('spine_03',[0,M_([0,.292,0])[1],hz])),halo=dict(bone='spine_03',offset=bone_at('spine_03',[0,3.55,-.75])),
        **{f'wingtip_{t}_{n}':dict(bone=f'wing_{t}_{n}_tip',offset=[0,wlen[f'wing_l_{n}_tip'],0]) for t in 'lr' for n in('3a','3b','3c')}),
        drivers=[dict(bone=f'{n}_{t}',driver=f'{dr}_{t}',amount=.5) for n,(pa,dr) in TWIST.items() for t in 'lr'],
        grip=dict(hilt_diameter=.09,rotations={k:q(v) for k,v in grip_pose(sk).items()}),
        wing=dict(rest_pose='fold',bind_pose='spread',bones=[f'wing_{t}_{n}' for t in 'lr' for n,_,_ in WBONES],lengths=wlen,axes='+Y along the bone, +Z = front face of the membrane, +X = Y x Z',mirror='left local rotvec (x,y,z) == right local rotvec (x,-y,-z); quaternion (x,y,z,w) -> (x,-y,-z,w)',poses={n:{b:q(v) for b,v in p.items()} for n,p in wl.items()},
            rest_directions={f'wing_{t}_{w}':q(np.asarray(WPOSE['fold'][w][0])/np.linalg.norm(WPOSE['fold'][w][0])*[1 if t=='l' else -1,1,1]) for t in 'lr' for w,_,_ in WBONES},bind_directions={f'wing_{t}_{w}':q(np.asarray(WPOSE['spread'][w][0])/np.linalg.norm(WPOSE['spread'][w][0])*[1 if t=='l' else -1,1,1]) for t in 'lr' for w,_,_ in WBONES}),
        materials=dict(boss_body='boss_glow.png',boss_wings='boss_glow_wings.png',boss_cloth='boss_glow_cloth.png'),
        notes=['Drivers: pose_rotation(bone) = slerp(rest_rotation(driver), pose_rotation(driver), amount); helper bones share the driver rest transform and parent.','chain_params (parallel to chains) are SpringBoneSimulator3D values checked in Godot 4.8 in idle, sprint and crouch: with much lower stiffness or higher gravity the cape loses its flare and falls through the torso when he leans forward.','Glow masks are linear greyscale: >0.6 = fissure cores / eyes, 0.25-0.6 = secondary branches, <0.25 = heat halo. Threshold downwards to ignite.','Wing poses are LOCAL rotations (parent space); slerp between them per bone.'])
    json.dump(meta,open(GAME+'/boss.json','w'),indent=1); print('export',os.path.getsize(path)//1024,'KB',sum(len(p['P']) for p in prims),'verts',sum(len(p['I']) for p in prims),'tris',len(sk.names),'bones')

STAGES=dict(hand=stage_hand,geom=stage_geom,skin=stage_skin,uv=stage_uv,bake_body=stage_bake_body,bake_wing=stage_bake_wing,bake_cloth=stage_bake_cloth,export=stage_export)
if __name__=='__main__':
    for a in (sys.argv[1:] or list(STAGES)): STAGES[a](); print('done',a,flush=True)
