"""Cursed Vigilant: a disciplined executioner. Economy, stillness, then the whole halberd. Two hands on the shaft: right hand leads near the head, left hand drives the butt."""
from anim_enemy_kit import *
import anim_enemy_kit as K
U = {k: common(v) for k, v in ual().items()}; SC = 2.05/1.82
_J = json.load(open(f'{ROOT}/game/weapons/weapons.json')) if os.path.exists(f'{ROOT}/game/weapons/weapons.json') else {}
OY = _J['halberd']['offhand_y']/SC if 'halberd' in _J else -.45; BL = _J['halberd']['trail']['tip_y']/SC if 'halberd' in _J else 1.15
SH = lambda **k: {**dict(weapon=wpath('halberd', 'halberd'), blade=BL, half=1.35), **k}
CLIPS = {}
def clip(f): CLIPS[f.__name__] = f; return f
_memo = {}
def get(n):
    if n not in _memo: K.TIP[0] = BL; c = CLIPS[n](); _memo[n] = c if c.loop else bookend(c, get('idle'), .12, 0 if n == 'death' else .35)
    return _memo[n]
S0 = -OY                                     # distance between the hands on the shaft
CARRY = (.12, -.35, .27, -66, 60, 44)        # port arms: butt before the left hip, blade high over the right shoulder, edge to the enemy (see pole())
FL, FR = (.14, .25, 10), (-.18, -.25, -50)
pole = lambda r, keys, yaw=None: pole_path(r, keys, S0, yaw)     # steered by the left hand, see the kit
alt = lambda t, x, y, z, az, el, roll, *k: (t, x, y, z, az+180, 180-el, roll-180, *k)    # the same pose written "over the top" (el > 90), for paths that end in an overhead
def carry_polar():
    """the guard as a polar() key (right hand first), for the moments the left hand is off the shaft"""
    x, y, z, az, el, roll = CARRY; a, e = np.radians(az-SY), np.radians(el); d = np.array([np.sin(a)*np.cos(e), np.sin(e), np.cos(a)*np.cos(e)]); h = np.array([x, y, z])+d*S0; return float(np.degrees(np.arctan2(h[0], h[2]))), float(np.hypot(h[0], h[2])), float(h[1]), az-SY, el, roll
def stance(r, k=1.):
    r.feet(FL, FR); r.D = {n: (I1(r.F) if not isinstance(d, tuple) else d) for n, d in r.D.items()}; r.pp = np.tile([-.02, .842, -.02], (r.F, 1)); r.pelvis(rot=(-16, 3, 0)); r.spine((-8, 4, 0)); r.head((22, -3, 0)); return r
SY = -23.                                    # chest heading in the stance
@clip
def idle():
    r = Rig.still(U['Idle_Loop'], 4., 0, 'idle', True); stance(r); t = r.ts; w = 2*np.pi/4; b = np.sin(w*t); b2 = np.sin(w*t-.7); z = 0*t
    r.pelvis(d=np.stack([.008*np.sin(w*t+1), .006*b, .004*b2], 1), rot=np.stack([1.0*b2, .5*b, z], 1)); r.spine(np.stack([1.2*b2, -1.6*b, .4*b2], 1)); r.head(np.stack([-2*b2, 1.4*b, 1.5*np.sin(w*t+2)], 1)); r.clav('r', np.stack([z, z, -1.5*b], 1)); r.clav('l', np.stack([z, z, 1.5*b], 1))
    p, q, _ = pole(r, [(0, *CARRY), (4., *CARRY)]); r.weapon((p+np.stack([z, .006*b2, z], 1), E3(np.stack([1.2*b2, 1.5*np.sin(w*t-1.2), .8*b], 1))*q), oy=OY); return r.clip()
def stand(name, dur, loop=False): r = Rig.still(get('idle'), dur, 0, name, loop); r.heels = True; return r
def upper_on(gait, key=None, yaw=-22., sway=1., bob=1., crouch=.0, spine=(0, 4, 0), name='x', n=1):
    """trained march: the gait drives hips and legs, chest squared over the shaft, the halberd rides quietly"""
    r = Rig(gait, name); r.loop = True; t = r.ts; w = 2*np.pi/t[-1]*n
    for b in DESC['spine_01']:
        if not isinstance(r.D[b], tuple): r.D[b] = powr(r.D['pelvis'], .35)
    r.pelvis(d=(0, -crouch, 0)); r.spine((yaw*.7+0, spine[1], spine[2])); r.spine(np.stack([4*sway*np.sin(w*t+.5), 1.5*np.sin(2*w*t), -1.5*np.sin(w*t)], 1)); r.look(1., 0, 3.); return r
@clip
def walk():
    c = retime(U['Walk_Formal_Loop'], [(0, 0), (1.4, 1.3333)]); c.loop = True; r = upper_on(c, crouch=.03, name='walk'); t = r.ts; w = 2*np.pi/t[-1]; z = 0*t
    p, q, _ = pole(r, [(0, *CARRY), (t[-1], *CARRY)], yaw=SY); r.weapon((p+np.stack([.008*np.sin(w*t), .03+.010*np.sin(2*w*t-.8), .045+z], 1), E3(np.stack([1.5*np.sin(w*t), 2.2*np.sin(2*w*t-1.2), 1.2*np.sin(w*t)], 1))*q), oy=OY); return r.clip()
