"""Oldren, the Last Sentinel (NPC): mint black-armored-knight, static pose with both hands on his sword. Plinth cut away, helmet separated so the
head can turn, cape on a 3x4 bone chain, tiny skeleton (root, pelvis, chest, head), breathing / looking / talking clips embedded.
Run: python pipeline/rig_enemies_oldren.py [--debug]"""
from rig_enemies_lib import *
H=1.95; src=load_mint('black-armored-knight'); m=src.copy(); print('bounds',m.P.min(0).round(3),m.P.max(0).round(3))
disc=(np.abs(m.P[:,0])<.60)&(m.P[:,1]<-.80)&(unit(m.N)[:,1]>.97)&(m.P[:,1]>-.87); top=np.quantile(m.P[disc,1],.98); SOLE=max(top+.002,-.846); print('plinth top',top.round(4),'cut',round(float(SOLE),4)); TOP=m.P[:,1].max(); SC=H/(TOP-SOLE); M_=lambda p:(np.asarray(p,float)-[0,SOLE,.06])*SC
m=m.clip(m.P[:,1]-SOLE); c_,l_=m.comps(); print('after base cut',np.sort(np.bincount(l_))[::-1][:8]); keep=np.bincount(l_)>200; m=m.faces(keep[l_[m.F[:,0]]])
# helmet
P=m.P; x=np.abs(P[:,0]); Y,Z=P[:,1],P[:,2]
el=np.hypot(x/.104,(Z-.050)/.122); A=((Y>.66)&(el<1.04)&(Z>-.02))|(Y>.80); B=~A&((Y<.600)|((el>1.13)&(Y<.77)&(Z<.13))|((Z<-.066)&(Y<.728)))
f=m.mincut(A,B); helm,m=m.clip(f),m.clip(-f); print('helm',len(helm.P),helm.comps()[0],'rest',len(m.P),m.comps()[0])
# cape
P=m.P; x=np.abs(P[:,0]); Y,Z=P[:,1],P[:,2]
A=((x>np.interp(Y,[-.8,-.4,0,.25,.33],[.36,.34,.34,.345,.36]))&(Y<.28))|((Z<np.interp(Y,[-.8,-.45,-.3,0,.2,.4,.55],[-.17,-.135,-.120,-.112,-.107,-.104,-.108]))&(x<.30)&(Y<.60)); B=~A&((Z>np.interp(Y,[-.8,-.45,-.3,0,.4],[-.13,-.085,-.075,-.060,-.045]))&(x<.30)|(Y>.70)|((Y>.36)&(x>.23)))
f=m.mincut(A,B); m.tags['cape']=smooth(f,-1,1); print('cape verts',(f>0).sum())
if '--debug' in sys.argv:
    a=helm.copy(); a.tags={}; b=m.copy(); lab=np.where(b.tags['cape']>.5,5,0); b.tags={}; debug_glb(OUT+'/dbg_o.glb',a+b,np.r_[np.full(len(a.P),3),lab]); b2=m.faces(m.tags['cape'][m.F].min(1)<.5); b2.tags={}; debug_glb(OUT+'/dbg_o2.glb',b2,np.zeros(len(b2.P))); sys.exit()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'rig_enemies_oldren2.py')).read())
