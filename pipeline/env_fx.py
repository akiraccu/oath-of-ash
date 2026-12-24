"""Utility textures: noises, masks, particle sprites, decals, slash gradient, fire/smoke flipbooks (own 2D fluid solver)."""
import numpy as np, sys, os
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.fft import dstn, idstn
from PIL import Image
OUT=os.path.dirname(os.path.abspath(__file__))+'/../game/tex/'
from env_synth import fbm, ss, h2n, blur, norm01
def sv(a,n): a=np.clip(a,0,1); Image.fromarray((a*255+.5).astype('u1')).save(OUT+n,**(dict(optimize=True) if n.endswith('png') else dict(quality=92)))
def warp(a,dx,dy): n=a.shape[0]; yy,xx=np.mgrid[0:n,0:n]; return map_coordinates(a,[yy+dy*n,xx+dx*n],order=1,mode='grid-wrap')
def worley(n,cells,seed,k=2):
    r=np.random.default_rng(seed); P=(np.stack(np.mgrid[0:cells,0:cells],-1)+r.random((cells,cells,2))); X=(np.arange(n)+.5)/n*cells; yy,xx=np.meshgrid(X,X,indexing='ij'); iy=yy.astype(int); ix=xx.astype(int); D=[]
    for a in(-1,0,1):
        for b in(-1,0,1): p=P[(iy+a)%cells,(ix+b)%cells]; D.append(np.hypot(p[...,0]-(iy+a)%cells+iy+a-yy,p[...,1]-(ix+b)%cells+ix+b-xx))
    D=np.sort(np.array(D),0); return D[:k]
def noises():
    n=512; A=norm01(fbm(n,1,4,7,.55),0,100); W=sum(.5**i*(1-np.clip(worley(n,6*2**i,10+i,1)[0],0,1)) for i in range(4)); W=norm01(W,.2,99.8); f=fbm(n,2,5,7,.55); Rg=norm01(1-np.abs(f-.5)*2,0,100)**2; H=norm01(fbm(n,3,64,3,.6),0,100)
    sv(np.stack([A,W,Rg,H],-1),'noise_rgba.png')
    n=1024; a=fbm(n,4,3,8,.55); b=fbm(n,5,3,8,.55); c=warp(fbm(n,6,4,8,.52),(a-.5)*.35,(b-.5)*.35); d=warp(c,(b-.5)*.18,(a-.5)*.18); sv(norm01(d,.5,99.5)**1.15,'smoke_tile.jpg')
    n=512; w=worley(n,7,21,2); a=fbm(n,22,5,4); b=fbm(n,23,5,4); e1=warp(w[1]-w[0],(a-.5)*.12,(b-.5)*.12); w=worley(n,9,24,2); e2=warp(w[1]-w[0],(b-.5)*.12,(a-.5)*.12); sv(np.clip(np.exp(-e1*9)*.75+np.exp(-e2*8)*.55,0,1)**1.3,'caustic.jpg')
    n=1024; m=fbm(n,31,6,8,.6); k=fbm(n,32,40,4,.6); sv(ss(.40,.62,m+(k-.5)*.25),'ash_mask.jpg')
    sv(np.stack([norm01(fbm(512,41+i,3,6,.55),1,99) for i in range(3)],-1),'macro.jpg')
    n=1024; r=np.random.default_rng(5); s=np.zeros((n,n)); 
    col=fbm(n,51,40,4,.6)[0]; col=ss(.48,.72,norm01(np.tile(col,(n,1)),0,100)); wob=fbm(n,52,6,5); s=warp(col,(wob-.5)*.03,0*wob)*(.35+.65*ss(.3,.7,fbm(n,53,4,5))); sv(gaussian_filter(s,(9,1),mode='wrap'),'streaks.jpg')
