"""LONGSWORD + SHIELD library -> game/anim/ls.glb + ls.json
  python pipeline/anim_ls.py solve [names|globs...]      build clips (cached in SCRATCH/out/anim-ls/cache), prints reports
  python pipeline/anim_ls.py sheet out.jpg name [...] [-v q,side] [-n 12] [-s 230] [-t t0,t1,...] [-z half] [-c char.glb]
  python pipeline/anim_ls.py build                       solve what is stale, then glb + json (-f: all)
Body mechanics come from professional clips (Quaternius Universal Animation Library 1 + 2, CC0) retimed and layered by anim_ls_kit; +Z forward, +X own left."""
import fnmatch
from anim_ls_kit import *
CACHE = OUT+'/cache'; os.makedirs(CACHE, exist_ok=True)
S = stance(); SB = ball_of(S); CLIPS = {}; META = {}
def clip(name, **meta):
    def deco(fn): CLIPS[name] = fn; META[name] = meta; return fn
    return deco
def foot(t, z=0., x=0.): return (SB[t][0]+x, SB[t][1]+z)
def pl(*k): return [(a, b, p[0], p[1]) for a, b, p in k]
_SK = []
def S_KEY():
    """the sword exactly as the stance idle holds it"""
    if not _SK: b = Buf('s', .05); b.blend(S, 1.); _SK.append(b.cap(0.))
    return dict(_SK[0])
def KEY(P, **kw):
    """the sword as any Pose holds it (start of a chained clip)"""
    b = Buf('k', .05); b.blend(P, 1.); return b.cap(0., **kw)
def soften(b, dy=.3, kz=1., za=0.):
    """less extreme squat / shorter travel than the pro source"""
    b.pel[:, 1] += dy*(S.p[1]-b.pel[:, 1]); b.pel[:, 2] = za+(b.pel[:, 2]-za)*kz; return b

# ---------- shield arm (directions in chest space, +X own left, n = outward face of the shield) ----------
SH = dict(
 tuck=dict(u=(.42, -.86, .30), f=(-.62, .22, .75), n=(.55, -.05, .83), clav=(8, 4)),          # shield between body and danger, elbow in
 side=dict(u=(.70, -.70, -.10), f=(.10, .10, .99), n=(.99, -.05, -.10), clav=(-4, 6)),          # carried wide as a counterweight
 back=dict(u=(.62, -.62, -.48), f=(.42, .05, .90), n=(.90, .0, -.42), clav=(-14, 4)),           # pulled back while the sword shoulder drives
 high=dict(u=(.60, -.35, .72), f=(-.70, .45, .55), n=(.45, .25, .86), clav=(10, 10)),
 flank=dict(u=(.42, -.80, -.42), f=(.22, -.06, .97), n=(.97, .06, -.22), clav=(-4, 2), sp='actor'),   # low guard over the left thigh while the body lunges
 front=dict(u=(.38, -.62, .68), f=(-.66, .30, .69), n=(.52, .10, .85), clav=(12, 6), sp='actor'))       # presented toward the enemy

SH['low'] = dict(u=(.45, -.80, -.38), f=(.25, -.25, .94), n=(.97, .0, -.26), clav=(-4, 0), sp='actor')      # dropped to the thigh so that the blade can pass over the rim
HL = dict(pos=(.10, 1.52, .36), dir=(.52, .83, -.18), edge=(.62, -.20, -.76), pole=(-.35, -.75, .55))      # l1 finish / l2 start: fist before the left temple, point high to the left
@clip('ls_l1')
def l1():
    """rising diagonal out of the low guard: right foot passes forward, hips drive, blade climbs from low right to high left"""
    b = Buf('ls_l1', 1.18, Src('Sword_Regular_A', 'Sword_Regular_A_Rec'), [(0, 0), (.10, .06), (.21, .128), (.28, .160), (.34, .190), (.40, .219), (.47, .257), (.57, .330), (.71, .47), (.84, .62), (1.02, .80), (1.18, .95)], -.07)
    RZ = .80; END = RZ-SB['r'][1]; soften(b, .30, .82); b.temper((44, 66), (20, 30))
    b.set_root([(0, 0), (.14, .06), (.34, .54), (.50, .66), (.70, .70), (1.02, END), (1.18, END, 1)])
    b.bend([(0, (0, 0, 0)), (.24, (0, -9, 0)), (.42, (0, -4, 0)), (.6, (0, 0, 0))])
    b.arm('l', [(0, S), (.12, SH['tuck']), (.28, SH['tuck']), (.44, SH['back']), (.62, SH['side']), (1.0, S), (1.18, S)], .8)
    b.sword([(.36, b.cap(.36)), (.42, b.cap(.42)), (.497, dict(pos=(-.02, 1.22, .56), dir=(.62, .42, .66), edge=(.42, .55, -.72), pole=(-.45, -.80, .4))), (.58, {**HL, 'pos': (.08, 1.46, .43), 'dir': (.60, .78, .16)}), (.66, HL), (.77, {**HL, 'pos': (.07, 1.48, .37)}), (.92, dict(pos=(-.14, 1.22, .38), dir=(.10, .62, .78), edge=(-.1, -.78, .62), pole=(-.5, -.8, .2))), (1.10, S_KEY())], [(.38, 0), (.45, 1), (.80, 1), (1.04, 1), (1.12, 0)])
    b.blend(S, 1-smooth(b.ts, 0, .15)); b.blend(S, smoother(b.ts, .74, 1.12)); b.arc(1.3, [(0, 0), (.1, 1), (1.0, 1), (1.15, 0)]); b.look([(0, 0), (.15, .8), (.7, .8), (1.1, 0)]).edge_fix(.30, .54).wrist_fix()
    b.plan('l', pl((0, .72, foot('l')), (.94, 2, foot('l', END))), .10); b.plan('r', pl((0, .12, foot('r')), (.33, 2, (-.226, RZ))), .10)
    b.grip().legs(); return b.out(hit=[[.36, .51, 'weapon']], combo=[.50, .86], cancel=.74, steps=[.33, .94], swoosh=[.35])

@clip('ls_l2', after=('ls_l1', .60))
def l2():
    """descending backhand: the point drops behind the left shoulder, the right foot lunges, the blade lashes over the shield rim from high left to low right"""
    A = pose_at(get('ls_l1'), .60); BA = ball_of(A); b = Buf('ls_l2', 1.2, Src('Sword_Regular_B', 'Sword_Regular_B_Rec'), [(0, 0), (.10, .080), (.20, .155), (.27, .196), (.325, .221), (.385, .246), (.45, .275), (.55, .335), (.68, .52), (.80, .80), (.95, 1.03), (1.08, 1.18), (1.2, 1.28)], .75)
    ST = .34; RZ = BA['r'][1]+ST; END = RZ-SB['r'][1]; soften(b, .38, 1.); b.temper((44, 60), (20, 32)); b.travel([(0, 0), (.14, .02), (.36, ST-.02), (.5, ST), (1.2, ST)])
    b.set_root([(0, 0), (.14, .02), (.36, ST-.03), (.62, ST), (1.05, END), (1.2, END, 1)])
    b.arm('l', [(0, A), (.16, SH['tuck']), (.28, SH['low']), (.48, SH['low']), (.70, SH['flank']), (1.0, S), (1.2, S)], [(0, .9), (.45, .95), (.7, .9), (1.2, 1)])
    b.sword([(0, KEY(A)), (.13, dict(pos=(.17, 1.45, .25), dir=(.52, .62, -.58), edge=(.80, -.10, .10), pole=(-.25, -.70, .65))), (.24, dict(pos=(.19, 1.36, .16), dir=(.40, .36, -.84), edge=(.86, .05, .45), pole=(-.20, -.65, .72))), (.29, dict(pos=(.20, 1.35, .19), dir=(.52, .35, -.78), edge=(.82, .02, .55), pole=(-.20, -.65, .72))), (.345, dict(pos=(.15, 1.32, .38), dir=(.95, .28, -.05), edge=(.05, -.12, 1.), pole=(-.25, -.70, .60), tilt=8)), (.38, dict(pos=(-.02, 1.25, .53), dir=(.80, .12, .58), edge=(-.58, -.16, .80), pole=(-.45, -.80, .35), tilt=16)), (.412, dict(pos=(-.21, 1.15, .53), dir=(.36, -.03, .93), edge=(-.92, -.22, .33), pole=(-.60, -.80, .05), tilt=22)), (.45, dict(pos=(-.43, 1.03, .38), dir=(-.24, -.14, .96), edge=(-.93, -.28, -.25), pole=(-.6, -.75, -.25), tilt=24)), (.52, dict(pos=(-.60, .95, .10), dir=(-.72, -.22, .65), edge=(-.64, -.24, -.73), pole=(-.55, -.72, -.4), tilt=20)), (.63, dict(pos=(-.63, .93, -.02), dir=(-.80, -.22, .54), edge=(-.52, -.24, -.82), pole=(-.5, -.7, -.5), tilt=16)), (.76, dict(pos=(-.62, .93, -.02), dir=(-.79, -.25, .55), edge=(-.50, -.30, -.81), pole=(-.5, -.7, -.5), tilt=14)), (1.04, S_KEY()), (1.2, S_KEY())])
    b.blend(A, 1-smooth(b.ts, 0, .10)); b.blend(S, smoother(b.ts, .74, 1.14)); b.arc(1.2, [(0, 0), (.1, 1), (1.0, 1), (1.15, 0)]); b.look([(0, 0), (.14, .8), (.7, .8), (1.1, 0)]).edge_fix(.30, .52).wrist_fix(ramp=.05)
    b.plan('l', [(0, .30, *BA['l']), (.47, .80, BA['l'][0]+.03, BA['l'][1]+ST-.02), (1.0, 2, *foot('l', END))], [.04, .10]); b.plan('r', [(0, .13, *BA['r']), (.30, 2, SB['r'][0], RZ)], .06)
    b.grip().legs().shield_clear(); return b.out(hit=[[.30, .49, 'weapon']], combo=[.52, .86], cancel=.76, steps=[.30, 1.0], swoosh=[.31])

def cut(a, rho):
    """blade direction and leading edge for a cut in a plane slanted by rho (+ = from high right to low left): a = elevation inside that plane (0 = level to the front, 90 = up, 140 = over the shoulder)"""
    r, q = np.radians(a), np.radians(rho); return dict(dir=(-np.sin(r)*np.sin(q), np.sin(r)*np.cos(q), np.cos(r)), edge=(np.cos(r)*np.sin(q), -np.cos(r)*np.cos(q), np.sin(r)))
def bk(a, rho):
    """same plane as cut(), travelled the other way (backhand, left to right): a runs from negative (behind the left side) through 0 (front) to positive"""
    c = cut(a, rho); return dict(dir=c['dir'], edge=tuple(-np.array(c['edge'])))
def el(a, x=0.):
    """blade direction and leading edge for a cut in the vertical plane: a = elevation in degrees (0 = level to the front, 90 = up, 150 = over the back), x = sideways lean"""
    r = np.radians(a); return dict(dir=(x, np.sin(r), np.cos(r)), edge=(0, -np.cos(r), np.sin(r)))
