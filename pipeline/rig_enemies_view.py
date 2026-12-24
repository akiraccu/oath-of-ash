"""Fast offscreen checks for the enemy rigs (moderngl, a few seconds each). Skins the exported GLB exactly as the engine does.
  grid : python rig_enemies_view.py grid out.jpg file.glb "name|dir x,y,z|centre x,y,z|size" ...      measuring grid
  strip: python rig_enemies_view.py strip out.jpg file.glb "Clip:0,.5,1|Clip2:..." front,back cols px size [--hurt meta.json] [--hide a,b] [--cy y] [--lit dark] [--anim other.glb]"""
import sys, os, io, json, math, pickle, numpy as np, moderngl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_kit import *
from PIL import Image, ImageDraw, ImageFont
VS='''#version 330
uniform mat4 VP; in vec3 p; in vec3 n; in vec2 uv; out vec3 N; out vec3 W; out vec2 T; void main(){ N=n; W=p; T=uv; gl_Position=VP*vec4(p,1.); }'''
FS='''#version 330
uniform sampler2D tD,tO,tN,tE; uniform vec3 eye; uniform vec4 base; uniform vec3 emi; uniform float cut; uniform int flat_; uniform float amb; uniform float nsc; uniform vec2 mr; in vec3 N; in vec3 W; in vec2 T; out vec4 o;
vec3 env(vec3 d,float r){ float h=d.y*.5+.5; vec3 c=mix(vec3(.05,.045,.045),vec3(.28,.33,.44),smoothstep(0.,1.,h)); vec3 s=normalize(vec3(.5,.65,.6)); c+=vec3(1.,.9,.75)*pow(max(dot(d,s),0.),mix(60.,3.,r))*mix(5.,.5,r); vec3 b=normalize(vec3(-.7,.25,-.7)); c+=vec3(.5,.65,1.)*pow(max(dot(d,b),0.),mix(40.,3.,r))*mix(3.,.5,r); return c; }
float D(float nh,float a){ float a2=a*a; float d=nh*nh*(a2-1.)+1.; return a2/(3.1416*d*d); }
void main(){ vec4 d=texture(tD,T)*vec4(1.); if(d.a*base.a<cut) discard; vec3 b=pow(d.rgb,vec3(2.2))*base.rgb; vec3 orm=texture(tO,T).rgb; vec3 n=normalize(N); if(flat_==1){ b=base.rgb; orm=vec3(1.,.7,0.); }
 vec3 dp1=dFdx(W),dp2=dFdy(W); vec2 du1=dFdx(T),du2=dFdy(T); vec3 g=cross(dp1,dp2); if(dot(g,eye)<0.) g=-g; if(dot(n,eye)<0.&&dot(n,g)<0.) n=-n; 
 vec3 p2=cross(dp2,n),p1=cross(n,dp1); vec3 t=p2*du1.x+p1*du2.x, bt=p2*du1.y+p1*du2.y; float iv=inversesqrt(max(max(dot(t,t),dot(bt,bt)),1e-20)); vec3 nm=texture(tN,T).xyz*2.-1.; nm.xy*=nsc; if(flat_==0) n=normalize(t*iv*nm.x-bt*iv*nm.y+n*nm.z);
 float r=clamp(orm.g*mr.y,.05,1.),m=orm.b*mr.x; vec3 F0=mix(vec3(.04),b,m); vec3 v=eye; float nv=max(dot(n,v),.02); vec3 c=vec3(0.);
 vec3 L[3]=vec3[3](normalize(vec3(.5,.75,.65)),normalize(vec3(-.7,.35,-.6)),normalize(vec3(.8,.1,-.5))); vec3 I[3]=vec3[3](vec3(1.,.93,.82)*2.6,vec3(.5,.65,1.)*1.8,vec3(1.,.5,.2)*.5);
 for(int i=0;i<3;i++){ vec3 h=normalize(L[i]+v); float nl=max(dot(n,L[i]),0.),nh=max(dot(n,h),0.); float a=r*r; vec3 F=F0+(1.-F0)*pow(1.-max(dot(h,v),0.),5.); float k=a*.5; float G=1./((nl*(1.-k)+k)*(nv*(1.-k)+k)); c+=(b*(1.-m)/3.1416*(1.-F)+F*min(D(nh,a),40.)*G*.25)*I[i]*nl; }
 vec3 F=F0+(max(vec3(1.-r),F0)-F0)*pow(1.-nv,5.); c+=orm.r*amb*(b*(1.-m)*env(n,1.)+F*env(reflect(-v,n),r)); vec3 e=pow(texture(tE,T).rgb,vec3(2.2))*emi; c=c*1.35; c+=e; c=c*(1.+c*.12)/(1.+c); o=vec4(pow(c,vec3(1./2.2)),1.); }'''
