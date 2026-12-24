import sys,os; sys.path.insert(0,os.path.dirname(__file__))
from gltf_kit import *
s=load_skeleton(); c=all_ual_clips(); print('bones',len(s.names),'clips',len(c))
# 1 fit identity must reproduce rest
P,Q=s.fk(); f=fit_skeleton({n:P[i] for i,n in enumerate(s.names) if n!='root'}); P2,Q2=f.fk()
print('refit pos err',np.abs(P-P2).max(),'rot err',np.degrees((R.from_quat(Q)*R.from_quat(Q2).inv()).magnitude().max()))
# 2 UAL1 vs UAL2 rest agreement
s1=load_skeleton(UAL1); e=max(np.degrees((R.from_quat(s1.fk()[1][i])*R.from_quat(Q[s.ix[UAL1_TO_COMMON[n]]]).inv()).magnitude()) for i,n in enumerate(s1.names)); print('UAL1/UAL2 rest rot diff deg',round(e,3))
# 3 A-pose body: canonical T-pose clip must raise the arms to a T
A={n:P[i].copy() for i,n in enumerate(s.names) if n!='root'}
for t,sg in(('l',1),('r',-1)):
    a=A[f'upperarm_{t}'].copy(); q=R.from_euler('z',-60*sg,degrees=True)
    for n in s.names:
        if n.endswith('_'+t) and any(k in n for k in('lowerarm','hand','index','middle','ring','pinky','thumb')): A[n]=a+q.apply(A[n]-a)
f=fit_skeleton(A); print('A-pose wrist y',f.fk()[0][f.ix['hand_l']].round(3)); r=f.r.copy(); T=c['A_TPose']; rot,t=T.pose(0); G=f.fk(rot,f.t)[0]; G0=s.fk(rot)[0]
print('after canonical pose, wrist',G[f.ix['hand_l']].round(3),'expected',G0[s.ix['hand_l']].round(3))
for k in('Roll_RM','Sword_Attack_RM','Sword_Dash_RM','Sword_Regular_A','Walk_Loop'): x=c[k]; print(k,'len',round(x.length,2),'root travel',(x.pos['root'][-1]-x.pos['root'][0]).round(2) if 'root' in x.pos else None,'pelvis',x.pos['pelvis'][0].round(2))
save_anims(sys.argv[1],s,[c['Walk_Loop'],c['Roll_RM']]); g=load_clips(sys.argv[1],s); print('roundtrip',{k:round(v.length,2) for k,v in g.items()},'max rot err',np.degrees((R.from_quat(g['Roll_RM'].rot[40])*R.from_quat(c['Roll_RM'].rot[40]).inv()).magnitude().max()).round(4))
