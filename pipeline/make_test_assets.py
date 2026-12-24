"""Stand-in mannequin + UAL clips under the CONTRACT names, written to SCRATCH/ct, so engine code is testable before the real assets land."""
import sys, os, json; sys.path.insert(0, os.path.dirname(__file__))
from gltf_kit import *; from animkit import ual; import view3d
G=SCRATCH+'/ct'; sk=add_sockets(load_skeleton())
prims,bs=view3d.load_body(UAL2)
pr=[dict(P=np.asarray(p['P']),N=np.asarray(p['N']),UV=np.asarray(p['UV']),I=np.asarray(p['I']),J=np.asarray(p['J']),W=np.asarray(p['W']),material=0,name=f'm{i}') for i,p in enumerate(prims)]
save_character(G+'/char/player.glb',sk,pr,materials=[dict(name='mann',pbrMetallicRoughness=dict(baseColorFactor=[.45,.46,.5,1],metallicFactor=.3,roughnessFactor=.5))])
u=ual(); LO={'idle':'Sword_Idle','walk_f':'Walk_Loop','jog_f':'Jog_Fwd_Loop','sprint':'Sprint_Loop'}
libs={'loco':{**{f'{s}_{k}':v for s in('ls','gs','kt') for k,v in LO.items()},'roll':'Roll_RM','hit_f':'Hit_Chest','stagger':'Hit_Head','knockdown':'Hit_Knockback_RM','death_f':'Death01','death_b':'Death01','fall':'Jump_Loop','land':'Jump_Land'},
 'ls':{'ls_l1':'Sword_Regular_A','ls_l2':'Sword_Regular_B','ls_l3':'Sword_Regular_C','ls_guard':'Sword_Block'}}
sp=dict(walk_f=1.5,jog_f=3.8,sprint=6.4)
for L,m in libs.items():
    clips=[]; js={}
    for k,v in m.items():
        if v not in u: print('missing',v,[x for x in u if x.split('_')[0]==v.split('_')[0]]); continue
        c=u[v]; lp=any(k.endswith(x) for x in('idle','walk_f','jog_f','sprint','guard','fall')); rot=c.rot if c.rot.shape[1]==len(sk.names) else np.concatenate([c.rot,np.repeat(sk.r[None,c.rot.shape[1]:],c.frames,0)],1)
        clips.append(Clip(k,sk,rot,c.pos,c.fps,loop=lp)); js[k]=dict(len=c.length,loop=lp)
        for a,b in sp.items():
            if k.endswith(a): js[k]['speed']=b
        if k.startswith('ls_l'): js[k].update(hit=[[.12,.34,'weapon']],combo=[.3,2],cancel=.4,swoosh=[.1])
        if k=='roll': js[k].update(iframes=[.05,.42],cancel=.9)
    save_anims(f'{G}/anim/{L}.glb',sk,clips); json.dump(js,open(f'{G}/anim/{L}.json','w')); print(L,{k:round(v['len'],2) for k,v in js.items()})
