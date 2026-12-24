# continuation of rig_enemies_cantor.py (exec'd there)
F0=np.array([-.02,0,1.]); F0=unit(F0-UP*(F0@UP)); BK=np.cross(F0,UP)                      # fingers / back of the staff hand (thumb = UP)
WR=GR-F0*(.085/SC)+BK*(.028/SC)                                                        # wrist joint such that the canonical socket offset lands exactly on the staff axis
J=dict(pelvis=(X0,-.060,-.070),spine_01=(X0,.085,-.075),spine_02=(X0,.215,-.078),spine_03=(X0,.345,-.080),neck_01=(X0,.530,-.075),Head=(X0,.605,-.055),clavicle_l=(X0+.02,.490,-.035),clavicle_r=(X0-.02,.490,-.035),
    upperarm_l=(.315,.450,-.076),lowerarm_l=(.378,.165,-.088),hand_l=(.436,-.085,-.008),upperarm_r=(-.175,.450,-.076),lowerarm_r=(-.216,.190,-.086),hand_r=tuple(WR),
    thumb_01_l=(.425,-.090,.030),thumb_02_l=(.405,-.125,.052),thumb_03_l=(.400,-.160,.055),thumb_04_leaf_l=(.397,-.195,.052),index_01_l=(.470,-.160,.036),index_02_l=(.462,-.200,.042),index_03_l=(.440,-.228,.046),index_04_leaf_l=(.405,-.252,.046),
    middle_01_l=(.477,-.168,.008),middle_02_l=(.470,-.212,.006),middle_03_l=(.452,-.248,.004),middle_04_leaf_l=(.425,-.285,.003),ring_01_l=(.477,-.165,-.026),ring_02_l=(.468,-.205,-.022),ring_03_l=(.445,-.232,-.019),ring_04_leaf_l=(.405,-.254,-.018),
    pinky_01_l=(.470,-.158,-.058),pinky_02_l=(.462,-.198,-.064),pinky_03_l=(.445,-.225,-.070),pinky_04_leaf_l=(.415,-.250,-.075))
for s,sg in (('l',1),('r',-1)): J['thigh_'+s]=(X0+sg*.10,-.055,-.070); J['calf_'+s]=(X0+sg*.13,-.480,-.070); J['foot_'+s]=(X0+sg*.15,-.860,-.110); J['ball_'+s]=(X0+sg*.16,-.930,.010)
sk=fit_skeleton({**{k:M_(v) for k,v in J.items()},'_scale':SC*.97})
# the staff hand is modelled thumb-up: give hand and forearm that roll in the bind pose, then clips play without twisting it
def set_global(sk,newQ):
    P_,Q_=sk.fk(); Q_=Q_.copy()
    for b,q in newQ.items(): Q_[sk.ix[b]]=q
    for i,p in enumerate(sk.parent):
        if p<0: continue
        iq=R.from_quat(Q_[p]).inv(); sk.t[i]=iq.apply(P_[i]-P_[p]); sk.r[i]=(iq*R.from_quat(Q_[i])).as_quat()
Pg,Qg=sk.fk(); tgt=R.from_matrix(np.stack([BK,F0,UP],1)); fa=unit(M_(WR)-M_(J['lowerarm_r'])); lx=unit(BK-fa*(BK@fa)); fore=R.from_matrix(np.stack([lx,fa,np.cross(lx,fa)],1)); base=load_skeleton()
keep={}
for i,b in enumerate(sk.names):
    p=i; ch=False
    while p>=0: ch|=sk.names[p]=='hand_r' and b!='hand_r'; p=sk.parent[p]
    if ch: keep[b]=(base.t[base.ix[b]]*SC*.97,base.r[base.ix[b]])
