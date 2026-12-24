# The six areas (executed inside world_build.py). Yaw 0 = piece front towards +Z (towards the arriving player), 180 = towards the cathedral.
def candles(x,y,z,yaw=0,s=1.,light=1): A('candles',x,y,z,yaw,s); D['candles'].append([x,y,z,yaw,s,light,'candles'])
def stand(x,y,z,yaw=0,s=1.,light=1): A('candle_stand',x,y,z,yaw,s); D['candles'].append([x,y,z,yaw,s,light,'candle_stand'])
def brazier(x,y,z,big=0,s=1.,yaw=0,fs=None): A('brazier_stone' if big else 'brazier',x,y,z,yaw,s); fire(x,y+(1.72 if big else 1.16)*s,z,fs or(1.25 if big else .72)*s)
def torch(x,y,z,yaw): A('torch_wall',x,y,z,yaw); a=math.radians(yaw); fire(x+math.sin(a)*.42,y+.25,z+math.cos(a)*.42,.5,1,0)
def drift(x0,z0,x1,z1,h=.35,w=.9): DRIFT.append((x0,z0,x1,z1,h,w))
def spawn(kind,x,z,yaw,y=None,**o): D['spawns'].append(dict(k=kind,p=[round(x,2),round((h1(x,z) if y is None else y)+.03,3),round(z,2)],r=yaw,o=o))
def msg(x,z,text,yaw=0,y=None): D['messages'].append(dict(p=[round(x,2),round(h1(x,z) if y is None else y,3),round(z,2)],r=yaw,t=text))
# ================================================================ terrain drifts first: everything placed later stands on the final ground
for a in((-21,14.5,-21,-29,.55,1.1),(-17,-29,-5,-29,.5,1.0),(5.4,-29,17,-29,.35,.9),(5.3,14.8,17,14.8,.45,1.),(-20,14.8,-6,14.8,.6,1.2),(-21,-42.6,-6,-42.6,.3,.9),(-24,-71.6,-9,-71.6,.55,1.1),(9,-71.6,25,-71.6,.45,1.),(-24.5,-50,-24.5,-70,.5,1.4),(9.5,-93.2,25,-93.2,.4,1.),(-25,-93.2,-9.5,-93.2,.5,1.),(14.6,98.2,26,98.2,.35,.8)): drift(*a)
# ================================================================ 1  HILLSIDE OF UNMARKED GRAVES
gx,gz=GRAVE; A('grave_open',gx,15.0,gz,180,col=1); mark('grave',gx,14.52,gz+.1,180)
G.mass('ash',(1.32,.5,2.5),xform(gx,14.04,gz),step=.3,cham=.12,amp=.09,ao=.01,seed=4) # the grave has half filled with ash
box(gx-.62,gx+.62,13.6,14.52,gz-1.25,gz+1.25,1,'dirt'); D['ramps'].append(dict(x=[gx-.62,gx+.62],z=[gz+.1,gz-1.55],y=[14.52,15.06],b=13.8,l=1,m='dirt'))
D['props']['spawn']=[gx,15.05,gz-2.6,180]
tombs=['tomb_a','tomb_b','tomb_c','tomb_d','tomb_e','cross_a','cross_b','cross_wood','tomb_b','tomb_c','tomb_d','cross_wood']; used=[(gx,gz,3.6),(gx+1.7,gz,2.6),(FLAME1[0],FLAME1[1],7.5),(FLAME1[0]-4,FLAME1[1]-6,4)]
def free(x,z,r): return all(math.hypot(x-a,z-b)>r+c for a,b,c in used)
hero=[('tomb_b',-1.6,151.5,-14,1.15),('cross_b',6.6,148.2,12,1.25),('cross_a',-6.8,146.6,-16,1.3),('tomb_c',2.6,141.2,8,1.15),('sarcophagus',2.6,136.6,74,1.05),('cross_b',-12.4,137.4,-18,1.35),('st_cherub',-3.6,133.6,30,1.15),('tomb_b',-11.6,127.6,-22,1.2),('cross_a',1.8,124.8,16,1.3),('tomb_c',-8.4,120.2,-10,1.2),('sarcophagus',9.2,118.2,-62,1.),('cross_b',-2.2,112.4,-12,1.3),('tomb_ledger',-7.9,124.6,20,1.),('tomb_e',7.4,111.2,10,1.2),('tomb_b',8.4,105.8,18,1.1)]
for n,x,z,a,s in hero: T(n,x,z,a,s,-.06,.5); used.append((x,z,1.6))
trees=[('tree_hanged',-9.6,142.6,40,1.15),('tree_gnarl_a',11.8,140.4,120,1.05),('tree_dead_a',9.4,124.4,35,.92),('tree_gnarl_b',-14.6,131.6,205,1.2),('tree_gnarl_a',-9.8,112.6,250,1.),('tree_gnarl_c',7.8,130.8,30,1.1),('tree_hanged',16.5,113.2,150,1.1),('tree_gnarl_b',-16.4,152.4,60,1.25),('tree_gnarl_a',13.6,155.4,10,1.1),('tree_gnarl_c',-13.2,103.4,80,1.25),('tree_gnarl_c',-15.8,121.4,190,1.3)]
for n,x,z,a,s in trees: T(n,x,z,a,s,-.12); used.append((x,z,1.7))
for z0 in np.arange(158,103,-2.75):
    for x0 in np.arange(-18,21,2.65):
        x=x0+R.normal(0,.6); z=z0+R.normal(0,.5); d=x-float(px(z))
        if abs(d)<2.1 or min(math.hypot(x-float(px(q)),z-q) for q in np.arange(z-4,z+4.1,.5))<1.9 or R.random()<.30 or not free(x,z,.95) or nrm(x,z)[1]<.88: continue
        n=tombs[int(R.integers(len(tombs)))]; T(n,x,z,R.normal(0,10)-d*.8,R.uniform(.88,1.2),-.05,.6,R.normal(0,4),R.normal(0,4)); used.append((x,z,.7))
for i,(x,z,a) in enumerate([(-14.5,157,8),(-17.4,150,84),(-18.6,141.5,88),(-19,135,92),(-18.2,125,96),(-17.8,118.5,94),(-17,111,97)]): T('fence_iron',x,z,a,1.05,-.05,.8)
FE=[(20.2,160),(21,157),(21.6,154),(22,151),(22.1,148),(22.4,142),(22.3,139),(22.0,136),(21.6,133),(21.2,127),(21.6,124),(22,121),(22.4,115),(22.6,112),(22.4,109),(21.8,106)]
for i,(x,z) in enumerate(FE): T('fence_iron',x,z,90+R.normal(0,5),1.05,-.08,.8,0,R.normal(0,4) if i%5 else 14)
def sunk(n,x,z,a,s,bury=.7):
    """a cliff stands in the slope, not on it: its foot goes below the lowest ground under its outline"""
    L={'cliff_a':(11,3.6),'cliff_b':(5,3.9),'cliff_c':(4,3.1)}[n]; M=rot(a,0,0)*s; P=[M@np.array([u*L[0],0,v*L[1]]) for u in np.linspace(-1,1,7) for v in(-1,-.5,0,.5,1)]; return min(h1(x+q[0],z+q[2]) for q in P)-bury-h1(x,z)
for n,x,z,a,s,dy in(('cliff_b',-27,150,62,1.5,-1.2),('cliff_c',-27.5,137,80,1.6,-1.),('cliff_b',-28,124,95,1.6,-1.5),('cliff_a',-26,108,78,1.3,-2.),('cliff_c',-20,166,118,1.7,-1.),('cliff_b',-3,175,168,1.7,-1.5),('cliff_c',13,173,-158,1.7,-1.2),('cliff_b',25,167,-128,1.5,-3),('rock_a',-13.4,147,30,1.1,-.35),('rock_b',12.2,149.4,100,1.,-.2),('rock_d',14.8,134.2,50,1.2,-.3),('rock_set_a',-16,139.6,20,1.3,-.3),('rock_set_b',12.4,107.2,90,1.2,-.25),('rock_set_e',-12.6,117.2,40,1.2,-.25),('rock_c',5.2,143.8,70,.8,-.12),('rock_set_d',17.2,121.4,10,1.4,-.3),('rock_set_f',-15,109,160,1.4,-.3),('rock_a',18.4,146.2,200,1.2,-.4),('rock_set_c',-7,152.8,60,1.,-.25),('log_a',-10.6,137.2,195,.9,-.05),('stump_a',11.2,128.0,0,1.,-.04),('roots_a',-15.4,135.8,60,1.3,-.15),('roots_a',-13.8,126.6,80,1.2,-.15),('branches',5.8,138.8,40,1.,0),('branches',-9.8,133.6,140,1.,0),('brambles',-4.8,148.6,40,1.1,-.02),('brambles',10.4,136.4,120,1.1,-.02),('brambles',-12.2,144.4,0,1.2,-.02),('brambles',7.6,115.6,60,1.,-.02),('brambles',-11.8,122.6,30,1.2,-.02),('roots_b',-8.8,141.0,30,1.1,0),('gravel',14.6,117.6,0,1.,-.12)):
    if n[:5]=='cliff': dy=sunk(n,x,z,a,s*1.2); print('  cliff',n,x,z,'ground',round(h1(x,z),1),'dy',round(dy,1)); T(n,x,z,a,s*1.2,dy)
    else: T(n,x,z,a,s,dy,.4)
    used.append((x,z,1.4))
