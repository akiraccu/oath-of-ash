# continuation of rig_enemies_bones.py (exec'd there): dressing, textures, export, metadata
G0,Q0=sk.fk()
# ---- helmet (skeleton-warrior): metal faces of the head, horns sawn off
sw=load_mint('skeleton-warrior'); h_=sw.clip(sw.P[:,1]-.645)
def ell(P): y=P[:,1]; a=np.interp(y,[.84,.86,.90,.93,.962],[.1125,.110,.094,.077,.045]); b=np.interp(y,[.84,.90,.93,.965],[.137,.121,.103,.06]); return np.hypot((P[:,0]+.02)/a,(P[:,2]-.174)/b)
h_=h_.clip(np.where(h_.P[:,1]>.846,1.004-ell(h_.P),1.),cap=True); pc=h_.P[h_.F].mean(1); ax=np.abs(pc[:,0]+.02)       # horns sawn off flush
q=shell_sphere(h_,(-.02,.80,.165),[near(h_,(-.02,.85,.32)),near(h_,(.1,.8,.16)),near(h_,(-.14,.8,.16)),near(h_,(-.02,.72,.02)),near(h_,(.1,.7,.12)),near(h_,(-.14,.7,.12))],cell=.003,jump=.0065,R0=.13,el=(-1.45,1.55))
q|=(pc[:,1]>.846); q&=~((pc[:,1]<.757)&(pc[:,2]>.15)&(ax<.099)); q&=~((pc[:,1]<.674)&(pc[:,2]<.1)&(ax<.09)); hm=h_.faces(q); c_,l_=hm.comps(); hm=hm.faces(np.isin(l_[hm.F[:,0]],np.where(np.bincount(l_)>150)[0]))
helm=hm.xform(t=(.02,-.757,-.174)).xform(R.from_euler('x',4,degrees=True),t=(0,.866,-.040),sc=.905); helm.P=(helm.P-ORG)*SC; helm._w=None
# ---- torn cowl (skeleton-mage): outer cloth layer only, drawn in at the neck
sm=load_mint('skeleton-mage-character'); t=sm.clip(.598+.02*(noise3(sm.P,26,3,4)-.5)-sm.P[:,1]); q=shell_sphere(t,(0,.36,.02),[near(t,(0,.35,.2)),near(t,(.24,.47,0)),near(t,(-.24,.47,0))],jump=.0055); pc=t.P[t.F].mean(1)
HEM=[(-.4,.37),(-.2,.36),(-.165,.345),(-.135,.273),(-.115,.278),(-.10,.252),(-.06,.247),(-.03,.222),(-.015,.170),(.01,.170),(.025,.225),(.05,.247),(.08,.237),(.09,.287),(.14,.317),(.19,.372),(.4,.372)]
q&=~((pc[:,2]>.0)&below(pc,HEM)); q&=~((pc[:,2]>.03)&(pc[:,1]>.487+6.5*pc[:,0]**2)&(np.abs(pc[:,0])<.125)); cw=t.faces(q); c_,l_=cw.comps(); cw=cw.faces(l_[cw.F[:,0]]==np.argmax(np.bincount(l_)))
y=cw.P[:,1]; k=1-.50*smooth(y,.47,.612); cw.P[:,0]*=k*.90; cw.P[:,2]=-.005+(cw.P[:,2]-.02)*(1-.45*smooth(y,.47,.612))*.86-.045*smooth(y,.45,.60); cw.P[:,1]=y*.92+.150-.012*smooth(np.abs(cw.P[:,0]),.10,.2); cw._w=None
cw.P=(cw.P-ORG)*SC; cw._w=None; cy_=M_((0,.47,-.03)); lift_radial(cw,body.P[(body.P[:,1]>1.10)&(body.P[:,1]<1.50)&((np.abs(body.P[:,0])<.155)|(body.P[:,1]>G0[sk.ix['upperarm_l']][1]-.03))],cy_,margin=.026,ang=.17,sm=4)
# ---- loincloth: front and back panels, plus a twisted rope round the iliac crests
col=face_color(sw,sw.img['d']); L=lum(col); sat=(col.max(1)-col.min(1))/np.maximum(col.max(1),.01); pc=sw.P[sw.F].mean(1); lc=sw.faces((L<.32)&(sat>.33)&(np.abs(pc[:,0]+.02)<.17)&(pc[:,1]<.17)); c_,l_=lc.comps(); pan={}
def rope_pt(a): return np.array([.166*np.sin(a),.182-.030*np.maximum(0,np.cos(a))**2+.006*np.sin(3*a),-.036+(.098 if np.cos(a)>0 else .104)*np.cos(a)])
for k in range(c_):
    p=lc.faces(l_[lc.F[:,0]]==k)
    if len(p.P)<200: continue
    front=p.P[:,2].mean()>-.03; x=(p.P[:,0]+.014)*1.12; y=p.P[:,1]; top=.095 if front else .138; f=(top-y)/(top+.521); zref=np.interp(y,[-.5,-.2,0,.1] if front else [-.5,-.2,0,.138],[.062,.055,.035,.018] if front else [-.17,-.16,-.15,-.135])
    ry=.163 if front else .176; rz=.068 if front else -.142; Y=ry-f*(.62 if front else .60); Z=rz+(p.P[:,2]-zref)*1.0+(.018 if front else -.030)*f-(np.abs(x)/.14)**2*(.030 if front else -.022)*(1-.6*f)
    p.P=np.stack([x*(1+.10*f),Y,Z],1); p.P=(p.P-ORG)*SC; p._w=None; p.recompute_normals(); pan['f' if front else 'b']=p