set_global(sk,{'lowerarm_r':fore.as_quat(),'hand_r':tgt.as_quat()})
for b,(t_,r_) in keep.items(): sk.t[sk.ix[b]]=t_; sk.r[sk.ix[b]]=r_
add_sockets(sk,1.0); G0,Q0=sk.fk(); i=sk.ix['weapon_r']; h=sk.ix['hand_r']; print('grip error m',np.linalg.norm(G0[i]-M_(GR)).round(4),'axis',(R.from_quat(Q0[i]).as_matrix()[:,1]@UP).round(4),'left thumb dir',R.from_quat(Q0[sk.ix['hand_l']]).as_matrix()[:,2].round(2))
sk.t[i]=R.from_quat(Q0[h]).inv().apply(M_(GR)-G0[h])
# ---- inner robe: a torn skirt that continues to the floor
NA,NR=72,26; a_,v_=np.meshgrid(np.linspace(0,2*np.pi,NA+1),np.linspace(0,1,NR),indexing='xy'); y_=-.06-v_*.90; ph=np.random.default_rng(5).uniform(0,6.28,8)
fold=(.050*np.sin(9*a_+ph[0]+.7*np.sin(3*a_+ph[1]))+.030*np.sin(16*a_+ph[2]+1.2*v_)+.018*np.sin(29*a_+ph[3]))*smooth(v_,.05,.65); rx=np.interp(v_,[0,.45,.75,1],[.150,.182,.212,.236])*(1+fold); rz=np.interp(v_,[0,.45,.75,1],[.085,.118,.146,.165])*(1+fold)*np.where(np.cos(a_)<0,1-.34*np.abs(np.cos(a_))*smooth(v_,0,.3),1); cz=np.interp(v_,[0,.45,1],[-.070,-.082,-.105])
ip=np.stack([X0+rx*np.sin(a_),y_,cz+rz*np.cos(a_)],-1).reshape(-1,3); idx=lambda i,j:i*(NA+1)+j; ifc=[f for i in range(NR-1) for j in range(NA) for f in ((idx(i,j),idx(i+1,j),idx(i,j+1)),(idx(i,j+1),idx(i+1,j),idx(i+1,j+1)))]
inn=Mesh(ip,np.zeros_like(ip)+[0,0,1],np.stack([a_/(2*np.pi),v_],-1).reshape(-1,2),ifc); inn.recompute_normals(); aa=a_.reshape(-1); vv=v_.reshape(-1)
hem=.80+.10*noise2(32,NA+1,5,2,3)[16]; saw=np.abs(((np.arange(NA+1)*13/NA+.5*np.sin(np.arange(NA+1)*.9))%1)-.5)*2; hem=hem+.13*saw; hem[-1]=hem[0]; t_=np.tile(hem,NR); nz=noise3(ip,24,3,7); inn=inn.clip(np.minimum(t_-vv,nz-.255+.55*(1-smooth(vv,.35,.9)))); c_,l_=inn.comps(); inn=inn.faces(l_[inn.F[:,0]]==np.argmax(np.bincount(l_)))
# ---- chains: 8 robe columns (0 = front, then towards its left), 5 cape columns (0 = its left)
RY=[-.085,-.27,-.46,-.66,-.88]; rob=[]; robe=m
for c in range(8):
    an=c*np.pi/4; pts=[]
    for y in RY: f=np.interp(y,[-.88,-.66,-.27,-.085],[.243,.226,.190,.165]); g=np.interp(y,[-.88,-.66,-.27,-.085],[.172,.165,.130,.105]); pts.append(M_((X0+f*np.sin(an),y,np.interp(y,[-.88,-.085],[-.105,-.068])+g*np.cos(an))))
    rob.append(np.array(pts))
cpv=robe.P[robe.tags['cape']>.5]; CY=[.330,.115,-.100,-.310,-.500]; ccol=[]
for c in range(5):
    u=(2-c)/2; pts=[]
    for y in CY+[-.66]: xw=np.interp(y,[-.66,-.5,0,.33],[.27,.275,.215,.185])*u; q=cpv[(np.abs(cpv[:,1]-y)<.05)&(np.abs(cpv[:,0]-X0-xw)<.07)]; z=np.quantile(q[:,2],.25) if len(q) else pts[-1][2]; pts.append(np.array([X0+xw,y,z]))
    ccol.append(np.array([M_(p) for p in pts]))
