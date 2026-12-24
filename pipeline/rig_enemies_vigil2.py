# continuation of rig_enemies_vigil.py (exec'd there)
q=parts['fauld']; y_,z_=q.P[:,1],q.P[:,2]; q.P[:,2]+=.062*smooth(y_,.21,.0)*smooth(z_,-.055,-.115); q._w=None; q.recompute_normals()      # rear hip plates tucked in: they must not stab through the cape
CAPS={k:hole_caps(parts[k]) for k in parts}                  # cut faces: recessed mail
sk=fit_skeleton({**{k:M_(v) for k,v in J.items()},'_scale':SC*.97}); add_sockets(sk,1.02); G0,Q0=sk.fk()
# ---- dressing geometry (metres)
mh=load_mint('medieval-knight-helmet'); c_,l_=mh.comps(); helm=mh.faces(l_[mh.F[:,0]]==l_[np.argmax(mh.P[:,1])]); hx=lambda p:M_(np.asarray(p,float)*HS+HO); helm.P=hx(helm.P); helm._w=None
a_,v_=np.meshgrid(np.linspace(-1.45,1.45,25),np.linspace(-.42,.50,9)); vp=np.stack([.405*np.sin(a_),v_,.43*np.cos(a_)],-1).reshape(-1,3); vn=np.stack([np.sin(a_),0*a_,np.cos(a_)],-1).reshape(-1,3); vf=[(i*25+j,i*25+j+1,(i+1)*25+j) for i in range(8) for j in range(24)]+[(i*25+j+1,(i+1)*25+j+1,(i+1)*25+j) for i in range(8) for j in range(24)]
visor=Mesh(hx(vp),vn,np.stack([(a_/2.9+.5),(.5-v_)/.92],-1).reshape(-1,2),vf)
cp,bk=knight_cape(); X=cp.P[:,0]; Y=cp.P[:,1]
cp.P=np.stack([X*(.92-.10*smooth(-Y,-.1,.6)+.62*smooth(Y,.30,.60)),(Y-.66)*1.155+.905,(cp.P[:,2]+.10)*.95-.115],1); cp._w=None
bb=np.vstack([parts[k].P for k in ('chest','fauld','legs','calf_l','calf_r')]); cp=cp.clip(np.interp(np.abs(cp.P[:,0]),[0,.08,.14,.19,.24,.30],[.915,.912,.893,.872,.845,.80])+.012*(noise3(cp.P,30,3,5)-.5)-cp.P[:,1])
cp=drape(cp,bb,margin=.034,ylo=-.25)
tc=cKDTree(parts['chest'].P); d_,i_=tc.query(cp.P); top_=smooth(cp.P[:,1],.83,.90); cp.P=cp.P+(parts['chest'].P[i_]+parts['chest'].N[i_]*.012-cp.P)*(top_*.85)[:,None]; cp._w=None; cp.P=cp.smooth_field(cp.P,3,.5); cp._w=None; cp.recompute_normals(); cp.P=(cp.P-ORG)*SC; cp._w=None
tab,sw=warrior_panel(True); TL=.93; y=tab.P[:,1]*TL; x=tab.P[:,0]*TL*.90; zt=np.interp(.385+y,[-.6,-.05,.05,.20,.30,.385],[.225,.222,.215,.212,.198,.176]); tab.P=np.stack([x,.385+y,zt+tab.P[:,2]*.45-(np.abs(x)/.14)**2*.022],1); tab.P=(tab.P-ORG)*SC; tab._w=None; tab.recompute_normals()
# ---- chains
sel=lambda me,x,y,rx,ry,top=False:me.P[(np.abs(me.P[:,0]-x)<rx)&(np.abs(me.P[:,1]-y)<ry)]
def chain_cols(me,xt,xb,y0,yb,rows,rx=.09,ry=.05):
    out=[]
    for a,b,e in zip(xt,xb,yb):
        pts=[]
        for r in range(rows+1):
            t=r/rows; x=a+(b-a)*t; y=y0+(e-y0)*t; q=sel(me,x,y,rx,ry); pts.append(np.array([x,y,q[:,2].mean() if len(q) else pts[-1][2]]))
        out.append(np.array(pts))
    return out