@clip('ls_l3', after=('ls_l2', .60))
def l3():
    """finisher: the point swings back and up over the right shoulder while the left foot passes forward behind the shield; a held apex, then the whole body drops into a vertical cut"""
    A = pose_at(get('ls_l2'), .60); BA = ball_of(A); b = Buf('ls_l3', 1.36, Src('Sword_Regular_C'), [(0, .53), (.28, .55), (.42, .585), (.46, .605), (.50, .63), (.54, .655), (.60, .69), (.72, .78), (.88, 1.0), (1.0, 1.16), (1.16, 1.32), (1.36, 1.5)], 0.)
    LZ = 1.16; END = LZ-SB['l'][1]; b.temper((52, 50), (18, 34)); b.pel[:, 0] = b.pel[:, 0]*.4+(A.p[0]-b.pel[0, 0]*.4)*(1-smooth(b.ts, 0, .24))
    b.pel[:, 1] = keyed(b.ts, [(0, A.p[1]), (.12, .74), (.30, .87), (.40, .86), (.48, .77), (.58, .685), (.74, .675), (1.0, .80), (1.3, S.p[1])])[:, 0]; b.pel[:, 2] = keyed(b.ts, [(0, A.p[2]), (.12, .03), (.32, .47), (.44, .66), (.56, .74), (.76, .75), (1.2, END+S.p[2]), (1.36, END+S.p[2])])[:, 0]
    b.set_root([(0, 0), (.12, .06), (.32, .46), (.46, .66), (.60, .73), (.80, .74), (1.16, END), (1.36, END, 1)])
    b.arm('l', [(0, A), (.16, SH['tuck']), (.34, SH['front']), (.44, SH['front']), (.58, SH['low']), (.84, SH['flank']), (1.14, S), (1.36, S)], [(0, .9), (.5, .9), (.62, .95), (1.36, 1)])
    AX = dict(pos=(-.25, 1.70, .02), **el(152, -.10), pole=(-.80, .10, .35))
    b.sword([(0, KEY(A, tilt=16)), (.10, dict(pos=(-.64, 1.06, .10), dir=(-.62, .22, .75), edge=(-.68, -.58, -.38), pole=(-.6, -.7, -.35), tilt=10)), (.19, dict(pos=(-.55, 1.32, .15), dir=(-.42, .82, .38), edge=(-.50, -.52, .68), pole=(-.75, -.55, -.1))), (.29, dict(pos=(-.36, 1.60, .08), dir=(-.22, .88, -.42), edge=(-.12, .40, .90), pole=(-.85, -.15, .1))), (.385, AX), (.42, {**AX, 'pos': (-.25, 1.71, .05)}), (.46, dict(pos=(-.21, 1.66, .28), **el(112, -.06), pole=(-.75, -.1, .5))), (.49, dict(pos=(-.16, 1.50, .50), **el(74, -.02), pole=(-.65, -.45, .45), tilt=10)), (.52, dict(pos=(-.09, 1.27, .62), **el(32, .03), pole=(-.6, -.75, .2), tilt=18)), (.55, dict(pos=(-.02, 1.03, .60), **el(0, .08), pole=(-.6, -.8, 0), tilt=22)), (.59, dict(pos=(.05, .85, .50), **el(-22, .14), pole=(-.6, -.8, -.1), tilt=20)), (.66, dict(pos=(.08, .78, .43), **el(-31, .18), pole=(-.6, -.8, -.1), tilt=18)), (.80, dict(pos=(.07, .79, .42), **el(-29, .17), pole=(-.6, -.8, -.1), tilt=18)), (.96, dict(pos=(-.17, .87, .36), dir=(.02, -.24, .97), edge=(-.10, -.95, -.24), pole=(-.6, -.75, -.2), tilt=8)), (1.16, S_KEY()), (1.36, S_KEY())])
    b.blend(A, 1-smooth(b.ts, 0, .24), [x for x in SK.names if x not in ARM['r']+['weapon_r']]); b.blend(A, 1-smooth(b.ts, 0, .07), ARM['r']+['weapon_r']); b.blend(S, smoother(b.ts, .86, 1.30)); b.arc(1.1, [(0, 0), (.08, 1), (1.05, 1), (1.25, 0)]); b.look([(0, 0), (.12, .8), (.9, .8), (1.26, 0)]).edge_fix(.44, .62).wrist_fix(ramp=.05)
    b.plan('l', [(0, .07, *BA['l']), (.43, 1.05, .10, LZ), (1.24, 2, *foot('l', END))], [.15, .03]); b.plan('r', [(0, .27, *BA['r']), (.58, .90, -.21, LZ-.84), (1.10, 2, *foot('r', END))], [.09, .07])
    b.grip().legs(); return b.out(hit=[[.43, .58, 'weapon']], combo=[.72, 1.0], cancel=.90, steps=[.43, .58, 1.10], swoosh=[.44])

# ---------- heavy: charge / hold / release ----------
ROOF = dict(pos=(-.335, 1.545, -.075), dir=(-.12, .70, -.70), edge=(.12, .70, .70), pole=(-.80, -.35, -.42))      # hilt beside the right ear, elbow out and back, blade over the shoulder
@clip('ls_h_charge')
def h_charge():
    """steps the right foot back, winds the blade up behind the right shoulder, shield presented to the enemy"""
    b = Buf('ls_h_charge', .45, Src('Sword_Attack_RM'), [(0, .08), (.10, .12), (.22, .20), (.34, .268), (.45, .285)], 0.)
    b.move([(0, (0, 0, 0)), (.16, (-.01, -.04, -.03)), (.36, (-.03, -.09, -.085)), (.45, (-.03, -.10, -.09), 1)])
    b.add('pelvis', [(0, (0, 0, 0)), (.32, (-7, 2, 1)), (.45, (-8, 2, 1), 1)]); b.bend([(0, (0, 0, 0)), (.36, (-3, 4, 3)), (.45, (-4, 5, 3), 1)])
    b.sword([(0, dict(pos=(-.40, .92, .05), dir=(-.18, -.35, .92), edge=(-.05, -.93, -.36))), (.17, dict(pos=(-.42, 1.19, .13), dir=(-.32, .87, .37), edge=(-.1, -.36, .93), pole=(-.7, -.7, -.2))), (.38, ROOF, 1), (.45, ROOF, 1)], [(0, 0), (.10, .5), (.20, 1), (.45, 1)])
    b.arm('l', [(0, S), (.13, dict(u=(.62, -.70, .36), f=(-.05, .30, .95), n=(.95, .05, .10), clav=(6, 8), sp='actor')), (.32, SH['front']), (.45, SH['front'])], .95); b.blend(S, 1-smoother(b.ts, 0, .20)); b.look([(0, 0), (.2, .95), (.45, .95)]).wrist_fix()
    b.plan('l', pl((0, 9, foot('l')))); b.plan('r', [(0, .10, *foot('r')), (.30, 9, *foot('r', -.17, -.02))], .05)
    b.grip().legs().shield_clear(); return b.out(steps=[.30], hold=True)

@clip('ls_h_hold', loop=True, after=('ls_h_charge', .45))
def h_hold():
    """the coil held: breath, a tremble in the sword arm, weight sinking into the back leg"""
    A = pose_at(get('ls_h_charge'), .45); BA = ball_of(A); T = 1.2; b = Buf('ls_h_hold', T); b.blend(A, 1.); ph = 2*np.pi*b.ts/T; z = 0*ph
    b.pel += np.stack([.004*np.sin(ph), -.010*(1-np.cos(ph))/2-.0, -.008*np.sin(ph)], 1); e = np.stack([-1.6*np.sin(ph), 1.5*(1-np.cos(ph))/2, .8*np.sin(ph)], 1); b.bend(list(zip(b.ts, e)))
    t = np.stack([1.1*np.sin(ph+.6)-1.1*np.sin(.6)+.35*np.sin(9*ph), 1.8*np.sin(ph-.5)+1.8*np.sin(.5)+.3*np.sin(11*ph), z], 1); b.add('upperarm_r', list(zip(b.ts, t))); b.add('lowerarm_l', list(zip(b.ts, np.stack([1.2*np.sin(ph), 1.5*np.sin(ph), z], 1))))
    b.look(.95); b.plan('l', [(-1, 9, *BA['l'])]); b.plan('r', [(-1, 9, *BA['r'])]); b.grip().legs(); c = b.out(loop=True); c.rot[-1] = c.rot[0]; c.pos['pelvis'][-1] = c.pos['pelvis'][0]; return c

@clip('ls_h_rel', after=('ls_h_hold', 0))
def h_rel():
    """two steps: the lead foot reaches out, the right foot passes and stamps as the whole body unwinds into a long descending diagonal"""
    A = pose_at(get('ls_h_charge'), .45); BA = ball_of(A); b = Buf('ls_h_rel', 1.45, Src('Sword_Attack_RM'), [(0, .285), (.12, .292), (.20, .305), (.27, .330), (.34, .368), (.40, .396), (.46, .422), (.53, .456), (.64, .53), (.84, .72), (1.0, .88), (1.14, 1.04), (1.28, 1.18), (1.45, 1.3)], 0.)
    LZ = SB['l'][1]+.42; RZ = LZ+.78; END = RZ-SB['r'][1]; b.pel[:, 1] += .16*(S.p[1]-b.pel[:, 1])*smooth(b.ts, .15, .5); b.travel([(0, 0), (.10, .02), (.28, .30), (.50, RZ-1.31+.02), (1.45, RZ-1.31+.02)])
    b.move([(0, (-.03, -.10, -.09)), (.10, (-.03, -.12, -.11)), (.30, (-.02, -.05, -.02)), (.46, (0, 0, 0))]); b.set_root([(0, 0), (.10, .02), (.30, .52), (.52, RZ-.42), (.84, RZ-.38), (1.20, END), (1.45, END, 1)])
    b.add('pelvis', [(0, (-8, 2, 1)), (.12, (-12, 2, 1)), (.36, (-4, 2, 0)), (.55, (6, 3, 0)), (.8, (6, 3, 0)), (1.1, (0, 0, 0))]); b.bend([(0, (-4, 5, 3)), (.14, (-10, 4, 3)), (.36, (-6, 4, 0)), (.54, (8, 9, -2)), (.66, (12, 11, -3)), (.86, (8, 8, -2)), (1.1, (0, 0, 0))])
    b.temper((44, 60), (20, 36))
    b.sword([(0, ROOF), (.11, {**ROOF, 'pos': (-.33, 1.52, -.11), 'dir': (-.12, .62, -.78), 'edge': (.1, .78, .62)}), (.27, dict(pos=(-.38, 1.56, -.01), **cut(138, 30), pole=(-.85, -.20, -.1))), (.335, dict(pos=(-.35, 1.54, .26), **cut(120, 33), pole=(-.80, -.25, .30))), (.375, dict(pos=(-.26, 1.41, .52), **cut(84, 35), pole=(-.72, -.50, .35), tilt=8)), (.41, dict(pos=(-.12, 1.20, .67), **cut(42, 36), pole=(-.62, -.75, .20), tilt=16)), (.445, dict(pos=(.06, .98, .63), **cut(6, 36), pole=(-.55, -.80, .10), tilt=22)), (.485, dict(pos=(.22, .80, .48), **cut(-22, 36), pole=(-.50, -.80, .05), tilt=20)), (.56, dict(pos=(.32, .70, .31), **cut(-40, 36), pole=(-.45, -.80, .05), tilt=16)), (.80, dict(pos=(.31, .71, .31), **cut(-37, 36), pole=(-.45, -.80, .05), tilt=14)), (.96, dict(pos=(.02, .86, .42), dir=(.10, -.22, .97), edge=(.05, -.97, -.22), pole=(-.55, -.80, -.05), tilt=8)), (1.16, S_KEY()), (1.45, S_KEY())])
    b.arm('l', [(0, A), (.14, SH['front']), (.27, SH['front']), (.42, SH['low']), (.56, SH['flank']), (.84, SH['flank']), (1.18, S), (1.45, S)], [(0, 1), (.3, .8), (.52, .85), (1.45, 1)])
    b.blend(A, 1-smooth(b.ts, 0, .10)); b.blend(S, smoother(b.ts, .84, 1.36)); b.arc(1.2, [(0, 0), (.08, 1), (1.1, 1), (1.3, 0)]); b.look([(0, 0), (.10, .9), (.8, .85), (1.25, 0)]).edge_fix(.32, .60).wrist_fix(ramp=.05)
    b.plan('l', [(0, .06, *BA['l']), (.24, .88, .16, LZ), (1.14, 2, *foot('l', END))], [.05, .10]); b.plan('r', [(0, .18, *BA['r']), (.44, 2, SB['r'][0], RZ)], .13)
    b.grip().legs().shield_clear().retime([(0, 0), (.25, .25), (.50, .50), (.70, .70), (.78, .78), (.88, .86), (1.16, 1.05), (1.30, 1.22), (1.50, 1.45)]); return b.out(hit=[[.33, .49, 'weapon']], combo=[.72, 1.05], cancel=.94, steps=[.24, .44, 1.14], swoosh=[.34], fx=[dict(t=.45, id='stomp')])