clothn=add_chains(sk,'cloth',rob,'pelvis'); capen=add_chains(sk,'cape',ccol,'spine_03'); names=sk.names; G0,Q0=sk.fk()
# ---- weights
P=robe.P; X=P[:,0]-X0; Y,Z=P[:,1],P[:,2]; xo=np.abs(X); w=Weights(len(P),names); al=np.ones(len(P),bool); Pm=M_(P)
a=smooth(Y,-.01,.09); b=smooth(Y,.11,.21); c=smooth(Y,.24,.34); hd=Y+.5*(Z+.05); nk=smooth(hd,.455,.560)*smooth(xo,.18,.11); he=smooth(hd,.520,.625)*smooth(xo,.18,.11)
w.set(al,dict(pelvis=1-a,spine_01=a*(1-b),spine_02=b*(1-c),spine_03=c*(1-nk),neck_01=c*nk*(1-he),Head=c*nk*he)); robe_top=w.W.copy()
cw=Weights(len(P),names); cloth_weights(Pm,rob,'pelvis',clothn,cw,al,root_pin=smooth(Y,-.15,-.05)); lo=smooth(Y,-.02,-.10)[:,None]; w.W=w.W*(1-lo)+cw.W*lo
kw=Weights(len(P),names); cloth_weights(Pm,ccol,'spine_03',capen,kw,al,root_pin=smooth(Y,.22,.36)); ct=robe.smooth_field((robe.tags['cape']>.5).astype(float),3,.5)[:,None]; w.W=w.W*(1-ct)+kw.W*ct
# pauldrons: rigid skulls and horns on clavicle + upper arm
cg=lum(sample(src.img['d'],robe.UV)); thr=np.interp(Y,[.33,.36,.40,.47,.55],[.19,.165,.150,.160,.165]); thr=np.where(Z<-.10,np.maximum(thr,np.interp(Z,[-.17,-.12],[.225,.17])),thr); reg=(Y>.335)&(robe.tags['cape']<.5)&(Z>-.215)
pm=reg&((xo>thr)|((cg>.27)&(xo>np.interp(Y,[.36,.40,.50,.60,.70,.78],[.11,.085,.10,.112,.085,.060])))); pm&=~((Y<.40)&(cg<.17)&(xo<.20))
pf=robe.smooth_field(pm.astype(float),3,.5); pf=np.where(Y>.60,(pf>.35).astype(float),smooth(pf,.25,.75))[:,None]
pw=Weights(len(P),names)
for s,q in (('l',X>0),('r',X<=0)): pw.set(q,{'clavicle_'+s:.74,'upperarm_'+s:.26})
w.W=w.W*(1-pf)+pw.W*pf; sm_=(1-pf[:,0])*smooth(Y,.30,.05); W2=robe.smooth_field(w.W,10,.5); w.W=w.W*(1-sm_[:,None])+W2*sm_[:,None]; W_robe=w.W
def arm_w(s,me):
    P=me.P; w=Weights(len(P),names); al=np.ones(len(P),bool); j=lambda n:np.array(J[n+'_'+s]); a,b,c=j('upperarm'),j('lowerarm'),j('hand'); d1,d2=unit(b-a),unit(c-b); n1=unit(d1+d2); L=lum(sample(src.img['d'],me.UV)); e=smooth((P-b)@n1,-.055,.055)
    if s=='r': h=smooth((P-np.array([0,0,.158]))@np.array([0,0,1.]),-.006,.008)*smooth(P[:,1],.105,.118); w.set(al,{'upperarm_r':1-e,'lowerarm_r':e*(1-h),'hand_r':e*h}); return w.W
    sk_=((L>.36)&(P[:,1]<-.060)).astype(float); sk_=np.where(P[:,1]<-.145,1,sk_); sk_=smooth(me.smooth_field(sk_,2,.5),.35,.65); w.set(al,{'upperarm_l':1-e,'lowerarm_l':e*(1-sk_),'hand_l':e*sk_})
    fg=['thumb','index','middle','ring','pinky']; ch=[np.array([J[f'{f}_0{i}_l'] for i in (1,2,3)]+[J[f+'_04_leaf_l']]) for f in fg]; D=np.stack([chain_param(P,q)[1] for q in ch],1); lab=np.argmin(D,1); isf=(sk_>.5)&((P[:,1]<-.150)|((lab==0)&(P[:,0]<.418)))
    for k,f in enumerate(fg):
        q=np.where(isf&(lab==k))[0]; pt=ch[k]; cur=np.zeros(len(q))
        for i in range(3): d=unit(pt[i+1]-pt[i]); d0=unit(pt[i]-pt[i-1]) if i else d; cur=np.maximum(cur,0)+smooth((P[q]-pt[i])@unit(d+d0),-.008,.008)
        W0=np.zeros((len(q),len(names))); 
        for i in range(4): W0[:,w.ix['hand_l' if i==0 else f'{f}_0{i}_l']]=np.clip(1-np.abs(cur-i),0,1)
        w.W[q]=W0
    Wm=me.smooth_field(w.W,2,.4); w.W=np.where((sk_>.5)[:,None],Wm,w.W); return w.W