class V:
    def __init__(s):
        s.c=moderngl.create_standalone_context(); s.p=s.c.program(VS,FS); s.tx={}; s.c.enable(moderngl.DEPTH_TEST); s.c.disable(moderngl.CULL_FACE); s.one=s.tex(np.full((1,1,4),255,np.uint8)); s.nrm=s.tex(np.array([[[128,128,255,255]]],np.uint8)); s.blk=s.tex(np.zeros((1,1,4),np.uint8)); s.orm=s.tex(np.array([[[255,255,255,255]]],np.uint8))
    def tex(s,a): t=s.c.texture((a.shape[1],a.shape[0]),4,a.tobytes()); t.build_mipmaps(); t.anisotropy=8; return t
    def mats(s,g):
        out=[]; im={}
        def T(i,dflt):
            if i is None: return dflt
            k=g.j['textures'][i['index']]['source']
            if k not in im: im[k]=s.tex(np.asarray(Image.open(io.BytesIO(g.image(k)[0])).convert('RGBA')))
            return im[k]
        for m in g.j.get('materials',[]):
            p=m.get('pbrMetallicRoughness',{}); st=m.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1.); ef=np.array(m.get('emissiveFactor',[0,0,0]),float)*st
            out.append(dict(d=T(p.get('baseColorTexture'),s.one),o=T(p.get('metallicRoughnessTexture'),s.orm),n=T(m.get('normalTexture'),s.nrm),e=T(m.get('emissiveTexture'),s.one),base=p.get('baseColorFactor',[1,1,1,1]),emi=tuple(ef),cut=m.get('alphaCutoff',.5) if m.get('alphaMode')=='MASK' else 0.,mr=(p.get('metallicFactor',1.),p.get('roughnessFactor',1.)),nsc=m.get('normalTexture',{}).get('scale',1.)))
        return out or [None]
    def draw(s,items,d,centre,size,W,H,bg=(.115,.125,.15),amb=1.,flip=1):
        """items: (P,N,UV,F,mat or colour). size = metres across the picture width"""
        d=np.asarray(d,float); d=d/np.linalg.norm(d); u0=np.array([0,1.,0]) if abs(d[1])<.98 else np.array([0,0,-1. if d[1]>0 else 1.]); r=np.cross(u0,d); r/=np.linalg.norm(r); u=np.cross(d,r); hx=size/2; hy=hx*H/W
        M=np.eye(4); M[0,:3],M[1,:3],M[2,:3]=r,u,d; M[:3,3]=-M[:3,:3]@np.asarray(centre,float); VP=np.diag([1/hx,1/hy,-1/30,1.])@M
        ms=s.c.renderbuffer((W,H),4,samples=8); dp=s.c.depth_renderbuffer((W,H),samples=8); fb=s.c.framebuffer(ms,dp); tx=s.c.texture((W,H),4); f2=s.c.framebuffer(tx); fb.use(); fb.clear(*bg,1.); pr=s.p; pr['VP'].write(VP.T.astype('f4').tobytes()); junk=[]
        def st(k,v):
            if k in pr: pr[k].value=v
        st('eye',tuple(d)); st('amb',amb)
        for k,(t) in enumerate(('tD','tO','tN','tE')): st(t,k)
        for P,N,UV,F,m in items:
            b=s.c.buffer(np.hstack([P,N,UV]).astype('f4').tobytes()); i=s.c.buffer(np.asarray(F).astype('u4').tobytes()); a=s.c.vertex_array(pr,[(b,'3f 3f 2f','p','n','uv')],i); junk+=[a,b,i]
            if isinstance(m,dict): st('flat_',0); st('base',tuple(m['base'])); st('emi',m['emi']); st('cut',m['cut']); st('mr',tuple(m['mr'])); st('nsc',m['nsc']); m['d'].use(0); m['o'].use(1); m['n'].use(2); m['e'].use(3)
            else: st('flat_',1); st('base',(*(m if m is not None else (.6,.6,.6)),1.)); st('emi',(0.,0.,0.)); st('cut',0.); st('mr',(1.,1.)); s.one.use(0); s.one.use(1); s.nrm.use(2); s.blk.use(3)
            a.render()
        s.c.copy_framebuffer(f2,fb); im=Image.frombytes('RGBA',(W,H),f2.read(components=4)).transpose(Image.FLIP_TOP_BOTTOM).convert('RGB'); [x.release() for x in junk+[fb,f2,ms,dp,tx]]; return im
