"""rig_player.py - builds game/char/player.glb + player.json (the Oathbound).
Source: mint.gg "armored-skeleton-knight" (CC0). Everything is pure numpy + a small offscreen GL texture bake; no Blender needed.
  python pipeline/rig_player.py            full build
  python pipeline/rig_player.py --json     only rewrite player.json
  python pipeline/rig_player.py --geo      geometry/skeleton/weights only (textures of the last bake are reused)
Method: the fused statue is cut along its own modelled creases (cheapest path over concave edges) into rigid armour parts, every cut is
capped, the arm hidden by the shield is the mirrored right arm, the hands are articulated gauntlets built from the CC0 UAL2 mannequin
hand, the cape is re-draped as a clean sheet with folds, and all surfaces are re-charted (xatlas) and re-baked from the source colours + CC0 tiles."""
import functools, os,sys,heapq,json,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gltf_kit import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, maximum_flow, breadth_first_order
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT=ROOT+'/game/char'; WORK=SCRATCH+'/out/rig-player'; SRC=SCRATCH+'/dl/mint/armored-skeleton-knight.glb'
STEEL,MAIL,CLOTH,LEATHER,SRCK=1,2,3,4,0

# ---------------------------------------------------------------- mesh surgery
class M:
    """triangle mesh with split vertices (P,N,U) + welded ids w; T triangles; L per-triangle label"""
    def __init__(s,P,N,U,I,w): s.P=P;s.N=N;s.U=U;s.T=I;s.w=w;s.L=np.zeros(len(I),int);s.cutE=set();s.bar=set()
    def cen(s): return s.P[s.T].mean(1)
    def split(s,f,mask=None):
        """split triangles (where mask(centroid)) along f(P)=0. Returns f evaluated at triangle centroids afterwards"""
        T=s.T; v=f(s.P); v=np.where(np.abs(v)<1e-6,1e-6,v); m=np.ones(len(T),bool) if mask is None else mask(s.cen())
        WT=s.w[T]; sg=v[T]<0; cut={}
        for t in np.where(m&(sg.any(1)!=sg.all(1)))[0]:
            for i in range(3):
                j=(i+1)%3
                if sg[t,i]!=sg[t,j]: a,b=T[t,i],T[t,j]; cut[tuple(sorted((s.w[a],s.w[b])))]=None
        if not cut: return
        P,N,U,w=[list(x) for x in (s.P,s.N,s.U,s.w)]; nw=max(s.w)+1; sp={}
        wid={k:nw+i for i,k in enumerate(cut)}
        def mid(a,b):
            k=(a,b) if a<b else (b,a)
            if k in sp: return sp[k]
            a,b=k; va,vb=v[a],v[b]; t=va/(va-vb) if (va<0)!=(vb<0) else .5
            P.append(s.P[a]+(s.P[b]-s.P[a])*t); n=s.N[a]+(s.N[b]-s.N[a])*t; N.append(n/max(np.linalg.norm(n),1e-9)); U.append(s.U[a]+(s.U[b]-s.U[a])*t)
            w.append(wid[tuple(sorted((s.w[a],s.w[b])))]); sp[k]=len(P)-1; return sp[k]
        nT=[];nL=[]
        for S_ in (s.cutE,s.bar):                 # edges that are already cuts and get split again stay cuts
            for e in [e for e in S_ if e in cut]: S_.discard(e); S_.update((tuple(sorted((e[0],wid[e]))),tuple(sorted((wid[e],e[1])))))
        isc=lambda a,b: tuple(sorted((s.w[a],s.w[b]))) in cut
        # quick reject
        cv=np.zeros(max(s.w)+1,bool); cv[list({x for k in cut for x in k})]=True; cand=cv[WT].sum(1)>=2
        for t in range(len(T)):
            a,b,c=T[t]
            if not cand[t]: nT.append((a,b,c)); nL.append(s.L[t]); continue
            e=[isc(a,b),isc(b,c),isc(c,a)]; k=sum(e)
            if k==0: out=[(a,b,c)]
            else:
                for _ in range(3):
                    if (k==1 and e[0]) or (k==2 and e[0] and e[2]) or k==3: break
                    a,b,c=b,c,a; e=[e[1],e[2],e[0]]
                if k==1: d=mid(a,b); out=[(a,d,c),(d,b,c)]
                elif k==2:
                    d=mid(a,b); g=mid(c,a); s.cutE.add(tuple(sorted((w[d],w[g])))); out=[(a,d,g)]
                    if np.linalg.norm(P[d]-P[c])<np.linalg.norm(P[b]-P[g]): out+=[(d,b,c),(d,c,g)]
                    else: out+=[(d,b,g),(b,c,g)]
                else: d=mid(a,b); h=mid(b,c); g=mid(c,a); out=[(a,d,g),(d,b,h),(g,h,c),(d,h,g)]
                if k==1: s.cutE.add(tuple(sorted((w[d],w[c]))))
            nT+=out; nL+=[s.L[t]]*len(out)
        s.P,s.N,s.U,s.w=np.array(P),np.array(N),np.array(U),np.array(w); s.T=np.array(nT); s.L=np.array(nL)
    # ---- edges
    def edges(s):
        """welded edge -> list of triangles"""
        E={}
        for t,(a,b,c) in enumerate(s.w[s.T]):
            for x,y in ((a,b),(b,c),(c,a)): E.setdefault((x,y) if x<y else (y,x),[]).append(t)
        return E
    def wp(s):
        q=np.zeros((s.w.max()+1,3)); q[s.w]=s.P; return q
    def build(s):
        s.E=s.edges(); s.WP=s.wp(); X=s.P[s.T]; n=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); s.FN=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        s.G={}
        for (a,b),ts in s.E.items():
            l=np.linalg.norm(s.WP[a]-s.WP[b]); c=1.
            if len(ts)==2:
                t0,t1=ts; o=[x for x in s.w[s.T[t1]] if x not in(a,b)]
                if o:
                    ang=np.degrees(np.arccos(np.clip(s.FN[t0]@s.FN[t1],-1,1))); conc=(s.WP[o[0]]-s.WP[a])@s.FN[t0]>0
                    c=.04+np.exp(-(ang if conc else ang*.15)/18)
            if (a,b) in s.cutE: c=min(c,.03)
            s.G.setdefault(a,[]).append((b,l*c)); s.G.setdefault(b,[]).append((a,l*c))
        s.conc={}
        for a,ns in s.G.items(): s.conc[a]=min(c/max(np.linalg.norm(s.WP[a]-s.WP[b]),1e-6) for b,c in ns)
    def snap(s,p,r=.025):
        d=np.linalg.norm(s.WP-np.asarray(p),axis=1); c=[i for i in np.where(d<r)[0] if i in s.conc]
        if not c: return min(s.conc,key=lambda i:d[i])
        return min(c,key=lambda i:d[i]+s.conc[i]*.02)
    def path(s,a,b,avoid=()):
        D={a:0};pr={};h=[(0,a)]
        while h:
            d,x=heapq.heappop(h)
            if x==b: break
            if d>D[x]: continue
            for y,c in s.G[x]:
                if y in avoid: c=c+.5
                nd=d+c
                if nd<D.get(y,1e9): D[y]=nd;pr[y]=x;heapq.heappush(h,(nd,y))
        q=[b]
        while q[-1]!=a: q.append(pr[q[-1]])
        return q[::-1]
    def loop(s,pts,r=.025,snap=True):
        v=[s.snap(p,r) for p in pts]; L=[]
        for i in range(len(v)): L+=s.path(v[i],v[(i+1)%len(v)],set(L[1:]))[:-1]
        return L
    def flood(s,seed,barriers):
        """triangles reachable from triangle nearest to seed without crossing barrier edges (set of welded edges)"""
        n=len(s.T); r=[];c=[]
        for k,ts in s.E.items():
            if k in barriers: continue
            for i in range(1,len(ts)): r.append(ts[0]);c.append(ts[i])
        _,lab=connected_components(coo_matrix((np.ones(len(r)),(r,c)),shape=(n,n)),directed=False); s.comp=lab
        out=[]
        for p in np.atleast_2d(seed): out.append(lab[np.argmin(np.linalg.norm(s.cen()-p,axis=1))])
        return lab,out
    def mincut(s,src,snk,barriers=()):
        """cheapest separation of triangle set src from snk (dual graph, crease-aware edge cost) -> set of cut welded edges"""
        n=len(s.T); r=[];c=[];k=[]; cost={}
        for a,ns in s.G.items():
            for b,w in ns: cost[(a,b) if a<b else (b,a)]=w
        for e,ts in s.E.items():
            if len(ts)==2 and e not in barriers: q=int(cost[e]*1e5)+1; r+=[ts[0],ts[1]]; c+=[ts[1],ts[0]]; k+=[q,q]
        big=10**8; a=np.where(src)[0]; b=np.where(snk)[0]; r+=[n]*len(a)+list(b); c+=list(a)+[n+1]*len(b); k+=[big]*(len(a)+len(b))
        G=coo_matrix((k,(r,c)),shape=(n+2,n+2),dtype=np.int32).tocsr(); F=maximum_flow(G,n,n+1).flow; res=G-F; res.data[res.data<0]=0; res.eliminate_zeros()
        vis=np.zeros(n+2,bool); vis[breadth_first_order(res,n,return_predecessors=False)]=True
        return {e for e,ts in s.E.items() if len(ts)==2 and vis[ts[0]]!=vis[ts[1]]}
def loopedges(L): return {tuple(sorted((L[i],L[(i+1)%len(L)]))) for i in range(len(L))}

def load_src():
    g=Glb(SRC); a=g.j['meshes'][0]['primitives'][0]; at=a['attributes']
    P,N,U=[g.acc(at[k]).astype(float) for k in ('POSITION','NORMAL','TEXCOORD_0')]; I=g.acc(a['indices']).reshape(-1,3).astype(int)
    _,inv=np.unique(np.round(P,5),axis=0,return_inverse=True); return M(P,N,U,I,inv.ravel())

# ---------------------------------------------------------------- 1. cut the statue into armour parts (source space)
X2=.155                                          # mirror: x' = X2 - x (shoulder level)
WAX=np.array([-.08,-.21,.12]); WAX/=np.linalg.norm(WAX); WC=np.array([-.335,.022,.035])-WAX*.020
def poly_sd(poly):
    """signed distance (<0 inside) to a polygon in the (z,y) plane"""
    A=np.array(poly,float); B=np.roll(A,-1,0)
    def f(p):
        q=p[:,[2,1]][:,None]; e=B-A; w=q-A; t=np.clip((w*e).sum(-1)/(e*e).sum(-1),0,1); d=np.linalg.norm(w-e*t[...,None],axis=-1).min(1)
        c1=(A[:,1]<=q[...,1])&(B[:,1]>q[...,1]); c2=(A[:,1]>q[...,1])&(B[:,1]<=q[...,1]); cr=e[:,0]*w[...,1]-e[:,1]*w[...,0]
        return np.where(((c1&(cr>0)).sum(1)-(c2&(cr<0)).sum(1))!=0,-d,d)
    return f
KNEE=poly_sd([(.3,-.262),(.1,-.274),(-.02,-.293),(-.047,-.300),(-.052,-.36),(-.058,-.413),(-.03,-.44),(0,-.470),(.036,-.523),(.3,-.62)])
WAY=dict(
 paul=[(-.1,.64,.0),(-.075,.6,.04),(-.09,.55,.08),(-.105,.49,.06),(-.17,.5,.02),(-.24,.5,.0),(-.28,.495,-.09),(-.24,.49,-.17),(-.18,.485,-.195),(-.165,.485,-.215),(-.145,.483,-.228),(-.10,.55,-.22),(-.07,.6,-.21),(-.1,.645,-.17),(-.125,.67,-.08)],
 pit=[(-.13,.495,.05),(-.135,.45,.0),(-.14,.38,-.03),(-.14,.365,-.09),(-.145,.4,-.16),(-.15,.45,-.19),(-.16,.485,-.205)],
 elbow=[(-.305,.27,-.04),(-.27,.265,0.0),(-.225,.215,-.02),(-.215,.19,-.07),(-.24,.2,-.12),(-.30,.24,-.1)],
 cuff=[(-.34,.10,.05),(-.30,.09,.02),(-.29,.08,-.02),(-.32,.085,-.04),(-.35,.1,.0)],
 ank=[(-.15,-.80,.01),(-.09,-.83,-.03),(-.09,-.86,-.1),(-.14,-.86,-.15),(-.2,-.855,-.1),(-.21,-.83,-.03)],
 helm=[(.075,.645,.035),(-.0,.645,.03),(-.03,.67,-.05),(.0,.69,-.13),(.075,.70,-.15),(.15,.69,-.13),(.18,.67,-.05),(.15,.645,.03)])
