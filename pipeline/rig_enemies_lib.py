"""Mesh surgery, weighting and metadata helpers shared by the rig_enemies*.py scripts (numpy/scipy only).
Everything is in glTF space (+Y up, characters face +Z, their left = +X)."""
import sys, os, io, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_kit import *
from PIL import Image
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
os.environ.setdefault('NUMBA_CACHE_DIR', SCRATCH+'/out/rig-enemies/nb')
import numba as nb

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MINT = SCRATCH + '/dl/mint/'
OUT = SCRATCH + '/out/rig-enemies'
def smooth(x, a=0., b=1.):
    t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1); return t*t*(3-2*t)
def unit(v): v = np.asarray(v, float); return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

class Mesh:
    """P,N (n,3) UV (n,2) F (m,3). `tags`: extra per-vertex arrays carried through every operation."""
    def __init__(s, P, N, UV, F, tags=None): s.P=np.asarray(P,float); s.N=np.asarray(N,float); s.UV=np.asarray(UV,float); s.F=np.asarray(F,int).reshape(-1,3); s.tags=dict(tags or {}); s._w=None
    def copy(s): return Mesh(s.P.copy(), s.N.copy(), s.UV.copy(), s.F.copy(), {k:v.copy() for k,v in s.tags.items()})
    # --- topology
    def weld(s):
        """(w, nw): welded id for every split vertex"""
        if s._w is None:
            _, w = np.unique(np.round(s.P*2e4).astype(int), axis=0, return_inverse=True); w=w.reshape(-1); s._w=(w, w.max()+1 if len(w) else 0)
        return s._w
    def wP(s): w,n=s.weld(); Q=np.zeros((n,3)); Q[w]=s.P; return Q
    def edges(s):
        w,_=s.weld(); f=w[s.F]; e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=np.sort(e,1); return np.unique(e[e[:,0]!=e[:,1]],axis=0)
    def graph(s, cost=None):
        e=s.edges(); Q=s.wP(); _,n=s.weld(); d=np.linalg.norm(Q[e[:,0]]-Q[e[:,1]],axis=1)+1e-7
        if cost is not None: d=d*cost[e].mean(1)
        return coo_matrix((np.r_[d,d],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr()
    def geo(s, seeds, limit=np.inf, blocked=None):
        """geodesic distance (per split vertex) from split-vertex mask/indices, not crossing `blocked` split vertices"""
        w,n=s.weld(); g=s.graph(); sw=np.unique(w[seeds])
        if blocked is not None:
            b=np.zeros(n,bool); b[w[blocked]]=True; k=csr_matrix((np.where(b,0.,1.),(np.arange(n),np.arange(n))),(n,n)); g=(k@g@k).tocsr(); g.eliminate_zeros()
        return dijkstra(g,directed=False,indices=sw,min_only=True,limit=limit)[w]
    def comps(s):
        """(count, per split vertex component id) on the welded graph"""
        w,n=s.weld(); c,l=connected_components(s.graph(),directed=False); return c,l[w]
    def smooth_field(s, v, it=5, lam=.5, mask=None):
        """Laplacian smoothing of a per-split-vertex field on the welded graph (mask = vertices allowed to change)"""
        w,n=s.weld(); e=s.edges(); A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); dg=np.maximum(np.asarray(A.sum(1)).ravel(),1)
        v=np.asarray(v,float); one=v.ndim==1; v=v[:,None] if one else v; q=np.zeros((n,v.shape[1])); q[w]=v; m=np.ones(n,bool)
        if mask is not None: m[:]=False; m[w[mask]]=True
        for _ in range(it): r=(A@q)/dg[:,None]; q[m]=(1-lam)*q[m]+lam*r[m]
        q=q[w]; return q[:,0] if one else q
    # --- edit
    def compact(s):
        u,inv=np.unique(s.F,return_inverse=True); return Mesh(s.P[u],s.N[u],s.UV[u],inv.reshape(-1,3),{k:v[u] for k,v in s.tags.items()})
    def faces(s, m): r=s.copy(); r.F=s.F[m]; return r.compact()
    def drop_verts(s, vm): return s.faces(~vm[s.F].any(1))
    def clip(s, f, cap=False, capuv=None):
        """keep the part where the per-split-vertex scalar field f>0 (triangles are cut exactly). cap=True closes the cut."""
        f=np.asarray(f,float).copy(); f[np.abs(f)<1e-7]=1e-7; pos=f>0; k=pos[s.F].sum(1); keep=s.F[k==3]; cut=s.F[(k==1)|(k==2)]
        P=[s.P]; nb=len(s.P); ea=[]; eb=[]; et=[]; cache={}; newF=[]; segs=[]; sf=[]
        def mid(a,b):
            key=(a,b) if a<b else (b,a)
            if key not in cache: cache[key]=nb+len(ea); ea.append(key[0]); eb.append(key[1]); et.append(f[key[0]]/(f[key[0]]-f[key[1]]))
            return cache[key]
        for t in cut:
            p=pos[t]
            if p.sum()==1: i=int(np.argmax(p)); a,b,c=t[i],t[(i+1)%3],t[(i+2)%3]; x,y=mid(a,b),mid(a,c); newF.append((a,x,y)); segs.append((x,y)); sf.append(len(newF)-1)
            else: i=int(np.argmin(p)); a,b,c=t[i],t[(i+1)%3],t[(i+2)%3]; x,y=mid(a,b),mid(a,c); newF+= [(x,b,c),(x,c,y)]; segs.append((y,x)); sf.append(len(newF)-2)
        ea,eb,et=np.array(ea,int),np.array(eb,int),np.array(et,float)[:,None]
        L=lambda v:np.concatenate([v,(v[ea]*(1-et)+v[eb]*et) if len(ea) else v[:0]])
        r=Mesh(L(s.P),unit(L(s.N)),L(s.UV),np.concatenate([keep,np.array(newF,int).reshape(-1,3)]),{k:L(v.astype(float).reshape(len(v),-1)).reshape((-1,)+v.shape[1:]) for k,v in s.tags.items()})
        # UV seams: interpolating between split vertices of one triangle is always inside one island, so this is safe
        if cap and segs: r._cap(np.array(segs),capuv,r.UV[np.array(newF)[sf]].mean(1))
        return r.compact()
    def side(s, f, seed, centre=None, rad=None):
        """Limb selection. f = scalar field whose zero set is the joint cut; it only counts inside the ball (centre, rad).
        Returns a clean clip field: >0 exactly on the piece connected to the point `seed`."""
        w,n=s.weld(); Q=s.wP(); fw=np.zeros(n); fw[w]=np.asarray(f,float); fw[np.abs(fw)<1e-6]=1e-6
        reg=np.ones(n,bool) if centre is None else (np.linalg.norm(Q[:,None]-np.atleast_2d(np.asarray(centre,float))[None],axis=2)<np.atleast_1d(rad)[None]).any(1)
        e=s.edges(); cut=(fw[e[:,0]]*fw[e[:,1]]<0)&reg[e].any(1); e=e[~cut]
        _,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)),directed=False); d=l==l[np.argmin(np.linalg.norm(Q-np.asarray(seed,float),axis=1))]
        return (np.where(d,1,-1)*np.abs(fw))[w]
    def cut_at(s, f, seed, centre=None, rad=None, cap=True):
        """-> (piece containing seed, the rest)"""
        g=s.side(f,seed,centre,rad); return s.clip(g,cap=cap), s.clip(-g,cap=cap)
    def mincut(s, a, b):
        """two fused bodies separated at their thinnest necks: a,b = split-vertex masks that surely belong to either side. Returns a clip field (>0 = a's side)"""
        from scipy.sparse.csgraph import maximum_flow, breadth_first_order
        w,n=s.weld(); Q=s.wP(); e=s.edges(); L=np.linalg.norm(Q[e[:,0]]-Q[e[:,1]],axis=1); c=np.clip(1e4*np.median(L)/np.maximum(L,1e-5),1e3,1e5)*0+1e4+1e6*L*0
        c=(1e4*np.clip(np.median(L)/np.maximum(L,1e-5),.2,3)**-1).astype(np.int32)+1
        A=np.unique(w[a]); B=np.unique(w[b]); S,T=n,n+1; INF=2**29
        I=np.r_[e[:,0],e[:,1],np.full(len(A),S),B]; J=np.r_[e[:,1],e[:,0],A,np.full(len(B),T)]; C=np.r_[c,c,np.full(len(A)+len(B),INF)].astype(np.int32)
        G=csr_matrix((C,(I,J)),(n+2,n+2)); f=maximum_flow(G,S,T); r=G-f.flow; r.data=np.where(r.data>0,r.data,0); r.eliminate_zeros(); o=breadth_first_order(r,S,return_predecessors=False); m=np.zeros(n+2,bool); m[o]=True
        return np.where(m[:n],1.,-1.)[w]
    def _cap(s, segs, uv=None, suv=None):
        """close the loops made by directed segments with centroid fans (good for small convex-ish holes)"""
        key=np.round(s.P*2e4).astype(int); nx={}; 
        su={}
        for i,(a,b) in enumerate(segs): nx.setdefault(tuple(key[b]),[]).append((b,a)); su[b]=suv[i] if suv is not None else s.UV[b]          # cap winds opposite to the surface
        used=set(); P=[];N=[];U=[];F=[]; T={k:[] for k in s.tags}; base=len(s.P)
        for st in list(nx):
            if st in used: continue
            loop=[]; cur=st
            while cur in nx and cur not in used: used.add(cur); b,a=nx[cur][0]; loop.append((b,a)); cur=tuple(key[a])
            if len(loop)<3: continue
            v=np.array([b for b,a in loop]); p=s.P[v]; c=p.mean(0); n=np.zeros(3)
            for i in range(len(p)): n+=np.cross(p[i]-c,p[(i+1)%len(p)]-c)
            n=unit(n); o=base+len(P); u=np.asarray(uv if uv is not None else su[v[0]],float)
            for i in v: P.append(s.P[i]); N.append(n); U.append(u); [T[k].append(s.tags[k][i]) for k in T]
            P.append(c); N.append(n); U.append(u); [T[k].append(s.tags[k][v].mean(0)) for k in T]
            m=len(v); F+= [(o+i,o+(i+1)%m,o+m) for i in range(m)]
        if F:
            s.P=np.vstack([s.P,P]); s.N=np.vstack([s.N,N]); s.UV=np.vstack([s.UV,U]); s.F=np.vstack([s.F,F]); s._w=None
            for k in T: s.tags[k]=np.concatenate([s.tags[k],np.array(T[k]).reshape((-1,)+s.tags[k].shape[1:])])
    def fill_holes(s, maxlen=400, uv=None):
        """cap every open boundary loop"""
        w,_=s.weld(); f=w[s.F]; E={}
        for t,g in zip(s.F,f):
            for i in range(3): E.setdefault((g[i],g[(i+1)%3]),(t[i],t[(i+1)%3]))
        seg=[v for (a,b),v in E.items() if (b,a) not in E and a!=b]
        if seg: s._cap(np.array(seg),uv)
        return s
    def recompute_normals(s, mask=None):
        w,n=s.weld(); p=s.P[s.F]; fn=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); q=np.zeros((n,3)); [np.add.at(q,w[s.F[:,i]],fn) for i in range(3)]; q=unit(q)[w]
        if mask is None: s.N=q
        else: s.N[mask]=q[mask]
        return s
    def xform(s, R_=None, t=(0,0,0), sc=1.):
        r=s.copy(); sc=np.broadcast_to(np.asarray(sc,float),(3,)); r.P=r.P*sc; r.N=unit(r.N/sc)
        if R_ is not None: r.P=R_.apply(r.P); r.N=R_.apply(r.N)
        r.P=r.P+np.asarray(t,float); r._w=None; return r
    def flip(s): r=s.copy(); r.F=r.F[:,::-1]; r.N=-r.N; return r
    def __add__(s,o):
        ks=set(s.tags)&set(o.tags); return Mesh(np.vstack([s.P,o.P]),np.vstack([s.N,o.N]),np.vstack([s.UV,o.UV]),np.vstack([s.F,o.F+len(s.P)]),{k:np.concatenate([s.tags[k],o.tags[k]]) for k in ks})