@clip
def walk_b():
    f = U['Walk_Formal_Loop']; c = sample(f, np.linspace(f.frames-1, 0, 85)); c.loop = True; r = upper_on(c, crouch=.045, name='walk_b', spine=(0, 1, 0)); redirect(r, 0, .8, 0, .01); t = r.ts; w = 2*np.pi/t[-1]; z = 0*t
    p, q, _ = pole(r, [(0, *CARRY), (t[-1], *CARRY)], yaw=SY); r.weapon((p+np.stack([.006*np.sin(w*t), .010*np.sin(2*w*t-.8), z], 1), E3(np.stack([1.5*np.sin(w*t), 6+2.2*np.sin(2*w*t-1.2), z], 1))*q), oy=OY); return r.clip()
def _strafe(sg, n):
    c = retime(U['Walk_Formal_Loop'], [(0, 0), (1.3, 1.3333)]); c.loop = True; r = upper_on(c, crouch=.05, name=n, yaw=-22); redirect(r, 90*sg, .62, 20*sg if sg > 0 else -30, .06, 1.); r.look(1., 0, 3.); t = r.ts; w = 2*np.pi/t[-1]; z = 0*t
    p, q, _ = pole(r, [(0, *CARRY), (t[-1], *CARRY)], yaw=SY); r.weapon((p+np.stack([z, .010*np.sin(2*w*t-.8), z], 1), E3(np.stack([1.5*np.sin(w*t), 2*np.sin(2*w*t-1.2), 1.5*np.sin(w*t)], 1))*q), oy=OY); return r.clip()
@clip
def strafe_l(): return _strafe(1, 'strafe_l')
@clip
def strafe_r(): return _strafe(-1, 'strafe_r')
TRAIL = (-64, .40, -.25, -150, -6, 40)      # shaft along the right hip, head dragging behind
@clip
def run():
    c = retime(U['Jog_Fwd_Loop'], [(0, 0), (.86, .9333)]); c.loop = True; r = Rig(c, 'run'); r.loop = True; t = r.ts; w = 2*np.pi/t[-1]; z = 0*t; redirect(r, 0, .66, 0, .02)
    for b in DESC['spine_01']: r.D[b] = powr(r.D['pelvis'], .5)
    r.pelvis(d=(0, -.02, 0), rot=np.stack([-12+z, 5+z, z], 1)); r.spine(np.stack([-20+6*np.sin(w*t+.5), 13+2*np.sin(2*w*t), -2*np.sin(w*t)], 1)); r.look(1., 0, 6.)
    p, q = r.polar([(0, *TRAIL), (t[-1], *TRAIL)], yaw=-32.); r.weapon((p+np.stack([.02*np.sin(w*t), .022*np.sin(2*w*t-.6), .03*np.sin(w*t)], 1), E3(np.stack([4*np.sin(w*t), 3*np.sin(2*w*t-1), z], 1))*q), oy=OY); return r.clip()

V = 21.   # blade speed cap (m/s, canonical body): a heavy pole weapon
@clip
def a_sweep():
    """coil, stillness, then one wide reaping cut right to left. the left hand hauls the butt back to the left hip while the right hand is thrown forward"""
    r = stand('a_sweep', 2.35); r.move([(0, (0, 0)), (.45, (0, -.07)), (.86, (0, -.09), 's'), (1.12, (.01, .25)), (1.32, (.01, .33)), (1.72, (0, .50)), (2.35, (0, .60))])
    r.step('l', [(.84, 1.05, .05, .42, .07, 16), (1.92, 2.14, -.05, .18, .03, -16)]); r.step('r', [(.10, .38, -.03, -.04, .03, -14), (1.19, 1.56, .03, .64, .06, 14)])
    r.pelvis(d=[(0, (0, 0, 0)), (.45, (-.05, -.06, -.06)), (.86, (-.055, -.075, -.07), 's'), (1.10, (.02, -.12, .08)), (1.3, (.05, -.13, .06)), (1.6, (.03, -.08, 0)), (2.35, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.42, (-40, 2, 3)), (.86, (-46, 3, 4), 's'), (1.05, (18, 8, -2)), (1.20, (52, 8, -5)), (1.34, (60, 7, -5)), (1.55, (54, 4, -4)), (2.35, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.46, (-34, 4, 3)), (.88, (-40, 6, 5), 's'), (1.09, (-2, 14, 0)), (1.24, (38, 11, -6)), (1.38, (46, 8, -7)), (1.56, (40, 5, -6)), (1.9, (12, 2, -2)), (2.35, (0, 0, 0))]); r.look(np.interp(r.ts, [0, .2, 1.0, 1.25, 1.7, 2.35], [.0, .9, .9, .7, .8, 0]))
    p, q, oy = pole(r, [(0, *CARRY), (.22, .22, -.26, .34, -92, 36, 56), (.45, .36, -.18, .28, -146, 13, 84), (.88, .40, -.16, .25, -160, 9, 88, 's'), (1.00, .38, -.20, .27, -138, 5, 90), (1.10, .32, -.26, .28, -62, -4, 92), (1.18, .29, -.28, .25, -4, -4, 90), (1.27, .29, -.28, .20, 34, 0, 82), (1.38, .30, -.26, .18, 50, 5, 70), (1.56, .33, -.24, .23, 46, 12, 52), (1.76, .32, -.26, .29, 8, 28, 46), (1.96, .22, -.31, .30, -34, 46, 44), (2.35, *CARRY)])
    r.weapon((p, q), oy=oy, floor=(BL, .05)); r.wrists(); return finish(r, BL, V, keep=[(.95, 1.5)], hyper=[.80, 1.30], cancel=1.95, steps=[1.05, 1.56], track=[[0, .86, 200], [.86, 1.02, 60]])
