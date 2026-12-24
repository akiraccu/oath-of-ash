"""Own synthesised sets, part 2: glowing coal (coal_{d,n,orm,e}), heraldic banners with torn hems (banner_{d,n,orm}, banner_b_d), all original designs."""
import sys, numpy as np
from PIL import Image
from env_synth import fbm, ss
from env_tex import OUT
from scipy.ndimage import gaussian_filter, distance_transform_edt, binary_dilation
from scipy.spatial import cKDTree
def sv(a,n,q=90): Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(OUT+n,**({} if n.endswith('png') else dict(quality=q,subsampling=0)))
def nrm(h,k,wrap=True):
    f=(lambda a,s,ax:np.roll(a,s,ax)); gx=(f(h,-1,1)-f(h,1,1))*.5*k; gy=(f(h,-1,0)-f(h,1,0))*.5*k; n=np.dstack([-gx,gy,np.ones_like(h)]); return n/np.linalg.norm(n,axis=2,keepdims=True)*.5+.5
def coal(n=1024):
    rng=np.random.default_rng(5); p=rng.random((90,2)); P=np.vstack([p+(i,j) for i in(-1,0,1) for j in(-1,0,1)]); y,x=np.mgrid[0:n,0:n]/n; w1=fbm(n,31,6,5)-.5; w2=fbm(n,32,6,5)-.5
    d,_=cKDTree(P).query(np.stack([y+w1*.06,x+w2*.06],-1).reshape(-1,2),k=2); e=(d[:,1]-d[:,0]).reshape(n,n); f1=fbm(n,33,10,7,.6); f2=fbm(n,34,3,4); lump=ss(0,.06,e); h=lump*.7+f1*.45
    crack=1-ss(.0,.022,e+(f1-.5)*.02); heat=np.clip(crack*(.25+.75*ss(.40,.62,f2+(f1-.5)*.4))+ss(.50,.74,f2+(f1-.5)*.7)*(1-lump*.45)*.8,0,1)*ss(.22,.55,f2+.12+(f1-.5)*.3); ash=ss(.48,.70,fbm(n,35,8,6))*(1-heat)
    d_=np.array([.030,.027,.026])*(.6+1.1*f1[...,None])*(1-ash[...,None]*.85)+ash[...,None]*np.array([.33,.32,.31])*.85*(.6+.7*f1[...,None]); sv(d_,'coal_d.jpg'); sv(nrm(gaussian_filter(h,1,mode='wrap'),26),'coal_n.jpg'); sv(np.dstack([.45+.55*lump,.92-.1*ash,0*h]),'coal_orm.jpg')
    t=heat; sv(np.dstack([np.clip(t*1.5,0,1)**1.35,np.clip(t*.80,0,1)**2.3,np.clip(t-.7,0,1)**2*.9]),'coal_e.jpg')
