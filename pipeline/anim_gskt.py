"""gskt.glb: claymore (gs_*) and katana (kt_*) combat clips. Animator: gskt.
  python anim_gskt.py                      build everything -> game/anim/gskt.glb + gskt.json
  python anim_gskt.py look <clip,...> [views] [n] [t0 t1]   contact sheet -> SCRATCH/out/anim-gskt/<clip>.jpg"""
import sys, os, json
os.environ.setdefault('OMP_NUM_THREADS', '2')
from anim_gskt_lib import *
from anim_gskt_lib import _hands
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUTD = SCRATCH+'/out/anim-gskt'; os.makedirs(OUTD, exist_ok=True)
def _wj():
    d = dict(claymore=dict(offhand_y=-.19, trail=dict(tip_y=1.40), weight_kg=4.6), katana=dict(offhand_y=-.135, trail=dict(tip_y=.835), weight_kg=1.2))
    try: d.update(json.load(open(ROOT+'/game/weapons/weapons.json')))
    except Exception: pass
    return [(d[n]['offhand_y'], d[n]['trail']['tip_y'], d[n]['weight_kg']) for n in ('claymore', 'katana')]
(GS_OY, GS_TIP, GS_KG), (KT_OY, KT_TIP, KT_KG) = _wj()
# ---------- stances: first pose of the locomotion idles, so that every blend out of / into the stance is invisible ----------
def stance(s):
    import pickle
    p = ROOT+'/game/anim/loco.glb'; k = f'{SCRATCH}/out/anim-loco/cache/{s}_idle.pkl'; c = None
    if os.path.exists(p):
        try: c = next(v for n, v in load_clips(p, SK).items() if n.replace('-loop', '') == s+'_idle')
        except Exception as e: print('loco.glb not usable yet:', e)
    if c is None and os.path.exists(k): c = pickle.load(open(k, 'rb'))
    g = grab(c, 0); g['par'] = arm_par(c, 0); g['clavL'], g['clavR'] = dict(gs=((6, -4), (4, -3)), kt=((3, -3), (3, -3)))[s]; return g, c
GS, GS_REF = stance('gs'); KT, KT_REF = stance('kt')
def shift(p, dz=0., dx=0.):
    """pose moved in the world"""
    o = dict(p); h = p['hips']; o['hips'] = (h[0]+dx, h[1], h[2]+dz)
    for n in ('bl', 'br'): b = p[n]; o[n] = (b[0]+dx, b[1]+dz, *b[2:])
    return o
I0 = dict
FX = lambda sw: {**sw, 'fix': True}      # weapon key the ergonomics pass must not touch
def ch(p, *names): return {**{n: p[n] for n in names}, **({k: p[k] for k in ('par', 'clavL', 'clavR') if k in p} if 'sw' in names else {})}
CLIPS = {}
def _apar(n): return CLIPS[n]().pose(0)['par']      # arm posture of the hold loop: charge ends in it, release starts from it
def clip(f):
    memo = []
    def g():
        if not memo: memo.append(f())
        return memo[0]
    g.__doc__ = f.__doc__; CLIPS[f.__name__] = g; return g