def cut_parts():
    m=load_src()
    def cut(f,mask): o=set(m.cutE); m.split(f,mask); m.bar|=m.cutE-o
    cut(lambda p:p[:,1]-.44, lambda c:(c[:,2]<-.2125)&(abs(c[:,1]-.44)<.06))                                   # cape sheet
    cut(lambda p:(p-WC)@WAX, lambda c:(np.linalg.norm(c-WC,axis=1)<.45)&(c[:,0]<-.24)&(c[:,2]>-.21))          # right wrist (hand, sword, hilt go)
    cut(lambda p:p[:,2]+.05, lambda c:(c[:,0]<-.24)&(c[:,1]<.03)&(c[:,1]>-.2)&(abs(c[:,2]+.05)<.06))            # hilt behind the wrist
    for sx in (-1,1): m.split(lambda p:((p[:,0] if sx<0 else X2-p[:,0])+.066-.69*(p[:,1]-.6)), lambda c:((c[:,0]<0) if sx<0 else (c[:,0]>.155))&(c[:,1]>.455)&(c[:,1]<.625)&(c[:,2]<-.16))
    cut(KNEE,lambda c:(c[:,1]<-.2)&(c[:,1]>-.56)&(abs(c[:,0]-.0825)>.045)&(c[:,2]<.125)&(c[:,2]>-.2))   # poleyns
    cut(lambda p:p[:,1]+.03, lambda c:(c[:,2]>.108)&(abs(c[:,0]-.075)<.135)&(abs(c[:,1]+.03)<.06))            # front tabard
    cut(lambda p:p[:,1]+.045,lambda c:(c[:,2]<-.143)&(c[:,2]>-.2)&(abs(c[:,0]-.075)<.15)&(abs(c[:,1]+.045)<.06)) # rear tabard
    m.build(); L={}
    def open_path(p):
        v=[m.snap(q,.03) for q in p]; e=[]
        for a,b in zip(v,v[1:]): e+=m.path(a,b)[:-1]
        return e+[v[-1]]
    for side,mx in (('r',None),('l',1)):
        for k in ('paul','pit','ank'):
            p=WAY[k]; q=p if mx is None else [((X2 if k!='ank' else .165)-x,y,z) for x,y,z in p]
            L[k+'_'+side]=open_path(q) if k=='pit' else m.loop(q,.025 if mx is None else .03)
    for k in ('elbow','cuff'): L[k+'_r']=m.loop(WAY[k])
    L['helm']=m.loop(WAY['helm'])
    bar=m.bar
    for k,l in L.items(): bar|=loopedges(l) if 'pit' not in k else {tuple(sorted(x)) for x in zip(l,l[1:])}
    c=m.cen()      # the front tabard is welded to the tassets: separate it with a min-cut
    bar|=m.mincut((c[:,1]<-.17)&(c[:,2]>.127)&(abs(c[:,0]-.075)<.135)|(c[:,1]<-.04)&(c[:,2]>.119)&(c[:,1]>-.3)&(abs(c[:,0]-.075)<.075), (c[:,1]>-.029)|(c[:,1]>-.4)&(c[:,2]<.105)&(c[:,2]>-.13),bar)
    seeds=dict(torso=(.07,.35,.17),paul_r=(-.25,.57,-.08),paul_l=(.4,.57,-.08),arm_r=(-.27,.42,-.1),fore_r=(-.31,.17,-.03),cuff_r=(-.36,.07,.03),helm=(.07,.85,.1),
        foot_r=(-.14,-.9,.08),foot_l=(.31,-.9,.08),knee_r=(-.11,-.38,.1),knee_l=(.27,-.38,.1),tabf=(.05,-.2,.15),tabr=(.07,-.2,-.165),_cape=(.07,0,-.25),_arm_l=(.42,.42,-.1),_hand=(-.33,-.05,.1))
    lab,sd=m.flood(list(seeds.values()),bar); k_=dict(zip(seeds,sd)); c=m.cen(); lab[(lab==k_['torso'])&(c[:,0]>.211)&(c[:,0]<.242)&(c[:,1]>.577)&(c[:,1]<.602)&(c[:,2]>.03)]=k_['paul_l']; cnt=np.bincount(lab); parts={}
    assert len(set(sd))==len(sd), ('parts not separated',dict(zip(seeds,[(int(a),int(cnt[a])) for a in sd])))
    print('parts',{k:int(cnt[a]) for k,a in zip(seeds,sd)},'left over',int(len(lab)-sum(cnt[a] for a in sd)))
    for k,a in zip(seeds,sd):
        if k[0]!='_': parts[k]=part(m.P,m.U,m.T[lab==a],m.w)
    parts['_src']=m; parts['_lab']=(lab,dict(zip(seeds,sd))); return parts
def part(P,U,T,w=None,kind=SRCK):
    v,inv=np.unique(T,return_inverse=True); q=dict(P=P[v].copy(),U=U[v].copy() if U is not None else np.full((len(v),2),-1.),T=inv.reshape(-1,3)); q['w']=np.unique(w[v],return_inverse=True)[1] if w is not None else np.unique(np.round(q['P'],6),axis=0,return_inverse=True)[1].ravel()
    q['K']=np.full(len(q['T']),kind); return q
def merge(ps):
    o=0;ow=0;r=dict(P=[],U=[],T=[],w=[],K=[])
    for p in ps: r['P'].append(p['P']);r['U'].append(p['U']);r['T'].append(p['T']+o);r['w'].append(p['w']+ow);r['K'].append(p['K']);o+=len(p['P']);ow+=p['w'].max()+1
    return {k:np.concatenate(v) for k,v in r.items()}
def boundary(p):
    """ordered boundary loops of a part as lists of welded ids, direction = direction of the owning triangles"""
    D={}; 
    for t in p['w'][p['T']]:
        for a,b in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): D[(a,b)]=D.get((a,b),0)+1
    nx={}
    for (a,b) in D:
        if (b,a) not in D and a!=b: nx.setdefault(a,[]).append(b)
    L=[]
    while nx:
        s=next(iter(nx)); l=[s]; c=s
        while True:
            n=nx[c].pop(0); 
            if not nx[c]: del nx[c]
            if n==s or n not in nx: break
            l.append(n); c=n
        if len(l)>2: L.append(l)
    return L
def wpos(p): q=np.zeros((p['w'].max()+1,3)); q[p['w']]=p['P']; return q
def near_loop(p,c): W=wpos(p); return min(boundary(p),key=lambda l:np.linalg.norm(W[l].mean(0)-np.asarray(c)))
def smooth_ring(X,it=2):
    for _ in range(it): X=.5*X+.25*(np.roll(X,1,0)+np.roll(X,-1,0))
    return X
def cap(p,near,apex,rings=5,kind=MAIL,mids=None,smooth=1,inset=0.):
    """close the boundary loop next to `near` with a dome rising to `apex`; mids = explicit list of (centre,radius or None) rings instead"""
    l=near_loop(p,near); X=wpos(p)[l][::-1]; n=len(X); c=X.mean(0); R0=[X]
    if mids is None:
        a=np.asarray(apex,float)
        for k in range(1,rings):
            th=k/rings*np.pi/2; R0.append(c+(smooth_ring(X,k*smooth)-c)*np.cos(th)*(1-inset)+(a-c)*np.sin(th))
        top=a
    else:
        for (cc,r) in mids[:-1]:
            d=X-c; d=d-np.outer(d@WUP(mids),WUP(mids)); d/=np.linalg.norm(d,axis=1,keepdims=True); R0.append(np.asarray(cc)+d*r)
        top=np.asarray(mids[-1][0],float)
    P=np.vstack(R0+[top[None]]); T=[]
    for k in range(len(R0)-1):
        for i in range(n): j=(i+1)%n; a,b,c_,d=k*n+i,k*n+j,(k+1)*n+i,(k+1)*n+j; T+=[(a,b,d),(a,d,c_)]
    k=len(R0)-1
    for i in range(n): T.append((k*n+i,k*n+(i+1)%n,len(P)-1))
    q=part(P,None,np.array(T),None,kind); return q
def WUP(mids): d=np.asarray(mids[-1][0],float)-np.asarray(mids[0][0],float); return d/np.linalg.norm(d)
def vnormals(p,crease=52):
    """crease-aware corner normals; returns part with vertices split per (weld,uv,normal)"""
    X=p['P'][p['T']]; fn=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); ar=np.linalg.norm(fn,axis=1); fu=fn/np.maximum(ar[:,None],1e-14); wt=p['w'][p['T']]; adj={}
    ang=[]
    for i in range(3):
        a=X[:,(i+1)%3]-X[:,i]; b=X[:,(i+2)%3]-X[:,i]; ang.append(np.arccos(np.clip((a*b).sum(1)/np.maximum(np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1),1e-14),-1,1)))
    ang=np.stack(ang,1)
    for t in range(len(wt)):
        for i in range(3): adj.setdefault(wt[t,i],[]).append((t,i))
    cc=math.cos(math.radians(crease)); CN=np.zeros((len(wt),3,3))
    for v,l in adj.items():
        ts=np.array([a for a,_ in l]); an=np.array([ang[a,b] for a,b in l])*np.sqrt(ar[ts]); G=fu[ts]@fu[ts].T>cc
        nn=(G*an)@fu[ts]; nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12)
        for k,(t,i) in enumerate(l): CN[t,i]=nn[k]
    key=np.hstack([wt.reshape(-1,1),p['T'].reshape(-1,1),np.round(CN.reshape(-1,3)*50),np.repeat(p['K'],3)[:,None]]); _,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel()
    vi=p['T'].reshape(-1)[ix]; n=np.zeros((len(ix),3)); np.add.at(n,inv,CN.reshape(-1,3)); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    return dict(P=p['P'][vi],U=p['U'][vi],T=inv.reshape(-1,3),w=p['w'][vi],K=p['K'],N=n,**({'B':p['B'][vi]} if 'B' in p else {}))
def wnormals(p):
    X=p['P'][p['T']]; fn=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); n=np.zeros((p['w'].max()+1,3))
    for i in range(3): np.add.at(n,p['w'][p['T'][:,i]],fn)
    return (n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-14))
def thickness(p,n,mx):
    """free depth behind each welded vertex (so that thin sheets are not turned inside out)"""
    W=wpos(p); X=p['P'][p['T']]; a,e1,e2=X[:,0],X[:,1]-X[:,0],X[:,2]-X[:,0]; out=np.full(len(W),mx)
    for i,(o,d) in enumerate(zip(W,-n)):
        o=o+d*1e-4; h=np.cross(d,e2); q=(e1*h).sum(1); ok=np.abs(q)>1e-12; f=np.where(ok,1/np.where(ok,q,1),0); s_=o-a; u=f*(s_*h).sum(1); g=np.cross(s_,e1); v=f*(g@d); t=f*(e2*g).sum(1); m=ok&(u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001)&(t>1e-4)
        if m.any(): out[i]=min(mx,.42*t[m].min())
    return out
def iron(p,c,r,it=30):
    """smooth a bump away (final-space centre, radius)"""
    W=fin(wpos(p)); T=p['w'][p['T']]; e=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); f=np.clip(1.6*(1-np.linalg.norm(W-np.asarray(c),axis=1)/r),0,1)[:,None]; d=np.maximum(np.bincount(e.ravel(),minlength=len(W)),1)[:,None]
    for _ in range(it): a=np.zeros_like(W); np.add.at(a,e[:,0],W[e[:,1]]); np.add.at(a,e[:,1],W[e[:,0]]); W=W*(1-f)+f*(a/d)
    p['P']=(W/SC+np.array([CX,Y0,CZ]))[p['w']]
def drop(p,mask):
    """remove triangles, keep the part compact"""
    T=p['T'][~mask]; v,inv=np.unique(T,return_inverse=True); return {**{k:p[k][v] for k in ('P','U')},'T':inv.reshape(-1,3),'w':np.unique(p['w'][v],return_inverse=True)[1].ravel(),'K':p['K'][~mask]}
def clip(p,fv):
    """cut a part along fv=0 (one value per vertex), keep the positive side, keep only the largest connected piece"""
    P=list(p['P']);U=list(p['U']);w=list(p['w']);f=np.where(np.abs(fv)<1e-5,1e-5,fv); nw=[max(w)+1]; NV={}; Wn={}; T=[];K=[]
    def cut(a,b):
        k=(a,b) if a<b else (b,a)
        if k not in NV:
            a_,b_=k; t=f[a_]/(f[a_]-f[b_]); e=tuple(sorted((w[a_],w[b_])))
            if e not in Wn: Wn[e]=nw[0]; nw[0]+=1
            NV[k]=len(P); P.append(P[a_]*(1-t)+P[b_]*t); u=U[a_]*(1-t)+U[b_]*t; U.append(u); w.append(Wn[e])
        return NV[k]
    for t,kd in zip(p['T'],p['K']):
        q=[]
        for i in range(3):
            a,b=t[i],t[(i+1)%3]
            if f[a]>0: q.append(a)
            if (f[a]>0)!=(f[b]>0): q.append(cut(a,b))
        for i in range(1,len(q)-1): T.append((q[0],q[i],q[i+1])); K.append(kd)
    q=dict(P=np.array(P),U=np.array(U),T=np.array(T),w=np.array(w),K=np.array(K)); wt=q['w'][q['T']]; n=wt.max()+1; _,l=connected_components(coo_matrix((np.ones(2*len(wt)),(np.r_[wt[:,0],wt[:,1]],np.r_[wt[:,1],wt[:,2]])),(n,n)),directed=False); l=l[wt[:,0]]; return drop(q,l!=np.bincount(l).argmax())
def trim_edge(p,k,it=6):
    """smooth the boundary polyline of a part where k(positions) holds"""
    W=wpos(p)
    for l in boundary(p):
        for _ in range(it): X=W[l]; m=k(X)[:,None]; W[l]=np.where(m,.5*X+.25*(np.roll(X,1,0)+np.roll(X,-1,0)),X)
    p['P']=W[p['w']]