lo,hi=cp.P.min(0),cp.P.max(0); print('cape',lo.round(3),hi.round(3),len(cp.P),'tab',tab.P.min(0).round(3),tab.P.max(0).round(3))
ytop=1.60; yb=[np.quantile(cp.P[np.abs(cp.P[:,0]-x)<.08,1],.01)+.02 for x in (.44,.23,0,-.23,-.44)]
capec=chain_cols(cp,[.15,.08,0,-.08,-.15],[.46,.23,0,-.23,-.46],ytop,yb,5); tabc=chain_cols(tab,[.085,0,-.085],[.095,0,-.095],M_((0,.36,0))[1],[tab.P[:,1].min()+.12,tab.P[:,1].min()+.02,tab.P[:,1].min()+.12],4)
capen=add_chains(sk,'cape',capec,'spine_03'); clothn=add_chains(sk,'cloth',tabc,'pelvis'); names=sk.names; G0,Q0=sk.fk()
# ---- weights
FING=[('index',.134),('middle',.110),('ring',.084),('pinky',.058)]
def w_part(k,me):
    P=me.P; w=Weights(len(P),names); al=np.ones(len(P),bool); X=np.abs(P[:,0]); Y,Z=P[:,1],P[:,2]
    if k=='chest':
        front=Z>-.03; xb=np.where(front,np.interp(Y,[.585,.592,.602,.625,.67,.72,.765],[.232,.20,.16,.13,.095,.075,.062]),np.interp(Y,[.585,.595,.62,.67,.73,.785],[.225,.16,.11,.08,.065,.065])); lob=smooth(X-xb,-.004,.008)*smooth(Y,.580,.588)
        h=lob*smooth(.80-Y,0,.11); a=smooth(X,.14,.31)*.62*(1-h)+h*(.22+.42*smooth(X,.09,.29)); c=(1-a)*np.maximum(smooth(X,.10,.24)*.55,h*.72); d={'spine_03':1-a-c}
        for s,sg in (('l',1),('r',-1)): q=(P[:,0]*sg>0); d['upperarm_'+s]=a*q; d['clavicle_'+s]=c*q
        w.set(al,d); w.W=me.smooth_field(w.W,1,.35)
    elif k=='fauld':
        t=smooth(.25-Y,0,.21)*(.62*smooth(Z,-.05,.05)+.22*smooth(Z,.05,-.05))*smooth(X,.02,.08); d={'pelvis':1-t}
        for s,sg in (('l',1),('r',-1)): d['thigh_'+s]=t*(P[:,0]*sg>0)
        w.set(al,d)
    elif k=='legs':
        t=smooth(.15-Y,0,.15); sl=smooth(P[:,0],-.03,.03); w.set(al,{'pelvis':1-t,'thigh_l':t*sl,'thigh_r':t*(1-sl)})
    elif k.startswith('calf'):
        s=k[-1]; ya=np.interp(Z,[-.14,-.03,.02,.06],[-.858,-.850,-.812,-.80]); f=smooth(ya-Y,-.022,.022); b=smooth(Z,.075,.120)*f; w.set(al,{'calf_'+s:1-f,'foot_'+s:f-b,'ball_'+s:b})
    elif k.startswith('hand'):
        s=k[-1]; sg=1 if s=='l' else -1; th=(X<.352-.10*(Y-.10))&(Y<.115)&(Z>.075)&(X<.345); d={'hand_'+s:np.ones(len(P))}
        zf=np.clip(Z,.058,.134); zi=np.interp(zf,[.058,.084,.110,.134],[3,2,1,0]); cur=np.zeros(len(P))
        for i,(a,b) in enumerate((((.405,.006),0),((.399,-.040),0),((.385,-.073),0))): d0=[(.0,-1.),(-.15,-.99),(-.42,-.90)][i]; cur=np.maximum(cur,0)+smooth((X-a[0])*d0[0]+(Y-a[1])*d0[1],-.010,.010)
        cur=np.where(th|(Y>.03),0,cur); W0=1-np.clip(cur,0,1); d={'hand_'+s:W0}
        for fi in range(4):
            wf=np.clip(1-np.abs(zi-fi),0,1)
            for i in (1,2,3): d[f'{FING[fi][0]}_0{i}_{s}']=wf*np.clip(1-np.abs(cur-i),0,1)*(cur>0)
        w.set(al,d)
        tp=[np.array(J[f'thumb_0{i}_{s}'])*[sg,1,1] for i in (1,2,3)]+[np.array(J['thumb_04_leaf_'+s])*[sg,1,1]]; Pa=np.stack([X,Y,Z],1); cu=np.zeros(len(P))
        for i in range(3): dd=unit(tp[i+1]-tp[i]); cu=np.maximum(cu,0)+smooth((Pa-tp[i])@dd,-.012,.012)
        w.set(th,{('hand_'+s if i==0 else f'thumb_0{i}_{s}'):np.clip(1-np.abs(cu-i),0,1) for i in range(4)}); w.W=me.smooth_field(w.W,2,.5)
    else: w.rigid(al,k)
    return w.W