@clip
def a_slam():
    """the execution: raised, held far too long, dropped. the right shoulder drives through, the butt passes the left hip; the axe bites and has to be wrenched free"""
    r = stand('a_slam', 2.95); r.move([(0, (0, 0)), (.5, (0, -.10)), (1.16, (0, -.12), 's'), (1.42, (0, .26)), (1.9, (0, .27)), (2.45, (0, .42)), (2.95, (0, .48))])
    r.step('l', [(.06, .34, 0, -.10, .03), (1.12, 1.34, .03, .46, .10), (2.56, 2.76, -.03, .12, .03)]); r.step('r', [(2.12, 2.44, 0, .48, .06)])
    r.pelvis(d=[(0, (0, 0, 0)), (.5, (-.03, .035, -.06)), (.92, (-.03, .02, -.06)), (1.12, (-.035, .045, -.08), 's'), (1.36, (.03, -.20, .10)), (1.46, (.03, -.235, .10), 's'), (1.9, (.02, -.22, .08)), (2.2, (0, -.10, -.02)), (2.95, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.5, (-4, -8, 0)), (1.12, (-8, -11, 0), 's'), (1.32, (32, 16, 0)), (1.46, (40, 20, 0), 's'), (1.9, (38, 18, 0)), (2.25, (14, 4, 0)), (2.95, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.52, (6, -14, 0)), (.92, (6, -12, 0)), (1.14, (2, -20, 0), 's'), (1.36, (28, 24, 0)), (1.48, (36, 30, 0), 's'), (1.92, (34, 27, 0)), (2.12, (18, 4, 0)), (2.5, (4, 0, 0)), (2.95, (0, 0, 0))]); t = r.ts; r.look(np.interp(t, [0, .2, 1.2, 1.36, 1.9, 2.95], [0, .9, .9, .6, .6, 0])); r.spine(rattle(t, [(1.44, 3)], 1, 8, 8))
    p, q, oy = pole(r, [(0, *CARRY), (.24, .10, -.14, .37, -40, 80, 22), (.52, .02, .16, .41, 2, 120, 0), (.92, .02, .155, .41, 2, 118, 0), (1.14, .02, .19, .42, 4, 131, 0, 's'), (1.24, .09, .13, .43, 3, 98, 0), (1.32, .23, -.03, .40, 0, 42, 0), (1.40, .31, -.19, .31, -3, -14, 0), (1.47, .32, -.22, .28, -4, -24, 0, 's'), (1.92, .32, -.22, .28, -4, -23, 0), (2.03, .31, -.24, .30, -6, -2, 6), (2.35, .22, -.31, .30, -32, 38, 30), (2.95, *CARRY)])
    r.weapon((p, q), oy=oy, floor=(.86, .235)); r.wrists(); return finish(r, BL, V, keep=[(1.15, 1.55)], hyper=[1.0, 1.6], cancel=2.45, steps=[1.34, 2.44], fx=[dict(t=1.44, id='slam')], track=[[0, 1.12, 160]])
