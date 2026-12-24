"""Hollow Bones: anatomical skeleton (mint human-skeletal-system) cut into its real bones at the joints, every bone rigid,
sinew balls in the joints, finger bones that really close into a fist; dressed with the skeleton-warrior's helmet and loincloth
and the skeleton-mage's torn cowl. Run: python pipeline/rig_enemies_bones.py"""
from rig_enemies_lib import *
H=1.75; TOP=.9535; SOLE=-.9015; SC=H/(TOP-SOLE)              # source units -> metres (skull top = 1.75 m)
src=load_mint('human-skeletal-system')
# ---- cut the display plate off (feet are fused into it)
m=src.clip(src.P[:,1]-(SOLE+.0005),cap=True); c,l=m.comps(); m=m.faces(l[m.F[:,0]]==np.argmax(np.bincount(l)))
# ---- landmarks (left side; measured on grid renders of the source)
LM=dict(shoulder=(.181,.603,-.076),elbow=(.212,.281,-.098),wrist=(.232,.012,-.028),hip=(.100,.032,.003),knee=(.084,-.428,-.042),ankle=(.083,-.846,-.050))
def fields(P):
    """joint boundaries as scalar fields, >0 = distal side"""
    X=np.abs(P[:,0]); Y,Z=P[:,1],P[:,2]
    sh=np.minimum((X-.17)*.845+(Z+.08)*.535, .634+np.minimum(0,(Z+.05)*.25)-Y); sh=np.where(Y<.558,X-.177,sh)
    el=np.maximum(.2635-Y,np.minimum(np.minimum(-.1265-Z,.279-Y),.0215-np.abs(X-.2055)))
    wr=.0125+.6*np.minimum(0,Z+.042)-Y
    hip=X-np.interp(Y,[-.05,0,.015,.052,.064],[.0955,.0955,.094,.103,.2])
    kn=np.where(Z>.004,-.4625,-.447)-Y; an=-.842-2*np.maximum(0,.066-X)-Y
    return dict(shoulder=sh,elbow=el,wrist=wr,hip=hip,knee=kn,ankle=an)
SEED=dict(shoulder=(.205,.45,-.08),elbow=(.225,.15,-.05),wrist=(.23,-.02,-.02),hip=(.11,-.2,0),knee=(.085,-.6,-.03),ankle=(.09,-.88,.05))
RAD=dict(shoulder=.09,elbow=.07,wrist=.05,hip=.1,knee=.1,ankle=.09)
parts={}; rest=m; J={}                                      # J = joint positions in source units
def cut(mesh,j,sg):
    k=np.array([sg,1,1.]); a,b=mesh.cut_at(fields(mesh.P)[j],np.array(SEED[j])*k,np.array(LM[j])*k,RAD[j]); assert len(b.P)>50 and len(a.P)>50,(j,sg); return a,b
# the skull comes off first (thinnest neck between the occiput and the atlas), otherwise the girdle cut would grab the temples
x,y_,z_=np.abs(rest.P[:,0]),rest.P[:,1],rest.P[:,2]; f=rest.mincut((y_>.785)|((y_>.703)&(z_>-.045)&(x<.09)),(y_<.745)&(z_<-.055)); skull,rest=rest.clip(f,cap=True),rest.clip(-f,cap=True)
for s,sg in (('l',1),('r',-1)):
    arm,rest=cut(rest,'shoulder',sg); fore,parts['upperarm_'+s]=cut(arm,'elbow',sg); parts['hand_'+s],parts['lowerarm_'+s]=cut(fore,'wrist',sg)
    leg,rest=cut(rest,'hip',sg); shank,parts['thigh_'+s]=cut(leg,'knee',sg); parts['foot_'+s],parts['calf_'+s]=cut(shank,'ankle',sg)
    x,y_,z_=sg*rest.P[:,0],rest.P[:,1],rest.P[:,2]                                                        # clavicle + scapula: fused to the sternum and to a rib
    A=((x>.115)&(y_>.625))|((x>.10)&(z_<-.135)&(y_>.5)&(y_<.61))|((x>.045)&(x<.11)&(y_>.632)&(z_>-.045)&(z_<.0)); B=(x<.02)|((y_<.45)&(x<.2))|((z_>.03)&(y_<.62))
    f=rest.mincut(A,B&~A); girdle,rest=rest.clip(f,cap=True),rest.clip(-f,cap=True); print('girdle',sg,len(girdle.P),girdle.comps()[0],'rest',len(rest.P)); parts['clavicle_'+s]=girdle
    for b,k in (('upperarm','shoulder'),('lowerarm','elbow'),('hand','wrist'),('thigh','hip'),('calf','knee'),('foot','ankle')): J[f'{b}_{s}']=np.array(LM[k])*[sg,1,1]
