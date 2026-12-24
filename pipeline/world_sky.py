"""Cloud picture of the sky: game/world/clouds.png, 1024 x 1024, tiling. R torn sheets, G billows (detail), B broad cover, A fine wisps along x. python pipeline/world_sky.py [preview.jpg]"""
import sys,os
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter
N=1024; rng=np.random.default_rng(7); H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','game','world','clouds.png')
yy,xx=np.mgrid[0:N,0:N].astype(np.float32)/N
def perlin(px,py,seed):
    r=np.random.default_rng(seed); a=r.random((py,px))*2*np.pi; gx,gy=np.cos(a),np.sin(a); X=xx*px; Y=yy*py; i=X.astype(int); j=Y.astype(int); u=X-i; v=Y-j; f=lambda t:t*t*t*(t*(t*6-15)+10); fu,fv=f(u),f(v)
    g=lambda di,dj:gx[(j+dj)%py,(i+di)%px]*(u-di)+gy[(j+dj)%py,(i+di)%px]*(v-dj)
    return ((g(0,0)*(1-fu)+g(1,0)*fu)*(1-fv)+(g(0,1)*(1-fu)+g(1,1)*fu)*fv)*1.41
def worley(n,seed):
    r=np.random.default_rng(seed); p=r.random((n,n,2)); X=xx*n; Y=yy*n; i=X.astype(int); j=Y.astype(int); d=np.full((N,N),9.0)
    for a in(-1,0,1):
        for b in(-1,0,1): q=p[(j+b)%n,(i+a)%n]; d=np.minimum(d,np.hypot(i+a+q[...,0]-X,j+b+q[...,1]-Y))
    return 1-np.clip(d,0,1)
def fbm(p0,o,seed,ax=1,gain=.5):
    s=0;w=0;g=1.0
    for k in range(o): s=s+perlin(p0*2**k,p0*ax*2**k,seed+k)*g; w+=g; g*=gain
    return s/w
def warp(a,dx,dy): return map_coordinates(a,[(yy+dy)*N%N,(xx+dx)*N%N],order=1,mode='grid-wrap')
def nrm(a,lo=1,hi=99): l,h=np.percentile(a,[lo,hi]); return np.clip((a-l)/(h-l),0,1)
bil=sum(worley(n,40+k)*g for k,(n,g) in enumerate([(10,.5),(21,.27),(43,.15),(88,.08)]))
broad=fbm(3,4,11)
sheet=nrm(fbm(5,7,3,gain=.56))*.55+nrm(bil)*.45
wx,wy=fbm(4,4,21)*.045,fbm(4,4,31)*.045
sheet=warp(sheet,wx,wy)
rid=1-np.abs(fbm(8,6,61,gain=.6))*2.2; torn=nrm(sheet)*.78+nrm(rid)*.22
wis=warp(1-np.abs(fbm(4,7,81,ax=4,gain=.62))*2.4,fbm(3,3,91)*.10,fbm(3,3,95)*.03)
im=np.stack([nrm(torn),nrm(warp(bil,wx*.6,wy*.6)),nrm(broad),nrm(wis,3,99.5)],-1)
Image.fromarray((im*255+.5).astype(np.uint8),'RGBA').save(H); print(H,os.path.getsize(H)//1024,'KB')
if len(sys.argv)>1: Image.fromarray((np.concatenate([np.concatenate([im[...,0],im[...,1]],1),np.concatenate([im[...,2],im[...,3]],1)],0)*255).astype(np.uint8)).resize((1200,1200)).save(sys.argv[1])