@clip
def a_thrust():
    """turns side on, levels the point at the throat and draws it back slowly... the lunge comes late. the shaft stays along the front of the cuirass all the way"""
    r = stand('a_thrust', 2.45); r.move([(0, (0, 0)), (.38, (0, -.12)), (1.13, (0, -.20), 's'), (1.29, (0, .52)), (1.60, (0, .60)), (2.0, (0, .84)), (2.45, (0, 1.05))])
    r.step('l', [(.06, .32, .0, -.55, .05, 40), (1.20, 1.42, .0, .42, .03, -10), (1.72, 2.08, .0, 1.18, .08, -30)]); r.step('r', [(.18, .42, .04, .20, .04, 40), (1.11, 1.28, .02, .95, .09, 4), (2.06, 2.28, -.06, -.10, .03, -44)])
    r.pelvis(d=[(0, (0, 0, 0)), (.40, (-.04, -.09, -.05)), (1.13, (-.05, -.145, -.12), 's'), (1.28, (-.10, -.19, .10)), (1.55, (-.10, -.19, .10)), (1.9, (-.03, -.08, 0)), (2.45, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.40, (70, 2, 0)), (1.12, (76, 0, 0), 's'), (1.28, (58, 10, 0)), (1.56, (56, 10, 0)), (1.95, (22, 3, 0)), (2.45, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.42, (22, 2, 0)), (1.12, (28, -4, 0), 's'), (1.31, (10, 14, 0)), (1.56, (10, 14, 0)), (1.95, (4, 4, 0)), (2.45, (0, 0, 0))]); t = r.ts; r.look(np.interp(t, [0, .2, 1.6, 2.45], [0, 1, 1, 0]))
    p, q, oy = pole(r, [(0, *CARRY), (.11, .20, -.29, .33, -44, 46, 38), (.21, .28, -.25, .33, -20, 24, 40), (.42, .37, -.23, .28, -4, 3, 50), (1.12, .43, -.20, .235, -4, 4, 56, 's'), (1.21, .36, -.22, .24, -5, 3, 50), (1.29, .24, -.21, .26, -6, 2, 42), (1.38, .22, -.21, .265, -6, 2, 40, 's'), (1.56, .24, -.22, .26, -6, 3, 40), (1.85, .22, -.27, .29, -22, 18, 34), (2.12, .12, -.32, .31, -44, 44, 34), (2.45, *CARRY)])
    r.weapon((p, q), oy=oy, erefL=(1., -.35, -.35)); r.wrists(); return finish(r, BL, 19., keep=[(1.12, 1.45)], hits=False, hit=[[1.16, 1.38, 'weapon']], swoosh=[1.14], hyper=[1.0, 1.4], cancel=1.95, steps=[.32, 1.28, 2.08, 2.28], track=[[0, 1.06, 180]])
def polar_at(r, key):
    """world pos and blade azimuth of a polar key at the first frame"""
    X = r.solve_pos()[0, IX['spine_03']]; f = r.D['spine_03'][0].apply([0, 0, 1.]); y = np.degrees(np.arctan2(f[0], f[2])); a = np.radians(y+key[0]); return X+np.array([np.sin(a)*key[1], key[2], np.cos(a)*key[1]]), y+key[3]
@clip
def a_combo():
    """drill-square: falling diagonal, the left hand punches the butt forward and the spike reaps back, then overhead - a beat later than you expect"""
    r = stand('a_combo', 3.55); r.move([(0, (0, 0)), (.36, (0, -.06)), (.62, (0, .20)), (.92, (0, .30)), (1.18, (0, .66)), (1.55, (0, .74)), (2.02, (0, .74), 's'), (2.26, (0, 1.10)), (2.65, (0, 1.12)), (3.05, (0, 1.22)), (3.55, (0, 1.26))])
    r.step('l', [(.36, .55, .02, .30, .06, 6), (2.0, 2.20, .02, .86, .09, -6), (3.12, 3.32, -.04, .10, .03)]); r.step('r', [(.90, 1.13, .02, 1.16, .08, 34), (1.42, 1.66, .0, -.18, .04, -34), (2.66, 2.98, -.02, .28, .05)])
    r.pelvis(d=[(0, (0, 0, 0)), (.34, (-.04, -.02, -.05)), (.58, (.03, -.11, .07)), (.92, (.05, -.10, -.02)), (1.16, (-.03, -.14, .08)), (1.5, (-.03, -.05, .02)), (1.95, (-.03, .035, -.06), 's'), (2.22, (.03, -.19, .10)), (2.32, (.03, -.22, .10), 's'), (2.65, (.02, -.20, .08)), (3.55, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.32, (-30, -3, 0)), (.53, (32, 8, 0)), (.70, (56, 8, -3)), (.94, (58, 5, 0)), (1.10, (4, 9, 0)), (1.26, (-26, 6, 3)), (1.55, (-20, 0, 0)), (1.98, (-8, -10, 0), 's'), (2.18, (32, 15, 0)), (2.32, (40, 19, 0), 's'), (2.65, (38, 16, 0)), (3.0, (12, 3, 0)), (3.55, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.35, (-32, -8, 4)), (.57, (20, 16, -2)), (.74, (44, 14, -6)), (.97, (46, 8, -4)), (1.14, (0, 14, 2)), (1.30, (-34, 8, 6)), (1.58, (-22, -4, 3)), (2.0, (2, -18, 0), 's'), (2.22, (28, 22, 0)), (2.34, (36, 28, 0), 's'), (2.68, (34, 25, 0)), (2.88, (18, 4, 0)), (3.2, (5, 0, 0)), (3.55, (0, 0, 0))]); t = r.ts; r.look(np.interp(t, [0, .15, .55, .8, 1.0, 2.1, 2.25, 2.65, 3.55], [0, .9, .8, .7, .85, .9, .6, .6, 0]))
    p, q, oy = pole(r, [alt(0, *CARRY), alt(.18, .18, -.22, .33, -108, 66, 52), alt(.35, .30, -.08, .30, -152, 54, 66), alt(.46, .31, -.12, .30, -112, 34, 66), alt(.55, .29, -.22, .29, -40, 4, 64), alt(.64, .28, -.27, .26, 8, -13, 64), alt(.77, .29, -.27, .22, 42, -12, 64), alt(.92, .30, -.24, .22, 46, 2, 64), alt(1.01, .31, -.24, .23, 26, 2, 68), alt(1.11, .35, -.24, .26, -44, -2, 76), alt(1.20, .39, -.20, .27, -112, -2, 86), alt(1.31, .40, -.14, .27, -158, 8, 86), alt(1.50, .28, -.02, .35, -172, 36, 130), alt(1.72, .08, .13, .41, -177, 56, 176),
        (2.0, .02, .19, .42, 4, 130, 0, 's'), (2.10, .09, .13, .43, 3, 98, 0), (2.18, .23, -.03, .40, 0, 42, 0), (2.26, .31, -.19, .31, -3, -14, 0), (2.33, .32, -.22, .28, -4, -24, 0, 's'), (2.68, .32, -.22, .28, -4, -23, 0), (2.79, .31, -.24, .30, -6, -2, 6), (3.08, .22, -.31, .30, -32, 38, 30), (3.55, *CARRY)])
    r.weapon((p, q), oy=oy, floor=(.86, .235)); r.wrists(); return finish(r, BL, V, keep=[(.40, .80), (1.0, 1.36), (2.0, 2.4)], hyper=[.42, 2.4], cancel=3.05, steps=[.55, 1.13, 2.20, 2.98], fx=[dict(t=2.30, id='slam')], track=[[0, .42, 220], [.80, 1.0, 160], [1.4, 1.98, 180]])