# ---------- running / rolling ----------
TRAIL = dict(pos=(-.37, .92, -.12), dir=(-.35, -.30, -.89), edge=(-.10, -.93, .34), pole=(-.55, -.35, -.75))      # how the sprint carries the sword: low, point behind
@clip('ls_run')
def run():
    """out of the sprint: one long leap off the left foot with the blade still trailing, the right foot slams down and the hips sling a flat waist-to-chest sweep right to left; brakes over the lead leg"""
    b = Buf('ls_run', 1.25, Src('Sword_Attack_RM'), [(0, .17), (.12, .24), (.24, .30), (.31, .345), (.36, .385), (.41, .422), (.46, .46), (.56, .52), (.70, .60), (.90, .80), (1.25, 1.15)], 0.)
    RZ = 2.42; END = RZ-SB['r'][1]; rt = [(0, 0), (.30, 1.66), (.42, 2.04), (.56, 2.14), (.78, 2.17), (1.08, END), (1.25, END, 1)]; b.set_root(rt); b.pel[:, 0] *= .4
    b.pel[:, 1] = keyed(b.ts, [(0, .80), (.12, .86), (.23, .89), (.34, .76), (.45, .665), (.60, .65), (.80, .67), (1.10, S.p[1]), (1.25, S.p[1])])[:, 0]; b.pel[:, 2] = b.root[:, 2]+keyed(b.ts, [(0, .02), (.30, .0), (.46, -.01), (.62, -.02), (1.1, S.p[2])])[:, 0]
    b.bend([(0, (0, 12, 0)), (.16, (-4, 6, 0)), (.36, (0, 4, 0)), (.56, (6, 2, 0)), (.8, (4, 2, 0)), (1.0, (0, 0, 0))]); b.temper((42, 60), (24, 32))
    b.arm('l', [(0, SH['front']), (.24, SH['front']), (.36, SH['low']), (.48, SH['back']), (.62, SH['flank']), (.84, SH['flank']), (1.10, S), (1.25, S)], [(0, .9), (.8, .9), (1.25, 1)])
    b.sword([(0, TRAIL), (.12, dict(pos=(-.47, 1.00, -.22), dir=(-.52, -.10, -.85), edge=(-.50, -.72, .40), pole=(-.65, -.35, -.65))), (.25, dict(pos=(-.60, 1.10, -.18), **cut(142, 96), pole=(-.65, -.60, -.45))), (.32, dict(pos=(-.66, 1.12, .06), **cut(126, 97), pole=(-.60, -.75, -.20), tilt=8)), (.365, dict(pos=(-.55, 1.15, .36), **cut(94, 98), pole=(-.55, -.82, .0), tilt=14)), (.40, dict(pos=(-.32, 1.18, .57), **cut(58, 99), pole=(-.50, -.85, .1), tilt=16)), (.435, dict(pos=(-.04, 1.21, .63), **cut(20, 100), pole=(-.45, -.86, .2), tilt=14)), (.475, dict(pos=(.20, 1.25, .54), **cut(-16, 101), pole=(-.40, -.85, .3), tilt=10)), (.54, dict(pos=(.35, 1.30, .37), **cut(-48, 103), pole=(-.35, -.80, .45))), (.66, dict(pos=(.38, 1.33, .28), **cut(-64, 105), pole=(-.35, -.80, .45))), (.79, dict(pos=(.34, 1.31, .30), **cut(-60, 105), pole=(-.35, -.80, .4))), (.95, dict(pos=(-.08, 1.10, .42), dir=(.12, .42, .90), edge=(.0, -.90, .42), pole=(-.5, -.8, .1), tilt=6)), (1.12, S_KEY()), (1.25, S_KEY())])
    b.blend(S, smoother(b.ts, .78, 1.18)); b.arc(1.2, [(0, 0), (.08, 1), (1.05, 1), (1.2, 0)]); b.look([(0, .8), (.7, .85), (1.15, 0)]).edge_fix(.30, .52).wrist_fix()
    rel = lambda *k: [(t, (x, y, float(np.interp(t, b.ts, b.root[:, 2]))+z)) for t, x, y, z in k]      # swing keys relative to the travelling body: a runner's knee drive, not a stilt step
    b.plan('l', [(-1, .11, .10, .34), (.52, .82, .19, RZ-.86), (1.02, 2, *foot('l', END))], [.12, .10], air={0: rel((.17, .11, .10, -.28), (.25, .13, .27, -.42), (.34, .16, .26, -.46), (.44, .19, .10, -.52))})
    b.plan('r', [(-1, -.20, -.12, -.70), (.35, 2, SB['r'][0], RZ)], .20, air={0: rel((-.10, -.12, .30, -.50), (0, -.13, .33, -.20), (.09, -.15, .31, .14), (.17, -.18, .27, .36), (.25, -.21, .17, .52), (.31, -.225, .05, .60))})
    b.grip().legs(); return b.out(hit=[[.33, .50, 'weapon']], combo=[.62, .95], cancel=.82, steps=[.35, .52, 1.02], swoosh=[.32])

@clip('ls_roll')
def roll():
    """rises out of the roll's crouch: blade low behind the right hip, right foot drives through, and the legs lift a sweeping cut from knee height to the enemy's chest"""
    b = Buf('ls_roll', 1.05, Src('Sword_Regular_A', 'Sword_Regular_A_Rec'), [(0, .05), (.10, .09), (.17, .128), (.22, .160), (.27, .190), (.32, .219), (.38, .257), (.47, .330), (.62, .47), (.80, .70), (1.05, .95)], -.07)
    LZ = .20; RZ = .84; END = RZ-SB['r'][1]; b.set_root([(0, 0), (.12, .08), (.30, .48), (.44, .60), (.62, .64), (.92, END), (1.05, END, 1)]); b.pel[:, 0] *= .5
    b.pel[:, 1] = keyed(b.ts, [(0, .56), (.13, .50), (.26, .56), (.38, .68), (.52, .72), (.68, .73), (.95, S.p[1]), (1.05, S.p[1])])[:, 0]; b.pel[:, 2] = b.root[:, 2]+keyed(b.ts, [(0, -.02), (.3, 0), (.6, -.02), (.95, S.p[2])])[:, 0]
    b.bend([(0, (0, 14, 0)), (.14, (-6, 14, 0)), (.32, (0, 6, 0)), (.5, (0, -2, 0)), (.8, (0, 0, 0))]); b.temper((44, 64), (24, 38))
    b.arm('l', [(0, SH['tuck']), (.16, SH['front']), (.28, SH['front']), (.40, SH['low']), (.56, SH['flank']), (.72, SH['flank']), (.95, S), (1.05, S)], .9)
    b.sword([(0, dict(pos=(-.42, .72, -.06), dir=(-.62, -.42, .10), edge=(-.10, -.75, -.40), pole=(-.45, .05, -.89))), (.09, dict(pos=(-.51, .70, -.16), dir=(-.82, -.28, -.40), edge=(-.35, -.55, .65), pole=(-.50, .15, -.85))), (.17, dict(pos=(-.58, .72, -.16), **cut(140, 107), pole=(-.55, .25, -.80))), (.225, dict(pos=(-.61, .74, .08), **cut(122, 109), pole=(-.62, .10, -.78), tilt=8)), (.265, dict(pos=(-.50, .80, .35), **cut(92, 110), pole=(-.72, -.30, -.62), tilt=14)), (.30, dict(pos=(-.28, .89, .55), **cut(56, 111), pole=(-.72, -.65, -.25), tilt=16)), (.335, dict(pos=(-.03, 1.02, .60), **cut(18, 112), pole=(-.55, -.83, .05), tilt=14)), (.375, dict(pos=(.17, 1.16, .51), **cut(-18, 113), pole=(-.40, -.85, .3), tilt=10)), (.45, dict(pos=(.29, 1.29, .36), **cut(-48, 115), pole=(-.35, -.80, .45))), (.56, dict(pos=(.31, 1.33, .29), **cut(-60, 116), pole=(-.35, -.80, .45))), (.66, dict(pos=(.27, 1.30, .31), **cut(-54, 114), pole=(-.35, -.80, .4))), (.80, dict(pos=(-.08, 1.10, .42), dir=(.12, .42, .90), edge=(.0, -.90, .42), pole=(-.5, -.8, .1), tilt=6)), (.96, S_KEY()), (1.05, S_KEY())])
    b.blend(S, smoother(b.ts, .62, 1.0)); b.arc(1.2, [(0, 0), (.08, 1), (.88, 1), (1.02, 0)]); b.look([(0, .85), (.6, .85), (.98, 0)]).edge_fix(.20, .42).wrist_fix()
    b.plan('l', [(-1, .60, .19, LZ), (.84, 2, *foot('l', END))], .09); b.plan('r', [(-1, .09, -.22, -.14), (.29, 2, SB['r'][0], RZ)], .10)
    b.grip().legs().shield_clear(); return b.out(hit=[[.22, .39, 'weapon']], combo=[.46, .78], cancel=.66, steps=[.29, .84], swoosh=[.21])

