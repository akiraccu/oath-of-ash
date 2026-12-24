"""Grade the Poly Haven PBR sources into one coherent ash-grey palette and pack them for Godot:
game/tex/<name>_d.jpg (albedo) _n.jpg (OpenGL normal) _orm.jpg (AO, roughness, metal) [+ _h.jpg 1K height for blending]."""
import numpy as np, glob, os, sys
from PIL import Image, ImageFile; ImageFile.MAXBLOCK=1<<25
from scipy.ndimage import gaussian_filter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from env_paths import S; SRC=S+'/dl/ph/tex/'
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=HERE+'/../game/tex/'; os.makedirs(OUT,exist_ok=True)
LUM=np.array([.2126,.7152,.0722])
def load(t,m,n=2048,ch=3):
    f=glob.glob(f'{SRC}{t}/{m}.*')
    if not f: return None
    im=Image.open(f[0])
    if ch==1: im=im.convert('I') if im.mode.startswith('I') else im.convert('L')
    else: im=im.convert('RGB')
    a=np.asarray(im.resize((n,n),Image.LANCZOS),float); return a/(65535. if im.mode=='I' else 255.)
def save(a,p,q=90): Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(p,quality=q,subsampling=0 if '_n.' in p else 2,optimize=True)
def blur(a,s): return gaussian_filter(a,(s,s,0) if a.ndim==3 else s,mode='wrap')
def grade(d,mean,sat,con=1.,tint=(1,1,1),flat=.5):
    """desaturate, remove large tone patches (tiling), set mean + contrast, tint."""
    l=d@LUM; low=np.kron(blur(l.reshape(256,8,256,8).mean((1,3)),20),np.ones((8,8))); l2=l-flat*(low-low.mean()); l2=mean+(l2-l2.mean())*con
    c=(d-l[...,None])*sat*(mean/max(l.mean(),.05))
    return np.clip(l2[...,None]*np.array(tint)+c,0.012,.93)
def nmul(n,k):
    v=n*2-1; v[...,:2]*=k; v/=np.linalg.norm(v,axis=-1,keepdims=True); return v*.5+.5
def nadd(a,b):
    x=a*2-1; y=b*2-1; v=np.stack([x[...,0]+y[...,0],x[...,1]+y[...,1],x[...,2]*y[...,2]],-1); v/=np.linalg.norm(v,axis=-1,keepdims=True); return v*.5+.5
def h2n(h,k):
    """height (texture units: 1 = tile width/ n) -> OpenGL normal, tileable"""
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*.5*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*.5*k
    v=np.stack([-dx,dy,np.ones_like(h)],-1); v/=np.linalg.norm(v,axis=-1,keepdims=True); return v*.5+.5
def norm01(x,a=1,b=99): lo,hi=np.percentile(x,[a,b]); return np.clip((x-lo)/(hi-lo+1e-9),0,1)

# name: (source, mean, sat, contrast, tint, normal gain, rough mean shift, metal, height?)
SETS=dict(
 wall =('medieval_blocks_03',.36,.24,1.2,(1,.995,.975),1.15,0.02,0,1),
 block=('rock_wall_08',.29,.25,1.2,(.99,1,.985),1.1,0.0,0,1),
 rubble=('castle_wall_slates',.34,.30,.95,(1,.985,.955),1.1,0.0,0,1),
 flag =('monastery_stone_floor',.28,.22,1.15,(1,.99,.97),1.15,-.03,0,1),
 cobble=('cobblestone_01',.30,.35,1.1,(1,.99,.97),1.1,-.03,0,1),
 cliff=('rock_face_03',.29,.14,1.1,(.985,.99,1),1.2,0.0,0,1),
 mud  =('brown_mud_03',.17,.45,1.1,(1,.97,.93),1.0,-.08,0,1),
 soil =('forest_ground_04',.23,.40,1.1,(1,.97,.92),1.1,0.0,0,1),
 ash  =('burned_ground_01',.33,.16,.95,(1,.99,.98),1.2,.05,0,1),
 grass=('withered_grass',.24,.40,1.0,(1,.97,.88),1.0,.0,0,1),
 iron =('rusty_metal_04',.17,.75,.8,(1,.96,.92),1.2,0.0,1,0),
 wood =('wood_planks_dirt',.22,.40,1.1,(1,.96,.92),1.0,0.0,0,0),
 plank=('medieval_wood',.23,.40,1.0,(1,.97,.93),1.0,0.0,0,0),
 bark =('bark_willow',.17,.35,1.2,(1,.98,.96),1.1,0.0,0,0),
 roof =('roof_slates_02',.20,.22,.8,(.95,.98,1.03),1.1,-.12,0,0),
 cloth=('rough_linen',.62,.0,1.2,(1,1,1),1.5,0.0,0,0),
)
def build(name):
    src,mean,sat,con,tint,nk,rs,met,hgt=SETS[name]
    d=load(src,'diffuse'); 
    if name=='bark': d=np.rot90(d,0)
    n=load(src,'nor_gl'); r=load(src,'rough',ch=1); ao=load(src,'ao',ch=1); m=load(src,'metal',ch=1)
    d=grade(d,mean,sat,con,tint)
    if ao is None: ao=np.ones(d.shape[:2])
    # soot settles in the joints: AO also darkens albedo a little
    d*= (1-.35*(1-ao))[...,None]
    if name=='ash':  # grey fluff over the char
        rng=np.random.default_rng(3); f=norm01(blur(rng.random((2048,2048)),24)+.6*blur(rng.random((2048,2048)),7)*1.)
        d=d*(1-.55*f[...,None])+.55*f[...,None]*np.array([.40,.395,.385]); r=np.clip(r+.1,0,1)
    if name=='iron': m=np.clip((m if m is not None else np.ones_like(r))*.9,0,1); r=np.clip(r*.85+.12,0,1)
    if m is None or not met: m=np.zeros_like(r)
    r=np.clip(r+rs,.05,1)
    save(d,OUT+name+'_d.jpg',90); save(nmul(n,nk),OUT+name+'_n.jpg',90); save(np.stack([ao,r,m],-1),OUT+name+'_orm.jpg',88)
    if hgt:
        h=load(src,'displacement',1024,1)
        if h is not None: save(norm01(h,.2,99.8),OUT+name+'_h.jpg',88)
    print(name,'ok',round(d.mean(),3),'rough',round(r.mean(),2),flush=True)
def stone():
    """dressed stone for mouldings, columns, tracery: weathered plaster-like stain map + two scales of tooled relief"""
    a=load('rock_boulder_dry','diffuse'); b=load('rock_surface','diffuse'); d=grade(a,.36,.18,.8,(1,.995,.975),.7)*.6+grade(b,.36,.18,1.6,(1,.995,.975),.7)*.4
    n=nadd(nmul(load('rock_boulder_dry','nor_gl'),.9),nmul(load('rock_surface','nor_gl'),1.2)); r=np.clip(load('rock_surface','rough',ch=1)*.5+load('rock_boulder_dry','rough',ch=1)*.5+.05,0,1)
    ao=load('rock_boulder_dry','ao',ch=1); d*=(1-.3*(1-ao))[...,None]
    save(d,OUT+'stone_d.jpg'); save(n,OUT+'stone_n.jpg'); save(np.stack([ao,r,0*r],-1),OUT+'stone_orm.jpg',88); print('stone ok',d.mean())
if __name__=='__main__':
    for n in (sys.argv[1:] or list(SETS)+['stone']): stone() if n=='stone' else build(n)