if '--debug' in sys.argv: debug_glb(OUT+'/dbg_core.glb',parts['clavicle_l']+parts['clavicle_r']+rest,np.r_[np.ones(len(parts['clavicle_l'].P)),np.full(len(parts['clavicle_r'].P),2),np.zeros(len(rest.P))])
for k_,v_ in list(parts.items())+[('skull',skull),('core',rest)]:                      # nothing may be left floating with the wrong bone
    c_,l_=v_.comps(); n_=np.bincount(l_); print(k_,n_[np.argsort(-n_)][:5]) if c_>1 else None
parts['Head']=skull; parts['core']=rest
J.update(pelvis=(0,.020,-.045),spine_01=(0,.155,-.045),spine_02=(0,.255,-.048),spine_03=(0,.345,-.065),neck_01=(0,.655,-.095),Head=(0,.768,-.075))
for s,sg in (('l',1),('r',-1)): J['clavicle_'+s]=(sg*.024,.633,.0); J['ball_'+s]=(sg*.105,-.888,.115)
# ---- fingers: tips = geodesic maxima, one label per vertex, joints on the centreline; phalanges lengthened so the fist closes round a hilt
MCP=dict(index=-.110,middle=-.110,ring=-.107,pinky=-.100,thumb=-.050); FW={}
for s,sg in (('l',1),('r',-1)):
    h=parts['hand_'+s]; w,n=h.weld(); Q=h.wP(); G=np.zeros(n); G[w]=h.geo(h.P[:,1]>.004); e=h.edges(); hi=np.ones(n,bool); hi[e[:,0]]&=G[e[:,0]]>=G[e[:,1]]; hi[e[:,1]]&=G[e[:,1]]>=G[e[:,0]]
    hi=np.zeros(n)+np.inf; np.minimum.at(hi,e[:,0],G[e[:,0]]-G[e[:,1]]); np.minimum.at(hi,e[:,1],G[e[:,1]]-G[e[:,0]]); tips=[i for i in np.where((hi>=0)&(G>.09))[0]]
    tips=sorted(tips,key=lambda i:-Q[i][2]); assert len(tips)==5,(s,Q[tips]); nm=['thumb','index','middle','ring','pinky']; D=np.stack([h.geo(np.where(w==t)[0]) for t in tips],1); lab=np.argmin(D,1)
    P=h.P.copy(); lb=np.full(len(P),-1)
    for k,(t,f) in enumerate(zip(tips,nm)):
        q=(lab==k)&(h.P[:,1]<MCP[f]+(.004 if f!='thumb' else .03)); y0,yt=MCP[f],Q[t][1]; mid=lambda y:h.P[(lab==k)&(np.abs(h.P[:,1]-y)<.009)].mean(0)
        base=mid(y0); fr=(0,.41,.72,1) if f!='thumb' else (0,.5,1); L=1.28 if f!='thumb' else 1.12
        pts=[base]+[mid(y0+(yt-y0)*a) for a in fr[1:-1]]+[Q[t]]
        if f=='thumb': pts=[np.array([sg*.212,-.014,.012])]+pts
        for i,pp in enumerate(pts[:-1]): J[f'{f}_0{i+1}_{s}']=base+(pp-base)*L if (f!='thumb' or i>0) else pp
        J[f'{f}_04_leaf_{s}']=base+(pts[-1]-base)*L; u=smooth(MCP[f]+.004-h.P[:,1],0,.012) if f!='thumb' else smooth(MCP[f]+.004-h.P[:,1],0,.012)
        q2=(lab==k)&(h.P[:,1]<MCP[f]+.004); P[q2]=h.P[q2]+((base+(h.P[q2]-base)*L)-h.P[q2])*u[q2][:,None]; lb[(lab==k)&((h.P[:,1]<MCP[f]+.012) if f!='thumb' else (h.P[:,1]<-.006))]=k
    h.P=P; h._w=None; h.tags['fl']=lb.astype(float); FW[s]=nm