@clip
def a_butt():
    """no wind-up worth the name: the knee comes up and the sabaton goes through your guard"""
    r = stand('a_butt', 1.05); t = r.ts; z = 0*t; r.move([(0, (0, 0)), (.14, (.03, -.02)), (.28, (.04, .22)), (.45, (.02, .28)), (1.05, (0, .32))]); p0 = r.foot['r']['p'][0].copy()
    P = r.cv([(0, tuple(p0)), (.08, (p0[0]+.02, .20, p0[2]+.04)), (.17, (-.12, .66, .22)), (.27, (-.03, .98, .92)), (.33, (-.03, .97, .94), 's'), (.45, (-.12, .58, .46)), (.60, (-.17, .18, .14)), (.68, (p0[0], p0[1], p0[2]+.32)), (1.05, (p0[0], p0[1], p0[2]+.32))]); a = r.cv([(0, (-50, 0)), (.10, (-30, 26)), (.18, (-10, -10)), (.27, (-6, -66)), (.33, (-6, -66), 's'), (.45, (-14, -8)), (.60, (-40, 14)), (.70, (-50, 0)), (1.05, (-50, 0))]); q = R.from_euler('YX', a, degrees=True); r.foot['r'] = dict(p=P, q=q, ball=q, pole=unit(R.from_euler('y', a[:, :1]*.7, degrees=True).apply([0, .35, 1.])))
    r.step('l', [(.66, .84, 0, .32, .03)]); k = bump(t, .02, .16, .34, .62)
    r.pelvis(d=[(0, (0, 0, 0)), (.14, (.085, .02, -.02)), (.28, (.08, .035, .05)), (.36, (.08, .03, .05)), (.60, (.03, -.02, 0)), (1.05, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.15, (14, -4, -3)), (.27, (34, -14, -4)), (.35, (33, -14, -4)), (.62, (6, 3, 0)), (1.05, (0, 0, 0))]); r.spine([(0, (0, 0, 0)), (.15, (-8, 10, 0)), (.28, (-24, -8, 3)), (.36, (-24, -8, 3)), (.62, (-4, 6, 0)), (1.05, (0, 0, 0))]); r.look(k)
    p, q, oy = pole(r, [(0, *CARRY), (.16, .20, -.24, .32, -78, 62, 48), (.30, .24, -.20, .33, -78, 66, 48), (.40, .23, -.21, .33, -76, 65, 48), (.66, .15, -.35, .30, -68, 56, 44), (1.05, *CARRY)]); r.weapon((p, q), oy=oy); return r.clip(hit=[[.20, .36, 'foot_r']], swoosh=[.17], cancel=.72, steps=[.67, .84], track=[[0, .16, 300]])
BUTT = -.85/SC if 'halberd' in _J else -.87  # butt cap of the real mesh
def k0(r):
    """the guard as an actor-space key"""
    p, q, _ = pole(r, [(0, *CARRY)]); return dict(pos=p[0], q=q[0])