FT=ImageFont.load_default(size=13)
def load_char(path):
    g=Glb(path); J=g.j['skins'][0]['joints']; N=g.j['nodes']; par=g.parents(); m={n:k for k,n in enumerate(J)}
    sk=Skeleton([N[i]['name'] for i in J],[m.get(par.get(i),-1) for i in J],[N[i].get('translation',[0,0,0]) for i in J],[N[i].get('rotation',[0,0,0,1]) for i in J])
    ibm=np.asarray(g.acc(g.j['skins'][0]['inverseBindMatrices']),float).reshape(-1,4,4).transpose(0,2,1); return g,sk,ibm,load_static(path,g)
def load_static(path,g=None):
    g=g or Glb(path); ms=[]
    for n in g.j['nodes']:
        if 'mesh' in n:
            p=g.j['meshes'][n['mesh']]['primitives'][0]; a=p['attributes']; P=np.asarray(g.acc(a['POSITION']),float); Nn=np.asarray(g.acc(a['NORMAL']),float)
            if 'JOINTS_0' not in a:
                if 'scale' in n: P=P*n['scale']
                if 'rotation' in n: q=R.from_quat(n['rotation']); P=q.apply(P); Nn=q.apply(Nn)
                if 'translation' in n: P=P+n['translation']
            d=dict(name=n.get('name',''),P=P,N=Nn,UV=np.asarray(g.acc(a['TEXCOORD_0']),float),F=np.asarray(g.acc(p['indices'])).reshape(-1,3).astype(int),mat=p.get('material',0))
            if 'JOINTS_0' in a: d.update(J=np.asarray(g.acc(a['JOINTS_0'])).astype(int),W=np.asarray(g.acc(a['WEIGHTS_0']),float))
            ms.append(d)
    return ms
def skin(sk,ibm,m,rot,t):
    G,Q=sk.fk(rot,t); M=np.zeros((len(G),4,4)); M[:,:3,:3]=R.from_quat(Q).as_matrix(); M[:,:3,3]=G; M[:,3,3]=1; M=M@ibm; A=(M[m['J']]*m['W'][...,None,None]).sum(1)
    P=np.einsum('nij,nj->ni',A[:,:3,:3],m['P'])+A[:,:3,3]; N=np.einsum('nij,nj->ni',A[:,:3,:3],m['N']); return P,N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
def ual():
    f=SCRATCH+'/out/rig-enemies/clips.pkl'
    if not os.path.exists(f): pickle.dump(all_ual_clips(30),open(f,'wb'))
    return pickle.load(open(f,'rb'))
def on_char(sk,cl,f,sc):
    """canonical clip on a character: rotations unchanged, root/pelvis translation x motion_scale"""
    rot=sk.r.copy(); t=sk.t.copy(); r,_=cl.pose(f)
    for i,n in enumerate(cl.skel.names):
        if n in sk.ix: rot[sk.ix[n]]=r[i]
    for b,v in cl.pos.items(): t[sk.ix[b]]=v[f]*sc
    return rot,t