def aa(d,s=1.): return np.clip(.5-d*s,0,1)
def banner(seed,field,gold,edge,sfx):
    """1024x2048; motif = eclipse ring with seven flame rays, six folded seraph feathers and a downward sword (original device of Ilvareth)"""
    W,H=1024,2048; y,x=np.mgrid[0:H,0:W].astype(float); u=(x-W/2)/W*1.5; v=y/H*3.2; k=W/1.5; rng=np.random.default_rng(seed); f=fbm(2048,seed,5,7,.55)[:,:1024]; g=fbm(2048,seed+1,14,6,.6)[:,:1024]
    u=u+(g-.5)*.006; m=np.zeros_like(u); C=1.02
    r=np.hypot(u,v-C); m=np.maximum(m,aa(np.abs(r-.27)-.022,k)); m=np.maximum(m,aa(np.abs(r-.215)-.006,k)); a=np.arctan2(v-C,u)
    for i in range(14):                                    # wavy rays, long/short
        t=(a-(-np.pi/2+2*np.pi*i/14)+np.pi)%(2*np.pi)-np.pi; L=.20 if i%2==0 else .11; q=(r-.31)/L; w=.030*(1-np.clip(q,0,1))*(1.2 if i%2==0 else .8); m=np.maximum(m,aa(np.maximum(np.abs(t*r+.010*np.sin(q*7))-w,np.maximum(-q,q-1)*L),k))
    sw=np.maximum(np.abs(u)-.026*(1-ss(2.30,2.62,v)),np.maximum(.86-v,v-2.62)); m=np.where(aa(sw-.014,k)>.5,0,m); m=np.maximum(m,aa(sw,k)*(np.abs(u)>.004)); m=np.maximum(m,aa(np.maximum(np.abs(v-.82-.06*np.abs(u)*3)-.018,np.abs(u)-.17),k)); m=np.maximum(m,aa(np.maximum(np.abs(u)-.013,np.maximum(.60-v,v-.82)),k)); m=np.maximum(m,aa(np.hypot(u,v-.575)-.032,k))
    for s in(-1,1):
        for j,(ang,L,o) in enumerate(((.42,.80,1.42),(.62,.74,1.52),(.86,.62,1.62),(.20,.80,1.36))):
            dx,dy=s*np.sin(ang),np.cos(ang); px,py=u-s*.09,v-o; t=(px*dx+py*dy)/L; n_=px*dy-py*dx; n_=n_+s*.10*np.clip(t,0,1)**2; w=.066*np.sqrt(np.clip(t,0,1))*np.sqrt(np.clip(1.02-t,0,1))*1.25; d=np.maximum(np.abs(n_)-w,np.maximum(-t,t-1)*L); barb=np.abs(((t*26+np.abs(n_)*55)%1)-.5)<.13; m=np.where(aa(d-.012,k)>.5,0,m); m=np.maximum(m,aa(d,k)*(1-.75*barb*(np.abs(n_)>.008)))
    B=np.maximum(np.abs(u)-.66,np.maximum(.12-v,v-3.02)); m=np.maximum(m,aa(np.abs(B)-.010,k)); m=np.maximum(m,aa(np.abs(B+.035)-.004,k)); dm=np.abs(((v*7)%1)-.5)*.9+np.abs(np.abs(u)-.695)*14; m=np.maximum(m,(dm<.38)*(np.abs(v-1.6)<1.45)*1.)
    wear=ss(.30,.62,f+.35*(g-.5)); m=gaussian_filter(m,.7)*(.30+.70*wear)
    wx=np.sin(x*np.pi*2/5.)*.5+.5; wy=np.sin(y*np.pi*2/5.)*.5+.5; chk=((x//5+y//5)%2); weave=np.where(chk>0,wx,wy); fade=ss(.0,1.,v/3.2); c=np.array(field)*(.62+.75*f[...,None])*(.80+.35*weave[...,None]); c=c*(1-m[...,None])+np.array(gold)*(.55+.6*g[...,None])*m[...,None]*(.75+.35*weave[...,None])
    st=ss(.50,.75,fbm(2048,seed+4,3,5)[:,:1024]*.7+.35*fade); c=c*(1-.55*st[...,None])+st[...,None]*np.array([.045,.040,.034])*.55; dust=ss(.52,.8,fbm(2048,seed+6,6,6)[:,:1024]); c=c*(1-.28*dust[...,None])+.28*dust[...,None]*np.array([.24,.225,.205])
    n1=np.interp(np.arange(W),np.linspace(0,W,18),rng.normal(0,1,18)); n2=np.interp(np.arange(W),np.linspace(0,W,90),rng.normal(0,1,90)); n3=rng.normal(0,1,W); hem=H*(.90+.045*n1+.018*n2+.004*n3)[None]; al=y<hem
    for i in range(15):                                    # vertical rips from the hem
        cx=rng.uniform(20,W-20); L=rng.uniform(.06,.36)*H; t=np.clip((y-(H*.93-L))/L,0,1); al&=~((np.abs(x-cx-14*np.sin(y*.012+i)-g*26+13)<t**1.6*rng.uniform(5,30))&(t>0))
    for i in range(16):
        cx,cy,R=rng.uniform(30,W-30),rng.uniform(.18,.95)*H,rng.uniform(7,48)*rng.random()**.5; al&=~(np.hypot(x-cx,(y-cy)*.6)+(g-.5)*46+(f-.5)*40<R)
    sd=np.interp(np.arange(H),np.linspace(0,H,60),np.abs(rng.normal(0,7,60)))[:,None]; se=np.interp(np.arange(H),np.linspace(0,H,60),np.abs(rng.normal(0,7,60)))[:,None]; al&=(x>sd+2)&(x<W-se-2); fr=distance_transform_edt(al); c=c*(1-.6*np.exp(-fr/9.))[...,None]
    thr=(np.sin(x*2.1+7*np.sin(y*.02))>.88)&binary_dilation(al,np.ones((41,1)))&(rng.random((H,W))>.02)&(y>H*.5); al=al|thr
    # bleed colour outwards so mip-maps do not get dark halos
    i=distance_transform_edt(~al,return_distances=False,return_indices=True); c=c[i[0],i[1]]; sv(np.dstack([c,al*1.]),f'banner{sfx}_d.png')
    if not sfx: h=gaussian_filter(weave,.8)*.5+m*1.6+f*3.; sv(nrm(h,1.1),'banner_n.jpg'); sv(np.dstack([.8+.2*weave,.90-.22*m,m*.25]),'banner_orm.jpg')
if __name__=='__main__':
    coal()
    if 'coal' not in sys.argv: banner(41,(.135,.022,.020),(.42,.31,.15),None,''); banner(57,(.050,.054,.066),(.40,.39,.36),None,'_b')