ang=np.linspace(0,2*np.pi,49)[:-1]; rp=np.array([M_(rope_pt(a)) for a in ang]); tw=lambda a,l:1+.16*np.cos(3*a+l*95)
rope=tube(rp,.0125,12,(1,9),closed=True,up0=(0,1,0),prof=tw); rope2=tube(np.array([M_(rope_pt(a))+np.array([0,-.019+.004*np.sin(5*a),.002*np.cos(a)]) for a in ang]),.0105,12,(1,9),closed=True,up0=(0,1,0),prof=tw)
tail=[M_(rope_pt(.55))+np.array([0,-.01-.035*i,.012+.004*i-.0006*i*i]) for i in range(8)]; rope=rope+rope2+tube(np.array(tail),np.linspace(.0105,.007,8),10,(1,9),prof=tw)+ball(tail[0]+np.array([0,-.004,.004]),.021,10,(1,.9,.8))
# ---- cloth chains: 0..2 front (their left to right), 3..5 back
chain={}
for pi,(kk,off) in enumerate((('f',0),('b',3))):
    p=pan[kk]; lo,hi=p.P.min(0),p.P.max(0)
    for c in range(3):
        xc=(1-c)*.085; pts=[]
        for r in range(5):
            y=hi[1]-.028-(hi[1]-.028-lo[1]-.05*(c!=1)-(.13 if c!=1 else .02))*r/4; qv=(np.abs(p.P[:,1]-y)<.045)&(np.abs(p.P[:,0]-xc)<.06); z=p.P[qv,2].mean() if qv.any() else pts[-1][2]; pts.append(np.array([xc*(1+.05*r),y,z]))
        chain[off+c]=np.array(pts); par='pelvis'
        for r in range(4):
            g=minrot([0,1,0],pts[r+1]-pts[r]) ; sk.add_bone(f'cloth_{off+c}_{r}',par,pts[r],g.as_quat()); par=f'cloth_{off+c}_{r}'