def capsule_wire(A,B,r):
    d=B-A; L=np.linalg.norm(d); z=d/L if L>1e-6 else np.array([0,1.,0]); x=np.cross(z,[1,0,0] if abs(z[0])<.8 else [0,1.,0]); x/=np.linalg.norm(x); y=np.cross(z,x); out=[]
    def line(p,w=.0028):
        p=np.array(p); T=np.gradient(p,axis=0); T/=np.maximum(np.linalg.norm(T,axis=1,keepdims=True),1e-9); a=np.cross(T,[.3,.5,.8]); a/=np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-9); b=np.cross(T,a); n=len(p); V_=np.vstack([p+a*w,p-a*.5*w+b*.87*w,p-a*.5*w-b*.87*w]); F=[]
        for i in range(n-1):
            for k in range(3): a0,b0=i+k*n,i+((k+1)%3)*n; F+= [(a0,b0,a0+1),(b0,b0+1,a0+1)]
        out.append((V_,np.array(F)))
    t=np.linspace(0,2*np.pi,25)
    for e in (A,(A+B)/2,B): line([e+r*(x*np.cos(q)+y*np.sin(q)) for q in t])
    h=np.linspace(0,np.pi/2,8)
    for w in (x,y,-x,-y): line([A+r*(w*np.sin(q)-z*np.cos(q)) for q in h]+[B+r*(w*np.cos(q)+z*np.sin(q)) for q in h])
    P=[];F=[];o=0
    for v,f in out: P.append(v); F.append(f+o); o+=len(v)
    return np.vstack(P),np.vstack(F)
