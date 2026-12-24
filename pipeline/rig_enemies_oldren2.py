# continuation of rig_enemies_oldren.py (exec'd there)
sw=(np.abs(m.P[:,0])<.16)&(m.P[:,2]>.30)&(m.P[:,1]<.24); m.P[:,1]-=np.where(sw,.030*smooth(m.P[:,1],.20,-.45),0)          # the blade tip stands in the ground
P=m.P; X,Y,Z=P.T; cp=m.tags['cape']; cv_=P[cp>.5]; CY=[.500,.215,-.085,-.385,-.665]; hw=lambda y:np.interp(y,[-.66,-.45,-.2,0,.3,.5],[.60,.655,.585,.455,.305,.205]); cols=[]
for u in (.72,0,-.72):
    pts=[]
    for y in CY: x=hw(y)*u; q=cv_[(np.abs(cv_[:,1]-y)<.06)&(np.abs(cv_[:,0]-x)<.09)]; pts.append((x,y,np.median(q[:,2]) if len(q) else pts[-1][2]))
    cols.append(M_(np.array(pts)))
sk=Skeleton(['root'],[-1],[[0,0,0]],[[0,0,0,1]]); I4=np.array([0,0,0,1.])
sk.add_bone('pelvis','root',M_((0,.10,.06)),I4); sk.add_bone('chest','pelvis',M_((0,.33,.05)),I4); sk.add_bone('head','chest',M_((0,.605,.045)),I4); capen=add_chains(sk,'cape',cols,'chest'); names=sk.names; G0,Q0=sk.fk(); al=lambda q:np.ones(len(q.P),bool)
# body: chest breathes, legs, forearms, fists and sword are planted
w=Weights(len(P),names); c=smooth(Y,.10,.46)*(1-smooth(Z,.17,.37)); w.set(al(m),dict(chest=c,pelvis=1-c)); w.W=m.smooth_field(w.W,4,.5)
cw=Weights(len(P),names); cloth_weights(M_(P),cols,'chest',capen,cw,al(m),root_pin=smooth(Y,.33,.52)); k=m.smooth_field((cp>.5).astype(float),3,.5)[:,None]; w.W=w.W*(1-k)+cw.W*k
# helmet, neck
hw_=Weights(len(helm.P),names); hw_.rigid(al(helm),'head')
neck=tube(np.array([(0,.53,.040),(0,.595,.040),(0,.645,.040),(0,.70,.044)]),[(.155,.105),(.128,.100),(.092,.092),(.074,.080)],18,(3.2,1.4),up0=(1,0,0)); nw=Weights(len(neck.P),names); nw.rigid(al(neck),'chest'); mail,MW=neck,[nw.W]
def madd(q,W): 
    global mail; q=q.copy(); q.tags={}; mail=mail+q; MW.append(W)
b_=ball((0,.700,.046),.070,14); q=Weights(len(b_.P),names); q.rigid(al(b_),'head'); madd(b_,q.W)
for me,W_ in ((helm,hw_.W),):
    c=hole_caps(me,.05,9.)
    if c is not None: si=c.tags['src'].round().astype(int); madd(c,W_[si])
