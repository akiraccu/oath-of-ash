"""Helpers of world_build.py: lattice noise, masonry meshes with the kit's vertex format, binary export."""
import numpy as np, json, math
_T=np.random.default_rng(77).random((512,512)).astype('f4')*2-1
def _f(t): return t*t*t*(t*(t*6-15)+10)
def vnoise(x,z,s=0,y=None):
    """value noise -1..1 (C2), tables of 512"""
    x=np.asarray(x,float); z=np.asarray(z,float); x0=np.floor(x); z0=np.floor(z); u=_f(x-x0); w=_f(z-z0); ox=(s*71+13)%512; oz=(s*157+29)%512
    def lay(k):
        i=(x0.astype(np.int64)+ox+k*37)&511; j=(z0.astype(np.int64)+oz+k*101)&511; i1=(i+1)&511; j1=(j+1)&511
        a=_T[i,j]; b=_T[i1,j]; c=_T[i,j1]; d=_T[i1,j1]; p=a+(b-a)*u; return p+(c+(d-c)*u-p)*w
    if y is None: return lay(0)
    y=np.asarray(y,float); y0=np.floor(y); v=_f(y-y0); k=y0.astype(np.int64); p=lay(k); return p+(lay(k+1)-p)*v
def fbm(x,z,s=0,o=4,l=2.03,g=.5,y=None):
    a=1.;f=1.;t=0;n=0
    for i in range(o): t=t+a*vnoise(np.asarray(x)*f,np.asarray(z)*f,s+i*17,None if y is None else np.asarray(y)*f); n+=a; a*=g; f*=l
    return t/n
def S(a,b,x): t=np.clip((np.asarray(x,float)-a)/(b-a),0,1); return t*t*(3-2*t)
def rot(yaw=0,pitch=0,roll=0):
    y,p,r=np.radians([yaw,pitch,roll]); cy,sy,cp,sp,cr,sr=math.cos(y),math.sin(y),math.cos(p),math.sin(p),math.cos(r),math.sin(r)
    Y=np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]); X=np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]]); Z=np.array([[cr,-sr,0],[sr,cr,0],[0,0,1]]); return Y@X@Z
