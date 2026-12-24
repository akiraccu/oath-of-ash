"""Synthesised tileable PBR sets of the world kit: gothic trim sheet (2x2 m), cracked nave slabs (4x4 m), leaded glass (1x1 m)."""
import numpy as np, sys, os
from env_tex import OUT, blur, h2n, nadd, nmul, save, norm01, load, grade
from PIL import Image
N=2048
def fbm(n,seed,base=4,octv=6,gain=.5):
    """tileable value-noise fBm by spectral synthesis of band-limited lattices"""
    rng=np.random.default_rng(seed); out=np.zeros((n,n)); a=1; tot=0; f=base
    X=(np.arange(n)+.5)/n
    for o in range(octv):
        if f>=n//2: break
        g=rng.random((f,f)); x=X*f; i=x.astype(int); t=x-i; t=t*t*t*(t*(t*6-15)+10); j=(i+1)%f; i=i%f
        A=g[np.ix_(i,i)]*(1-t[None])+g[np.ix_(i,j)]*t[None]; B=g[np.ix_(j,i)]*(1-t[None])+g[np.ix_(j,j)]*t[None]
        out+=a*(A*(1-t[:,None])+B*t[:,None]); tot+=a; a*=gain; f*=2
    return out/tot
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def per(x,p): return (x+p/2)%p-p/2
def roundover(d,r,h):
    """height of a raised shape with quarter-round edge; d = signed distance (negative inside)"""
    t=np.clip(-d/r,0,1); return h*np.sqrt(np.clip(1-(1-t)**2,0,1))
def ring(d,w): return np.abs(d)-w
def circ(x,y,r): return np.hypot(x,y)-r
def arch(x,y,w,sp,k=1.):
    """signed distance-ish of a pointed (equilateral*k) arch opening, half-width w, springing at y=sp, y up"""
    R=2*w*k; cx=R-w; d_up=np.maximum(np.hypot(x+cx,y-sp)-R,np.hypot(x-cx,y-sp)-R); return np.where(y>sp,d_up,np.abs(x)-w)