def signed_near(Q,X):
    """signed distance (positive = in front) and face normal of the nearest triangle of X (m,3,3) for points Q"""
    a,b,c=X[:,0],X[:,1],X[:,2]; fn=np.cross(b-a,c-a); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-14); D=np.full((len(Q),len(X)),1e9); h=((Q[:,None]-a[None])*fn[None]).sum(2); pr=Q[:,None]-h[...,None]*fn[None]; ins=np.ones(h.shape,bool)
    for u,v in ((a,b),(b,c),(c,a)):
        e=v-u; ins&=(np.cross(e[None],pr-u[None])*fn[None]).sum(2)>=0; t=np.clip(((Q[:,None]-u[None])*e[None]).sum(2)/np.maximum((e*e).sum(1),1e-14)[None],0,1); D=np.minimum(D,np.linalg.norm(Q[:,None]-(u[None]+t[...,None]*e[None]),axis=2))
    D=np.where(ins,np.abs(h),D); m=D.min(1); s=np.where(D<=m[:,None]+1e-5,np.abs(h),-1).argmax(1); k=np.arange(len(Q)); return np.where(h[k,s]>=0,1,-1)*m,fn[s]
def tuck(W,Wi,wt,loops,gap=.0022,it=14):
    """push the inner layer (and the rim) back until no sample of it pokes through the outer layer"""
    X=W[wt]; bw=np.array([[1/3,1/3,1/3],[.6,.2,.2],[.2,.6,.2],[.2,.2,.6],[.5,.5,0],[0,.5,.5],[.5,0,.5],[1,0,0],[0,1,0],[0,0,1]]); on=np.zeros(len(W),bool); on[np.unique(wt)]=True
    for _ in range(it):
        q=np.einsum('kj,tjc->tkc',bw,Wi[wt]).reshape(-1,3); d,n=signed_near(q,X); bad=d>-gap*.6
        if not bad.any(): break
        mv=np.zeros_like(Wi); c=np.zeros(len(Wi)); i=np.where(bad)[0]
        for k in range(3): w=bw[i%len(bw),k]; v=wt[i//len(bw),k]; np.add.at(mv,v,-n[i]*((d[i]+gap)*w)[:,None]); np.add.at(c,v,w)
        Wi=Wi+mv/np.maximum(c,1e-9)[:,None]*(c>0)[:,None]
    return Wi
def cowl(p,near,n=56,k=9):
    """rolled cloth collar laid over a neckline"""
    l=near_loop(p,near); X=wpos(p)[l]; c=X.mean(0); a=np.arctan2(X[:,0]-c[0],X[:,2]-c[2]); rr=np.hypot(X[:,0]-c[0],X[:,2]-c[2]); o=np.argsort(a); t=np.linspace(-np.pi,np.pi,n,endpoint=False); R=np.interp(t,a[o],rr[o],period=2*np.pi); Y=np.interp(t,a[o],X[o,1],period=2*np.pi)
    for _ in range(10): R=.5*R+.25*(np.roll(R,1)+np.roll(R,-1)); Y=.5*Y+.25*(np.roll(Y,1)+np.roll(Y,-1))
    wob=.5*np.sin(3*t+.7)+.3*np.sin(7*t+2.)+.2*np.sin(11*t); P=[]
    for j in range(k):
        f=2*np.pi*j/k; ro=.0200+.0035*wob+.0022*np.sin(5*t+1.9*f); vo=.0140+.0025*np.roll(wob,5)+.0020*np.sin(9*t-1.3*f); dx,dy=np.cos(f)*ro,np.sin(f)*vo; dy=dy-.55*dx       # tilted along the shoulder slope
        P.append(np.stack([c[0]+np.sin(t)*(R+.012+dx),Y+.0015+dy,c[2]+np.cos(t)*(R+.012+dx)],1))
    P=np.concatenate(P); T=[]
    for j in range(k):
        for i in range(n): i2=(i+1)%n; j2=(j+1)%k; a_,b_,c_,d_=j*n+i,j*n+i2,j2*n+i,j2*n+i2; T+=[(a_,b_,d_),(a_,d_,c_)]
    T=np.array(T); q=P[T[0]]; g=np.cross(q[1]-q[0],q[2]-q[0]); m=P.reshape(k,n,3).mean(0)[0]
    if g@(q.mean(0)-m)<0: T=T[:,::-1]
    return part(P,None,T,None,CLOTH)
def solidify(p,th,kind=None):
    """give a shell an inner side and a rim"""
    n=wnormals(p); th=thickness(p,n,th)[:,None]; thin=(th[:,0]<.0055)[p['w'][p['T']]].any(1); W=wpos(p); Wi=tuck(W,W-n*th,p['w'][p['T']],None); q={k:v.copy() for k,v in p.items()}; q['P']=Wi[p['w']]; q['T']=p['T'][:,::-1].copy(); q['U'][:]=-1 if kind is not None else q['U']
    if kind is not None: q['K'][:]=np.where(thin,STEEL,kind)
    rim=[]
    for l in boundary(p):
        k=len(l); P=np.vstack([W[l],Wi[l]]); T=[]
        for i in range(k): j=(i+1)%k; T+=[(j,i,k+i),(j,k+i,k+j)]
        rim.append(part(P,None,np.array(T),None,STEEL))
    return merge([p,q]+rim)
def mirror(p,x2): q={k:v.copy() for k,v in p.items()}; q['P'][:,0]=x2-q['P'][:,0]; q['T']=q['T'][:,::-1].copy(); return q

# ---------------------------------------------------------------- 2. skeleton (final space: metres, feet on y=0, facing +Z)
H=1.82; Y0,Y1=-.9505806,.9473669; SC=H/(Y1-Y0); CX,CZ=.08,-.022          # source units -> metres
def fin(p): p=np.asarray(p,float); return (p-np.array([CX,Y0,CZ]))*SC
HS=.90                                                                   # hand size relative to the UAL2 mannequin
FA=1.13                                                                  # the statue's forearm is short: lengthen it along its axis
ELB=np.array([-.250,.245,-.085]); WRI=np.array([-.332,.048,.024]); FAX=(WRI-ELB)/np.linalg.norm(WRI-ELB)
def fore_stretch(P): t=np.maximum((P-ELB)@FAX-.03,0); return P+np.outer(np.minimum(t,np.linalg.norm(WRI-ELB)-.03)*(FA-1),FAX)
WRI2=fore_stretch(WRI[None])[0]
LM=dict(pelvis=(.08,.004,-.045),spine_01=(.08,.143,-.018),spine_02=(.08,.272,-.004),spine_03=(.08,.415,-.012),neck_01=(.078,.605,-.045),Head=(.077,.690,-.030))
for t_,sg in (('r',-1),('l',1)):
    f=lambda x,y,z,x2=X2:(x if sg<0 else x2-x,y,z)
    LM[f'clavicle_{t_}']=f(.055,.575,.035); LM[f'upperarm_{t_}']=f(-.168,.540,-.090); LM[f'lowerarm_{t_}']=f(*ELB); LM[f'hand_{t_}']=f(*WRI2); LM[f'middle_01_{t_}']=f(*(WRI2+FAX*.12*HS/SC))
LM.update(thigh_r=(-.033,.022,.0),calf_r=(-.103,-.385,.004),foot_r=(-.140,-.842,-.062),ball_r=(-.165,-.928,.075),ball_leaf_r=(-.185,-.93,.155),
          thigh_l=(.196,.022,.0),calf_l=(.263,-.385,.004),foot_l=(.316,-.842,-.062),ball_l=(.340,-.928,.075),ball_leaf_l=(.36,-.93,.155))
FING=[f'{f}_{k}' for f in ('index','middle','ring','pinky','thumb') for k in ('01','02','03','04_leaf')]
CAPE_COLS,CAPE_ROWS=5,5; CAPE_Y=[.462,.285,.075,-.165,-.425,-.70]
def cape_edges(y):
    """right/left edge x of the cape sheet at source height y"""
    ys=[-.90,-.6,-.45,-.28,0,.3,.45,.49,.53,.57,.62,.655,.70]; xr=[-.365,-.372,-.365,-.335,-.262,-.204,-.194,-.191,-.170,-.132,-.088,-.054,-.032]; xl=[.525,.535,.52,.48,.415,.358,.348,.346,.325,.287,.243,.209,.187]
    return np.interp(y,ys,xr),np.interp(y,ys,xl)
def cape_z(y): return np.interp(y,[-.9,-.55,-.28,0,.3,.45,.52,.6,.66,.70],[-.325,-.312,-.294,-.274,-.252,-.241,-.236,-.216,-.185,-.155])
TAB=dict(f=dict(x=(.0,.073,.150),z=.137,Y=[.045,-.10,-.215,-.325,-.45]),r=dict(x=(-.02,.075,.17),z=-.160,Y=[.0,-.115,-.215,-.315,-.42]))
def build_skeleton():
    g={k:fin(v) for k,v in LM.items()}; g['_scale']=.96; s=fit_skeleton(g); base=load_skeleton(); clip=load_clips(UAL1,base,30,['Idle_Loop'])['Idle_Loop']
    for t in 'lr':                                # rest pose of the fingers = closed fist (the UAL weapon grip); canonical clips that key fingers still open them
        for f in FING:
            i=s.ix[f'{f}_{t}']; s.t[i]=base.t[i]*HS; s.r[i]=clip.rot[0,i]
    add_sockets(s,HS)
    P,Q=s.fk()
    # sockets: exact centre and axis of the tunnel made by the curled fingers
    for t in 'lr':
        h=s.ix['hand_'+t]; iq=R.from_quat(Q[h]).inv(); J=lambda n:iq.apply(P[s.ix[f'{n}_{t}']]-P[h])
        c=[np.mean([.5*(J(f+'_01')+J(f+'_02')),.5*(J(f+'_02')+J(f+'_03')),.5*(J(f+'_03')+J(f+'_04_leaf')),(J(f+'_01')*.75+J(f+'_04_leaf')*.25)],0) for f in ('index','middle','ring','pinky')]
        globals().setdefault('GRIPDBG',{})[t]=np.array(c); s.t[s.ix['weapon_'+t]]=np.array([(-1 if t=='r' else 1)*GRIP[0],GRIP[1],GRIP[2]])
    # helper bones: rigid pauldrons and knee cops (driven at runtime; they follow clavicle / thigh when undriven)
    for t in 'lr':
        P,Q=s.fk(); s.add_bone(f'pauldron_{t}',f'clavicle_{t}',P[s.ix[f'upperarm_{t}']],Q[s.ix[f'upperarm_{t}']]); s.add_bone(f'knee_{t}',f'thigh_{t}',P[s.ix[f'calf_{t}']],Q[s.ix[f'calf_{t}']])
    chains=[]
    def chain(pre,col,parent,pts):
        names=[]
        for r in range(len(pts)-1):
            d=pts[r+1]-pts[r]; q=minrot([0,1,0],d) if False else R.from_matrix(frame_y(d)); s.add_bone(f'{pre}_{col}_{r}',parent if r==0 else names[-1],pts[r],q.as_quat()); names.append(f'{pre}_{col}_{r}')
        chains.append(names)
    for c in range(CAPE_COLS):
        u=.08+.84*c/(CAPE_COLS-1); pts=[]
        for y in CAPE_Y: a,b=cape_edges(y); pts.append(fin((a+(b-a)*u,y,cape_z(y))))
        chain('cape',c,'spine_03',np.array(pts))
    k=0
    for sd in 'fr':
        for x in TAB[sd]['x']: chain('cloth',k,'pelvis',np.array([fin((x,y,TAB[sd]['z'])) for y in TAB[sd]['Y']])); k+=1
    return s,chains
GRIP=(.0285,.0905,-.003)
def frame_y(d):
    """bone frame: +Y down the cloth, +Z = outward (character +Z), +X completes it"""
    y=d/np.linalg.norm(d); z=np.array([0,0,1.])-y*y[2]; z/=np.linalg.norm(z); return np.stack([np.cross(y,z),y,z],1)

# ---------------------------------------------------------------- 3. rebuild: caps, shells, mirrored arm, hands, cape
def sstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def hand_part(s,t):
    """articulated gauntlet from the UAL2 mannequin hand, posed into this skeleton's bind (fist)"""
    g=Glb(UAL2); b=load_skeleton(); P0,Q0=b.fk(); P1,Q1=s.fk(); J=[b.ix[g.j['nodes'][i]['name']] for i in g.j['skins'][0]['joints']]; J=np.array(J); out=[]
    hb=np.array([n.endswith('_'+t) and any(q in n for q in('hand','index','middle','ring','pinky','thumb')) for n in b.names])
    for k,pr in enumerate(g.j['meshes'][0]['primitives']):
        a=pr['attributes']; P=g.acc(a['POSITION']).astype(float); W=g.acc(a['WEIGHTS_0']).astype(float); B=J[g.acc(a['JOINTS_0']).astype(int)]; I=g.acc(pr['indices']).reshape(-1,3).astype(int)
        m=((hb[B]*W).sum(1)[I]>.5).all(1); T=I[m]; dom=np.where(hb[B],W,0).argmax(1); bone=B[np.arange(len(P)),dom]
        def add(P_,T_,kind):
            X=np.zeros_like(P_)
            for i in np.unique(bone[np.unique(T_)]): v=bone==i; X[v]=P1[i]+R.from_quat(Q1[i]).apply(R.from_quat(Q0[i]).inv().apply(P_[v]-P0[i])*HS)
            q=part(X,None,T_,None,kind); vv=np.unique(T_); q['B']=bone[vv]; out.append(q)
        n=np.zeros_like(P); X=P[T]; fn=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); [np.add.at(n,T[:,i],fn) for i in range(3)]
        _,wi=np.unique(np.round(P,5),axis=0,return_inverse=True); wi=wi.ravel(); nn=np.zeros((wi.max()+1,3)); np.add.at(nn,wi,n); n=nn[wi]; n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
        fu=fn/np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); hand=(bone[T]==b.ix['hand_'+t]).all(1)
        if k==1: add(P,T,LEATHER); continue
        add(P,T[hand],LEATHER)
        up=np.where(np.char.find(np.array(b.names)[bone].astype(str),'thumb')>=0,(n@np.array([0,.55,.83])),n[:,1])         # dorsal side
        pl=T[~hand&(up[T].max(1)>-.35)]; add(P+n*.0022*np.clip(up*2+.6,0,1)[:,None],pl,STEEL); add(P,T[~hand&(up[T].max(1)<=-.35)],LEATHER)
        # metacarpal plate over the back of the hand, slightly proud of the glove
        dp=hand&(fu[:,1]>.45)&(P[T].mean(1)[:,0]*(1 if t=='l' else -1)>.772); Q=P+n*.0052; add(Q,T[dp],STEEL)
        e=boundary(dict(P=P,T=T[dp],w=wi)); rep={w:i for i,w in enumerate(wi)}
        for l in e:
            v=[rep[x] for x in l]; m_=len(v); PP=np.vstack([Q[v],P[v]-n[v]*.002]); TT=[]
            for i in range(m_): j=(i+1)%m_; TT+=[(j,i,m_+i),(j,m_+i,m_+j)]
            bone_=np.array([b.ix['hand_'+t]]*(2*m_)); X=P1[bone_[0]]+R.from_quat(Q1[bone_[0]]).apply(R.from_quat(Q0[bone_[0]]).inv().apply(PP-P0[bone_[0]])*HS); q=part(X,None,np.array(TT),None,STEEL); q['B']=bone_[:len(q['P'])]; out.append(q)
    r=merge([{k:v for k,v in q.items() if k!='B'} for q in out]); r['B']=np.concatenate([q['B'] for q in out]); return r
