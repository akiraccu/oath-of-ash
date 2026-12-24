"""World-kit modelling toolkit (runs inside Blender's Python). Author space: metres, Z up, piece FRONT = -Y, X = along the wall.
The writer converts to glTF/Godot (x, z, -y), so fronts face +Z. Materials are NAMES that map to game/tex/<name>_{d,n,orm}
and to game/env/mat/<name>.tres in Godot. COLOR_0.rgb = baked AO * grime tint, COLOR_0.a = edge wear."""
import os, sys, json, math, struct, zlib
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt
HERE=os.path.dirname(os.path.abspath(__file__)); GAME=HERE+'/../game/'; ENV=GAME+'env/'
TILE=dict(wall=2.4,block=2.2,rubble=2.5,stone=2.0,trim=2.0,slab=4.0,flag=2.4,cobble=2.4,cliff=4.0,mud=2.,soil=3.,ash=2.,grass=2.,iron=1.0,wood=2.,plank=2.,bark=1.,roof=3.,cloth=1.,glass=1.,wax=1.,ember=1.,bone=1.)
TR=dict(arcade=(0,.25),quatre=(.25,.375),leaf=(.375,.5),tooth=(.5,.5625),runes=(.5625,.625),roll=(.625,.75),quoin=(.75,.875),diaper=(.875,1.))
TRH={k:(b-a)*2 for k,(a,b) in TR.items()}
V=lambda *a: np.array(a,float)
def unit(v): v=np.asarray(v,float); return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def rotz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1.]])
def rotx(a): c,s=math.cos(a),math.sin(a); return np.array([[1.,0,0],[0,c,-s],[0,s,c]])
def roty(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1.,0],[-s,0,c]])
def n3(p,f=1.,seed=0.): return noise.noise(Vector((p[0]*f+seed*17.3,p[1]*f-seed*7.7,p[2]*f+seed*3.1)))
def seed_of(name): return zlib.crc32(name.encode())&0x7fffffff

