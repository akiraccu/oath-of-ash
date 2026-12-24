"""Ashen Cantor: a drifting priest. Never walks: hangs in the air like a robe on a hook, slow figure-eights, and then sudden, exact gestures."""
from anim_enemy_kit import *
import anim_enemy_kit as K
U = {k: common(v) for k, v in ual().items()}; SC = 1.95/1.82; BL = .84
_J = json.load(open(f'{ROOT}/game/weapons/weapons.json')) if os.path.exists(f'{ROOT}/game/weapons/weapons.json') else {}
SH = lambda **k: {**dict(weapon=wpath('staff', 'staff'), blade=BL, half=1.35), **k}
CLIPS = {}
def clip(f): CLIPS[f.__name__] = f; return f
_memo = {}
def get(n):
    if n not in _memo: K.TIP[0] = BL; c = CLIPS[n](); _memo[n] = c if c.loop or n == 'idle' else bookend(c, get('idle'), 0 if n == 'blink_in' else .12, 0 if n in ('death', 'blink_out') else .35)
    return _memo[n]
HOV = .32                                    # sole clearance of the hanging feet at rest (m, canonical body)
STAFF = (-.34, 1.30, .30); SDIR = (-.10, 1., .10)      # right hand high on the staff, held upright beside him
OFF = (.20, -.16, .32)                        # left hand, palm up, at rest
def drift(r, lift=0., swing=None, tuck=None, legs=True):
    """legs hang from the hips and trail: hip pitch (keys, + = legs behind), knee tuck"""
    t = r.ts; r.pp = np.tile([0, 1.0, 0.], (r.F, 1))+np.stack([0*t, r.cv(lift)[:, 0], 0*t], 1); return r
def hang(r, back=0., bend=0., spread=0., lag=0.):
    """feet placed relative to the pelvis (floating): back = metres the ankles trail behind the hips, bend = metres they are pulled up; toes point down"""
    t = r.ts; bk, bd, sp, lg = (r.cv(v)[:, 0] for v in (back, bend, spread, lag)); w = 2*np.pi/max(t[-1], 1e-6)
    for k, sg, dz, dy in (('l', 1, -.02, .05), ('r', -1, -.09, .0)):
        p = r.pp+np.stack([sg*(.075+sp)+lg, -.735+dy+bd, -.02+dz-bk], 1); q = R.from_euler('YXZ', np.stack([sg*(7+0*t), 46+70*np.clip(bk, -.3, .4)+(6 if sg < 0 else 0), 0*t], 1), degrees=True); b = q*R.from_euler('x', 14 if sg > 0 else 20, degrees=True)
        r.foot[k] = dict(p=r.rp+r.ry.apply(p), q=r.ry*q, ball=r.ry*b, pole=unit(np.stack([sg*(.16+0*t), .15+0*t, 1+0*t], 1)))
    return r
class FRig(Rig):
    def ground(s): return s                  # never touches the floor
def body(name, dur, loop=False):
    r = Rig.still(U['Idle_Loop'], dur, 0, name, loop); r.__class__ = FRig; r.D = {n: (I1(r.F) if not isinstance(d, tuple) else d) for n, d in r.D.items()}; return r
def sway(r, w, amp=1.):
    """slow figure eight of the whole body, spine and head follow late"""
    t = r.ts; z = 0*t; s = lambda k, p: np.sin(k*w*t-p)*amp
    r.pelvis(d=np.stack([.045*s(1, 0), .032*s(2, .6), .022*s(2, 1.6)], 1), rot=np.stack([5*s(1, .9), 1.5*s(2, .9), -3.2*s(1, .35)], 1)); r.spine(np.stack([4*s(1, 1.5), 2*s(2, 1.5), 3.4*s(1, 1.2)], 1)); r.head(np.stack([4*s(1, 2.3), 2.5*s(2, 2.3), 5*s(1, 2.0)], 1)); return r
def pose(r):
    """the hanging priest: chest caved, head bowed forward and to one side"""
    r.pp = np.tile([0, .865+HOV-.05, 0.], (r.F, 1)); r.pelvis(rot=(-8, 5, 0)); r.spine((-6, 11, 2)); r.head((13, 9, -7)); return r