def cape_part(nu=41,nv=56):
    """clean cape sheet in SOURCE space; u,v in 0..1 = texture coordinates"""
    V=np.linspace(0,1,nv); Y=.697-(.697+.90)*V; U=np.linspace(0,1,nu); P=np.zeros((nv,nu,3)); FO=np.zeros((nv,nu))
    for j,y in enumerate(Y):
        a,b=cape_edges(y); a-=.004; b+=.004; amp=.026*sstep(.50,-.55,y)+.004*sstep(.60,.40,y); w=U*1.0
        f=.55*np.cos(2*np.pi*(4.0*w+.12*np.sin(2.1*V[j]*3)+.05))+.30*np.cos(2*np.pi*(7.0*w+.31+.2*V[j]))+.15*np.cos(2*np.pi*(11.*w+.7))
        FO[j]=np.clip(f,-1,1)*sstep(.50,-.10,y)
        dx=-.012*sstep(.45,-.5,y)*np.sin(2*np.pi*(4.0*w+.05)); x=a+(b-a)*U+dx; mid=(U-.5)*2
        # top: wraps the back of the neck and drapes over the inner rim of the pauldrons
        z=cape_z(y)-.004-amp*(f*.75+.55)+.020*sstep(-.1,-.6,y)*mid**2; top=sstep(.44,.60,y); z=z+top*(.050*np.abs(mid)**2.6)*sstep(.50,.66,y)+top*.006*np.abs(mid)**2
        P[j]=np.stack([x,y-max(y-.60,0)*.66*np.exp(-(mid/.42)**2),z],1)
    T=[];K=lambda j,i:j*nu+i
    for j in range(nv-1):
        for i in range(nu-1):
            a,b,c,d=K(j,i),K(j,i+1),K(j+1,i),K(j+1,i+1); T+=[(a,b,d),(a,d,c)] if (i+j)%2 else [(a,b,c),(b,d,c)]
    uv=np.stack(np.meshgrid(U,V),-1).reshape(-1,2); return dict(P=P.reshape(-1,3),T=np.array(T),UV=uv,Y=np.repeat(Y,nu),U=np.tile(U,nv),fold=FO.ravel())
def rear_z(src,q,mesh=None):
    """z of the rearmost source surface at (x,y) points q (used to lay the cape on the back)"""
    if mesh is None: m,(lab,sd)=src; keep=np.isin(lab,[sd[k] for k in ('torso','paul_r','paul_l')]); X=m.P[m.T[keep]]
    else: X=mesh['P'][mesh['T']]
    X=X[(X[:,:,2].mean(1)<-.08)&(X[:,:,1].max(1)>.3)]; out=np.full(len(q),np.nan)
    a,b,c=X[:,0,:2],X[:,1,:2],X[:,2,:2]; den=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1]); ok=np.abs(den)>1e-12; X,a,b,c,den=X[ok],a[ok],b[ok],c[ok],den[ok]
    for i,p in enumerate(q):
        l1=((b[:,1]-c[:,1])*(p[0]-c[:,0])+(c[:,0]-b[:,0])*(p[1]-c[:,1]))/den; l2=((c[:,1]-a[:,1])*(p[0]-c[:,0])+(a[:,0]-c[:,0])*(p[1]-c[:,1]))/den; l3=1-l1-l2; h=(l1>=-1e-6)&(l2>=-1e-6)&(l3>=-1e-6)
        if h.any(): out[i]=(l1[h]*X[h,0,2]+l2[h]*X[h,1,2]+l3[h]*X[h,2,2]).min()
    return out
def rebuild(parts,s):
    """returns list of (name, part in final space)"""
    p={k:v for k,v in parts.items() if k[0]!='_'}; O={}
    shc=np.array(LM['upperarm_r'])
    # --- the stump of the old cape is pressed flat against the back
    q=p['torso']; X=q['P']=q['P'].copy(); sel=(X[:,1]>.40)&(X[:,1]<.54)&(X[:,2]<-.165)&(abs(X[:,0]-.0775)<.27); low={'P':X,'T':q['T'][(X[q['T']][:,:,1].max(1)<.442)&(X[q['T']][:,:,2].mean(1)>-.2165)]}
    zb=rear_z(None,np.stack([X[sel,0],np.full(sel.sum(),.405)],1),low); zb=np.where(np.isnan(zb),-.12,zb); t_=sstep(.54,.47,X[sel,1]); X[sel,2]=X[sel,2]*(1-t_)+np.maximum(X[sel,2],zb-.012)*t_
    # outer layer of the stump lies over its underside; the bumps left by the shield arm are ironed out
    n0=wnormals(q)[q['w']]; under=sel&(X[:,1]<.50)&(n0[:,2]>-.35); X[under,2]=np.maximum(X[under,2],zb[under[sel]]+.004) if under.any() else X[under,2]
    iron(q,(.204,1.262,.024),.042); iron(q,(.180,1.166,.012),.036); X=q['P']
    # --- torso caps
    caps=[cap(p['torso'],(-.12,.506,-.092),(-.172,.522,-.092),6,MAIL,inset=.18),cap(p['torso'],(.27,.507,-.096),(.327,.522,-.092),6,MAIL,inset=.18),
          cap(p['torso'],(-.101,-.375,.009),(-.106,-.372,.040),6,smooth=2,inset=.17),cap(p['torso'],(.257,-.369,.01),(.266,-.372,.040),6,smooth=2,inset=.17),
          cap(p['torso'],(-.129,-.846,-.062),(-.135,-.825,-.062),3),cap(p['torso'],(.305,-.848,-.061),(.311,-.825,-.061),3),
          cap(p['torso'],(.071,.44,-.20),(.071,.445,-.19),2,kind=CLOTH),
          cap(p['torso'],(.077,.676,-.053),None,mids=[((.077,.668,-.050),.070),((.077,.69,-.045),.062),((.077,.72,-.038),.057),((.077,.76,-.032),.053),((.077,.80,-.030),.045),((.077,.82,-.030),0)],kind=MAIL)]
    O['torso']=merge([p['torso'],cowl(p['torso'],(.077,.676,-.053))]+caps)
    O['helm']=merge([p['helm'],cap(p['helm'],(.077,.676,-.053),(.077,.71,-.045),3)])
    for t in 'rl': O['foot_'+t]=merge([p['foot_'+t],cap(p['foot_'+t],(-.13 if t=='r' else .305,-.847,-.062),(-.140 if t=='r' else .316,-.775,-.070),5)])
    # --- rigid shells
    for t in 'rl':
        q=p['paul_'+t]; v=fin(q['P']); q=clip(q,v[:,1]-(1.381+.10*(abs(v[:,0]-fin((X2/2,0,0))[0])-.22))); trim_edge(q,k=lambda W:fin(W)[:,1]<1.42,it=3); c=shc if t=='r' else np.array([X2-shc[0],shc[1],shc[2]]); X=q['P'].copy(); W=wpos(q); n=wnormals(q)[q['w']]; l=near_loop(q,c); d=np.min(np.linalg.norm(q['P'][:,None]-W[l][None],axis=2),1)
        inner=((X[:,0]>-.19) if t=='r' else (X[:,0]<X2+.19)); rear=sstep(-.14,-.19,X[:,2])*inner*sstep(.625,.585,X[:,1])
        q={**q,'P':c+(X-c)*1.018-n*(np.minimum(.012,.6*thickness(q,wnormals(q),.024)[q['w']])*rear*sstep(.085,.0,d))[:,None]}; O['paul_'+t]=solidify(q,.008,MAIL)
        q=p['knee_'+t]; W=wpos(q); n=wnormals(q)[q['w']]; O['knee_'+t]=solidify({**q,'P':q['P']+n*.0035},.008,MAIL)
    # --- right arm, then its mirror image
    up=merge([p['arm_r'],cap(p['arm_r'],(-.174,.456,-.097),(-.180,.512,-.094),7,smooth=2,inset=.24),cap(p['arm_r'],(-.261,.232,-.063),(-.272,.196,-.050),5)])
    fo=merge([p['fore_r'],cap(p['fore_r'],(-.261,.232,-.063),(-.262,.225,-.062),3),cap(p['fore_r'],(-.317,.086,.001),(-.325,.062,.012),3)]); cu=merge([p['cuff_r'],cap(p['cuff_r'],(-.317,.086,.001),(-.322,.075,.006),2),cap(p['cuff_r'],WC,WC-WAX*.012,3,inset=.05)])
    fo['P']=fore_stretch(fo['P']); cu['P']=cu['P']+(WRI2-WRI)
    for t in 'rl':
        for k,q in (('arm',up),('fore',fo),('cuff',cu)): O[f'{k}_{t}']=q if t=='r' else mirror(q,X2)
    for k in ('tabf','tabr'): O[k]=p[k]
    F={}
    for k,q in O.items(): q={a:b.copy() for a,b in q.items()}; q['P']=fin(q['P']); F[k]=vnormals(q)
    for t in 'rl': F['hand_'+t]=vnormals(hand_part(s,t),40)
    c=cape_part(); G=c['P'].reshape(56,41,3); nr=int((c['Y'].reshape(56,41)[:,0]>.36).sum()); yy=G[:nr,:,1]; q=G[:nr,:,:2].reshape(-1,2); z=rear_z(parts['_src_lab'],q); ok=~np.isnan(z)
    from scipy.interpolate import NearestNDInterpolator
    z=np.where(ok,z,NearestNDInterpolator(q[ok]*[1,1.5],z[ok])(q*[1,1.5])).reshape(nr,41); w=sstep(.40,.50,yy); Z=G[:nr,:,2]*(1-w)+w*(z-.008); Z=np.minimum(Z,z-.006)
    for _ in range(8): Z[:,1:-1]=.5*Z[:,1:-1]+.25*(Z[:,:-2]+Z[:,2:]); Z[1:-1]=.6*Z[1:-1]+.2*(Z[:-2]+Z[2:])
    Z=np.minimum(Z,z-.0055); Z[0]=z[0]+.004; G[:nr,:,2]=Z
    c['P']=fin(G.reshape(-1,3)); n=np.zeros_like(c['P']); X=c['P'][c['T']]; fn=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); [np.add.at(n,c['T'][:,i],fn) for i in range(3)]; c['N']=n/np.linalg.norm(n,axis=1,keepdims=True)
    return F,c

# ---------------------------------------------------------------- 4. skin weights
def chain_weights(s,x,h,cols,heads,names,parent,soft=1.):
    """x,h = coordinate across / height of each vertex; cols(h)-> list of column centres at that height; heads = joint heights top->tip"""
    n=len(x); W=np.zeros((n,len(s.names))); hd=np.array(heads); mid=np.concatenate([[hd[0]+.5*(hd[0]-hd[1])],.5*(hd[:-1]+hd[1:])]); C=np.stack([cols(y) for y in h])   # (n,ncol)
    r=np.interp(-h,-mid,np.arange(len(mid))); r0=np.floor(r).astype(int); fr=r-r0; fr=fr*fr*(3-2*fr); nc=C.shape[1]; k=np.array([np.interp(a,c,np.arange(nc)) for a,c in zip(x,C)]); c0=np.minimum(np.floor(k).astype(int),nc-2); fc=k-c0
    for dr,wr in ((0,1-fr),(1,fr)):
        rr=np.minimum(r0+dr,len(mid)-1)-1
        for dc,wc in ((0,1-fc),(1,fc)):
            for i in range(n):
                if wr[i]*wc[i]>0: W[i,s.ix[parent] if rr[i]<0 else s.ix[names[c0[i]+dc][rr[i]]]]+=wr[i]*wc[i]
    return W