class MB:
    """polygon soup with per-corner UVs"""
    def __init__(s,seed=1): s.P=[]; s.n=0; s.F=[]; s.UV=[]; s.M=[]; s.W=[]; s.rng=np.random.default_rng(seed)
    def verts(s,p): p=np.asarray(p,float).reshape(-1,3); b=s.n; s.P.append(p); s.n+=len(p); return b
    def face(s,ix,uv,mat,w=0.): s.F.append(list(ix)); s.UV.append(np.asarray(uv,float)); s.M.append(mat); s.W.append(w)
    def pts(s): return np.concatenate(s.P) if s.P else np.zeros((0,3))
    def merge(s,o,R=None,t=(0,0,0),k=1.,flip=False):
        """add another builder transformed"""
        p=o.pts()*k
        if R is not None: p=p@np.asarray(R).T
        b=s.verts(p+np.asarray(t,float))
        for f,u,m,w in zip(o.F,o.UV,o.M,o.W):
            f=[i+b for i in f]
            if flip: f=f[::-1]; u=u[::-1]
            s.F.append(f); s.UV.append(u); s.M.append(m); s.W.append(w)
        return s
    def mirrored(s,ax=0):
        o=MB(); p=s.pts().copy(); p[:,ax]*=-1; o.verts(p)
        for f,u,m,w in zip(s.F,s.UV,s.M,s.W): o.F.append(f[::-1]); o.UV.append(u[::-1]); o.M.append(m); o.W.append(w)
        return o
    def tris(s): return sum(len(f)-2 for f in s.F)
    # --- primitives ---
    def grid(s,P,uv,mat,flip=False,close_u=False,close_v=False,w=0.):
        """P (a,b,3), uv (a+cu,b+cv,2): normal = dP/da x dP/db"""
        a,b=P.shape[:2]; base=s.verts(P.reshape(-1,3)); A=a if close_u else a-1; B=b if close_v else b-1
        for i in range(A):
            for j in range(B):
                i2=(i+1)%a; j2=(j+1)%b; q=[base+i*b+j,base+i2*b+j,base+i2*b+j2,base+i*b+j2]; t=[uv[i,j],uv[i+1,j],uv[i+1,j+1],uv[i,j+1]]
                if flip: q=q[::-1]; t=t[::-1]
                s.face(q,t,mat,w)
    def box_uv(s,p,nrm,mat,off=(0,0)):
        """planar projection along the dominant axis, metric"""
        t=TILE[mat]; a=int(np.argmax(np.abs(nrm))); p=np.asarray(p,float)
        if a==0: uv=np.stack([p[:,1]*np.sign(nrm[0]),-p[:,2]],1)
        elif a==1: uv=np.stack([-p[:,0]*np.sign(nrm[1]),-p[:,2]],1)
        else: uv=np.stack([p[:,0],-p[:,1]*np.sign(nrm[2])],1)
        return uv/t+np.asarray(off)
    def poly(s,p,mat,off=(0,0),w=0.):
        p=np.asarray(p,float); n=np.zeros(3)
        for i in range(1,len(p)-1): n+=np.cross(p[i]-p[0],p[i+1]-p[0])
        b=s.verts(p); s.face(range(b,b+len(p)),s.box_uv(p,n,mat,off),mat,w)
    def block(s,c,size,mat='stone',bev=.03,jit=.012,R=None,chip=.25,skip=(),off=None):
        """chipped stone: chamfered box (6 faces, 12 chamfers, 8 corners) with irregular corners. skip: subset of '-x +x -y +y -z +z'"""
        r=s.rng; h=np.asarray(size,float)/2; bev=min(bev,h.min()*.6); off=r.random(2) if off is None else off; C={}
        for sx in(-1,1):
            for sy in(-1,1):
                for sz in(-1,1):
                    g=np.array([sx,sy,sz]); j=r.normal(0,jit,3); b=bev*r.uniform(.6,1.5)*(1+ (r.random()<chip)*r.uniform(1,3.0)); b=min(b,h.min()*.9)
                    for a in range(3):
                        q=g*h+j; o=[k for k in range(3) if k!=a]; q=q.copy(); q[o]-=g[o]*b; C[(sx,sy,sz,a)]=q
        def put(ks,n,w):
            p=np.array([C[k] for k in ks]); nn=np.cross(p[1]-p[0],p[2]-p[0])
            if nn@n<0: ks=ks[::-1]; p=p[::-1]
            uv=s.box_uv(p,n,mat,off); q=p if R is None else p@np.asarray(R).T; b=s.verts(q+np.asarray(c,float)); s.face(range(b,b+len(p)),uv,mat,w)
        nm=['x','y','z']
        for a in range(3):
            o=[k for k in range(3) if k!=a]
            for sg in(-1,1):
                if ('-' if sg<0 else '+')+nm[a] in skip: continue
                ks=[]
                for u,v in((-1,-1),(1,-1),(1,1),(-1,1)): k=[0,0,0]; k[a]=sg; k[o[0]]=u; k[o[1]]=v; ks.append((*k,a))
                n=np.zeros(3); n[a]=sg; put(ks,n,0.)
        for a in range(3):          # chamfer along axis a
            o=[k for k in range(3) if k!=a]
            for u in(-1,1):
                for v in(-1,1):
                    if (('-' if u<0 else '+')+nm[o[0]] in skip) or (('-' if v<0 else '+')+nm[o[1]] in skip): continue
                    k=[0,0,0]; k[o[0]]=u; k[o[1]]=v; k0=list(k); k0[a]=-1; k1=list(k); k1[a]=1; n=np.array(k,float); n[o[0]]*=1.001
                    put([(*k0,o[0]),(*k1,o[0]),(*k1,o[1]),(*k0,o[1])],n,1.)
        for sx in(-1,1):
            for sy in(-1,1):
                for sz in(-1,1):
                    if any((('-' if g<0 else '+')+nm[i]) in skip for i,g in enumerate((sx,sy,sz))): continue
                    put([(sx,sy,sz,0),(sx,sy,sz,1),(sx,sy,sz,2)],np.array([sx,sy,sz*1.001]),1.)
    def sweep(s,path,prof,mat='stone',up=None,side=None,closed=False,rows=None,chip=0.,caps=False,flip=False,pclosed=False,u0=0.,smoothpath=True):
        """sweep profile prof (m,2) = (a along `side`, b along `up`) along path (n,3). side/up: (3,) or (n,3) vectors (miter handled when per-point).
        rows: optional list per profile segment: None or (trim row, v0frac, v1frac) -> mapped on the trim sheet, else metric mat."""
        path=np.asarray(path,float); prof=np.asarray(prof,float); n=len(path); m=len(prof)
        T=np.roll(path,-1,0)-np.roll(path,1,0) if closed else np.gradient(path,axis=0)
        T=unit(T); up=np.broadcast_to(np.asarray(up,float),(n,3)) if up is not None else None; side=np.broadcast_to(np.asarray(side,float),(n,3)) if side is not None else None
        if side is None: side=unit(np.cross(T,up))
        if up is None: up=unit(np.cross(side,T))
        a=prof[None,:,0,None]; b=prof[None,:,1,None]; P=path[:,None]+side[:,None]*a+up[:,None]*b
        if chip>0:
            pc=prof.mean(0); 
            k=(s.rng.random((n,m))<.22)*s.rng.uniform(.3,1.,(n,m))*chip
            if not closed: k[0]=k[-1]=0
            if not pclosed: k[:,0]=k[:,-1]=0      # open profiles end on a wall or on their mirror half: no gaps
            d=unit(pc-prof); P=P+(side[:,None]*d[None,:,0,None]+up[:,None]*d[None,:,1,None])*k[...,None]
        L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(np.concatenate([path,path[:1]]) if closed else path,axis=0),axis=1))])
        pp=np.concatenate([prof,prof[:1]]) if pclosed else prof; pl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(pp,axis=0),axis=1))])
        off=s.rng.random(2); base=s.verts(P.reshape(-1,3)); N=n if closed else n-1; Mm=m if pclosed else m-1
        for j in range(Mm):
            rw=rows[j] if rows is not None else None
            for i in range(N):
                i2=(i+1)%n; j2=(j+1)%m; q=[base+i*m+j,base+i2*m+j,base+i2*m+j2,base+i*m+j2]
                if rw: a0,a1=TR[rw[0]]; t=TILE['trim']; va=a1-(a1-a0)*rw[1]; vb=a1-(a1-a0)*rw[2]; uv=[(L[i]/t+u0,va),(L[i+1]/t+u0,va),(L[i+1]/t+u0,vb),(L[i]/t+u0,vb)]; mm='trim'
                else: t=TILE[mat]; uv=[(L[i]/t+off[0],-pl[j]/t+off[1]),(L[i+1]/t+off[0],-pl[j]/t+off[1]),(L[i+1]/t+off[0],-pl[j+1]/t+off[1]),(L[i]/t+off[0],-pl[j+1]/t+off[1])]; mm=mat
                if flip: q=q[::-1]; uv=uv[::-1]
                s.face(q,uv,mm)
        if caps and not closed:
            from mathutils.geometry import tessellate_polygon
            tri=tessellate_polygon([[Vector((a_,b_,0)) for a_,b_ in prof]]); uv=prof/TILE[mat]+off
            for i,want in((0,-T[0]),(n-1,T[-1])):
                for t_ in tri:
                    q=P[i][list(t_)]; nn=np.cross(q[1]-q[0],q[2]-q[0]); t_=list(t_) if nn@want>0 else list(t_)[::-1]; s.face([base+i*m+j for j in t_],uv[t_],mat)
        return P
    def lathe(s,prof,seg=16,mat='stone',c=(0,0,0),rows=None,ang=(0,2*math.pi),wob=0.,R=None,cap0=False,cap1=False):
        """revolve (r,z) profile, z up; profile ordered bottom->top gives outward normals"""
        full=abs(ang[1]-ang[0]-2*math.pi)<1e-6; k=seg if full else seg+1; an=np.linspace(ang[0],ang[1],seg+1)[:k]; prof=np.asarray(prof,float); m=len(prof)
        P=np.zeros((k,m,3)); P[...,0]=np.cos(an)[:,None]*prof[None,:,0]; P[...,1]=np.sin(an)[:,None]*prof[None,:,0]; P[...,2]=prof[None,:,1]
        if wob: P+=np.array([[[n3(q,2.1,3.),n3(q,2.1,5.),0] for q in r] for r in P])*wob
        pl=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(prof,axis=0),axis=1))]); rm=max(prof[:,0].max(),1e-3); off=s.rng.random(2)
        Q=P if R is None else P@np.asarray(R).T; base=s.verts((Q+np.asarray(c,float)).reshape(-1,3))
        for j in range(m-1):
            rw=rows[j] if rows is not None else None
            for i in range(seg):
                i2=(i+1)%k; q=[base+i*m+j,base+i2*m+j,base+i2*m+j+1,base+i*m+j+1]; mm='trim' if rw else mat; t=TILE[mm]; C=(ang[1]-ang[0])*rm/t; C=max(1,round(C)) if full else C; ua,ub=i/seg*C,(i+1)/seg*C
                if rw: a0,a1=TR[rw[0]]; va=a1-(a1-a0)*rw[1]; vb=a1-(a1-a0)*rw[2]
                else: ua+=off[0]; ub+=off[0]; va=-pl[j]/t+off[1]; vb=-pl[j+1]/t+off[1]
                uv=[(ua,va),(ub,va),(ub,vb),(ua,vb)]
                if prof[j,0]<1e-5: q=q[1:] if False else [q[0],q[2],q[3]]; uv=[uv[0],uv[2],uv[3]]
                elif prof[j+1,0]<1e-5: q=q[:3]; uv=uv[:3]
                s.face(q,uv,mm)
        for fl,j in((cap0,0),(cap1,m-1)):
            if fl: ix=[base+i*m+j for i in range(k)]; p=P[:,j]; uv=p[:,:2]/TILE[mat]; s.face(ix if j else ix[::-1],uv if j else uv[::-1],mat)
    def tube(s,path,r,seg=6,mat='iron',closed=False,caps=True):
        """round bar along a 3D path with parallel transport; r scalar or per point"""
        path=np.asarray(path,float); n=len(path); r=np.broadcast_to(np.asarray(r,float),(n,)); T=unit(np.roll(path,-1,0)-np.roll(path,1,0)) if closed else unit(np.gradient(path,axis=0))
        u=np.cross(T[0],(0,0,1.) if abs(T[0][2])<.9 else (1.,0,0)); u=unit(u); U=[u]
        for i in range(1,n): u=u-T[i]*(u@T[i]); u=unit(u); U.append(u)
        U=np.array(U); Wv=np.cross(T,U); a=np.linspace(0,2*math.pi,seg,endpoint=False); P=path[:,None]+(U[:,None]*np.cos(a)[None,:,None]+Wv[:,None]*np.sin(a)[None,:,None])*r[:,None,None]
        L=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(np.concatenate([path,path[:1]]) if closed else path,axis=0),axis=1))])/TILE[mat]; k=n+(1 if closed else 0); 
        uv=np.zeros((k,seg+1,2)); uv[...,0]=np.linspace(0,1,seg+1)[None]*max(2*math.pi*r.max()/TILE[mat],.15); uv[...,1]=L[:k,None]; uv+=s.rng.random(2)
        s.grid(P,uv,mat,close_u=closed,close_v=True,flip=True)
        if caps and not closed:
            for i,f in((0,True),(n-1,False)):
                b=s.verts(P[i]); ix=list(range(b,b+seg)); uvc=np.stack([np.cos(a),np.sin(a)],1)*r[i]/TILE[mat]; s.face(ix[::-1] if f else ix,uvc[::-1] if f else uvc,mat)
    def panel(s,outer,holes,y,mat,step=.8,front=True,amp=0.,seed=0.,fade=None,uvoff=(0,0),tilt=None):
        """flat (x,z) region at depth y triangulated with interior points (for vertex dirt); front -> normal -Y. amp: relief noise."""
        def dens(l,st):
            o=[]
            for a,b in zip(l,l[1:]+l[:1]):
                a,b=np.array(a,float),np.array(b,float); k=max(1,int(round(np.linalg.norm(b-a)/st))); o+=[tuple(a+(b-a)*i/k) for i in range(k)]
            return o
        outer=dens([tuple(p) for p in outer],step); holes=[[tuple(p) for p in h] for h in holes]; vs=list(outer); ed=[(i,(i+1)%len(outer)) for i in range(len(outer))]; fc=[list(range(len(outer)))]
        for h in holes: b=len(vs); vs+=h; ed+=[(b+i,b+(i+1)%len(h)) for i in range(len(h))]
        A=np.array(outer); lo,hi=A.min(0),A.max(0); allp=np.array(vs)
        nx=max(1,int((hi[0]-lo[0])/step)); nz=max(1,int((hi[1]-lo[1])/step))
        for i in range(nx+1):
            for j in range(nz+1):
                q=np.array([lo[0]+(i+.5*(j%2))*(hi[0]-lo[0])/nx,lo[1]+j*(hi[1]-lo[1])/nz])
                if inside(q,outer) and not any(inside(q,h) for h in holes) and np.min(np.linalg.norm(allp-q,axis=1))>step*.45: vs.append(tuple(q))
        r=delaunay_2d_cdt([Vector(v) for v in vs],ed,[],1,1e-5); V2=np.array([tuple(v) for v in r[0]]); T=r[2]; P=np.stack([V2[:,0],np.full(len(V2),y),V2[:,1]],1); keep=[]
        for t in T:
            c=V2[list(t)].mean(0)
            if not inside(c,outer) or any(inside(c,h) for h in holes): continue
            a=V2[t[1]]-V2[t[0]]; b=V2[t[2]]-V2[t[0]]; keep.append(t if a[0]*b[1]-a[1]*b[0]>0 else t[::-1])
        if amp:
            bd=set(); 
            for i,v in enumerate(V2):
                f=min(1,min(v[0]-lo[0],hi[0]-v[0])/.6) if fade is None else fade(v); P[i,1]+=amp*f*n3((v[0],y*3,v[1]),.55,seed)*2
        if tilt is not None: P[:,1]+=tilt(V2)
        base=s.verts(P); t_=TILE[mat]
        for t in keep:
            ix=[int(i) for i in t]; uv=np.stack([V2[ix,0]*(1 if front else -1),-V2[ix,1]],1)/t_+np.asarray(uvoff)
            q=[base+i for i in ix]
            if not front: q=q[::-1]; uv=uv[::-1]
            s.face(q,uv,mat)
        return P