# ---- thicken: readable from a third-person camera
def inflate(me,d): me=me.copy(); q=me.copy().recompute_normals(); me.P=me.P+q.N*d; me._w=None; return me
for k in parts: parts[k]=inflate(parts[k],{'hand':.0016,'foot':.001,'uppe':.0032,'lowe':.0034,'thig':.003,'calf':.0034,'clav':.0022,'core':.0018}.get(k[:4],0))
# ---- assemble the skeleton body in metres
ORG=np.array([0,SOLE,-.045]); M_=lambda p:(np.asarray(p,float)-ORG)*SC
fit={k:M_(v) for k,v in J.items()}; fit['_scale']=SC*.95; sk=fit_skeleton(fit); add_sockets(sk,.93)
CL=[f'cloth_{c}_{r}' for c in range(6) for r in range(4)]
body=None; W=None; names=sk.names+CL
def add(me,fn):
    """fn(Weights, mask-all) fills the weights of this part"""
    global body,W
    w=Weights(len(me.P),names); fn(w,me); me=me.copy(); me.tags={'w':w.W}; body=me if body is None else body+me
def rigid(b): return lambda w,me: w.rigid(np.ones(len(me.P),bool),b)
def hand(s):
    def f(w,me):
        w.rigid(np.ones(len(me.P),bool),'hand_'+s); lb=me.tags['fl'].round().astype(int)
        for k,f_ in enumerate(FW[s]):
            q=np.where(lb==k)[0]; pts=[J[f'{f_}_0{i}_{s}'] for i in (1,2,3)]+[J[f'{f_}_04_leaf_{s}']]; cur=np.zeros(len(q))
            for i in range(3):          # signed distance past joint i along the phalanx (bisector plane), narrow blend
                a=np.asarray(pts[i]); d=unit(np.asarray(pts[i+1])-a); d0=unit(a-np.asarray(pts[i-1])) if i else d; n=unit(d+d0); cur=np.maximum(cur,0)+smooth((me.P[q]-a)@n,-.0035,.0035)
            seq=['hand_'+s]+[f'{f_}_0{i}_{s}' for i in (1,2,3)]; w.W[q]=0
            for i in range(4): w.W[q,w.ix[seq[i]]]=np.clip(1-np.abs(cur-i),0,1)
    return f
def core(w,me):
    y=me.P[:,1]; a=smooth(y,.150,.178); b=smooth(y,.235,.268); c=smooth(y,.330,.365); n=smooth(y,.655,.690)*(np.abs(me.P[:,0])<.045)*(me.P[:,2]<-.055)
    w.set(np.ones(len(y),bool),dict(pelvis=1-a,spine_01=a*(1-b),spine_02=b*(1-c),spine_03=c*(1-n),neck_01=n))
for k,v in parts.items():
    if k.startswith('hand'): add(v,hand(k[-1]))
    elif k=='core': add(v,core)
    elif k.startswith('foot'):
        def ft(w,me,s=k[-1]): t=smooth(me.P[:,2],.100,.128); w.set(np.ones(len(t),bool),{'foot_'+s:1-t,'ball_'+s:t})
        add(v,ft)
    else: add(v,rigid(k))
body.P=(body.P-ORG)*SC; body._w=None; body_W=body.tags.pop('w')
# ---- sinew: dried ligament balls inside the joints (also hide the cut faces)
sin=None; sW=[]
def sadd(me,bone,b2=None,f=0):
    global sin; w=Weights(len(me.P),names); w.rigid(np.ones(len(me.P),bool),bone)
    if b2: w.shift(bone,b2,f)
    sW.append(w.W); sin=me if sin is None else sin+me
for s,sg in (('l',1),('r',-1)):
    for j,b,b2,r,sq in (('shoulder','upperarm','clavicle',.030,(1,1,1)),('elbow','lowerarm','upperarm',.0235,(1.25,.9,1)),('wrist','hand','lowerarm',.0165,(.8,.8,1.35)),('hip','thigh','pelvis',.030,(1,1,1)),('knee','calf','thigh',.032,(1.15,.8,1)),('ankle','foot','calf',.0225,(1.05,.8,1.1))):
        p=np.array(LM[j])*[sg,1,1]; sadd(ball(M_(p),r*SC,12,sq),f'{b}_{s}',b2 if b2=='pelvis' else f'{b2}_{s}',.5)
sadd(ball(M_((0,.772,-.088)),.024*SC,12,(1.1,.7,1.2)),'Head','neck_01',.5)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rig_enemies_bones2.py')).read())