def arms(r, staff=None, off=None, w=1., fist='relax', face=None, swiv=0.):
    X = r.solve_pos()[:, IX['spine_03']]-r.pp; t = r.ts
    r.carry('l', OFF if off is None else off, space=.7, fist=fist, face=face, swivel=swiv)
    if staff is None: d = r.pp-[0, .865+HOV-.05, 0]; staff = (np.array(STAFF)+[0, HOV-.05, 0]+d*[.6, .6, .6], r.D['spine_03'].__class__.concatenate([frame(np.array(SDIR), (0, 0, 1.))]*r.F))
    r.weapon(staff, oy=None); return r
@clip
def idle():
    r = body('idle', 6., True); pose(r); w = 2*np.pi/6; sway(r, w); t = r.ts; z = 0*t; hang(r, .05+.03*np.sin(2*w*t-1.9), .012*np.sin(2*w*t-2.2), 0., .030*np.sin(w*t-1.2)-.03*np.sin(w*t))
    d = r.pp-r.pp.mean(0); g = np.array(STAFF)+[0, HOV-.05, 0]+np.stack([.55*np.sin(w*t-.5)*.045, .8*np.sin(2*w*t-1.0)*.032, z], 1); q = E3(np.stack([3*np.sin(w*t-1.), 2.2*np.sin(2*w*t-1.4), 2.5*np.sin(w*t-1.1)], 1))*frame(np.array(SDIR), (0, 0, 1.))
    r.carry('l', np.array(OFF)+np.stack([.015*np.sin(w*t-1.6), .022*np.sin(2*w*t-1.8), .012*np.sin(w*t-1)], 1), space=.7, fist='relax', face=(.25, -1., .1)); r.weapon((g, q)); return r.clip()

@clip
def move():
    """leans into the drift, robe and staff streaming behind, eyes on you"""
    r = body('move', 2.4, True); pose(r); t = r.ts; w = 2*np.pi/2.4; z = 0*t; sway(r, w, .7); r.pelvis(d=(0, .02, .03), rot=(4, 17, 0)); r.spine((4, 7, 0)); r.head((0, -27, 5)); hang(r, .30+.05*np.sin(w*t-1.4), .035+.02*np.sin(2*w*t-2), 0., -.035*np.sin(w*t-1.3))
    r.pelvis(rot=np.stack([z, 2.5*np.sin(2*w*t-.4), z], 1)); X = r.solve_pos()[:, IX['spine_03']]; g = X+np.array([-.36, -.17, .13])+np.stack([.02*np.sin(w*t-.8), .02*np.sin(2*w*t-1.2), .02*np.sin(2*w*t-.4)], 1); q = E3(np.stack([4*np.sin(w*t-1.2), 4*np.sin(2*w*t-1.6), 3*np.sin(w*t-1.4)], 1))*frame(np.array([-.12, .92, -.38]), (0, .38, .92))
    r.carry('l', np.array([.40, -.30, -.10])+np.stack([.02*np.sin(w*t-1.6), .03*np.sin(2*w*t-1.8), .03*np.sin(w*t-1)], 1), space=.7, fist='relax', face=(.6, .2, -.6)); r.weapon((g, q)); r.events = dict(speed=2.2, dir=[0, 1]); return r.clip()
R0F = dict(back=.0216, bend=-.0097, lag=-.028)      # legs in the first frame of idle
def start(name, dur):
    r = Rig.still(get('idle'), dur, 0, name); r.__class__ = FRig; X = r.solve_pos()[0]; r.s0 = X[IX['spine_03']]; g = r.grip_path()[0]; q = (r.D['hand_r']*R0['hand_r']*RQ(SK.r[IX['weapon_r']]))[0]; r.k0 = (g-r.s0, q); r.l0 = (powr(r.D['spine_03'], .7)[0].inv()).apply(X[IX['hand_l']]-r.s0); return r
def legs(r, back=0., bend=0., lag=0., spread=0.):
    """swing of the hanging legs on top of the rest pose"""
    v = lambda k, x: r.cv(x)[:, 0]+R0F.get(k, 0.); return hang(r, v('back', back), v('bend', bend), spread, v('lag', lag))