for x,z,a,s,n in((.3,146.4,24,1.,'a'),(-5.6,139.2,-30,1.,'b'),(-9.6,130.6,14,1.05,'a'),(-1.8,120.6,40,1.,'b'),(.6,117.6,-22,1.,'a'),(6.4,109.8,70,1.,'b')): T('sword_stuck_'+n,x,z,a,s)
T('sword_field',5.0,121.4,30,1.1,-.07,1.); T('corpse_sit',-10.4,140.6,120,1.); T('lantern',-9.2,140.2,20); fire(-9.2,h1(-9.2,140.2)+.12,140.2,.12,1,0); T('corpse_lie',2.0,132.6,40,1.,.02,1.); T('corpse_sit',3.5,125.9,205); T('raven',-1.6,151.5,150,1.1,1.86); T('raven',7.6,118.4,20,1.1,1.2); T('raven',-12.4,137.4,60,1.1,3.0); T('skull',1.0,140.2,60); T('skull',-6.4,126.4,-40)
for x,z,a in((2.6,150.4,10),(-6.0,143.4,-20),(-10.6,126.2,0),(-4.6,117.4,30),(6.0,104.6,0)): candles(x,h1(x,z),z,a,1.,1 if z in(150.4,126.2) else 0)
T('banner_stand',-5.4,115.2,24,1.05,0,.2); T('banner_stand',-.6,128.4,-160,1.,0,.2)
# a broken chapel wall closes the hill towards the flame: the path squeezes past it
for n,x,z,a,s in(('ward_ruin_a',-12.0,106.4,14,1.),('ward_win',-8.1,105.6,9,1.),('ward_ruin_c',5.8,102.8,-14,1.),('ward_ruin_b',9.8,103.2,-4,1.)): T(n,x,z,a,s,-.25)
T('rubble_b',-5.2,104.4,190,.7,-.12,.5); T('rubble_c',3.0,104.4,40,1.,0,.7); T('rubble_c',-10,103.8,10,1.,0,.7)
mark('title_a',-1.2,17.2,162.5,176); mark('title_b',4.5,3.4,109.5,186)
spawn('bones',-6.6,128.6,182); spawn('bones',4.2,112.0,20,rise=1,r=7.0)
msg(2.5,150.2,"{move_f}{move_l}{move_b}{move_r}  Walk. Hold {dodge} to run.\nMouse or right stick turns your gaze."); msg(-3.4,140.4,"{lock}  Fix your eyes on a foe.\n{attack}  Strike.   {heavy}  Strike hard, hold to gather strength."); msg(-6.4,133.2,"He has not seen you. A blade in the back needs no second blow.\nBehind an unaware foe:  {attack}"); msg(-3.0,121.2,"{dodge}  Roll through the blow, not away from it.\n{guard}  Raise your shield.   {parry}  Turn the blade aside."); msg(1.6,103.4,"{heal}  Drink from the Ember Flask.\nA kindled Oathflame fills it again, and wakes the dead.")
# ================================================================ 2  OATHFLAME I
fx,fz=FLAME1; D['props']['flame1']=[fx,1.0,fz,20]; T('st_angel',fx-6.2,fz-7.0,32,1.35,.85); T('pedestal',fx-6.2,fz-7.0,32,1.25,-.35); D['props']['oldren']=[fx-3.9,h1(fx-3.9,fz-2.2),fz-2.2,42]
mark('flame1',fx+2.35,1.0,fz+1.1,245); mark('oldren',fx-3.9,h1(fx-3.9,fz-2.2),fz-2.2,42)
for x,z,a,n in((fx-7.4,fz+1.6,-10,'sword_field'),(fx-3.1,fz-6.4,40,'sword_stuck_a'),(fx+3.4,fz-4.8,-20,'sword_stuck_b'),(fx-8.6,fz-3.0,70,'sword_stuck_a')): T(n,x,z,a,1.05)
T('log_a',fx+.6,fz+4.0,8,.72,-.02); T('corpse_sit',fx-7.8,fz-5.4,60); T('jar',fx-5.6,fz+3.4,0,.9); T('jar',fx-6.2,fz+3.9,70,.7); T('banner_stand',fx-9.4,fz+.6,60,1.1); T('banner_stand',4.6,91.6,-40,1.1)
for x,z,a in((fx-5.3,fz-5.7,0),(fx-7.2,fz-5.1,60),(fx-4.9,fz-3.4,120)): candles(x,h1(x,z),z,a,1.05,1 if a==0 else 0)
T('ward_ruin_a',-14.4,86.4,88,1.,-.3); T('cliff_b',-18.2,92.6,70,.8,-1.4); T('rock_a',-14.4,96.6,40,1.2,-.4); T('rock_set_d',-12.6,87.6,120,1.1,-.3); T('tree_gnarl_a',-14.8,90.8,100,1.0,-.1)
T('rubble_a',-12.0,85.4,40,.85,-.2,.4); T('tree_gnarl_b',-11.8,99.8,20,1.05,-.1)
# the arch of vows: frame for the first full view
for s in(-1,1): mason('block',s*3.55-.95,s*3.55+.95,-.6,4.25,81.9,83.9,.3,seed=2+s); A('st_gargoyle',s*3.75,4.25,82.9+0,0 if s<0 else 0,.0001,col=0) if False else None
A('cath_arcade',0,-4.75,82.9,0); T('ward_ruin_a',-6.6,83.1,180,1.,-.2); T('ward_ruin_a',6.6,83.1,0,1.,-.2); T('ward_ruin_b',-10.6,82.8,4,1.,-.3); T('ward_ruin_b',10.4,82.9,-6,1.,-.3); A('banner_long',-3.5,4.1,83.98,0,.8); A('banner_long',3.5,4.1,83.98,0,.8)
A('chain_sag',0,6.2,82.9,0,1.3); brazier(-3.55,0.0,85.6,0,1.05); brazier(3.55,0.0,85.6,0,1.05)
# the locked gate: gatehouse, yard behind it, stair up to the rampart
A('ramp_gate',12.6,1.0,94.2,-90); D['props']['gate']=[12.6,1.0,94.2,-90]
for z,n in((100.2,'ramp_wall_b'),(88.2,'ramp_wall')): A(n,12.6,1.0,z,-90)
torch(10.72,3.0,96.9,-90); torch(10.72,3.0,91.5,-90); torch(26.0,3.6,97.0,-120)
for x in(16.6,20.6,24.6): A('ward_wall',x,1.0,99.1,180 if x!=20.6 else 0)
A('ward_wall',27.2,1.0,97,-90); A('ward_ruin_a',27.2,1.0,93,-90); A('ward_wall',16.6,1.0,89.9,0); A('ward_wall',20.2,1.0,89.9,0)
A('stair_2',23.0,1.0,92.3,0); A('stair_2',25.0,1.0,92.3,0); mason('block',21.55,22.0,.6,5.0,86.0,94.6,.22,seed=8); T('cart',17.6,96.6,60,1.); T('jar',19.4,98.2,0); T('corpse_sit',24.9,97.9,215)
msg(15.6,95.6,"The gate obeys only those who come from within.",90,1.0) if False else None
# ================================================================ 3  BRIDGE OF VOWS   deck y 0, x 0, z 80..20
for z in(74,62,50,38,26): A('bridge_span',0,0,z,90)
for z in(80,68,56,44,32,20): A('bridge_pier',0,0,z,90)
bro={(1,3),(-1,5),(1,8),(-1,9),(-1,12)}
for i in range(15):
    for s in(-1,1): A('balustrade_b' if (s,i) in bro else 'balustrade',s*2.75,0,78-4*i,90 if (i+s)%2 else -90)