def load_mint(name):
    g=Glb(MINT+name+'.glb'); a=g.j['meshes'][0]['primitives'][0]; at=a['attributes']; M=np.eye(4)
    nd=next(n for n in g.j['nodes'] if 'mesh' in n); P=np.asarray(g.acc(at['POSITION']),float); N=np.asarray(g.acc(at['NORMAL']),float)
    if 'scale' in nd: P=P*nd['scale']
    if 'rotation' in nd: q=R.from_quat(nd['rotation']); P=q.apply(P); N=q.apply(N)
    if 'translation' in nd: P=P+nd['translation']
    m=Mesh(P,N,np.asarray(g.acc(at['TEXCOORD_0']),float),np.asarray(g.acc(a['indices'])).astype(int).reshape(-1,3))
    mat=g.j['materials'][a.get('material',0)]; pbr=mat['pbrMetallicRoughness']; tx=lambda t: g.j['textures'][t['index']]['source']
    im=lambda i: np.asarray(Image.open(io.BytesIO(g.image(i)[0])).convert('RGB')).astype(np.float32)/255
    m.img=dict(d=im(tx(pbr['baseColorTexture'])),orm=im(tx(pbr['metallicRoughnessTexture'])),n=im(tx(mat['normalTexture']))); m.mat=mat
    return m