body=None; BW=[]
for k,v in parts.items(): BW.append(w_part(k,v)); body=v if body is None else body+v
body.P=(body.P-ORG)*SC; body._w=None
mail=None; MWt=[]
def madd(me,fn): 
    global mail; me=me.copy(); w=Weights(len(me.P),names); fn(w,me.P); MWt.append(w.W); me.P=(me.P-ORG)*SC; me._w=None; mail=me if mail is None else mail+me
def path(pts,n=9): pts=np.asarray(pts,float); t=np.linspace(0,len(pts)-1,n); return np.stack([np.interp(t,range(len(pts)),pts[:,i]) for i in range(3)],1)
one=lambda P:np.ones(len(P),bool)
for (k,c),bw in zip(CAPS.items(),BW):
    if c is not None: si=c.tags.pop('src').round().astype(int); madd(c,lambda w,P,bw=bw,si=si:setattr(w,'W',bw[si]))
for s,sg in (('l',1),('r',-1)):
    k=np.array([sg,1,1.]); J_=lambda n:np.array(J[n+'_'+s])
    madd(ball(J_('upperarm')+np.array([sg*.004,-.01,0]),.070,14),lambda w,P:w.set(one(P),{'upperarm_'+s:.55,'clavicle_'+s:.45}))
    madd(tube(path(np.array([(.236,.765,-.030),(.262,.69,-.028),(.274,.60,-.025)])*k),np.linspace(.064,.050,9),14,(3,9)),lambda w,P:w.rigid(one(P),'upperarm_'+s))
    def bl(a,b,c,r):          # smooth change of bone across the joint plane
        def f(w,P): t=smooth(c-P[:,1],-r,r); w.set(one(P),{a+'_'+s:1-t,b+'_'+s:t})
        return f
    madd(tube(path(np.array([(.300,.49,-.036),(.312,.42,-.040),(.318,.37,-.036),(.332,.27,-.012)])*k,15),np.linspace(.050,.046,15),14,(3,9)),bl('upperarm','lowerarm',J_('lowerarm')[1],.045))
    madd(ball(J_('lowerarm')+np.array([0,0,-.004]),.062,14),lambda w,P:w.set(one(P),{'upperarm_'+s:.5,'lowerarm_'+s:.5}))
    madd(ball(J_('calf')+np.array([0,-.012,.010]),.084,16,(.90,1,1)),lambda w,P:w.set(one(P),{'thigh_'+s:.5,'calf_'+s:.5}))
    madd(tube(path(np.array([(.360,.185,.022),(.364,.138,.040),(.372,.112,.050)])*k),[(.030,.036)]*9,12,(2,9)),bl('lowerarm','hand',J_('hand')[1],.03))
    madd(tube(path(np.array([(.140,-.19,.008),(.146,-.30,.004),(.150,-.42,-.014)])*k,15),[(.070,.070)]*15,14,(4,9)),bl('thigh','calf',J_('calf')[1],.055))