for s in(-1,1): A('post_lantern',s*2.95,0,80.6,0); fire(s*2.95,2.1,80.6,.22,1,0); A('post_lantern',s*2.95,0,19.9,0); fire(s*2.95,2.1,19.9,.22,1,0)
for z,n,sc in((68,'st_mourner',1.15),(56,'st_angel',.92),(44,'st_mourner',1.15),(32,'st_reaper',1.)): 
    for s in(-1,1):
        if (z,s)==(44,1): A('st_mourner',4.5,-.05,44.3,-60,1.1,0,0) ; continue
        if (z,s)==(56,-1): A('pedestal',-4.0,-.9,56,90,1.05); continue
        A(n,s*4.05,-.02,z,-90*s,sc)
pil=[(-1.9,73.2),(1.95,71.0),(-2.0,65.4),(-1.2,64.9),(1.9,62.6),(1.1,61.8),(1.95,60.9),(-1.9,54.2),(1.7,51.8),(-1.85,47.0),(-1.0,46.3),(-1.9,45.4),(1.9,40.4),(1.0,39.7),(-1.8,35.0),(1.85,29.0),(-1.95,27.6)]
for i,(x,z) in enumerate(pil): A('corpse_sit',x,.02,z,180+R.normal(0,9),R.uniform(.97,1.05)); 
for i in(0,3,5,8,10,13,15): x,z=pil[i]; candles(x+(.1 if x<0 else -.1),.02,z-.75,40*i,1.,1 if i in(0,5,10,15) else 0)
A('corpse_lie',.9,.03,57.2,70); A('sword_stuck_b',-.2,-.03,33.6,30); A('banner_stand',-2.35,0,58.6,60,1.); A('banner_stand',2.35,0,48.4,-60,1.); A('banner_stand',-2.35,0,37.6,70,1.); A('rubble_c',1.4,.0,66.4,20,.8); A('rubble_c',-1.4,.0,42.0,120,.8); A('raven',2.75,1.17,70.2,150,1.1); A('raven',-2.75,1.17,50.6,60,1.1); A('raven',-2.75,1.17,49.9,120,1.05); A('skull',.6,.02,44.0,70)
mark('bridge',0,0.02,77.0,180); mark('vista',0,.02,69.0,180)
# ravine walls
for x,z,a,s,dy in((-15,82.5,176,1.25,-25),(13,82.5,186,1.2,-25.5),(35,80,200,1.4,-26),(-37,84,165,1.5,-24),(-14,16.8,4,1.25,-25),(12,17.2,-5,1.2,-25),(36,16,-24,1.4,-28),(-36,17,14,1.5,-22),(33.5,-8,86,1.2,-24),(34,-28,94,1.3,-24),(34.5,100,85,1.4,-23),(34,122,92,1.4,-15),(35,144,88,1.4,-10)): A('cliff_d',x,dy,z,a,s,vr=0)
# ================================================================ RAMPART   walk y +4, x 24, z 90..-46
RW=lambda n,z: A(n,24,-1,z,-90)
for z in(86,78): RW('ramp_wall' if z==78 else 'ramp_wall_b',z)
mason('block',21.4,26.6,-3.,-1.0,79.5,90.3,0,seed=11)
for z in(74,62,50,38,26): A('bridge_span',24,-1,z,90)
for z in(80,68,56,44,32): A('bridge_pier',24,-1,z,90)
for i,z in enumerate((70,62,54,46,38,30)): RW('ramp_wall_b' if i in(1,4) else 'ramp_wall',z)
for z in(6,-2,-18,-26,-34,-42): RW('ramp_wall_b' if z in(-26,) else 'ramp_wall',z)
for i,z in enumerate(np.arange(88,27,-4)): A('balustrade_b' if i in(4,9,13) else 'balustrade',25.42,4.0,z,90)
for i,z in enumerate(np.arange(8,-46,-4)): A('balustrade_b' if i in(3,10) else 'balustrade',25.42,4.0,z,90)
mason('block',21.75,26.4,-6.,-1.0,-46.4,10.2,0,seed=12)                       # plinth under the ward rampart
mason('block',21.95,25.9,-1.0,4.0,-14.05,-5.95,0,seed=13,col=1); mason('stone',21.95,22.4,4.0,4.95,-14.0,-11.1,.16,seed=14)
# bastion: the katana's keeper
mason('block',18.2,30.4,-14.,3.98,15.3,26.0,0,seed=15,step=1.); mason('block',22.05,30.4,-14.,3.98,9.9,15.35,0,seed=17,step=1.); mason('slab',18.1,30.5,3.70,4.02,15.2,26.1,0,col=0,seed=16,step=1.,amp=.015); mason('slab',21.95,30.5,3.70,4.02,9.8,15.25,0,col=0,seed=18,step=1.,amp=.015)
def merlons(x0,z0,x1,z1,skip=()):
    L=math.hypot(x1-x0,z1-z0); n=int(L/1.7); yaw=0
    if abs(x1-x0)>.1: mason('block',x0,x1,4.0,4.95,z0-.27,z0+.27,.14,seed=int(z0),step=.6)
    else: mason('block',x0-.27,x0+.27,4.0,4.95,min(z0,z1),max(z0,z1),.14,seed=int(x0),step=.6)
    for i in range(n):
        if i%2 or i in skip: continue
        t=(i+.5)/n; x=lerp(x0,x1,t); z=lerp(z0,z1,t); w=.5
        mason('block',x-(.5 if abs(x1-x0)>.1 else .25),x+(.5 if abs(x1-x0)>.1 else .25),4.95,5.75+R.uniform(-.25,.1),z-(.25 if abs(x1-x0)>.1 else .5),z+(.25 if abs(x1-x0)>.1 else .5),.12,seed=i,step=.5,over=.06)
merlons(18.4,25.75,22.2,25.75); merlons(25.9,25.75,30.2,25.75); merlons(30.1,10.2,30.1,25.6,(4,)); merlons(25.9,10.25,30.2,10.25); merlons(18.45,19.2,18.45,25.6); mason('stone',18.2,22.4,3.9,4.95,15.35,15.85,.16,seed=81); mason('stone',22.1,22.6,3.9,4.95,9.95,15.85,.16,seed=82)
A('corpse_sit',27.9,4.02,21.9,150,1.05); stand(29.0,4.02,23.4,20); stand(29.2,4.02,20.4,70); candles(27.2,4.02,23.0,0); candles(28.6,4.02,20.6,50,1.,0); A('st_mourner',28.7,4.0,24.4,205,1.05); D['props']['katana']=[27.0,4.02,21.2,-30]
A('banner_stand',19.4,4.0,24.4,30,1.1); A('banner_stand',29.2,4.0,12.0,-30,1.1); A('jar',28.9,4.0,17.2,0); A('jar',29.2,4.0,16.6,60,.8); A('rubble_c',21.2,4.0,18.6,40,.8); A('sword_stuck_b',24.6,3.98,23.2,40); brazier(19.6,4.0,20.6,0,1.)
A('raven',30.1,4.95,16.4,100,1.1); A('corpse_lie',27.6,4.03,13.4,30)
spawn('bones',24.6,18.6,180,4.0,rise=1,r=6.5); spawn('bones',21.2,17.8,150,4.0,rise=1,r=7.5,d=.7)
# the two halves of the kit's gate passage stand 2 cm apart: a strip of stone behind the joint, otherwise the sky shines through the wall
def joint(x,y,z,yaw):
    h=[(1.5,-.1),(1.5,.7),(1.5,1.5),(1.5,2.2),(1.464,2.563),(1.358,2.913),(1.186,3.234),(.954,3.516),(.672,3.748),(.349,3.919)]; pr=np.array(h+[(0,4.025)]+[(-a,b) for a,b in h[::-1]]); M=xform(x,y,z,yaw)
    t=np.gradient(pr,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); n=np.stack([-t[:,1],t[:,0]],1); n*=np.sign(((np.array([0,1.8])-pr)*n).sum(1))[:,None]; q=pr-n*.03; k=len(q); s=np.concatenate(([0],np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))))
    P=np.concatenate([np.c_[q,np.full(k,-.3)],np.c_[q,np.full(k,.32)]]); N=np.tile(np.c_[n,np.zeros(k)],(2,1)); uv=np.concatenate([np.c_[np.zeros(k),s],np.c_[np.full(k,.62),s]])/2.; F=np.array([f for i in range(k-1) for f in((i,i+1,i+k+1),(i,i+k+1,i+k))])
    c=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); F[(c*N[F[:,0]]).sum(1)>0]=F[(c*N[F[:,0]]).sum(1)>0][:,[0,2,1]]
    G.add('stone',P@M[:3,:3].T+M[:3,3],N@M[:3,:3].T,uv,np.tile([.42,.41,.40,0.],(2*k,1)),F)