hm=helm.copy(); hm.tags={}; bd=m.copy(); bd.tags={}
# ================= grade: black iron gone grey with ash, rust in every crease, tarnished brass edges, sun-bleached cape
SZ=2048; U=lambda a:up(a,SZ); MS=MatSet(); d=src.img['d']; o=src.img['orm']; L=lum(d); ras=uv_raster(src,1024); p=uv_bake(src,src.P,1024,ras); X_,Y_,Z_=[U(p[...,i]) for i in range(3)]; ny=U(uv_bake(src,unit(src.N),1024,ras)[...,1]); cv=U(np.clip(uv_bake(src,curvature(src),1024,ras),-1,1)); n1=U(noise3(p,6,4,61)); n2=U(noise3(p,30,4,62)); n3=U(noise3(p*[1,.15,1],100,3,63)); n4=U(noise3(p,150,2,64))
ck=np.clip(U(uv_bake(m,cp,1024)),0,1); gold=smooth(d[...,0]-d[...,2],.045,.14)*(1-ck); tab=((np.abs(X_)<.115)&(Y_<.13)&(Y_>-.42)&(((Z_>.165)&(Z_<.285))|(Z_<-.055))).astype(np.float32)*(1-ck)*(1-gold)
rel=np.clip(L/np.maximum(np.asarray(Image.fromarray((np.clip(L,0,1)*255).astype(np.uint8)).resize((128,128),Image.LANCZOS).resize((SZ,SZ),Image.BICUBIC)).astype(np.float32)/255,.03),.45,1.9)
steel=np.array([.335,.325,.315],np.float32)*(rel**.8*(.62+.55*n2))[...,None]; edge=smooth(cv,.03,.16)*smooth(n4*.6+n2*.4,.35,.6); steel=mix(steel,np.array([.56,.54,.51],np.float32),edge*.7)
rust=np.clip(smooth(n1*.45+n2*.55,.52,.70)*.75+smooth(-cv,.03,.15)*smooth(n2,.30,.55)*.8,0,1)*(1-edge*.7); rc=mix(np.array([.235,.110,.055],np.float32)*np.ones_like(d),np.array([.36,.185,.085],np.float32),n4)*(.65+.6*n3[...,None]); br=np.array([.50,.375,.200],np.float32)*(rel**.7*(.50+.65*n2))[...,None]; br=mix(br,np.array([.17,.165,.125],np.float32),smooth(n1*.5+n4*.5,.46,.62)*.6)
base=mix(steel,rc,rust*.85); base=mix(base,br,gold); dust=np.clip(smooth(ny,.35,.92)*smooth(n1*.5+n2*.5,.32,.58)*.85+smooth(Y_,-.62,-.84)*.55,0,1)*(1-ck); base=mix(base,np.array([.40,.385,.365],np.float32)*(.75+.4*n4[...,None]),dust*.80)
cl=np.array([.285,.240,.205],np.float32)*(np.clip(rel,.6,1.5)*(.55+.6*n1)*(.72+.56*n3))[...,None]; cl=mix(cl,np.array([.42,.395,.365],np.float32)*(.65+.6*n3[...,None]),smooth(n2*.4+n1*.6,.52,.70)*.45); cl=mix(cl,np.array([.085,.072,.064],np.float32),smooth(Y_+.12*(n2-.5),-.28,-.62)*.70); base=mix(base,cl,ck); lea=np.array([.205,.150,.110],np.float32)*(rel*(.6+.6*n3))[...,None]; base=mix(base,lea,tab)
vis=((Y_>.755)&(Y_<.785)&(Z_>.10)&(np.abs(X_)<.085)).astype(np.float32)*smooth(.16-L,0,.05); base=mix(base,base*.25,vis); soft=np.maximum(ck,tab); met=np.clip(.92*(1-rust*.75)*(1-dust*.8)*(1-soft),0,1); ro=np.clip(.50+.10*(n2-.5)-.10*edge+.30*rust+.35*dust,.3,1); ro=mix(ro[...,None],np.array([.95],np.float32),soft)[...,0]
mi=MS.add('oldren',base.astype(np.float32),np.dstack([o[...,0],ro,met]).astype(np.float32),src.img['n']); mt=mail_tile(512); mt=mt if isinstance(mt,tuple) else (mt,); mm=MS.add('mail',*mt[:3])
und=mail; und.P=M_(und.P); und._w=None; bd.P=M_(bd.P); bd._w=None; hm.P=M_(hm.P); hm._w=None
prims=[mkprim(bd,w,names,mi,'body'),mkprim(hm,hw_,names,mi,'helm'),mkprim(und,np.vstack(MW),names,mm,'mail')]
# ================= clips
def clip(name,T,ch,he,lift=None,loop=False,fps=30):
    n=int(round(T*fps))+1; t=np.arange(n)/fps; rot=np.tile(sk.r[None],(n,1,1)); pos={}
    for b,f in (('chest',ch),('head',he)): e=np.stack([np.broadcast_to(np.asarray(v,float),(n,)) for v in f(t)],1); rot[:,sk.ix[b]]=(R.from_quat(sk.r[sk.ix[b]])*R.from_euler('YXZ',e[:,[1,0,2]],degrees=True)).as_quat()
    pos['chest']=sk.t[sk.ix['chest']]+np.stack([0*t,(lift(t) if lift else 0*t),0*t],1); return Clip(name,sk,rot,pos,fps,loop)