def wst(w,P): Y=P[:,1]; a=smooth(Y,.32,.38); b=smooth(Y,.38,.44); c=smooth(Y,.44,.50); w.set(one(P),dict(pelvis=1-a,spine_01=a*(1-b),spine_02=b*(1-c),spine_03=c))
madd(tube([(0,y,.018) for y in np.linspace(.26,.54,13)],[(.128,.168)]*13,28,(7,9)),wst)
def nek(w,P): Y=P[:,1]; a=smooth(Y,.865,.925); b=smooth(Y,.935,1.0); w.set(one(P),dict(spine_03=1-a,neck_01=a*(1-b),Head=b))
ys=[1.06,1.02,.985,.95,.92,.895,.872,.855,.848]; rz=[.098,.103,.106,.109,.114,.122,.133,.143,.147]; rx=[.088,.092,.095,.098,.107,.125,.150,.172,.180]; cz=[-.020,-.021,-.022,-.024,-.028,-.032,-.036,-.038,-.038]
madd(tube([(0,y,z) for y,z in zip(ys,cz)],list(zip(rz,rx)),30,(8,10)),nek)
madd(tube([(0,.80,-.03),(0,.90,-.03),(0,1.02,-.02)],.066,16,(4,9)),nek)
W_h=Weights(len(helm.P),names); W_h.rigid(np.ones(len(helm.P),bool),'Head'); W_v=Weights(len(visor.P),names); W_v.rigid(np.ones(len(visor.P),bool),'Head')
W_c=Weights(len(cp.P),names); pin=smooth(cp.P[:,1],1.44,1.60); cloth_weights(cp.P,capec,'spine_03',capen,W_c,np.ones(len(cp.P),bool),root_pin=pin); ci=list(parts).index('chest'); cs=np.cumsum([0]+[len(b) for b in BW]); CW=parts['chest'].smooth_field(BW[ci],10,.6); cb=body.P[cs[ci]:cs[ci+1]]; dd,ii=cKDTree(cb).query(cp.P,k=6); ww=1/np.maximum(dd,.004)**2; ww/=ww.sum(1,keepdims=True); BWc=(CW[ii]*ww[...,None]).sum(1); fol=smooth(cp.P[:,1],1.33,1.52)[:,None]
W_c.W=W_c.W*(1-fol)+BWc*fol; W_c.W=cp.smooth_field(W_c.W,4,.5)
W_t=Weights(len(tab.P),names); pin=smooth(tab.P[:,1],M_((0,.31,0))[1],M_((0,.375,0))[1]); cloth_weights(tab.P,tabc,'pelvis',clothn,W_t,np.ones(len(tab.P),bool),root_pin=pin)
# belt over the tabard's upper edge + rolled cape collar
belt=tube([M_((.205*np.sin(a),.372+.004*np.sin(2*a),.012+(.186 if np.cos(a)>0 else .150)*np.cos(a))) for a in np.linspace(0,2*np.pi,49)[:-1]],[(.017,.008)]*48,10,(1,6),closed=True,up0=(0,1,0))
buck=tube([M_((.026*np.cos(a),.372+.022*np.sin(a),.206)) for a in np.linspace(0,2*np.pi,21)[:-1]],.0062,8,(1,6),closed=True,up0=(0,0,1)); W_b=Weights(len(belt.P),names); W_b.rigid(np.ones(len(belt.P),bool),'pelvis'); W_bk=Weights(len(buck.P),names); W_bk.rigid(np.ones(len(buck.P),bool),'pelvis')
ca=np.linspace(0,2*np.pi,61)[:-1]; cpt=np.array([M_((.150*np.sin(a),.868+.034*np.maximum(0,-np.cos(a))-.030*np.maximum(0,np.cos(a))**2+.006*np.sin(5*a),-.034+(.128 if np.cos(a)>0 else .125)*np.cos(a))) for a in ca]); roll=tube(cpt,[(.024+.006*np.sin(3*a+1),.029+.006*np.sin(4*a)) for a in ca],12,(1.6,7),closed=True,up0=(0,1,0),prof=lambda a,l:1+.13*np.sin(2*a+l*21)+.08*np.sin(5*a-l*34))
roll.recompute_normals(); W_r=Weights(len(roll.P),names); W_r.set(np.ones(len(roll.P),bool),{'spine_03':.85,'neck_01':.15})
# ================= textures
SZ=2048; U=lambda a:up(a,SZ); MS=MatSet()
def scorch(sr,name,pscale=1.,low=None,eyes=False,rust=1.):
    d=sr.img['d']; o=sr.img['orm']; L=lum(d); sat=(d.max(2)-d.min(2))/np.maximum(d.max(2),.02); ras=uv_raster(sr,1024); p=uv_bake(sr,sr.P*pscale,1024,ras); cv=U(np.clip(uv_bake(sr,curvature(sr),1024,ras),-1,1)); n1=U(noise3(p,7,4,31)); n2=U(noise3(p,34,4,32)); n3=U(noise3(p*[1,.3,1],80,3,33)); Yp=U(p[...,1]); Lr=np.clip(L/np.quantile(L,.6),0,1.4)
    steel=(Lr[...,None]*np.array([.265,.260,.262],np.float32))*(.62+.62*n3[...,None]); heat=np.array([.235,.160,.115],np.float32)*(.5+.9*n2[...,None]); steel=mix(steel,heat*Lr[...,None],smooth(n1,.50,.72)*.62); soot=smooth(n1*.55+n2*.45,.53,.36); steel=mix(steel,np.array([.060,.056,.056],np.float32),soot*.72)
    edge=smooth(cv,.045,.20)*smooth(n2,.30,.62); steel=mix(steel,np.array([.56,.53,.48],np.float32),edge*.75); crease=smooth(-cv,.03,.16); rk=np.clip(smooth(n2*.6+n1*.4,.58,.70)*.8+crease*.55,0,1)*rust*(1-edge); steel=mix(steel,np.array([.225,.105,.055],np.float32)*(.5+.9*n3[...,None]),rk*.75)
    dark=smooth(L,.30,.16); lea=smooth(sat,.28,.42)*smooth(L,.10,.16); steel=mix(steel,d*np.array([.42,.34,.30],np.float32),np.clip(lea+dark,0,1)); 
    if low is not None: mud=smooth(Yp+.10*(n2-.5),low+.24,low)*.7; steel=mix(steel,np.array([.145,.120,.095],np.float32)*(.6+.7*n2[...,None]),mud); rk=np.maximum(rk,mud)
    me=np.clip(.95*(1-dark)*(1-lea)*(1-.8*rk)*(1-.35*soot),0,1); ro=np.clip(.40+.30*soot+.34*rk+.16*(n3-.5)-.14*edge+.3*dark+.3*lea,.22,1); return MS.add(name,steel,np.dstack([o[...,0]*(1-.25*crease),ro,me]).astype(np.float32),sr.img['n'],nscale=1.)
