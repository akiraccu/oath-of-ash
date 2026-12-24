"""Layouts of the two test vignettes (Godot space: x, y up, z; rot = degrees about Y; piece fronts face +Z) -> <outdir>/vig_<name>.json.
Shared by env_vigb.py (Blender) and the Godot test scene, and a worked example of how the kit goes together."""
import json, sys, math, numpy as np
def n2(x,z,s=0.):
    v=0.
    for k,(f,a) in enumerate(((.045,1.),(.11,.45),(.27,.18),(.7,.06))): v+=a*math.sin(x*f*6.28*.5+s+k*1.7+1.3*math.sin(z*f*2.3+k))*math.cos(z*f*6.28*.45+s*1.7+k*2.1)
    return v
def nave():
    r=np.random.default_rng(3); L=[]; L_=[]; A=lambda n,x,y,z,rot=0,s=1.,rx=0.,rz=0.: L.append([n,x,y,z,rot,s,rx,rz]); T=lambda x,y,z,e,c,rg=9.: L_.append([x,y,z,e,c,rg])
    for i in range(-3,4):
        for j in range(-5,4): A('floor_nave',i*8,0,j*8-4,int(r.integers(4))*90)
    Z=[24,16,8,0,-8,-16,-24]
    for k,(z,a,b) in enumerate(zip(Z,('cath_wall','cath_win','cath_win_b','cath_win','cath_ruin_a','cath_win','cath_win_b'),('cath_win','cath_wall','cath_ruin_a','cath_win_b','cath_win','cath_ruin_b','cath_win'))):
        A(a,-16,0,z,90); A(b,16,0,z,-90); A('buttress_fly',-17.2,0,z+4,-90); A('buttress_fly',17.2,0,z+4,90)
    cl=['col_whole','col_whole','col_whole','col_broken_a','col_whole','col_whole','col_whole']; cr=['col_whole','col_whole','col_broken_b','col_whole','col_whole','col_broken_a','col_whole']
    for k in range(7): z=28-8*k; A(cl[k],-9,0,z); A(cr[k],9,0,z)
    A('cath_arcade',-9,0,24,90); A('cath_arcade',-9,0,16,90); A('cath_arcade_b',-9,0,8,90,1.); A('cath_arcade',-9,0,-8,90); A('cath_arcade',-9,0,-16,90)
    A('cath_arcade',9,0,24,-90); A('cath_arcade',9,0,0,-90); A('cath_arcade_b',9,0,16,-90)
    A('vault_bay',-12.6,3.4,24); A('vault_bay',-12.6,3.4,16); A('vault_bay',12.6,3.4,24)
    A('front_center',0,0,-32,180); A('cath_win',12.4,0,-31.4); A('cath_win_b',-12.4,0,-31.4)
    A('col_drums',4.2,0,9.5,35); A('col_capital',2.6,.0,12.6,60); A('rubble_a',8.6,0,11.6,10); A('rubble_b',14.2,0,6.5,-90); A('rubble_b',14.2,0,-15,-90); A('rubble_a',-8.8,0,3.6,80); A('rubble_c',-5.8,0,6.,0); A('rubble_c',5.2,0,-15,70); A('rubble_b',-14.2,0,-8,90); A('rubble_c',1.5,0,17,120)
    for i,(z,n) in enumerate(((-4,'pew'),(-7,'pew_b'),(-10,'pew'),(-13,'pew'))): A(n,-3.8,0,z,180+(8 if i==2 else -5)); A('pew' if i!=1 else 'pew_b',4.0 if i!=0 else 4.6,0,z,180+(-4 if i else 24))
    A('stair_8',0,-1.,-19.6,0,1.); 
    for i in(-1,0,1): A('floor_a',i*4,1.0,-23.6); A('floor_b',i*4,1.0,-27.6)
    A('altar',0,1.,-24.6); A('candle_stand',-2.2,1.,-24.2); A('candle_stand',2.2,1.,-24.); A('candelabra',-.9,2.08,-24.6,0,.55); A('candles',.7,2.08,-24.5,0); A('candles',-1.7,1.,-23.,40); A('pedestal',0,1.,-28,0); A('st_angel',0,2.2,-28,0,1.25)
    A('pedestal',-6.4,0,-17.4,30); A('st_queen',-6.4,1.2,-17.4,30,.95); A('pedestal',6.4,0,-17.4,-30); A('st_reaper',6.4,1.2,-17.4,-30)
    for x,z in((-7.75,20),(7.75,20),(-7.75,-12),(7.75,-4)): A('banner_long',x,10.4,z,90 if x<0 else -90)
    A('banner_long',-4.7,17.,-30.55,0,1.25); A('banner_long',4.7,17.,-30.55,0,1.25)
    A('chandelier',-1.6,1.93,3.4,20,1.2,0,38); A('chain_v',0,15.5,-6); A('chain_v',0,13.5,-6); A('chandelier',0,11.6,-6,0,1.5)
    A('brazier_stone',-5.6,0,13.5); A('brazier',5.8,0,-9.4); A('brazier',-5.8,0,-9.4); A('sword_field',5.9,0,3.2,40); A('corpse_sit',-7.4,0,13.6,60); A('corpse_lie',2.8,0,5.4,70); A('sarcophagus',-12.6,0,8.,90); A('sarcophagus',12.4,0,-6,-90); A('st_gargoyle',2.3,0,14.8,200,.9,0,0)
    for i in range(26): A('stones_s@'+'abcd'[i%4],r.uniform(-8,8),0,r.uniform(-16,24),r.uniform(0,360),r.uniform(.6,1.4))
    T(-5.6,2.5,13.5,14,(1,.42,.14),14); T(5.8,1.9,-9.4,7,(1,.42,.14),10); T(-5.8,1.9,-9.4,7,(1,.42,.14),10); T(0,3.4,-24.0,9,(1,.55,.24),12)
    return dict(place=L,lights=L_,cam=[1.7,1.75,27.5],look=[-.4,6.2,-20],lens=20,sun=[-28,152],moon=1)