arms={s:(parts['arm_'+s],arm_w(s,parts['arm_'+s])) for s in 'lr'}
body=robe.copy(); body.tags={}; BW=[W_robe]
for s,(me,W_) in arms.items(): me=me.copy(); me.tags={}; body=body+me; BW.append(W_)
# dark under-cloth: inner robe, sleeves inside the pauldrons, recessed cut faces
und=inn.copy(); und.tags={}; uw=Weights(len(und.P),names); cloth_weights(M_(und.P),rob,'pelvis',clothn,uw,np.ones(len(und.P),bool),root_pin=smooth(und.P[:,1],-.15,-.05)); UW=[uw.W]
def uadd(me,W_): 
    global und; me=me.copy(); me.tags={}; me.UV=me.UV*np.array([.9,.35]); und=und+me; UW.append(W_)
for s,sg in (('l',1),('r',-1)):
    a=np.array(J['upperarm_'+s]); me=tube(np.linspace(a+[0,.03,0],np.array([a[0]+sg*.033,.27,-.080]),9),np.linspace(.066,.060,9),14,(1,1)); ww=Weights(len(me.P),names); ww.rigid(np.ones(len(me.P),bool),'upperarm_'+s); uadd(me,ww.W)
    me=ball(a+[0,.01,0],.078,14); ww=Weights(len(me.P),names); ww.set(np.ones(len(me.P),bool),{'upperarm_'+s:.5,'clavicle_'+s:.5}); uadd(me,ww.W)
    c=hole_caps(arms[s][0],.03,.8); 
    if c is not None: si=c.tags.pop('src').round().astype(int); uadd(c,arms[s][1][si])