def sprites():
    n=256; y,x=np.mgrid[0:n,0:n]; u=(x+.5)/n*2-1; v=(y+.5)/n*2-1; r=np.hypot(u,v); W=np.ones_like(r)
    def rgba(a,c=1.): return np.stack([W*c,W*c,W*c,a],-1)
    sv(rgba(ss(1,.0,r)**1.6),'p_soft.png'); g=.9*np.exp(-(r/.10)**2)+.35*np.exp(-(r/.30)**2)+.55*np.exp(-np.abs(v)/.018)*np.exp(-np.abs(u)/.30)+.30*np.exp(-np.abs(u)/.014)*np.exp(-np.abs(v)/.20); sv(rgba(np.clip(g*ss(1,.7,r),0,1)),'p_glow.png')
    sv(rgba(np.exp(-(u/.22)**2*4)*ss(1,.2,np.abs(v))*ss(-1,.9,-v)*1.),'p_spark.png'); n=512; y,x=np.mgrid[0:n,0:n]; u=(x+.5)/n*2-1; v=(y+.5)/n*2-1; r=np.hypot(u,v); an=np.arctan2(v,u); q=np.stack([np.cos(an),np.sin(an)],-1); no=fbm(n,7,6,6); rr=r+(no-.5)*.10; sv(np.stack([np.ones_like(r)]*3+[np.exp(-((rr-.78)/.05)**2)+.4*ss(.35,.78,rr)*(rr<.78)*norm01(fbm(n,8,24,4),0,100)],-1),'p_ring.png')
    # ember + ash-flake sheets 4x4, 1024
    n=256; E=np.zeros((1024,1024,4)); A=np.zeros((1024,1024,4)); rng=np.random.default_rng(9); y,x=np.mgrid[0:n,0:n]; u=(x+.5)/n*2-1; v=(y+.5)/n*2-1
    for k in range(16):
        t=rng.uniform(0,6.28); a=u*np.cos(t)+v*np.sin(t); b=-u*np.sin(t)+v*np.cos(t); asp=rng.uniform(.35,.85); an=np.arctan2(b/asp,a); R=.52+sum(rng.uniform(-.13,.13)*np.cos(m*an+rng.uniform(0,6.28)) for m in(2,3,4,5,7)); d=np.hypot(a,b/asp)-R; f=fbm(n,100+k,5,6,.62); d=d+(f-.5)*.42; al=ss(.02,-.03,d); hot=np.clip(ss(-.28,.02,d)*.75+ss(.5,.68,fbm(n,140+k,9,5,.6))*.9,0,1.); gl=np.exp(-np.maximum(d,0)/.13)*.55*ss(1,.75,np.hypot(u,v)); h=np.maximum(hot*al,gl*(1-al)); c=np.stack([np.clip(h*2.0,0,1),np.clip(h*1.05-.18,0,1)**1.3,np.clip(h*.8-.42,0,1)],-1); c+=al[...,None]*(1-hot[...,None])*.03
        yy,xx=(k//4)*n,(k%4)*n; E[yy:yy+n,xx:xx+n]=np.dstack([c,np.clip(np.maximum(al,gl*1.2),0,1)]); sh=np.clip(.45+.5*(f-.3)+.25*(-v),0,1); A[yy:yy+n,xx:xx+n]=np.dstack([sh*.80,sh*.785,sh*.77,al*(.75+.25*ss(.3,.5,f))])
    sv(E,'embers_4x4.png'); sv(A,'ashflakes_4x4.png')
    # slash trail: u 0 tail -> 1 head, v 0 inner -> 1 cutting edge
    w,h=1024,256; U=(np.arange(w)+.5)/w; Vv=(np.arange(h)+.5)/h; u,v=np.meshgrid(U,Vv); fib=np.repeat(fbm(1024,61,48,5,.65)[:, :1],w,1)[:h]; st=map_coordinates(fbm(1024,62,64,4,.6),[(v*700)%1023,(u*46)%1023],order=1); edge=np.exp(-((1-v)/.055)**1.2); body=v**2.4*(.22+.95*ss(.40,.70,st)); tail=ss(0,.75,u)**1.4; a=np.clip((edge+body*.8)*tail*ss(1.0,.985,u),0,1)*ss(0,.03,1-v+.02); sv(np.dstack([np.clip(edge+.55+.45*body,0,1)]*3+[a]),'slash.png')
def decals():
    n=1024; y,x=np.mgrid[0:n,0:n]; u=(x+.5)/n*2-1; v=(y+.5)/n*2-1; rng=np.random.default_rng(17); D=np.full((n,n),9.)
    wx=(fbm(n,71,9,6,.6)-.5)*.16; wy=(fbm(n,72,9,6,.6)-.5)*.16; uu=u+wx; vv=v+wy
    def seg(a,b,w0,w1):
        nonlocal D; L=b-a; t=np.clip(((uu-a[0])*L[0]+(vv-a[1])*L[1])/(L@L),0,1); D=np.minimum(D,np.hypot(uu-a[0]-t*L[0],vv-a[1]-t*L[1])/(w0+(w1-w0)*t))
    def grow(p,a,l,w,dep):
        for _ in range(rng.integers(2,4)):
            q=p+l*np.array([np.cos(a),np.sin(a)]); 
            if np.hypot(*q)>.93: return
            seg(p,q,w,w*.72); w*=.72
            if dep and rng.random()<.75: grow(q,a+rng.choice([-1,1])*rng.uniform(.5,1.1),l*.62,w*.7,dep-1)
            p=q; a+=rng.normal(0,.30); l*=.86
    for i in range(9): grow(np.zeros(2),i*2*np.pi/9+rng.normal(0,.2),rng.uniform(.20,.30),.020,2)
    r=np.hypot(uu,vv); 
    for R in(.17,.38): 
        for k in range(14):
            if rng.random()<.6: a0=k*2*np.pi/14; a1=a0+2*np.pi/14*.9; q=R*rng.uniform(.85,1.15); seg(q*np.array([np.cos(a0),np.sin(a0)]),q*np.array([np.cos(a1),np.sin(a1)]),.010,.007)
    cr=ss(1.,.35,D); halo=np.exp(-np.clip(D-1,0,None)/3.2)*ss(1.,.3,np.hypot(u,v)); h=-cr*.010-ss(.25,0.,r)*.006; nn=h2n(h,n/2*1.); al=np.clip(cr+halo*.45+ss(.30,.05,r)*.35,0,1); al*=ss(1.,.9,np.hypot(u,v)); c=(.10*(1-cr)+.012*cr); sv(np.dstack([c,c*.97,c*.94,al]),'d_crack.png'); sv(np.dstack([nn,al]),'d_crack_n.png'); sv(np.dstack([cr*np.clip(1.15-r,0,1)]*3),'d_crack_e.jpg')
    # blood: pool + spatter
    f=fbm(n,81,5,7,.6); d=np.hypot(u*1.1,v)-.40+(f-.5)*.62
    for _ in range(70):
        a=rng.uniform(0,6.28); q=.35+abs(rng.normal(0,.28)); q=min(q,.90); s=rng.uniform(.006,.035)*(1.3-q); cx,cy=q*np.cos(a),q*np.sin(a); p=(u-cx)*np.cos(a)+(v-cy)*np.sin(a); t=-(u-cx)*np.sin(a)+(v-cy)*np.cos(a); d=np.minimum(d,np.hypot(p/2.2,t)-s)
    al=ss(.008,-.012,d); th=ss(0,-.35,d); g=.5+.5*f; sv(np.dstack([(.16-.10*th)*g*1.2,(.012-.006*th)*g,(.010-.004*th)*g,al*(.72+.28*th)]),'d_blood.png'); sv(h2n(blur(al*.004+th*.003,2),n/2),'d_blood_n.jpg')
    f=fbm(n,84,4,8,.6); f2=fbm(n,85,14,6,.6); d=np.hypot(u,v)-.62+(f-.5)*.9; al=ss(.12,-.40,d)*ss(.30,.60,f2+ss(0,-.5,d)*.4)*ss(1,.85,np.hypot(u,v)); g=.30+.16*f2+.06*f; sv(np.dstack([g,g*.985,g*.965,al*.95]),'d_ash.png')
    f=fbm(n,87,5,8,.6); an=np.arctan2(v,u); ray=map_coordinates(fbm(n,88,24,4,.6),[((an/6.2832+.5)*n)%n,np.full((n,n),40.)],order=1,mode='grid-wrap'); r0=np.hypot(u,v); d=r0-.55+(f-.5)*.35-(ray-.5)*.5; al=ss(.25,-.35,d)*ss(1,.8,r0); sv(np.dstack([.030+.05*f*ss(0,.6,r0),.027+.045*f*ss(0,.6,r0),.025+.04*f*ss(0,.6,r0),al]),'d_scorch.png')
# ---------------- fluid ----------------
class Fluid:
    def __init__(s,h,w): s.h,s.w=h,w; s.u=np.zeros((h,w)); s.v=np.zeros((h,w)); s.Y,s.X=np.mgrid[0:h,0:w].astype(float); ky=np.cos(np.pi*np.arange(1,h+1)/h)[:,None]; kx=np.cos(np.pi*np.arange(1,w+1)/w)[None]; s.K=2*kx+2*ky-4
    def adv(s,q,dt,mac=True):
        by=s.Y-dt*s.v; bx=s.X-dt*s.u; a=map_coordinates(q,[by,bx],order=1,mode='nearest')
        if not mac: return a
        b=map_coordinates(a,[s.Y+dt*s.v,s.X+dt*s.u],order=1,mode='nearest'); c=a+.5*(q-b); 
        lo=np.minimum.reduce([map_coordinates(q,[np.floor(by)+i,np.floor(bx)+j],order=0,mode='nearest') for i in(0,1) for j in(0,1)]); hi=np.maximum.reduce([map_coordinates(q,[np.floor(by)+i,np.floor(bx)+j],order=0,mode='nearest') for i in(0,1) for j in(0,1)]); return np.clip(c,lo,hi)
    def step(s,dt,fy,conf=.3,div=None,damp=.999):
        s.v+=dt*fy; w=np.gradient(s.v,axis=1)-np.gradient(s.u,axis=0); m=np.abs(w); gy,gx=np.gradient(m); l=np.hypot(gx,gy)+1e-5; s.u+=dt*conf*(gy/l)*w; s.v-=dt*conf*(gx/l)*w
        d=np.gradient(s.u,axis=1)+np.gradient(s.v,axis=0); d=d-(div if div is not None else 0); p=idstn(dstn(d,type=2)/s.K,type=2); py,px=np.gradient(p); s.u-=px; s.v-=py; u,v=s.adv(s.u,dt,False),s.adv(s.v,dt,False); s.u,s.v=u*damp,v*damp; s.v[0]=0
def black(t):
    """flame ramp: t 0..1 -> linear-ish rgb"""
    return np.stack([np.clip(t*2.6,0,1),np.clip(t*2.1-.42,0,1)**1.25,np.clip(t*2.2-1.15,0,1)**1.4],-1)
def sheet(fr,name,n=256):
    S=np.zeros((8*n,8*n,4)); 
    for i,f in enumerate(fr): im=Image.fromarray((np.clip(f,0,1)*255+.5).astype('u1'),'RGBA').resize((n,n),Image.LANCZOS); S[(i//8)*n:(i//8+1)*n,(i%8)*n:(i%8+1)*n]=np.asarray(im)/255.
    sv(S,name)
def fire(n=300,name='fire_8x8.png',nf=64):
    """looping bonfire flame: reaction coordinate T advected through an open-boundary buoyant fluid"""
    h=w=n; F=Fluid(h,w); T=np.zeros((h,w)); rng=np.random.default_rng(3); fr=[]; X=(F.X-w/2+.5)/w; Yh=(F.Y+.5)/h; ph=rng.uniform(0,6.28,12); sub=3; warm=40; L=14
    for k in range((nf+L+warm)*sub):
        t=k/sub*.55; T=F.adv(T,1.); T=np.maximum(0,T-.0125-.030*ss(.45,.95,Yh)-.05*np.clip(np.abs(X)*2.6-.55,0,1)); src=np.zeros_like(T)
        for i in range(7):
            cx=(i-3)*.052+.020*np.sin(t*.9*(1+.23*i)+ph[i]); amp=(1-.09*abs(i-3))*(.72+.45*np.sin(t*1.3*(1+.17*i)+ph[(i+3)%8])); src=np.maximum(src,amp*np.exp(-((X-cx)/.034)**2-((Yh-.05)/.030)**2))
        s=np.clip(src*1.3,0,1); T=np.maximum(T,s); turb=np.sin(F.X*22/n+t*2.1+ph[6])*np.sin(F.Y*17/n-t*2.6)+.6*np.sin(F.X*47/n-t*2.9+ph[7])*np.sin(F.Y*39/n-t*4.1)
        F.u+=.055*turb*T*(n/224); F.u-=.010*X*T*n/10; F.step(1.,.125*T*(n/224),.30,div=.020*s,damp=.992)
        if k%sub==0 and k//sub>=warm: fr.append(T.copy())
    out=[]
    for i in range(nf):
        a=fr[i]
        if i<L: q=ss(0,1,i/L); a=fr[nf+i]*(1-q)+a*q
        g=gaussian_filter(a,.6*n/224); t=ss(.0,.80,g); c=black(t**1.45*.90); al=np.clip(t*1.7,0,1); e=ss(.33,.26,np.abs(X))*ss(.66,.52,Yh)*ss(.015,.085,Yh); m=int(n*.17); out.append(np.dstack([c*e[...,None],al*e])[:n-2*m][::-1][:, m:n-m])
    sheet(out,name)
def smoke(n=250,name='smoke_8x8.png',nf=64):
    """dust / smoke burst: birth, billow, dissipate (not looping). rgb = lit grey (key light from the upper left), a = density"""
    h=w=n; F=Fluid(h,w); X=(F.X-w/2+.5)/w; Y=(F.Y+.5)/h-.42; n1=fbm(256,5,5,6,.6)[:n,:n]; n2=fbm(256,6,9,6,.6)[:n,:n]; r=np.hypot(X,Y); D=ss(.115,.03,r+(n1-.5)*.10)*1.6; out=[]
    for k in range(nf*2):
        q=k/(nf*2); dv=.16*np.exp(-k/9.)*np.clip(D,0,1.2)*(1+1.5*(n2-.5)); D=F.adv(D,1.); D=D/(1+dv*.55); F.u+=.10*np.exp(-k/50)*(np.sin(F.X*31/n+k*.05)*np.sin(F.Y*27/n+1.3)+.7*np.sin(F.X*61/n-k*.07+2)*np.sin(F.Y*57/n))*np.clip(D,0,1); F.v+=.10*np.exp(-k/50)*(np.sin(F.X*29/n+2)*np.sin(F.Y*33/n-k*.05))*np.clip(D,0,1); F.step(1.,.016*np.clip(D,0,1.2),.34,div=dv,damp=.985)
        if k%2==0:
            i=k//2; q=i/(nf-1); g=gaussian_filter(D,.5+.7*q); sh=np.zeros_like(g)
            for s_ in range(1,15): sh+=map_coordinates(g,[F.Y+s_*2.0,F.X-s_*1.5],order=1,mode='constant')*(.93**s_)
            gy,gx=np.gradient(gaussian_filter(g,1.8)); lit=np.clip(.30+.62*np.exp(-sh*.22)+(-gy*1.6+gx*1.1),.12,1.); a=(1-np.exp(-g*2.6))*ss(-.02,.03,q)*(1-ss(.35,1.,q))**1.15; e=ss(.76,.62,np.maximum(np.abs(X)*2,np.abs((F.Y+.5)/h*2-1))); m=int(n*.12); out.append(np.dstack([lit]*3+[a*e])[m:n-m,m:n-m][::-1])
    sheet(out,name)
if __name__=='__main__':
    for k in (sys.argv[1:] or ['noises','sprites','decals','smoke','fire']): globals()[k](); print(k,flush=True)