def grave():
    r=np.random.default_rng(8); L=[]; L_=[]
    H0=lambda x,z: 1.25*n2(x*.8,z*.8,.4)+.085*max(0,-z-2)+.9*max(0,abs(x)-9)**1.15*.12-1.15*math.exp(-((x-PX(z))/3.2)**2)*.35
    def H(x,z): t=min(1,max(0,(math.hypot(x-gx-.4,(z-gz)*.8)-2.6)/2.6)); t=t*t*(3-2*t); return H0(x,z)*t+H0(gx,gz)*(1-t)
    gx,gz=3.0,6.2
    PX=lambda z: 1.6*math.sin(z*.105+.7)+.10*z*.5; A=lambda n,x,z,rot=0,s=1.,dy=0.,rx=0.,rz=0.: L.append([n,x,H(x,z)+dy,z,rot,s,rx,rz])
    st=.75; X=np.arange(-45,45.01,st); Z=np.arange(-62,20.01,st); gx,gz=3.0,6.2
    def hh(x,z): return H(x,z)
    h=[]; c=[]
    for z in Z:
        for x in X:
            y=hh(x,z); d=abs(x-PX(z)); 
            h.append(round(y,3)); pth=max(0,1-(d/1.5)**2)*(.55+.45*n2(x*3,z*3,2)); ash=.34+.5*max(0,n2(x*1.3,z*1.3,5)); mud=max(0,-n2(x*1.1,z*1.1,9)-.25)*.9; c.append([round(min(1,max(0,q)),3) for q in(ash*(1-pth)*(1-mud),pth*.8,mud*(1-pth))])
    A('grave_open',gx,gz,-14)
    T=['tomb_a','tomb_b','tomb_c','tomb_d','tomb_e','cross_a','cross_b','cross_wood','tomb_ledger','tomb_b','tomb_c','tomb_d']; used=[(gx,gz),(gx+1.5,gz)]
    k=0
    for z in np.arange(2.,-44,-3.1):
        for x in np.arange(-16,17,2.75):
            if r.random()<.20: continue
            x2=x+r.normal(0,.5); z2=z+r.normal(0,.45)
            if abs(x2-PX(z2))<2.0 or min(math.hypot(x2-a,z2-b) for a,b in used)<2.5 or math.hypot(x2-gx-.5,z2-gz)<4.2 or math.hypot(x2+6.2,z2+9.5)<3.0 or math.hypot(x2-5.5,z2+13)<3.4: continue
            A(T[int(r.integers(len(T)))],x2,z2,r.normal(0,9),r.uniform(.88,1.18),0,r.normal(0,3.),r.normal(0,3.)); used.append((x2,z2)); k+=1
    A('tree_hanged',-6.2,-9.5,40,1.,-.1); A('tree_gnarl_a',11.5,-5.5,120,1.,-.1); A('tree_gnarl_b',-13.5,1.0,200,1.,-.1); A('tree_dead_a',15,-22,30,1.,-.1); A('tree_gnarl_c',-12,-24,0,1.,-.1); A('tree_gnarl_a',4,-36,250,1.1,-.1); A('tree_gnarl_b',-22,-14,20,1.2,-.1)
    A('pedestal',5.5,-13,-18,1.,-.25); L.append(['st_angel',5.5,H(5.5,-13)+.93,-13,-18,1.1,0,0]); A('oathflame',.4+PX(-14),-14.5,10); A('sword_field',-2.8,1.6,20); A('sword_stuck_a',1.0,3.6,30); A('banner_stand',-3.1,-3.6,15); A('lantern',gx-1.35,gz-1.6,20,1.)
    A('st_cherub',-4.4,-1.4,20,1.); A('sarcophagus',8.4,-2.6,80); A('corpse_sit',7.4,-2.4,-40); A('raven',-4.0,3.5,120); A('raven',6.7,1.5,-60)
    for i in range(7): x=-17+0.4*i; z=8-3.*i; A('fence_iron',x,z,97)
    for i in range(6): A('fence_iron',17.2-.3*i,5-3.*i,83)
    for i,(n,x,z,a) in enumerate((('ward_ruin_a',-14,-38,10),('ward_wall',-10,-38.6,8),('ward_win',-6,-39.1,6),('ward_ruin_c',-2,-39.4,4),('ward_door',4,-40,-4),('ward_ruin_a',8,-39.7,-8),('ward_ruin_b',12.5,-39,-10),('ward_pier',2,-39.8,0))): A(n,x,z,a,1.,-.2)
    for n,x,z,a,s in(('rock_a',-9.2,5.,30,.7),('rock_b',9.6,4.2,100,.8),('rock_d',13.,-10,50,1.),('rock_set_a',-15,-9,20,1.),('rock_set_b',-9.5,-16,90,1.),('rock_set_e',10,-27,40,1.1),('rock_c',5.8,.4,70,.55),('log_a',-9.8,8.2,30,.8),('stump_a',7.6,-8.4,0,.9),('roots_a',-20,-3,60,1.2),('cliff_b',-30,-22,60,1.4),('cliff_c',29,-18,-70,1.6),('cliff_b',33,-38,-60,1.6),('branches',2.,8.6,40,1.),('brambles',-6.6,4.4,40,1.),('brambles',10.8,1.4,120,1.),('brambles',-11,-6,0,1.2)): A(n,x,z,a,s,-.12)
    for i in range(1500):
        x,z=r.uniform(-26,26),12-54*r.random()**1.3
        if abs(x-PX(z))<1.25+r.random()*.8 or (abs(x-gx)<1.3 and abs(z-gz)<1.9) or n2(x*1.7,z*1.7,3)<-.15: continue
        A('grass_'+'abcabcd'[int(r.integers(7))],x,z,r.uniform(0,360),r.uniform(.7,1.4))
    L+= [['sky_cath',26,-6,-210,-14,1.25,0,0],['sky_castle',-120,-30,-330,20,1.,0,0],['sky_spires',120,-30,-300,-30,1.,0,0]]
    L_=[[PX(-14)+.4,H(PX(-14)+.4,-14.5)+1.1,-14.5,16,(1,.42,.14),14],[gx-1.35,H(gx-1.35,gz-1.6)+.5,gz-1.6,2.5,(1,.6,.28),5]]
    return dict(place=L,lights=L_,cam=[.9,H(.9,13)+1.95,13.5],look=[1.6,1.6,-14],lens=26,sun=[-24,196],moon=1,terrain=dict(nx=len(X),nz=len(Z),x0=float(X[0]),z0=float(Z[0]),step=st,h=h,c=c,hole=[gx,gz,.95,1.55]))