def staff(r, keys, w=1., **k):
    """[(t, offset from the chest, dir, edge[, 's'])]; None = rest"""
    X = r.solve_pos()[:, IX['spine_03']]; P, Q = Track(), Track(True)
    for e in keys:
        if e[1] is None: P.add(e[0], np.asarray(r.k0[0])); Q.add(e[0], r.k0[1])
        else: P.add(e[0], np.asarray(e[1], float), len(e) > 4); Q.add(e[0], frame(np.asarray(e[2], float), np.asarray(e[3], float)), len(e) > 4)
    q = Q.eval(r.ts, False); return r.weapon((X+P.eval(r.ts, False)*1., q if isinstance(q, R) else RQ(q)), wr=w, **k)
def left(r, keys, face=(.25, -1., .1), fist='relax', space=.7, **k):
    ks = [(e[0], tuple(r.l0) if e[1] is None else e[1])+tuple(e[2:]) for e in keys]; r.carry('l', ks, space=space, fist=fist, face=face, **k); return r
UP = (0, 0, 1.)
@clip
def cast():
    """gathers ash over the open palm, draws the staff back... and nods the skull at you"""
    r = start('cast', 1.8); t = r.ts
    r.pelvis(d=[(0, (0, 0, 0)), (.45, (-.02, .05, -.05)), (1.0, (-.03, .10, -.09), 's'), (1.17, (.02, .03, .13)), (1.32, (.02, .01, .13)), (1.8, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.45, (-16, -6, 2)), (1.0, (-22, -9, 3), 's'), (1.16, (18, 14, -2)), (1.32, (20, 12, -2)), (1.8, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.48, (-14, -8, 2)), (1.02, (-20, -13, 3), 's'), (1.19, (16, 16, -2)), (1.35, (18, 14, -2)), (1.8, (0, 0, 0))]); r.look(np.interp(t, [0, .25, 1.35, 1.8], [0, .85, .85, 0]), 0, 4., np.interp(t, [0, .5, 1.0, 1.2, 1.8], [-5, -14, -16, 4, -5])); r.spine(rattle(t, [(.98, 1.2), (1.17, 4)], 5, 9, 9))
    legs(r, [(0, 0.), (.45, -.06), (1.02, -.12, 's'), (1.24, .24), (1.45, .16), (1.62, -.03), (1.8, 0.)], [(0, 0.), (.5, .02), (1.0, .05), (1.25, .02), (1.8, 0.)])
    left(r, [(0, None), (.40, (.24, .02, .36)), (.95, (.20, .13, .37), 's'), (1.13, (.40, -.02, .16)), (1.28, (.50, -.10, -.10)), (1.45, (.46, -.16, -.02)), (1.8, None)], face=[(0, (.25, -1., .1)), (1.02, (.25, -1., .1)), (1.25, (.8, .2, -.3)), (1.8, (.25, -1., .1))])
    staff(r, [(0, None), (.42, (-.36, .02, .10), (-.18, 1., -.30), (0, .30, 1.)), (1.02, (-.36, .05, .0), (-.20, 1., -.50), (0, .5, 1.), 's'), (1.17, (-.29, .06, .50), (.20, .80, .70), (0, -.72, .80)), (1.34, (-.29, .02, .50), (.20, .76, .76), (0, -.78, .76), 's'), (1.56, (-.28, .0, .38), (-.06, 1., .24), (0, -.24, 1.)), (1.8, None)]); r.wrists((62, 30, 95))
    return r.clip(cancel=1.5, fx=[dict(t=.30, id='gather'), dict(t=1.16, id='bolt')], track=[[0, 1.06, 240]], swoosh=[1.10])