joint(0,0,17,0); joint(12.6,1.0,94.2,-90)
# ================================================================ 4  SUNKEN WARD   floor y -4
A('ramp_gate',0,0,17,0); D['props']['port']=[0,3.35,17,0]; A('portcullis',0,3.15,17.4,0,col=0)
for x,n in((8,'ramp_wall'),(15.2,'ramp_wall_b'),(-8,'ramp_wall'),(-16,'ramp_wall_b')): A(n,x,0,17,0)
A('ramp_tower',-24.6,-2.,16.4,20); mason('block',-26,18.3,-7,0.,14.9,18.9,0,seed=20,step=1.); T('rubble_a',-4.4,5.4,0,.9,-.2) if False else None
mason('slab',-4.3,4.3,-.35,0.,11.95,20.4,0,seed=21,step=1.,amp=.012); mason('block',-5.,5.,-5,-.33,12.,15.2,0,seed=22)
for y,z in((-2,10),(-4,6)): A('stair_8',0,y,z,180)
for s in(-1,1): slopewall('block',s*4.45-.42,s*4.45+.42,12.,4.2,-5.,1.0,-3.0,seed=23+s); mason('block',s*4.45-.6,s*4.45+.6,-4.6,-2.5,3.2,4.4,.25,seed=25+s); torch(s*2.95,1.9,14.75,180)
brazier(-4.45,-2.5,3.8,0,.0001) if False else None
for s in(-1,1): fire(s*4.45,-2.55+1.16*.8,3.8,.68); A('brazier',s*4.45,-2.55,3.8,0,.8,col=0)
# inner floor pieces, tilted and sunk so no grid shows
for x,z,n,a,s in((0,1.6,'floor_c',0,1.),(3.6,-1.4,'floor_b',90,1.),(-1.2,-4.6,'floor_b',180,1.05),(2.4,-8.2,'floor_c',270,1.1),(1.2,-13.6,'floor_b',0,1.),(-.9,-18.6,'floor_c',90,1.),(1.8,-24.4,'floor_b',180,1.1),(9.4,-9.8,'floor_b',20,1.),(-13.4,-2.4,'floor_c',12,1.),(-12.8,-22.4,'floor_b',-15,1.),(12.6,-20.6,'floor_c',40,1.)): T(n,x,z,a,s,-.03,0,R.normal(0,.6),R.normal(0,.6))
# cloister, west
for i,z in enumerate(np.arange(12.6,-28,-4.0)):
    n=['ward_cloister','ward_cloister','ward_cloister_b',None,'ward_cloister','ward_cloister_b','ward_cloister','ward_cloister',None,'ward_cloister','ward_cloister'][i]
    if n: A(n,-16.6,-4.08,z,90 if n=='ward_cloister' else -90)
    m=['ward_wall','ward_win','ward_wall','ward_win','ward_ruin_c','ward_ruin_b','ward_wall','ward_win','ward_wall','ward_ruin_a','ward_wall'][i]; A(m,-21.4,-4.1,z,90)
for z in(10.6,2.6,-13.4,-25.4): A('ward_pier',-16.6,-4.1,z,0,(.9,.88,.9))
for z in(10.6,-15.4): A('vault_bay',-19.0,-4.75,z,0,(.6,.70,.5),vr=140)
T('sarcophagus',-19.6,-7.2,90,1.); T('sarcophagus',-19.6,7.4,90,1.); T('corpse_sit',-20.4,-12.6,90); T('coffin',-18.7,2.6,70,1.); candles(-19.4,h1(-19.4,-9.4),-9.4,0); candles(-20.2,h1(-20.2,5.2),5.2,0); T('tomb_ledger',-14.2,6.6,85,1.); stand(-18.2,h1(-18.2,-23.6),-23.6,0); T('st_reaper',-19.5,-27.0,45,1.); T('rubble_a',-15.0,-5.4,100,.7,-.15); T('rubble_b',-13.8,13.2,0,.9,-.1); T('pillory',-10.4,8.6,30)
for x,z,n,a in((-20.7,-3.2,'rubble_b',90),(-15.2,-9.2,'rubble_c',0)): T(n,x,z,a,.85,-.05)
# the tree of the unburied, with the claymore
tx,tz=TREE; ty=h1(tx,tz); A('tree_dead_a',tx,ty-.15,tz,200,1.28); T('sword_field',tx+3.3,tz+1.6,60,.95); T('sword_field',tx-3.4,tz-1.2,200,1.05)
for x,z,a,n in((tx+1.4,tz+3.6,10,'a'),(tx-2.6,tz+3.0,70,'b'),(tx+3.2,tz-2.4,120,'a'),(tx-.6,tz-3.8,200,'b'),(tx+4.6,tz+.2,40,'a'),(tx-4.8,tz+1.4,300,'a')): T('sword_stuck_'+n,x,z,a,1.1)
T('corpse_sit',tx+.25,tz+1.5,4,1.04); T('corpse_sit',tx-1.7,tz+1.0,-60); T('corpse_lie',tx+2.4,tz+3.3,140); candles(tx-.75,h1(tx-.75,tz+2.0),tz+2.0,0); candles(tx+1.4,h1(tx+1.4,tz+1.7),tz+1.7,70,1.,0); candles(tx-2.4,h1(tx-2.4,tz+2.0),tz+2.0,140,1.,0); D['props']['claymore']=[tx+.35,h1(tx+.35,tz+2.35),tz+2.35,20]
for a in range(4): b=math.radians(40+a*90); A('chain_v',tx+math.cos(b)*2.3,ty+5.2-.4*a,tz+math.sin(b)*2.3,a*50,1.)
A('lantern',tx+math.cos(math.radians(130))*2.3,ty+2.38,tz+math.sin(math.radians(130))*2.3,0,1.2); fire(tx+math.cos(math.radians(130))*2.3,ty+2.5,tz+math.sin(math.radians(130))*2.3,.13,1,0)
# well corner, transverse ruin
T('well',9.6,-24.2,-20,1.); T('cart',13.4,-3.4,155,1.); T('rubble_a',14.9,-15.6,-60,.8,-.15); T('jar',7.7,-25.8,0,1.); T('pew_b',5.0,-20.9,14); T('pew',12.4,-25.6,-120)
for x,z,n,a in((-14.4,-19.0,'ward_ruin_c',0),(-10.4,-19.0,'ward_door',0),(-6.4,-19.0,'ward_ruin_a',0),(5.3,-19.2,'ward_ruin_a',180),(9.3,-19.2,'ward_win',180),(13.3,-19.2,'ward_ruin_b',4)): A(n,x,-4.1,z,a)
T('rubble_c',-3.4,-18.0,60,1.); T('rubble_c',4.0,-21.0,0,.8); T('rubble_b',7.6,-17.6,0,.7,-.1); torch(7.0,-1.3,-18.72,0); T('banner_stand',2.9,-21.2,-8,1.1); A('banner_long',-10.4,1.45,-18.45,0,.62) if False else None
# stair to the rampart, east side
for y,z in((-4,10),(-2,6),(0,-1),(2,-5)): A('stair_4',19.95,y,z,0,(.98,1.,1.))
mason('block',18.0,21.8,-5.,-2.,4.05,8.1,0,seed=30); mason('block',18.0,21.8,-5.,0.,.95,4.1,0,seed=31); mason('block',18.0,21.8,-5.,0.,-3.05,1.05,0,seed=31); mason('block',18.0,21.8,-5.,2.,-7.05,-2.95,0,seed=32); mason('block',18.0,22.0,-5.,4.0,-11.1,-6.95,0,seed=33); mason('slab',17.95,22.1,3.97,4.02,-11.1,-6.95,0,seed=34,col=0,amp=.01)
slopewall('block',17.45,17.95,12.,4.,-5,-3.1,.9,seed=35); mason('block',17.45,17.95,-5,.9,1.0,4.05,.22,seed=36); slopewall('block',17.45,17.95,1.,-7.,-5,.9,4.9,seed=37); mason('block',17.45,17.95,-5,4.95,-11.6,-6.95,.22,seed=38); mason('block',17.45,21.9,-5,4.95,-11.6,-11.1,.22,seed=39)
for z,y in((4.02,.2),(.98,.2),(-3.0,2.3),(-7.0,4.1),(-11.35,4.2)): mason('stone',16.75,17.6,-4.6,y,z-.42,z+.42,.24,seed=int(90+z),step=.6); mason('stone',16.45,17.6,-4.6,-3.2,z-.55,z+.55,.22,seed=int(70+z),step=.6)
A('banner_long',17.36,3.5,-9.2,-90,.95); A('banner_long',17.36,1.6,-5.0,-90,.8); A('pedestal',16.6,-4.6,-9.2,-90,.95); A('st_mourner',16.6,-3.45,-9.2,-90,1.0); candles(15.5,h1(15.5,-9.7),-9.7,0); candles(15.6,h1(15.6,-8.5),-8.5,70,1.,0); T('jar',16.7,2.7,20); T('jar',16.3,2.1,80,.8); T('coffin',16.2,-1.2,4); T('rubble_b',16.0,9.6,-90,.8,-.1); T('tree_gnarl_b',13.0,10.6,60,.85,-.1)
mason('stone',17.2,18.2,-4.6,-2.6,11.6,12.6,.25,seed=40); A('st_gargoyle',17.7,-2.6,12.1,-60,.72,col=0); torch(17.4,-.6,2.5,-90); 
# retaining wall, first terrace, grand stair
for x0,x1,s in((-22.4,-4.0,41),(4.0,21.8,42)): mason('block',x0,x1,-5.,.02,-30.35,-29.15,.28,seed=s)
for x,n in((-20,'balustrade'),(-15.9,'balustrade'),(-7.0,'balustrade_b'),(7.4,'balustrade'),(11.5,'balustrade_b'),(19.6,'balustrade')): A(n,x,.02,-29.75,0)
for y,z in((-4,-31),(-2,-35)): A('stair_8',0,y,z,0,(1.,1.,1.))
for y,z in((0,-43),(2,-47)): A('stair_8',0,y,z,0)
mason('slab',-4.3,4.3,-.5,0.,-41.1,-36.95,0,seed=43,amp=.012,step=1.)
for z,y in((-30.6,-3.2),(-33.4,-1.8),(-36.2,-.4),(-42.6,.8),(-45.4,2.2),(-48.2,3.6)):
    for q in(-1,1): xx=q*(3.45+.12*math.sin(z*3)); yy=math.floor((y+4.)/.1667+.5)*.1667-4.+.02; candles(xx,yy,z,z*40*q,1.05,1 if (z,q) in((-30.6,1),(-33.4,-1),(-36.2,1),(-42.6,-1),(-45.4,1),(-48.2,-1)) else 0)
