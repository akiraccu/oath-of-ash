"""Ash Cantor: mint hooded-necromancer-character. The staff is cut out (-> game/weapons/staff.glb in the weapon frame), boots and legs are
removed, an inner torn robe continues to the floor, robe and cape hang on bone chains, horned skull pauldrons stay rigid, dead ashen face with
ember eyes. Run: python pipeline/rig_enemies_cantor.py [--debug]"""
from rig_enemies_lib import *
H=1.95; X0=.07; TOP=.780; SOLE=-.945; SC=H/(TOP-SOLE); ORG=np.array([X0,SOLE,-.07]); M_=lambda p:(np.asarray(p,float)-ORG)*SC
src=load_mint('hooded-necromancer-character'); m=src.copy(); c_,l_=m.comps(); print('comps',np.sort(np.bincount(l_))[::-1][:5])
GR=np.array([-.331,.180,.235]); UP=unit([-.017,.180,.028])                      # staff axis inside the fist
def axd(P): d=np.asarray(P)-GR; t=d@UP; return t,np.linalg.norm(d-t[...,None]*UP,axis=-1)
# ---- staff: lower shaft and head come off on either side of the fist
t,r=axd(m.P); sl,m=m.cut_at(-.064-t,GR-UP*.5,[GR-UP*.064],[.045]); t,r=axd(m.P); sh,m=m.cut_at(t-.062,GR+UP*.16,[GR+UP*.062],[.045]); print('staff',len(sl.P),sl.comps()[0],len(sh.P),sh.comps()[0],'rest',len(m.P),m.comps()[0])
# ---- arms: from under the pauldrons (min-cut at the armpit)
AL=np.array([(.330,.34,-.078),(.378,.165,-.088),(.435,-.080,-.012),(.45,-.28,.0)]); AR=np.array([(-.185,.34,-.078),(-.215,.190,-.085),(-.318,.180,.160),(-.340,.180,.300)]); parts={}
for s,pl in (('l',AL),('r',AR)):
    par,d=chain_param(m.P,pl); xo=np.abs(m.P[:,0]-X0); Y,Z=m.P[:,1],m.P[:,2]; sg=1 if s=='l' else -1; same=(m.P[:,0]-X0)*sg>0
    A=same&(((Y<.30)&(Y>-.35)&(d<.050))|((par>1.3)&(d<.12)&(xo>.27))); B=(~same)|(Y>.375)|((xo<.165))|(Z<-.205)|((Y<.05)&(xo<.27)&(Z<.13))
    f=m.mincut(A&~B,B); parts['arm_'+s],m=m.clip(f),m.clip(-f); print('arm',s,len(parts['arm_'+s].P),parts['arm_'+s].comps()[0],'rest',len(m.P),m.comps()[0])
# ---- legs and boots
xo=m.P[:,0]-X0; Y,Z=m.P[:,1],m.P[:,2]; ld=np.minimum(*[chain_param(m.P,[(X0+sg*.11,-.15,-.075),(X0+sg*.165,-.50,-.075),(X0+sg*.20,-.90,-.07)])[1] for sg in (1,-1)])
A=(Y<-.78)|((ld<.07)&(Y<-.45)); el=np.hypot(xo/.235,(Z+.045)/.125); B=(Y>-.20)|((el>1.12)&(Y>-.70)&(ld>.085)&~A)
f=m.mincut(A,B); legs,m=m.clip(f),m.clip(-f); print('legs',len(legs.P),legs.comps()[0],'robe',len(m.P),m.comps()[0])
# ---- cape: everything behind the robe, separated only for the weights
xo=m.P[:,0]-X0; Y,Z=m.P[:,1],m.P[:,2]; zth=np.interp(Y,[-.75,-.5,0,.2,.4],[-.215,-.212,-.212,-.210,-.205])+.10*(np.abs(xo)/.33)**2.2*smooth(Y,.35,.1)
q=shell_faces(m,m.P[:,0],m.P[:,1],-m.P[:,2],(X0,0.),cell=.0045,jump=.0085,vmin=-.70,vmax=.45); vq=np.zeros(len(m.P),bool); vq[m.F[q].reshape(-1)]=True      # outer sheet of the cape; the skirt layer under its hem stays with the robe
hemy=np.interp(xo,[-.34,-.24,-.12,0,.12,.24,.34],[-.575,-.52,-.59,-.60,-.59,-.52,-.575]); A=vq&(Y<.33)&(Z<zth-.012)&(Y>hemy); B=(Z>zth+.018)|(Y>.47)|(Y<hemy-.035)
f=m.mincut(A,B&~A); m.tags['cape']=smooth(f,-1,1)
if '--debug' in sys.argv:
    a=None; L=[]
    for i,(k,v) in enumerate(list(parts.items())+[('legs',legs),('sl',sl),('sh',sh)]): v.tags={}; a=v if a is None else a+v; L.append(np.full(len(v.P),i+1))
    lab=np.where(m.tags['cape']>.5,9,0); q=m.copy(); q.tags={}; debug_glb(OUT+'/dbg_n.glb',a+q,np.concatenate(L+[lab])); q=m.copy(); q.tags={}; debug_glb(OUT+'/dbg_n2.glb',q,lab); sys.exit()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rig_enemies_cantor2.py')).read())