@clip
def cast_rain():
    """sinks, winds up and hauls the staff to the sky; hangs there shaking until the sky answers"""
    r = start('cast_rain', 2.6); t = r.ts; hold = bump(t, .95, 1.1, 1.62, 1.78)
    r.pelvis(d=[(0, (0, 0, 0)), (.42, (0, -.13, .02)), (.58, (0, -.14, .02)), (.92, (0, .20, .0)), (1.08, (0, .17, .0)), (1.68, (0, .21, -.01)), (1.86, (0, .02, .07)), (2.02, (0, -.04, .06)), (2.6, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.45, (-10, 12, 0)), (.90, (6, -14, 0)), (1.68, (6, -17, 0), 's'), (1.88, (6, 14, 0)), (2.06, (4, 12, 0)), (2.6, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.48, (-8, 20, 0)), (.94, (4, -21, -2)), (1.68, (4, -25, -2), 's'), (1.90, (4, 20, 0)), (2.10, (4, 16, 0)), (2.6, (0, 0, 0))]); r.head([(0, (0, 0, 0)), (.45, (0, 16, 0)), (.98, (0, -34, 6)), (1.68, (0, -36, 8), 's'), (1.92, (0, -4, 0)), (2.6, (0, 0, 0))]); r.spine(np.stack([1.1*np.sin(75*t), .9*np.sin(61*t+1), .8*np.sin(68*t+2)], 1)*hold[:, None])
    legs(r, [(0, 0.), (.45, -.06), (.92, .10), (1.3, .20), (1.68, .22), (2.0, .02), (2.2, -.05), (2.6, 0.)], [(0, 0.), (.45, .16), (.90, -.02), (1.68, .0), (1.95, .09), (2.6, 0.)])
    left(r, [(0, None), (.45, (.10, -.14, .30)), (.72, (.26, .10, .30)), (.96, (.44, .42, .06)), (1.68, (.46, .45, .04), 's'), (1.88, (.36, .0, .30)), (2.06, (.32, -.14, .32)), (2.6, None)], face=[(0, (.25, -1., .1)), (.42, (.25, -1., .1)), (.72, (.65, -.5, -.45)), (.98, (.3, -.6, -.8)), (1.7, (.3, -.6, -.8)), (1.95, (.25, 1., .1)), (2.6, (.25, -1., .1))])
    staff(r, [(0, None), (.45, (-.20, -.16, .36), (.30, 1., .22), UP), (.72, (-.24, .20, .36), (.08, 1., .10), UP), (.94, (-.20, .58, .16), (.02, 1., -.06), UP), (1.68, (-.20, .605, .13), (.02, 1., -.10), UP, 's'), (1.88, (-.22, .02, .46), (.0, .90, .55), (0, -.55, .90)), (2.06, (-.23, -.06, .44), (.0, .92, .46), (0, -.46, .92)), (2.6, None)]); r.wrists((62, 30, 95))
    return r.clip(cancel=2.25, fx=[dict(t=.92, id='rain_call'), dict(t=1.86, id='rain_fall')], hyper=[.85, 1.75], track=[[0, 1.6, 120]], swoosh=[.74, 1.76])
FOLD = [(-.24, -.20, .37), (.26, 1., .62), UP]
def folded(r, k):
    """k (F,) 0..1: wraps himself in the robe: knees up, chest down, arm across the face, half a turn"""
    z = 0*k; r.pelvis(d=np.stack([z, -.10*k, z], 1), rot=np.stack([-46*k, 16*k, z], 1)); r.spine(np.stack([-30*k, 32*k, z], 1)); r.head(np.stack([-14*k, 24*k, z], 1)); return r
@clip
def blink_out():
    """a rising breath, then everything is wrapped inward and gone"""
    r = start('blink_out', .5); t = r.ts; k = ease(t, .12, .42); u = bump(t, 0, .12, .12, .34); r.pelvis(d=np.stack([0*t, .06*u, -.03*u], 1), rot=np.stack([16*u, -7*u, 0*t], 1)); r.spine(np.stack([12*u, -12*u, 0*t], 1)); folded(r, k)
    legs(r, .10*u-.18*k, .34*k+.03*u); left(r, [(0, None), (.13, (.46, .06, .20)), (.30, (.16, .16, .38)), (.44, (-.10, .13, .27), 's'), (.5, (-.10, .13, .27))], face=FF, space=.9)
    staff(r, [(0, None), (.13, (-.44, .02, .22), (-.30, 1., .0), UP), (.42, *FOLD, 's'), (.5, *FOLD)]); return r.clip(fx=[dict(t=.34, id='ash_out')], iframes=[.06, .5], swoosh=[.14])