assert sk.names==names
cl=pan['f']+pan['b']; w=Weights(len(cl.P),names); nf=len(pan['f'].P); y=cl.P[:,1]; tp=np.r_[np.full(nf,pan['f'].P[:,1].max()),np.full(len(y)-nf,pan['b'].P[:,1].max())]; pin=1-smooth(tp-y,.015,.09)
for off,mk in ((0,np.arange(len(y))<nf),(3,np.arange(len(y))>=nf)): cloth_weights(cl.P,[chain[off+c] for c in range(3)],'pelvis',[[f'cloth_{off+c}_{r}' for r in range(4)] for c in range(3)],w,mk,root_pin=pin)
W_cl=w; W_rope=Weights(len(rope.P),names); W_rope.rigid(np.ones(len(rope.P),bool),'pelvis')
W_helm=Weights(len(helm.P),names); W_helm.rigid(np.ones(len(helm.P),bool),'Head')
# cowl follows the chest, its shoulder flaps partly follow the arms
W_cw=Weights(len(cw.P),names); x=cw.P[:,0]; y=cw.P[:,1]; ys=G0[sk.ix['upperarm_l']][1]; ed=smooth(np.abs(x),.035,.125); ar=smooth(np.abs(x),.13,.235); nk=smooth(y,ys+.055,ys+.095)*.55; d={'spine_03':(1-ed)*(1-nk),'neck_01':(1-ed)*nk}
for s,sg in (('l',1),('r',-1)): a=ed*(sg*x>0); low=smooth(ys-y,-.02,.10); d['upperarm_'+s]=a*ar*(.42+.25*low); d['clavicle_'+s]=a*(1-ar*(.42+.25*low))
W_cw.set(np.ones(len(x),bool),d); W_cw.W=cw.smooth_field(W_cw.W,6,.5)
# ================= textures
SZ=2048
def pos_tex(me,size=1024): ras=uv_raster(me,size); return uv_bake(me,me.P,size,ras)
bm=src; bp=uv_bake(bm,(bm.P-ORG)*SC,1024); X_,Y_,Z_=bp[...,0],bp[...,1],bp[...,2]
n1=noise3(bp,9,4,1); n2=noise3(bp,38,4,2); n3=noise3(bp*[1,.25,1],70,3,3)                        # stains, pits, streaks along the bone
d=src.img['d']; ao=src.img['orm'][...,0]; lu=lum(d); sat_=(d.max(2)-d.min(2))/np.maximum(d.max(2),.02); cart=smooth(lu,.70,.80)*smooth(.17-sat_,0,.06)        # white cartilage in the source
base=d*np.array([.60,.545,.46],np.float32)*(.80+.35*(lu[...,None]-.6)); U=lambda a:up(a,SZ)
grime=smooth(U(n1)*.62+U(n2)*.38,.40,.66); ash=smooth(U(n1),.50,.32)*.55
low=smooth(U(Y_),.42,.02)*.55; high=smooth(U(Y_),1.30,1.55)*.0
t=np.clip(grime*.72+low+(1-ao)*1.3,0,1); base=mix(base,base*np.array([.36,.29,.22],np.float32),t); base=mix(base,np.array([.31,.30,.29],np.float32)*(.8+.4*U(n2)[...,None]),ash*(1-t)*.65)
gr=np.array([.17,.112,.078],np.float32)*(.55+.9*U(n3)[...,None]); base=mix(base,gr,np.clip(cart*1.15,0,1))
base=mix(base,base*.5,smooth(U(noise3(bp,95,3,12)),.36,.25)*.55); base*=(.78+.42*U(n3))[...,None]
eyeC=[M_((sg*.036,.831,.046)) for sg in (1,-1)]; ed_=np.min([np.linalg.norm(bp-e,axis=2) for e in eyeC],0); sock=smooth(ed_,.036,.018); hd=smooth(Y_,1.50,1.54); base=mix(base,base*.12,U(sock*hd))
rough=np.clip(.66+.22*U(n1)-.10*U(n2)+.1*t-.18*cart,.3,1); orm=np.dstack([np.clip(ao*1.05-.05,0,1),rough,np.zeros_like(rough)]).astype(np.float32)
glow=np.exp(-(ed_/.0145)**2)*hd; em=np.dstack([glow*1.0,glow*.46,glow*.12]); orm[...,1]=np.maximum(orm[...,1],np.clip(up(glow.astype(np.float32),orm.shape[0])*3,0,1))
MS=MatSet(); m_b=MS.add('bones',base,orm,src.img['n'],em,estr=2.2,nscale=1.0)
# steel + rag share the skeleton-warrior set, the cowl has its own
sd=sw.img['d']; so=sw.img['orm']; sp=uv_bake(sw,sw.P,1024); r1=U(noise3(sp,11,4,5)); r2=U(noise3(sp,45,4,6)); sl=lum(sd); ss=(sd.max(2)-sd.min(2))/np.maximum(sd.max(2),.02); clo=smooth(.34-sl,0,.06)*smooth(ss,.30,.38)
steel=np.dstack([sl*.40,sl*.385,sl*.375]); rust=np.array([.235,.115,.055],np.float32)*(.5+r2[...,None]); rk=smooth(r1*.6+r2*.4,.50,.68)*.85; st=mix(steel,rust,rk); st=mix(st,st*.4,smooth(r2,.36,.26)); rag=sd*np.array([.62,.50,.46],np.float32)*(.55+.75*r1[...,None]); rag=mix(rag,np.array([.10,.09,.085],np.float32),smooth(r2,.55,.75)*.6)
sdd=mix(st,rag,clo); srm=np.dstack([so[...,0],np.where(clo>.5,.93,np.clip(.42+.45*rk+.15*r2,.2,1)),np.where(clo>.5,0,.95*(1-rk*.85))]).astype(np.float32); m_s=MS.add('steelrag',sdd,srm,sw.img['n'],size=2048)
md=sm.img['d']; mp=uv_bake(sm,sm.P,1024); q1=U(noise3(mp,8,4,8)); q2=U(noise3(mp,60,3,9)); ml=lum(md); cwd=ml[...,None]*np.array([.98,.80,.66],np.float32)*(.45+.75*q1[...,None])*(.8+.35*q2[...,None])*.95; cwd=mix(cwd,np.array([.20,.185,.17],np.float32)*(.6+.6*q2[...,None]),smooth(q1,.55,.75)*.55)
q3=U(noise3(mp*[1,.35,1],150,3,21)); q4=U(noise3(mp,22,4,22)); Ym=U(mp[...,1])
cwd=cwd*(.62+.76*q3[...,None]); cwd=mix(cwd,np.array([.265,.25,.235],np.float32)*(.65+.6*q3[...,None]),smooth(Ym+.10*(q4-.5),.46,.57)*.50)      # ash settled on the shoulders
cwd=mix(cwd,np.array([.060,.040,.032],np.float32),smooth(q4,.56,.70)*.62); cwd=mix(cwd,cwd*.42,smooth(Ym+.09*(q4-.5),.36,.24)*.85)                              # dried stains, wet dirty hem
m_c=MS.add('cowl',cwd,np.dstack([sm.img['orm'][...,0],np.full_like(ml,.94),np.zeros_like(ml)]).astype(np.float32),sm.img['n'],size=2048)
g_=np.stack(np.meshgrid(np.linspace(0,1,512),np.linspace(0,1,512)),-1); fb=noise2(512,512,6,5,3); st_=noise2(512,64,24,3,4); st_=np.asarray(Image.fromarray(st_).resize((512,512),Image.BICUBIC)); sn=(np.array([.145,.085,.055],np.float32)*(.45+.6*fb[...,None]+.55*st_[...,None])); 
m_n=MS.add('sinew',sn,np.dstack([np.ones((512,512)),.62+.3*fb,np.zeros((512,512))]).astype(np.float32))
rx=g_[...,0]; ry_=g_[...,1]; rop=(.5+.5*np.sin((rx*3+ry_*2)*2*np.pi))[...,None]*np.array([.12,.10,.075],np.float32)+np.array([.10,.082,.062],np.float32)*(.5+.7*fb[...,None]); m_r=MS.add('rope',rop.astype(np.float32),np.dstack([np.ones((512,512)),np.full((512,512),.95),np.zeros((512,512))]).astype(np.float32))
# ================= export
def prim(me,W_,mat,name):
    w=Weights(0,names); w.W=W_ if isinstance(W_,np.ndarray) else W_.W; J_,w4=w.finish(); return dict(P=me.P,N=unit(me.N),UV=me.UV,I=me.F,J=J_,W=w4,material=mat,name=name)