@clip
def hit():
    """takes it like a gatepost: one jolt through the armour, the guard barely opens"""
    r = stand('hit', .62); r.move([(0, (0, 0)), (.10, (0, -.05)), (.30, (0, -.12)), (.62, (0, -.14))]); r.step('r', [(.06, .24, -.02, -.14, .03)]); r.step('l', [(.30, .48, 0, -.14, .03)])
    r.pelvis(d=[(0, (0, 0, 0)), (.07, (-.01, -.01, -.045)), (.20, (0, -.05, -.02)), (.62, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.07, (8, -5, 2)), (.22, (2, 4, 0)), (.62, (0, 0, 0))]); r.spine([(0, (0, 0, 0)), (.08, (15, -15, 5)), (.24, (3, 6, -1)), (.62, (0, 0, 0))]); r.head([(0, (0, 0, 0)), (.07, (10, 15, 7)), (.17, (-9, -14, -6)), (.34, (3, 4, 2)), (.62, (0, 0, 0))]); r.spine(rattle(r.ts, [(.02, 3)], 3, 11, 11))
    p, q, oy = pole(r, [(0, *CARRY), (.09, .15, -.27, .32, -44, 74, 30), (.26, .13, -.39, .29, -78, 53, 46), (.62, *CARRY)]); r.weapon((p, q), oy=oy); return r.clip(cancel=.45, steps=[.24, .48])
@clip
def stagger():
    """poise broken: two heavy steps back, the butt slams down and he hangs on the shaft, head low, before the drill takes over again"""
    r = stand('stagger', 1.45); t = r.ts; r.move([(0, (0, 0)), (.16, (.01, -.16)), (.45, (.02, -.46)), (.85, (0, -.55)), (1.45, (0, -.55))]); r.step('r', [(.04, .25, -.05, -.42, .06, -6), (1.0, 1.2, .05, -.13, .03, 6)]); r.step('l', [(.24, .48, .04, -.45, .06, 8), (1.14, 1.34, -.04, -.10, .03, -8)])
    r.pelvis(d=[(0, (0, 0, 0)), (.10, (0, -.01, -.05)), (.30, (-.02, -.08, -.02)), (.56, (.02, -.17, .01)), (.66, (.02, -.155, .01)), (.82, (.02, -.165, .01), 's'), (1.45, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.10, (12, -9, 4)), (.32, (4, 4, -3)), (.56, (0, 15, 0)), (.82, (0, 14, 0), 's'), (1.45, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.12, (20, -22, 8)), (.34, (4, 8, -4)), (.58, (2, 27, 2)), (.70, (2, 22, 2)), (.84, (2, 24, 2), 's'), (1.45, (0, 0, 0))]); r.head([(0, (0, 0, 0)), (.10, (8, 22, 8)), (.24, (-8, -20, -8)), (.58, (0, 18, 4)), (.84, (0, 10, 3)), (1.08, (0, -10, 0)), (1.45, (0, 0, 0))])
    p, q, _ = pole(r, [(0, *CARRY), (.13, .16, -.22, .33, -40, 74, 30), (.36, .10, -.30, .36, -60, 82, 34), (.94, .10, -.36, .36, -60, 82, 34), (1.18, .15, -.33, .30, -64, 64, 42), (1.45, *CARRY)])
    # planted: a fixed point in the world, the body sags round it
    B = np.array([-.19, 0, .02]); lean = r.cv([(0, (-.12, 1., -.02)), (.52, (-.12, 1., -.02)), (.70, (-.09, 1., -.10)), (.88, (-.10, 1., -.07)), (1.45, (-.12, 1., .1))]); d = unit(lean); ro = r.rp-r.rp[0]; up = r.cv([(0, .12), (.40, .10), (.52, 0., 's'), (.92, 0.), (1.10, .10), (1.45, .10)])[:, 0]; pp = B+d*(-BUTT)+np.stack([0*t, up, 0*t], 1)-ro*[1, 0, 1]+[0, 0, 0]
    qp = R.concatenate([frame(d[f], (-.35, 0, 1.)) for f in range(r.F)]); w = bump(t, .22, .50, .92, 1.16); r.weapon((p*(1-w)[:, None]+pp*w[:, None], q*powr(q.inv()*qp, w)), oy=curve(t, [(0, OY), (.24, OY), (.48, -.245), (.94, -.245), (1.20, OY), (1.45, OY)])[:, 0]); r.wrists(); return finish(r, BL, 24., hits=False, cancel=1.20, steps=[.48, .25, 1.34, 1.2], fx=[dict(t=.51, id='butt_strike')])