@clip('ls_art')
def art():
    """Oathbrand: blade raised upright before the visor, it ignites; a steep forehand cut on the passing right foot, the wrist turns the burning blade over the left shoulder, and a wide flat backhand on the passing left foot"""
    T = 1.72; b = Buf('ls_art', T, Src('Sword_Attack_RM'), [(0, .08), (.36, .14), (.50, .25), (.58, .30), (.625, .345), (.665, .385), (.70, .418), (.74, .452), (.82, .52), (.92, .58), (T, .90)], 0.)
    c = Buf('ls_art_b', T, Src('Sword_Dash_RM'), [(0, .10), (.80, .14), (.92, .20), (.985, .243), (1.02, .268), (1.055, .292), (1.09, .312), (1.14, .345), (1.24, .42), (1.40, .70), (T, 1.2)], 0.); c.bend([(0, (0, -34, 0)), (.92, (0, -34, 0)), (1.08, (0, -13, 0)), (1.3, (0, -8, 0)), (1.6, (0, 0, 0))])
    R1 = .86; L2 = 1.46; END = L2-SB['l'][1]; b.set_root([(0, 0), (.42, .0), (.54, .12), (.68, .50), (.80, .60), (1.02, .98), (1.14, 1.08), (1.46, END), (T, END, 1)]); b.pel[:, 0] = b.pel[:, 0]*.3
    b.blendb(c, smoother(b.ts, .74, .95), pel=False); b.temper((44, 60), (20, 34))
    b.pel[:, 1] = keyed(b.ts, [(0, S.p[1]), (.24, S.p[1]+.02), (.36, S.p[1]+.02), (.52, .84), (.70, .70), (.80, .68), (.92, .74), (1.07, .665), (1.20, .65), (1.32, .67), (1.60, S.p[1]), (T, S.p[1])])[:, 0]; b.pel[:, 2] = b.root[:, 2]+keyed(b.ts, [(0, S.p[2]), (.40, S.p[2]), (.52, -.10), (.70, .0), (.86, .02), (1.1, -.02), (1.5, S.p[2])])[:, 0]
    sal = dict(pos=(-.07, 1.31, .31), dir=(.03, 1, .05), edge=(.55, 0, .84), pole=(-.62, -.76, .10)); up = 1-smoother(b.ts, .32, .56); b.blend(S, up, ['pelvis']+SPINE, pel=False); b.pel[:, 0] += (S.p[0]-b.pel[:, 0])*up
    b.bend([(0, (0, 0, 0)), (.20, (4, -7, 0)), (.36, (4, -8, 0)), (.50, (-4, -4, 0)), (.66, (0, 0, 0))])
    b.arm('l', [(0, S), (.20, SH['flank']), (.36, SH['flank']), (.52, SH['front']), (.60, SH['front']), (.72, SH['low']), (1.10, SH['low']), (1.24, SH['flank']), (1.38, SH['flank']), (1.60, S), (T, S)], [(0, 1), (.6, .9), (1.4, .9), (T, 1)])
    b.sword([(0, S_KEY()), (.15, dict(pos=(-.27, 1.12, .30), dir=(-.12, .50, .85), edge=(.05, -.85, .5))), (.27, sal, 1), (.37, {**sal, 'pos': (-.07, 1.325, .30)}, 1), (.42, dict(pos=(-.21, 1.43, .20), dir=(-.25, .96, -.08), edge=(.42, .19, .89), pole=(-.78, -.58, .0))), (.50, dict(pos=(-.35, 1.55, .03), **cut(126, 31), pole=(-.85, -.25, -.05))), (.575, dict(pos=(-.38, 1.57, .02), **cut(140, 32), pole=(-.85, -.20, -.1))),
             (.625, dict(pos=(-.35, 1.54, .26), **cut(120, 34), pole=(-.80, -.25, .30))), (.66, dict(pos=(-.26, 1.41, .52), **cut(84, 36), pole=(-.72, -.50, .35), tilt=8)), (.695, dict(pos=(-.12, 1.21, .67), **cut(42, 37), pole=(-.62, -.75, .20), tilt=16)), (.73, dict(pos=(.06, 1.02, .63), **cut(6, 38), pole=(-.55, -.80, .10), tilt=20)), (.77, dict(pos=(.22, .92, .49), **cut(-20, 40), pole=(-.50, -.80, .10), tilt=14)),
             (.83, dict(pos=(.32, .98, .36), dir=(.62, .38, .69), edge=(.74, -.05, -.66), pole=(-.45, -.80, .2))), (.89, dict(pos=(.31, 1.13, .28), dir=(.45, .87, -.18), edge=(.87, -.40, .26), pole=(-.40, -.80, .35))), (.945, dict(pos=(.27, 1.18, .26), dir=(.55, .34, -.76), edge=(.75, .18, .62), pole=(-.35, -.75, .5))),
             (.99, dict(pos=(.21, 1.18, .38), **bk(-108, 86), pole=(-.35, -.75, .5), tilt=8)), (1.025, dict(pos=(.05, 1.17, .56), **bk(-74, 87), pole=(-.45, -.80, .35), tilt=12)), (1.06, dict(pos=(-.20, 1.17, .63), **bk(-36, 88), pole=(-.55, -.80, .15), tilt=14)), (1.095, dict(pos=(-.45, 1.17, .52), **bk(2, 88), pole=(-.55, -.80, -.10), tilt=14)), (1.135, dict(pos=(-.62, 1.17, .30), **bk(38, 88), pole=(-.50, -.75, -.40), tilt=10)), (1.20, dict(pos=(-.69, 1.16, .10), **bk(66, 90), pole=(-.45, -.70, -.55), tilt=6)), (1.34, dict(pos=(-.69, 1.12, .06), **bk(72, 92), pole=(-.45, -.70, -.55))), (1.58, S_KEY()), (T, S_KEY())])
    b.blend(S, 1-smoother(b.ts, 0, .10)); b.blend(S, smoother(b.ts, 1.28, 1.66)); b.arc(1.1, [(0, 0), (.08, 1), (1.5, 1), (1.66, 0)]); b.look([(0, 0), (.2, .9), (1.3, .85), (1.62, 0)], tgt=[(0, (0, -.05, 1)), (.21, (0, .10, 1)), (.36, (0, .10, 1)), (.5, (0, -.06, 1))]).edge_fix(.62, .78).edge_fix(.99, 1.16).wrist_fix(ramp=.05)
    b.plan('l', [(-1, .76, *foot('l')), (1.02, 9, SB['l'][0], L2)], .11); b.plan('r', [(-1, .46, *foot('r')), (.68, 1.36, SB['r'][0]+.02, R1), (1.52, 9, *foot('r', END))], [.12, .08])
    b.grip().legs().retime([(0, 0), (.79, .79), (.93, .895), (1.03, .985), (1.20, 1.15), (T+.05, T)]); return b.out(hit=[[.61, .79, 'weapon'], [.97, 1.17, 'weapon']], combo=[1.28, 1.58], cancel=1.34, hyper=[.40, 1.17], steps=[.68, 1.02, 1.52], swoosh=[.63, 1.0], fx=[dict(t=.31, id='ignite')])

# ---------- shield work ----------
SH['guard'] = dict(u=(.03, -.52, .85), f=(-.90, .28, .32), n=(.32, .02, .94), clav=(16, 6), sp='actor')      # forearm level across the body: the board faces the enemy, rim under the eyes
SWG = dict(pos=(-.345, 1.0, -.10), dir=(-.05, .20, .98), edge=(0, -.98, .20), pole=(-.45, -.45, -.77))       # hilt at the hip, point threatening under the rim
def guard_buf(name, T, amp=0., per=None):
    """body behind the shield: left shoulder and foot lead, knees soft, chin down"""
    b = Buf(name, T); b.blend(S, 1.); b.solved = None; del b.solved; ph = 2*np.pi*b.ts/(per or T); br = np.sin(ph)*amp; z = 0*ph
    b.pel += np.stack([.009*np.sin(ph/2 if False else ph-.5)*amp, -.045+.0075*br, .012+.006*np.sin(ph-.9)*amp], 1); b.add('pelvis', [(0, (-10, 3, 0))]); b.bend(list(zip(b.ts, np.stack([-9+1.1*br, 6-2.0*br, 1+.5*br], 1)))); return b
def guard_arms(b, shield=None, sword=None, sw=1.):
    b.arm('l', shield or [(0, SH['guard'])]); b.sword(sword or [(0, SWG)], sw); return b
@clip('ls_guard', loop=True)
def guard():
    b = guard_buf('ls_guard', 2.4, 1.); guard_arms(b); e = np.stack([1.0*np.sin(2*np.pi*b.ts/2.4), 2.4*np.sin(2*np.pi*b.ts/2.4-.6), 0*b.ts], 1); b.add('lowerarm_l', list(zip(b.ts, e))); b.look(1., (0, -.05, 1)).wrist_fix(); b.plan('l', pl((-1, 9, foot('l')))); b.plan('r', pl((-1, 9, foot('r')))); b.grip().legs(); return b.out(loop=True)

@clip('ls_guard_hit', after=('ls_guard', 0))
def guard_hit():
    """the blow lands on the board: shield driven into the shoulder, hips and knees swallow it, then the guard is pushed back out"""
    b = guard_buf('ls_guard_hit', .46); G_ = SH['guard']; I = [(0, 0), (.05, 1.35), (.10, 1.6), (.20, .8), (.33, -.14), (.46, 0)]; k = keyed(b.ts, I)[:, 0]
    b.pel += np.stack([.012*k, -.035*k, -.070*k], 1); b.add('pelvis', list(zip(b.ts, np.outer(k, (6, -2, 2))))); b.bend(list(zip(b.ts, np.outer(k, (6, -8, 2)))))
    hitp = dict(u=(.10, -.88, .46), f=(-.90, .38, .20), n=(.24, .10, .96), clav=(6, 14), sp='actor'); b.arm('l', [(0, G_), (.055, hitp), (.11, hitp), (.27, G_), (.46, G_)])
    b.sword([(0, SWG), (.07, dict(pos=(-.38, .98, -.17), dir=(-.12, .06, .99), edge=(0, -.99, .06), pole=(-.45, -.45, -.77))), (.28, SWG), (.46, SWG)]); b.look([(0, 1), (.08, .85), (.46, 1)], tgt=[(0, (0, -.05, 1)), (.08, (0, -.22, 1)), (.3, (0, -.05, 1))]).wrist_fix()
    b.plan('l', pl((-1, 9, foot('l')))); b.plan('r', pl((-1, 9, foot('r')))); b.grip().legs(); return b.out(cancel=.22)

@clip('guard_break', after=('ls_guard', 0))
def guard_break():
    """shield smashed up and wide, chest torn open, two stumbling steps back, then the weight of the arms drags him forward before he recovers"""
    b = guard_buf('guard_break', 1.45); E = -.62; fade = 1-smoother(b.ts, 1.0, 1.42)
    b.set_root([(0, 0), (.08, -.05), (.30, -.34), (.55, -.56), (.75, E), (1.45, E)]); b.pel[:, 2] += b.root[:, 2]
    b.move([(0, (0, 0, 0)), (.07, (.02, .02, -.07)), (.20, (.05, .045, -.17)), (.38, (.03, -.02, -.12)), (.60, (.0, -.09, .02)), (.85, (0, -.10, .05)), (1.12, (0, -.03, .02)), (1.45, (0, .045, -.012))])
    b.add('pelvis', [(0, (0, 0, 0)), (.08, (16, -6, 0)), (.22, (26, -10, 3)), (.42, (14, -2, 2)), (.65, (2, 8, 0)), (.9, (0, 8, 0)), (1.2, (4, 2, 0)), (1.45, (10, -3, 0))])
    b.bend([(0, (0, 0, 0)), (.07, (20, -20, 2)), (.20, (40, -34, 6)), (.40, (26, -18, 4)), (.64, (4, 22, 0)), (.86, (0, 24, 0)), (1.15, (4, 8, 0)), (1.45, (9, -6, -1))])
    b.arm('l', [(0, SH['guard']), (.07, dict(u=(.62, -.10, .70), f=(-.10, .90, .30), n=(.35, -.10, .90), clav=(4, 18), sp='actor')), (.20, dict(u=(.86, .22, .10), f=(.45, .82, -.25), n=(.45, .05, .80), clav=(-14, 24))), (.40, dict(u=(.90, -.20, -.10), f=(.55, .45, .40), n=(.70, -.35, .50), clav=(-10, 12))), (.66, dict(u=(.70, -.70, -.12), f=(.24, -.50, .83), n=(.96, .10, -.22), clav=(-4, -4), sp='actor')), (.92, dict(u=(.66, -.74, -.10), f=(.18, -.38, .90), n=(.97, .08, -.18), clav=(-4, -4), sp='actor')), (1.30, S), (1.45, S)])
    b.sword([(0, SWG), (.09, dict(pos=(-.46, 1.02, -.12), dir=(-.45, .10, .88), edge=(-.1, -.98, .1))), (.24, dict(pos=(-.62, 1.08, -.16), dir=(-.52, -.18, .83), edge=(-.05, -.97, -.2), pole=(-.6, -.5, -.6), tilt=12)), (.48, dict(pos=(-.50, .90, .02), dir=(-.42, -.45, .78), edge=(-.2, -.85, -.5), pole=(-.5, -.6, -.6))), (.80, dict(pos=(-.37, .70, .16), dir=(-.20, -.52, .82), edge=(0, -.85, -.5), pole=(-.5, -.5, -.7))), (1.20, S_KEY()), (1.45, S_KEY())])
    b.blend(S, 1-fade); b.look([(0, 1), (.07, .1), (.35, .0), (.60, .3), (.95, .7), (1.3, .1), (1.45, 0)], tgt=[(0, (0, -.05, 1)), (.6, (0, -.5, 1)), (1.0, (0, -.1, 1))]).wrist_fix()
    b.plan('l', [(-1, .06, *foot('l')), (.24, .86, .19, SB['l'][1]-.50), (1.06, 9, *foot('l', E))], [.10, .04]); b.plan('r', [(-1, .22, *foot('r')), (.44, 9, *foot('r', E))], .09)
    b.grip().legs().shield_clear(); return b.out(cancel=1.12, steps=[.24, .44, 1.06], fx=[dict(t=.04, id='guard_break')])