@clip
def blink_in():
    """unfolds out of the ash, arms thrown open, and hangs still again"""
    r = start('blink_in', .75); t = r.ts; k = 1-ease(t, .03, .30); u = bump(t, .08, .30, .32, .75); r.pelvis(d=np.stack([0*t, .07*u, .03*u], 1), rot=np.stack([14*u, -6*u, 0*t], 1)); r.spine(np.stack([10*u, -13*u, 0*t], 1)); r.head(np.stack([0*t, -10*u, 6*u], 1)); folded(r, k)
    legs(r, [(0, -.18), (.24, .10), (.42, .16), (.60, -.03), (.75, 0.)], [(0, .34), (.28, .04), (.75, 0.)]); left(r, [(0, (-.10, .13, .27)), (.05, (-.10, .13, .27)), (.17, (.20, .12, .36)), (.31, (.52, .04, .10)), (.50, (.36, -.12, .24)), (.75, None)], face=FF, space=.9)
    staff(r, [(0, *FOLD), (.05, *FOLD), (.30, (-.46, .06, .16), (-.32, 1., -.05), UP), (.75, None)]); return r.clip(fx=[dict(t=0., id='ash_in')], iframes=[0, .22], cancel=.55, swoosh=[.08])
@clip
def swipe():
    """the staff floats back as if weightless, stops, then scythes across with the whole body turning behind it"""
    r = start('swipe', 2.0); t = r.ts; r.move([(0, (0, 0)), (.45, (0, -.14)), (.92, (0, -.20), 's'), (1.14, (0, .52)), (1.45, (0, .82)), (2.0, (0, .90))])
    r.pelvis(d=[(0, (0, 0, 0)), (.45, (-.03, -.02, -.02)), (.92, (-.03, .03, -.03), 's'), (1.12, (.02, -.09, .04)), (1.5, (.02, -.03, .0)), (2.0, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.45, (-38, -2, 5)), (.92, (-46, -3, 6), 's'), (1.10, (26, 14, -4)), (1.26, (52, 11, -7)), (1.5, (44, 5, -4)), (2.0, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.48, (-28, 0, 5)), (.93, (-34, -2, 6), 's'), (1.13, (12, 16, 0)), (1.29, (38, 10, -6)), (1.52, (30, 5, -4)), (2.0, (0, 0, 0))]); r.look(np.interp(t, [0, .3, 1.05, 1.3, 2.0], [0, .85, .85, .4, 0]), 0, 0, np.interp(t, [0, .5, 2.0], [-5, -12, -5]))
    legs(r, [(0, 0.), (.45, -.05), (.94, -.10, 's'), (1.18, .30), (1.42, .22), (1.7, -.04), (2.0, 0.)], [(0, 0.), (.9, .06), (1.15, .02), (2.0, 0.)], [(0, 0.), (.5, .05), (.95, .07, 's'), (1.16, -.10), (1.42, -.14), (1.75, .02), (2.0, 0.)])
    g = bump(t, .20, .40, 1.50, 1.76); left(r, [(0, None), (.4, (.20, -.20, .32)), (1.5, (.26, -.20, .28)), (2.0, None)])
    # both hands on the staff, steered from the lower one: the long butt travels round his left side, never through the robe
    p, q, oy = pole_path(r, [(0, .14, -.24, .36, -62, 66, 30), (.24, .20, -.22, .35, -84, 48, 52), (.46, .33, -.16, .28, -142, 22, 86), (.93, .36, -.14, .26, -154, 18, 90, 's'), (1.04, .34, -.18, .28, -122, 9, 90), (1.13, .31, -.23, .29, -52, 0, 90), (1.21, .33, -.25, .28, 10, -3, 88), (1.32, .37, -.22, .27, 46, 3, 74), (1.50, .36, -.20, .30, 44, 20, 50), (1.72, .22, -.24, .34, -12, 58, 24), (2.0, .14, -.24, .36, -30, 80, 0)], .42)
    X = r.solve_pos()[:, IX['spine_03']]; w = bump(t, 0, .26, 1.60, 1.96); rq = R.from_quat(np.tile(r.k0[1].as_quat(), (r.F, 1))); p = (X+r.k0[0])*(1-w)[:, None]+p*w[:, None]; q = rq*powr(rq.inv()*q, w)
    r.weapon((p, q), oy=oy, grip=g); r.wrists(); return finish(r, BL, 21., keep=[(1.0, 1.45)], cancel=1.62, track=[[0, .90, 180]], hyper=None)