for q in(-1,1): brazier(q*3.4,0.,-39.2,0,1.05)
for s in(-1,1):
    slopewall('block',s*4.4-.4,s*4.4+.4,-29.2,-37.,-5.,-3.0,.95,seed=44+s); mason('block',s*4.4-.62,s*4.4+.62,-4.8,-2.6,-29.15,-28.0,.26,seed=46+s); A('st_gargoyle' if s<0 else 'st_gargoyle_b',s*4.4,-2.6,-28.6,-s*18,.8,col=0)
    slopewall('block',s*4.4-.4,s*4.4+.4,-41.4,-49.,-1.,1.0,4.95,seed=48+s); torch(s*6.6,-1.7,-29.13,0)
    for x0,x1 in(((4.0,21.9) if s>0 else (-22.4,-4.0)),): mason('block',x0,x1,-1.,4.02,-42.2,-41.0,.28,seed=50+s)
for x,n in((-20,'balustrade'),(-15.9,'balustrade_b'),(-11.8,'balustrade'),(-7.6,'balustrade'),(7.6,'balustrade'),(11.7,'balustrade'),(15.8,'balustrade_b'),(19.8,'balustrade')): A(n,x,4.02,-41.6,0)
# terrace: the cantor's pulpit, graves of the clergy
T('st_reaper',-17.8,-37.6,60,1.05); T('pedestal',-17.8,-37.6,60,1.,-.9); mason('block',-12.5,-8.7,-.6,.78,-33.1,-30.33,.2,seed=101,step=.6); D['ramps'].append(dict(x=[-11.7,-9.5],z=[-34.75,-33.05],y=[-.02,.78],b=-.6,l=1))
for q,(y,z0,z1) in enumerate(((.2,-34.75,-34.2),(.4,-34.2,-33.65),(.6,-33.65,-33.05))): mason('slab',-11.7,-9.5,-.4,y,z0,z1+.02,0,seed=102+q,col=0,step=.6,amp=.012)
stand(-9.05,.78,-30.75,0); stand(-12.15,.78,-30.75,30); candles(-12.0,.78,-32.6,0); candles(-9.2,.78,-32.4,50,1.,0); T('tree_gnarl_b',-15.0,-34.6,140,.9,-.1); T('tree_gnarl_a',14.6,-36.2,60,.85,-.1)
for x,z,a,n in((-8.0,-39.4,10,'tomb_b'),(-11,-39.7,-6,'cross_b'),(-14.0,-39.5,4,'tomb_c'),(8.6,-39.4,-8,'cross_a'),(12,-39.6,6,'tomb_b'),(16.8,-39.2,0,'tomb_c'),(18.8,-33.4,-80,'sarcophagus'),(8.4,-33.0,30,'tomb_d')): T(n,x,z,a,1.1,-.04)
T('corpse_sit',7.2,-36.8,-90); T('raven',19,-33.2,40,1.1,1.2)
mark('ward',0,.02,13.2,180); mark('ward_low',0,-3.95,1.2,180)
spawn('bones',2.6,-8.0,20,patrol=[[2.8,-5.0],[1.6,-15.6],[-6.0,-16.6],[-12.2,-9.6],[-6.4,-2.6]]); spawn('bones',-10.6,-5.2,60,rise=1,r=0,trig='claymore'); spawn('bones',-1.4,-25.8,178); spawn('cantor',-10.6,-31.7,0,.78)
msg(-.6,-1.2,"{art}  Weapon art: spends Focus, breaks a stance.\nBlood wakes Focus again.",0)
# ================================================================ 5  CATHEDRAL STEPS   forecourt y +4, upper terrace +6
for s in(-1,1):
    A('pedestal',s*9.6,3.9,-52.6,-s*24,1.3); A('st_queen',s*9.6,5.45,-52.6,-s*24,1.18); brazier(s*7.0,4.0,-50.6,1,.9)
    brazier(s*10.2,4.0,-68.2,1,1.05); T('col_broken_a' if s<0 else 'col_broken_b',s*18.6,-57.4,40,1.); T('col_broken_b' if s<0 else 'col_whole',s*18.6,-65.6,-20,1.)
    T('banner_stand',s*13.2,-61.0,-s*34,1.25); mason('block',(8.05 if s>0 else -25.6),(26.4 if s>0 else -8.05),3.,6.02,-73.1,-71.9,.3,seed=60+s)
    A('st_gargoyle_b' if s<0 else 'st_gargoyle',s*8.9,6.02,-72.5,-s*10,1.); mason('block',s*8.4-.45,s*8.4+.45,3,6.9,-73.9,-69.4,.3,seed=62+s) if False else slopewall('block',s*8.35-.38,s*8.35+.38,-69.6,-74.0,3.,4.75,6.9,seed=62+s)
for x in(-4,4): A('stair_8',x,4,-72,0); A('stair_8',x,6,-87.8,0)
for i,z in enumerate(np.arange(-51.2,-69.4,-2.9)): mason('slab',-2.75+.12*math.sin(i*2.1),2.75+.1*math.sin(i*3.3),3.3,4.055+.012*(i%3),z-1.42,z+1.42,0,seed=200+i,amp=.012,step=1.)
for q in(-1,1):
    for z in(-57.2,-62.8): brazier(q*4.5,4.0,z,0,1.15); T('sword_stuck_a' if z<-60 else 'sword_stuck_b',q*3.9,z+2.6,z*9,1.1)
    for z in(-52.6,-55.0,-60.0,-65.6): candles(q*3.25,h1(q*3.25,z),z,z*70,1.1,1 if (z in(-52.6,-65.6)) else 0)