prims=[prim(body,body_W,m_b,'body'),prim(sin,np.vstack(sW),m_n,'sinew'),prim(helm,W_helm,m_s,'helm'),prim(cw,W_cw,m_c,'cowl'),prim(cl,W_cl,m_s,'rags'),prim(rope,W_rope,m_r,'rope')]
save_character(ROOT+'/game/char/bones.glb',sk,prims,images=MS.images,materials=MS.mats)
# ================= hurtboxes + meta
P_,Q_=sk.fk(); g=lambda b:P_[sk.ix[b]]; hb=[]
hb.append(caps(sk,'Head',M_((0,.845,-.045)),M_((0,.875,-.045)),.112)); hb.append(caps(sk,'spine_03',M_((0,.43,-.03)),M_((0,.56,-.035)),.150)); hb.append(caps(sk,'spine_01',M_((0,.18,-.045)),M_((0,.32,-.045)),.060)); hb.append(caps(sk,'pelvis',M_((-.07,.115,-.03)),M_((.07,.115,-.03)),.095))
for s in 'lr':
    hb.append(caps(sk,'upperarm_'+s,g('upperarm_'+s),g('lowerarm_'+s),.045)); hb.append(caps(sk,'lowerarm_'+s,g('lowerarm_'+s),g('hand_'+s),.042)); hb.append(caps(sk,'hand_'+s,g('hand_'+s),g('middle_02_'+s),.040)); hb.append(caps(sk,'thigh_'+s,g('thigh_'+s),g('calf_'+s),.055)); hb.append(caps(sk,'calf_'+s,g('calf_'+s),g('foot_'+s),.050)); hb.append(caps(sk,'foot_'+s,g('foot_'+s)+np.array([0,-.02,-.02]),g('ball_'+s)+np.array([0,.02,.02]),.040))