def sample(img, uv):
    h,w=img.shape[:2]; x=np.clip((uv[:,0]%1)*w,0,w-1).astype(int); y=np.clip((uv[:,1]%1)*h,0,h-1).astype(int); return img[y,x]
def face_color(m, img): u=m.UV[m.F]; return np.mean([sample(img,(u*np.array(b)[None,:,None]).sum(1)) for b in ((.34,.33,.33),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6))],0)
def lum(c): return c@np.array([.2126,.7152,.0722],c.dtype)
def noise2(h, w, cells=8, oct=5, seed=0, wrap=False):
    """fractal value noise 0..1"""
    rg=np.random.default_rng(seed); o=np.zeros((h,w),np.float32); amp=1.; tot=0
    for k in range(oct):
        c=min(cells*2**k,min(h,w)//2); g=(rg.random((c+3,c+3))*255).astype(np.float32); im=np.asarray(Image.fromarray(g).resize((int(w*(c+3)/c),int(h*(c+3)/c)),Image.BICUBIC))[:h,:w]/255
        o+=amp*im; tot+=amp; amp*=.55
    o/=tot; lo,hi=np.percentile(o,(1,99)); return np.clip((o-lo)/(hi-lo),0,1)
def enc(img, q=92, size=None, fmt='JPEG'):
    im=Image.fromarray((np.clip(img,0,1)*255+.5).astype(np.uint8))
    if size and im.size[0]>size: im=im.resize((size,size),Image.LANCZOS)
    b=io.BytesIO(); im.save(b,fmt,**(dict(quality=q,subsampling=0) if fmt=='JPEG' else {})); return b.getvalue(),'image/jpeg' if fmt=='JPEG' else 'image/png'

class MatSet:
    """collects images + materials for kit.save_character"""
    def __init__(s): s.images=[]; s.mats=[]; s.names={}
    def tex(s, img, **k): s.images.append(enc(img,**k)); return len(s.images)-1
    def add(s, name, d=None, orm=None, n=None, e=None, size=None, q=92, double=True, mask=None, ef=(1,1,1), estr=1., base=(1,1,1,1), rough=1., metal=1., nscale=1.):
        m=dict(name=name,doubleSided=double,pbrMetallicRoughness=dict(baseColorFactor=list(base),metallicFactor=metal,roughnessFactor=rough))
        if d is not None:
            if mask is not None: im=np.dstack([d,mask]); m['alphaMode']='MASK'; m['alphaCutoff']=.5; m['pbrMetallicRoughness']['baseColorTexture']=dict(index=s.tex(im,size=size,fmt='PNG'))
            else: m['pbrMetallicRoughness']['baseColorTexture']=dict(index=s.tex(d,size=size,q=q))
        if orm is not None: i=s.tex(orm,size=size,q=q); m['pbrMetallicRoughness']['metallicRoughnessTexture']=dict(index=i); m['occlusionTexture']=dict(index=i)
        if n is not None: m['normalTexture']=dict(index=s.tex(n,size=size,q=q),scale=nscale)
        if e is not None: m['emissiveTexture']=dict(index=s.tex(e,size=min(size or 1024,1024),q=q)); m['emissiveFactor']=list(ef)
        elif ef!=(1,1,1): m['emissiveFactor']=list(ef)
        if estr!=1. : m['extensions']=dict(KHR_materials_emissive_strength=dict(emissiveStrength=estr))
        s.mats.append(m); s.names[name]=len(s.mats)-1; return len(s.mats)-1

# ---------- weights ----------
class Weights:
    """dense weights (n, bones) with named access; finish() -> J,W with 4 influences"""
    def __init__(s, n, names): s.names=list(names); s.ix={k:i for i,k in enumerate(names)}; s.W=np.zeros((n,len(names)))
    def __getitem__(s,k): return s.W[:,s.ix[k]]
    def rigid(s, mask, bone): s.W[mask]=0; s.W[mask,s.ix[bone]]=1
    def set(s, mask, d):
        """d: {bone: array over all vertices or scalar}; replaces the rows in mask"""
        idx=np.where(mask)[0]; s.W[idx]=0
        for b,v in d.items(): v=np.broadcast_to(np.asarray(v,float),(len(s.W),)); s.W[idx,s.ix[b]]+=v[idx]
    def shift(s, src, dst, f):
        """move fraction f of the src bone's weight to dst"""
        a=s.W[:,s.ix[src]]*f; s.W[:,s.ix[src]]-=a; s.W[:,s.ix[dst]]+=a
    def normalise(s): s.W=np.maximum(s.W,0); t=s.W.sum(1,keepdims=True); assert (t>1e-6).all(), f'{(t<=1e-6).sum()} unweighted vertices'; s.W/=t
    def finish(s, eps=.004):
        s.normalise(); W=np.where(s.W<eps,0,s.W); J=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,J,1); w/=w.sum(1,keepdims=True); J=np.where(w>0,J,0); return J.astype(np.uint16),w.astype(np.float32)