m_a=scorch(src,'steel',low=-.95); m_h=scorch(mh,'helm',pscale=.24)
g=np.stack(np.meshgrid(np.linspace(0,1,512),np.linspace(0,1,512)),-1); an=(g[...,0]-.5)*2.9; vy=.5-g[...,1]*.92; ex=np.abs(.405*np.sin(an)); fb=noise2(512,512,7,4,5); gl=np.exp(-((ex-.165)/.055)**2-((vy-.185)/.045)**2)*1.0+.20*np.exp(-((ex-.165)/.15)**2-((vy-.17)/.10)**2)+.035*(vy<.30)*(vy>-.45)*(.4+fb); gl=np.clip(gl,0,1)*(np.cos(an)>-.2); em=np.dstack([gl,gl**1.35*.36,gl**2*.09]).astype(np.float32)
m_v=MS.add('visor',np.full((64,64,3),.012,np.float32),np.dstack([np.ones((64,64)),np.ones((64,64)),np.zeros((64,64))]).astype(np.float32),None,em,estr=5.,size=512)
md,mo,mn=mail_tile(); m_m=MS.add('mail',md,mo,mn)
def rags(sr,name,tint,ash,hem,s=1.):
    d=sr.img['d']; L=lum(d); p=uv_bake(sr,sr.P,1024); n1=U(noise3(p,6,4,41)); n2=U(noise3(p,30,4,42)); n3=U(noise3(p*[1,.12,1],110,3,43)); n4=U(noise3(p,190,2,44)); Yp=U(p[...,1]); Lr=np.clip(L/max(np.median(L),.02),.4,1.9)**.6
    c=np.array(tint,np.float32)*Lr[...,None]*(.45+.7*n1[...,None])*(.72+.6*n3[...,None])*(.8+.4*n4[...,None]); c=mix(c,np.array(ash,np.float32)*(.6+.8*n3[...,None]),smooth(n2*.5+n1*.5,.52,.70)*.45); c=mix(c,np.array([.055,.042,.036],np.float32),smooth(Yp+.13*(n2-.5),hem+.30,hem)*.88); return MS.add(name,c,np.dstack([sr.img['orm'][...,0],np.full_like(L,.93),np.zeros_like(L)]).astype(np.float32),sr.img['n'])