body.P=M_(body.P); body._w=None; und.P=M_(und.P); und._w=None
# ================= staff in the weapon frame
t,r=axd(sl.P); cp_=sl.faces((t[sl.F].min(1)>-.36)); mid=cp_.copy(); mid.P=mid.P+UP*.29; mid._w=None; staff=sl+sh+mid
eyes=sample(src.img['d'],staff.UV); gq=(eyes[:,1]>eyes[:,0]*1.35)&(eyes[:,1]>.45)&(axd(staff.P)[0]>.5); ec=staff.P[gq]; mu=ec.mean(0); ax_=np.linalg.svd(ec-mu)[2][0]; ax_=unit((ax_-UP*(ax_@UP))); fc=np.cross(UP,ax_); fc=fc if fc@F0>0 else -fc; print('staff eye verts',gq.sum(),'facing',fc.round(2))
B=np.stack([fc,UP,np.cross(fc,UP)],1); T=lambda p:((np.asarray(p,float)-GR)@B)*SC
wrap=tube(np.linspace(GR-UP*.165,GR+UP*.165,41),.0262,14,(1.5,8),up0=(1,0,0),prof=lambda a,l:1+.05*np.sin(a+l*260)); st=staff.copy(); st.P=T(staff.P); st.N=staff.N@B; wrap.P=T(wrap.P); wrap.N=wrap.N@B; st._w=None
# ================= textures
SZ=2048; U=lambda a:up(a,SZ); MS=MatSet(); d=src.img['d']; o=src.img['orm']; L=lum(d); sat=(d.max(2)-d.min(2))/np.maximum(d.max(2),.02); ras=uv_raster(src,1024); p=uv_bake(src,src.P,1024,ras); X_,Y_,Z_=[U(p[...,i]) for i in range(3)]; cv=U(np.clip(uv_bake(src,curvature(src),1024,ras),-1,1)); n1=U(noise3(p,7,4,51)); n2=U(noise3(p,34,4,52)); n3=U(noise3(p*[1,.15,1],110,3,53)); n4=U(noise3(p,170,2,54))
face=smooth(np.abs(X_-X0),.075,.060)*smooth(Y_,.525,.540)*smooth(Y_,.745,.72)*smooth(Z_,.030,.045)*smooth(L,.10,.20); face=np.clip(face,0,1)
bone=np.clip(smooth(L,.30,.44)*(1-face),0,1)
hue_p=smooth(d[...,0]-d[...,1],.015,.06)*(1-bone)*(1-face)                    # the purple tunic panels -> dried blood
Lr=np.clip(L/.20,.35,2.2)**.75; clo=np.array([.225,.208,.202],np.float32)*Lr[...,None]; red=np.array([.275,.098,.078],np.float32)*Lr[...,None]; clo=mix(clo,red,hue_p*.85); clo=clo*(.55+.6*n1[...,None])*(.72+.56*n3[...,None])*(.85+.3*n4[...,None])
clo=mix(clo,np.array([.34,.32,.30],np.float32)*(.6+.7*n3[...,None]),smooth(n2*.45+n1*.55,.54,.70)*.42*smooth(Y_,-.4,.5)); clo=mix(clo,np.array([.045,.038,.036],np.float32),smooth(Y_+.10*(n2-.5),-.40,-.66)*.75)
bo=d*np.array([.60,.545,.465],np.float32); gr=np.clip(smooth(n1*.5+n2*.5,.42,.66)*.65+smooth(.62-L,0,.35)*.6+smooth(-cv,.02,.14)*.6,0,1); bo=mix(bo,np.array([.120,.088,.066],np.float32)*(.6+.8*n3[...,None]),gr*.85); bo=mix(bo,np.array([.33,.32,.31],np.float32)*(.7+.5*n2[...,None]),smooth(n1,.45,.30)*.45)
fa=L[...,None]*np.array([.42,.385,.365],np.float32)*(.60+.55*n2[...,None]); fa=mix(fa,np.array([.10,.055,.045],np.float32),smooth(n2*.6+n4*.4,.52,.66)*.55); fa=fa*(.35+.65*smooth(Z_,.045,.080))[...,None]
grn=smooth(d[...,1]-np.maximum(d[...,0],d[...,2]*.95),.03,.16)*smooth(d[...,1],.28,.45); base=mix(clo,bo,bone); base=mix(base,fa,face); base=mix(base,base*.12,grn)
hot=smooth(d[...,1],.55,.92)*grn; em=np.dstack([grn*(.55+.45*hot),grn*(.10+.42*hot),grn*(.02+.12*hot)]).astype(np.float32)
fe=np.zeros_like(L)
for ex in (.040,.100): dd=np.sqrt((X_-ex)**2+(Y_-.655)**2+(Z_-.068)**2); fe=np.maximum(fe,np.exp(-(dd/.0115)**2)*face)
em=np.maximum(em*(1-face[...,None]*smooth(fe,.02,0)[...,None]),np.dstack([fe,fe**1.4*.42,fe**2*.12])); ro=np.clip(.92-.28*bone+.12*bone*gr-.25*face+.06*(n2-.5),.35,1); orm=np.dstack([o[...,0],ro,np.zeros_like(ro)]).astype(np.float32)
m_b=MS.add('robe',base,orm,src.img['n'],em.astype(np.float32),estr=4.5)
ct_,co_=cloth_tile(1024,(.175,.160,.153),9); ct_=np.asarray(Image.fromarray((np.clip(ct_,0,1)*255).astype(np.uint8)).resize((170,170),Image.LANCZOS).resize((1024,1024),Image.BICUBIC)).astype(np.float32)/255; v2=np.linspace(0,1,1024)[:,None]; st2=np.asarray(Image.fromarray(noise2(256,1024,96,3,12).astype(np.float32)).resize((1024,1024),Image.BICUBIC)); ct_=ct_*(.55+.8*st2[...,None])*(1-.72*smooth(v2,.50,.92))[...,None]; m_u=MS.add('undercloth',ct_.astype(np.float32),co_)
prims=[mkprim(body,np.vstack(BW),names,m_b,'body'),mkprim(und,np.vstack(UW),names,m_u,'under')]
save_character(ROOT+'/game/char/cantor.glb',sk,prims,images=MS.images,materials=MS.mats)
# staff file: same layout as the other weapons (one node, one mesh), its own wood / bone grade
wd=d*np.array([.62,.50,.42],np.float32)*(.55+.6*n1[...,None])*(.7+.6*n3[...,None]); sb=mix(wd,bo,bone); sb=mix(sb,sb*.15,grn); sm_t=MatSet(); s_b=sm_t.add('staff',sb,np.dstack([o[...,0],np.clip(.74-.12*bone+.1*gr,.3,1),np.zeros_like(ro)]).astype(np.float32),src.img['n'],em.astype(np.float32),estr=4.5); lt,lo_=cloth_tile(512,(.20,.125,.085),14); s_w=sm_t.add('wrap',lt,lo_)
def save_static(path,name,prs,ms):
    wr=Writer(); ps=[]
    for me,mi in prs: ps.append(dict(attributes=dict(POSITION=wr.acc(me.P.astype('f4'),'VEC3',None,True),NORMAL=wr.acc(unit(me.N).astype('f4'),'VEC3'),TEXCOORD_0=wr.acc(me.UV.astype('f4'),'VEC2')),indices=wr.acc(me.F.reshape(-1).astype('u4'),'SCALAR'),material=mi))
    iv=[wr.view(b) for b,_ in ms.images]; wr.j.update(nodes=[dict(name=name,mesh=0)],meshes=[dict(name=name,primitives=ps)],materials=ms.mats,images=[dict(bufferView=v,mimeType=mt) for v,(_,mt) in zip(iv,ms.images)],textures=[dict(source=i,sampler=0) for i in range(len(iv))],samplers=[dict(magFilter=9729,minFilter=9987,wrapS=10497,wrapT=10497)],scenes=[dict(name=name,nodes=[0])],scene=0); wr.save(path)