def chain_param(P, pts):
    """for points P and a polyline pts (k,3): (segment float parameter, distance to the polyline)"""
    pts=np.asarray(pts,float); best=np.full(len(P),np.inf); par=np.zeros(len(P))
    for i in range(len(pts)-1):
        a,d=pts[i],pts[i+1]-pts[i]; t=np.clip(((P-a)@d)/(d@d),0,1); q=np.linalg.norm(P-a-t[:,None]*d,axis=1); m=q<best; best[m]=q[m]; par[m]=i+t[m]
    return par,best

def cloth_weights(P, cols, base_bone, names, W, mask, root_len=.35, root_pin=None):
    """cols: list of (row_count,3) arrays = rest positions of the chain bones (root..tip end point included as last row).
    names[c][r]. Smooth bilinear weights: across columns by horizontal position, down the chain by segment parameter.
    root_pin: per-vertex 0..1 extra attachment to base_bone."""
    n=len(P); C=len(cols); rows=len(names[0]); par=np.zeros((n,C)); dis=np.zeros((n,C))
    for c in range(C): par[:,c],dis[:,c]=chain_param(P,cols[c])
    # column blend: two nearest columns, inverse distance
    o=np.argsort(dis,1)[:,:2]; d2=np.take_along_axis(dis,o,1); wc=1/np.maximum(d2,1e-4)**2
    if C==1: wc=np.ones((n,1)); o=np.zeros((n,1),int)
    wc/=wc.sum(1,keepdims=True); idx=np.where(mask)[0]; W.W[idx]=0; bi=W.ix[base_bone]
    pin=np.zeros(n) if root_pin is None else root_pin
    for k in range(o.shape[1]):
        p=np.take_along_axis(par,o[:,k:k+1],1)[:,0]-.5                 # bone r is centred on segment r
        r0=np.floor(p).astype(int); f=smooth(p-r0); 
        for rr,ww in ((r0,1-f),(r0+1,f)):
            v=(wc[:,k]*ww*(1-pin))[idx]; r=rr[idx]; col=np.where(r<0,bi,np.array([[W.ix[x] for x in nn] for nn in names])[o[idx,k],np.clip(r,0,rows-1)]); np.add.at(W.W,(idx,col),v)
    W.W[idx,bi]+=pin[idx]
    return W

# ---------- hurtboxes ----------
def capsule_from_verts(skel, bone, P, a, b, q=.92):
    """a,b global points -> bone-local capsule, radius = q-quantile distance of the vertices P to the segment"""
    _,d=chain_param(P,[a,b]); r=float(np.quantile(d,q)); return caps(skel,bone,a,b,r)
def caps(skel, bone, a, b, r):
    G,Q=skel.fk(); i=skel.ix[bone]; iq=R.from_quat(Q[i]).inv(); f=lambda p:[round(float(x),4) for x in iq.apply(np.asarray(p,float)-G[i])]
    return dict(bone=bone,a=f(a),b=f(b),r=round(float(r),4))

def save_json(path, d):
    with open(path,'w') as f: json.dump(d,f,indent=1)

# ---------- debugging ----------
def debug_glb(path, m, lab):
    """static GLB coloured by an integer label per split vertex or per face"""
    lab=np.asarray(lab).astype(int); rg=np.random.default_rng(4); pal=rg.random((64,3))*.8+.15; pal[0]=(.8,.8,.8); fl=lab if len(lab)==len(m.F) else lab[m.F[:,0]]
    f=m.F.reshape(-1); uv=np.stack([(np.repeat(fl,3)%64+.5)/64,np.full(len(f),.5)],1); img=np.repeat(pal[None],8,0); sk=Skeleton(['root'],[-1],[[0,0,0]],[[0,0,0,1]])
    save_character(path,sk,[dict(P=m.P[f],N=m.N[f],UV=uv,I=np.arange(len(f)),J=np.zeros((len(f),4),int),W=np.tile([1.,0,0,0],(len(f),1)),material=0,name='dbg')],images=[enc(img,fmt='PNG')],materials=[dict(name='d',doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=1))])