def front():
    """the west front of the cathedral with its forecourt"""
    L=[]; A=lambda n,x,y,z,rot=0,s=1.: L.append([n,x,y,z,rot,s,0,0])
    A('front_center',0,0,0); A('front_tower_l',-16.2,0,-6.5); A('front_tower_r',16.2,0,-6.5); A('portal_main',0,0,2.6)
    for s in(-1,1): A('stair_8',s*4,-2,8.2); A('stair_cheek',s*8.6,-2,8.6); A('st_queen',s*10.5,-2,11,-s*15); A('brazier_stone',s*6.5,-2,13); A('cath_win',s*28.4,-2,-13); A('buttress',s*24.6,-2,-12.2); A('ramp_wall',s*13,-7,6.4)
    for i in range(-2,3):
        for j in range(3): A('floor_ward',i*12,-2,12+12*j,0,3.)
    return dict(place=L,lights=[[-6.5,1,13,16,(1,.42,.14),16],[6.5,1,13,16,(1,.42,.14),16],[0,4,-5,40,(1,.45,.18),25]],cam=[-4,0,36],look=[1,17,-4],lens=17,sun=[-32,-50],moon=1)
def bridge():
    """bridge with ruined end, rampart, gate (leaves opened by the test scene) and a flight to the walkway"""
    L=[]; A=lambda n,x,y,z,rot=0,s=1.: L.append([n,x,y,z,rot,s,0,0])
    for i in range(3): A('bridge_span',-6-12*i,0,0); A('bridge_pier',-12*i,0,0)
    for i in range(8):
        for s in(-1,1): A('balustrade_b' if (i,s) in((3,1),(6,-1)) else 'balustrade',-2-4*i,0,s*2.75,0 if s>0 else 180)
    A('post_lantern',.9,0,2.9); A('post_lantern',.9,0,-2.9)
    A('ramp_gate',4.6,0,0,-90); A('gate_iron',4.6,0,0,-90); A('ramp_wall',4.6,0,8,-90); A('ramp_wall_b',4.6,0,-8,-90); A('ramp_tower',5.6,-2,-16.6); A('ramp_wall',4.6,0,16,-90); A('cliff_d',3,-20,13,-60,1.); A('cliff_d',4,-20,-9,-100,1.1); A('cliff_a',0,-6.5,17,-80); A('sky_cath',150,-10,-70,-60,1.1)
    return dict(place=L,lights=[[.9,2.3,2.9,6,(1,.5,.2),9],[.9,2.3,-2.9,6,(1,.5,.2),9],[9,3,0,12,(1,.45,.18),12]],cam=[-22,1.9,.6],look=[4,3.2,-1.2],lens=24,sun=[-30,130],moon=1)
if __name__=='__main__':
    for n in('nave','grave','front','bridge'): d=globals()[n](); json.dump(d,open(f'{sys.argv[1]}/vig_{n}.json','w')); print(n,len(d['place']))