@clip
def parried():
    """the shaft is beaten wide: left hand torn off, chest open. the only time he looks surprised"""
    r = stand('parried', 1.95); r.move([(0, (0, 0)), (.20, (.02, -.22)), (.50, (.03, -.42)), (1.0, (.02, -.50)), (1.95, (0, -.50))]); r.step('l', [(.05, .30, .02, -.62, .06, 20), (1.40, 1.66, -.02, .12, .04, -20)]); r.step('r', [(.28, .56, -.08, -.42, .06, -12), (1.18, 1.42, .08, -.08, .04, 12)])
    r.pelvis(d=[(0, (0, 0, 0)), (.14, (-.03, .01, -.05)), (.42, (-.04, -.08, -.03)), (1.0, (-.03, -.11, .01), 's'), (1.95, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.14, (-24, -9, -4)), (.40, (-18, -3, 2)), (.72, (-6, 7, 3)), (1.02, (-4, 9, 3), 's'), (1.95, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.13, (-30, -20, -7)), (.38, (-24, -20, -4)), (.66, (-10, 2, 4)), (1.02, (-6, 16, 6), 's'), (1.45, (-2, 4, 2)), (1.95, (0, 0, 0))]); r.head([(0, (0, 0, 0)), (.12, (22, -14, 6)), (.36, (18, 6, 4)), (.72, (4, 14, 6)), (1.05, (0, 10, 4), 's'), (1.4, (0, -4, 0)), (1.95, (0, 0, 0))]); t = r.ts
    g = 1-bump(t, .02, .12, 1.32, 1.56); r.carry('l', [(0, (.08, -.20, .26)), (.14, (.50, .10, .10)), (.38, (.56, -.02, .02)), (.72, (.40, -.30, .14)), (1.05, (.34, -.36, .18), 's'), (1.35, (.16, -.28, .28)), (1.95, (.08, -.22, .28))], space=.8, fist='relax', w=1.)
    CP = carry_polar(); p, q = r.polar([(0, *CP), (.13, -62, .48, .27, -112, 52, 40), (.32, -62, .50, .15, -70, 78, 30), (.52, -60, .50, .0, 0, 48, 10), (.74, -58, .50, -.16, 26, -14, 4), (1.04, -56, .49, -.19, 32, -26, 2, 's'), (1.27, -44, .50, -.10, -14, 58, 10), (1.50, -18, .53, -.02, -52, 48, 36), (1.95, *CP)]); r.weapon((p, q), oy=OY, grip=g, floor=(BL, .04)); r.wrists(); return finish(r, BL, 24., hits=False, cancel=1.55, steps=[.30, .56, 1.42, 1.66], fx=[dict(t=.68, id='blade_scrape')])
@clip
def death():
    """both knees, butt of the halberd on the stone, and he stays at his post: dies kneeling, holding on to the shaft"""
    r = stand('death', 2.9); t = r.ts; r.move([(0, (0, 0)), (.18, (0, -.10)), (.55, (0, -.24)), (1.1, (0, -.20)), (2.9, (0, -.20))])
    r.pelvis(d=[(0, (0, 0, 0)), (.14, (0, -.01, -.05)), (.42, (0, -.05, -.02)), (.66, (.02, -.10, 0)), (.98, (0, -.37, .02)), (1.08, (0, -.355, .02)), (1.34, (.02, -.375, .02)), (1.9, (.02, -.44, -.03)), (2.5, (.02, -.455, -.04), 's'), (2.9, (.02, -.455, -.04))], rot=[(0, (0, 0, 0)), (.14, (8, -10, 3)), (.50, (4, 6, -3)), (1.0, (18, 8, 0)), (1.4, (22, 4, 0)), (2.0, (22, 10, 1)), (2.5, (22, 12, 2), 's'), (2.9, (22, 12, 2))])
    r.spine([(0, (0, 0, 0)), (.14, (14, -20, 6)), (.48, (4, 12, -3)), (.98, (10, 14, 0)), (1.12, (10, 22, 0)), (1.42, (12, 10, 0)), (2.0, (12, 26, 2)), (2.5, (12, 32, 4), 's'), (2.9, (12, 32, 4))]); r.head([(0, (0, 0, 0)), (.12, (0, 20, 6)), (.36, (0, -14, -3)), (1.0, (0, 6, 0)), (1.40, (0, -12, 0)), (1.72, (0, -10, 0)), (2.05, (-6, 26, 4)), (2.2, (-6, 22, 4)), (2.5, (-6, 29, 6), 's'), (2.9, (-6, 29, 6))])
    fy = REST['foot_l'][1]; f0 = {k: r.foot[k]['p'][0] for k in 'lr'}
    for k, ks, an in (('r', [(0, tuple(f0['r'])), (.20, tuple(f0['r'])), (.35, (-.18, fy+.10, -.44)), (.50, (-.17, fy, -.58), 's'), (.70, (-.17, fy, -.58)), (.98, (-.14, .115, -.60), 's'), (2.9, (-.14, .115, -.60))], [(0, (-50, 0)), (.20, (-50, 0)), (.48, (-30, 0)), (.68, (-26, 10)), (.98, (-8, 74)), (2.9, (-8, 74))]), ('l', [(0, tuple(f0['l'])), (.86, tuple(f0['l'])), (1.06, (.13, fy+.15, -.10)), (1.30, (.13, .115, -.56), 's'), (2.9, (.13, .115, -.56))], [(0, (10, 0)), (.84, (10, 0)), (1.06, (6, 46)), (1.30, (4, 74)), (2.9, (4, 74))])):
        a = r.cv(an); q = R.from_euler('YX', a, degrees=True); b = R.from_euler('YX', a*[1, .12], degrees=True); r.foot[k] = dict(p=r.cv(ks), q=q, ball=b, pole=unit(R.from_euler('y', a[:, :1]*.6, degrees=True).apply([0, 0, 1.])+np.array([.12 if k == 'l' else -.12, 0, 0])))
    K0 = k0(r); up = lambda x, z, h, tx=0., tz=0.: dict(pos=(x, h, z), dir=unit(np.array([tx, 1., tz])), edge=(.25, 0, 1.))
    r.weapon([(0, K0), (.14, dict(pos=K0['pos']+[.03, .07, -.05], dir=(.1, 1., .25), edge=(0, -.25, 1.))), (.44, up(-.14, .36, 1.02, -.12, .30)), (.62, up(-.13, .43, -BUTT+.10, -.06, .06)), (.74, up(-.13, .45, -BUTT, -.06, .0), 's'), (1.1, up(-.13, .45, -BUTT, -.05, -.04)), (1.4, up(-.13, .45, -BUTT, -.05, -.02)), (2.0, up(-.13, .43, -BUTT-.004, -.06, -.10)), (2.5, up(-.13, .42, -BUTT-.008, -.07, -.14), 's'), (2.9, up(-.13, .42, -BUTT-.008, -.07, -.14))], oy=curve(t, [(0, OY), (.5, OY), (1.05, -.24), (2.9, -.24)])[:, 0]); r.wrists(); r.heels = False; return finish(r, BL, 24., hits=False, steps=[1.30, .50], fx=[dict(t=.73, id='butt_strike'), dict(t=.98, id='kneel'), dict(t=1.30, id='kneel'), dict(t=2.05, id='last_breath')])