# ======================================================================= CLAYMORE
@clip
def gs_l1():
    """Oberhau from the right: the hips throw 4.6 kg of steel through a wide falling arc and the sword drags him round after it."""
    p = Perf('gs_l1', 1.8, GS_OY); I = GS; bl, br = I['bl'], I['br']
    p.k(0, **I, lh='grip')
    # gather: weight sinks into the right leg, the blade travels up and back over the right shoulder
    p.k(.18, hips=(-.03, -.11, -.05), pel=(-36, 5, 2), chest=(-50, 8, 3), look=(4, 2, 0), sw=D((-.24, 1.05, .24), (-.55, .62, .56)))
    p.k(.40, hips=(-.075, -.17, -.12), pel=(-54, 6, 4), chest=(-82, 4, 7), look=(4, 3, 0), sw=S((-.35, 1.36, .02), 52, 136, free=True))
    p.k(.60, hips=(-.085, -.195, -.14), pel=(-57, 6, 4), chest=(-88, 4, 8), look=(4, 3, 0), sw=S((-.37, 1.38, -.01), 52, 148, free=True))
    # drive: left foot steps out, hips open first, the blade lags behind the hands; then the arms are thrown long at the target
    p.k(.69, lead=1, hips=(-.03, -.20, .08), pel=(-32, 9, 3), chest=(-68, 11, 5), look=(2, 4, 0), sw=S((-.35, 1.37, .16), 50, 134))
    p.k(.765, lead=1, hips=(.02, -.24, .27), pel=(4, 13, 0), chest=(-32, 19, 1), look=(0, 6, 0), sw=S((-.26, 1.30, .48), 53, 100))
    p.k(.815, lead=1, hips=(.035, -.265, .335), pel=(19, 15, -2), chest=(-4, 25, -2), look=(-2, 8, 0), sw=S((-.13, 1.15, .67), 56, 58))
    p.k(.855, lead=1, hips=(.045, -.28, .365), pel=(27, 16, -2), chest=(18, 28, -3), look=(-3, 8, 0), sw=S((.03, 1.00, .73), 59, 10))
    p.k(.895, lead=1, hips=(.05, -.285, .385), pel=(34, 16, -3), chest=(36, 28, -5), look=(-4, 8, 0), sw=S((.18, .90, .62), 62, -34, free=20))
    p.k(.95, lead=1, hips=(.06, -.285, .395), pel=(41, 15, -4), chest=(52, 25, -7), look=(-4, 7, 0), sw=S((.30, .88, .42), 66, -72, free=30))
    # the sword keeps going, drags shoulders and right heel round, hangs there (combo window)
    p.k(1.12, hips=(.07, -.27, .40), pel=(50, 13, -5), chest=(68, 20, -9), look=(-3, 6, 0), sw=D((.39, .95, .11), (.66, -.10, -.74)))
    p.k(1.24, hips=(.07, -.26, .40), pel=(50, 12, -5), chest=(70, 18, -8), look=(-3, 5, 0), sw=D((.39, .98, .09), (.60, -.04, -.80)))
    E = shift(I, .47)
    p.k(1.46, hips=(.03, -.18, .43), pel=(14, 9, -2), chest=(22, 14, -3), look=(0, 4, 0), sw=D((.16, 1.02, .34), (.68, .30, .67)))
    p.k(1.8, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    b = p.step('bl', .57, .80, (bl[0]+.05, bl[1]+.56, 12, 0, 0), .08, bl); p.k(1.48, bl=b); p.step('bl', 1.50, 1.72, E['bl'], .03, b, roll=14, back=True)
    p.k(0, br=br); p.k(.64, br=br); p.k(.90, br=(br[0], br[1]+.01, -20, 0, 36)); p.k(1.22, br=(br[0], br[1]+.03, -10, 0, 44)); p.step('br', 1.24, 1.52, E['br'], .05, (br[0], br[1]+.03, -10, 0, 44)); p.k(1.8, br=E['br'], bl=E['bl'])
    return p

@clip
def gs_l2():
    """Backhand: he lets the sword's own swing coil him to the left, then walks THROUGH the cut with the right leg."""
    p = Perf('gs_l2', 1.75, GS_OY); I = CLIPS['gs_l1']().pose(1.18); bl, br = I['bl'], I['br']; z = I['hips'][2]
    p.k(0, **I, lh='grip')
    p.k(.24, hips=(.075, -.23, z), pel=(46, 8, -6), chest=(62, 10, -9), look=(6, 3, 0), sw=D((.34, 1.08, .27), (.48, .86, .02), (.6, -.3, .4), free=60))
    p.k(.37, hips=(.09, -.24, z+.0), pel=(50, 8, -6), chest=(74, 8, -11), look=(6, 3, 0), sw=S((.38, 1.24, .20), -48, 122, free=20))
    p.k(.455, lead=1, hips=(.085, -.24, z+.04), pel=(42, 9, -5), chest=(74, 10, -10), look=(5, 3, 0), sw=S((.38, 1.21, .15), -62, 140, free=20))
    p.k(.52, lead=1, hips=(.055, -.225, z+.22), pel=(20, 10, -3), chest=(54, 14, -7), look=(4, 4, 0), sw=S((.34, 1.16, .28), -72, 124, free=10))
    p.k(.58, lead=1, hips=(.02, -.24, z+.42), pel=(-5, 12, 0), chest=(22, 18, -3), look=(2, 6, 0), sw=S((.22, 1.08, .50), -77, 82))
    p.k(.625, lead=1, hips=(-.01, -.24, z+.53), pel=(-20, 13, 2), chest=(-4, 20, 1), look=(2, 7, 0), sw=S((.08, 1.03, .60), -80, 36))
    p.k(.665, lead=1, hips=(-.03, -.245, z+.60), pel=(-30, 13, 3), chest=(-26, 21, 4), look=(3, 7, 0), sw=S((-.11, .98, .55), -82, -12))
    p.k(.71, lead=1, hips=(-.045, -.25, z+.655), pel=(-38, 13, 3), chest=(-44, 21, 5), look=(4, 7, 0), sw=S((-.27, .95, .40), -83, -54, free=30))
    p.k(.80, lead=1, hips=(-.05, -.255, z+.70), pel=(-47, 12, 4), chest=(-62, 18, 7), look=(4, 6, 0), sw=D((-.40, .94, .17), (-.93, .30, -.10), (-.36, -.93, .05), free=60))
    p.k(.96, hips=(-.055, -.25, z+.72), pel=(-54, 11, 4), chest=(-72, 15, 8), look=(3, 5, 0), sw=D((-.39, .94, .05), (-.60, .28, -.75), (-.75, -.57, .32), free=40))
    p.k(1.10, hips=(-.05, -.245, z+.72), pel=(-54, 10, 4), chest=(-73, 14, 7), look=(3, 5, 0), sw=D((-.40, .93, .03), (-.50, .29, -.81), (-.83, -.42, .32), free=40))
    E = shift(I0(GS), z+.78)
    p.k(1.36, hips=(-.03, -.17, z+.73), pel=(-40, 7, 2), chest=(-46, 10, 3), look=(1, 4, 0), sw=D((-.28, 1.00, .22), (-.86, .10, .42)))
    p.k(1.75, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    b = p.step('br', .33, .62, (-.13, z+1.06, -14, 0, 0), .09, br); p.k(1.20, br=b); p.step('br', 1.25, 1.48, E['br'], .05, b, roll=12, back=True)
    p.k(.46, bl=bl); p.k(.72, bl=(bl[0], bl[1]+.02, 0, 0, 36)); p.k(.98, bl=(bl[0], bl[1]+.05, -8, 0, 46)); c = p.step('bl', 1.0, 1.26, E['bl'], .07, (bl[0], bl[1]+.05, -8, 0, 46)); p.k(1.75, bl=E['bl'], br=E['br'])
    return p

# ---- heavy: overhead slam
def _gs_high(t=0.):
    """hilt a hand's breadth above and right of the helmet, blade cocked up and back over the right shoulder (a clear diagonal for the camera behind him), belly long like a drawn bow"""
    I = GS; return dict(clavL=I['clavL'], clavR=I['clavR'], hips=(-.05, -.12+.006*t, -.13), pel=(-34, -5, 3), chest=(-40, -15, 5), look=(2, 5, 0), sw=S((-.15, 1.77, .02), 20, 150+3*t, free=True), bl=(I['bl'][0], I['bl'][1]-.05, 4, 0, 16), br=I['br'])
@clip
def gs_h_charge():
    p = Perf('gs_h_charge', .55, GS_OY); p.k(0, root=0); p.k(.55, root=0); I = GS; p.k(0, **I, lh='grip'); H = _gs_high(); H['sw'] = dict(pos=H['sw']['pos'], q=_gs_high_q())
    p.k(.13, hips=(-.02, -.12, -.04), pel=(-30, 6, 1), chest=(-28, 14, 2), look=(1, 4, 0), sw=D((-.12, .92, .33), (-.22, .10, .97)))
    p.k(.30, hips=(-.045, -.13, -.10), pel=(-33, 0, 2), chest=(-36, -2, 4), look=(1, 4, 0), sw=S((-.17, 1.47, .27), 18, 96, free=True))
    p.k(.55, **ch(H, 'hips', 'pel', 'chest', 'look', 'sw'), par=_apar('gs_h_hold')); p.k(0, br=I['br']); p.step('bl', .12, .42, H['bl'], .03, I['bl'], roll=16, back=True); p.k(.55, br=H['br']); return p
@clip
def gs_h_hold():
    p = Perf('gs_h_hold', 1.2, GS_OY, loop=True); p.ergo = 0.
    for i in range(7):
        t = i*.2; H = _gs_high(); w = np.sin(2*np.pi*t/1.2); w2 = np.sin(2*np.pi*t/1.2+1.2); h = H['hips']; H['hips'] = (h[0]+.004*w2, h[1]-.006*w, h[2]-.004*w); H['chest'] = (-40+.8*w2, -15-1.6*w, 5); H['pel'] = (-34, -5-.5*w, 3)
        H['sw'] = S((-.15, 1.77+.008*w, .02-.006*w), 20, 150+2.6*w2, free=False); p.k(t, **H, lh='grip')
    q = _gs_high_q(); p.tr['sq'].k = [(a, q*R.from_euler('x', 2.2*np.sin(2*np.pi*a/1.2+1.2), degrees=True), c) for a, b, c in p.tr['sq'].k]; return p
_HQ = {}
def _hq(I, oy, H):
    """hilt roll above the head, chosen once from the way up"""
    p = Perf('q', .5, oy); p.k(0, **{k: v for k, v in I.items() if k != 'par'}, lh='grip'); p.k(.27, sw=S((H['sw']['pos'][0]*.8, 1.46, .26), 10, 96, free=True)); p.k(.5, **ch(H, 'hips', 'pel', 'chest', 'look', 'sw', 'bl', 'br')); p.ergo = 0.; p._autoroll(); return p.tr['sq'].k[-1][1]
def _gs_high_q():
    if 'gs' not in _HQ: _HQ['gs'] = _hq(GS, GS_OY, _gs_high())
    return _HQ['gs']
def _tear(p, t0, T, bl, br):
    """after a slam: the blade is torn out of the ground to his left, hangs behind him in exactly the pose the backhand starts from (the game chains every heavy into light 2), then the first cut's own way home.
    t0: hands start to pull, T: hanging pose, bl/br: planted feet; the clip ends at T+.62"""
    W = CLIPS['gs_l1']().pose(1.18); W = shift(W, bl[1]-W['bl'][1]); o = bl[1]-(GS['bl'][1]+.56); hz = W['hips'][2]; E = shift(GS, .47+o); a = T-t0
    p.k(t0+.28*a, hips=(.02, -.325, hz+.02), pel=(10, 21, 0), chest=(10, 36, 0), look=(0, 8, 0), sw=S((.07, .65, .60), 58, -32, free=60))
    p.k(t0+.52*a, hips=(.045, -.31, hz+.02), pel=(26, 18, -2), chest=(32, 31, -4), look=(-1, 7, 0), sw=S((.21, .77, .55), 70, -62, free=60))
    p.k(t0+.76*a, hips=(.06, -.29, hz+.01), pel=(40, 15, -4), chest=(52, 25, -7), look=(-3, 7, 0), sw=S((.32, .87, .36), 75, -96, free=50))
    p.k(T, **ch(W, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    p.k(T+.06, hips=(.07, -.26, hz), pel=(50, 12, -5), chest=(70, 18, -8), look=(-3, 5, 0), sw=D((.39, .98, .09), (.60, -.04, -.80)))
    p.k(T+.28, hips=(.03, -.18, .43+o), pel=(14, 9, -2), chest=(22, 14, -3), look=(0, 4, 0), sw=D((.16, 1.02, .34), (.68, .30, .67)))
    p.k(T+.62, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    p.k(T+.30, bl=bl); p.step('bl', T+.32, T+.54, E['bl'], .03, bl, roll=14, back=True); w = tuple(W['br']); p.k(t0-.06, br=br); p.drag('br', t0-.04, T-.06, w, br, .02); p.k(T+.05, br=w); p.step('br', T+.06, T+.34, E['br'], .05, w); p.k(T+.62, br=E['br'], bl=E['bl']); return p
@clip
def gs_h_rel():
    """step, whole trunk folds over the hilt, blade bites the ground, he wrenches it out"""
    p = Perf('gs_h_rel', 2.04, GS_OY); I = GS; H = _gs_high(); H['sw'] = dict(pos=H['sw']['pos'], q=_gs_high_q()); bl, br = H['bl'], H['br']; p.k(0, **H, par=_apar('gs_h_hold'), lh='grip')
    p.k(.12, hips=(-.055, -.14, -.12), pel=(-36, -7, 3), chest=(-44, -19, 5), look=(2, 6, 0), sw=S((-.15, 1.77, -.03), 20, 164, free=40))
    p.k(.26, lead=1, hips=(-.01, -.17, .14), pel=(-20, 4, 2), chest=(-30, -4, 4), look=(1, 8, 0), sw=S((-.13, 1.80, .20), 16, 140, free=30))
    p.k(.36, lead=1, hips=(.02, -.24, .33), pel=(-4, 18, 1), chest=(-12, 20, 2), look=(0, 12, 0), sw=S((-.09, 1.56, .57), 11, 98))
    p.k(.43, lead=1, hips=(.03, -.31, .42), pel=(3, 25, 0), chest=(0, 36, 0), look=(0, 15, 0), sw=FX(S((-.05, 1.19, .74), 7, 58)))
    p.k(.485, sw=FX(S((-.03, .76, .78), 6, 16))); p.k(.53, sw=FX(S((-.02, .47, .73), 5, -19.5))); p.k(.55, sw=FX(S((-.02, .46, .725), 5, -20.5))); p.k(.53, hips=(.03, -.39, .47), pel=(8, 33, 0), chest=(6, 59, 0), look=(0, 14, 0))
    p.k(.62, hips=(.03, -.37, .475), pel=(9, 30, 0), chest=(7, 55, 0), look=(0, 12, 0), sw=FX(S((-.02, .47, .72), 5, -21)))
    p.k(.88, stop=True, hips=(.03, -.375, .47), pel=(8, 31, 0), chest=(5, 56, 0), look=(0, 10, 0), sw=FX(S((-.02, .46, .725), 5, -20.5)))
    # wrench: hips drop back, straight arms, then the blade jerks loose
    p.k(1.02, hips=(.0, -.335, .41), pel=(-6, 21, 1), chest=(-10, 38, 2), look=(0, 8, 0), sw=S((-.04, .57, .58), 6, -20))
    b = p.step('bl', .13, .42, (.14, bl[1]+.68, 8, 0, 0), .13, bl)
    p.k(.18, br=br); p.k(.52, br=(br[0], br[1], -16, 0, 46)); return _tear(p, 1.02, 1.42, b, (br[0], br[1], -16, 0, 45))

# ---- running: leaping cleave. Take-off right, body drawn like a bow in the air, lands left foot first with the cut
@clip
def gs_run():
    p = Perf('gs_run', 1.7, GS_OY); I = GS; c = lambda **k: k
    # the sprint carries the hilt in front of the chest, blade over the right pauldron, left arm pumping: start there, the left hand joins on the first step
    p.k(0, hips=(0, -.09, 0), pel=(-6, 16, 0), chest=(-10, 25, 1), look=(0, 6, 0), sw=D((-.19, 1.17, .44), (-.24, .72, -.65), (.7, .5, .3), free=60), lh=LH((.24, 1.02, .28), (-.35, .30, .88), (-.85, -.3, -.3)))
    p.k(.13, hips=(-.03, -.19, .50), pel=(-20, 11, 2), chest=(-34, 12, 4), look=(2, 3, 0), sw=S((-.30, 1.31, .30), 36, 130, free=60), lh='grip')
    p.k(.27, hips=(-.03, -.02, 1.02), pel=(-30, -2, 2), chest=(-46, -10, 5), look=(2, 6, 0), sw=S((-.20, 1.78, .16), 28, 146, free=60))
    p.k(.40, hips=(-.01, .16, 1.55), pel=(-32, -8, 3), chest=(-44, -20, 5), look=(1, 12, 0), sw=S((-.19, 1.98, .05), 26, 158, free=60))
    p.k(.53, lead=1, hips=(.0, .13, 2.02), pel=(-20, 8, 2), chest=(-30, 2, 4), look=(0, 18, 0), sw=S((-.17, 1.95, .26), 26, 138, free=30))
    p.k(.63, lead=1, hips=(.02, -.06, 2.34), pel=(-2, 20, 1), chest=(-12, 24, 2), look=(0, 18, 0), sw=S((-.12, 1.66, .62), 28, 98))
    p.k(.69, lead=1, hips=(.03, -.21, 2.48), pel=(8, 25, 0), chest=(4, 36, -1), look=(0, 14, 0), sw=S((-.05, 1.26, .81), 33, 48))
    p.k(.735, lead=1, hips=(.035, -.29, 2.56), pel=(16, 26, -1), chest=(16, 41, -3), look=(-1, 13, 0), sw=S((.05, 1.00, .84), 39, 4))
    p.k(.78, lead=1, hips=(.04, -.335, 2.61), pel=(22, 26, -1), chest=(27, 41, -4), look=(-2, 12, 0), sw=S((.20, .87, .80), 47, -32, free=20))
    p.k(.86, lead=1, hips=(.05, -.355, 2.66), pel=(29, 24, -2), chest=(40, 37, -6), look=(-3, 10, 0), sw=S((.35, .82, .58), 61, -64, free=30))
    p.k(1.00, hips=(.055, -.33, 2.69), pel=(34, 20, -3), chest=(48, 30, -7), look=(-3, 8, 0), sw=D((.29, .80, .30), (.80, -.26, -.42), (-.2, -.9, -.2), free=60))
    p.k(1.14, hips=(.05, -.31, 2.69), pel=(33, 18, -3), chest=(47, 27, -6), look=(-3, 7, 0), sw=D((.29, .82, .28), (.80, -.24, -.38), (-.2, -.9, -.2), free=60))
    E = shift(I, 2.74)
    p.k(1.38, hips=(.02, -.20, 2.72), pel=(8, 10, -1), chest=(12, 15, -2), look=(0, 4, 0), sw=D((.12, .98, .40), (.60, .22, .76)))
    p.k(1.7, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    # legs: right foot pushes off at .24, both trail, left reaches out and takes the landing, right skids in behind
    p.k(0, br=(-.10, .06, -6, .0, 30), bl=(.09, -.42, 6, .16, 60)); p.k(.02, br=(-.10, .10, -6, .04, 0))
    p.k(.08, br=(-.10, .42, -8, .03, -12)); p.k(.13, br=(-.10, .44, -8, 0, 0)); p.k(.19, br=(-.10, .44, -10, 0, 14)); p.k(.26, br=(-.10, .47, -12, .02, 58)); p.k(.34, br=(-.13, .92, -18, .26, 78)); p.k(.46, br=(-.15, 1.42, -24, .42, 82)); p.k(.58, br=(-.16, 1.84, -28, .26, 62)); p.k(.71, br=(-.17, 2.03, -30, .045, 46)); p.k(.76, br=(-.17, 2.07, -30, 0, 46))
    p.k(.14, bl=(.08, .30, 6, .22, 44)); p.k(.27, bl=(.10, 1.20, 6, .42, 6)); p.k(.40, bl=(.12, 1.92, 6, .50, -6)); p.k(.54, bl=(.13, 2.56, 6, .28, -14)); p.k(.63, bl=(.14, 2.84, 7, .05, -14)); p.k(.68, bl=(.14, 2.90, 8, 0, 0)); p.k(1.36, bl=(.14, 2.90, 8, 0, 0))
    p.step('bl', 1.38, 1.62, E['bl'], .04, (.14, 2.90, 8, 0, 0), roll=12); p.k(1.10, br=(-.17, 2.08, -24, 0, 48)); p.step('br', 1.12, 1.42, E['br'], .05, (-.17, 2.08, -24, 0, 48)); p.k(1.7, bl=E['bl'], br=E['br']); return p

# ---- out of the roll: still crouched, the blade trailing on the ground, one long rising cut that unfolds the body
@clip
def gs_roll():
    p = Perf('gs_roll', 1.45, GS_OY); I = GS; bl, br = (.13, .24, 8, 0, 0), (-.15, -.24, -38, 0, 34)
    # the roll ends with the blade low at the right knee: it is dragged back over the ground, then the legs throw it up
    p.k(0, hips=(-.03, -.33, 0), pel=(-26, 18, 2), chest=(-32, 34, 3), look=(2, 6, 0), sw=D((-.28, .68, .36), (-.80, -.25, .55), (-.25, -.9, -.2), free=60), lh='grip')
    p.k(.12, hips=(-.05, -.365, -.01), pel=(-40, 20, 3), chest=(-54, 33, 5), look=(4, 5, 0), sw=D((-.36, .68, .24), (-.92, -.16, -.36), (-.3, -.9, .3), free=60))
    p.k(.23, hips=(-.05, -.38, -.01), pel=(-46, 20, 3), chest=(-68, 32, 6), look=(4, 5, 0), sw=S((-.35, .69, .02), 109, 136, free=60))
    p.k(.31, hips=(-.05, -.38, .01), pel=(-46, 20, 3), chest=(-69, 32, 6), look=(4, 5, 0), sw=S((-.35, .69, .01), 111, 141, free=60))
    p.k(.39, lead=1, hips=(-.01, -.34, .17), pel=(-20, 18, 2), chest=(-46, 30, 4), look=(2, 5, 0), sw=S((-.33, .75, .22), 114, 112, free=20))
    p.k(.45, lead=1, hips=(.02, -.28, .28), pel=(6, 13, 0), chest=(-12, 23, 0), look=(0, 5, 0), sw=S((-.20, .88, .50), 117, 68))
    p.k(.495, lead=1, hips=(.035, -.24, .33), pel=(20, 9, -2), chest=(12, 15, -2), look=(-2, 3, 0), sw=S((-.03, 1.03, .66), 119, 22))
    p.k(.535, lead=1, hips=(.045, -.22, .36), pel=(29, 6, -3), chest=(30, 8, -3), look=(-3, 2, 0), sw=S((.14, 1.18, .63), 121, -22))
    p.k(.58, lead=1, hips=(.05, -.21, .375), pel=(36, 4, -3), chest=(43, 3, -4), look=(-3, 1, 0), sw=S((.27, 1.31, .49), 122, -54, free=20))
    p.k(.68, lead=1, hips=(.05, -.20, .39), pel=(42, 3, -3), chest=(56, 0, -5), look=(-3, 1, 0), sw=D((.35, 1.42, .32), (.52, .85, -.02), (.88, -.45, .2), free=60))
    p.k(.82, hips=(.05, -.20, .39), pel=(42, 3, -3), chest=(58, 1, -5), look=(-3, 2, 0), sw=D((.34, 1.47, .27), (.36, .80, -.48)))
    p.k(.92, hips=(.045, -.19, .39), pel=(38, 4, -3), chest=(52, 3, -4), look=(-2, 2, 0), sw=D((.30, 1.43, .29), (.38, .82, -.42)))
    E = shift(I, .44)
    p.k(1.14, hips=(.01, -.13, .43), pel=(2, 6, -1), chest=(4, 9, -1), look=(0, 3, 0), sw=D((.02, 1.12, .38), (.02, .62, .78)))
    p.k(1.45, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    b = p.step('bl', .26, .45, (bl[0]+.02, bl[1]+.44, 10, 0, 0), .06, bl); p.k(0, bl=bl, br=br); p.k(.32, br=br); p.drag('br', .38, .56, (br[0], br[1]+.20, -16, 0, 44), br); p.k(.88, br=(br[0], br[1]+.20, -14, 0, 44)); p.step('br', .90, 1.18, E['br'], .05, (br[0], br[1]+.20, -14, 0, 44)); p.k(1.45, br=E['br'], bl=b); p.step('bl', 1.16, 1.38, E['bl'], .03, b, roll=12); p.k(1.45, bl=E['bl']); return p

# ---- weapon art "Gravebreaker": one single 270 degree arc, from the tail guard over the crown into the earth
@clip
def gs_art():
    p = Perf('gs_art', 2.76, GS_OY, root_sigma=5); I = GS; bl, br = I['bl'], I['br']; p.k(0, **I, lh='grip')
    p.k(.18, hips=(-.03, -.17, -.04), pel=(-36, 8, 2), chest=(-46, 14, 4), look=(4, 3, 0), sw=D((-.26, .86, .22), (-.72, -.22, .55)))
    p.k(.36, hips=(-.05, -.33, -.06), pel=(-46, 22, 3), chest=(-66, 34, 6), look=(4, 0, 0), sw=S((-.37, .76, .05), 26, 200, free=90))
    p.k(.48, hips=(-.05, -.36, -.05), pel=(-47, 24, 3), chest=(-68, 37, 6), look=(4, -2, 0), sw=S((-.37, .73, .03), 26, 205, free=90))
    p.k(.60, hips=(-.03, -.10, .40), pel=(-34, 8, 2), chest=(-50, 8, 4), look=(3, -2, 0), sw=S((-.37, 1.24, .20), 27, 190, free=60))
    p.k(.72, hips=(-.02, .22, 1.02), pel=(-28, -8, 2), chest=(-42, -16, 4), look=(2, 8, 0), sw=S((-.22, 1.93, .15), 25, 170, free=60))
    p.k(.86, hips=(-.01, .38, 1.66), pel=(-26, -14, 2), chest=(-36, -28, 4), look=(1, 20, 0), sw=S((-.18, 2.20, .06), 22, 163, free=60))
    p.k(.99, lead=1, hips=(.0, .30, 2.16), pel=(-16, 6, 1), chest=(-24, -4, 3), look=(0, 28, 0), sw=S((-.15, 2.14, .28), 17, 134, free=30))
    p.k(1.08, lead=1, hips=(.02, .04, 2.42), pel=(-4, 22, 0), chest=(-10, 28, 1), look=(0, 24, 0), sw=S((-.10, 1.70, .62), 12, 90))
    p.k(1.135, lead=1, hips=(.03, -.17, 2.52), pel=(2, 30, 0), chest=(-2, 44, 0), look=(0, 20, 0), sw=FX(S((-.05, 1.16, .74), 8, 46)))
    p.k(1.175, sw=FX(S((-.03, .78, .75), 7, 9))); p.k(1.215, sw=FX(S((-.025, .48, .69), 6, -24))); p.k(1.235, sw=FX(S((-.025, .46, .68), 6, -26)))
    p.k(1.22, hips=(.03, -.42, 2.60), pel=(6, 35, 0), chest=(4, 63, 0), look=(0, 14, 0)); p.k(1.32, hips=(.03, -.40, 2.61), pel=(7, 33, 0), chest=(6, 59, 0), look=(0, 12, 0), sw=FX(S((-.025, .47, .675), 6, -26.5)))
    p.k(1.54, hips=(.03, -.405, 2.61), pel=(6, 34, 0), chest=(3, 61, 0), look=(0, 8, 0), sw=FX(S((-.025, .465, .675), 6, -26)))
    # wrench it out: first pull only bends him, the second one tears the ground open
    p.k(1.66, hips=(.02, -.39, 2.575), pel=(0, 29, 1), chest=(-4, 51, 1), look=(0, 6, 0), sw=FX(S((-.03, .52, .67), 6, -28)))
    p.k(1.72, hips=(.02, -.40, 2.58), pel=(1, 31, 1), chest=(-3, 55, 1), look=(0, 6, 0), sw=FX(S((-.03, .50, .67), 6, -27)))
    p.k(.44, bl=bl, br=br); p.k(.40, bl=bl); p.k(.54, bl=(bl[0], bl[1], 6, 0, 30)); p.k(.62, bl=(bl[0], bl[1]+.04, 6, .05, 62), br=(br[0], br[1]+.20, -44, .10, 60)); p.k(.76, bl=(.14, .82, 6, .40, 60), br=(-.16, .50, -36, .42, 84)); p.k(.90, bl=(.14, 1.62, 6, .50, 30), br=(-.17, 1.12, -32, .56, 88)); p.k(1.03, bl=(.14, 2.56, 7, .30, -8), br=(-.17, 1.72, -30, .36, 70)); p.k(1.11, bl=(.14, 2.88, 8, .07, -14), br=(-.17, 1.98, -28, .10, 52)); p.k(1.16, bl=(.14, 2.92, 9, 0, 0), br=(-.17, 2.06, -26, 0, 48))
    p.k(1.50, br=(-.17, 2.08, -24, 0, 50)); return _tear(p, 1.74, 2.14, (.14, 2.92, 9, 0, 0), (-.17, 2.08, -24, 0, 50))

# ---- guard: the claymore is the shield. Flat of the blade to the enemy, body folded in behind it
GE = (.80, .58, 0)
def _gs_guard(b=0., c=0.):
    I = GS; return dict(clavL=I['clavL'], clavR=I['clavR'], hips=(-.01, -.17-.004*b, -.03), pel=(-24, 9, 1), chest=(-14+.6*c, 15-1.2*b, 3), look=(2, 4, 0), sw=D((.07, 1.06+.006*b, .37), (-.58+.012*c, .78, .24), GE, free=12), bl=(I['bl'][0]+.01, I['bl'][1]+.06, 8, 0, 0), br=(I['br'][0]-.02, I['br'][1]-.05, -50, 0, 12))
def _loop(name, dur, pose, oy, n=8, start=None):
    """breathing loop around a pose function pose(breath, sway); the roll of the hilt is solved once and kept"""
    q = Perf('x', 2, oy); q.k(0, **pose(), lh='grip'); q.k(1, **pose()); q.k(2, **pose()); q.ergo = 0. if start is not None else 1.; q._autoroll(); q0 = pose()['sw']['q'].inv()*(start if start is not None else q.tr['sq'].k[1][1]); dp = q.tr['sp'].k[1][1]-np.asarray(pose()['sw']['pos'])
    p = Perf(name, dur, oy, loop=True); p.ergo = 0.
    for i in range(n+1):
        a = 2*np.pi*i/n; H = pose(np.sin(a), np.sin(a+1.1)); H['sw'] = dict(pos=np.asarray(H['sw']['pos'])+dp, q=H['sw']['q']*q0); p.k(dur*i/n, **H, lh='grip')
    return p
@clip
def gs_guard(): return _loop('gs_guard', 2.4, _gs_guard, GS_OY)
def _hit(name, dur, pose, oy, back, beats):
    """beats: [(t, sword offset, sword rot (yaw,pitch,roll), chest offset, pelvis offset, hips (dy,dz), look, shoulder lift)]. The shock is written into chest, shoulders, arms and head,
    because in the game only the bones above spine_01 of this clip are seen; legs and root are there for full-body use."""
    p = Perf(name, dur, oy); p.ergo = 0.; L0 = _loop('x', 2.4, pose, oy).pose(0); p.k(0, **L0, lh='grip'); s0 = L0['sw']; h, pl, cc = L0['hips'], np.asarray(L0['pel'], float), np.asarray(L0['chest'], float); cl = np.asarray(L0['clavR'], float); cL = np.asarray(L0['clavL'], float)
    for t, dp, dr, dc, dl, (hy, hz), lk, sl in beats: p.k(t, hips=h+np.array([0, hy, hz]), pel=pl+dl, chest=cc+dc, look=lk, sw=dict(pos=np.asarray(s0['pos'])+dp, q=R.from_euler('YXZ', dr, degrees=True)*s0['q']), clavR=cl+[-sl*.4, sl], clavL=cL+[-sl*.4, sl])
    e = shift(L0, -back); p.k(dur, **ch(e, 'hips', 'pel', 'chest', 'look', 'sw')); p.k(0, root=0); p.k(.03, root=0); p.k(.13, root=-back*.75); p.k(.25, root=-back); p.k(dur, root=-back)
    for f in ('bl', 'br'): a = np.array(L0[f]); p.k(.03, **{f: a}); p.k(.13, **{f: a+[0, -back*.75, 0, 0, 0]}); p.k(.25, **{f: a+[0, -back, 0, 0, 0]}); p.k(dur, **{f: e[f]})
    return p
@clip
def gs_guard_hit():
    """the blow lands on the flat: steel is driven into his shoulder, chest snaps back and to the right, shoulders jump to the ears, then he leans into it again"""
    B = .24; return _hit('gs_guard_hit', .5, _gs_guard, GS_OY, B, [
        (.04, (-.01, .03, -.13), (-10, -17, 9), (-13, -21, 5), (-3, 2, 0), (-.03, -.04), (-3, 10, 3), 9),
        (.10, (-.02, .01, -.15), (-13, -22, 12), (-17, -25, 7), (-4, 4, 0), (-.06, -B*.7), (-4, 13, 5), 11),
        (.19, (.0, -.03, -.08), (-6, -9, 6), (-8, -9, 4), (-3, 5, 0), (-.06, -B), (-2, 10, 2), 6),
        (.30, (.01, -.02, .02), (2, 4, -2), (2, 5, 0), (0, 2, 0), (-.03, -B), (0, 6, 0), 1)])

# ======================================================================= KATANA  (upright axis, sliding feet, nothing wasted, dead stops)
@clip
def kt_l1():
    """kesa-giri: hasso, then the right foot slides and the blade falls from the right collar bone to the left hip and STOPS"""
    p = Perf('kt_l1', .90, KT_OY); I = KT; bl, br = I['bl'], I['br']; p.k(0, **I, lh='grip')
    p.k(.10, hips=(-.005, -.06, -.02), pel=(-18, 2, 1), chest=(-22, 3, 1), look=(2, 2, 0), sw=D((-.09, 1.14, .28), (-.12, .84, .53)))
    p.k(.21, hips=(-.015, -.075, -.05), pel=(-28, 1, 2), chest=(-42, -1, 3), look=(3, 2, 0), sw=S((-.17, 1.40, .10), 36, 124, free=60))
    p.k(.27, hips=(-.015, -.09, -.045), pel=(-29, 1, 2), chest=(-44, -1, 3), look=(3, 2, 0), sw=S((-.17, 1.42, .08), 37, 134, free=40))
    p.k(.335, lead=1, hips=(.0, -.13, .14), pel=(-10, 5, 1), chest=(-24, 6, 2), look=(1, 4, 0), sw=S((-.14, 1.33, .30), 37, 92))
    p.k(.375, lead=1, hips=(.01, -.16, .25), pel=(4, 7, 0), chest=(-2, 12, 0), look=(0, 5, 0), sw=S((-.05, 1.13, .47), 37, 42))
    p.k(.41, lead=1, hips=(.015, -.18, .31), pel=(12, 8, -1), chest=(14, 15, -2), look=(-1, 6, 0), sw=S((.04, .94, .48), 37, -10))
    p.k(.45, lead=1, hips=(.02, -.19, .34), pel=(16, 8, -1), chest=(24, 16, -3), look=(-1, 6, 0), sw=S((.11, .83, .41), 38, -44, free=20))
    p.k(.50, hips=(.02, -.19, .345), pel=(17, 8, -1), chest=(26, 16, -3), look=(-1, 5, 0), sw=S((.125, .81, .385), 38, -50, free=20))
    p.k(.60, hips=(.02, -.18, .35), pel=(17, 8, -1), chest=(26, 15, -3), look=(-1, 4, 0), sw=S((.125, .82, .385), 38, -49, free=20))
    E = shift(I, .37); p.k(.90, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    p.k(0, bl=bl, br=br); p.k(.24, br=br); p.k(.29, br=(br[0], br[1]+.10, br[2], .02, -4)); p.k(.36, br=(br[0], br[1]+.42, -2, .022, -7)); p.k(.41, br=(br[0], br[1]+.52, -2, 0, 0)); p.k(.62, br=(br[0], br[1]+.52, -2, 0, 0)); p.drag('br', .62, .80, E['br'], (br[0], br[1]+.52, -2, 0, 0), .012)
    p.k(.30, bl=bl); p.k(.38, bl=(bl[0], bl[1]+.02, 14, 0, 36)); p.drag('bl', .40, .52, (bl[0], bl[1]+.18, 14, 0, 34), (bl[0], bl[1]+.02, 14, 0, 36), .015); p.k(.62, bl=(bl[0], bl[1]+.18, 14, 0, 32)); p.drag('bl', .60, .82, E['bl'], (bl[0], bl[1]+.18, 14, 0, 32), .02); p.k(.90, bl=E['bl'], br=E['br']); return p

@clip
def kt_l2():
    """gyaku kiri-age: the wrists turn the edge up, left foot passes, the same line is cut back upwards"""
    p = Perf('kt_l2', .88, KT_OY); I = CLIPS['kt_l1']().pose(.53); bl, br = I['bl'], I['br']; z = I['hips'][2]; p.k(0, **I, lh='grip')
    p.k(.10, hips=(.025, -.21, z+.03), pel=(24, 8, -2), chest=(38, 16, -4), look=(0, 5, 0), sw=D((.24, .77, .32), (.77, -.33, .55), (-.56, -.30, .76), free=40))
    p.k(.17, hips=(.03, -.22, z+.06), pel=(26, 8, -2), chest=(42, 16, -5), look=(0, 5, 0), sw=S((.25, .80, .30), -132, 72, free=20))
    p.k(.235, lead=1, hips=(.02, -.20, z+.25), pel=(10, 6, -1), chest=(22, 12, -2), look=(0, 4, 0), sw=S((.14, .90, .45), -138, 44))
    p.k(.275, lead=1, hips=(.01, -.18, z+.40), pel=(-6, 4, 0), chest=(0, 7, 0), look=(0, 2, 0), sw=S((.01, 1.04, .49), -140, 4))
    p.k(.315, lead=1, hips=(.0, -.165, z+.49), pel=(-18, 2, 1), chest=(-20, 2, 2), look=(1, 0, 0), sw=S((-.14, 1.24, .48), -140, -36, free=30))
    p.k(.365, lead=1, hips=(-.005, -.155, z+.54), pel=(-26, 1, 2), chest=(-36, -2, 3), look=(2, 0, 0), sw=D((-.26, 1.34, .34), (-.22, .85, .48), (-.93, -.02, -.36), free=40))
    p.k(.43, hips=(-.005, -.155, z+.555), pel=(-28, 1, 2), chest=(-40, -3, 3), look=(2, 0, 0), sw=D((-.30, 1.36, .28), (-.25, .87, .42), (-.92, -.04, -.40), free=40))
    p.k(.54, hips=(-.005, -.155, z+.555), pel=(-28, 1, 2), chest=(-40, -2, 3), look=(2, 0, 0), sw=D((-.30, 1.35, .29), (-.22, .87, .44), (-.92, -.02, -.39), free=40))
    E = shift(KT, z+.60); p.k(.88, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    b = p.step('bl', .10, .29, (.085, z+.90, 12, 0, 0), .05, bl, roll=34, toe=-8); p.k(.58, bl=b); p.k(0, br=br); p.k(.20, br=br); p.k(.31, br=(br[0], br[1]+.03, -24, 0, 40)); p.k(.54, br=(br[0], br[1]+.04, -26, 0, 44)); p.step('br', .54, .78, E['br'], .05, (br[0], br[1]+.04, -26, 0, 44), roll=44, toe=-6); p.k(.88, br=E['br'])
    p.drag('bl', .68, .84, E['bl'], b, .015); p.k(.88, bl=E['bl']); return p

@clip
def kt_l3():
    """ichimonji yoko-giri: blade wheels to the right shoulder, a long low step, one flat line at rib height, zanshin"""
    p = Perf('kt_l3', 1.10, KT_OY); I = CLIPS['kt_l2']().pose(.48); bl, br = I['bl'], I['br']; z = I['hips'][2]; p.k(0, **I, lh='grip')
    p.k(.13, hips=(-.02, -.14, z-.01), pel=(-36, 3, 2), chest=(-58, 4, 3), look=(4, 2, 0), sw=D((-.27, 1.27, .15), (-.68, .66, -.32), (-.72, -.45, .52), free=60))
    p.k(.23, hips=(-.025, -.17, z+.0), pel=(-40, 4, 2), chest=(-66, 6, 4), look=(4, 2, 0), sw=S((-.35, 1.22, .10), 80, 138, free=30))
    p.k(.30, lead=1, hips=(-.01, -.21, z+.20), pel=(-22, 7, 1), chest=(-46, 10, 2), look=(2, 4, 0), sw=S((-.33, 1.13, .26), 86, 106))
    p.k(.345, lead=1, hips=(.005, -.25, z+.38), pel=(0, 9, 0), chest=(-16, 14, 0), look=(0, 5, 0), sw=S((-.17, 1.03, .47), 88, 54))
    p.k(.385, lead=1, hips=(.015, -.28, z+.50), pel=(18, 9, -1), chest=(12, 16, -1), look=(-1, 6, 0), sw=S((.02, .98, .57), 90, 2))
    p.k(.425, lead=1, hips=(.02, -.295, z+.56), pel=(30, 9, -1), chest=(36, 15, -3), look=(-2, 6, 0), sw=S((.20, .96, .46), 91, -46))
    p.k(.48, lead=1, hips=(.02, -.30, z+.59), pel=(38, 8, -2), chest=(54, 13, -4), look=(-3, 5, 0), sw=S((.32, .97, .27), 92, -80, free=30))
    p.k(.57, hips=(.02, -.30, z+.60), pel=(41, 8, -2), chest=(60, 12, -4), look=(-3, 4, 0), sw=D((.35, .98, .19), (.86, -.02, -.44), (-.3, -.8, -.4), free=60))
    p.k(.76, hips=(.02, -.29, z+.60), pel=(40, 8, -2), chest=(58, 11, -4), look=(-3, 4, 0), sw=D((.345, .97, .20), (.87, -.04, -.40), (-.3, -.8, -.4), free=60))
    E = shift(KT, z+.64); p.k(.94, hips=(.01, -.15, z+.63), pel=(6, 4, -1), chest=(14, 5, -1), look=(0, 2, 0), sw=D((.10, 1.02, .34), (.42, .34, .84)))
    p.k(1.10, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    b = p.step('br', .16, .40, (-.10, z+.94, 0, 0, 0), .05, br, roll=38, toe=-10); p.k(.78, br=b); p.drag('br', .80, .98, E['br'], b, .015); p.k(1.10, br=E['br'])
    p.k(0, bl=bl); p.k(.28, bl=bl); p.k(.42, bl=(bl[0]+.02, bl[1]+.02, 34, 0, 42)); p.k(.76, bl=(bl[0]+.02, bl[1]+.03, 36, 0, 44)); p.step('bl', .76, .98, E['bl'], .03, (bl[0]+.02, bl[1]+.03, 36, 0, 44), roll=40, back=True); p.k(1.10, bl=E['bl']); return p

# ---- heavy: jodan -> kirioroshi
def _kt_jodan(b=0., c=0.):
    I = KT; return dict(clavL=I['clavL'], clavR=I['clavR'], hips=(0, -.045+.004*b, -.05), pel=(-10, -3, 0), chest=(-8+.5*c, -8-1.4*b, 0), look=(0, 1, 0), sw=S((-.02, 1.80+.007*b, .17-.004*b), 2, 132+1.6*c, free=True), bl=(I['bl'][0], I['bl'][1], 16, 0, 16), br=(I['br'][0], I['br'][1]-.09, -3, 0, 10))
@clip
def kt_h_charge():
    p = Perf('kt_h_charge', .42, KT_OY); p.k(0, root=0); p.k(.42, root=0); I = KT; H = _kt_jodan(); H['sw'] = dict(pos=H['sw']['pos'], q=_jq()); p.k(0, **I, lh='grip')
    p.k(.15, hips=(0, -.055, -.02), pel=(-11, 0, 0), chest=(-8, -1, 0), look=(0, 2, 0), sw=S((-.02, 1.25, .38), 2, 62, free=40)); p.k(.27, sw=S((-.02, 1.60, .31), 2, 106, free=40))
    p.k(.42, **ch(H, 'hips', 'pel', 'chest', 'look', 'sw'), par=_apar('kt_h_hold')); p.k(0, br=I['br'], bl=I['bl']); p.drag('br', .06, .30, H['br'], I['br'], .015); p.k(.42, bl=H['bl'], br=H['br']); return p
def _jq():
    if 'kt' not in _HQ: _HQ['kt'] = _hq(KT, KT_OY, _kt_jodan())
    return _HQ['kt']
@clip
def kt_h_hold(): return _loop('kt_h_hold', 1.6, _kt_jodan, KT_OY, start=_jq())
@clip
def kt_h_rel():
    """kirioroshi: hands go forward before they go down, the tip whips over and is caught dead at knee height"""
    p = Perf('kt_h_rel', 1.25, KT_OY); H = _kt_jodan(); H['sw'] = dict(pos=H['sw']['pos'], q=_jq()); bl, br = H['bl'], H['br']; p.k(0, **H, par=_apar('kt_h_hold'), lh='grip')
    p.k(.07, hips=(0, -.06, -.05), pel=(-11, -4, 0), chest=(-9, -11, 0), look=(0, 2, 0), sw=S((-.02, 1.81, .14), 2, 142, free=30))
    p.k(.15, lead=1, hips=(.0, -.10, .16), pel=(-9, 2, 0), chest=(-8, 0, 0), look=(0, 4, 0), sw=S((-.02, 1.79, .36), 2, 124, free=20))
    p.k(.20, lead=1, hips=(.0, -.16, .34), pel=(-8, 7, 0), chest=(-7, 11, 0), look=(0, 7, 0), sw=S((-.02, 1.54, .56), 1, 84))
    p.k(.24, lead=1, hips=(.0, -.21, .45), pel=(-8, 10, 0), chest=(-6, 18, 0), look=(0, 8, 0), sw=S((-.015, 1.20, .64), 1, 40))
    p.k(.275, lead=1, hips=(.0, -.24, .51), pel=(-8, 12, 0), chest=(-6, 23, 0), look=(0, 9, 0), sw=S((-.01, .94, .62), 0, 2))
    p.k(.305, sw=S((-.01, .78, .54), 0, -19)); p.k(.33, hips=(.0, -.255, .54), pel=(-8, 12, 0), chest=(-6, 24, 0), look=(0, 9, 0), sw=S((-.01, .755, .52), 0, -22))
    p.k(.40, hips=(.0, -.25, .545), pel=(-8, 11, 0), chest=(-6, 22, 0), look=(0, 7, 0), sw=S((-.01, .765, .52), 0, -20)); p.k(.62, hips=(.0, -.245, .545), pel=(-8, 11, 0), chest=(-6, 21, 0), look=(0, 5, 0), sw=S((-.01, .76, .52), 0, -20.5))
    # chiburi: one short flick to the right, then the point comes back to the throat line
    p.k(.74, hips=(-.005, -.20, .53), pel=(-14, 7, 1), chest=(-20, 12, 2), look=(1, 4, 0), sw=D((-.16, .90, .40), (-.34, .10, .93)))
    p.k(.82, hips=(-.005, -.18, .525), pel=(-18, 5, 1), chest=(-27, 8, 2), look=(1, 3, 0), sw=D((-.25, .84, .30), (-.52, -.52, .68))); p.k(.92, hips=(-.005, -.16, .525), pel=(-18, 4, 1), chest=(-26, 6, 2), look=(1, 3, 0), sw=D((-.25, .85, .29), (-.52, -.55, .65)))
    E = shift(KT, .52); p.k(1.25, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    b = p.step('br', .07, .27, (br[0], br[1]+.72, -2, 0, 0), .05, br, roll=20, toe=-9); p.k(.64, br=b); p.drag('br', .70, .92, E['br'], b, .015); p.k(1.25, br=E['br'])
    p.k(0, bl=bl); p.k(.14, bl=bl); p.k(.25, bl=(bl[0], bl[1]+.03, 12, 0, 40)); p.drag('bl', .27, .40, (bl[0], bl[1]+.24, 12, 0, 40), (bl[0], bl[1]+.03, 12, 0, 40), .02); p.k(.66, bl=(bl[0], bl[1]+.24, 12, 0, 38)); p.drag('bl', .68, .90, E['bl'], (bl[0], bl[1]+.24, 12, 0, 38), .025); p.k(1.25, bl=E['bl']); return p

# ---- running: blade trails low behind the right hip, one flat pass through the ribs while he runs on past
@clip
def kt_run():
    p = Perf('kt_run', 1.20, KT_OY, root_sigma=5); I = KT
    p.k(0, hips=(0, -.13, 0), pel=(-14, 14, 0), chest=(-26, 20, 2), look=(0, 5, 0), sw=D((-.28, .90, .04), (-.50, .04, -.86), (-.48, -.85, .2)), lh='grip')
    p.k(.13, hips=(-.01, -.20, .60), pel=(-26, 13, 1), chest=(-48, 20, 4), look=(2, 5, 0), sw=S((-.29, .92, -.02), 96, 146, free=40))
    p.k(.23, lead=1, hips=(-.01, -.25, 1.10), pel=(-22, 13, 1), chest=(-46, 21, 3), look=(2, 6, 0), sw=S((-.33, .96, .10), 94, 134, free=10))
    p.k(.29, lead=1, hips=(.0, -.27, 1.46), pel=(-4, 13, 0), chest=(-26, 22, 1), look=(0, 6, 0), sw=S((-.25, .97, .30), 92, 92))
    p.k(.33, lead=1, hips=(.01, -.28, 1.70), pel=(12, 13, 0), chest=(2, 22, -1), look=(-1, 6, 0), sw=S((-.09, .97, .54), 90, 42))
    p.k(.37, lead=1, hips=(.015, -.28, 1.93), pel=(24, 12, -1), chest=(28, 20, -3), look=(-2, 6, 0), sw=S((.10, .97, .54), 88, -10))
    p.k(.42, lead=1, hips=(.02, -.27, 2.18), pel=(34, 11, -2), chest=(50, 17, -4), look=(-3, 5, 0), sw=S((.28, .99, .34), 86, -62, free=20))
    p.k(.50, hips=(.02, -.25, 2.55), pel=(40, 10, -2), chest=(62, 14, -5), look=(-3, 4, 0), sw=D((.35, 1.01, .18), (.86, .06, -.50), (-.3, -.8, -.4), free=60))
    p.k(.66, hips=(.02, -.25, 2.98), pel=(36, 9, -2), chest=(58, 11, -4), look=(-3, 4, 0), sw=D((.35, .98, .16), (.80, -.12, -.58), (-.3, -.8, -.3), free=60))
    p.k(.80, hips=(.015, -.22, 3.18), pel=(26, 7, -1), chest=(44, 9, -3), look=(-2, 3, 0), sw=D((.33, .94, .22), (.90, .10, -.38), (.1, -.95, .1), free=60))
    E = shift(KT, 3.32); p.k(.98, hips=(.0, -.12, 3.30), pel=(10, 4, 0), chest=(12, 7, -1), look=(0, 3, 0), sw=D((.09, 1.02, .36), (.36, .32, .87)))
    p.k(1.20, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    # sprint steps: R (contact .10), L (.36 under the cut), R brakes (.66), L closes
    p.k(0, br=(-.09, .20, -4, .12, 6), bl=(.09, -.30, 4, .02, 56)); p.k(.07, br=(-.09, .62, -4, .03, -14)); p.k(.11, br=(-.09, .74, -4, 0, 0)); p.k(.18, br=(-.09, .74, -6, 0, 18)); p.k(.235, br=(-.09, .76, -8, 0, 58)); p.k(.30, br=(-.09, 1.02, -8, .14, 78)); p.k(.39, br=(-.10, 1.66, -6, .27, 70)); p.k(.50, br=(-.11, 2.55, -4, .18, 16)); p.k(.58, br=(-.11, 3.22, -2, .05, -16)); p.k(.63, br=(-.11, 3.38, -2, 0, 0)); p.k(.80, br=(-.11, 3.38, -2, 0, 0)); p.drag('br', .84, 1.0, E['br'], (-.11, 3.38, -2, 0, 0), .02)
    p.k(.09, bl=(.09, .20, 4, .24, 66)); p.k(.20, bl=(.08, 1.30, 4, .20, 14)); p.k(.28, bl=(.08, 1.92, 6, .04, -14)); p.k(.32, bl=(.08, 2.04, 6, 0, 0)); p.k(.40, bl=(.08, 2.04, 10, 0, 18)); p.k(.475, bl=(.08, 2.06, 16, 0, 56)); p.k(.54, bl=(.09, 2.22, 18, .08, 66)); p.k(.66, bl=(.11, 2.58, 22, .08, 54)); p.k(.78, bl=(.13, 2.84, 24, .03, 40)); p.k(.84, bl=(.14, 2.92, 24, 0, 34)); p.k(.92, bl=(.14, 2.92, 24, 0, 30)); p.drag('bl', .94, 1.10, E['bl'], (.14, 2.92, 24, 0, 30), .035); p.k(1.20, bl=E['bl'], br=E['br']); return p

# ---- out of the roll: tsuki. Crouched, hilt at the right hip, then a straight line from the back heel to the point
@clip
def kt_roll():
    p = Perf('kt_roll', .95, KT_OY); I = KT; bl, br = (.12, -.20, 26, 0, 40), (-.11, .20, -4, 0, 0); down = (.25, -.95, .1)
    p.k(0, hips=(0, -.36, 0), pel=(-16, 16, 0), chest=(-24, 26, 1), look=(0, 5, 0), sw=D((-.17, .76, .24), (.05, .14, .99), down, free=30), lh='grip')
    p.k(.12, hips=(-.01, -.38, -.03), pel=(-28, 14, 1), chest=(-44, 22, 3), look=(2, 5, 0), sw=D((-.29, .83, .09), (.17, .10, .98), (-.55, -.83, .1), free=30))
    p.k(.18, hips=(-.01, -.385, -.02), pel=(-30, 14, 1), chest=(-47, 22, 3), look=(2, 5, 0), sw=D((-.30, .84, .06), (.18, .11, .98), (-.6, -.8, .1), free=30))
    p.k(.24, lead=1, hips=(.0, -.32, .26), pel=(-10, 12, 0), chest=(-24, 18, 1), look=(0, 4, 0), sw=D((-.17, .98, .26), (.10, .15, .98), (-.5, -.86, .1), free=20))
    p.k(.29, lead=1, hips=(.01, -.28, .48), pel=(6, 10, 0), chest=(-4, 18, 0), look=(0, 3, 0), sw=D((-.05, 1.06, .54), (.02, .18, .98), (-.3, -.94, .13), free=20))
    p.k(.33, lead=1, hips=(.01, -.275, .575), pel=(12, 10, 0), chest=(6, 19, 0), look=(0, 3, 0), sw=D((-.015, 1.12, .66), (.0, .19, .98), (-.2, -.97, .13), free=20))
    p.k(.38, hips=(.01, -.275, .60), pel=(13, 10, 0), chest=(9, 19, 0), look=(0, 3, 0), sw=FX(D((-.01, 1.12, .67), (.0, .185, .98), (-.2, -.97, .13), free=20)))
    p.k(.50, hips=(.01, -.27, .60), pel=(12, 9, 0), chest=(7, 17, 0), look=(0, 3, 0), sw=FX(D((-.01, 1.11, .66), (.0, .18, .98), (-.15, -.97, .13), free=20)))
    p.k(.62, hips=(.0, -.21, .61), pel=(4, 6, 0), chest=(-4, 10, 0), look=(0, 3, 0), sw=D((-.05, 1.08, .42), (.02, .22, .97), (0, -.97, .2), free=20))
    E = shift(KT, .62); p.k(.95, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    b = p.step('br', .13, .305, (-.10, br[1]+.78, -2, 0, 0), .05, br, roll=30, toe=-10); p.k(.56, br=b); p.drag('br', .60, .78, E['br'], b, .015); p.k(.95, br=E['br']); p.k(0, bl=bl); p.k(.17, bl=bl); p.k(.235, bl=(bl[0], bl[1]+.01, 24, 0, 54)); p.drag('bl', .24, .36, (bl[0], bl[1]+.29, 22, 0, 46), (bl[0], bl[1]+.01, 24, 0, 54), .02); p.k(.58, bl=(bl[0], bl[1]+.29, 22, 0, 44)); p.drag('bl', .60, .80, E['bl'], (bl[0], bl[1]+.29, 22, 0, 44), .035); p.k(.95, bl=E['bl']); return p

# ---- weapon art "Moonless Draw": sheathing posture, silence, five metres in a sixth of a second, the arm opens like a door
SAYA = (.18, .82, .30, .60, -.22, -.76)   # sheathed katana: guard position from the ground point under the hips, blade direction
KOI = 165.   # roll of the left fist round the scabbard mouth, least wrist strain
def koi(sw, y, roll):
    """left hand closed round the blade line y metres past the main grip, thumb towards the guard (the scabbard mouth)"""
    W = (sw['q']*R.from_euler('x', 180, degrees=True)).as_matrix(); g = np.asarray(sw['pos'], float)+sw['q'].apply([0, y, 0]); H, T = _hands(W[None], g[None], 'l', np.radians([roll]), np.array([.1])); return dict(pos=T[0], rot=R.from_matrix(H[0]))
@clip
def kt_art():
    p = Perf('kt_art', 1.6, KT_OY, root_sigma=3); I = KT; bl, br = I['bl'], I['br']; p.k(0, **I, lh='grip')
    saya = lambda y=0.: D((SAYA[0], SAYA[1]+y, SAYA[2]), SAYA[3:], (.35, .90, 0.)); hip = koi(saya(-.02), .115, KOI)
    p.k(.10, hips=(.0, -.12, -.02), pel=(10, 6, 0), chest=(12, 10, 0), look=(0, 3, 0), sw=D((.09, 1.08, .36), (.66, .68, .22), (-.4, .1, .9)), lh='grip')
    p.k(.18, hips=(.005, -.20, -.05), pel=(20, 10, -1), chest=(26, 17, -2), look=(0, 3, 0), sw=D((.19, 1.03, .37), (.84, .24, -.46), (.2, .8, .5)), lh=LH((.26, .80, .30), (-.55, .15, .8), (-.7, -.6, -.3)))
    p.k(.25, sw=D((.19, .95, .37), (.78, .02, -.62), (.3, .9, .2)), lh=LH((.27, .78, .27), (-.55, .10, .8), (-.7, -.6, -.3)))
    p.k(.31, hips=(.01, -.30, -.07), pel=(32, 15, -2), chest=(44, 26, -3), look=(0, 0, 0), sw=saya(), lh=hip)
    p.k(.41, hips=(.01, -.325, -.075), pel=(34, 16, -2), chest=(47, 28, -3), look=(0, -1, 0), sw=saya(-.02), lh=hip)
    p.k(.60, hips=(.01, -.335, -.07), pel=(35, 17, -2), chest=(48, 30, -3), look=(0, -2, 0), sw=saya(-.03), lh=koi(saya(-.03), .115, KOI))
    # the dash: hips leave first, hilt leads, blade opens left -> right at the end of it
    p.k(.635, sw=D((.06, .88, .46), (.66, -.14, -.74), (.35, .90, 0.)))
    p.k(.66, hips=(.01, -.33, .55), pel=(30, 20, -2), chest=(46, 32, -3), look=(0, 0, 0), sw=S((.05, .93, .52), -88, 126, free=30), lh=hip)
    p.k(.71, lh=LH((.24, .84, .02), (-.35, -.25, .90), (-.80, -.45, -.4)), hips=(.01, -.33, 2.10), pel=(14, 18, 0), chest=(34, 28, -2), look=(0, 2, 0), sw=S((.04, .97, .57), -88, 104))
    p.k(.75, hips=(.0, -.33, 3.55), pel=(-8, 15, 0), chest=(8, 22, 0), look=(0, 4, 0), sw=S((-.06, 1.02, .62), -89, 66))
    p.k(.785, hips=(-.01, -.33, 4.45), pel=(-26, 12, 1), chest=(-20, 17, 2), look=(1, 5, 0), sw=S((-.28, 1.07, .60), -90, 10), lh=LH((.25, .84, .10), (-.30, -.55, .78), (-.92, -.1, -.35)))
    p.k(.82, hips=(-.015, -.335, 4.86), pel=(-38, 10, 2), chest=(-44, 14, 3), look=(2, 5, 0), sw=S((-.50, 1.10, .34), -90, -46, free=20))
    p.k(.87, hips=(-.02, -.34, 5.02), pel=(-44, 9, 2), chest=(-60, 12, 4), look=(3, 5, 0), sw=S((-.60, 1.12, .08), -91, -84, free=40), lh=LH((.27, .84, .12), (-.15, -.80, .55), (-.95, .05, -.3)))
    p.k(.98, hips=(-.02, -.345, 5.05), pel=(-46, 9, 2), chest=(-65, 11, 4), look=(3, 4, 0), sw=D((-.66, 1.09, .03), (-.96, .24, -.08), (-.26, -.92, -.3), free=60))
    p.k(1.20, hips=(-.02, -.335, 5.05), pel=(-45, 9, 2), chest=(-63, 10, 4), look=(3, 3, 0), sw=D((-.68, 1.05, .07), (-.92, .38, -.02), (-.39, -.83, -.40), free=60), lh=LH((.27, .84, .12), (-.15, -.80, .55), (-.95, .05, -.3)))
    p.k(1.28, sw=D((-.51, 1.00, .32), (-.65, .34, .68), (-.55, -.83, -.08), free=60))
    E = shift(KT, 5.08); p.k(1.36, hips=(-.01, -.20, 5.06), pel=(-18, 6, 1), chest=(-28, 8, 2), look=(1, 3, 0), sw=D((-.28, 1.02, .34), (-.46, .30, .84)), lh=LH((.02, .96, .34), (-.6, .0, .8), (-.75, -.2, -.6)))
    p.k(1.46, lh='grip'); p.k(1.6, **ch(E, 'hips', 'pel', 'chest', 'look', 'sw'), lh='grip')
    p.k(0, br=br, bl=bl); p.drag('bl', .08, .28, (.15, -.30, 40, 0, 26), bl, .02); p.k(.58, bl=(.15, -.30, 40, 0, 28), br=br); p.k(.645, bl=(.15, -.28, 38, .0, 58)); p.k(.665, bl=(.15, -.10, 38, .06, 66)); p.k(.665, br=(br[0], br[1]+.02, -4, 0, 44)); p.k(.685, br=(br[0], br[1]+.40, -4, .05, 50)); p.k(.72, br=(br[0], 1.70, -4, .05, 30), bl=(.14, .70, 36, .08, 66)); p.k(.76, br=(-.10, 3.90, -3, .05, -4), bl=(.13, 2.30, 34, .08, 64)); p.k(.80, br=(-.10, 5.15, -2, .02, -12), bl=(.13, 3.70, 32, .06, 58)); p.k(.83, br=(-.10, 5.46, -2, 0, 0)); p.k(.845, bl=(.13, 4.36, 32, .05, 52)); p.k(.885, bl=(.13, 4.55, 32, 0, 46)); p.k(.95, br=(-.10, 5.46, -2, 0, 0), bl=(.13, 4.57, 32, 0, 46))
    p.k(1.20, br=(-.10, 5.46, -2, 0, 0), bl=(.13, 4.57, 32, 0, 44)); p.step('bl', 1.20, 1.42, E['bl'], .035, (.13, 4.57, 32, 0, 44), roll=44, back=True); p.drag('br', 1.30, 1.48, E['br'], (-.10, 5.46, -2, 0, 0), .02); p.k(1.6, bl=E['bl'], br=E['br']); return p

# ---- guard: blade laid across the line, hilt at the right breast, point up over the left shoulder
def _kt_guard(b=0., c=0.):
    I = KT; return dict(clavL=I['clavL'], clavR=I['clavR'], hips=(0, -.12-.004*b, -.02), pel=(5, 5, 0), chest=(-14+.6*c, 9-1.1*b, 1), look=(1, 4, 0), sw=D((-.19, 1.13+.006*b, .36), (.80, .54+.012*c, .16), (-.35, .62, .65), free=60), bl=(I['bl'][0]+.02, I['bl'][1]-.04, 18, 0, 14), br=(I['br'][0]-.01, I['br'][1]+.02, -2, 0, 0))
@clip
def kt_guard(): return _loop('kt_guard', 2.2, _kt_guard, KT_OY)
@clip
def kt_guard_hit():
    """also the deflect: the edge is beaten in and up, the wrists give, the shoulders roll with it, and the blade springs straight back onto the line"""
    B = .18; return _hit('kt_guard_hit', .42, _kt_guard, KT_OY, B, [
        (.035, (-.01, .06, -.10), (13, -15, -14), (11, -15, -4), (2, 2, 0), (-.02, -.03), (3, 8, -3), 7),
        (.08, (-.02, .07, -.11), (18, -19, -18), (15, -17, -5), (3, 3, 0), (-.045, -B*.7), (4, 10, -4), 8),
        (.16, (.01, .01, -.02), (4, -3, -5), (4, -4, -2), (2, 3, 0), (-.045, -B), (1, 7, -1), 3),
        (.25, (.01, -.01, .04), (-4, 5, 3), (-3, 4, 1), (0, 1, 0), (-.02, -B), (0, 5, 0), 0)])

TIP = lambda n: (GS_TIP, GS_KG, GS_OY, -.33) if n.startswith('gs') else (KT_TIP, KT_KG, KT_OY, -.2)
def make(n):
    return CLIPS[n]().solved()
def look(names, views=('q', 'side', 'front', 'qb'), n=11, span=None, tag=''):
    cs = [make(x) for x in names]
    for c in cs: show(c, *TIP(c.name))
    fr = None
    if span: fr = [int(round((span[0]+(span[1]-span[0])*k/(n-1))*60)) for k in range(n)]
    ks = {}; w = ROOT+'/game/weapons/'+('claymore' if names[0][:2] == 'gs' else 'katana')+'.glb'; b = ROOT+'/game/char/player.glb'
    if '--char' in sys.argv and os.path.exists(b): ks['char'] = b
    if '--char' in sys.argv and os.path.exists(w): ks['weapon'] = w
    preview(cs, f'{OUTD}/{names[0]}{tag}.jpg', blade=TIP(names[0])[0], two_hand=-TIP(names[0])[2]-.04, views=views, n=n, frames=fr, **{**dict(size=234, half=1.25 if names[0][:2] == 'gs' else 1.15), **ks})
def allbrief(names=None):
    for n in names or CLIPS: brief(make(n), *TIP(n))
# ======================================================================= EVENTS  (t = seconds; hit windows are measured in build(), see hits())
# combo[0] is the frame the next light attack was authored from, so that the switch is a continuation and not a blend
EV = {
    'gs_l1': dict(combo=[1.16, 1.42], cancel=1.32, track=[[0, .60, 300], [.60, .78, 90]]),
    'gs_l2': dict(combo=[1.46, 1.66], cancel=1.36, track=[[0, .40, 260], [.40, .56, 90]]),
    'gs_h_charge': dict(track=[[0, .55, 320]], hyper=[.30, .55]),
    'gs_h_hold': dict(track=[[0, 1.2, 320]], hyper=[0, 1.2]),
    'gs_h_rel': dict(combo=[1.38, 1.62], cancel=1.50, hyper=[0, .62], track=[[0, .30, 240], [.30, .42, 60]], fx=[dict(t=.533, id='slam'), dict(t=1.12, id='rip')]),
    'gs_run': dict(combo=[1.10, 1.45], cancel=1.28, hyper=[.24, .86], track=[[0, .30, 300], [.30, .66, 110]], fx=[dict(t=.667, id='step', k=1.8)]),
    'gs_roll': dict(combo=[.84, 1.18], cancel=1.02, track=[[0, .30, 420], [.30, .42, 90]]),
    'gs_art': dict(combo=[2.10, 2.34], cancel=2.22, hyper=[.18, 1.60], track=[[0, .55, 300], [.55, 1.05, 110]], fx=[dict(t=.60, id='step', k=1.6), dict(t=1.217, id='slam'), dict(t=1.82, id='rip')]),
    'gs_guard': {}, 'gs_guard_hit': dict(cancel=.30),
    'kt_l1': dict(combo=[.52, .78], cancel=.58, track=[[0, .28, 420], [.28, .38, 120]]),
    'kt_l2': dict(combo=[.46, .74], cancel=.54, track=[[0, .20, 420], [.20, .27, 120]]),
    'kt_l3': dict(combo=[.87, 1.05], cancel=.87, track=[[0, .28, 420], [.28, .37, 100]]),
    'kt_h_charge': dict(track=[[0, .42, 420]]), 'kt_h_hold': dict(track=[[0, 1.6, 420]]),
    'kt_h_rel': dict(combo=[.62, .98], cancel=.70, track=[[0, .16, 300], [.16, .24, 80]], fx=[dict(t=.80, id='chiburi')]),
    'kt_run': dict(combo=[.90, 1.10], cancel=.90, track=[[0, .22, 300], [.22, .32, 90]]),
    'kt_roll': dict(combo=[.48, .76], cancel=.58, track=[[0, .20, 480], [.20, .28, 120]]),
    'kt_art': dict(combo=[1.32, 1.52], cancel=1.32, iframes=[.62, .82], track=[[0, .60, 480], [.60, .70, 90]], fx=[dict(t=.42, id='still'), dict(t=.617, id='iai'), dict(t=.82, id='step', k=1.3)]),
    'kt_guard': {}, 'kt_guard_hit': dict(cancel=.24)}
THRUST = {'kt_roll'}
def hits(c):
    """[[t0, t1]] in which the cutting part of the blade is fast AND in front of him; for the thrust: while the point drives forward"""
    tip = TIP(c.name)[0]; P, M = fk_all(c); O = P[:, IX['weapon_r']]; Y = M[:, IX['weapon_r'], :, 1]; T = O+Y*tip; H = P[:, IX['pelvis']]; v = np.r_[0, np.linalg.norm(np.diff(T-H, axis=0), axis=1)*60]   # relative to the body: a dash alone is no cut
    if c.name in THRUST: w = np.r_[0, np.diff(O[:, 2])*60]; ok = (w > .22*w.max())&((T-H)[:, 2] > .8)
    else:      # fast, in front, and the edge (not the flat) still leading
        d = T-H; ok = (v > .32*v.max())&(d[:, 2] > .05)&(T[:, 1] < 2.65)&(edge_curve(c, tip, 0, c.length) < 45)
    k = int(np.argmax(np.where(ok, w if c.name in THRUST else v, 0))); a = b = k
    while a > 0 and ok[a-1]: a -= 1
    while b+1 < len(ok) and ok[b+1]: b += 1
    return [[round(a/60, 3), round(min(b+1, len(ok)-1)/60, 3), 'weapon']]
def contacts(c):
    """times at which a lifted ball of a foot comes down"""
    P = fk_all(c)[0]; o = []
    for t in 'lr':
        y = P[:, IX[f'ball_{t}'], 1]; f = 1; top = y[0]
        while f < len(y):
            top = max(top, y[f])
            if y[f] < .024 and top > .042: o.append(round(f/60, 3)); top = y[f]
            f += 1
    return sorted(o)
ATTACK = lambda n: n not in ('gs_h_charge', 'gs_h_hold', 'gs_guard', 'gs_guard_hit', 'kt_h_charge', 'kt_h_hold', 'kt_guard', 'kt_guard_hit')
def sheet(c):
    n = c.name; e = dict(len=round(c.length, 4), loop=bool(c.loop), root=[round(float(c.pos['root'][-1, 0]), 3), round(float(c.pos['root'][-1, 2]), 3)])
    if ATTACK(n): e['hit'] = hits(c); e['swoosh'] = [round(e['hit'][0][0]-.045, 3)]      # the air is heard just before the edge arrives
    e.update(EV[n]); hv = [f['t'] for f in e.get('fx', []) if f['id'] == 'step']; st = []
    for t in contacts(c):      # two feet settling together make one sound; heavy landings are fx
        if (not st or t-st[-1] > .07) and all(abs(t-h) > .07 for h in hv): st.append(t)
    if st and not c.loop: e['steps'] = st
    return e
def _job(n):
    c = make(n); a = analyse(c, *[TIP(n)[i] for i in (0, 1, 3, 2)]); return n, c.rot, c.pos, c.fps, c.loop, c.report, {k: a[k] for k in ('peak', 'slide_l', 'slide_r', 'tip_min_y', 'clear', 'edge', 'edge_fast')}, sheet(c)
def build(names=None, workers=2):
    from concurrent.futures import ProcessPoolExecutor
    from animkit import Clip
    names = list(names or CLIPS); clips, js, rep = {}, {}, {}
    with ProcessPoolExecutor(workers) as ex:
        for n, rot, pos, fps, loop, r, a, e in ex.map(_job, names): c = Clip(n, SK, rot, pos, fps, loop); c.report = r; clips[n] = c; js[n] = e; rep[n] = dict(r, **a); print(n, e.get('hit'), 'tip', a['peak']['tip_mps'], flush=True)
    os.makedirs(ROOT+'/game/anim', exist_ok=True); save_anims(ROOT+'/game/anim/gskt.glb', SK, [clips[n] for n in CLIPS if n in clips])
    open(ROOT+'/game/anim/gskt.json', 'w', encoding='utf-8', newline='\n').write('{\n'+',\n'.join(json.dumps(k)+': '+json.dumps(js[k]) for k in CLIPS if k in js)+'\n}\n')
    json.dump(rep, open(OUTD+'/report.json', 'w'), default=str, indent=1); return clips, js
if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] == 'build': build(); raise SystemExit
    av = [a for a in sys.argv[1:] if not a.startswith('--')]
    if av and av[0] == 'look':
        v = tuple(av[2].split(',')) if len(av) > 2 else ('q', 'side', 'front', 'qb'); n = int(av[3]) if len(av) > 3 else 11
        look(av[1].split(','), v, n, (float(av[4]), float(av[5])) if len(av) > 5 else None, '_z' if len(av) > 5 else '')