save_static(ROOT+'/game/weapons/staff.glb','staff',[(st,s_b),(wrap,s_w)],sm_t); lo_s,hi_s=st.P.min(0),st.P.max(0); print('staff y',lo_s.round(3),hi_s.round(3),'eyes at',T(mu).round(3))
g=lambda b:G0[sk.ix[b]]; hb=[caps(sk,'Head',M_((X0,.630,-.030)),M_((X0,.665,-.035)),.128),caps(sk,'spine_03',M_((X0-.085,.440,-.075)),M_((X0+.085,.440,-.075)),.155),caps(sk,'spine_02',M_((X0-.04,.230,-.060)),M_((X0+.04,.230,-.060)),.165),caps(sk,'spine_01',M_((X0-.05,.105,-.075)),M_((X0+.05,.105,-.075)),.165),caps(sk,'pelvis',M_((X0-.07,-.03,-.080)),M_((X0+.07,-.03,-.080)),.170),caps(sk,'pelvis',M_((X0-.055,-.20,-.070)),M_((X0-.070,-.47,-.060)),.135),caps(sk,'pelvis',M_((X0+.055,-.20,-.070)),M_((X0+.070,-.47,-.060)),.135)]
for s,sg in (('l',1),('r',-1)): 
    j=lambda n:M_(J[n+'_'+s]); hb+=[caps(sk,'clavicle_'+s,M_((X0+sg*.235,.480,-.045)),M_((X0+sg*.315,.445,-.060)),.108),caps(sk,'upperarm_'+s,j('upperarm'),j('lowerarm'),.085),caps(sk,'lowerarm_'+s,j('lowerarm'),j('hand'),.075)]
hb+=[caps(sk,'hand_l',M_((.450,-.11,.0)),M_((.462,-.20,.0)),.055),caps(sk,'hand_r',M_(GR-F0*.02-UP*.02),M_(GR-F0*.02+UP*.02),.058)]
ph_=write_meta(ROOT+'/game/char/cantor.json','cantor',H,sk,hb,clothn+capen,[M_((.100,.655,.072)),M_((.040,.655,.072))],'mesh nodes: body (robe, arms, hood, pauldrons; emissive eyes), under (inner torn robe). No legs: the leg bones move nothing visible, the robe is covered by two pelvis capsules (robe follows the pelvis, not the legs). cloth_0..7 x 4 rows = robe ring (0 = front, counting towards its left), cape_0..4 x 5 rows (0 = its left, parent spine_03). The right fist is modelled closed round weapon_r.')
print('cantor ok: tris',sum(len(p['I']) for p in prims),'verts',sum(len(p['P']) for p in prims),'bones',len(sk.names),'pelvis',round(ph_,3),'size MB',round(os.path.getsize(ROOT+'/game/char/cantor.glb')/1e6,1),'staff tris',len(st.F)+len(wrap.F),round(os.path.getsize(ROOT+'/game/weapons/staff.glb')/1e6,1))