def inside(p,poly):
    x,y=p; c=False; n=len(poly); j=n-1
    for i in range(n):
        xi,yi=poly[i]; xj,yj=poly[j]
        if (yi>y)!=(yj>y) and x<(xj-xi)*(y-yi)/(yj-yi)+xi: c=not c
        j=i
    return c

# ---------- curves ----------
def arch_pts(w,spring,seg=8,k=1.,x0=0.,base=None):
    """pointed arch, clear width w, arcs of radius w*k centred on the springing line; left springing -> apex -> right. base: add jamb feet"""
    R=w*k; cx=R-w/2; a1=math.acos((R-w/2)/R) if k>=1 else math.acos(max(-1,min(1,cx/R))); L=[]
    for i in range(seg+1): a=a1*i/seg; L.append((x0+cx-R*math.cos(a),spring+R*math.sin(a)))
    r=[(2*x0-x,z) for x,z in L[::-1]][1:]; pts=L+r
    if base is not None: pts=[(x0-w/2,base)]+pts+[(x0+w/2,base)]
    return pts
def apex(w,spring,k=1.): R=w*k; cx=R-w/2; return spring+math.sqrt(max(R*R-cx*cx,0))
def dens_line(a,b,st): a,b=np.asarray(a,float),np.asarray(b,float); k=max(1,int(math.ceil(np.linalg.norm(b-a)/st))); return [a+(b-a)*i/k for i in range(k+1)]
def frames2d(pts,closed=False):
    """for a path in the XZ plane: outward (left-hand) mitred side vectors"""
    p=np.asarray(pts,float); n=len(p); S=[]
    for i in range(n):
        a=p[i]-p[i-1] if (i or closed) else p[1]-p[0]; b=p[(i+1)%n]-p[i] if (i<n-1 or closed) else a; a=unit(a); b=unit(b); na=np.array([-a[1],a[0]]); nb=np.array([-b[1],b[0]]); m=na+nb; m=m/max(m@m,.35)*2/1.0*.5*2 if False else m/max(1e-6,np.linalg.norm(m)); m=m/max(.4,m@na); S.append((m[0],0,m[1]))
    return np.array(S)

