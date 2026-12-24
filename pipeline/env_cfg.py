"""Third-party (CC0) props of the world kit: source, metric size, budget, grading. Used by env_ptex.py (textures) and env_conv.py (meshes)."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from env_paths import S; M=S+'/dl/mint/'; E=S+'/dl/mint_env/'; H=S+'/dl/ph/mod/'
def ph(n): return f'{H}{n}/{n}.gltf'
ST=(.33,.10,1.0,(1,.99,.965))      # statue stone: mean, saturation, contrast, tint
RK=(.27,.16,1.0,(.985,.99,1.))
WD=(.20,.45,1.1,(1,.97,.93)); IR=(.13,.35,1.0,(1,.98,.96)); BN=(.46,.45,1.0,(1,.98,.93)); BK=(.15,.30,1.1,(1,.98,.97))
# name: src, size(m), axis of size (x y z, blender space), tris, texture px, grade; optional: cut (fraction of height removed at the base), rot (deg xyz), sink, parts, metal, rough, split
P=dict(
 st_queen  =dict(src=ph('gothic_statue'),size=3.6,ax='z',tris=15000,px=2048,g=(.27,.18,1.15,(1,.985,.95)),metal=0,rough=.12),
 st_angel  =dict(src=E+'angel-with-white-wings.glb',size=3.7,ax='z',tris=14000,px=2048,g=(.33,.06,.75,(1,.99,.965)),cut=.052,weather=1),
 st_mourner=dict(src=E+'greek-goddess-marble-statue.glb',size=2.7,ax='z',tris=9000,px=1024,g=ST,cut=.128,weather=1),
 st_gargoyle=dict(src=M+'stone-gargoyle-statue.glb',size=1.75,ax='z',tris=11000,px=2048,g=(.31,.08,1.05,(1,.99,.965)),cut=.085,weather=1),
 st_gargoyle_b=dict(src=M+'stone-gargoyle-creature.glb',size=1.9,ax='z',tris=9000,px=1024,g=ST,weather=1),
 st_cherub =dict(src=M+'stone-garden-angel-statue.glb',size=1.0,ax='z',tris=5000,px=1024,g=ST,cut=.19,weather=1),
 st_reaper =dict(src=M+'grim-reaper-character.glb',size=3.2,ax='z',tris=11000,px=1024,g=(.29,.05,.7,(1,.99,.965)),weather=1),
 tomb_a    =dict(src=M+'stone-tombstone.glb',size=1.15,ax='z',tris=2500,px=1024,g=(.32,.10,1.1,(1,.99,.965)),cut=.115,weather=1),
 cross_a   =dict(src=M+'stone-cross-gravestone.glb',size=1.95,ax='z',tris=3500,px=1024,g=(.32,.10,1.1,(1,.99,.965)),weather=1),
 tree_dead_a=dict(src=M+'dead-leafless-tree.glb',size=7.5,ax='z',tris=14000,px=1024,g=BK,cut=.03,shape=1.35),
 log_a     =dict(src=ph('dead_tree_trunk_02'),size=5.2,ax='x',tris=6000,px=1024,g=(.21,.30,1.,(1,.98,.96)),sink=.12),
 stump_a   =dict(src=ph('tree_stump_01'),size=1.7,ax='x',tris=3500,px=1024,g=BK,sink=.03),
 roots_a   =dict(src=ph('root_cluster_01'),size=4.2,ax='x',tris=9000,px=1024,g=(.17,.22,1.1,(1,.98,.96)),sink=.06),
 roots_b   =dict(src=ph('pine_roots'),size=2.6,ax='x',tris=5000,px=1024,g=(.18,.20,1.1,(1,.98,.96)),part='pine_roots_a',img='pine_roots_a',sink=.02),
 branches  =dict(src=ph('dry_branches_medium_01'),size=1.6,ax='x',tris=2000,px=1024,g=(.20,.25,1.,(1,.98,.96)),sink=.01),
 rock_a    =dict(src=ph('boulder_01'),size=2.6,ax='x',tris=3500,px=1024,g=RK,sink=.18),
 rock_b    =dict(src=ph('namaqualand_boulder_02'),size=3.4,ax='x',tris=4500,px=1024,g=RK,sink=.17),
 rock_c    =dict(src=ph('namaqualand_boulder_05'),size=2.0,ax='x',tris=2200,px=1024,g=RK,sink=.10),
 rock_d    =dict(src=ph('namaqualand_boulder_03'),size=2.4,ax='x',tris=2600,px=1024,g=RK,sink=.12),
 rock_set  =dict(src=ph('rock_moss_set_01'),size=0,tris=900,px=1024,g=(.26,.16,1.,(.985,.99,1.)),split=1),
 cliff_a   =dict(src=ph('namaqualand_cliff_02'),size=22.,ax='x',tris=9000,px=2048,g=RK,sink=.04),
 cliff_b   =dict(src=ph('rock_face_01'),size=10.,ax='x',tris=6000,px=2048,g=(.26,.12,1.,(.985,.99,1.)),sink=.03),
 cliff_c   =dict(src=ph('rock_face_02'),size=8.,ax='x',tris=6000,px=2048,g=(.26,.12,1.,(.985,.99,1.)),sink=.03),
 cliff_d   =dict(src=ph('mountainside'),size=20.,ax='z',tris=9000,px=2048,g=(.25,.14,1.05,(.985,.99,1.)),sink=.02),
 door_castle=dict(src=E+'castle-door.glb',size=0,tris=9000,px=2048,g=(.20,.40,1.05,(1,.97,.93)),leaves=1,scale=1.45),
 gate_iron =dict(src=E+'cast-iron-double-gate.glb',size=0,tris=9000,px=2048,g=(.12,.55,1.,(1,.97,.94)),leaves=1,scale=1.0,metal=.9),
 chandelier=dict(src=M+'medieval-iron-chandelier.glb',size=2.6,ax='x',tris=9000,px=1024,g=(.16,.20,.8,(1,.98,.95)),hang=1),
 candelabra=dict(src=M+'gothic-candelabra.glb',size=1.55,ax='z',tris=8000,px=1024,g=(.20,.35,.8,(1,.97,.92))),
 candle_a  =dict(src=E+'medieval-candle-holder.glb',size=.30,ax='z',tris=1800,px=1024,g=(.24,.40,.9,(1,.97,.92))),
 lantern   =dict(src=E+'iron-lantern.glb',size=.42,ax='z',tris=2500,px=1024,g=(.14,.35,.8,(1,.98,.95))),
 corpse_sit=dict(src=E+'human-skeleton-sitting-pose.glb',size=.98,ax='z',tris=9000,px=1024,g=(.34,.50,1.1,(1,.96,.88)),bone=1),
 corpse_lie=dict(src=E+'male-human-skeleton.glb',size=1.72,ax='y',tris=9000,px=1024,g=(.34,.50,1.1,(1,.96,.88)),rot=(-90,0,0),bone=1),
 skull     =dict(src=E+'anatomical-human-skull.glb',size=.23,ax='z',largest=1,tris=1500,px=512,g=(.40,.50,1.1,(1,.96,.88)),bone=1),
 raven     =dict(src=E+'common-raven.glb',size=.34,ax='z',tris=2500,px=512,g=(.07,.4,.9,(1,1,1.05))),
 cart      =dict(src=E+'medieval-wooden-cart.glb',size=3.3,ax='y',tris=7000,px=1024,g=WD),
 well      =dict(src=E+'medieval-stone-well.glb',size=3.4,ax='z',tris=8000,px=1024,g=(.26,.30,1.1,(1,.98,.95)),cut=.035),
 pillory   =dict(src=E+'medieval-pillory-stocks.glb',size=1.9,ax='z',tris=4000,px=1024,g=WD),
 jar       =dict(src=E+'antique-stoneware-jar.glb',size=.75,ax='z',tris=1500,px=512,g=(.22,.35,1.,(1,.97,.93))),
 gravel    =dict(src=E+'gravel-pile.glb',size=3.0,ax='x',tris=5000,px=1024,g=(.25,.10,1.1,(1,.99,.97)),sink=.03),
 sky_cath  =dict(src=E+'cologne-cathedral.glb',size=120.,ax='z',tris=12000,px=1024,g=(.16,.12,.9,(.97,.99,1.03)),cut=.022),
 sky_castle=dict(src=M+'dark-fantasy-castle.glb',size=150.,ax='z',tris=10000,px=1024,g=(.11,.15,1.,(.97,.99,1.03))),
 sky_spires=dict(src=M+'gothic-stone-cathedral.glb',size=95.,ax='z',tris=11000,px=1024,g=(.17,.08,.9,(.97,.99,1.03))),
)