def trim():
    px=1024.; yy,xx=np.mgrid[0:N,0:N]; xx=(xx+.5)/px; yy=(yy+.5)/px; h=np.zeros((N,N)); cav=np.zeros((N,N))
    def row(a,b): s=slice(int(a*px),int(b*px)); return s,xx[s],(b-yy[s]),(b-a)          # y up inside the strip
    def fillet(y,H,w=.018,hh=.012): return np.maximum(roundover(np.abs(y-w*.6)-w*.6,w*.6,hh),roundover(np.abs(y-H+w*.6)-w*.6,w*.6,hh))
    # A blind arcade .5 m
    s,x,y,H=row(0,.5); u=per(x,.25); o=arch(u,y,.1,.27,1.)       # opening
    z=np.zeros_like(u)+.03
    z=np.where(o<0,.03-roundover(o,.012,.028),z); ribs=roundover(ring(o-.006,.009),.009,.012); z+=ribs*(y>.03)
    tre=np.minimum.reduce([circ(u,y-.375,.026),circ(u-.03,y-.335,.026),circ(u+.03,y-.335,.026)]); 
    inner=np.where(o<-.004,1,0); z=np.where((o<-.002)&(y>.29),np.maximum(z,.02-roundover(tre,.006,.018)),z); lan=arch(u,y,.055,.24,.9); z=np.where((o<-.002)&(y<=.33)&(lan>0)&(tre>0),np.maximum(z,.012),z)
    col=np.abs(per(x-.125,.25))-.016; z=np.maximum(z,np.where((y<.27)&(y>.04),.03+roundover(col,.016,.02),0)); cap=np.maximum(np.abs(per(x-.125,.25))-.028,np.abs(y-.275)-.014); z=np.maximum(z,.03+roundover(cap,.01,.022)); base=np.maximum(np.abs(per(x-.125,.25))-.026,np.abs(y-.045)-.018); z=np.maximum(z,.03+roundover(base,.01,.02))
    z=np.maximum(z,.02+fillet(y,H)*2.2); h[s]=z
    # B quatrefoil band .25 m
    s,x,y,H=row(.5,.75); u=per(x,.25); v=y-.125; q=np.minimum.reduce([circ(u-.036,v,.036),circ(u+.036,v,.036),circ(u,v-.036,.036),circ(u,v+.036,.036)]); q=np.minimum(q,np.maximum(np.abs(u),np.abs(v))-.022)
    r=circ(u,v,.098); z=np.full_like(u,.022); z=np.where(r<0,.022-roundover(r,.01,.010),z); z=np.where(q<0,np.minimum(z,.012-roundover(q,.010,.030)),z); z+=roundover(ring(r,.007),.007,.009)+roundover(ring(q-.006,.005),.005,.006)
    sp=np.hypot(per(x-.125,.25),np.abs(v)-.105); z+=roundover(sp-.017,.017,.013); z+=roundover(circ(u,v,.014),.014,.014); z=np.maximum(z,.012+fillet(y,H)*1.8); h[s]=z
    # C running stiff-leaf foliage .25 m, period .5
    s,x,y,H=row(.75,1.); v=y-.125; st=.045*np.sin(x*2*np.pi/.5); z=np.full_like(x,.004); z=np.maximum(z,.004+roundover(np.abs(v-st)-.009,.009,.012))
    for k in range(4):
        x0=.125*k+.02; sg=1 if k%2 else -1; bx=per(x-x0-.035,.5); y0=.045*np.sin((x0+.03)*2*np.pi/.5); by=(v-y0)*sg
        for (ax,ay,L,W) in ((.0,.032,.055,.026),(.035,.05,.05,.02),(-.035,.05,.05,.02),(.052,.02,.038,.016),(-.052,.02,.038,.016)):
            an=np.arctan2(ay,ax if ax else 1e-6); px_=(bx*np.cos(an)+(by-.004)*np.sin(an)); py_=(-bx*np.sin(an)+(by-.004)*np.cos(an)); t=np.clip(px_/L,0,1); w=W*np.sqrt(np.clip(np.sin(np.pi*np.clip(t*.92+.06,0,1)),0,1)); d=np.where((px_>0)&(px_<L),np.abs(py_)-w,.05)
            leaf=roundover(d,.014,.017)*(1-.35*np.exp(-(py_/.0035)**2))*(1+.10*np.cos(px_*260-np.abs(py_)*300)); z=np.maximum(z,.004+leaf)
    z=np.maximum(z,fillet(y,H)*2); h[s]=z
    # D dog-tooth .125 m
    s,x,y,H=row(1.,1.125); u=per(x,.125); v=y-.0625; r=np.hypot(u,v); an=np.arctan2(v,u); pet=np.abs(np.cos(2*an)); d=np.maximum(np.abs(u),np.abs(v)); pyr=np.clip(1-d/.05,0,1); z=.03*pyr**.8*(.45+.55*pet**.6)+.012*np.exp(-(r/.008)**2); z=np.maximum(z,fillet(y,H,.012,.012)*1.7); h[s]=z
    # E inscription .125 m, 16 invented glyphs
    s,x,y,H=row(1.125,1.25); rng=np.random.default_rng(11); z=np.full_like(x,.012)
    for g in range(20):
        cx=(g+.5)*.1; bx=per(x-cx,2.); by=y-.0625; P=[(-.02,-.03),(-.02,0),(-.02,.03),(0,-.03),(0,0),(0,.03),(.02,-.03),(.02,0),(.02,.03)]
        segs=[(0,2)] if rng.random()<.6 else [(3,5)]
        while len(segs)<rng.integers(3,5):
            a,b=rng.integers(0,9,2)
            if a!=b and abs(P[a][0]-P[b][0])+abs(P[a][1]-P[b][1])>.02: segs.append((a,b))
        d=np.full_like(x,1.)
        for a,b in segs:
            a,b=np.array(P[a]),np.array(P[b]); L=b-a; t=np.clip(((bx-a[0])*L[0]+(by-a[1])*L[1])/(L@L),0,1); d=np.minimum(d,np.hypot(bx-a[0]-t*L[0],by-a[1]-t*L[1])-.0035*(1.4-.8*t))
        z-=.011*ss(.0025,-.0025,d)
    z=np.maximum(z,fillet(y,H,.010,.012)*1.7); h[s]=z
    # F roll mouldings .25
    s,x,y,H=row(1.25,1.5); z=np.zeros_like(x)
    for c,r in ((.03,.028),(.085,.018),(.125,.012),(.17,.026),(.225,.022)): z=np.maximum(z,np.sqrt(np.clip(r*r-(y-c)**2,0,None)))
    h[s]=z
    # G dressed quoin course .25, blocks .5
    s,x,y,H=row(1.5,1.75); 
    j=np.minimum(np.abs(per(x,.5)),np.minimum(y,H-y)); z=.02*np.sqrt(np.clip(1-(1-np.clip(j/.016,0,1))**2,0,1)); h[s]=z
    # H diaper lattice with florets .25
    s,x,y,H=row(1.75,2.); a=per(x+y,.125)*.7071; b=per(x-y,.125)*.7071; lat=np.minimum(np.abs(per(x+y+.0625,.125)),np.abs(per(x-y+.0625,.125)))*.7071; z=.004+roundover(lat-.006,.006,.012); u=per(x,.125); v=per(y,.125); 
    a=per(x+y,.125)*.7071; b=per(x-y,.125)*.7071
    u=(a+b)/1.4142; v=(a-b)/1.4142; r=np.hypot(a,b); an=np.arctan2(b,a); z=np.maximum(z,.004+.013*np.sqrt(np.clip(1-(r/(.027*(.62+.38*np.abs(np.cos(2*an)))))**2,0,1))); z=np.maximum(z,fillet(y,H)*1.6); h[s]=z
    # weathering: erosion of the arrises, pits, chips, cracks
    e=fbm(N,5,8,6); er=blur(h,3); h2=h*(1-.65*ss(.52,.68,e))+er*.65*ss(.52,.68,e); h2=blur(h2,1.1); f2=fbm(N,8,32,6,.62); h2-=.0035*ss(.5,.75,f2); h2+=.0022*(fbm(N,9,64,5,.7)-.5)
    occ=np.clip(1-(blur(h2,14)-h2)*38,0,1)*np.clip(1-(blur(h2,5)-h2)*60,0,1); edge=np.clip((h2-blur(h2,6))*120,0,1)
    from PIL import Image as I; g=lambda n: np.asarray(I.open(OUT+n).convert('RGB'),float)/255
    d=g('stone_d.jpg'); d=d*(.30+.70*occ[...,None])*np.array([1,.99,.97])+edge[...,None]*.09; n=nadd(h2n(h2,px*1.1),nmul(g('stone_n.jpg'),.7)); r=np.clip(.86-.1*edge,0,1)
    save(d,OUT+'trim_d.jpg'); save(n,OUT+'trim_n.jpg'); save(np.stack([occ**.8,r,0*r],-1),OUT+'trim_orm.jpg',88); print('trim',d.mean())