@clip('ls_parry')
def parry():
    """shield tucks to the right for an instant, then the whole left side whips it outward and up, backhand, knocking the blade off line"""
    b = Buf('ls_parry', .70); b.blend(S, 1.); del b.solved
    b.move([(0, (0, 0, 0)), (.06, (-.02, -.035, -.01)), (.15, (.02, -.055, .06)), (.26, (.03, -.05, .06)), (.45, (.01, -.02, .02)), (.70, (0, 0, 0))])
    b.add('pelvis', [(0, (0, 0, 0)), (.06, (-10, 1, 0)), (.15, (12, 2, 0)), (.25, (18, 2, 0)), (.45, (8, 1, 0)), (.70, (0, 0, 0))]); b.bend([(0, (0, 0, 0)), (.07, (-16, 6, 0)), (.16, (16, 0, -2)), (.25, (27, -3, -3)), (.45, (10, 0, -1)), (.70, (0, 0, 0))])
    # the forearm sweeps like a door on the elbow: board upright (f and n stay near horizontal), outer face leads outward
    b.arm('l', [(0, S), (.065, dict(u=(.02, -.74, .67), f=(-.90, .20, .38), n=(.39, .04, .92), clav=(18, 4), sp='actor')), (.125, dict(u=(.38, -.52, .76), f=(-.38, .30, .87), n=(.90, .06, .42), clav=(10, 10), sp='actor')), (.185, dict(u=(.76, -.30, .57), f=(.38, .34, .86), n=(.92, -.04, -.38), clav=(0, 13), sp='actor')), (.27, dict(u=(.88, -.30, .36), f=(.62, .30, .72), n=(.76, -.08, -.64), clav=(-7, 12), sp='actor')), (.46, dict(u=(.70, -.66, .22), f=(.26, .24, .93), n=(.95, -.05, -.26), clav=(-2, 6), sp='actor')), (.70, S)])
    b.sword([(0, S_KEY()), (.11, dict(pos=(-.43, .90, -.05), dir=(-.26, -.20, .94), edge=(0, -.98, -.2))), (.24, dict(pos=(-.45, .95, -.14), dir=(-.36, -.10, .93), edge=(0, -.99, -.1), pole=(-.55, -.5, -.67))), (.46, dict(pos=(-.42, .95, -.08), dir=(-.25, -.15, .95), edge=(0, -.98, -.15))), (.70, S_KEY())], [(0, 0), (.09, 1), (.70, 1)])
    b.blend(S, 1-smoother(b.ts, 0, .05)); b.blend(S, smoother(b.ts, .44, .70)); b.look([(0, 0), (.07, .95), (.45, .9), (.68, 0)]).wrist_fix()
    b.plan('l', [(-1, .05, *foot('l')), (.14, .46, SB['l'][0]+.02, SB['l'][1]+.11), (.60, 9, *foot('l'))], [.035, .03]); b.plan('r', pl((-1, 9, foot('r')))); b.grip().legs(); return b.out(parry=[.08, .26], cancel=.48, steps=[.14, .60], swoosh=[.09], fx=[dict(t=.16, id='parry')])

# ---------- parried victim, riposte, backstab (synced pairs) ----------
@clip('parried')
def parried():
    """attacker's side of a parry: the weapon arm is flung up and back, chest torn open; he sways, exposed, then drags himself together"""
    T = 1.8; b = Buf('parried', T); b.blend(S, 1.); b.solved = 1-smooth(b.ts, 0, .02)*(1-smooth(b.ts, T-.3, T)); E = -.24; b.set_root([(0, 0), (.08, -.03), (.30, -.17), (.52, E), (T, E)]); b.pel[:, 2] += b.root[:, 2]
    sw = np.sin(2*np.pi*(b.ts-.6)/.62)*smooth(b.ts, .55, .75)*(1-smooth(b.ts, 1.05, 1.35))
    b.pel += keyed(b.ts, [(0, (.01, -.05, .10)), (.07, (.0, .0, .03)), (.18, (-.03, .02, -.10)), (.34, (-.05, -.05, -.09)), (.58, (-.03, -.115, -.02)), (1.12, (-.02, -.12, -.01)), (1.5, (0, -.03, 0)), (T, (0, 0, 0))])+np.outer(sw, (0, .008, .004))
    b.add('pelvis', [(0, (14, 4, 0)), (.08, (-4, -4, 0)), (.20, (-22, -9, -3)), (.40, (-20, -3, -3)), (.62, (-13, 4, -2)), (1.12, (-12, 5, -2)), (1.55, (0, 0, 0))])
    b.bend(list(zip(b.ts, keyed(b.ts, [(0, (18, 12, 0)), (.07, (-6, -8, 0)), (.18, (-34, -24, -7)), (.36, (-30, -18, -9)), (.60, (-22, 6, -6)), (1.12, (-20, 9, -5)), (1.5, (-4, 3, 0)), (T, (0, 0, 0))])+np.outer(sw, (0, -2.4, 0)))))
    b.sword([(0, dict(pos=(-.12, 1.24, .46), dir=(.10, .30, .95), edge=(.15, -.94, .28), pole=(-.6, -.75, .1), tilt=15)), (.07, dict(pos=(-.30, 1.48, .40), dir=(-.28, .93, .22), edge=(.1, -.22, .97), pole=(-.8, -.5, .1))), (.15, dict(pos=(-.50, 1.64, .04), dir=(-.50, .74, -.45), edge=(-.1, .47, .87), pole=(-.8, -.3, -.2))), (.25, dict(pos=(-.62, 1.54, -.20), dir=(-.62, .22, -.75), edge=(-.25, .85, .46), pole=(-.7, -.5, -.3))), (.42, dict(pos=(-.62, 1.24, -.27), dir=(-.66, -.35, -.66), edge=(-.45, .85, .0), pole=(-.6, -.6, -.4))), (.64, dict(pos=(-.60, 1.00, -.20), dir=(-.50, -.62, -.60), edge=(-.55, .77, -.35), pole=(-.6, -.5, -.6))), (1.12, dict(pos=(-.58, .97, -.18), dir=(-.46, -.66, -.59), edge=(-.55, .74, -.4), pole=(-.6, -.5, -.6))), (1.36, dict(pos=(-.50, .97, -.04), dir=(-.62, -.76, .16), edge=(-.70, .64, .3))), (1.62, S_KEY()), (T, S_KEY())])
    b.arm('l', [(0, SH['side']), (.09, dict(u=(.72, -.50, .48), f=(.40, .40, .82), n=(.85, -.4, -.2), clav=(0, 8))), (.22, dict(u=(.90, -.34, .26), f=(.86, .10, .50), n=(.45, -.60, -.55), clav=(-8, 10))), (.42, dict(u=(.80, -.60, .02), f=(.72, -.32, .62), n=(.62, -.1, -.75), clav=(-8, 4))), (.66, dict(u=(.62, -.76, -.18), f=(.52, -.62, .58), n=(.78, .1, -.62), clav=(-6, -2))), (1.14, dict(u=(.60, -.78, -.16), f=(.48, -.66, .58), n=(.80, .1, -.60), clav=(-6, -3))), (1.6, S), (T, S)])
    b.blend(S, smoother(b.ts, 1.30, T)); b.look([(0, .8), (.06, .3), (.2, .15), (.42, .3), (.62, .75), (1.2, .75), (1.7, 0)], tgt=[(0, (0, -.05, 1)), (.2, (-.2, .5, 1)), (.62, (.05, -.38, 1)), (1.12, (.05, -.12, 1)), (T, (0, -.05, 1))]).wrist_fix()
    b.plan('r', [(-1, .07, *foot('r')), (.25, 1.32, SB['r'][0]-.09, SB['r'][1]-.38), (1.52, 9, *foot('r', E))], [.07, .05]); b.plan('l', [(-1, .34, *foot('l')), (.50, 9, *foot('l', E))], .035); b.grip().legs(); return b.out(open=[.16, 1.45], steps=[.25, .50, 1.52])