def weights(s,name,P,B=None):
    n=len(P); W=np.zeros((n,len(s.names))); ix=s.ix; t=name[-1]; src=P/SC+np.array([CX,Y0,CZ]); x,y,z=src.T
    if name=='helm': W[:,ix['Head']]=1
    elif name[:4]=='paul': W[:,ix['pauldron_'+t]]=1
    elif name[:4]=='knee': W[:,ix['knee_'+t]]=1
    elif name[:3]=='arm': W[:,ix['upperarm_'+t]]=1
    elif name[:4]=='fore': W[:,ix['lowerarm_'+t]]=1
    elif name[:4]=='cuff': W[:,ix['hand_'+t]]=1
    elif name[:4]=='hand': W[np.arange(n),B]=1
    elif name[:4]=='foot': a=sstep(.035,.105,z); W[:,ix['foot_'+t]]=1-a; W[:,ix['ball_'+t]]=a
    elif name in ('tabf','tabr'):
        sd=name[-1]; q=TAB[sd]; k=0 if sd=='f' else 3; W=chain_weights(s,x,y,lambda h:np.array(q['x']),q['Y'],[[f'cloth_{k+c}_{r}' for r in range(4)] for c in range(3)],'pelvis')
    elif name=='torso':
        side=np.where(x<.0825,0,1); sp=['pelvis','spine_01','spine_02','spine_03']
        a1=sstep(.145,.205,y); a2=sstep(.205,.255,y); a3=sstep(.265,.325,y); w=[1-a1,a1-a2,a2-a3,a3]
        w=[np.maximum(v,0) for v in w]; tot=sum(w)
        for b,v in zip(sp,w): W[:,ix[b]]=v/tot
        # neck tube
        nk=(np.hypot(x-.077,z+.045)<.0835)&(y>.665); a=sstep(.675,.71,y)*nk; b_=sstep(.715,.775,y)*nk; W*=(1-a)[:,None]; W[:,ix['neck_01']]+=a-a*b_; W[:,ix['Head']]+=a*b_
        # shoulder stumps move a little with the clavicle
        for i,tt in enumerate('rl'):
            d=np.linalg.norm(src-(np.array(LM['upperarm_r']) if tt=='r' else np.array([X2-LM['upperarm_r'][0],*LM['upperarm_r'][1:]])),axis=1); c=.8*sstep(.13,.03,d)*(y>.3); W*=(1-c)[:,None]; W[:,ix['clavicle_'+tt]]+=c
            # legs
            m=(side==i)&(y<.16); hip=np.array(LM['thigh_'+tt]); cx=abs(x-.0825); lo=.055-.165*sstep(.13,-.02,cx); up=lo+.0
            th=1-sstep(up-.105,up+.045,y); th=np.where(m,th,0)*np.where(y<-.07,1,sstep(-.01,.05,cx)*.999+.001); ca=sstep(-.335,-.425,y)*m
            back=sstep(.02,-.05,z); ca=np.where(m,(1-back)*sstep(-.345,-.415,y)+back*sstep(-.345,-.405,y),0)
            W*=(1-th)[:,None]; W[:,ix['thigh_'+tt]]+=th*(1-ca); W[:,ix['calf_'+tt]]+=th*ca
    return W
def pack4(W):
    j=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,j,1); w[w<.004]=0; w/=w.sum(1,keepdims=True); j[w==0]=0; return j.astype('u2'),w

def build_geo(recut=False):
    import pickle; f=WORK+'/parts.pkl'
    if recut or not os.path.exists(f):
        p=cut_parts(); m=p.pop('_src'); p['_src_lab']=(m,p.pop('_lab')); m.E=m.G=m.conc=None; pickle.dump(p,open(f,'wb'))
    p=pickle.load(open(f,'rb')); s,chains=build_skeleton(); F,c=rebuild(p,s); B=[]
    for k,q in F.items(): J,W=pack4(weights(s,k,q['P'],q.get('B'))); B.append(dict(name=k,**q,J=J,Wt=W))
    y=c['Y']; x=c['P'][:,0]; colx=lambda h:np.array([fin((cape_edges(h)[0]+(cape_edges(h)[1]-cape_edges(h)[0])*(.08+.84*i/(CAPE_COLS-1)),h,0))[0] for i in range(CAPE_COLS)])
    c['J'],c['Wt']=pack4(chain_weights(s,x,y,colx,CAPE_Y,[[f'cape_{i}_{r}' for r in range(CAPE_ROWS)] for i in range(CAPE_COLS)],'spine_03'))
    return s,chains,B,c

# ---------------------------------------------------------------- 5. charts + texture bake (offscreen GL)
TEX=SCRATCH+'/dl/player_tex'; RES=4096; OUTRES=2048
def atlas(B):
    """new charts for every surface; hidden sides get few texels"""
    import xatlas
    P=[];N=[];U=[];T=[];K=[];pid=[];J=[];W=[];D=[];o=0
    for i,b in enumerate(B):
        n=len(b['P']); P.append(b['P']);N.append(b['N']);U.append(b['U']);T.append(b['T']+o);K.append(b['K']);pid.append(np.full(n,i));J.append(b['J']);W.append(b['Wt']);o+=n
        nm=b['name']; base=1.25 if nm=='helm' else 1.12 if nm[:4] in('paul','hand') else .85 if nm=='tabr' else 1.; d=np.full(len(b['T']),base)
        if nm[:4] in ('paul','knee'): d[b['K']==MAIL]=.3
        elif nm[:4]!='hand': d[np.isin(b['K'],(MAIL,CLOTH))]=.6
        else: d[b['K']==LEATHER]=.8
        D.append(d)
    P,N,U,T,K,pid,J,W,D=[np.concatenate(x) for x in (P,N,U,T,K,pid,J,W,D)]
    key=np.stack([T.ravel(),np.repeat((D*100).astype(int),3),np.repeat(K,3)],1); u,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); vi=u[:,0]; T=inv.reshape(-1,3); sc=u[:,1]/100.; Kv=u[:,2]
    P,N,U,pid,J,W=[a[vi] for a in (P,N,U,pid,J,W)]
    A=xatlas.Atlas(); A.add_mesh((P*sc[:,None]).astype('f4'),T.astype('u4'),N.astype('f4')); co=xatlas.ChartOptions(); co.max_cost=6.; co.normal_deviation_weight=1.2; co.max_iterations=3; po=xatlas.PackOptions(); po.resolution=2048; po.padding=5; po.bilinear=True; po.create_image=False
    A.generate(co,po); vm,I,uv=A[0]; print('atlas',A.width,A.height,'charts',A.chart_count,'util',round(float(A.utilization),3),'pages',A.atlas_count,'verts',len(vm))
    assert A.atlas_count==1 or A.width<=2300; return dict(P=P[vm],N=N[vm],SU=U[vm],UV=np.asarray(uv,float),T=np.asarray(I).astype(int),K=Kv[vm],pid=pid[vm],J=J[vm],Wt=W[vm])
BRASS=5
def vote(B):
    """decide the material of every source-textured triangle whose texels (nearly) agree; mixed ones stay per-texel"""
    from PIL import Image; import io
    a=(np.asarray(Image.open(io.BytesIO(Glb(SRC).image(0)[0])).convert('RGB').resize((1024,1024),Image.BOX),float)/255)**2.2; h=1024; rr=np.random.default_rng(0).dirichlet((2.,2.,2.),24)
    for b in B:
        k=b['K']==SRCK; 
        if not k.any(): continue
        T=b['T'][k]; q=np.einsum('kj,tjc->tkc',rr,b['U'][T])%1.; c=a[(q[...,1]*h).astype(int)%h,(q[...,0]*h).astype(int)%h]; X=np.einsum('kj,tjc->tkc',rr,b['P'][T]); nm=b['name']; R,G_,B_=c[...,0],c[...,1],c[...,2]; sat=(R-B_)/np.maximum(R,1e-4)
        red=(R>2.1*np.maximum(G_,B_))&(R>.012); m=np.where(red,CLOTH,STEEL)
        if nm[:3]=='arm': m=np.where(X[...,1]<LAME_Y,MAIL,STEEL)
        elif nm[:4]=='fore': m=np.where((sat>.42)&(c@np.array([.25,.6,.15])>.02),MAIL,STEEL)
        elif nm[:3]=='tab': m[:]=CLOTH
        elif nm=='torso':
            m[(m==CLOTH)&~((X[...,1]>1.26)|((abs(X[...,0])<.17)&(X[...,1]>.80)&(X[...,1]<1.10)))]=STEEL; rear=X[...,2]<-.075; m[rear&(X[...,1]>LIP)&(X[...,1]<1.60)]=CLOTH; m[rear&(X[...,1]<=LIP)&(X[...,1]>1.12)]=STEEL
            rn=np.hypot(X[...,0]-NECK[0],X[...,2]-NECK[1]); top=(X[...,2]>=-.075)&(X[...,1]>1.478); m[top&(rn>=.104)]=CLOTH; m[top&(rn<.104)]=MAIL
        else: m[:]=STEEL if nm!='torso' else m
        n=np.stack([(m==j).mean(1) for j in range(6)],1); w=n.argmax(1); K=b['K'].copy(); K[np.where(k)[0]]=np.where(n.max(1)>=.80,w,SRCK); 
        if nm=='torso':                                    # brooches stay per texel
            cen=b['P'][b['T']].mean(1); br=np.array([fin((-.055,.555,0))[:2],fin((.200,.558,0))[:2]]); near=(np.linalg.norm(cen[:,None,:2]-br[None],axis=2).min(1)<.060)&(cen[:,2]>.05); K[near&k]=SRCK
        b['K']=K
LAME_Y=1.243; LIP=1.335; NECK=(-.003,-.030)
def curvature(P,T):
    """signed mean dihedral per welded vertex, >0 on convex edges"""
    _,w=np.unique(np.round(P,5),axis=0,return_inverse=True); w=w.ravel(); W=w[T]; X=P[T]; fn=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-14); E={}
    for t in range(len(W)):
        for i in range(3): a,b=W[t,i],W[t,(i+1)%3]; E.setdefault((a,b) if a<b else (b,a),[]).append((t,(i+2)%3))
    c=np.zeros(w.max()+1); k=np.zeros(w.max()+1); 
    for (a,b),l in E.items():
        if len(l)!=2: c[[a,b]]+=.35; k[[a,b]]+=1; continue
        (t0,_),(t1,i1)=l; ang=math.acos(max(-1,min(1,float(fn[t0]@fn[t1])))); s=-1 if (X[t1,i1]-X[t0,0])@fn[t0]>1e-7 else 1; L=1.; c[[a,b]]+=s*ang; k[[a,b]]+=.55
    return (c/np.maximum(k,1))[w]
def tile_mail(n=512,k=8):
    """tileable chain-mail height map (k rings across) + normal"""
    y,x=np.mgrid[0:n,0:n]/n*k; h=np.zeros((n,n))
    for ox,oy in ((0,0),(.5,.5)):
        u=(x+ox)%1-.5; v=(y+oy)%1-.5
        for s in (-1,0,1):
            for q in (-1,0,1): r=np.hypot((u-s),(v-q)*1.05); h=np.maximum(h,np.clip(1-((r-.40)/.115)**2,0,1)**.5*(1+.25*np.sign(ox-.25)*(u-s)))
    return h