@clip
def hit():
    """swings like something on a hook"""
    r = start('hit', .6); t = r.ts; r.move([(0, (0, 0)), (.12, (0, -.14)), (.40, (0, -.30)), (.6, (0, -.32))]); r.pelvis(d=[(0, (0, 0, 0)), (.08, (.01, .02, -.05)), (.26, (0, -.03, .02)), (.6, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.08, (14, -14, 6)), (.28, (-4, 9, -3)), (.6, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.08, (20, -18, 8)), (.28, (-6, 9, -4)), (.6, (0, 0, 0))]); r.head([(0, (0, 0, 0)), (.07, (12, 24, 10)), (.18, (-10, -26, -10)), (.38, (4, 8, 4)), (.6, (0, 0, 0))]); legs(r, [(0, 0.), (.12, -.20), (.30, .10), (.46, -.03), (.6, 0.)], [(0, 0.), (.12, .07), (.6, 0.)])
    left(r, [(0, None), (.10, (.42, .02, .30)), (.30, (.24, -.22, .24)), (.6, None)]); staff(r, [(0, None), (.09, (-.30, .02, .40), (.16, 1., .36), (0, -.36, 1.)), (.28, (-.38, -.06, .24), (-.22, 1., -.10), UP), (.6, None)]); return r.clip(cancel=.42)
@clip
def stagger():
    """the lift goes out of him: drops, toes drag, hauls himself back up the staff"""
    r = start('stagger', 1.6); t = r.ts; r.move([(0, (0, 0)), (.2, (.04, -.32)), (.55, (.05, -.66)), (1.0, (0, -.76)), (1.6, (0, -.78))])
    r.pelvis(d=[(0, (0, 0, 0)), (.12, (.02, .05, -.05)), (.48, (.06, -.21, .0)), (.62, (.06, -.18, .0)), (.92, (.05, -.19, .02)), (1.30, (0, .03, 0)), (1.6, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.12, (20, -18, 8)), (.50, (30, 16, 12)), (.95, (26, 18, 10)), (1.28, (4, -3, 0)), (1.6, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.13, (24, -24, 10)), (.52, (16, 30, 12)), (.70, (14, 25, 10)), (.96, (12, 29, 10)), (1.30, (0, -6, 0)), (1.6, (0, 0, 0))]); r.head([(0, (0, 0, 0)), (.11, (10, 28, 10)), (.26, (-8, -26, -10)), (.56, (0, 26, 8)), (.96, (0, 20, 6)), (1.28, (0, -14, 0)), (1.6, (0, 0, 0))])
    legs(r, [(0, 0.), (.16, -.28), (.50, .10), (.92, .22), (1.30, -.04), (1.6, 0.)], [(0, 0.), (.16, .10), (.50, .20), (.92, .20), (1.30, .0), (1.6, 0.)], [(0, 0.), (.2, .08), (.55, -.08), (1.6, 0.)])
    left(r, [(0, None), (.12, (.48, .16, .20)), (.52, (.26, -.44, .22)), (.72, (.24, -.40, .30)), (.95, (.25, -.42, .26)), (1.30, (.24, -.06, .34)), (1.6, None)], face=[(0, (.25, -1., .1)), (.5, (1., .1, .2)), (.95, (1., .1, .2)), (1.3, (.25, -1., .1)), (1.6, (.25, -1., .1))])
    staff(r, [(0, None), (.13, (-.36, .16, .34), (.05, 1., .55), (0, -.55, 1.)), (.50, (-.34, .02, .36), (-.42, 1., -.10), UP), (.95, (-.34, .04, .36), (-.38, 1., -.06), UP), (1.30, (-.34, .05, .34), (-.06, 1., .10), UP), (1.6, None)]); r.wrists((62, 30, 95)); return r.clip(cancel=1.35, fx=[dict(t=.50, id='toes_drag')])