# ---------- finishing ----------
def corner_normals(P,F,ang=42.):
    """area*angle weighted normals with an angle limit (gives clean bevels)"""
    key={}; ids=np.zeros(len(P),int); q=np.round(P*2000).astype(int)
    for i,k in enumerate(map(tuple,q)): ids[i]=key.setdefault(k,len(key))
    fn=[]; ar=[]
    for f in F:
        p=P[f]; n=np.zeros(3)
        for i in range(1,len(f)-1): n+=np.cross(p[i]-p[0],p[i+1]-p[0])
        a=np.linalg.norm(n); fn.append(n/a if a>1e-14 else np.array([0,0,1.])); ar.append(a)
    inc=[[] for _ in key]
    for fi,f in enumerate(F):
        for v in f: inc[ids[v]].append(fi)
    fn=np.array(fn); ar=np.array(ar); c=math.cos(math.radians(ang)); out=[]
    for fi,f in enumerate(F):
        r=[]
        for v in f:
            I=inc[ids[v]]; d=fn[I]@fn[fi]; w=np.where(d>c,ar[I],0); n=(fn[I]*w[:,None]).sum(0); l=np.linalg.norm(n); r.append(n/l if l>1e-14 else fn[fi])
        out.append(np.array(r))
    return out,ids
_hemi=None
def ao_bake(P,N,bvh,rays=40,dist=1.6,ground=True,eps=.012):
    global _hemi
    if _hemi is None:
        r=np.random.default_rng(5); i=np.arange(rays)+.5; ph=np.pi*(1+5**.5)*i; ct=np.sqrt(1-i/rays); st=np.sqrt(i/rays); _hemi=np.stack([np.cos(ph)*st,np.sin(ph)*st,ct],1)
    out=np.ones(len(P))
    for k,(p,n) in enumerate(zip(P,N)):
        a=np.array([0,0,1.]) if abs(n[2])<.9 else np.array([1.,0,0]); u=unit(np.cross(a,n)); v=np.cross(n,u); D=_hemi[:,0:1]*u+_hemi[:,1:2]*v+_hemi[:,2:3]*n; o=Vector(p+n*eps); occ=0.
        for d in D:
            h=bvh.ray_cast(o,Vector(d),dist)[3]
            if ground and d[2]<-1e-3:
                g=(o.z+.01)/-d[2]
                if g>0 and (h is None or g<h) and g<dist: h=g
            if h is not None: occ+=1-(h/dist)**.7
        out[k]=1-occ/len(D)
    return out