DR, DB = .95, .80          # synced distances: victim in front facing us / facing away
@clip('riposte')
def riposte():
    """shield shoves the open arm aside, step, whole body behind the point; twists the blade; plants the right boot on him and kicks him off it; flicks the blood away"""
    T = 2.0; b = Buf('riposte', T); b.blend(S, 1.); b.solved = 1-smooth(b.ts, 0, .02)*(1-smooth(b.ts, T-.3, T)); ST = .08; b.set_root([(0, 0), (.12, .01), (.30, .06), (.45, ST), (T, ST)]); b.pel[:, 2] += b.root[:, 2]
    b.move([(0, (0, 0, 0)), (.18, (-.02, -.055, -.07)), (.25, (-.02, -.075, -.06)), (.36, (.02, -.10, .07)), (.44, (.03, -.12, .10)), (.62, (.03, -.105, .085)), (.70, (.03, -.12, .11)), (.92, (.05, -.07, .06)), (1.06, (.085, -.015, .0)), (1.16, (.09, -.015, .0)), (1.24, (.085, -.03, -.05)), (1.40, (.03, -.04, -.05)), (1.60, (0, -.04, -.01)), (T, (0, 0, 0))])
    b.add('pelvis', [(0, (0, 0, 0)), (.24, (-18, 2, 0)), (.37, (22, 6, 0)), (.46, (28, 7, 0)), (.68, (32, 7, 0)), (.95, (22, 2, 0)), (1.08, (12, -9, 2)), (1.18, (8, -14, 3)), (1.28, (-6, -8, 2)), (1.5, (-8, 2, 0)), (1.8, (0, 0, 0))])
    b.bend([(0, (0, 0, 0)), (.24, (-24, 3, 0)), (.37, (14, 10, 0)), (.46, (22, 12, -2)), (.62, (20, 9, -2)), (.70, (27, 13, -3)), (.95, (16, 6, 0)), (1.10, (4, -2, 0)), (1.19, (-4, -6, 0)), (1.27, (-26, -2, 2)), (1.42, (-22, 6, 2)), (1.56, (-16, 5, 2)), (1.85, (0, 0, 0))])
    IN = dict(pos=(-.05, 1.125, .565), dir=(.02, .08, .995), edge=(-.10, -.99, .08), pole=(-.72, -.55, -.42), tilt=24); TW = {**IN, 'pos': (-.055, 1.125, .60), 'edge': (.74, -.67, .04), 'dir': (.0, .10, .99), 'pole': (-.55, -.80, -.25)}
    b.sword([(0, S_KEY()), (.14, dict(pos=(-.38, .99, -.14), dir=(-.04, -.05, 1.), edge=(-.05, -.99, -.05))), (.25, dict(pos=(-.345, 1.09, -.25), dir=(.12, .06, .99), edge=(-.1, -.99, .07), pole=(-.45, -.25, -.85), tilt=10), 1), (.33, dict(pos=(-.225, 1.12, .17), dir=(.085, .07, .99), edge=(-.2, -.97, .08), pole=(-.6, -.6, -.4), tilt=16)), (.41, IN), (.60, IN), (.69, TW), (1.10, {**TW, 'pos': (-.05, 1.15, .52)}), (1.17, {**TW, 'pos': (-.09, 1.16, .43)}), (1.29, dict(pos=(-.36, 1.11, -.14), dir=(.05, .16, .98), edge=(.2, -.96, .15), pole=(-.45, -.3, -.8))), (1.42, dict(pos=(-.42, 1.18, .05), dir=(-.12, .62, .77), edge=(-.25, -.76, .60), pole=(-.6, -.6, -.4))), (1.52, dict(pos=(-.52, 1.00, .16), dir=(-.62, -.18, .76), edge=(-.60, -.72, -.35), pole=(-.6, -.6, -.4))), (1.62, dict(pos=(-.50, .90, .08), dir=(-.62, -.62, .48), edge=(-.35, -.55, -.75))), (1.86, S_KEY()), (T, S_KEY())], [(0, 0), (.13, 1), (T, 1)])
    b.arm('l', [(0, S), (.16, SH['front']), (.28, dict(u=(.55, -.35, .76), f=(.05, .35, .93), n=(.90, .15, .0), clav=(12, 8), sp='actor')), (.44, dict(u=(.74, -.52, .42), f=(.10, .20, .97), n=(.97, .0, -.1), clav=(4, 6), sp='actor')), (.70, dict(u=(.70, -.60, .38), f=(.05, .22, .97), n=(.97, .0, -.1), clav=(4, 6), sp='actor')), (1.12, dict(u=(.72, -.62, .30), f=(.10, .30, .94), n=(.95, .05, -.1), clav=(0, 6), sp='actor')), (1.28, SH['front']), (1.52, dict(u=(.62, -.70, .36), f=(-.05, .30, .95), n=(.95, .05, .10), clav=(6, 8), sp='actor')), (1.88, S), (T, S)])
    b.blend(S, smoother(b.ts, 1.64, T)); b.look([(0, 0), (.12, .95), (1.5, .95), (1.9, 0)], tgt=[(0, (0, -.05, 1)), (.5, (0, -.10, 1)), (1.2, (0, -.12, 1)), (1.6, (0, -.40, 1)), (T, (0, -.05, 1))]).wrist_fix()
    b.plan('l', [(-1, .10, *foot('l')), (.26, 9, *foot('l', ST))], .05)
    b.plan('r', [(-1, .92, *foot('r')), (1.52, 9, *foot('r', ST))], .10, air={0: [(1.02, (-.16, .56, .36)), (1.09, (-.10, .845, .66)), (1.155, (-.09, .865, .70)), (1.225, (-.09, .90, 1.02)), (1.32, (-.14, .62, .62)), (1.42, (-.21, .20, .16))]})
    kr = keyed(b.ts, [(0, 0), (.94, 0), (1.09, 1), (1.25, 1), (1.46, 0), (T, 0)])[:, 0]; b.kick = kr; b.grip(); b.legs().shield_clear(); foot_pitch(b, 'r', -62*kr); return b.out(hit=[[.33, .44, 'crit']], sync='riposted', dist=DR, iframes=[0, T], steps=[.26, 1.52], fx=[dict(t=.36, id='impale'), dict(t=.68, id='twist'), dict(t=1.20, id='kick'), dict(t=1.50, id='flick')], swoosh=[.31, 1.46], cancel=1.80)
def foot_pitch(b, t, deg):
    """turn a lifted foot (sole toward the target) without touching the ankle position"""
    P, G = b.fk(); i = IX[f'foot_{t}']; ax = np.tile([1., 0, 0], (b.F, 1)); d = np.radians(deg); _ = P; g = qm(qexp(ax*np.asarray(d)[:, None]), G[:, i]); b.q[:, i] = qm(qi(G[:, PAR[i]]), g)

@clip('riposted', after=('parried', .60))
def riposted():
    """victim: sags open; the thrust folds him over the blade, he claws at it, jerks with the twist; the kick throws him off it onto his back"""
    T = 2.0; A = pose_at(get('parried'), .60); BA = ball_of(A); K = 1.19; sr = Src('Hit_Knockback_RM'); b = Buf('riposted', T, sr, [(0, 0), (K, 0), (K+.09, .055), (K+.18, .125), (K+.29, .205), (K+.39, .285), (K+.47, .35), (K+.58, .46), (K+.68, .58), (T, .74)], 0.)
    fly = smooth(b.ts, K-.02, K+.10); b.root[:, 2] = keyed(b.ts, [(0, 0), (.34, 0), (.42, -.10), (K, -.12), (K+.10, -.30), (K+.39, -1.05), (K+.55, -1.20), (T, -1.25)])[:, 0]
    # hanging on the blade: half standing pose, half the pro folded hit pose
    rel = b.pel[:, 2]-np.interp(b.st*30, np.arange(sr.K), sr.r); stand = A.p; hang = keyed(b.ts, [(0, stand), (.33, stand+[0, .0, .0]), (.41, (-.01, .80, -.17)), (.50, (0, .75, -.13)), (.66, (0, .74, -.12)), (.71, (0, .785, -.17)), (.82, (.01, .73, -.12)), (K-.05, (.01, .72, -.11)), (K+.04, (.0, .76, -.20)), (T, (.0, .76, -.20))]); src = np.stack([b.pel[:, 0], np.minimum(b.pel[:, 1], keyed(b.ts, [(0, .8), (K+.05, .80), (K+.12, .84), (K+.2, .78), (K+.28, .60), (K+.36, .30), (K+.42, .2), (T, .2)])[:, 0]), rel], 1)
    b.pel = hang+(src-hang)*fly[:, None]; b.pel[:, 2] += b.root[:, 2]
    fold = keyed(b.ts, [(0, 0), (.33, 0), (.40, .34), (.50, .48), (.66, .46), (.71, .26), (.84, .54), (K-.03, .62), (K+.06, 1), (T, 1)])[:, 0]; up = [x for x in SK.names if x not in LEG and x != 'root' and not x.endswith('_r') or x == 'pelvis']; b.blend(A, 1-fold, ['pelvis']+SPINE, False); b.blend(A, 1-fly, LEG, False)
    b.bend([(0, (0, 0, 0)), (.34, (0, 0, 0)), (.42, (6, -8, 0)), (.55, (8, -10, 0)), (.71, (10, -20, 2)), (.86, (6, -8, 3)), (K-.02, (5, -4, 3)), (K+.12, (0, 0, 0))])
    b.sword([(0, dict(pos=(-.60, 1.00, -.20), dir=(-.50, -.62, -.60), edge=(-.55, .77, -.35), pole=(-.6, -.5, -.6))), (.34, dict(pos=(-.58, .98, -.18), dir=(-.46, -.66, -.59), edge=(-.55, .74, -.4), pole=(-.6, -.5, -.6))), (.44, dict(pos=(-.50, 1.00, .22), dir=(-.80, -.10, .58), edge=(-.2, -.95, -.2), pole=(-.8, -.3, -.4))), (.60, dict(pos=(-.44, .74, .12), dir=(-.40, -.62, .66), edge=(-.2, -.75, -.6), pole=(-.7, -.4, -.5))), (.72, dict(pos=(-.50, .82, .10), dir=(-.55, -.45, .68), edge=(-.2, -.8, -.5), pole=(-.7, -.4, -.5))), (K-.03, dict(pos=(-.40, .66, .10), dir=(-.32, -.62, .70), edge=(-.2, -.75, -.6), pole=(-.7, -.4, -.5))), (K+.05, b.cap(K+.05)), (K+.09, b.cap(K+.09)), (K+.28, b.cap(K+.28)), (K+.37, dict(pos=(-.62, .34, -.50), dir=(-.36, .02, -.93), edge=(-.93, -.10, .36), pole=(-.3, .9, .3))), (K+.47, dict(pos=(-.70, .055, -.62), dir=(-.42, .0, -.91), edge=(-.91, .0, .42), pole=(-.3, .95, .1))), (K+.53, {**dict(pos=(-.70, .055, -.62), dir=(-.42, .0, -.91), edge=(-.91, .0, .42), pole=(-.3, .95, .1)), 'pos': (-.70, .085, -.62), 'dir': (-.42, .05, -.91)}), (K+.60, dict(pos=(-.70, .055, -.62), dir=(-.42, .0, -.91), edge=(-.91, .0, .42), pole=(-.3, .95, .1))), (T, dict(pos=(-.70, .055, -.62), dir=(-.42, .0, -.91), edge=(-.91, .0, .42), pole=(-.3, .95, .1)))], [(0, 1), (K-.02, 1), (K+.09, 0), (K+.26, 0), (K+.38, 1), (T, 1)])
    b.arm('l', [(0, A), (.34, A), (.42, dict(u=(.55, -.20, .80), f=(.20, .10, .97), n=(.8, -.5, -.1), clav=(10, 8), sp='actor')), (.56, dict(u=(.42, -.66, .62), f=(-.55, .32, .77), n=(.6, .2, .6), clav=(10, 2), sp='actor')), (.72, dict(u=(.44, -.52, .72), f=(-.40, .40, .82), n=(.6, .2, .6), clav=(12, 6), sp='actor')), (.88, dict(u=(.40, -.72, .56), f=(-.58, .22, .78), n=(.6, .2, .6), clav=(10, 0), sp='actor')), (K, dict(u=(.38, -.80, .46), f=(-.52, .05, .85), n=(.7, .2, .5), clav=(8, -2), sp='actor')), (K+.10, 'base'), (K+.30, dict(u=(.80, .25, .20), f=(.10, .62, .78), n=(.45, .70, -.55), clav=(4, 8), sp='actor')), (K+.46, dict(u=(.96, .06, .16), f=(.34, .10, .93), n=(.06, .99, -.08), clav=(-2, 6), sp='actor')), (T, dict(u=(.97, .02, .14), f=(.38, .02, .92), n=(.03, 1., .0), clav=(-2, 6), sp='actor'))], [(0, 1), (K, 1), (K+.12, .1), (K+.30, .9), (K+.42, 1), (T, 1)])
    b.look([(0, .75), (.34, .75), (.40, .1), (.55, .35), (.72, .1), (.9, .3), (K, .2), (K+.05, 0), (T, 0)], tgt=(0, -.38, 1)).wrist_fix()
    b.free = fly; b.plan('l', [(-1, 9, *BA['l'])]); b.plan('r', [(-1, .40, *BA['r']), (.52, 9, BA['r'][0]+.03, BA['r'][1]-.02)], .03); b.grip().legs(); b.floor(K+.25).tip_floor(K); return b.out(sync='riposte', ends='lying_back', fx=[dict(t=.36, id='impale'), dict(t=1.62, id='body_fall')])