T('col_drums',-14.6,-55.2,70,1.,-.1); T('col_capital',13.8,-55.8,30,1.,-.12); T('sword_field',-5.6,-64.6,20,1.15); T('sword_field',11.8,-64.8,130,1.); T('sword_field',-17.0,-48.6,60,1.); T('rubble_a',-20.6,-52.8,30,1.,-.2); T('rubble_b',21.4,-70.6,0,1.1,-.1); T('rubble_a',22.4,-54.0,100,.85,-.2)
for x,z,a,n in((-3.6,-54.2,30,'sword_stuck_a'),(4.4,-57.0,-40,'sword_stuck_b'),(-7.8,-58.8,80,'sword_stuck_b'),(6.6,-66.2,10,'sword_stuck_a'),(2.4,-67.8,200,'sword_stuck_b'),(-9.4,-66.6,120,'sword_stuck_a'),(9.0,-59.6,60,'sword_stuck_a'),(15.2,-49.4,0,'sword_stuck_b')): T(n,x,z,a,1.1)
for x,z,a in((5.6,-52.0,50),(-6.6,-61.6,200),(8.6,-62.6,300),(-11.8,-68.8,20),(3.2,-60.4,110)): T('corpse_lie',x,z,a,1.,.03)
for x,z in((-6.9,-55.0),(7.2,-54.8),(12.4,-51.4)): T('corpse_sit',x,z,180+R.normal(0,14))
# west flank and east edge of the forecourt
for z,n,a in((-46.2,'ward_wall',90),(-50.2,'ward_win',90),(-54.2,'ward_ruin_a',90),(-61.6,'ward_ruin_b',90),(-65.8,'ward_win',90),(-69.8,'ward_ruin_c',90)): A(n,-24.6,3.9,z,a)
for z in(-50.6,-54.6,-58.6,-62.6,-66.6,-70.0): A('balustrade' if z!=-58.6 else 'balustrade_b',26.0,3.95,z,90)
T('tree_hanged',-28.6,-57.4,70,1.15,-.2); T('tree_gnarl_a',21.6,-60.2,200,1.,-.1); T('tree_gnarl_c',-21.8,-68.4,60,1.1,-.1); T('tree_gnarl_b',22.8,-49.6,20,.95,-.1)
D['props']['flame2']=[FLAME2[0],h1(*FLAME2),FLAME2[1],10]; mark('flame2',FLAME2[0]+2.3,h1(*FLAME2),FLAME2[1]+1.2,240); mark('steps',0,4.02,-50.4,180)
fx2,fz2=FLAME2
for x,z,a in((8.2,-78.4,200),(10.4,-79.4,190),(9.2,-81.6,184),(12.4,-81.8,176),(11.2,-84.0,180)): T('corpse_sit',x,z,a)
for x,z in((8.6,-79.6),(10.9,-80.6),(9.6,-83.0),(12.6,-83.2),(12.7,-85.3)): candles(x,h1(x,z),z,50*x,1.,1 if x in(8.6,12.6) else 0)
T('st_mourner',14.8,-86.6,-28,1.25); T('pedestal',14.8,-86.6,-28,1.,-.95); T('st_mourner',-15.4,-86.2,28,1.25); T('pedestal',-15.4,-86.2,28,1.,-.95); T('banner_stand',-7.8,-83.4,14,1.2); T('banner_stand',7.4,-77.0,-14,1.2) if False else None; T('sarcophagus',19.6,-80.6,-70,1.); T('sarcophagus',-19.8,-79.2,80,1.); T('jar',-14.6,-82.2,0); T('sword_stuck_a',fx2-3.0,fz2-1.6,50); T('log_a',fx2-1.8,fz2+3.6,20,.6,-.02); T('col_drums',20.4,-88.4,15,.9,-.1); T('rubble_a',-21.6,-87.6,0,1.,-.2)
for s in(-1,1): torch(s*7.2,10.2,-89.55,0) if False else None
spawn('vigil',0,-61.8,0,4.0)
msg(-4.8,-81.6,"Beyond the mist he kneels. He has forgotten how to die.\nBe quick to teach him.",0)
# ---------------------------------------------------------------- west front (door level +8)
ZF=-96.; A('front_center',0,8,ZF); A('front_tower_l',-16.2,8,ZF-6.5); A('front_tower_r',16.2,8,ZF-6.5); A('portal_main',0,8,ZF+2.6)
for s in(-1,1): A('stair_cheek',s*8.55,6,ZF+8.4); mason('block',(8.0 if s>0 else -25.4),(25.4 if s>0 else -8.0),4.8,8.02,-94.9,-93.3,.32,seed=70+s); mason('wall',(24.3 if s>0 else -25.4),(25.4 if s>0 else -24.3),4.,8.02,-112.,-94.,0,seed=72+s); brazier(s*10.9,6.0,-85.3,1,1.0); torch(s*3.9,11.2,-89.95,0) if False else None
mason('slab',-8.1,8.1,7.6,8.0,-111.2,-89.75,0,seed=74,amp=.012,step=1.1)
# narthex: dark, low light, the last congregation
A('portal_main',0,8,-107.4,180); A('vault_bay',0,7.4,-101.4,0,(2.02,1.62,1.36))
for s in(-1,1): stand(s*3.9,8.0,-95.6,0); stand(s*5.6,8.0,-98.4,0); stand(s*6.2,8.0,-104.2,0); A('banner_long',s*7.75,17.2,-101.4,-90*s,1.35); A('col_respond',s*7.9,8,-97.8,-90*s,.95); A('col_respond',s*7.9,8,-105.0,-90*s,.95)
for x,z,a in((-3.6,-99.6,180),(3.4,-100.4,176),(-4.4,-102.2,186),(4.6,-102.8,180),(-3.4,-104.6,174),(3.7,-105.0,182)): A('corpse_sit',x,8.0,z,a)
for x,z in((-3.4,-100.6),(3.2,-101.4),(-4.6,-103.4),(4.8,-103.9)): candles(x,8.0,z,30*z,1.,0)
D['props']['fog']=[0,8.0,-109.0,180]; mark('fog',0,8.02,-105.2,180)
# ================================================================ 6  THE NAVE OF ILVARETH   water at y +8, centre (0,-132)
ax_,ay_,az_=ARENA; D['props']['arena']=[ax_,ay_,az_,21.0]; mark('arena',0,8.02,az_,180); mark('altar',0,8.02,-148.4,180); mark('arena_in',0,8.02,-112.6,180)
W=['cath_wall','cath_win','cath_win_b','cath_ruin_a','cath_win','cath_ruin_a']; E=['cath_win','cath_win_b','cath_wall','cath_win','cath_ruin_a','cath_win_b']
for k,z in enumerate((-115,-123,-131,-139,-147,-155)):
    A(W[k],-23.4,8,z,90); A(E[k],23.4,8,z,-90)
    for s in(-1,1): A('buttress_fly',s*24.5,8,z-4,90*s); 
    mason('wall',-25.2,-22.4,3.,8.02,z-4.,z+4.,0,seed=80+k,col=0); mason('wall',22.4,25.2,3.,8.02,z-4.,z+4.,0,seed=86+k,col=0)