tau=2*np.pi; br_=lambda t,T:(.5-.5*np.cos(tau*t/T+.35*np.sin(tau*t/T)))                               # slower out than in
sm=lambda t,a,b:(lambda u:u**3*(u*(6*u-15)+10))(np.clip((t-a)/(b-a),0,1)); key=lambda t,ks:sum((ks[i+1][1]-ks[i][1])*sm(t,ks[i+1][2],ks[i+1][0]) for i in range(len(ks)-1))+ks[0][1]
# euler = (pitch +down, yaw + to his left, roll) in degrees
T1=5.; idle=clip('idle',T1*2,lambda t:(-1.1*br_(t,T1),.35*np.sin(tau*t/(2*T1)),0),lambda t:(3+.8*br_(t,T1)+.5*np.sin(tau*t/(2*T1)+1),1.6*np.sin(tau*t/(2*T1)+.4),.6*np.sin(tau*t/(2*T1))),lambda t:.0075*br_(t,T1),True)
yk=[(0,0,0),(1.7,26,.3),(5.0,-22,2.9),(8.6,0,7.0)]; look=clip('look',10,lambda t:(-1.1*br_(t,T1),.16*key(t,yk),0),lambda t:(3+.8*br_(t,T1)-5*sm(t,.3,1.7)*(1-sm(t,7.,8.6)),key(np.maximum(t-.1,0),yk),-.05*key(t,yk)),lambda t:.0075*br_(t,T1))
talk=clip('talk',6,lambda t:(-1.0*br_(t,3.)+.5*np.sin(tau*t/3),.5*np.sin(tau*t/6),0),lambda t:(2.5+2.2*np.sin(tau*t/2+.4)*(.6+.4*np.sin(tau*t/6))+1.1*np.sin(tau*t/1.2),3.2*np.sin(tau*t/6+.8)+1.2*np.sin(tau*t/2),1.4*np.sin(tau*t/3)),lambda t:.007*br_(t,3.),True)
bow=clip('bow',3.6,lambda t:(3.2*sm(t,.1,1.1)*(1-sm(t,2.3,3.5)),0,0),lambda t:(3+17*sm(t,.0,1.0)*(1-sm(t,2.2,3.5)),0,1.5*sm(t,.2,1.1)*(1-sm(t,2.2,3.4))),lambda t:-.004*sm(t,.1,1.1)*(1-sm(t,2.3,3.5)))
save_character(ROOT+'/game/char/oldren.glb',sk,prims,images=MS.images,materials=MS.mats,clips=[idle,look,talk,bow])
g=M_; hb=[caps(sk,'head',g((0,.70,.055)),g((0,.80,.060)),.120),caps(sk,'chest',g((-.10,.52,.05)),g((.10,.52,.05)),.170),caps(sk,'pelvis',g((-.05,.24,.07)),g((.05,.24,.07)),.165)]
for s in (1,-1): hb+=[caps(sk,'pelvis',g((s*.155,.02,.06)),g((s*.185,-.42,.02)),.105),caps(sk,'pelvis',g((s*.195,-.42,.01)),g((s*.205,-.74,.0)),.085),caps(sk,'chest',g((s*.255,.56,.04)),g((s*.295,.36,.12)),.095),caps(sk,'pelvis',g((s*.27,.36,.16)),g((s*.06,.36,.40)),.075)]
hb+=[caps(sk,'pelvis',g((0,.15,.40)),g((0,-.80,.40)),.05)]
write_meta(ROOT+'/game/char/oldren.json','oldren',H,sk,hb,capen,[g((.035,.755,.165)),g((-.035,.755,.165))],'NPC. bones root, pelvis, chest, head + cape_0..2 x 4 rows (0 = his left, parent chest). Embedded clips: idle (10 s loop), look (10 s), talk (6 s loop), bow (3.6 s). Turn the head in code by rotating bone head about its local +Y (yaw, + = his left, keep within +-35 deg) and +X (pitch, + = down); all rest axes are world-aligned. Arms, sword and legs are planted.',clips=dict(idle=dict(len=10,loop=True),look=dict(len=10,loop=False),talk=dict(len=6,loop=True),bow=dict(len=3.6,loop=False)))
print('oldren ok: tris',sum(len(p['I']) for p in prims),'verts',sum(len(p['P']) for p in prims),'bones',len(names),'size MB',round(os.path.getsize(ROOT+'/game/char/oldren.glb')/1e6,1),'top',bd.P[:,1].max().round(3),hm.P[:,1].max().round(3),'min',bd.P.min(0).round(3))