iq=R.from_quat(Q_[sk.ix['Head']]).inv(); ph=float(g('pelvis')[1])
l2=float(np.linalg.norm(sk.t[sk.ix['hand_l']])); sR=R.from_matrix(np.array([[0,0,-1.],[-1,0,0],[0,1,0]])); sp_=np.array([.026,l2+.079,0])-sR.apply([-.19,0,-.018])      # bshield on shield_l: grip in the left fist, face away from the forearm
save_json(ROOT+'/game/char/bones.json',dict(name='bones',shield_arm=dict(q=[round(float(v),5) for v in sR.as_quat()],p=[round(float(v),4) for v in sp_]),height=H,pelvis_h=round(ph,4),motion_scale=round(ph/.917,4),hurtboxes=hb,chains=[[f'cloth_{c}_{r}' for r in range(4)] for c in range(6)],eye_bone_offsets=dict(bone='Head',l=[round(float(v),4) for v in iq.apply(eyeC[0]-g('Head'))],r=[round(float(v),4) for v in iq.apply(eyeC[1]-g('Head'))]),
    notes='mesh nodes: body, sinew, helm, cowl, rags, rope. helm / cowl / rags can be hidden for variants. cloth_0..2 front panel, cloth_3..5 back panel, parent pelvis.'))
print('bones ok: tris',sum(len(p['I']) for p in prims),'verts',sum(len(p['P']) for p in prims),'bones',len(sk.names),'pelvis',round(ph,3),'size MB',round(os.path.getsize(ROOT+'/game/char/bones.glb')/1e6,1))