@clip('backstab')
def backstab():
    """left arm clamps the shoulder, the blade goes in low and is levered upward, torn out as the shield shoves the body away"""
    T = 2.0; b = Buf('backstab', T); b.blend(S, 1.); b.solved = 1-smooth(b.ts, 0, .02)*(1-smooth(b.ts, T-.3, T)); ST = .14; b.set_root([(0, 0), (.12, .02), (.28, .11), (.42, ST), (T, ST)]); b.pel[:, 2] += b.root[:, 2]
    b.move([(0, (0, 0, 0)), (.17, (-.02, -.06, -.06)), (.25, (-.02, -.10, -.05)), (.36, (-.02, -.13, .02)), (.44, (-.04, -.13, .04)), (.58, (-.05, -.08, .045)), (.96, (-.05, -.085, .03)), (1.06, (-.04, -.11, .05)), (1.18, (.0, -.08, .03)), (1.34, (-.01, -.07, -.01)), (T, (0, 0, 0))])
    b.add('pelvis', [(0, (0, 0, 0)), (.24, (-16, 3, 0)), (.37, (18, 8, 0)), (.58, (24, 4, 0)), (1.02, (22, 5, 0)), (1.18, (-14, 5, 0)), (1.36, (-14, 4, 0)), (1.8, (0, 0, 0))]); b.bend([(0, (0, 0, 0)), (.24, (-20, 7, 0)), (.37, (8, 14, 4)), (.46, (14, 13, 7)), (.60, (14, 7, 8)), (.96, (13, 8, 8)), (1.06, (16, 11, 6)), (1.18, (-24, 8, 2)), (1.40, (-20, 6, 2)), (1.8, (0, 0, 0))])
    IN = dict(pos=(-.085, 1.00, .46), dir=(.03, .24, .97), edge=(-.05, -.97, .24), pole=(-.68, -.48, -.55), tilt=22); UP = {**IN, 'pos': (-.07, 1.07, .50), 'dir': (.02, .36, .93), 'edge': (.25, -.90, .35)}
    b.sword([(0, S_KEY()), (.13, dict(pos=(-.38, .94, -.14), dir=(-.04, -.05, 1.), edge=(-.05, -.99, -.05))), (.25, dict(pos=(-.33, .96, -.26), dir=(.10, .16, .98), edge=(-.1, -.98, .16), pole=(-.45, -.25, -.85), tilt=6), 1), (.33, dict(pos=(-.215, .97, .11), dir=(.05, .20, .98), edge=(-.1, -.97, .2), pole=(-.6, -.5, -.6), tilt=12)), (.41, IN), (.56, UP), (.98, {**UP, 'pos': (-.075, 1.055, .49)}), (1.05, {**UP, 'pos': (-.08, 1.06, .50)}), (1.18, dict(pos=(-.36, 1.04, -.22), dir=(.0, .20, .98), edge=(-.4, -.88, .2), pole=(-.45, -.3, -.8))), (1.32, dict(pos=(-.44, 1.10, .02), dir=(-.25, .45, .86), edge=(-.55, -.72, .4), pole=(-.6, -.6, -.4))), (1.42, dict(pos=(-.53, .98, .12), dir=(-.68, -.10, .72), edge=(-.40, -.85, -.4), pole=(-.6, -.6, -.4))), (1.53, dict(pos=(-.50, .89, .06), dir=(-.62, -.60, .50), edge=(-.35, -.55, -.75))), (1.80, S_KEY()), (T, S_KEY())], [(0, 0), (.13, 1), (T, 1)])
    b.arm('l', [(0, S), (.20, dict(u=(.42, -.30, .86), f=(-.10, .42, .90), n=(.92, .15, .1), clav=(14, 12), sp='actor')), (.38, dict(u=(.46, -.40, .79), f=(-.28, .45, .85), n=(.85, .1, .3), clav=(12, 12), sp='actor')), (1.02, dict(u=(.46, -.44, .77), f=(-.28, .42, .86), n=(.85, .1, .3), clav=(12, 12), sp='actor')), (1.12, dict(u=(.34, -.40, .85), f=(-.40, .16, .90), n=(.75, .1, .5), clav=(18, 8), sp='actor')), (1.20, dict(u=(.28, -.26, .92), f=(-.34, .10, .93), n=(.75, .1, .5), clav=(22, 8), sp='actor')), (1.40, SH['front']), (1.82, S), (T, S)])
    b.blend(S, smoother(b.ts, 1.58, T)); b.look([(0, 0), (.12, .95), (1.5, .95), (1.9, 0)], tgt=[(0, (0, -.05, 1)), (.5, (0, -.08, 1)), (1.2, (0, -.15, 1)), (1.55, (0, -.55, 1)), (T, (0, -.05, 1))]).wrist_fix()
    b.plan('l', [(-1, .10, *foot('l')), (.26, 9, *foot('l', ST))], .05); b.plan('r', [(-1, 1.36, *foot('r')), (1.54, 9, *foot('r', ST))], .04); b.grip().legs(); return b.out(hit=[[.33, .44, 'crit']], sync='backstabbed', dist=DB, iframes=[0, T], steps=[.26, 1.54], fx=[dict(t=.36, id='impale'), dict(t=.56, id='twist'), dict(t=1.12, id='tear_out'), dict(t=1.40, id='flick')], swoosh=[.31, 1.38], cancel=1.72)

@clip('backstabbed')
def backstabbed():
    """victim: arches over the blade, lifted to his toes, arms flung back; when it is torn out he staggers a step, drops to his knees and pitches onto his face"""
    T = 2.0; b = Buf('backstabbed', T); b.blend(S, 1.); b.solved = 1-smooth(b.ts, 0, .02); tr = np.sin(2*np.pi*b.ts*7)*smooth(b.ts, .5, .6)*(1-smooth(b.ts, .95, 1.05))
    b.set_root([(0, 0), (.34, 0), (.45, .06), (1.05, .08), (1.24, .25), (1.45, .50), (1.57, .62), (1.70, .92), (1.80, 1.12), (T, 1.17)]); b.pel[:, 2] += b.root[:, 2]
    b.pel += keyed(b.ts, [(0, (0, 0, 0)), (.33, (0, -.01, -.01)), (.42, (.0, .02, .13)), (.56, (.0, .055, .17)), (.98, (.0, .04, .16)), (1.12, (.01, -.02, .12)), (1.26, (.02, -.12, .10)), (1.40, (.02, -.30, .06)), (1.49, (.02, -.395, .03)), (1.57, (.02, -.41, .04)), (1.70, (.01, -.56, .02)), (1.80, (.0, -.735, .0)), (1.86, (0, -.715, .0)), (1.93, (0, -.74, 0)), (T, (0, -.74, 0))])+np.outer(tr, (.002, .003, 0))
    b.add('pelvis', [(0, (0, 0, 0)), (.33, (2, 2, 0)), (.42, (8, -8, 0)), (.58, (10, -10, 0)), (.98, (8, -8, 0)), (1.12, (4, 6, 0)), (1.28, (2, 14, 0)), (1.46, (4, 8, 0)), (1.56, (6, 20, 0)), (1.68, (8, 52, 2)), (1.80, (10, 83, 3)), (T, (10, 84, 3))])
    b.bend(list(zip(b.ts, keyed(b.ts, [(0, (0, 0, 0)), (.33, (0, 3, 0)), (.41, (6, -15, 0)), (.57, (8, -23, -4)), (.98, (5, -17, -4)), (1.10, (0, 6, 0)), (1.26, (0, 20, 0)), (1.46, (2, 4, 0)), (1.54, (4, 24, 0)), (1.68, (4, 8, 0)), (1.80, (4, -7, 0)), (1.88, (4, 0, 0)), (T, (4, -1, 0))])+np.outer(tr, (.6, -1.2, .5)))))
    b.sword([(0, S_KEY()), (.33, S_KEY()), (.43, dict(pos=(-.56, 1.12, -.12), dir=(-.72, .05, .69), edge=(-.1, -.98, .1), pole=(-.7, -.4, -.6))), (.60, dict(pos=(-.60, 1.10, -.16), dir=(-.82, -.22, .53), edge=(-.2, -.95, -.2), pole=(-.7, -.4, -.6))), (.98, dict(pos=(-.56, 1.02, -.12), dir=(-.72, -.40, .56), edge=(-.2, -.88, -.4), pole=(-.7, -.4, -.6))), (1.22, dict(pos=(-.42, .86, .22), dir=(-.40, -.40, .82), edge=(-.1, -.90, -.4), pole=(-.7, -.4, -.5))), (1.46, dict(pos=(-.42, .58, .30), dir=(-.48, -.30, .82), edge=(-.1, -.94, -.3), pole=(-.75, -.2, -.6))), (1.66, dict(pos=(-.42, .34, .62), dir=(-.62, -.10, .78), edge=(-.1, -.98, -.1), pole=(-.9, .1, -.3))), (1.80, dict(pos=(-.43, .075, .72), dir=(-.62, .0, .78), edge=(-.78, .0, -.62), pole=(-.95, .2, -.1))), (T, dict(pos=(-.43, .07, .72), dir=(-.62, .0, .78), edge=(-.78, .0, -.62), pole=(-.95, .2, -.1)))], [(0, 0), (.30, 0), (.42, 1), (T, 1)])
    b.arm('l', [(0, S), (.33, S), (.43, dict(u=(.78, -.30, -.45), f=(.55, .45, .40), n=(.5, -.7, -.2), clav=(-14, 12), sp='actor')), (.60, dict(u=(.80, -.22, -.52), f=(.50, .62, .30), n=(.55, -.6, -.2), clav=(-18, 14), sp='actor')), (.98, dict(u=(.75, -.48, -.40), f=(.50, .25, .60), n=(.7, -.5, -.3), clav=(-14, 8), sp='actor')), (1.24, dict(u=(.40, -.80, .42), f=(-.05, -.25, .96), n=(.95, .1, .0), clav=(4, 0), sp='actor')), (1.46, dict(u=(.38, -.82, .40), f=(-.05, -.60, .80), n=(.95, .1, .0), clav=(4, 0), sp='actor')), (1.62, dict(u=(.52, -.42, .74), f=(-.05, -.50, .86), n=(.95, .2, .1), clav=(10, 6), sp='actor')), (1.72, dict(u=(.82, -.10, .56), f=(-.10, -.12, .98), n=(.50, .85, .1), clav=(8, 8), sp='actor')), (1.80, dict(u=(.96, .04, .28), f=(.26, -.01, .97), n=(.03, 1., .02), clav=(4, 8), sp='actor')), (T, dict(u=(.97, .04, .24), f=(.28, -.01, .96), n=(.03, 1., .02), clav=(4, 8), sp='actor'))])
    b.look([(0, 0), (.3, 0), (.42, .8), (.98, .8), (1.15, .6), (1.5, .7), (1.68, .6), (1.84, .9), (T, .9)], tgt=[(0, (0, 0, 1)), (.42, (.1, .55, 1)), (.98, (.05, .45, 1)), (1.2, (0, -.6, 1)), (1.5, (0, -.35, 1)), (1.66, (.1, -.5, 1)), (1.84, (.85, -.42, .45)), (T, (.85, -.42, .45))], yaw=70, pitch=(-50, 40)).wrist_fix()
    b.plan('l', [(-1, 9, *foot('l'))], rot=[(0, (6, 0)), (.33, (6, 0)), (.45, (6, 24)), (.58, (6, 38)), (.98, (6, 34)), (1.12, (8, 10)), (1.30, (8, 38)), (1.48, (8, 62)), (1.80, (10, 84)), (T, (10, 84))]); b.plan('r', [(-1, 1.06, *foot('r')), (1.22, 9, SB['r'][0]+.02, SB['l'][1]+.02)], .05, rot=[(0, (-40, 0)), (.33, (-38, 0)), (.45, (-30, 24)), (.58, (-28, 40)), (.98, (-28, 34)), (1.12, (-20, 30)), (1.22, (-12, 4)), (1.34, (-12, 38)), (1.48, (-14, 62)), (1.80, (-20, 84)), (T, (-20, 84))])
    b.grip().legs(); b.floor(1.6).tip_floor(1.5); return b.out(sync='backstab', ends='lying_front', fx=[dict(t=.36, id='impale'), dict(t=1.48, id='knees'), dict(t=1.80, id='body_fall')])