def finish(mb,seed=1.,grime=1.,ground=True,ao_dist=1.6,rays=40,ang=42.,ao_pow=1.25,extra=None,grime_h=1.6):
    """-> dict per material: P,N,UV,C,I arrays in glTF space"""
    P=mb.pts(); F=mb.F; CN,ids=corner_normals(P,F,ang); bvh=BVHTree.FromPolygons([tuple(p) for p in P]+([tuple(p) for p in extra[0]] if extra else []),[tuple(f) for f in F]+([tuple(i+len(P) for i in f) for f in extra[1]] if extra else []))
    # unique (position, normal) pairs for the bake
    key={}; UP=[]; UN=[]; cid=[]
    for f,n in zip(F,CN):
        r=[]
        for v,nn in zip(f,n):
            k=(ids[v],*np.round(nn*6).astype(int))
            if k not in key: key[k]=len(UP); UP.append(P[v]); UN.append(nn)
            r.append(key[k])
        cid.append(r)
    UP=np.array(UP); UN=np.array(UN); ao=ao_bake(UP,UN,bvh,rays,ao_dist,ground)
    # wear from chamfer faces
    wr=np.zeros(len(UP)); 
    for r,w in zip(cid,mb.W):
        if w: wr[r]=np.maximum(wr[r],w)
    col=np.zeros((len(UP),4)); zmin=P[:,2].min()
    for i,(p,n) in enumerate(zip(UP,UN)):
        a=ao[i]**ao_pow; st=.5+.5*n3((p[0]*2.2,p[1]*2.2,p[2]*.22),1.,seed)      # vertical leak streaks
        big=.5+.5*n3(p,.33,seed+4); low=math.exp(-max(p[2]-zmin,0)/grime_h)*(.55+.9*(.5+.5*n3(p,1.1,seed+9)))
        g=grime*min(1.,.55*low+.45*max(0,st-.45)*1.5*(abs(n[2])<.7)+.30*max(0,big-.45)); sh=max(.13,a)
        col[i,:3]=sh*(1-g*np.array([.52,.50,.56])); col[i,3]=min(1.,wr[i]*(.45+.8*max(0,.5+n3(p,3.,seed+2))))
    out={}
    for f,uv,m,cr,n in zip(F,mb.UV,mb.M,cid,CN):
        o=out.setdefault(m,dict(k={},P=[],N=[],UV=[],C=[],I=[])); ix=[]
        for v,t,c,nn in zip(f,uv,cr,n):
            k=(ids[v],c,round(float(t[0])*4096),round(float(t[1])*4096))
            if k not in o['k']: o['k'][k]=len(o['P']); o['P'].append(P[v]); o['N'].append(nn); o['UV'].append(t); o['C'].append(col[c])
            ix.append(o['k'][k])
        if len(ix)==4:   # split along the shorter diagonal
            a,b,c_,d=(np.array(o['P'][i]) for i in ix)
            o['I']+=[ix[0],ix[1],ix[2],ix[0],ix[2],ix[3]] if np.linalg.norm(a-c_)<=np.linalg.norm(b-d) else [ix[1],ix[2],ix[3],ix[1],ix[3],ix[0]]
        else:
            for i in range(1,len(ix)-1): o['I']+=[ix[0],ix[i],ix[i+1]]
    for m,o in out.items():
        p=np.array(o['P']); nn=np.array(o['N']); I=np.array(o['I']).reshape(-1,3); q=p[I]; ok=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-10
        out[m]=dict(P=np.stack([p[:,0],p[:,2],-p[:,1]],1),N=np.stack([nn[:,0],nn[:,2],-nn[:,1]],1),UV=np.array(o['UV']),C=np.clip(np.array(o['C']),0,1),I=I[ok])
    return out