TILE=dict(wall=2.4,block=2.2,rubble=2.5,stone=2.,slab=4.,flag=2.4,cobble=2.4,cliff=4.,mud=2.,soil=3.,ash=2.,iron=1.,wood=2.,plank=2.,roof=3.,trim=2.)
class Geo:
    """merged masonry, one mesh per (material, cell)"""
    def __init__(s,cell=28.): s.b={}; s.cell=cell
    def add(s,mat,v,n,uv,col,f,cell=None):
        c=np.asarray(v).mean(0); key=(mat,)+(cell if cell else (int(c[0]//s.cell),int(c[2]//s.cell))); s.b.setdefault(key,[]).append((np.asarray(v,float),np.asarray(n,float),np.asarray(uv,float),np.asarray(col,float),np.asarray(f,int)))
    def mass(s,mat,size,xf=np.eye(4),step=.7,cham=.05,amp=.035,ao=1.1,wear=.5,seed=0,skip=(),shape=None,faces=None):
        """worn box, base centre at the origin. shape(p)->p deforms it (ramps, curves). skip: names of faces not needed (-y ...)"""
        sx,sy,sz=size; t=TILE.get(mat,2.); hs=np.array([sx/2,sy/2,sz/2])
        for ax,sg,nm in((0,1,'+x'),(0,-1,'-x'),(1,1,'+y'),(1,-1,'-y'),(2,1,'+z'),(2,-1,'-z')):
            if nm in skip or(nm=='-y' and '-y' not in(faces or())): continue
            u,w=[(2,1),(2,1),(0,2),(0,2),(0,1),(0,1)][ax*2]; L=[2*hs[u],2*hs[w]]; g=[]
            for q in L:
                m=max(1,int(round((q-2*cham)/step))); a=np.linspace(-q/2+cham,q/2-cham,m+1); g.append(np.concatenate(([-q/2],a,[q/2])))
            U,W=np.meshgrid(g[0],g[1],indexing='ij'); p=np.zeros(U.shape+(3,)); p[...,u]=U; p[...,w]=W; p[...,ax]=sg*hs[ax]
            edge=np.zeros(U.shape); edge[0,:]=edge[-1,:]=1; edge[:,0]=edge[:,-1]=1
            in_=np.ones(U.shape); p[...,ax]-=sg*cham*.8*edge; n=np.zeros_like(p); n[...,ax]=sg
            n[0,:,u]-=.75; n[-1,:,u]+=.75; n[:,0,w]-=.75; n[:,-1,w]+=.75; n/=np.linalg.norm(n,axis=-1,keepdims=True)
            p[...,1]+=hs[1]; uv=np.stack([(U+(37*ax if ax!=1 else 0)+seed*1.37),(-W-seed*.73)],-1)/t
            P=p.reshape(-1,3).copy(); N=n.reshape(-1,3)
            if shape is not None: P=shape(P)
            P0=P@xf[:3,:3].T+xf[:3,3]; d=amp*np.stack([vnoise(P0[:,0]*1.9,P0[:,2]*1.9,5+k,P0[:,1]*1.9)+.5*vnoise(P0[:,0]*4.7,P0[:,2]*4.7,9+k,P0[:,1]*4.7) for k in range(3)],-1); P0=P0+d
            if ax!=1: uv=np.stack([uv[...,0].ravel(),-P0[:,1]/t],-1) # courses stay level over neighbouring blocks
            else: uv=np.stack([P0[:,0],P0[:,2]],-1)/t
            y=P[:,1]; k=1-.45*np.exp(-y/ao)*(ax!=1); k*=.9+.1*vnoise(P0[:,0]*.7,P0[:,2]*.7,3,P0[:,1]*.7); col=np.stack([k,k*.985,k*.96,edge.ravel()*wear],-1); N=N@xf[:3,:3].T
            a,b=U.shape; i=np.arange((a-1)*(b-1)).reshape(a-1,b-1); i=(np.arange(a-1)[:,None]*b+np.arange(b-1)); q=np.stack([i,i+b,i+b+1,i+1],-1).reshape(-1,4); F=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
            c=np.cross(P0[F[0,1]]-P0[F[0,0]],P0[F[0,2]]-P0[F[0,0]])
            fn=N[F[:,0]].mean(0) if False else (xf[:3,:3]@np.eye(3)[ax]*sg)
            if np.dot(c,fn)>0: F=F[:,[0,2,1]] # Godot: clockwise front faces
            s.add(mat,P0,N,uv,col,F)
def tangents(v,n,uv,f):
    T=np.zeros_like(v); e1=v[f[:,1]]-v[f[:,0]]; e2=v[f[:,2]]-v[f[:,0]]; d1=uv[f[:,1]]-uv[f[:,0]]; d2=uv[f[:,2]]-uv[f[:,0]]; r=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1]; r=np.where(np.abs(r)<1e-9,1e-9,r)
    t=(e1*d2[:,1:2]-e2*d1[:,1:2])/r[:,None]; b=(e2*d1[:,0:1]-e1*d2[:,0:1])/r[:,None]; B=np.zeros_like(v)
    for k in range(3): np.add.at(T,f[:,k],t); np.add.at(B,f[:,k],b)
    T-=n*(T*n).sum(1,keepdims=True); T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9); w=np.where((np.cross(n,T)*B).sum(1)<0,-1.,1.) ; return np.concatenate([T,-w[:,None]],1) # uv.v runs down: binormal sign as Godot expects it
class Bin:
    def __init__(s): s.p=[]; s.o=0
    def put(s,a,ty='f4'):
        b=np.ascontiguousarray(np.asarray(a,ty)).tobytes(); r=[s.o,len(b)]; s.p.append(b); s.o+=len(b); return r
    def write(s,path): open(path,'wb').write(b''.join(s.p))
def normals(v,f):
    c=np.cross(v[f[:,2]]-v[f[:,0]],v[f[:,1]]-v[f[:,0]]); N=np.zeros_like(v)
    for k in range(3): np.add.at(N,f[:,k],c)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