def slab(seed=4):
    """large worn flagstones, 4x4 m, random ashlar, cracked"""
    rng=np.random.default_rng(seed); px=N/4.; yy,xx=np.mgrid[0:N,0:N]; wx=(fbm(N,21,6,5)-.5)*.05; wy=(fbm(N,22,6,5)-.5)*.05; X=((xx+.5)/px+wx*.35)%4; Y=((yy+.5)/px+wy*.35)%4
    rows=[]; y=0; hs=[.72,.95,.62,.9,.81]; idx=np.zeros((N,N),int); jd=np.full((N,N),9.); lx=np.zeros((N,N)); ly=np.zeros((N,N)); k=0
    for r,hh in enumerate(hs):
        w=[]; 
        while sum(w)<4-.55: w.append(rng.uniform(.65,1.45))
        w=np.array(w)*4/sum(w); x0=rng.uniform(0,1)
        for ww in w:
            u=per(X-x0-ww/2,4.); v=Y-y-hh/2; m=(np.abs(u)<=ww/2)&(np.abs(v)<=hh/2); d=np.minimum(ww/2-np.abs(u),hh/2-np.abs(v)); 
            # rounded corner distance
            idx[m]=k; jd[m]=d[m]; lx[m]=u[m]; ly[m]=v[m]; k+=1; x0+=ww
        y+=hh
    nz=fbm(N,31,48,5,.6); jd2=jd+(nz-.5)*.030; edge=ss(.006,.034,jd2); chip=ss(.58,.70,fbm(N,32,20,5))*ss(.16,.02,jd)
    z=.016*edge-.010*chip*edge
    tl=rng.normal(0,1,(k,2))*.0045; of=rng.normal(0,.0026,k); z+=edge*(of[idx]+tl[idx,0]*lx+tl[idx,1]*ly); dish=np.clip(1-np.hypot(lx,ly)/.7,0,1); z-=.004*dish*edge
    # cracks: edges of a warped voronoi, only on some slabs
    P=rng.random((46,2))*4; Xw=(X+(fbm(N,41,8,6,.6)-.5)*.42)%4; Yw=(Y+(fbm(N,42,8,6,.6)-.5)*.42)%4; d1=np.full((N,N),9.); d2=d1.copy()
    for p in P: q=np.hypot(per(Xw-p[0],4.),per(Yw-p[1],4.)); m=q<d1; d2=np.where(m,d1,np.minimum(d2,q)); d1=np.where(m,q,d1)
    ck=(rng.random(k)<.55)[idx]*ss(.42,.55,fbm(N,43,4,4)); cr=ss(.012,.0,(d2-d1))*ck; z-=.012*cr; 
    z+=.0035*(fbm(N,51,24,6,.62)-.5); z-=.0045*ss(.60,.78,fbm(N,52,40,5,.6))*edge
    occ=np.clip(1-(blur(z,10)-z)*55,0,1); from PIL import Image as I; g=lambda n: np.asarray(I.open(OUT+n).convert('RGB'),float)/255
    base=g('stone_d.jpg'); b2=np.roll(base[::-1],700,1); tone=rng.normal(1,.12,k)[idx]; sel=(rng.random(k)<.5)[idx][...,None]; d=np.where(sel,base,b2)*tone[...,None]*.86
    dust=ss(.45,.7,fbm(N,61,6,6)); dark=ss(.5,.72,fbm(N,62,5,6)); d=d*(1-.45*dark[...,None]); d=d*(.28+.72*np.minimum(edge,1-.8*cr))[...,None]*(.45+.55*occ[...,None]); d+= (dust*.05)[...,None]
    r=np.clip(.80-.22*dark*edge+.06*dust+.1*(1-edge),0,1); n=nadd(h2n(z,px*1.25),nmul(g('stone_n.jpg'),.75))
    save(d,OUT+'slab_d.jpg'); save(n,OUT+'slab_n.jpg'); save(np.stack([occ,r,0*r],-1),OUT+'slab_orm.jpg',88); I.fromarray((norm01(z[::2,::2],.2,99.8)*255).astype('u1')).save(OUT+'slab_h.jpg',quality=88); print('slab',d.mean(),k)