def grid(out,path,views,N=800,amb=1.8,items=None,lines=True):
    v=V(); g=Glb(path) if path else None; mt=v.mats(g) if g else None; it=items or [(m['P'],m['N'],m['UV'],m['F'],mt[m['mat']]) for m in load_static(path,g)]; ims=[]
    for w in views:
        n,D,c,s=w.split('|'); D=[float(x) for x in D.split(',')]; c=[float(x) for x in c.split(',')]; s=float(s); im=v.draw(it,D,c,s,N,N,bg=(.27,.29,.33),amb=amb); d=ImageDraw.Draw(im); px=N/s; st=.1 if s>1 else .05 if s>.45 else .02 if s>.15 else .01
        D=np.array(D)/np.linalg.norm(D); ax=('x',1) if D[2]>.9 else ('x',-1) if D[2]<-.9 else ('z',-1) if D[0]>.9 else ('z',1) if D[0]<-.9 else ('x',1) if D[1]>.9 else ('x',1) if D[1]<-.9 else None
        if ax and lines:
            hc=c[0] if ax[0]=='x' else c[2]; k=math.floor((hc-s/2)/st)
            while k*st<hc+s/2+st:
                p=N/2+(k*st-hc)*ax[1]*px; d.line((p,0,p,N),fill=(230,220,60) if k%5==0 else (120,135,70)); d.text((p+2,2),f'{ax[0]}{k*st:.2f}',fill=(255,255,255),font=FT); k+=1
            va,vn=(c[1],'y') if abs(D[1])<.9 else (c[2],'z'); sg=1 if vn=='y' else (-1 if D[1]>0 else 1); k=math.floor((va-s/2)/st)
            while k*st<va+s/2+st: p=N/2-(k*st-va)*sg*px; d.line((0,p,N,p),fill=(230,220,60) if k%5==0 else (120,135,70)); d.text((2,p+1),f'{vn}{k*st:.2f}',fill=(255,255,255),font=FT); k+=1
        d.text((N//2-20,N-18),n,fill=(0,255,255),font=FT); ims.append(im)
    c=min(len(ims),3); r=-(-len(ims)//c); I=Image.new('RGB',(N*c,N*r)); [I.paste(i,(N*(k%c),N*(k//c))) for k,i in enumerate(ims)]; I.save(out,quality=88)
VW=dict(front=(0,.05,1),back=(0,.05,-1),left=(1,.05,0),right=(-1,.05,0),q=(.65,.2,.8),qb=(.65,.2,-.8),q2=(-.65,.2,.8),qb2=(-.65,.2,-.8),top=(0,1,.01),low=(.3,-.35,1))
def strip(out,path,spec,views,cols,px,size,hurt=None,hide=(),cy=.95,anim=None,amb=1.,extra=None,bones=None,weapon=None,on=None):
    v=V(); g,sk,ibm,ms=load_char(path); mt=v.mats(g); WP=[]
    for w in (weapon or '').split(','):
        if w: f,b=w.rsplit('@',1); wg=Glb(f); wm=v.mats(wg); WP+=[(x,wm[x['mat']],b) for x in load_static(f,wg)]
    sc=sk.fk()[0][sk.ix['pelvis']][1]/.917 if 'pelvis' in sk.ix else 1.; poses=[]
    if spec=='BIND': poses=[('bind',0,sk.r,sk.t)]
    else:
        C=load_clips(path,sk,30) if anim=='own' else load_clips(anim,None,30) if anim else ual()
        for part in spec.split('|'):
            n,fr=part.split(':'); c=C.get(n)
            if c is None: print('MISSING',n); continue
            for x in fr.split(','): f=int(round(float(x)*(c.frames-1))); poses.append((n,float(x),*(c.pose(f) if anim=='own' else on_char(sk,c,f,sc))))
    cols=1 if len(poses)==1 else cols; rows=-(-len(poses)//cols); vs=views.split(','); I=Image.new('RGB',(cols*px*(len(vs) if len(poses)==1 else 1),rows*px*(1 if len(poses)==1 else len(vs))))
    for i,p in enumerate(poses):
        G,Q=sk.fk(p[2],p[3]); pel=G[sk.ix.get('pelvis',0)]; it=[]
        for m in ms:
            if m['name'] in hide: continue
            P,N=skin(sk,ibm,m,p[2],p[3]); it.append((P,N,m['UV'],m['F'],mt[m['mat']]))
        for x,wm,b in WP: j=sk.ix[b]; q=R.from_quat(Q[j]); it.append((q.apply(x['P'])+G[j],q.apply(x['N']),x['UV'],x['F'],wm))
        cc=(G[sk.ix[on]][0],G[sk.ix[on]][1],G[sk.ix[on]][2]) if on else (pel[0],cy,pel[2])
        if hurt:
            for h in hurt['hurtboxes']: j=sk.ix[h['bone']]; q=R.from_quat(Q[j]); a,b=q.apply(h['a'])+G[j],q.apply(h['b'])+G[j]; w,f=capsule_wire(a,b,h['r']); it.append((w,np.tile([0,1.,0],(len(w),1)),np.zeros((len(w),2)),f,(1.,.12,.08)))
        if extra: it+=extra(sk,G,Q,mt)
        for k,vn in enumerate(vs):
            if '@' in vn: a,e=[math.radians(float(x)) for x in vn.split('@')]; D=(math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e))
            else: D=VW[vn]
            im=v.draw(it,D,cc,size,px,px,amb=amb); ImageDraw.Draw(im).text((4,3),f'{p[0]} {p[1]:.2f} {vn}',fill=(255,230,60),font=FT)
            I.paste(im,((k if len(poses)==1 else i%cols)*px,(0 if len(poses)==1 else i//cols+k*rows)*px))
    I.save(out,quality=90)
if __name__=='__main__':
    A=sys.argv[1:]; opt={}; 
    for k in ('--hurt','--hide','--cy','--anim','--amb','--px','--weapon','--on'):
        if k in A: i=A.index(k); opt[k[2:]]=A[i+1]; del A[i:i+2]
    if A[0]=='grid': grid(A[1],A[2],A[3:],N=int(opt.get('px',800)),amb=float(opt.get('amb',1.8)))
    else: strip(A[1],A[2],A[3],A[4],int(A[5]),int(A[6]),float(A[7]),hurt=json.load(open(opt['hurt'])) if 'hurt' in opt else None,hide=opt.get('hide','').split(','),cy=float(opt.get('cy',.95)),anim=opt.get('anim'),weapon=opt.get('weapon'),on=opt.get('on'),amb=float(opt.get('amb',1.)))
