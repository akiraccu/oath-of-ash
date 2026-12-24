"""Grade the textures of the third-party props -> game/env/tex/<name>_{d,n,orm}.jpg (n = OpenGL, orm packed)."""
import sys,os,json,io,numpy as np
from PIL import Image, ImageFile; ImageFile.MAXBLOCK=1<<25
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gltf_kit import Glb
from env_cfg import P
from scipy.ndimage import gaussian_filter
OUT=os.path.dirname(os.path.abspath(__file__))+'/../game/env/tex/'; os.makedirs(OUT,exist_ok=True); LUM=np.array([.2126,.7152,.0722])
def maps(c):
    """-> diffuse, normal, arm PIL images"""
    f=c['src']
    if f.endswith('.gltf'):
        d=os.path.dirname(f); j=json.load(open(f,encoding='utf8')); r={}
        for i in j['images']:
            u=i['uri']
            if c.get('img') and c['img'] not in u: continue
            k='n' if 'nor_gl' in u else 'd' if 'diff' in u else 'o' if '_arm' in u else 'r' if 'rough' in u else None
            if k: r[k]=Image.open(os.path.join(d,u))
        return r
    g=Glb(f); m=g.j['materials'][0]; T=g.j.get('textures',[]); pb=m['pbrMetallicRoughness']; r={}
    for k,q in(('d',pb.get('baseColorTexture')),('n',m.get('normalTexture')),('o',pb.get('metallicRoughnessTexture'))):
        if q: t=T[q['index']]; r[k]=Image.open(io.BytesIO(g.image(t['source'] if 'source' in t else next(iter(t['extensions'].values()))['source'])[0]))
    return r
def go(n):
    c=P[n]; r=maps(c); px=c['px']; q=lambda k: np.asarray(r[k].convert('RGB').resize((px,px),Image.LANCZOS),float)/255 if k in r else None
    d=q('d'); mean,sat,con,tint=c['g']; l=d@LUM; used=l>.004; m0=l[used].mean(); s=l[used].std(); k=min(con,.16/max(s,.02)) if s*con>.16 else con; l2=mean+(l-m0)*k
    if n.startswith('sky'): l2=np.minimum(l2,mean*1.25+.15*l2)      # no white roofs in the far silhouettes
    ch=(d-l[...,None])*sat*min(1.5,mean/max(m0,.05)); o=q('o'); a=o[...,0] if o is not None else np.ones_like(l); a=np.clip(a,0,1); a=a if a.mean()>.25 else np.ones_like(l)
    if c.get('weather'):   # rain stains, lichen and soot so that clean mint marble becomes old church stone
        rng=np.random.default_rng(len(n)*7+3); f=lambda s_: (lambda x:(x-x.mean())/x.std())(gaussian_filter(rng.random((px,px)),s_*px/1024,mode='wrap')); st=f(28)*.5+f(9)*.4+f(3)*.35; l2=l2*(1+.13*st)-.05*np.clip(f(18)-.6,0,2)*np.clip(1.3-a,0,1); li=np.clip(f(12)+.6*f(3)-1.7,0,1)[...,None]
    else: li=0
    e=np.clip(l2,.0,1)[...,None]*np.array(tint)+ch; e=e*(.45+.55*a[...,None])
    if c.get('weather'): e=e*(1-.45*li)+li*.45*np.array([.36,.37,.31])
    sv=lambda x,s_,Q: Image.fromarray((np.clip(x,0,1)*255+.5).astype('u1')).save(OUT+n+s_,quality=Q,subsampling=0 if s_=='_n.jpg' else 2)
    sv(np.clip(e,.01,.95),'_d.jpg',90); nn=q('n'); nn=np.dstack([nn[...,:2],nn[...,2]]) if nn is not None else np.ones((px,px,3))*[.5,.5,1]; sv(nn,'_n.jpg',90)
    ro=o[...,1] if o is not None else (q('r')[...,0] if 'r' in r else np.full_like(l,.85)); me=o[...,2] if o is not None else 0*l
    if c.get('weather') or 'rough' in c: ro=np.clip(ro*.35+.60,0,1)
    mk=c.get('metal'); me=me*(1 if mk is None else mk if mk else 0); sv(np.dstack([a,np.clip(ro,.2,1),me*(.0 if c['g'] in () else 1)]),'_orm.jpg',88); print(n,px,round(e.mean(),3),flush=True)
if __name__=='__main__':
    for n in (sys.argv[1:] or P):
        try: go(n)
        except Exception as x: print('FAIL',n,repr(x))