def height_normal(h,s): gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; n=np.dstack([-gx,gy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return n
def tile_scratch(n=1024,seed=5):
    """tileable steel wear: long fine scratches, short nicks, shallow hammer dents"""
    from PIL import Image,ImageDraw
    from scipy.ndimage import gaussian_filter
    r=np.random.default_rng(seed); im=Image.new('L',(n*2,n*2),0); d=ImageDraw.Draw(im)
    for _ in range(620):
        x,y=r.random(2)*n*2; a=r.normal(.6,.75) if r.random()<.7 else r.random()*6.3; l=r.exponential(.07)*n*2; c=int(r.integers(50,235)); w=1 if r.random()<.86 else 3
        for ox in (-2*n,0,2*n):
            for oy in (-2*n,0,2*n): d.line((x+ox,y+oy,x+ox+math.cos(a)*l,y+oy+math.sin(a)*l),fill=c,width=w)
    sc=np.asarray(im.resize((n,n),Image.LANCZOS),float)/255
    dent=gaussian_filter(r.random((n,n)),16,mode='wrap'); dent=(dent-dent.mean())/dent.std(); pit=gaussian_filter((r.random((n,n))>.9992).astype(float),1.6,mode='wrap'); pit/=pit.max(); return sc,dent,pit
VS_='#version 330\nin vec2 q; out vec2 t; void main(){t=q*.5+.5; gl_Position=vec4(q,0,1);}'
NOISE='''
float h3(vec3 p){p=fract(p*vec3(.1031,.1030,.0973)); p+=dot(p,p.yxz+33.33); return fract((p.x+p.y)*p.z);}
float vn(vec3 p){vec3 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.; for(int i=0;i<5;i++){s+=a*vn(p); p=p*2.03+17.1; a*=.5;} return s/.97;}
'''
FS_BODY='''#version 330
in vec2 t; layout(location=0) out vec4 oA; layout(location=1) out vec4 oM; layout(location=2) out vec4 oN; layout(location=3) out vec4 oE;
uniform sampler2D gP,gN,gS,gT,gA; uniform sampler2D SD,SO; uniform sampler2D rD,rN,rR,lD,lN,lR,cD,cN,cR,sK,mN; 
'''+NOISE+'''
vec3 W; vec4 tri(sampler2D s,vec3 p){return texture(s,p.zy)*W.x+texture(s,p.xz)*W.y+texture(s,p.xy)*W.z;}
vec3 dn(sampler2D s,vec3 p,vec3 N,float k){ vec3 a=texture(s,p.zy).xyz*2.-1.,b=texture(s,p.xz).xyz*2.-1.,c=texture(s,p.xy).xyz*2.-1.; return (vec3(0,a.y,a.x)*W.x+vec3(b.x,0,b.y)*W.y+vec3(c.xy,0)*W.z)*k; }
float lum(vec3 c){return dot(c,vec3(.25,.6,.15));}
void main(){
 vec4 g=texture(gP,t); if(g.a<.5) discard; vec3 P=g.xyz; vec4 gn=texture(gN,t); vec3 N=normalize(gn.xyz); int K=int(gn.w+.5); vec4 gs=texture(gS,t); float cv=gs.z; int part=int(gs.w+.5); float ao=texture(gA,t).r;
 vec3 Tx=normalize(texture(gT,t).xyz); vec3 Bx=normalize(cross(N,Tx)*texture(gT,t).w); W=pow(abs(N),vec3(5.)); W/=W.x+W.y+W.z;
 vec3 src=pow(texture(SD,gs.xy).rgb,vec3(2.2)), sb=pow(textureLod(SD,gs.xy,3.).rgb,vec3(2.2)); float L=lum(src),Lb=lum(sb)+.004; if(part==HELM&&P.z>.03&&sb.b>1.08*sb.r){ L=.07; Lb=.07; }
 float n1=fbm(P*9.),n2=fbm(P*31.+7.),n3=fbm(P*3.2+3.),nf=vn(P*420.);
 int mat=0; float emi=0.; // 0 steel 1 mail 2 cloth 3 leather 4 bone 5 brass
 if(K==0){ vec3 s2=mix(src,sb,.6); float sat=(s2.r-s2.b)/max(s2.r,1e-4);
   if(s2.r>2.1*max(s2.g,s2.b)&&s2.r>.012) mat=2;
   else if((part==FORE_R||part==FORE_L)&&sat>.42&&lum(s2)>.02) mat=1;
   else if((part==ARM_R||part==ARM_L)&&P.y<1.243+(n2-.5)*.004) mat=1;
   else if(part==TORSO&&P.y>1.36&&P.y<1.50&&P.z>.085&&min(length(P.xy-BR1),length(P.xy-BR2))<.040&&sat>.16) mat=5;
   if(part==HELM&&P.z>.05&&src.b>1.35*src.r&&src.b>.10&&abs(P.y-EY1.y)<.032) emi=1.;
   if(part==TORSO&&mat==2&&!(P.y>1.26||(abs(P.x)<.17&&P.y>.80&&P.y<1.10))) mat=0;
   if(part==TABF||part==TABR) mat=2;
   if(part==TORSO&&mat!=5){ if(P.z<-.075&&P.y>1.335&&P.y<1.60) mat=2; else if(P.z<-.075&&P.y<=1.335&&P.y>1.12) mat=0; else if(P.z>=-.075&&P.y>1.478) mat=length(P.xz-vec2(-.003,-.030))<.104?1:2; }
   if(part==TORSO&&MAILZONE) mat=1;
 } else mat=K==1?0:K==2?1:K==3?2:3;
 vec3 A=vec3(.2),dN=vec3(0); float R=.5,M=0.; float up=clamp(N.y*.5+.5,0.,1.); float low=smoothstep(.55,.02,P.y);
 if(mat==0||mat==5){
   vec4 sk=tri(sK,P*3.1); vec4 sk2=tri(sK,P.zxy*7.7); float rt=lum(tri(rD,P*1.3).rgb), rr=tri(rR,P*1.3).r;
   float rel=clamp(L/Lb,.6,1.12); float srcv=clamp(pow(Lb/.10,.33),.55,1.35);
   vec3 st=mat==5?vec3(.40,.265,.105):vec3(.205,.212,.226); st*=mix(.86,1.10,n2)*mix(.92,1.05,n1)*mix(1.,srcv,.50)*mix(1.,rel,.7); R=mix(.38,.54,n2*.45+rr*.55); M=1.;
   float sc=sk.r*.75+sk2.r*.45; st=mix(st,vec3(.50,.50,.51)*(mat==5?vec3(1.1,.8,.4):vec3(1.)),clamp(sc,0.,1.)*.55); R=mix(R,.30,sc*.45);
   float cav=1.-smoothstep(.18,.80,ao+(n2-.5)*.25); cav=max(cav,smoothstep(.10,.42,-cv+(n2-.5)*.2)*.8);
   float ew=smoothstep(.34,.80,cv*1.05+(n2-.5)*1.1+(n1-.5)*.4+(nf-.5)*.25); st=mix(st,mat==5?vec3(.70,.48,.20):vec3(.52,.515,.51),ew*.70); R=mix(R,.27,ew*.6);
   st=mix(st,st*vec3(.30,.27,.24),cav*.85); R=mix(R,.78,cav*.7); M=mix(M,.62,cav*.55);
   float ru=smoothstep(.57,.80,n3*.42+n1*.28+n2*.42+cav*.26+low*.12-ew*.30-.03); ru*=mat==5?.25:.80; vec3 rc=mix(vec3(.050,.024,.014),vec3(.135,.058,.026),rt*2.2)*mix(.7,1.2,nf); st=mix(st,rc,ru*.88); M=mix(M,.12,ru); R=mix(R,.88,ru);
   float dust=smoothstep(.55,1.,up)*smoothstep(.40,.70,n1)*.14+low*smoothstep(.35,.65,n2)*.50; st=mix(st,vec3(.080,.073,.065),dust); M*=1.-dust*.8; R=mix(R,.9,dust);
   A=st; dN=dn(rN,P*1.3,N,.22+ru*.8)+dn(sN_,P*3.1,N,.75);
 } else if(mat==1){ vec3 q=P*13.5; vec4 h=tri(mN,q); float hh=tri(sM_,q).r; A=mix(vec3(.012),vec3(.24,.235,.23),smoothstep(.05,.7,hh))*mix(.6,1.1,n1); M=smoothstep(.1,.5,hh)*.95; R=mix(.75,.42,hh); dN=dn(mN,q,N,.9); float ru=smoothstep(.5,.75,n1*.6+n2*.4); A=mix(A,vec3(.10,.045,.02)*hh,ru*.6); M*=1.-ru*.5; A*=mix(.35,1.,ao);
 } else if(mat==2){ vec3 q=P*7.2; float w=lum(tri(cD,q).rgb); A=vec3(.092,.0088,.0098)*mix(.60,1.30,n1)*mix(.50,1.55,w*1.5); float hm=(part==TABF||part==TABR)?smoothstep(.95,.42,P.y):0.; A=mix(A,vec3(.040,.027,.023)*mix(.7,1.4,w*1.5),smoothstep(.45,.75,n3*.5+n2*.5)*.40+hm*.55*smoothstep(.2,.7,n2)); A*=mix(.30,1.,ao)*mix(1.,clamp(L/Lb,.6,1.),.6); R=.94; float e_=.0025; dN=dn(cN,q,N,.95)-vec3(fbm(P*24.+vec3(e_,0,0)*24.)-n2*0.-fbm(P*24.-vec3(e_,0,0)*24.),0.,0.)*3.;
 } else if(mat==3){ vec3 q=P*5.; A=vec3(.024,.0165,.0125)*mix(.6,1.4,clamp(lum(tri(lD,q).rgb)*3.,0.,1.))*mix(.4,1.,ao); R=mix(.50,.75,tri(lR,q).r); dN=dn(lN,q,N,.9); A=mix(A,A*1.8,smoothstep(.3,.7,cv));
 } else { float w=lum(tri(rD,P*2.7).rgb); A=vec3(.300,.245,.165)*mix(.62,1.08,n1)*mix(1.,clamp(L/Lb,.5,1.1),.7)*mix(1.,clamp(pow(Lb/.16,.5),.45,1.2),.7); A=mix(A,vec3(.070,.042,.022),smoothstep(.40,.70,n2*.6+n1*.4)*.60); A*=mix(.22,1.,smoothstep(.1,.8,ao)); R=.68; dN=dn(rN,P*2.7,N,.5); }
 vec2 e1=(P.xy-EY1.xy)*vec2(1.,1.75),e2=(P.xy-EY2.xy)*vec2(1.,1.75); e1.y+=e1.x*.35; e2.y-=e2.x*.35; float ed=min(length(e1),length(e2)); bool face=part==HELM&&P.z>.05;
 if(face){ float k_=smoothstep(.040,.026,ed); A=mix(A,vec3(.004),k_); R=mix(R,.9,k_); M*=1.-k_; dN*=1.-.8*k_; } float core=face?exp(-pow(ed/.0085,2.)):0., halo=face?exp(-pow(ed/.019,2.)):0.;
 vec3 n=normalize(N+dN-N*dot(dN,N)); vec3 tn=normalize(vec3(dot(n,Tx),dot(n,Bx),max(dot(n,N),.15)));
 oA=vec4(pow(clamp(A,0.,1.),vec3(1./2.2)),1); oM=vec4(mix(.25,1.,ao),clamp(R,.05,1.),clamp(M,0.,1.),1); oN=vec4(tn*.5+.5,1); oE=vec4(pow(clamp(core*vec3(.72,.93,1.)+halo*vec3(.030,.16,.36)*(emi>.5?1.:.45),0.,1.),vec3(1./2.2)),1);
}'''
FS_CAPE='''#version 330
in vec2 t; layout(location=0) out vec4 oA; layout(location=1) out vec4 oM; layout(location=2) out vec4 oN;
uniform sampler2D gP,gN,gS,gT,gA; uniform sampler2D cD,cN,cR,rD,AL,EM;
'''+NOISE+'''
float lum(vec3 c){return dot(c,vec3(.25,.6,.15));}
void main(){ vec4 g=texture(gP,t); vec3 P=g.xyz; float fold=texture(gS,t).z; float ao=texture(gA,t).r; vec2 q=vec2(t.x*.80,t.y*1.50)*4.6; float al=texture(AL,t).r, ed=texture(AL,t).g; float em=texture(EM,t).r;
 float n1=fbm(vec3(t.x*5.,t.y*9.,1.)),n2=fbm(vec3(t.x*34.,t.y*50.,4.)),st=fbm(vec3(t.x*38.,t.y*3.5,9.)),big=fbm(vec3(t.x*2.2,t.y*3.4,2.)); float w=lum(texture(cD,q).rgb), w2=lum(texture(cD,q*.31+.3).rgb);
 vec3 A=vec3(.092,.0088,.0098)*mix(.60,1.30,n1)*mix(.50,1.55,w*1.5)*mix(.80,1.15,w2*1.6);
 float hem=smoothstep(.45,1.,t.y); A=mix(A,vec3(.030,.020,.018)*mix(.7,1.4,w*1.5),clamp(hem*.60*smoothstep(.25,.65,st)+hem*hem*.35,0.,1.)); // soot rising from the hem
 A=mix(A,vec3(.095,.082,.070)*mix(.6,1.3,w*1.5),smoothstep(.55,.80,n2*.5+st*.5)*hem*.28);                                             // ash and dust
 A=mix(A,vec3(.022,.009,.009),smoothstep(.50,.78,big*.5+n2*.5)*.45);                                                                 // old stains
 float wear=smoothstep(.36,.60,n2*.55+n1*.45); vec3 gold=vec3(.40,.275,.115)*mix(.55,1.25,w*1.5); A=mix(A,mix(gold,A,.15),em*wear*.92);
 A*=mix(.62,1.16,smoothstep(-1.,1.,fold)); A=mix(A,A*vec3(.35,.30,.30),(1.-ed)*.75);
 vec3 nn=texture(cN,q).xyz*2.-1.; nn.xy*=.75; vec3 n2_=texture(cN,q*.21+.7).xyz*2.-1.; nn.xy+=n2_.xy*.35; float e=.0016; float bx=fbm(vec3((t.x+e)*9.,t.y*4.,6.))-fbm(vec3((t.x-e)*9.,t.y*4.,6.)), by=fbm(vec3(t.x*9.,(t.y+e)*4.,6.))-fbm(vec3(t.x*9.,(t.y-e)*4.,6.)); nn.xy+=vec2(-bx,by)*5.; nn=normalize(nn);
 oA=vec4(pow(clamp(A,0.,1.),vec3(1./2.2)),al); oM=vec4(mix(.55,1.,smoothstep(-1.,.6,fold)),mix(.93,.72,em*wear),em*wear*.25,1); oN=vec4(nn*.5+.5,1); }'''
@functools.lru_cache(1)
def cape_masks(w=1024,h=2048,seed=11):
    """alpha (ragged hem, rips, moth holes), edge distance, emblem"""
    from PIL import Image,ImageDraw,ImageFilter
    from scipy.ndimage import distance_transform_edt,gaussian_filter,gaussian_filter1d
    r=np.random.default_rng(seed); u=(np.arange(w)+.5)/w; v=(np.arange(h)+.5)/h; U,V=np.meshgrid(u,v)
    def fb(sx,sy,o=4):
        a=np.zeros((h,w)); k=1.
        for i in range(o): g=gaussian_filter(r.standard_normal((h//4,w//4)),(max(sy*h/4/2**i,.6),max(sx*w/4/2**i,.6))); g/=g.std(); a+=k*np.kron(g,np.ones((4,4))); k*=.55
        return gaussian_filter(a/a.std(),2)
    Uw=U+.0065*fb(.02,.03)+.0015*fb(.004,.006,2); fr=fb(.0022,.02,2)*.006
    lim=np.full(w,.0); x=0.; tips=[]
    while x<1.02: wd=r.uniform(.028,.085); tips.append((x+wd/2,wd,r.uniform(.0,1.))); x+=wd*r.uniform(.72,1.)
    H=np.full((h,w),.765)+.012*fb(.05,.5,2)
    for c,wd,l in tips:
        L=.03+.205*l**1.8; b=.765+.035*r.random(); k=np.clip(1-np.abs(Uw-c)/(wd*.62),0,1); H=np.maximum(H,np.where(k>0,b+L*k**.62,0))
    A=V+fr*2<np.minimum(H,.985)
    for _ in range(6):                                    # long rips
        c=r.uniform(.06,.94); top=r.uniform(.50,.72); wd=r.uniform(.004,.013); k=np.clip((V-top)/(.86-top),0,1); A&=~((np.abs(Uw-c-.02*(V-top)*r.choice([-1,1]))<wd*k**.8)&(V>top))
    for _ in range(16):                                   # moth and spark holes
        c,cv,rr=r.uniform(.05,.95),r.uniform(.42,.84),r.uniform(.0025,.0095); A&=~(np.hypot((Uw-c)/1.,(V-cv+fr*.5)*1.9)<rr*(1+.35*fb(.01,.01,1)*0+.3*np.sin(9*np.arctan2(V-cv,U-c)+c*20)))
    side=.008+.010*np.clip(fb(.5,.012,3),-.4,3)*np.clip((V-.10)*1.6,0,1); A&=(U>side+.5*fr)&(U<1-side[::-1][::-1]*1.1+.5*fr)
    from scipy.ndimage import label
    lb,n=label(A); A=lb==np.bincount(lb[A]).argmax(); d=distance_transform_edt(A)
    al=np.clip(gaussian_filter(A.astype(float),.8)*1.0,0,1); ed=np.clip(d/(.012*w),0,1)*.7+.3*np.clip(d/(.035*w),0,1)
    # emblem: the Oathflame - a sword point-down through a broken eclipse ring, flames rising from the guard
    S_=3; E=Image.new('L',(600*S_,600*S_),0); D=ImageDraw.Draw(E); p=lambda x,y:((300+x)*S_,(300+y)*S_)
    D.ellipse((*p(-205,-205),*p(205,205)),fill=255); D.ellipse((*p(-186,-186),*p(186,186)),fill=0); D.ellipse((*p(-172,-172),*p(172,172)),fill=255); D.ellipse((*p(-166,-166),*p(166,166)),fill=0)
    for k in range(24):
        a=k*math.pi/12; q=lambda r_,b:p(r_*math.sin(b),-r_*math.cos(b)); 
        if k%2==0: D.polygon([q(214,a-.035),q(252 if k%4==0 else 236,a),q(214,a+.035)],fill=255)
    D.rectangle((*p(-24,-215),*p(24,-160)),fill=0); D.rectangle((*p(-34,160),*p(34,215)),fill=0)
    def tongue(pts,n=60):                                 # closed smooth outline through control points (Catmull-Rom)
        q=np.array(pts,float); o=[]
        for i in range(len(q)):
            a_,b_,c_,d_=q[i-1],q[i],q[(i+1)%len(q)],q[(i+2)%len(q)]
            for t in np.linspace(0,1,n,endpoint=False): o.append(.5*((2*b_)+(c_-a_)*t+(2*a_-5*b_+4*c_-d_)*t*t+(3*b_-a_-3*c_+d_)*t**3))
        return [p(*v) for v in o]
    def flame(k,f): D.polygon(tongue([(x*k,y*k+18*(1-k)) for x,y in [(0,-150),(18,-104),(48,-70),(56,-98),(82,-52),(88,2),(66,52),(30,82),(0,90),(-30,82),(-66,52),(-88,2),(-82,-52),(-50,-88),(-44,-62),(-16,-100)]]),fill=f)
    flame(1.,255); flame(.80,0); flame(.60,255)
    def sword(g,f): D.polygon([p(-13-g,-92),p(13+g,-92),p(10+g,150),p(0,214+2*g),p(-10-g,150)],fill=f); D.polygon([p(-74-g,-96-g),p(74+g,-96-g),p(74+g,-80+g),p(-74-g,-80+g)],fill=f); D.rectangle((*p(-7-g,-158-g),*p(7+g,-92)),fill=f); D.ellipse((*p(-15-g,-186-g),*p(15+g,-156+g)),fill=f)
    sword(9,0); sword(0,255); D.line([p(0,-72),p(0,140)],fill=0,width=4*S_)
    ew,eh=int(.50*w),int(.232*h); e=np.asarray(E.resize((ew,eh),Image.LANCZOS),float)/255; EM=np.zeros((h,w)); cy=int(.355*h); cx=w//2; EM[cy-eh//2:cy-eh//2+eh,cx-ew//2:cx-ew//2+ew]=e
    return al,ed,EM
def cape_visible(c):
    """triangles that contain at least one opaque texel"""
    al=cape_masks()[0]; h,w=al.shape; from scipy.ndimage import maximum_filter; a=maximum_filter(al,(9,9))[::4,::4]>.3; h,w=a.shape; U=c['UV'][c['T']]; r_=np.random.default_rng(1).dirichlet((.6,.6,.6),60); p=np.einsum('kj,tjc->tkc',r_,U); return a[np.clip((p[...,1]*h).astype(int),0,h-1),np.clip((p[...,0]*w).astype(int),0,w-1)].any(1)
def bake(m,c):
    """m: atlased body, c: cape. Writes textures to WORK/tex, returns nothing"""
    import moderngl; from PIL import Image
    from scipy.ndimage import distance_transform_edt
    C=moderngl.create_standalone_context(); td=WORK+'/tex'; os.makedirs(td,exist_ok=True)
    def tx(a,rep=True,comp=None):
        if isinstance(a,str): a=np.asarray(Image.open(a).convert('RGB'))
        if a.dtype!=np.uint8: a=np.clip(a*255+.5,0,255).astype('u1')
        if a.ndim==2: a=np.repeat(a[...,None],3,2)
        a=np.ascontiguousarray(a); t=C.texture((a.shape[1],a.shape[0]),a.shape[2],a.tobytes(),alignment=1); t.build_mipmaps(); t.anisotropy=8; t.repeat_x=t.repeat_y=rep; return t
    g=Glb(SRC); 
    for i,n in enumerate(('diffuse','orm','normal')): open(f'{td}/src_{n}.jpg','wb').write(g.image(i)[0])
    sc,dent,pit=tile_scratch(); mh=tile_mail(); nrm=lambda h,s:height_normal(h,s)*.5+.5
    T_=dict(SD=tx(td+'/src_diffuse.jpg'),SO=tx(td+'/src_orm.jpg'),rD=tx(TEX+'/rust_coarse_01_Diffuse.jpg'),rN=tx(TEX+'/rust_coarse_01_nor_gl.jpg'),rR=tx(TEX+'/rust_coarse_01_Rough.jpg'),lD=tx(TEX+'/fabric_leather_02_Diffuse.jpg'),lN=tx(TEX+'/fabric_leather_02_nor_gl.jpg'),lR=tx(TEX+'/fabric_leather_02_Rough.jpg'),
        cD=tx(TEX+'/rough_linen_Diffuse.jpg'),cN=tx(TEX+'/rough_linen_nor_gl.jpg'),cR=tx(TEX+'/rough_linen_Rough.jpg'),sK=tx(sc),sN_=tx(nrm(-sc*1.0+dent*.35-pit*.7,1.6)),mN=tx(nrm(mh,5.)),sM_=tx(mh))
    # ambient occlusion geometry: everything except the cape
    ov=C.buffer(m['P'].astype('f4').tobytes()); oi=C.buffer(m['T'].astype('u4').tobytes()); ps=C.program('#version 330\nuniform mat4 L; in vec3 p; void main(){gl_Position=L*vec4(p,1);}','#version 330\nvoid main(){}'); ova=C.vertex_array(ps,[(ov,'3f','p')],oi)
    quad=C.buffer(np.array([-1,-1,3,-1,-1,3],'f4').tobytes())
    def run(q,W,Hh,uv,extra,fs,texs,nout,outs):
        """rasterise mesh q in UV space, gather AO, run the material shader"""
        gt=[C.texture((W,Hh),4,dtype='f4') for _ in range(4)]; 
        for t in gt: t.filter=(moderngl.NEAREST,moderngl.NEAREST)
        fb=C.framebuffer(gt); fb.use(); fb.clear(); C.disable(moderngl.DEPTH_TEST|moderngl.CULL_FACE); C.disable(moderngl.BLEND)
        pg=C.program('#version 330\nin vec3 p,n; in vec2 uv; in vec4 s; in float k; out vec3 P,N; out vec4 S; flat out float K; out vec2 U; void main(){P=p;N=n;S=s;K=k;U=uv;gl_Position=vec4(uv*2.-1.,0,1);}',
            '#version 330\nin vec3 P,N; in vec4 S; flat in float K; in vec2 U; layout(location=0) out vec4 a; layout(location=1) out vec4 b; layout(location=2) out vec4 c; layout(location=3) out vec4 d; void main(){ vec3 n=normalize(N); vec3 Tx=dFdx(P), Ty=-dFdy(P); vec3 T=normalize(Tx-n*dot(n,Tx)); float w=dot(cross(n,T),Ty)<0.?-1.:1.; a=vec4(P,1); b=vec4(n,K); c=S; d=vec4(T,w);}')
        vb=C.buffer(np.hstack([q['P'],q['N'],uv,extra]).astype('f4').tobytes()); va=C.vertex_array(pg,[(vb,'3f 3f 2f 4f 1f','p','n','uv','s','k')],C.buffer(q['T'].astype('u4').tobytes())); va.render()
        sm=C.depth_texture((2048,2048)); sm.compare_func='<='; sf=C.framebuffer(depth_attachment=sm); at=C.texture((W,Hh),1,dtype='f4'); at.filter=(moderngl.NEAREST,)*2; af=C.framebuffer([at]); af.use(); af.clear()
        pa=C.program(VS_,'#version 330\nin vec2 t; out vec4 o; uniform sampler2D gP,gN; uniform sampler2DShadow S; uniform mat4 L; uniform vec3 D; void main(){vec4 g=texture(gP,t); if(g.a<.5) discard; vec3 n=normalize(texture(gN,t).xyz); float c=dot(n,D); if(c<=0.02) discard; vec4 q=L*vec4(g.xyz+n*.004+D*.004,1); vec3 r=q.xyz*.5+.5; o=vec4(texture(S,vec3(r.xy,r.z-.0004))*c,0,0,0);}'); qa=C.vertex_array(pa,[(quad,'2f','q')])
        ND=220
        for i in range(ND):
            y=1-2*(i+.5)/ND; ph=i*2.39996; r_=math.sqrt(1-y*y); D=np.array([math.cos(ph)*r_,y,math.sin(ph)*r_]); up=np.array([0,1.,0]) if abs(y)<.95 else np.array([1.,0,0]); s_=np.cross(up,D); s_/=np.linalg.norm(s_); u_=np.cross(D,s_); cc=np.array([0,.91,0]); V=np.eye(4); V[0,:3]=s_/1.15; V[1,:3]=u_/1.15; V[2,:3]=-D/1.4; V[:3,3]=-V[:3,:3]@cc
            sf.use(); sf.clear(depth=1.); C.enable(moderngl.DEPTH_TEST); C.disable(moderngl.BLEND); ps['L'].write(V.T.astype('f4').tobytes()); ova.render()
            af.use(); C.disable(moderngl.DEPTH_TEST); C.enable(moderngl.BLEND); C.blend_func=moderngl.ONE,moderngl.ONE; gt[0].use(0); gt[1].use(1); sm.use(2); pa['gP'].value=0; pa['gN'].value=1; pa['S'].value=2; pa['L'].write(V.T.astype('f4').tobytes()); pa['D'].value=tuple(D); qa.render()
        C.disable(moderngl.BLEND); a=np.frombuffer(at.read(),'f4').reshape(Hh,W)/(ND/4); a=np.clip(a,0,1)**.85; at.write(np.ascontiguousarray(a.astype('f4')).tobytes())
        ot=[C.texture((W,Hh),4) for _ in range(nout)]; of=C.framebuffer(ot); of.use(); of.clear(); pm=C.program(VS_,fs); un=0
        for nme,tt in {**dict(gP=gt[0],gN=gt[1],gS=gt[2],gT=gt[3],gA=at),**texs}.items():
            if nme in pm: tt.use(un); pm[nme].value=un; un+=1
        C.vertex_array(pm,[(quad,'2f','q')]).render(); R_=[np.frombuffer(t.read(),'u1').reshape(Hh,W,4).copy() for t in ot]; mask=np.frombuffer(gt[0].read(),'f4').reshape(Hh,W,4)[...,3]>.5; 
        for t in gt+ot+[sm,at]: t.release()
        return R_,mask
    names=PARTS; idx={n:i for i,n in enumerate(names)}; f3=lambda p:'vec3(%.4f,%.4f,%.4f)'%tuple(p); fs=FS_BODY.replace('uniform sampler2D gP','uniform sampler2D sN_,sM_; uniform sampler2D gP',1)
    ky=[fin((0,y,0))[1] for y in (-.335,-.405)]
    for k,v in dict(ARM_R=idx['arm_r'],ARM_L=idx['arm_l'],FORE_R=idx['fore_r'],FORE_L=idx['fore_l'],TORSO=idx['torso'],HELM=idx['helm'],TABF=idx['tabf'],TABR=idx['tabr']).items(): fs=fs.replace(k,str(v))
    zb=fin((0,0,-.045))[2]; fs=fs.replace('MAILZONE',f'(P.y<{ky[0]:.4f}+(n2-.5)*.012&&P.y>{ky[1]:.4f}+(n2-.5)*.012&&P.z<{zb:.4f})').replace('BR1','vec2(%.4f,%.4f)'%tuple(fin((-.055,.555,0))[:2])).replace('BR2','vec2(%.4f,%.4f)'%tuple(fin((.200,.558,0))[:2])).replace('EY1',f3(EYES[0])).replace('EY2',f3(EYES[1]))
    cv=curvature(m['P'],m['T']); ex=np.column_stack([m['SU'],cv,m['pid'],m['K']]); R_,mask=run(m,RES,RES,m['UV'],ex,fs,T_,4,None)
    ii=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    for nme,a,fill in zip(('albedo','orm','normal','emis'),R_,((0,0,0),(255,255,0),(128,128,255),(0,0,0))):
        a=a[...,:3][ii[0],ii[1]]; im=Image.fromarray(a)
        if OUTRES!=RES: im=im.resize((OUTRES,OUTRES),Image.BOX)
        if nme=='emis': im=im.resize((1024,1024),Image.BOX)
        im.save(f'{td}/body_{nme}.jpg',quality=93 if nme!='emis' else 90,subsampling=0 if nme!='emis' else 2)
    al,ed,EM=cape_masks(); T_['AL']=tx(np.dstack([al,ed,ed]),False); T_['EM']=tx(EM,False); n=len(c['P']); fold=c['fold']
    R_,_=run(c,1024,2048,c['UV'],np.column_stack([c['UV'],fold,np.zeros(n),np.zeros(n)]),FS_CAPE,T_,3,None)
    a=R_[0].copy(); a[...,3]=(al*255+.5).astype('u1'); A=al>.35; ii=distance_transform_edt(~A,return_distances=False,return_indices=True); a[...,:3]=a[...,:3][ii[0],ii[1]]
    Image.fromarray(a).save(f'{td}/cape_albedo.png',optimize=True); Image.fromarray(R_[1][...,:3]).save(f'{td}/cape_orm.jpg',quality=90); Image.fromarray(R_[2][...,:3]).save(f'{td}/cape_normal.jpg',quality=92,subsampling=0); C.release()
EYES=[(-.0365,1.6515,.125),(.0425,1.6525,.125)]   # final space, on the visor
PARTS=[]

# ---------------------------------------------------------------- 6. meta + export
def fit_capsules(P,N,A0,mirror_x,free=None):
    """least-absolute fit of a union of capsules to surface points. A0 rows = ax,ay,az,bx,by,bz,r (x measured from the midline). mirror_x[i]: capsule i exists on both sides;
    a capsule with ax=-bx (mirror_x False) is kept symmetric. Points behind the body count double (the cape lies there)."""
    from scipy.optimize import minimize
    A0=np.asarray(A0,float); w=1+1.2*(N[:,2]<-.5); mir=np.asarray(mirror_x)
    def build(v):
        A=v.reshape(-1,7).copy(); k=~mir; m=(np.abs(A[:,0])+np.abs(A[:,3]))/2; A[k,0]=-m[k]; A[k,3]=m[k]; e=(A[:,1]+A[:,4])/2; A[k,1]=A[k,4]=e[k]; e=(A[:,2]+A[:,5])/2; A[k,2]=A[k,5]=e[k]; F=A[mir].copy(); F[:,[0,3]]*=-1; return A,np.vstack([A,F])
    def sd(v):
        _,A=build(v); a,b,r_=A[:,:3],A[:,3:6],A[:,6]; d=b-a; t=np.clip(((P[:,None]-a)*d).sum(2)/np.maximum((d*d).sum(1),1e-9),0,1); return (np.linalg.norm(P[:,None]-(a+t[...,None]*d),axis=2)-r_).min(1)
    def loss(v): q=sd(v); return (w*(np.sqrt(q*q+4e-6)*np.where(q<0,1.5,1.))).mean()+.02*((v-A0.ravel())**2).sum()
    v=A0.ravel()
    for _ in range(2): v=minimize(loss,v,method='L-BFGS-B',options=dict(maxiter=60)).x
    q=sd(v); return build(v)[0],float(np.abs(q).mean())
def surf_points(b,sel,n=2200,seed=0):
    X=b['P'][b['T']]; X=X[sel(X.mean(1))]; c=np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]); ar=np.linalg.norm(c,axis=1); g=np.random.default_rng(seed); i=g.choice(len(X),n,p=ar/ar.sum()); r_=g.dirichlet((1,1,1),n); return np.einsum('nk,nkc->nc',r_,X[i]),c[i]/np.maximum(ar[i],1e-12)[:,None]
def hurtboxes(s,B):
    """capsules in bone-local space fitted to the visible vertices (cape and tabards excluded: cloth is never hit)"""
    P0,Q0=s.fk(); V={b['name']:b for b in B}; tor=V['torso']; H=[]; X2f=fin((X2/2,0,0))[0]
    def cap_(bone,P,axis='y',lo=.03,hi=.97,rq=.60,shrink=1.,ends=None):
        """axis-aligned (bone local) capsule: centre = mid extents of the slice, radius = rq quantile of the radial distance"""
        i=s.ix[bone]; L=R.from_quat(Q0[i]).inv().apply(P-P0[i]); k={'x':0,'y':1,'z':2}[axis]; o=[j for j in range(3) if j!=k]; a,b=np.quantile(L[:,k],[lo,hi]); m=(L[:,k]>a-1e-6)&(L[:,k]<b+1e-6); c=np.array([(np.quantile(L[m,j],.04)+np.quantile(L[m,j],.96))/2 for j in o]); rad=np.quantile(np.hypot(*(L[m][:,o]-c).T),rq)*shrink
        if ends: a,b=ends
        A=np.zeros(3); E=np.zeros(3); A[o]=c; E[o]=c; h=(a+b)/2; A[k]=min(a+rad,h); E[k]=max(b-rad,h); H.append(dict(bone=bone,a=[round(float(v),4) for v in A],b=[round(float(v),4) for v in E],r=round(float(rad),4)))
    T=tor['P']; x,y,z=T.T; core=abs(x-X2f)<.235
    cap_('Head',V['helm']['P'],rq=.62)
    Pt,Nt=surf_points(tor,lambda c:(c[:,1]>.80)&(c[:,1]<1.52)&(abs(c[:,0]-X2f)<.25)&~((c[:,1]<.88)&(abs(c[:,0]-X2f)<.06))); Pt[:,0]-=X2f
    A,err=fit_capsules(Pt,Nt,[[.09,1.26,-.02,.09,1.36,-.03,.135],[-.10,1.43,-.05,.10,1.43,-.05,.095],[-.08,1.03,-.01,.08,1.03,-.01,.125],[-.09,.92,-.02,.09,.92,-.02,.13],[-.08,1.16,-.01,.08,1.16,-.01,.13]],[True,False,False,False,False]); print('torso capsules: mean surface error %.1f mm'%(err*1000)); print(np.round(A,3).tolist())
    def glob(bone,a,b,r_): i=s.ix[bone]; iq=R.from_quat(Q0[i]).inv(); f=lambda p:[round(float(v),4) for v in iq.apply(np.asarray(p,float)+[X2f,0,0]-P0[i])]; H.append(dict(bone=bone,a=f(a),b=f(b),r=round(float(r_),4)))
    for sg in (1,-1): glob('spine_03',A[0,:3]*[sg,1,1],A[0,3:6]*[sg,1,1],A[0,6])
    glob('spine_03',A[1,:3],A[1,3:6],A[1,6]); glob('spine_01',A[2,:3],A[2,3:6],A[2,6]); glob('pelvis',A[3,:3],A[3,3:6],A[3,6]); glob('spine_02',A[4,:3],A[4,3:6],A[4,6])
    for t in 'lr':
        cap_('pauldron_'+t,V['paul_'+t]['P'][V['paul_'+t]['P'][:,1]<1.50],rq=.42)
        cap_('upperarm_'+t,V['arm_'+t]['P'],rq=.66); cap_('lowerarm_'+t,np.vstack([V['fore_'+t]['P'],V['cuff_'+t]['P']]),rq=.60,lo=.06); cap_('hand_'+t,V['hand_'+t]['P'],rq=.90)
        sg=1 if t=='l' else -1
        for bone,lo,hi,A0 in (('thigh_'+t,.52,.88,[.115,.84,-.03,.135,.58,-.02,.10]),('calf_'+t,.13,.50,[.14,.44,-.03,.16,.18,-.05,.075])):
            Pt,Nt=surf_points(tor,lambda c:(c[:,1]>lo)&(c[:,1]<hi)&((c[:,0]-X2f)*sg>.03)); Pt[:,0]=(Pt[:,0]-X2f)*sg; A,err=fit_capsules(Pt,Nt,[A0],[True]); print(bone,'%.1f mm'%(err*1000)); glob(bone,A[0,:3]*[sg,1,1],A[0,3:6]*[sg,1,1],A[0,6])
        cap_('foot_'+t,V['foot_'+t]['P'],rq=.50)
        cap_('knee_'+t,V['knee_'+t]['P'],rq=.62)
    return H
def shield_mounts(s):
    """where a shield (frame: strap at the origin, hand grip at (-.19,0,-.055), forearm along -X, face +Z) sits on this body: on the forearm (relative to shield_l) and slung on the back (relative to spine_03)"""
    P,Q=s.fk(); i=s.ix['lowerarm_l']; iq=R.from_quat(Q[i]).inv(); grip=iq.apply(P[s.ix['weapon_l']]-P[i]); q=R.from_euler('z',-11.5,degrees=True)*R.from_matrix([[0,0,-1.],[-1,0,0],[0,1,0]]); p=grip-q.apply([-.19,0,-.055])+[-.003,0,0]; f=lambda q,p:dict(q=[round(float(v),5) for v in q.as_quat()],p=[round(float(v),4) for v in p])
    j=s.ix['spine_03']; jq=R.from_quat(Q[j]).inv(); b=R.from_euler('yz',[180,-14],degrees=True); return f(q,p),f(jq*b,jq.apply(np.array([0,1.235,-.318])-P[j]))
def write_meta(s,chains,B):
    P0,Q0=s.fk(); h=s.ix['Head']; iq=R.from_quat(Q0[h]).inv(); eye=lambda e:[round(float(v),4) for v in iq.apply(np.array(e)-P0[h])]; ph=float(P0[s.ix['pelvis'],1]); w=s.t[s.ix['weapon_r']]
    sa,sb=shield_mounts(s)
    d=dict(name='player',height=H,pelvis_h=round(ph,4),motion_scale=round(ph/.917,4),hurtboxes=hurtboxes(s,B),chains=[list(c) for c in chains],shield_arm=sa,shield_back=sb,springs=dict(stiffness=1.6,drag=.6,gravity=3.,radius=.07,collider_scale=1.05),eye_bone_offsets=dict(bone='Head',r=eye(EYES[0]),l=eye(EYES[1])),
        meshes=dict(body='armour, mail, hands, tabards (opaque)',cape='tattered cape (alpha scissor, double sided)'),
        notes='chains: cape_<0..4>_<0..4> (0 = his right edge, parent spine_03), cloth_0..2 = front tabard, cloth_3..5 = rear tabard (parent pelvis). Rest pose of the fingers is a closed fist round a 3 cm hilt; the weapon_r / weapon_l sockets run through the middle of that fist. '
              'pauldron_l/r (child of clavicle) and knee_l/r (child of thigh) are helper bones for the rigid shoulder and knee plates; leave them undriven (tested: extra rotation opens gaps). shield_arm / shield_back = placement of kshield relative to shield_l / spine_03.')
    json.dump(d,open(OUT+'/player.json','w'),indent=1); print('wrote player.json: pelvis_h',round(ph,4),'hurtboxes',len(d['hurtboxes']),'chains',len(chains)); return d
def main():
    import pickle
    geo='--geo' in sys.argv; s,chains,B,c=build_geo('--recut' in sys.argv); os.makedirs(OUT,exist_ok=True); write_meta(s,chains,B)
    if '--json' in sys.argv: return
    PARTS[:]=[b['name'] for b in B]; f=WORK+'/atlas.pkl'
    c['T']=c['T'][cape_visible(c)]; vote(B); m=atlas(B); td=WORK+'/tex'
    if not geo: bake(m,c)
    tex=[(open(f'{td}/{n}','rb').read(),'image/png' if n.endswith('png') else 'image/jpeg') for n in ('body_albedo.jpg','body_orm.jpg','body_normal.jpg','body_emis.jpg','cape_albedo.png','cape_orm.jpg','cape_normal.jpg')]
    mats=[dict(name='player_body',doubleSided=False,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1),metallicFactor=1.,roughnessFactor=1.),normalTexture=dict(index=2),occlusionTexture=dict(index=1),emissiveTexture=dict(index=3),emissiveFactor=[1.,1.,1.],extensions=dict(KHR_materials_emissive_strength=dict(emissiveStrength=5.))),
          dict(name='player_cape',doubleSided=True,alphaMode='MASK',alphaCutoff=.5,pbrMetallicRoughness=dict(baseColorTexture=dict(index=4),metallicRoughnessTexture=dict(index=5),metallicFactor=1.,roughnessFactor=1.),normalTexture=dict(index=6),occlusionTexture=dict(index=5))]
    prims=[dict(P=m['P'],N=m['N'],UV=m['UV'],I=m['T'],J=m['J'],W=m['Wt'],material=0,name='body'),dict(P=c['P'],N=c['N'],UV=c['UV'],I=c['T'],J=c['J'],W=c['Wt'],material=1,name='cape')]
    os.makedirs(OUT,exist_ok=True); save_character(OUT+'/player.glb',s,prims,images=tex,materials=mats)
    g=open(OUT+'/player.glb','rb').read(); print('wrote player.glb',round(len(g)/1e6,2),'MB tris',len(m['T'])+len(c['T']),'verts',len(m['P'])+len(c['P'])); pickle.dump((s,chains,B,c,m),open(WORK+'/built.pkl','wb')); return s,chains,B,c,m
if __name__=='__main__': main()