def glass():
    n=1024; yy,xx=np.mgrid[0:n,0:n]; x=(xx+.5)/n; y=(yy+.5)/n; rng=np.random.default_rng(7); p=.125; a=(x+y*.5)/p; b=(x-y*.5)/p; ia=np.floor(a).astype(int); ib=np.floor(b).astype(int); fa=a-ia; fb=b-ib; d=np.minimum(np.minimum(fa,1-fa),np.minimum(fb,1-fb))*p*.9
    # periodic pane id: x+1 -> a+8,b+8 ; y+1 -> a+4,b-4
    s=(ia+ib)%16; t=(ia-ib)%8; pid=(((ia+ib)//1)%16)*8+t; lead=ss(.0075,.0045,d); col=np.array([[.10,.13,.17],[.13,.16,.19],[.20,.07,.05],[.08,.10,.16],[.17,.14,.08],[.12,.15,.17]]); pc=col[rng.choice(6,128,p=[.3,.25,.1,.12,.08,.15])]*rng.uniform(.7,1.25,(128,1)); hole=(rng.random(128)<.16)[pid]
    cr=fbm(n,3,16,5); c=pc[pid]*(.65+.7*fbm(n,4,8,6))[...,None]; crack=ss(.012,.0,np.abs(cr-.5))*(rng.random(128)<.4)[pid]; c=c+crack[...,None]*.10; jag=hole&(d>.012+.02*(fbm(n,6,40,3)-.3)); al=np.where(jag&(lead<.5),0,1.); c=c*(1-lead[...,None])+lead[...,None]*np.array([.05,.05,.052])
    tl=rng.normal(0,.10,(128,2)); nx=tl[pid,0]*(1-lead); ny=tl[pid,1]*(1-lead); h=roundover(d-.006,.006,.004); nn=h2n(h+.0012*fbm(n,9,24,4),n); nn=nadd(nn,np.stack([nx*.5+.5,ny*.5+.5,np.ones_like(nx)*.99],-1)); rgh=np.where(lead>.5,.55,.16+.35*ss(.45,.65,fbm(n,12,5,6)))
    from PIL import Image as I; I.fromarray((np.clip(np.dstack([c,al]),0,1)*255+.5).astype('u1')).save(OUT+'glass_d.png'); save(nn,OUT+'glass_n.jpg'); save(np.stack([1-.4*lead,rgh,lead*.6],-1),OUT+'glass_orm.jpg'); print('glass')
if __name__=='__main__':
    for k in (sys.argv[1:] or ['trim','slab','glass']): globals()[k]()