# ---------- texture space ----------
@nb.njit(cache=True)
def _uvr(uv,size):
    fi=np.full((size,size),-1,np.int64); bc=np.zeros((size,size,3),np.float32)
    for k in range(len(uv)):
        t=uv[k]; x0=max(int(np.floor(t[:,0].min()))-1,0); x1=min(int(np.ceil(t[:,0].max()))+2,size); y0=max(int(np.floor(t[:,1].min()))-1,0); y1=min(int(np.ceil(t[:,1].max()))+2,size)
        d=(t[1,1]-t[2,1])*(t[0,0]-t[2,0])+(t[2,0]-t[1,0])*(t[0,1]-t[2,1])
        if abs(d)<1e-9: continue
        tol=.6/np.sqrt(abs(d))+1e-6
        for y in range(y0,y1):
            for x in range(x0,x1):
                a=((t[1,1]-t[2,1])*(x-t[2,0])+(t[2,0]-t[1,0])*(y-t[2,1]))/d; b=((t[2,1]-t[0,1])*(x-t[2,0])+(t[0,0]-t[2,0])*(y-t[2,1]))/d; c=1-a-b
                if a>-tol and b>-tol and c>-tol and ((a>=0 and b>=0 and c>=0) or fi[y,x]<0): fi[y,x]=k; bc[y,x,0]=a; bc[y,x,1]=b; bc[y,x,2]=c
    return fi,bc
@nb.njit(cache=True)
def _zbuf(U,V,D,ids,u0,v0,cell,H,W):
    Z=np.full((H,W),-1e9); I=np.full((H,W),-1,np.int64)
    for k in ids:
        a=(U[k]-u0)/cell; b=(V[k]-v0)/cell; d=(b[1]-b[2])*(a[0]-a[2])+(a[2]-a[1])*(b[0]-b[2])
        if abs(d)<1e-9: continue
        for y in range(int(np.ceil(b.min())),int(b.max())+1):
            for x in range(int(np.ceil(a.min())),int(a.max())+1):
                w0=((b[1]-b[2])*(x-a[2])+(a[2]-a[1])*(y-b[2]))/d; w1=((b[2]-b[0])*(x-a[2])+(a[0]-a[2])*(y-b[2]))/d; w2=1-w0-w1
                if w0>=-1e-6 and w1>=-1e-6 and w2>=-1e-6:
                    z=w0*D[k,0]+w1*D[k,1]+w2*D[k,2]
                    if z>Z[y,x]: Z[y,x]=z; I[y,x]=k
    return Z,I
def uv_raster(m, size):
    """-> (face index per texel (-1 outside), barycentrics) of the UV layout"""
    return _uvr((m.UV[m.F]*size-.5).astype(np.float64),size)
def uv_bake(m, attr, size, ras=None):
    """per-vertex attribute -> texture (nearest-filled outside the islands)"""
    from scipy.ndimage import distance_transform_edt
    fi,bc=ras if ras is not None else uv_raster(m,size); attr=np.asarray(attr,np.float32); one=attr.ndim==1; attr=attr[:,None] if one else attr
    o=np.zeros((size,size,attr.shape[1]),np.float32); q=fi>=0; o[q]=(attr[m.F[fi[q]]]*bc[q][...,None]).sum(1); ix=distance_transform_edt(~q,return_distances=False,return_indices=True); o=o[ix[0],ix[1]]; return o[...,0] if one else o
def up(img, size): 
    if img.shape[0]==size: return img
    if img.ndim==2: return np.asarray(Image.fromarray(img.astype(np.float32)).resize((size,size),Image.BICUBIC))
    return np.dstack([up(img[...,i],size) for i in range(img.shape[2])])
@nb.njit(cache=True,parallel=False)
def _n3(P,T,oct_,seed):
    n=len(P); o=np.zeros(n,np.float32)
    for q in range(n):
        x,y,z=P[q,0],P[q,1],P[q,2]; amp=1.; tot=0.; s=0.
        for _ in range(oct_):
            i,j,k=int(np.floor(x)),int(np.floor(y)),int(np.floor(z)); a=x-i; b=y-j; c=z-k; a=a*a*(3-2*a); b=b*b*(3-2*b); c=c*c*(3-2*c); v=0.
            for di in range(2):
                for dj in range(2):
                    for dk in range(2): v+=T[((i+di)*73+(j+dj)*157+(k+dk)*311+seed*17)&4095]*(a if di else 1-a)*(b if dj else 1-b)*(c if dk else 1-c)
            s+=amp*v; tot+=amp; amp*=.5; x=x*2.03+7.1; y=y*2.03+7.1; z=z*2.03+7.1
        o[q]=s/tot
    return o
def noise3(P, scale, oct=4, seed=0):
    """fractal value noise at 3-D points (any leading shape), 0..1 - seamless over UV islands"""
    P=np.asarray(P,np.float64)*scale; return _n3(P.reshape(-1,3),np.random.default_rng(seed).random(4096),oct,seed).reshape(P.shape[:-1])
def mix(a,b,t): t=np.asarray(t); t=t[...,None] if t.ndim<np.ndim(a) else t; return a*(1-t)+b*t

# ---------- small parts ----------
def ball(c, r, seg=10, sq=(1,1,1)):
    """UV sphere"""
    U=np.linspace(0,1,seg+1); V=np.linspace(0,1,seg//2+2); P=[];uv=[]
    for v in V:
        for u in U: P.append((np.sin(np.pi*v)*np.cos(2*np.pi*u),np.cos(np.pi*v),-np.sin(np.pi*v)*np.sin(2*np.pi*u))); uv.append((u*2,v))
    P=np.array(P); F=[]; w=seg+1
    for i in range(len(V)-1):
        for j in range(seg): a=i*w+j; F+= [(a,a+w,a+1),(a+1,a+w,a+w+1)]
    m=Mesh(P*np.array(sq)*r+np.asarray(c),unit(P/np.array(sq)),np.array(uv),F); f=m.P[m.F]; ok=np.linalg.norm(np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]),axis=1)>1e-12; return m.faces(ok)
