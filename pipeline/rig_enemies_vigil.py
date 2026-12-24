"""Cursed Vigilant (elite, halberd): mint medieval-knight-armor cut into its real plates (every plate rigid, dark mail in the gaps),
sugarloaf helm (medieval-knight-helmet) with an ember glow behind the visor, tattered cape (black-armored-knight), torn tabard
(skeleton-warrior). Run: python pipeline/rig_enemies_vigil.py [--debug]"""
from rig_enemies_lib import *
H=2.05; SOLE=-.955; HS=.24; HO=np.array([0,1.030,-.020]); TOP=HO[1]+.95*HS; SC=H/(TOP-SOLE); ORG=np.array([0,SOLE,-.01]); M_=lambda p:(np.asarray(p,float)-ORG)*SC
src=load_mint('medieval-knight-armor'); m=src.copy()
dk=sample(src.img['d'],src.UV); iv=np.argmin(lum(dk)+((src.P[:,1]>.2)|(src.P[:,1]<.03)|(np.abs(src.P[:,0])>.05))*9); DARK=src.UV[iv]                       # a texel of the black interior, used for the cut faces
J=dict(pelvis=(0,.085,-.005),spine_01=(0,.235,-.01),spine_02=(0,.375,-.012),spine_03=(0,.530,-.02),neck_01=(0,.850,-.035),Head=(0,.945,-.02))
for s,sg in (('l',1),('r',-1)):
    for k,v in dict(clavicle=(.022,.800,.045),upperarm=(.232,.765,-.030),lowerarm=(.315,.392,-.040),hand=(.362,.138,.040),thigh=(.128,.100,.008),calf=(.146,-.300,.004),foot=(.180,-.845,-.060),ball=(.208,-.922,.105),
        thumb_01=(.345,.098,.105),thumb_02=(.322,.055,.122),thumb_03=(.306,.025,.130),thumb_04_leaf=(.297,-.014,.134),
        index_01=(.404,.006,.134),index_02=(.398,-.040,.137),index_03=(.384,-.072,.136),index_04_leaf=(.368,-.103,.134),
        middle_01=(.406,.006,.110),middle_02=(.400,-.042,.112),middle_03=(.386,-.075,.112),middle_04_leaf=(.368,-.107,.111),
        ring_01=(.406,.006,.084),ring_02=(.400,-.040,.085),ring_03=(.386,-.072,.085),ring_04_leaf=(.368,-.103,.085),
        pinky_01=(.404,.004,.058),pinky_02=(.398,-.036,.060),pinky_03=(.384,-.066,.062),pinky_04_leaf=(.368,-.096,.064)).items(): J[f'{k}_{s}']=(v[0]*sg,v[1],v[2])
# ---- cut into plates
def fld(P,j,sg):
    X=sg*P[:,0]; Y,Z=P[:,1],P[:,2]
    if j=='arm': return np.minimum(.655-Y,X-np.interp(Y,[.50,.58,.60,.66],[.2145,.2165,.2265,.2285]))
    if j=='cuff': return .340+.38*(X-.42)+.22*Z-Y
    if j=='wrist': return .138-Y
    if j=='knee': return np.interp(Z,[-.08,-.064,-.056,.004,.016,.036,.12],[-.312,-.330,-.408,-.408,-.388,-.364,-.364])-Y
parts={}; rest=m
def cut(mesh,j,sg,seed,c,r):
    a,b=mesh.cut_at(fld(mesh.P,j,sg),np.array(seed)*[sg,1,1],np.array(c,float).reshape(-1,3)*[sg,1,1],r,cap=False); print(j,sg,len(a.P),a.comps()[0],len(b.P)); assert len(a.P)>60 and len(b.P)>60; return a,b
for s,sg in (('l',1),('r',-1)):
    arm,rest=cut(rest,'arm',sg,(.30,.56,-.02),(.27,.60,-.025),.16); fore,parts['upperarm_'+s]=cut(arm,'cuff',sg,(.39,.25,0),(.34,.32,0),.16); parts['hand_'+s],parts['lowerarm_'+s]=cut(fore,'wrist',sg,(.40,.0,.1),(.36,.14,.04),.1)
f=.4045-rest.P[:,1]; low,parts['chest']=rest.clip(f),rest.clip(-f)
X,Y,Z=np.abs(low.P[:,0]),low.P[:,1],low.P[:,2]; el=np.hypot(X/.252,(Z-.01)/np.where(Z>.01,.182,.165)); A=(Y<-.035)|((Y<.16)&(el<.72)); B=(Y>.30)|((el>1.0)&(Y>-.03))
f=low.mincut(A,B&~A); legs,parts['fauld']=low.clip(f),low.clip(-f); print('legs',len(legs.P),legs.comps()[0],'fauld',len(parts['fauld'].P),parts['fauld'].comps()[0])
for s,sg in (('l',1),('r',-1)): parts['calf_'+s],legs=cut(legs,'knee',sg,(.16,-.6,0),(.145,-.35,0),.17)
parts['legs']=legs
if '--debug' in sys.argv:
    a=None; L=[]
    for i,(k,v) in enumerate(parts.items()): a=v if a is None else a+v; L.append(np.full(len(v.P),i+1)); print(i+1,k,len(v.P),v.comps()[0])
    debug_glb(OUT+'/dbg_v.glb',a,np.concatenate(L)); sys.exit()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rig_enemies_vigil2.py')).read())