@clip
def parried():
    """the staff is struck out of its arc: it drags the arm up and wide, he hangs open like a torn curtain until ~1.25 s"""
    r = start('parried', 1.8); t = r.ts; r.move([(0, (0, 0)), (.16, (-.04, -.30)), (.50, (-.06, -.56)), (1.15, (-.04, -.64)), (1.8, (0, -.64))])
    r.pelvis(d=[(0, (0, 0, 0)), (.10, (-.02, .06, -.06)), (.42, (-.03, -.06, -.03)), (.80, (-.02, .01, -.03)), (1.18, (-.02, -.04, -.03)), (1.48, (0, .02, 0)), (1.8, (0, 0, 0))], rot=[(0, (0, 0, 0)), (.10, (-26, -16, 8)), (.32, (-36, -22, 9)), (.70, (-26, -12, 3)), (1.16, (-31, -16, 6)), (1.48, (-6, 5, -2)), (1.8, (0, 0, 0))])
    r.spine([(0, (0, 0, 0)), (.11, (-22, -26, 10)), (.34, (-30, -32, 10)), (.72, (-20, -20, 0)), (1.17, (-25, -25, 6)), (1.50, (-4, 6, -2)), (1.8, (0, 0, 0))]); r.head([(0, (0, 0, 0)), (.09, (22, 28, 10)), (.24, (22, -16, -12)), (.50, (34, 10, 8)), (1.16, (36, 6, 10)), (1.46, (10, -8, -2)), (1.8, (0, 0, 0))])
    legs(r, [(0, 0.), (.14, -.26), (.44, .14), (.78, -.07), (1.15, .04), (1.48, -.03), (1.8, 0.)], [(0, 0.), (.14, .09), (.44, .02), (1.8, 0.)], [(0, 0.), (.2, -.07), (.6, .05), (1.1, -.03), (1.8, 0.)])
    left(r, [(0, None), (.12, (.48, .10, .18)), (.34, (.55, .06, .0)), (.74, (.51, -.12, .10)), (1.16, (.53, -.04, .06)), (1.48, (.30, -.18, .30)), (1.8, None)], face=[(0, (.25, -1., .1)), (.34, (.5, -.7, -.5)), (1.16, (.5, -.7, -.5)), (1.5, (.25, -1., .1)), (1.8, (.25, -1., .1))])
    staff(r, [(0, None), (.14, (-.41, .12, .20), (-.42, 1., -.30), (0, .3, 1.)), (.32, (-.45, .20, .02), (-.88, .84, -.60), (0, .5, 1.)), (.68, (-.46, .02, .14), (-.70, 1., -.46), (0, .45, 1.)), (1.16, (-.46, .12, .08), (-.84, .94, -.56), (0, .5, 1.)), (1.48, (-.38, -.02, .32), (-.20, 1., .02), UP), (1.8, None)]); r.wrists((62, 30, 95)); return r.clip(cancel=1.45, swoosh=[.05])