def tube(path, rad, seg=10, uvs=(1.,1.), closed=False, up0=(0,0,1), prof=None):
    """tube along a polyline; rad scalar or per-point (or per-point (a,b) ellipse)"""
    path=np.asarray(path,float); n=len(path); rad=np.broadcast_to(np.asarray(rad,float).reshape(-1,1) if np.ndim(rad)==1 else np.asarray(rad,float),(n,2) if np.ndim(rad) else (n,2)); T=np.gradient(path,axis=0) if not closed else (np.roll(path,-1,0)-np.roll(path,1,0)); T=unit(T); u=np.asarray(up0,float); P=[];N=[];U=[]; L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    for i in range(n):
        u=unit(u-T[i]*(u@T[i])); v=np.cross(T[i],u)
        for j in range(seg+1):
            a=2*np.pi*j/seg; k=1 if prof is None else prof(a,L[i]); d=u*np.cos(a)*rad[i,0]*k+v*np.sin(a)*rad[i,1]*k; P.append(path[i]+d); N.append(unit(d)); U.append((j/seg*uvs[0],L[i]*uvs[1]))
    F=[]; w=seg+1
    for i in range(n-1+(1 if closed else 0)):
        for j in range(seg): a=i*w+j; b=((i+1)%n)*w+j; F+= [(a,a+1,b),(a+1,b+1,b)]
    return Mesh(np.array(P),np.array(N),np.array(U),F)
def crease_flood(m, seed_faces, deg, stop=None):
    """faces reachable from seed_faces across edges whose dihedral angle is < deg (and not in `stop`)"""
    w,_=m.weld(); f=w[m.F]; p=m.P[m.F]; n=unit(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])); E={}; a=[];b=[]
    for k,t in enumerate(f):
        for i in range(3): E.setdefault(tuple(sorted((t[i],t[(i+1)%3]))),[]).append(k)
    c=np.cos(np.radians(deg))
    for v in E.values():
        for i in range(len(v)-1):
            if n[v[i]]@n[v[i+1]]>c and (stop is None or not(stop[v[i]] or stop[v[i+1]])): a.append(v[i]); b.append(v[i+1])
    _,l=connected_components(coo_matrix((np.ones(len(a)),(a,b)),(len(f),len(f))),directed=False); return np.isin(l,np.unique(l[seed_faces]))

def shell_faces(m, u, v, depth, seed, cell=.006, jump=.012, wrap=None, vmin=-9, vmax=9):
    """Outer cloth layer of a fused mesh. The surface is projected to (u,v) with a depth buffer that keeps the largest `depth`
    (per-vertex arrays); cells connected to the `seed` (u,v) without a depth jump form the layer. Returns a face mask."""
    U=u[m.F]; V=v[m.F]; D=depth[m.F]; ok=(V.max(1)>vmin)&(V.min(1)<vmax)
    if wrap: ok&=np.ptp(U,1)<wrap/2
    u0,v0=u.min(),v.min(); W=int((u.max()-u0)/cell)+2; H=int((v.max()-v0)/cell)+2; Z,I=_zbuf(U.astype(np.float64),V.astype(np.float64),D.astype(np.float64),np.where(ok)[0],float(u0),float(v0),float(cell),H,W)
    n=W*H; ix=np.arange(n).reshape(H,W); A=[];B=[]
    for a,b,za,zb in ((ix[:,:-1],ix[:,1:],Z[:,:-1],Z[:,1:]),(ix[:-1],ix[1:],Z[:-1],Z[1:])): q=(np.abs(za-zb)<jump)&(za>-1e8)&(zb>-1e8); A.append(a[q]); B.append(b[q])
    if wrap: q=(np.abs(Z[:,0]-Z[:,-2])<jump)&(Z[:,0]>-1e8); A.append(ix[q,0]); B.append(ix[q,-2])
    _,l=connected_components(coo_matrix((np.ones(sum(map(len,A))),(np.concatenate(A),np.concatenate(B))),(n,n)),directed=False); l=l.reshape(H,W)
    sel=l==l[int((seed[1]-v0)/cell),int((seed[0]-u0)/cell)]; f=np.zeros(len(m.F),bool); f[np.unique(I[sel&(I>=0)])]=True
    # small triangles that fell between samples: adopt them when all neighbours are selected
    w,_=m.weld(); fw=w[m.F]; vs=np.zeros(w.max()+1,bool); vs[fw[f].reshape(-1)]=True; hidden=np.zeros(len(m.F),bool); hidden[np.unique(I[~sel&(I>=0)])]=True
    return f|(vs[fw].all(1)&~hidden&ok)

def shell_sphere(m, c, seeds, cell=.0045, jump=.007, R0=.25, el=(-1.2,1.3)):
    """shell_faces in spherical projection around the point c (cowls, mantles); seeds = 3-D points on the layer (one near the front,
    one near a side). Two passes with opposite azimuth seams, so no seam is left."""
    d=m.P-np.asarray(c,float); r=np.linalg.norm(d,axis=1); e=np.arcsin(np.clip(d[:,1]/np.maximum(r,1e-9),-1,1))*R0; out=np.zeros(len(m.F),bool)
    for o in (0,np.pi):
        f=lambda x,z: ((np.arctan2(x,z)+o+np.pi)%(2*np.pi)-np.pi)*R0
        u=f(d[:,0],d[:,2]); ok=np.where(np.ptp(u[m.F],1)<np.pi*R0)[0]; t=Mesh(m.P,m.N,m.UV,m.F[ok])
        for s in seeds:
            s=np.asarray(s,float)-c; a=f(s[0],s[2])
            if abs(a)>2.6*R0: continue                      # too close to this pass's seam
            q=shell_faces(t,u,e,r,(a,np.arcsin(s[1]/np.linalg.norm(s))*R0),cell,jump,None,el[0]*R0,el[1]*R0); out[ok[q]]=True
    return out