m_c=rags(bk,'cape',(.300,.088,.066),(.27,.235,.21),-.72); m_t=rags(sw,'tabard',(.330,.090,.064),(.27,.235,.20),-.50)
ct,co=cloth_tile(col=(.215,.072,.055),seed=6); m_r=MS.add('roll',ct,co); lt,lo_=cloth_tile(col=(.150,.100,.070),seed=8); lo_[...,1]=.6; m_l=MS.add('leather',lt,lo_)
# ================= export
prims=[mkprim(body,np.vstack(BW),names,m_a,'armour'),mkprim(mail,np.vstack(MWt),names,m_m,'mail'),mkprim(helm,W_h,names,m_h,'helm'),mkprim(visor,W_v,names,m_v,'visor'),mkprim(cp,W_c,names,m_c,'cape'),mkprim(roll,W_r,names,m_r,'collar'),mkprim(tab,W_t,names,m_t,'tabard'),mkprim(belt,W_b,names,m_l,'belt'),mkprim(buck,W_bk,names,m_m,'buckle')]
save_character(ROOT+'/game/char/vigil.glb',sk,prims,images=MS.images,materials=MS.mats)
g=lambda b:G0[sk.ix[b]]; hb=[caps(sk,'Head',hx((0,-.15,.02)),hx((0,.38,.02)),.118),caps(sk,'spine_03',M_((-.10,.70,-.03)),M_((.10,.70,-.03)),.185),caps(sk,'spine_02',M_((-.06,.50,.01)),M_((.06,.50,.01)),.170),caps(sk,'pelvis',M_((-.07,.22,.01)),M_((.07,.22,.01)),.172)]
for s,sg in (('l',1),('r',-1)):
    k=np.array([sg,1,1.]); q=lambda *p:M_(np.array(p)*k)
    hb+= [caps(sk,'upperarm_'+s,q(.255,.735,-.03),q(.310,.41,-.04),.074),caps(sk,'lowerarm_'+s,q(.330,.32,-.02),q(.362,.15,.045),.066),caps(sk,'hand_'+s,q(.370,.10,.075),q(.392,.0,.10),.052),caps(sk,'thigh_'+s,q(.135,.06,.015),q(.146,-.28,.012),.098),caps(sk,'calf_'+s,q(.155,-.38,-.020),q(.172,-.78,-.072),.080),caps(sk,'foot_'+s,q(.180,-.90,-.09),q(.208,-.905,.14),.050)]
hb+=[caps(sk,'pelvis',M_((x_,.17,-.050)),M_((x_*1.15,.045,-.066)),.085) for x_ in (.095,-.095)]                  # rear hip plates (also keeps the cape off them)
ph=write_meta(ROOT+'/game/char/vigil.json','vigil',H,sk,hb,capen+clothn,[hx((.165,.185,.44)),hx((-.165,.185,.44))],'mesh nodes: armour, mail, helm, visor (emissive ember glow, scale its emission to dim / flare), cape, collar, tabard, belt, buckle. cape_0..4 x 5 rows (parent spine_03, 0 = its left), cloth_0..2 x 4 rows front tabard (parent pelvis).')
print('vigil ok: tris',sum(len(p['I']) for p in prims),'verts',sum(len(p['P']) for p in prims),'bones',len(sk.names),'pelvis',round(ph,3),'size MB',round(os.path.getsize(ROOT+'/game/char/vigil.glb')/1e6,1))