for x,n,a in((-19.4,'cath_win_b',0),(-11.4,'cath_ruin_b',180),(11.4,'cath_ruin_b',0),(19.4,'cath_win',0)): A(n,x,8,-159.6,a)
mason('wall',-7.6,7.6,3.,11.0,-160.4,-158.8,0,seed=92); mason('wall',-23.5,23.5,3.,8.02,-161.,-158.4,0,seed=93,col=0,step=1.)
# chancel: three steps, altar, the great angel
mason('slab',-9,9,7.5,8.36,-158.8,-152.2,0,seed=94,amp=.012,step=1.); mason('slab',-7.6,7.6,8.3,8.72,-158.8,-153.0,0,seed=95,amp=.012,step=1.); mason('slab',-6.2,6.2,8.7,9.08,-158.8,-153.8,0,seed=96,amp=.012,step=1.)
A('altar',0,9.08,-155.2,0,1.25); A('pedestal',0,9.0,-157.4,0,(2.2,1.5,1.5)); A('st_angel',0,10.8,-157.4,0,2.15)
for s in(-1,1): stand(s*2.6,9.08,-154.8,0,1.15); stand(s*4.4,9.08,-155.6,40,1.15); A('st_reaper',s*7.6,8.7,-156.6,-s*20,1.25); brazier(s*11.2,8.0,-154.4,1,1.15); candles(s*.8,10.38,-155.2,0,.9,1 if s>0 else 0); candles(s*3.4,8.72,-153.4,60,1.1,0)
# broken colonnade on the rim, nothing inside r 20.6
col=[(-19.4,-118.4,'col_whole',0),(19.4,-118.4,'col_broken_a',30),(-21.0,-126.6,'col_broken_b',20),(21.0,-126.4,'col_whole',0),(-21.1,-135.2,'col_broken_a',70),(21.1,-135.0,'col_broken_b',200),(-20.0,-143.4,'col_whole',0),(20.0,-143.6,'col_broken_a',120),(-16.0,-149.8,'col_broken_a',10),(16.0,-150.0,'col_whole',0),(-14.6,-113.6,'col_broken_b',0),(14.8,-113.4,'col_whole',45)]
for x,z,n,a in col: A(n,x,7.95,z,a)
for x,z,n,a,s in((-18.0,-113.2,'rubble_a',30,1.),(20.8,-130.6,'rubble_b',-90,1.),(-21.4,-131.0,'rubble_b',90,1.),(20.4,-139.4,'col_drums',80,.9),(-19.4,-147.6,'rubble_a',120,1.),(18.6,-147.6,'rubble_a',60,.9),(-20.8,-139.6,'col_capital',20,.95),(20.9,-122.2,'rubble_a',90,.8),(-21.2,-122.6,'rubble_b',90,.9),(11.4,-112.2,'rubble_b',0,.9),(-10.8,-112.4,'rubble_b',0,.8)): A(n,x,7.9,z,a,s)
for x,z,a in((-22.05,-119,90),(22.05,-135,-90),(-22.05,-143,90),(22.05,-127,-90)): A('banner_long',x,20.4,z,a,1.45)
for x,z,a,n in((-17.6,-122.0,20,'a'),(18.2,-121.4,60,'b'),(-18.6,-140.0,110,'b'),(17.4,-141.8,0,'a'),(-12.4,-149.6,60,'a'),(12.6,-149.2,200,'b')): A('sword_stuck_'+n,x,8.0,z,a,1.15)
for x,z,a in((-17.9,-137.2,60),(18.4,-126.2,-50),(-15.8,-116.4,140),(12.4,-151.2,200)): A('corpse_sit' if a!=140 else 'corpse_lie',x,8.0,z,a)
# far silhouettes
A('sky_castle',-230,-70,-430,24,1.25,vr=0,sh=False); A('sky_spires',250,-64,-400,-34,1.1,vr=0,sh=False); A('sky_castle',-330,-60,-60,70,1.,vr=0,sh=False); A('sky_spires',300,-80,40,-80,1.2,vr=0,sh=False); A('sky_castle',150,-120,-620,200,1.3,vr=0,sh=False)
# ================================================================ invisible walls (block bodies, not the camera)
wall([(24.0,166),(23.4,150),(23.8,138),(22.8,128),(23.4,118),(23.8,104),(23.8,99.6)],-2,30); wall([(24,166),(8,170),(-8,170),(-20,162),(-20.5,150),(-20.5,120),(-18.5,104),(-15,98),(-15,83)],-2,30)
wall([(-15,83),(-11.5,82),(-4.4,82)],-2,9); wall([(4.4,82),(12.2,82.2),(12.2,86)],-2,9)
for s in(-1,1): wall([(s*3.05,82.5),(s*3.05,18.6)],-3,6)
wall([(25.75,90.2),(25.75,26)],0,9); wall([(22.0,90),(22.0,26)],0,9); wall([(18.1,26.1),(22.0,26.1)],2,10); wall([(25.75,26.1),(30.5,26.1),(30.5,9.9),(25.8,9.9),(25.8,-49)],0,10); wall([(17.7,-11.4),(17.7,12)],-5,9); wall([(18.2,26),(18.2,19)],2,9); wall([(18.2,15.5),(22.2,15.5),(22.2,9.8),(22.05,-5.9)],2,9); wall([(22.05,-11.2),(22.05,-46)],2,9)
wall([(18.2,15.1),(-4.2,15.1)],3.5,9); wall([(18.2,18.6),(-4.2,18.6)],3.5,9); wall([(-4.2,15.1),(-4.2,18.6)],3.5,9)
wall([(26.3,-46),(26.3,-93)],2,14); wall([(-24.4,-41),(-24.4,-93.6)],2,14); wall([(-22,-29.5),(-22,-42)],-5,9); wall([(-22.4,-29.7),(-4.6,-29.7)],-1,6); wall([(4.6,-29.7),(22,-29.7)],-1,6); wall([(-24.4,-41.6),(-4.6,-41.6)],-1,8); wall([(4.6,-41.6),(22.,-41.6)],-1,8)
wall([(-25,-72.5),(-8.4,-72.5)],3,10); wall([(8.4,-72.5),(26.3,-72.5)],3,10)
D['walls'].append(dict(ring=[ax_,az_,21.4],y=[6,20],l=4,gap=0))
wall([(-8,-111.4),(-6.5,-111.4)],7,14); wall([(6.5,-111.4),(8,-111.4)],7,14)
D['areas']=[dict(id='hill',z=[104,170],x=[-40,40],y=[-5,40]),dict(id='flame1',z=[84,104],x=[-40,20],y=[-5,40]),dict(id='bridge',z=[20,82],x=[-8,8],y=[-5,10]),dict(id='rampart',z=[-48,99],x=[18,32],y=[3,14]),dict(id='ward',z=[-42,18],x=[-30,22],y=[-8,8]),dict(id='steps',z=[-95,-44],x=[-30,30],y=[1.5,20]),dict(id='nave',z=[-109.4,-95],x=[-9,9],y=[6,20]),dict(id='arena',z=[-162,-109.4],x=[-26,26],y=[6,30])]
# ================================================================ scatter
KEEP=[(p['t'][9],p['t'][11]) for p in D['pieces'] if p['n'] not in('bridge_span','bridge_pier','cliff_d')]; KT=cKDTree(np.array(KEEP))
def splat(x,z,y):
    """r ash, g cobble, b mud, a flagstones"""
    n=fbm(x*.21,z*.21,51); n2=fbm(x*.7,z*.7,52,3); m=fbm(x*.12+7,z*.12,53); e=.75; gx=(H(x+e,z)-H(x-e,z))/(2*e); gz=(H(x,z+e)-H(x,z-e))/(2*e); sl=np.hypot(gx,gz)
    d=np.abs(x-px(z)); on=(z>80); cob=np.where(on,(1-S(.7,2.0,d+.9*n2+.4*n))*np.clip(.72+.9*n,0,1),0); w=1-S(3.0,7.,np.hypot(x-FLAME1[0]-.6,z-FLAME1[1])+1.6*n2); cob=np.maximum(cob,w*.75*on*(n2>-.45)); cob=np.maximum(cob,on*(1-S(3.2,5.5,np.abs(x)+1.2*n2))*(1-S(90,95,z))*.8); yard=(1-S(-.5,1.5,rdist(x,z,10,28,89,99)))*on; cob=np.maximum(cob,yard*np.clip(.6+.8*n,0,1))
    cob=cob*(1-S(156.5,160.5,z+1.2*n2)) # the way begins at his grave, it does not climb the slope behind it
    ash=np.where(on,.30+.55*np.maximum(0,n*1.6+.1),0); mud=np.where(on,np.clip((-m-.18)*2.6,0,1)*S(1.2,3,d),0)
    ward=(~on)&(z>-29.6); fl=np.where(ward,np.clip(.95+1.4*n+.5*n2,0,1),0); hi=(~on)&(z<=-29.6); fl=np.where(hi,np.clip(.85+1.5*n+.6*n2,0,1)*(z>-93),fl); ash=np.where(ward,.18+.7*np.maximum(0,m*1.5+.05),ash); ash=np.where(hi,.26+.75*np.maximum(0,m*1.6+.1),ash); mud=np.where(ward,np.clip((-m-.10)*3.2,0,1),mud); mud=np.where(hi,np.clip((-m-.3)*2.,0,.6),mud)
    t=1-S(1.6,4.6,np.hypot(x-TREE[0],z-TREE[1])+.8*n2); fl=fl*(1-t); 
    for a in DRIFT: q=np.exp(-(seg(x,z,a[:4])/(a[5]*1.5))**2)*(.85+.5*n2); ash=np.maximum(ash,q*1.15); mud=mud*(1-np.clip(q*1.5,0,1)); fl=fl*(1-np.clip(q,0,1)*.7)
    ash=ash*(1-cob*.75)*(1-.6*fl)+.10; ash=np.where(y<-9,.25+.3*n,ash); fl=np.where(y<-6,0,fl); mud=np.where(sl>.35,mud*.2,mud); cob=np.where(sl>.9,0,cob); ash=ash*(1-S(.7,1.4,sl))
    c=np.clip(np.stack([ash*(1-mud*.8),cob,mud*(1-cob)*(1-.55*fl),fl*(1-mud*.6)],-1),0,1); return c/np.maximum(1,c.sum(-1,keepdims=True))