def below(P, poly): return P[:,1]<np.interp(P[:,0],[a for a,_ in poly],[b for _,b in poly])
def near(m, p): return m.P[np.argmin(np.linalg.norm(m.P-np.asarray(p,float),axis=1))]

def lift(c, P, it=4, margin=.008, reach=.045, tang=.02, cap=.02):
    """push the cloth layer c outwards wherever points P (the body) come through it"""
    tr=cKDTree(P)
    for _ in range(it):
        c.recompute_normals(); w,n=c.weld(); Q=c.wP(); N=np.zeros((n,3)); N[w]=c.N; need=np.zeros(n)
        for i,l in enumerate(tr.query_ball_point(Q,reach)):
            if l: d=P[l]-Q[i]; h=d@N[i]; t2=np.linalg.norm(d-h[:,None]*N[i],axis=1); k=(t2<tang)&(h>-margin); need[i]=(h[k].max()+margin) if k.any() else 0
        nb=need.copy(); e=c.edges(); np.maximum.at(nb,e[:,0],need[e[:,1]]*.8); np.maximum.at(nb,e[:,1],need[e[:,0]]*.8); f=c.smooth_field(nb[w],3,.5); c.P=c.P+c.N*np.minimum(np.maximum(f,0),cap)[:,None]; c._w=None
    return c.recompute_normals()

def lift_radial(c, P, centre, margin=.012, ang=.09, sm=6, squash=(1,1,1)):
    """star-shaped cloth over a body: raise every vertex to at least the body's radius (seen from `centre`) + margin, smoothly"""
    q=np.asarray(squash,float); a=(P-centre)*q; b=(c.P-centre)*q; ra=np.linalg.norm(a,axis=1); rb=np.linalg.norm(b,axis=1); tr=cKDTree(a/ra[:,None]); w,n=c.weld(); need=np.zeros(len(b))
    for i,l in enumerate(tr.query_ball_point(b/rb[:,None],ang)):
        if l: need[i]=max(0,ra[l].max()+margin-rb[i])
    nw=np.zeros(n); np.maximum.at(nw,w,need); f=c.smooth_field(nw[w],sm,.6); f=np.maximum(f,need*.85); f=c.smooth_field(f,2,.5); c.P=c.P+unit(c.P-centre)*f[:,None]; c._w=None; return c.recompute_normals()

# ---------- shared by vigil / cantor / oldren ----------
def curvature(m, it=1):
    """signed mean curvature per split vertex (+ = convex edge), roughly 0..1 on hard edges"""
    w,n=m.weld(); Q=m.wP(); e=m.edges(); A=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); dg=np.maximum(np.asarray(A.sum(1)).ravel(),1); N=np.zeros((n,3)); np.add.at(N,w,m.N); N=unit(N)
    L=(A@Q)/dg[:,None]-Q; le=np.zeros(n); np.add.at(le,e[:,0],np.linalg.norm(Q[e[:,0]]-Q[e[:,1]],axis=1)); np.add.at(le,e[:,1],np.linalg.norm(Q[e[:,0]]-Q[e[:,1]],axis=1)); return m.smooth_field((-(L*N).sum(1)/np.maximum(le/dg,1e-6))[w],it,.5)