@clip
def death():
    """pulled up by the throat of the thing that carried him, held, and then it lets go"""
    r = start('death', 2.9); t = r.ts; k = ease(t, 1.12, 1.52); kn = ease(t, 1.10, 1.46); r.move([(0, (0, 0)), (.3, (0, -.10)), (1.1, (0, -.12)), (1.6, (0, -.06)), (2.9, (0, -.06))]); Y = .865+HOV-.05
    r.pelvis(d=[(0, (0, 0, 0)), (.14, (0, -.03, -.03)), (.60, (0, .19, -.02)), (1.06, (0, .23, -.02), 's'), (1.44, (0, .44-Y, -.03)), (1.54, (0, .33-Y, -.08)), (1.66, (.01, .35-Y, -.09)), (1.95, (.02, .24-Y, -.15)), (2.3, (.02, .215-Y, -.17), 's'), (2.9, (.02, .215-Y, -.17))], rot=[(0, (0, 0, 0)), (.16, (8, 8, 0)), (.60, (8, -15, 3)), (1.06, (8, -19, 4), 's'), (1.44, (8, 2, 0)), (1.60, (6, 14, 0)), (1.95, (4, 36, -3)), (2.3, (4, 40, -4), 's'), (2.9, (4, 40, -4))])
    r.spine([(0, (0, 0, 0)), (.14, (4, 12, 0)), (.60, (6, -26, 4)), (1.06, (6, -34, 5), 's'), (1.40, (4, -18, 2)), (1.60, (2, 20, 0)), (1.95, (-4, 50, -5)), (2.12, (-4, 47, -5)), (2.4, (-4, 55, -6), 's'), (2.9, (-4, 55, -6))]); r.head([(0, (0, 0, 0)), (.14, (0, 14, 0)), (.55, (0, -30, 10)), (1.06, (0, -38, 14), 's'), (1.42, (0, -30, 8)), (1.62, (0, 20, 4)), (1.98, (0, 8, -8)), (2.1, (0, 14, -8)), (2.4, (0, 12, -10), 's'), (2.9, (0, 12, -10))]); h = bump(t, .55, .7, 1.0, 1.12); r.spine(np.stack([1.6*np.sin(80*t), 1.2*np.sin(66*t+1), 1.4*np.sin(72*t+2)], 1)*h[:, None])
    legs(r, [(0, 0.), (.2, -.04), (.62, .12), (1.06, .16), (1.5, .16)], [(0, 0.), (.2, .05), (.62, -.03), (1.06, -.03), (1.4, .08)], 0., [(0, 0.), (.6, .015), (2.9, .015)])
    for n, sg in (('l', 1), ('r', -1)):
        f = r.foot[n]; e = kn; p = r.rp+np.stack([sg*.11+0*t, .10-.05*ease(t, 1.5, 1.95), -.40+0*t], 1); q = R.from_euler('YXZ', np.stack([-sg*8+0*t, 70+88*ease(t, 1.44, 1.90), 0*t], 1), degrees=True); f['p'] = f['p']*(1-e)[:, None]+p*e[:, None]; f['q'] = f['q']*powr(f['q'].inv()*q, e); f['ball'] = f['q']; f['pole'] = unit(f['pole']*(1-e)[:, None]+np.array([sg*.22, KY, 1.])*e[:, None])
    left(r, [(0, None), (.16, (.16, -.10, .32)), (.58, (.52, .26, .02)), (1.06, (.54, .30, -.02), 's'), (1.40, (.46, .20, .10)), (1.62, (.34, -.20, .30)), (1.95, (.30, -.19, .44)), (2.12, (.30, -.17, .45)), (2.4, (.30, -.21, .47), 's'), (2.9, (.30, -.21, .47))], face=[(0, (.25, -1., .1)), (1.1, (.2, -.8, -.6)), (1.9, (.2, 1., .1)), (2.9, (.2, 1., .1))], space=0.)
    Xs = r.solve_pos()[:, IX['spine_03']]; fl = lambda tt, x, y, z: tuple(np.array([x, y, z])-Xs[int(tt*60)])
    staff(r, [(0, None), (.16, (-.30, -.06, .34), (.06, 1., .22), UP), (.58, (-.50, .24, .12), (-.06, 1., -.02), UP), (1.06, (-.52, .28, .10), (-.10, 1., -.06), UP, 's'), (1.26, (-.46, .16, .24), (-.55, 1., -.30), (0, .3, 1.)), (1.42, (-.42, .04, .36), (-1., .55, -.18), (.0, .3, 1.)), (1.62, fl(1.62, -.40, .42, .42), (-1., .24, .25), (.25, .0, 1.)), (1.88, fl(1.88, -.36, .15, .44), (-1., .12, .75), (.75, 0, 1.)), (1.96, fl(1.96, -.36, .175, .44), (-1., .17, .75), (.75, 0, 1.)), (2.08, fl(2.08, -.36, .15, .44), (-1., .12, .75), (.75, 0, 1.), 's'), (2.9, fl(2.89, -.36, .15, .44), (-1., .12, .75), (.75, 0, 1.))]); r.wrists((62, 30, 95))
    r.__class__ = Rig; r.heels = False
    return r.clip(fx=[dict(t=.30, id='ash_rise'), dict(t=1.12, id='let_go'), dict(t=1.52, id='body_fall'), dict(t=1.88, id='staff_fall'), dict(t=2.1, id='ash_dissolve')])
ORDER = ['idle', 'move', 'cast', 'cast_rain', 'blink_out', 'blink_in', 'swipe', 'hit', 'stagger', 'parried', 'death']
def show(names, out, **k): sheet_([get(n) for n in names], out, **SH(**k))
FIT = lambda: fitter('cantor', 'staff', SC)
KY = .5; FF = (.25, -1., .1)
def build(): return write_lib('cantor', [get(n) for n in ORDER], {}, BL, fit=FIT())