def scatter(mesh,n,reg,scale,dens,sink=.02,al=.7,keep=.35,cell=18.,far=45,sh=0,tilt=0.):
    """dens(x,z) 0..1"""
    x=R.uniform(reg[0],reg[1],n); z=R.uniform(reg[2],reg[3],n); k=R.random(n)<dens(x,z); x,z=x[k],z[k]
    if len(x)==0: return
    k=KT.query(np.stack([x,z],-1))[0]>keep; x,z=x[k],z[k]; y=H(x,z); e=.5; gx=(H(x+e,z)-H(x-e,z)); gz=(H(x,z+e)-H(x,z-e)); k=(np.hypot(gx,gz)<.75)&(y>-7); x,z,y,gx,gz=(q[k] for q in(x,z,y,gx,gz)); N=np.stack([-gx*al,np.ones_like(gx),-gz*al],-1)+R.normal(0,tilt,(len(x),3)) if tilt else np.stack([-gx*al,np.ones_like(gx),-gz*al],-1); N/=np.linalg.norm(N,axis=1,keepdims=True)
    a=R.uniform(0,2*np.pi,len(x)); s=R.uniform(scale[0],scale[1],len(x)); f=np.stack([np.sin(a),np.zeros_like(a),np.cos(a)],-1); r=np.cross(N,f); r/=np.linalg.norm(r,axis=1,keepdims=True); f=np.cross(r,N); y=y-sink*s
    M=np.stack([r[:,0]*s,N[:,0]*s,f[:,0]*s,x, r[:,1]*s,N[:,1]*s,f[:,1]*s,y, r[:,2]*s,N[:,2]*s,f[:,2]*s,z],-1); cx=np.floor(x/cell).astype(int); cz=np.floor(z/cell).astype(int)
    for q in set(zip(cx,cz)): k=(cx==q[0])&(cz==q[1]); D['mm'].append(dict(mesh=mesh,k=int(k.sum()),b=B.put(M[k]),far=far,sh=sh))
def g_dens(lo,seed,f=.22): return lambda x,z:np.clip((fbm(x*f,z*f,seed)-lo)*3.2,0,1)
gd=lambda x,z: g_dens(-.05,61)(x,z)*S(1.3,2.6,np.abs(x-px(z)))*(np.hypot(x-FLAME1[0],z-FLAME1[1])>3.2)
for m,n,s in(('grass_a',5200,(.8,1.5)),('grass_b',4200,(.8,1.45)),('grass_c',3600,(.9,1.5)),('grass_d',1500,(.8,1.35))): scatter(m,n,(-23,24,84,166),s,gd if m!='grass_d' else (lambda x,z: gd(x,z)*(fbm(x*.12+7,z*.12,53)<-.05)),keep=.3,al=.35)
wd=lambda x,z: g_dens(.16,62,.3)(x,z)
for m,n,s in(('grass_a',2200,(.7,1.25)),('grass_c',2400,(.8,1.3)),('grass_b',1500,(.7,1.2))): scatter(m,n,(-21,17.2,-28.6,14),s,wd,keep=.4,al=.3); scatter(m,n//2,(-24,26,-92,-42.5),s,wd,keep=.4,al=.3); scatter(m,n//4,(-21,21,-40.6,-30.6),s,g_dens(-.1,63,.3),keep=.4,al=.3); scatter(m,n,(-46,-23,-90,14),s,g_dens(-.1,64),keep=.4,al=.3)
st=lambda x,z:np.clip(.25+fbm(x*.3,z*.3,65)*1.4,0,1)
for m,n in(('stone_a',900),('stone_b',900),('stone_c',700),('stone_d',1300)):
    for reg,k in(((-23,24,84,166),1.),((-21,17,-28.8,14),.7),((-24,26,-92,-42.5),.8),((-21,21,-40.8,-30.4),.25)): scatter(m,int(n*k),reg,(.22,.70),st,sink=.03,al=1.,tilt=.25,far=40,keep=.5)
# ================================================================ 7  LATE ADDITIONS   after the scatter, so that every blade of grass stays where it was
# the long walk on the rampart: a fire every twenty steps, the watch that never left its post
for z,x in((82.5,22.62),(64.0,25.08),(46.0,22.62),(-7.0,25.08),(-24.0,22.62),(-40.0,25.08)): brazier(x,4.0,z,0,.82)
for z,x,a in((73.4,22.9,168),(71.9,22.95,188),(54.6,25.0,190),(37.6,22.9,176),(-15.6,22.95,186),(-33.0,25.0,172)): A('corpse_sit',x,4.02,z,a,1.02)
for z,x in((72.7,23.1),(55.5,24.95),(38.6,22.95),(-32.0,24.95)): candles(x,4.02,z,z*31,.9,1 if z>50 else 0)
for z,x,a in((59.0,22.75,14),(-30.0,22.75,-12)): A('banner_stand',x,4.0,z,a,1.05)
for z,x,a,n in((78.0,25.05,30,'a'),(50.4,25.05,200,'b'),(41.6,25.1,80,'a'),(-12.0,25.0,140,'b'),(-19.6,25.05,20,'a')): A('sword_stuck_'+n,x,3.98,z,a,1.05)
A('corpse_lie',24.9,4.03,34.4,12); A('corpse_lie',22.95,4.03,-20.2,176); A('jar',22.85,4.0,68.6,0); A('jar',23.0,4.0,68.0,50,.75); A('rubble_c',24.9,4.0,69.2,40,.6); A('raven',25.42,4.93,61.4,250,1.15); A('raven',25.42,4.93,60.6,280,1.05); A('raven',25.42,4.93,-26.5,240,1.1)
# the terrace of the second Oathflame: ruins of the close and the canons' graves shut the horizon, a great dead tree stands over the flame
for z,n in((-76.2,'ward_ruin_a'),(-80.2,'ward_win'),(-84.2,'ward_ruin_c'),(-88.4,'ward_wall'),(-92.0,'ward_ruin_b')): A(n,-24.9,5.8,z,90,(1.,1.12,1.))
for z,n in((-75.4,'ward_ruin_b'),(-79.6,'ward_ruin_c'),(-83.6,'ward_win'),(-87.6,'ward_ruin_a'),(-91.4,'ward_wall')): A(n,26.1,5.8,z,-90,(1.,1.12,1.))
T('tree_hanged',-20.6,-88.4,150,1.25,-.2); T('tree_gnarl_a',21.4,-88.2,30,1.15,-.1); T('tree_gnarl_c',-21.8,-75.2,250,1.05,-.1); T('tree_gnarl_b',23.0,-76.0,100,1.,-.1)
for x,z,a,s,n in((-18.0,-76.4,24,1.2,'cross_b'),(-20.6,-81.8,60,1.15,'tomb_b'),(-17.6,-84.6,40,1.1,'tomb_c'),(-15.8,-78.2,-10,1.,'tomb_e'),(-18.6,-90.6,16,1.3,'cross_a'),(-14.4,-88.6,-8,1.1,'tomb_d'),(-22.2,-85.2,80,1.2,'cross_a'),(16.6,-77.4,-30,1.25,'cross_b'),(17.8,-83.8,-50,1.15,'tomb_c'),(21.2,-84.4,-70,1.2,'tomb_b'),(15.6,-91.0,8,1.1,'tomb_e'),(19.0,-91.2,-14,1.3,'cross_a'),(22.6,-80.4,-80,1.1,'cross_b')): T(n,x,z,a,s,-.05)
for x,z,a in((-16.6,-81.6,30),(18.0,-88.0,-30)): T('sword_field',x,z,a,1.)
for x,z in((-17.2,-77.3),(-19.9,-82.6),(-17.0,-85.4),(16.0,-78.4),(17.0,-84.6),(18.4,-90.4)): candles(x,h1(x,z),z,z*50,1.05,1 if x in(-17.0,-19.9,17.0,16.0) else 0)
T('raven',-18.0,-76.4,200,1.2,2.8)