def mail_tile(sz=512, k=9, seed=0):
    """seamless riveted-mail tile -> (albedo, orm, normal)"""
    y,x=np.mgrid[0:sz,0:sz]/sz*k; h=np.zeros((sz,sz)); 
    for oy in range(-1,k+2):
        for ox in range(-1,k+2):
            cx=ox+(.5 if oy%2 else 0); cy=oy*1.0; dx=(x-cx+k/2)%k-k/2; dy=(y-cy+k/2)%k-k/2; r=np.hypot(dx,dy*1.0); t=np.clip(1-((r-.50)/.155)**2,0,None)**.5; h=np.maximum(h,t*(.75+.25*np.sign(dy)*(1 if oy%2 else -1)*np.clip(np.abs(dy)*2,0,1)))
    gy,gx=np.gradient(h,1/ sz*k); n=np.dstack([-gx*.55,gy*.55,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); f=noise2(sz,sz,5,4,seed); a=(.02+.17*h)*(.6+.7*f); d=np.dstack([a*1.06,a*.98,a*.90]); return d.astype(np.float32),np.dstack([.35+.65*h,.55+.2*f,.85*np.clip(h*2,0,1)]).astype(np.float32),(n*.5+.5).astype(np.float32)
def cloth_tile(sz=512, col=(.10,.08,.07), seed=0, wear=.5):
    f=noise2(sz,sz,5,5,seed); y,x=np.mgrid[0:sz,0:sz]/sz; w=(np.sin(x*2*np.pi*90)*np.sin(y*2*np.pi*90)*.5+.5); a=(np.array(col)*(.55+.8*f[...,None])*(.75+.4*w[...,None])); return a.astype(np.float32),np.dstack([.7+.3*w,np.full((sz,sz),.94),np.zeros((sz,sz))]).astype(np.float32)
def warrior_panel(front=True):
    """torn hanging cloth panel of the skeleton-warrior: normalised so its top centre is the origin, 1 unit long; +Z = outside"""
    sw=load_mint('skeleton-warrior'); col=face_color(sw,sw.img['d']); L=lum(col); sat=(col.max(1)-col.min(1))/np.maximum(col.max(1),.01); pc=sw.P[sw.F].mean(1); lc=sw.faces((L<.32)&(sat>.33)&(np.abs(pc[:,0]+.02)<.17)&(pc[:,1]<.17)); c_,l_=lc.comps()
    for k in range(c_):
        p=lc.faces(l_[lc.F[:,0]]==k)
        if len(p.P)<200 or (p.P[:,2].mean()>-.03)!=front: continue
        top=.095 if front else .138; ln=top+.521; zr=np.interp(p.P[:,1],[-.5,-.2,0,.1] if front else [-.5,-.2,0,.138],[.062,.055,.035,.018] if front else [-.17,-.16,-.15,-.135]); p.P=np.stack([(p.P[:,0]+.014),p.P[:,1]-top,p.P[:,2]-zr],1)/ln
        if not front: p.P[:,[0,2]]*=-1; p.N[:,[0,2]]*=-1
        p._w=None; return p,sw
def knight_cape():
    """outer layer of the black-armored-knight's tattered cape (source units), open towards the body"""
    bk=load_mint('black-armored-knight'); t=bk.clip(bk.P[:,1]+.835); q=shell_faces(t,t.P[:,0],t.P[:,1],-t.P[:,2],None or (0.,.1),cell=.0045,jump=.011,vmin=-.83,vmax=.70); c=t.faces(q); c=c.clip(np.interp(c.P[:,1],[.42,.485,.555,.60,.68,.75],[.9,.222,.132,.124,.142,.142])-np.abs(c.P[:,0])); n_,l=c.comps(); return c.faces(l[c.F[:,0]]==np.argmax(np.bincount(l))),bk
def drape(c, body, margin=.012, rad=.045, ylo=0., keep=.55, sm=6):
    """push a back cape (in z) behind the body points; the push made higher up is kept further down so the cloth hangs from the bulge"""
    tr=cKDTree(body[:,:2]); need=np.zeros(len(c.P))
    for i,l in enumerate(tr.query_ball_point(c.P[:,:2],rad)):
        if l and c.P[i,1]>ylo: need[i]=max(0,c.P[i,2]-(body[l,2].min()-margin))
    f=c.smooth_field(need,sm,.6); f=np.maximum(f,need*.9); xs=np.linspace(c.P[:,0].min(),c.P[:,0].max(),25); o=np.argsort(-c.P[:,1]); run=np.zeros(25); out=np.zeros(len(f))
    for i in o:
        k=np.abs(xs-c.P[i,0])<.09; out[i]=max(f[i],keep*run[k].max() if k.any() else 0); j=np.argmin(np.abs(xs-c.P[i,0])); run[j]=max(run[j],f[i])
    out=np.maximum(c.smooth_field(out,sm,.6),need); c.P[:,2]-=c.smooth_field(out,2,.5); c._w=None; return c.recompute_normals()
def add_chains(sk, prefix, cols, parent):
    """cols: list of (rows+1,3) global polylines (root -> tip). Adds bones prefix_c_r (bone +Y runs down the cloth); returns the names"""
    out=[]
    for c,p in enumerate(cols):
        par=parent; nn=[]
        for r in range(len(p)-1): g=minrot([0,1,0],np.asarray(p[r+1])-np.asarray(p[r])); b=f'{prefix}_{c}_{r}'; sk.add_bone(b,par,np.asarray(p[r],float),g.as_quat()); par=b; nn.append(b)
        out.append(nn)
    return out
def mkprim(me, W, names, mat, name):
    w=Weights(0,names); w.W=W if isinstance(W,np.ndarray) else W.W; j,k=w.finish(); return dict(P=me.P,N=unit(me.N),UV=me.UV,I=me.F,J=j,W=k,material=mat,name=name)
def write_meta(path, name, H, sk, hb, chains, eyes=None, notes='', **kw):
    P,Q=sk.fk(); ph=float(P[sk.ix['pelvis']][1]) if 'pelvis' in sk.ix else 0.; d=dict(name=name,height=H,pelvis_h=round(ph,4),motion_scale=round(ph/.917,4),hurtboxes=hb,chains=chains)
    if eyes: i=sk.ix['Head' if 'Head' in sk.ix else 'head']; iq=R.from_quat(Q[i]).inv(); d['eye_bone_offsets']=dict(bone=sk.names[i],l=[round(float(v),4) for v in iq.apply(np.asarray(eyes[0])-P[i])],r=[round(float(v),4) for v in iq.apply(np.asarray(eyes[1])-P[i])])
    d.update(kw); d['notes']=notes; save_json(path,d); return ph
def hole_caps(m, depth=.04, uvs=9.):
    """separate mesh closing every open boundary loop of m with a recessed, planar-mapped cone (so a cut limb looks hollow / filled with mail). tags['src'] = vertex of m it hangs on"""
    q=m.copy(); q.tags={'src':np.arange(len(m.P)).astype(float)}; n=len(q.P); f0=len(q.F); w,_=q.weld(); f=w[q.F]; E={}
    for t,g in zip(q.F,f):
        for i in range(3): E.setdefault((g[i],g[(i+1)%3]),(t[i],t[(i+1)%3]))
    seg=[v for (a,b),v in E.items() if (b,a) not in E and a!=b]
    if not seg: return None
    q._cap(np.array(seg)); q._w=None; c=q.faces(np.arange(len(q.F))>=f0); F=c.F; ctr=np.unique(F[:,2])           # fan centres
    for k in ctr:
        ring=np.unique(F[F[:,2]==k][:,:2]); r=np.linalg.norm(c.P[ring]-c.P[k],axis=1).mean(); c.P[k]-=c.N[k]*min(depth,r*.9); i=ring[np.argmin(np.linalg.norm(c.P[ring]-c.P[k],axis=1))]; c.tags['src'][k]=c.tags['src'][i]; a=unit(np.cross(c.N[k],[0,0,1.] if abs(c.N[k][2])<.8 else [1.,0,0])); b=np.cross(c.N[k],a); al=np.r_[ring,k]; c.UV[al]=np.stack([c.P[al]@a,c.P[al]@b],1)*uvs
    c._w=None; return c