def fast(mb,ang=42.,shade=None):
    """finish without a ray bake (simple props): C = white or shade(p,n)"""
    global _hemi
    return finish(mb,rays=1) 

# ---------- GLB writer (textures stay external & shared: ../tex/<name>_*.jpg) ----------
_CT={'f4':5126,'u4':5125,'u2':5123,'u1':5121}
MATS={}      # name -> extra glTF material dict (overrides)
def tex_uri(n,s):
    if os.path.exists(f'{ENV}tex/{n}_{s}.jpg'): return f'tex/{n}_{s}.jpg'
    for e in('jpg','png'):
        if os.path.exists(f'{GAME}tex/{n}_{s}.{e}'): return f'../tex/{n}_{s}.{e}'
    raise FileNotFoundError(n+'_'+s)
class GLB:
    """nodes = [dict(name, prims={mat:arrays}|None, t=(x,y,z) glTF, parent=name|None, col=False)]"""
    def __init__(s): s.nodes=[]; s.mats=[]; s.images=[]
    def add(s,name,prims=None,t=None,parent=None,r=None): s.nodes.append(dict(name=name,prims=prims,t=t,parent=parent,r=r)); return s
    def col_box(s,name,c,size,k,parent=None,Rz=0.):
        """convex collision box, author space centre/size"""
        h=np.asarray(size,float)/2; p=np.array([[x,y,z] for x in(-1,1) for y in(-1,1) for z in(-1,1)])*h; p=p@rotz(Rz).T+np.asarray(c,float); return s.col_hull(name,p,k,parent)
    def col_hull(s,name,p,k,parent=None):
        from mathutils import geometry; import bmesh; bm=bmesh.new()
        for q in np.asarray(p,float): bm.verts.new(q)
        r=bmesh.ops.convex_hull(bm,input=bm.verts); bmesh.ops.triangulate(bm,faces=bm.faces); bm.verts.ensure_lookup_table(); bm.verts.index_update()
        V=[]; I=[]
        for f in bm.faces:
            for v in f.verts: I.append(v.index)
        P=np.array([v.co for v in bm.verts]); bm.free(); used=sorted(set(I)); mp={a:b for b,a in enumerate(used)}; P=P[used]; I=np.array([mp[i] for i in I]).reshape(-1,3)
        s.nodes.append(dict(name=f'{name}_c{k}-convcolonly',col=(np.stack([P[:,0],P[:,2],-P[:,1]],1),I),t=None,parent=parent,r=None,prims=None)); return s
    def col_mesh(s,name,P,I,k=0,parent=None):
        """trimesh collision (glTF-space arrays)"""
        s.nodes.append(dict(name=f'{name}_t{k}-colonly',col=(np.asarray(P),np.asarray(I)),t=None,parent=parent,r=None,prims=None)); return s
    def save(s,path):
        j=dict(asset=dict(version='2.0',generator='ooa-env'),buffers=[{}],bufferViews=[],accessors=[],nodes=[],meshes=[],materials=[],textures=[],images=[],samplers=[dict(magFilter=9729,minFilter=9987)]); b=bytearray(); mi={}; ti={}
        def view(d,t=None):
            while len(b)%4: b.append(0)
            v=dict(buffer=0,byteOffset=len(b),byteLength=len(d)); 
            if t: v['target']=t
            b.extend(d); j['bufferViews'].append(v); return len(j['bufferViews'])-1
        def acc(a,typ,t=None,mm=False,norm=False):
            a=np.ascontiguousarray(a); q=dict(bufferView=view(a.tobytes(),t),componentType=_CT[a.dtype.str[1:]],count=len(a),type=typ)
            if norm: q['normalized']=True
            if mm: q['min']=a.min(0).tolist(); q['max']=a.max(0).tolist()
            j['accessors'].append(q); return len(j['accessors'])-1
        def tex(uri,data=None):
            if uri not in ti:
                if data: j['images'].append(dict(bufferView=view(data[0]),mimeType=data[1],name=uri))
                else: j['images'].append(dict(uri=uri))
                j['textures'].append(dict(source=len(j['images'])-1,sampler=0)); ti[uri]=len(j['textures'])-1
            return dict(index=ti[uri])
        def mat(m):
            if m not in mi:
                x=dict(MATS.get(m,{})); d=dict(name=m,doubleSided=x.get('double',False)); pb=dict(metallicFactor=1.,roughnessFactor=1.)
                if x.get('notex'): pb=dict(baseColorFactor=list(x['color']),metallicFactor=x.get('metal',0.),roughnessFactor=x.get('rough',.8))
                elif 'data' in x:
                    q=x['data']; pb['baseColorTexture']=tex(m+'_d',q['d']); 
                    if 'orm' in q: o=tex(m+'_orm',q['orm']); pb['metallicRoughnessTexture']=o; d['occlusionTexture']=o
                    else: pb['metallicFactor']=0.
                    if 'n' in q: d['normalTexture']=tex(m+'_n',q['n'])
                else:
                    t=x.get('tex',m); pb['baseColorTexture']=tex(tex_uri(t,'d')); o=tex(tex_uri(t,'orm')); pb['metallicRoughnessTexture']=o; d['occlusionTexture']=o; d['normalTexture']=tex(tex_uri(t,'n'))
                if 'color' in x: pb['baseColorFactor']=list(x['color'])
                if 'emit' in x: d['emissiveFactor']=list(x['emit'])
                if 'emit_tex' in x: q_=x['emit_tex'].rsplit('_',1); d['emissiveTexture']=tex(tex_uri(*q_))
                if 'alpha' in x: d['alphaMode']=x['alpha']; d.update({'alphaCutoff':.5} if x['alpha']=='MASK' else {})
                d['pbrMetallicRoughness']=pb; j['materials'].append(d); mi[m]=len(j['materials'])-1
            return mi[m]
        ix={n['name']:i for i,n in enumerate(s.nodes)}; roots=[]
        for i,n in enumerate(s.nodes):
            d=dict(name=n['name'])
            if n.get('t') is not None: d['translation']=[float(x) for x in n['t']]
            if n.get('r') is not None: d['rotation']=[float(x) for x in n['r']]
            if n.get('col') is not None:
                P,I=n['col']; j['meshes'].append(dict(name=n['name'],primitives=[dict(attributes=dict(POSITION=acc(P.astype('f4'),'VEC3',34962,True)),indices=acc(I.reshape(-1).astype('u2' if len(P)<65535 else 'u4'),'SCALAR',34963))])); d['mesh']=len(j['meshes'])-1
            elif n['prims']:
                pr=[]
                for m,o in n['prims'].items():
                    if not len(o['I']): continue
                    at=dict(POSITION=acc(o['P'].astype('f4'),'VEC3',34962,True),NORMAL=acc(o['N'].astype('f4'),'VEC3',34962),TEXCOORD_0=acc(o['UV'].astype('f4'),'VEC2',34962))
                    if 'C' in o and MATS.get(m,{}).get('alpha'): o['C']=np.column_stack([np.asarray(o['C'])[:,:3],np.ones(len(o['C']))])   # glTF multiplies COLOR_0.a into the cut-out
                    if 'C' in o: at['COLOR_0']=acc((np.clip(o['C'],0,1)*255+.5).astype('u1'),'VEC4',34962,norm=True)
                    pr.append(dict(attributes=at,indices=acc(o['I'].reshape(-1).astype('u2' if len(o['P'])<65535 else 'u4'),'SCALAR',34963),material=mat(m)))
                j['meshes'].append(dict(name=n['name'],primitives=pr)); d['mesh']=len(j['meshes'])-1
            j['nodes'].append(d)
        for i,n in enumerate(s.nodes):
            if n['parent']: j['nodes'][ix[n['parent']]].setdefault('children',[]).append(i)
            else: roots.append(i)
        j['scenes']=[dict(nodes=roots,name=os.path.basename(path)[:-4])]; j['scene']=0
        for k in('materials','textures','images'): 
            if not j[k]: del j[k]
        while len(b)%4: b.append(0)
        j['buffers'][0]['byteLength']=len(b); js=json.dumps(j,separators=(',',':')).encode(); js+=b' '*(-len(js)%4); os.makedirs(os.path.dirname(path),exist_ok=True)
        with open(path,'wb') as f: f.write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+bytes(b))
        t=sum(len(o['I']) for n in s.nodes if n.get('prims') for o in n['prims'].values()); A=[n for n in s.nodes if n.get('prims')]
        lo=np.min([o['P'].min(0) for n in A for o in n['prims'].values()],0); hi=np.max([o['P'].max(0) for n in A for o in n['prims'].values()],0)
        print(f"PIECE {os.path.basename(path)} tris {t} size {np.round(hi-lo,2).tolist()} lo {np.round(lo,2).tolist()} mats {list(mi)} kb {len(b)//1024}",flush=True)
def piece(name,mb,cols=(),**kw):
    """finish + collision boxes [(centre,size[,Rz])] + save as game/env/<name>.glb with one visual node <name>"""
    g=GLB(); g.add(name,finish(mb,seed=(seed_of(name)%97)/7.,**kw))
    for k,c in enumerate(cols):
        if isinstance(c,np.ndarray): g.col_hull(name,c,k)
        else: g.col_box(name,c[0],c[1],k,Rz=c[2] if len(c)>2 else 0.)
    g.save(ENV+name+'.glb'); return g