@clip
def taunt():
    """comes to attention, butt on the stone, fist to the heart, then the shaft snaps back into the port guard with a stamp"""
    r = stand('taunt', 2.6); t = r.ts; a = bump(t, .10, .55, 1.88, 2.30); r.move([(0, (0, 0)), (.5, (0, -.02)), (2.0, (0, -.02)), (2.6, (0, 0))]); r.step('l', [(.16, .42, -.04, -.21, .04, 2), (2.06, 2.26, .04, .21, .05, -2)]); r.step('r', [(.34, .62, .08, .25, .04, 36), (1.88, 2.10, -.08, -.25, .04, -36)])
    r.pelvis(d=np.stack([.015*a, .035*a, .01*a], 1), rot=np.stack([22*a, -3*a, 0*a], 1)); r.spine(np.stack([13*a, -7*a, 0*a], 1)); r.head([(0, (0, 0, 0)), (.5, (-28, -3, 0)), (.80, (-28, 0, 0)), (1.0, (-28, 7, 0)), (1.35, (-28, 7, 0), 's'), (1.55, (-28, -5, 0)), (1.90, (-28, -5, 0)), (2.3, (0, 0, 0)), (2.6, (0, 0, 0))])
    r.carry('l', [(0, (.10, -.28, .33)), (.26, (.17, -.27, .38)), (.55, (.21, -.26, .34)), (.88, (.10, .04, .30)), (1.0, (.045, .055, .182)), (1.08, (.045, .055, .192)), (1.55, (.045, .055, .188), 's'), (1.90, (.16, -.24, .34)), (2.6, (.08, -.20, .30))], space=1., swivel=[(0, 0), (.95, 26), (1.6, 26), (2.0, 0), (2.6, 0)]); K0 = k0(r); up = lambda x, z, h, tx=0., tz=0.: dict(pos=(x, h, z), dir=unit(np.array([tx, 1., tz])), edge=(0, 0, 1.)); h = -BUTT
    r.weapon([(0, K0), (.18, dict(pos=K0['pos']+[-.02, .03, .05], q=E3((10, 4, 0))[0]*K0['q'])), (.38, up(-.31, .42, h+.17, -.12, .10)), (.56, up(-.31, .35, h+.15, -.02, .02)), (.66, up(-.30, .33, h, -.02, 0.), 's'), (1.78, up(-.30, .33, h, -.02, 0.)), (1.98, up(-.29, .36, h+.14, -.06, .10)), (2.22, dict(pos=K0['pos']+[.05, .03, .08], q=E3((8, 12, 0))[0]*K0['q'])), (2.36, dict(pos=K0['pos']+[.0, -.02, .0], q=E3((-3, -4, 0))[0]*K0['q'])), (2.6, K0)], oy=OY, grip=1-bump(t, .30, .52, 1.98, 2.18)); r.wrists(); return finish(r, BL, 24., hits=False, cancel=2.2, steps=[.42, .62, 2.26, 2.10], fx=[dict(t=.65, id='butt_strike'), dict(t=1.0, id='fist_chest')])
ORDER = ['idle', 'walk', 'run', 'strafe_l', 'strafe_r', 'walk_b', 'a_sweep', 'a_thrust', 'a_combo', 'a_slam', 'a_butt', 'hit', 'stagger', 'parried', 'death', 'taunt']
def show(names, out, **k): sheet_([get(n) for n in names], out, **SH(**k))
SPEED = dict(walk=1., run=4.4, strafe_l=.6, strafe_r=.6, walk_b=.84)
FIT = lambda: fitter('vigil', 'halberd', SC)
def build(): return write_lib('vigil', [get(n) for n in ORDER], SPEED, BL, fit=FIT())