@clip('getup_front', after=('backstabbed', 2.0))
def getup_front():
    """extra: from the face-down end of `backstabbed` - palms under, up to one knee, leans on the thigh, stands into the stance"""
    T = 1.9; A = pose_at(get('backstabbed'), 2.0); BA = ball_of(A); b = Buf('getup_front', T); b.blend(A, 1.); sb = b.solved; ZL = BA['l'][1]; E = ZL+.62-SB['l'][1]
    P_ = lambda y, z, x=0.: (x, y, z); b.set_root([(0, 0), (.30, -.02), (.70, -.42), (1.15, E+.04), (1.5, E), (T, E)]); kn = ZL+.36
    b.pel = keyed(b.ts, [(0, A.p), (.18, (A.p[0], A.p[1]+.02, A.p[2]-.04)), (.42, P_(.36, kn+.10)), (.62, P_(.50, kn-.06)), (.78, P_(.49, kn-.06)), (.98, P_(.56, kn+.10)), (1.22, P_(.74, kn+.20)), (1.48, P_(.83, E-.05)), (T, S.p+[0, 0, E])])
    st = 1-smooth(b.ts, .10, .55); g = qe(keyed(b.ts, [(0, (0, 60, 0)), (.42, (6, 58, 0)), (.64, (4, 24, 0)), (.80, (0, 18, 0)), (1.0, (-6, 34, 0)), (1.25, (-10, 26, 0)), (1.55, (-14, 6, 0)), (T, (-14, 4, 0))])); b.q[:, IX['pelvis']] = qs(qm(qi(b.q[:, 0]), qm(g, np.tile(Q0r[IX['pelvis']], (b.F, 1)))), b.q[:, IX['pelvis']], st); b.blend(S, smoother(b.ts, .15, .70), SPINE, False)
    b.bend([(0, (0, 0, 0)), (.20, (0, -10, 0)), (.42, (0, 8, 0)), (.66, (0, 14, 0)), (.98, (-4, 20, 0)), (1.25, (-2, 14, 0)), (1.6, (0, 0, 0))])
    b.sword([(0, b.cap(0)), (.22, dict(pos=(-.36, .10, .46-.02), dir=(-.62, .0, .78), edge=(-.78, .0, -.62), pole=(-.8, .4, -.4))), (.50, dict(pos=(-.38, .16, -.02+.28), dir=(-.45, .02, .89), edge=(-.1, -.99, .0), pole=(-.8, .1, -.6))), (.76, dict(pos=(-.42, .52, .10+.10), dir=(-.25, -.35, .90), edge=(0, -.93, -.36), pole=(-.6, -.4, -.7))), (1.10, dict(pos=(-.42, .72, .12), dir=(-.22, -.45, .87), edge=(0, -.88, -.45), pole=(-.6, -.5, -.6))), (1.55, S_KEY()), (T, S_KEY())], [(0, 0), (.24, 1), (T, 1)])
    b.arm('l', [(0, A), (.20, dict(u=(.98, -.05, .20), f=(.48, .02, .88), n=(.03, 1., .0), clav=(-2, 8), sp='actor')), (.34, dict(u=(.95, -.25, .18), f=(.50, .02, .86), n=(.30, .95, .0), clav=(-2, 8), sp='actor')), (.48, dict(u=(.84, -.50, .20), f=(.34, .06, .94), n=(.86, .42, -.28), clav=(-2, 8), sp='actor')), (.66, dict(u=(.62, -.74, .26), f=(.10, .06, .99), n=(.96, .26, -.1), clav=(0, 5), sp='actor')), (1.0, dict(u=(.32, -.86, .40), f=(-.12, -.40, .90), n=(.95, .1, .1), clav=(4, 0), sp='actor')), (1.5, S), (T, S)])
    b.blend(S, smoother(b.ts, 1.30, T)); b.solved = smooth(b.ts, 1.4, T); b.look([(0, .9), (.2, .5), (.6, .6), (1.3, .8), (1.8, 0)], tgt=[(0, (.85, -.42, .45)), (.35, (.2, -.6, 1)), (.8, (0, -.35, 1)), (1.2, (0, -.05, 1))], yaw=70, pitch=(-50, 40)).wrist_fix()
    b.plan('l', [(-1, .78, *BA['l']), (1.02, 9, *foot('l', E))], .10, rot=[(0, (10, 84)), (.4, (8, 66)), (.66, (6, 60)), (.80, (6, 55)), (1.0, (6, -4)), (1.08, (6, 0)), (T, (6, 0))]); b.plan('r', [(-1, 1.22, *BA['r']), (1.44, 9, *foot('r', E))], .06, rot=[(0, (-20, 84)), (.4, (-16, 66)), (.66, (-14, 62)), (1.05, (-22, 56)), (1.24, (-34, 30)), (1.44, (-40, 2)), (T, (-40, 0))])
    b.grip().legs().shield_clear(); b.blend(A, 1-smooth(b.ts, 0, .26)); return b.out(steps=[1.02, 1.44], cancel=1.55)

# ---------- driver ----------
def build(name):
    c = CLIPS[name](); af = META[name].get('after'); c.report['start'] = pose_err(c, 0, pose_at(get(af[0]), af[1]) if af else S); c.report['end'] = pose_err(c, c.frames-1, S); b = c.buf; del c.buf; c.down = getattr(b, 'foot_down', None); pickle.dump(c, open(f'{CACHE}/{name}.pkl', 'wb')); print(name, json.dumps(c.report)); return c
def get(name): return pickle.load(open(f'{CACHE}/{name}.pkl', 'rb'))
def names(pats): return [n for n in CLIPS if any(fnmatch.fnmatch(n, p) for p in pats)] or sys.exit('no such clip')
def fresh(name):
    """cache is newer than the scripts and the stance it was solved against"""
    p = f'{CACHE}/{name}.pkl'; dep = [__file__, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim_ls_kit.py'), os.path.join(GAME, 'anim', 'loco.glb')]; return os.path.exists(p) and all(os.path.getmtime(p) > os.path.getmtime(d) for d in dep if os.path.exists(d))
def py(o):
    if isinstance(o, dict): return {k: py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)): return [py(x) for x in o]
    if isinstance(o, (bool, np.bool_)): return bool(o)
    if isinstance(o, (float, np.floating)): return round(float(o), 3)
    return int(o) if isinstance(o, np.integer) else o
def audit(c):
    """events against the motion: every weapon hit window must be fast, everything outside it (one-shots) slow; events inside the clip"""
    tp, v = tipv(c); t = np.arange(c.frames)/c.fps; bad = []; ev = dict(c.events or {})
    for h in ev.get('hit', []):
        if h[2] != 'weapon': continue
        w = v[(t >= h[0]-1e-6)&(t <= h[1]+1e-6)]; bad += [f'hit {h[:2]} peak only {w.max():.0f} m/s'] if w.max() < 18 else []; bad += [f'hit {h[:2]} starts at {w[0]:.0f} / ends at {w[-1]:.0f} m/s'] if max(w[0], w[-1]) > .75*w.max() else []
    if ev.get('hit') and any(h[2] == 'weapon' for h in ev['hit']):
        out = np.ones(len(t), bool)
        for h in ev['hit']: out &= ~((t >= h[0]-.02)&(t <= h[1]+.02))
        k = int((v*out).argmax()); pk = max(v[(t >= h[0])&(t <= h[1])].max() for h in ev['hit']); bad += [f'{v[k]:.0f} m/s outside a hit window @{t[k]:.2f}'] if v[k] > .6*pk else []
    for k in ('combo', 'steps', 'swoosh', 'hyper', 'iframes', 'open', 'parry'):
        x = np.ravel(ev.get(k, [])); bad += [f'{k} outside clip'] if len(x) and (x.max() > c.length+.02 or x.min() < 0) else []
    return bad
def export():
    cs = [get(n) for n in CLIPS]; J = {}
    for c in cs:
        r = c.pos['root']; m = META[c.name]; J[c.name] = py({'len': c.length, 'loop': bool(c.loop), 'root': [r[-1, 0]-r[0, 0], r[-1, 2]-r[0, 2]], **dict(c.events or {})}); J[c.name].update({'after': [m['after'][0], m['after'][1]]} if 'after' in m else {}); b = audit(c); print(f'{c.name:14s} {c.length:.2f}s', 'OK' if not b else b)
    d = f'{GAME}/anim'; os.makedirs(d, exist_ok=True); t = f'{d}/ls_{os.getpid()}.glb'; save_anims(t, SK, cs); os.replace(t, f'{d}/ls.glb'); t = f'{d}/ls_{os.getpid()}.json'; open(t, 'w', encoding='utf8').write('{\n'+',\n'.join(json.dumps(k)+': '+json.dumps(v) for k, v in J.items())+'\n}\n'); os.replace(t, f'{d}/ls.json')
    back = {k.replace('-loop', ''): v for k, v in load_clips(f'{d}/ls.glb', SK, 60).items()}; w = 0.
    for c in cs:
        b = back[c.name]; n = min(c.frames, b.frames); assert abs(b.length-c.length) < .02, (c.name, b.length, c.length); w = max(w, float(np.degrees(np.linalg.norm(qlog(qm(qi(c.rot[:n]), b.rot[:n])), axis=-1)).max()))
    print(f'{len(cs)} clips, {os.path.getsize(d+"/ls.glb")/1e6:.2f} MB, reload error {w:.3f} deg')
PAIRS = {'riposte': ('riposted', DR, 180), 'backstab': ('backstabbed', DB, 0)}
if __name__ == '__main__':
    a = sys.argv[1:]; cmd = a.pop(0)
    if cmd == 'solve':
        for n in names(a or ['*']): build(n)
    elif cmd == 'build':
        for n in CLIPS:
            if '-f' in a or not fresh(n) or ('after' in META[n] and os.path.getmtime(f'{CACHE}/{n}.pkl') < os.path.getmtime(f"{CACHE}/{META[n]['after'][0]}.pkl")): build(n)
        export()
    elif cmd == 'export': export()
    elif cmd == 'sheet':
        o = {}; out = a.pop(0); nm = []
        while a:
            x = a.pop(0)
            if x.startswith('-'): o[x[1]] = a.pop(0)
            else: nm.append(x)
        T = [float(x) for x in o['t'].split(',')] if 't' in o else None; ch = o.get('c')
        rows = [[Actor(get(n), char=ch)]+([Actor(get(PAIRS[n][0]), z=PAIRS[n][1], yaw=PAIRS[n][2], char=ch, shield=None)] if n in PAIRS and 'd' in o else []) for n in names(nm)]
        show(rows, out if '/' in out else OUT+'/'+out, views=o.get('v', 'q,side,front,qb').split(','), n=int(o.get('n', 12)), size=int(o.get('s', 230)), times=T, half=float(o.get('z', 1.25)))
