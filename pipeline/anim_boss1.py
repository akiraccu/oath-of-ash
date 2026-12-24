"""Valzein, phase 1 body library -> game/anim/boss1.glb + boss1.json.
  python pipeline/anim_boss1.py solve [clip ...]      solve clips -> SCRATCH/out/anim-boss1/c/<clip>.pkl (prints reports)
  python pipeline/anim_boss1.py sheet [clip ...] [-v q,side,front,qb,pl] [-n 12] [-t t0,t1]
  python pipeline/anim_boss1.py export                all solved clips + wings -> game/anim/boss1.*
Bodies are authored at canonical scale (1.82 m); the game multiplies root/pelvis by motion_scale (~2.03).
Once game/char/boss.glb exists its own limb proportions are used (hands exactly on the hilt, feet exactly on the floor)."""
import os, sys, json, pickle, time
os.environ.setdefault('OMP_NUM_THREADS', '2')
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); ROOT = os.path.dirname(HERE)
import anim_boss1_fast
import animkit as ak
from animkit import *
from scipy.ndimage import gaussian_filter1d as gf
from scipy.interpolate import PchipInterpolator
OUT = SCRATCH+'/out/anim-boss1'; BOSS = ROOT+'/game/char/boss.glb'; REQ = ROOT+'/game/weapons/requiem.glb'
os.makedirs(OUT+'/c', exist_ok=True)
import importlib, anim_boss1_wings as bw, anim_boss1_arm as ba; importlib.reload(bw); importlib.reload(ba)
def boss_skeleton():
    """shipped rig; before it exists, the rig step's cached skeleton (same bones)"""
    if os.path.exists(BOSS): return load_skeleton(BOSS)
    return pickle.load(open(SCRATCH+'/out/rig-boss/cache/skin.pkl', 'rb'))['sk']
BODY = bw.Body(boss_skeleton(), json.load(open(BOSS[:-3]+'json')) if os.path.exists(BOSS[:-3]+'json') and os.path.exists(BOSS) else None); MS = BODY.ms
_w = json.load(open(ROOT+'/game/weapons/weapons.json')).get('requiem', {}); BLADE = _w.get('trail', {}).get('tip_y', 2.46)/MS; OY = _w.get('offhand_y', -.27)/MS          # canonical units

# ------------------------------------------------------------------ time maps
# Clips are keyed in "authored" time; WARP[clip] = [(authored, played), ...] (slope 1 outside) sets the speed of each stretch. A 3.7 m giant must be SLOWER than the
# player in body lengths: blade tip <= ~48 m/s in cuts (greatsword 13 body lengths/s), ~55 in falling blows. Wing keys and HYPER use authored time as well.
WARP = dict(
    a_slam=[(0, 0), (.62, .62), (1.10, 1.52), (1.23, 1.70), (1.29, 1.805), (1.34, 1.91), (1.375, 1.985), (1.42, 2.075), (1.58, 2.245)],
    a_leap=[(0, 0), (.74, .76), (.86, .90), (1.02, 1.09), (1.20, 1.33), (1.36, 1.58), (1.42, 1.70), (1.465, 1.805), (1.50, 1.88), (1.54, 1.965), (1.70, 2.13)],
    a_spin=[(0, 0), (.88, .92), (.97, 1.06), (1.08, 1.26), (1.19, 1.46), (1.30, 1.655), (1.41, 1.85), (1.52, 2.05), (1.66, 2.25), (1.95, 2.55)],
    a_back=[(0, 0), (.385, .42), (.67, .84), (.88, 1.06)],
    a_thrust=[(0, 0), (.94, .98), (1.04, 1.11), (1.18, 1.33), (1.30, 1.52), (1.44, 1.68)],
    a_upper=[(0, 0), (.96, .96), (1.30, 1.44)],
    a_sweep_r=[(0, 0), (1.06, 1.06), (1.40, 1.50)],
)
def warp(n, t):
    m = WARP.get(n)
    if not m: return t
    a, b = zip(*m); return float(t-a[0]+b[0] if t < a[0] else t-a[-1]+b[-1] if t > a[-1] else np.interp(t, a, b))
# ------------------------------------------------------------------ rig helpers
def hrot(side, fingers, thumb):
    """hand bone rotation from finger direction and thumb direction (actor space)"""
    y = unit(fingers); z = np.asarray(thumb, float); z = unit(z-y*(z@y)); return R.from_matrix(np.stack([np.cross(y, z), y, z], 1))
def H(pos, fingers, thumb): return dict(pos=pos, rot=hrot('l', fingers, thumb))
def S(pos, dir, edge=(0, -1, 0)): return dict(pos=pos, dir=dir, edge=edge)
def C(yaw, pos, dir, o=(0, 0)):
    """sword key given relative to the CHEST heading (yaw = pelvis yaw + chest yaw) around the trunk axis o=(x,z): wrists stay natural because the body carries the blade"""
    q = R.from_euler('y', yaw, True); return S(q.apply(pos)+[o[0], 0, o[1]], q.apply(dir), (.01, -1, .02))
def Hc(yaw, pos, fing, thumb, o=(0, 0)): q = R.from_euler('y', yaw, True); return dict(pos=q.apply(pos)+[o[0], 0, o[1]], rot=q*hrot('l', fing, thumb))
CLAW = {'claw': (.02, .50, .55, .25), 'open': (-.12, .10, .10, 0.), 'relax': (.25, .35, .30, .3), 'fist': (1., 1., 1., 1.)}
def fingers(c, keys, side='l'):
    """keys [(t, name)] : curl layer for a free hand (claws, not a mitten)"""
    op, fi = finger_pose('open', side), finger_pose('fist', side); ts = np.arange(c.frames)/c.fps; tt = [k[0] for k in keys]; V = np.array([CLAW[k[1]] for k in keys], float)
    w = np.stack([np.interp(ts, tt, V[:, j]) for j in range(4)], 1); w = gf(w, 3, axis=0, mode='nearest')
    for n in op:
        fn, k, _ = n.split('_'); a = RQ(op[n]); rv = (a.inv()*RQ(fi[n])).as_rotvec(); st = {'index': -.06, 'middle': 0, 'ring': .05, 'pinky': .1, 'thumb': 0}[fn]
        x = w[:, 3] if fn == 'thumb' else np.clip(w[:, int(k)-1]+st*(1-w[:, 0]), -.2, 1); c.rot[:, IX[n]] = (a*R.from_rotvec(x[:, None]*rv)).as_quat()
    return c

# --- wrists: the blade's roll about its own axis is free while it is slow and must put the EDGE into the cut while it is fast
_RL = np.radians(np.arange(-180, 180, 15)); _SWG = np.radians(np.arange(-150, 151, 20)); _TIG = np.radians([0, 16, 32]); _solve_arm = ba.solve_arm; _W = {}
def comfort_roll(sh, chest, wq, wp, w, eang, prior=.25):
    """per frame cost(roll) = best wrist/forearm/elbow cost over swivel and grip tilt + edge error * w ; DP over time -> roll offsets"""
    F = len(sh); l1 = np.linalg.norm(ak.REST['lowerarm_r']-ak.REST['upperarm_r']); l2 = np.linalg.norm(ak.REST['hand_r']-ak.REST['lowerarm_r']); so = IX['weapon_r']; st = SK.t[so]; sr = RQ(SK.r[so]).inv(); hl = R.concatenate([R.from_euler('y', b)*sr*R.from_euler('x', c) for b in _RL for c in _TIG])
    nR, nT, nS = len(_RL), len(_TIG), len(_SWG); C = np.zeros((F, nR))
    for f in range(F):
        hq = R.concatenate([wq[f]])*hl; T = wp[f]-hq.apply(st); d = T-sh[f]; D = np.linalg.norm(d, axis=1); mx = (l1+l2)*.985; over = np.maximum(0, D-mx); Dc = np.clip(D, .05, mx); u = d/D[:, None]
        ref = chest[f].apply(unit([-.45, -1., -.35])); ref = unit(ref-u*(u@ref)[:, None]); sd = np.cross(u, ref); ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); sa = np.sqrt(1-ca*ca); HM = hq.as_matrix(); best = None; T2 = sh[f]+u*Dc[:, None]; ci = chest[f].inv()
        for sw in _SWG:
            h = ref*np.cos(sw)+sd*np.sin(sw); e = sh[f]+u*(l1*ca)[:, None]+h*(l1*sa)[:, None]; du = unit(e-sh[f]); df = unit(T2-e); X = np.cross(du, df); n = np.linalg.norm(X, axis=1); ww = np.clip(n/.12, 0, 1)[:, None]; X = unit(X/np.maximum(n, 1e-9)[:, None]*ww+unit(np.cross(du, -h))*(1-ww)); M = np.stack([X, df, np.cross(X, df)], 2); rel = np.einsum('nji,njk->nik', M, HM)
            ax = rel[:, :, 1]; dev = np.degrees(np.arcsin(np.clip(ax[:, 2], -1, 1))); flex = np.degrees(np.arctan2(ax[:, 0], ax[:, 1])); q = R.from_matrix(rel).as_quat(); tw = 2*np.arctan2(q[:, 1], q[:, 3]); tw = np.degrees((tw+np.pi) % (2*np.pi)-np.pi); el = ci.apply(e-sh[f])
            c = (flex/50)**2+np.abs(flex/66)**6+(dev/26)**2+np.abs(dev/33)**6+(tw/75)**2+np.abs(tw/85)**6+(sw/1.25)**2*.55+np.maximum(0, -el[:, 2]-.16)*6+np.maximum(0, el[:, 0]-.12)*5+over*60; best = c if best is None else np.minimum(best, c)
        C[f] = np.minimum(best.reshape(nR, nT).min(1), 60)
    df = (_RL[None]-eang[:, None]+np.pi) % (2*np.pi)-np.pi; pr = _RL[None]
    J = C+np.abs(df/.45)**2*w[:, None]*4+(pr/1.2)**2*prior; dd = (_RL[:, None]-_RL[None]+np.pi) % (2*np.pi)-np.pi; tr = (dd/.26)**2*1.1+np.where(np.abs(dd) > .55, 50, 0)
    if ba.AN['loop']: k = ba.dp(np.concatenate([J[:-1]]*3), tr); r = gf(np.unwrap(_RL[k]), 3.5, mode='nearest')[F-1:2*F-1]; r = ba.pin(r, None, r[0]); ba.AN['par']['roll'] = r; return r     # loops are never fast: no edge term
    A = ba.AN['anc'].get('roll', (None, None))
    for i, a in ((0, A[0]), (-1, A[1])):
        if a is not None: J[i] = np.where(np.arange(nR) == np.abs(ba.wrap(_RL-a)).argmin(), 0, 1e6)
    r = np.unwrap(_RL[ba.dp(J, tr)]); r = gf(r, 3.5, mode='nearest'); e2 = r+((eang-r+np.pi) % (2*np.pi)-np.pi); ws = gf(np.clip(w*1.3, 0, 1), 2, mode='nearest'); r = ba.pin(gf(r*(1-ws)+e2*ws, 1.2, mode='nearest'), *A, ang=True); ba.AN['par']['roll'] = r; return r
def solve_arm2(sh, chest, wq, wp, side, grip_y=0., slack=True, sw_bias=0., free=None):
    up = []                                                  # elbows hang by gravity, not from a bowed chest: keep the heading, 35% of the tilt
    for c in chest: f = c.apply([0, 0, 1.]); u = c.apply([0, 1., 0]); h = f if u[1] > .5 or f[1] > 0 else f*.3+u*.7; y = R.from_euler('y', np.arctan2(*(h if abs(f[1]) < .8 else f*(1 if f[1] > 0 else 0)+u*(1 if f[1] <= 0 else -1))[[0, 2]])); up.append(y*R.from_rotvec((y.inv()*c).as_rotvec()*.35))
    chest = up
    if free is None and side == 'r' and _W.get('on'):
        r = comfort_roll(sh, chest, wq, wp, _W['w'], _W['e'])
        for f in range(len(wq)): wq[f] = wq[f]*R.from_euler('y', r[f])
    if free is not None:                                    # soft reach limit: a free arm never locks straight
        L = np.linalg.norm(ak.REST[f'lowerarm_{side}']-ak.REST[f'upperarm_{side}'])+np.linalg.norm(ak.REST[f'hand_{side}']-ak.REST[f'lowerarm_{side}']); a, b = L*.80, L*.965
        for f in range(len(sh)): d = free[0][f]-sh[f]; D = np.linalg.norm(d); free[0][f] = sh[f]+d/D*(D if D < a else b-(b-a)*np.exp(-(D-a)/(b-a)))
    rs = _solve_arm(sh, chest, wq, wp, side, grip_y, slack, sw_bias, free); _W['I'+side] = np.array([r[5] for r in rs]); return rs
ak.solve_arm = solve_arm2

class V(Act):
    """boss act: one-handed by default, edge aligned to the real tip velocity while the blade is fast, feet from a step list"""
    def __init__(s, name, dur, loop=False, **k): super().__init__(name, dur, loop=loop, offhand_y=OY, **k); s.fk_ = None; s.ev_ = {}; s.st = {'L': [], 'R': []}; s.hl = {'L': [], 'R': []}; s.pv = {'L': [], 'R': []}; s.f0 = {'L': FL[:3], 'R': FR[:3]}; s.ak_ = []; s.lk = []; s.pl = None; s.fl = None; s.el_ = {}
    def plant(s, P, *w):
        """pin the blade tip to the world point P (metres from the clip's origin); w = (t, 0..1) weights"""
        s.pl = (np.array(P, float), w); return s
    def floor(s, h, *w):
        """tilt the blade about the hilt until its tip is h metres above the floor; w = (t, 0..1) weights"""
        s.fl = (h, w); return s
    def fin(s, *keys): s.fk_ = keys; return s
    def elbow(s, side, *keys):
        """steer an elbow: (t, swivel deg, weight 0..1). 0 = hanging down/out; overhead, 0 = flared out to the side (frames the face), right + / left - = forward"""
        s.el_[side] = keys; return s
    def retime(s):
        """WARP: every authored time (keys, steps, planted feet, events) moves through the clip's time map, so the spacing is re-splined at the new speed"""
        n = s.name; f = lambda t: warp(n, t)
        if n not in WARP: return
        for tr in s.tr.values(): tr.k = [(f(t), v, st) for t, v, st in tr.k]
        s.ak_ = [(f(k[0]), *k[1:]) for k in s.ak_]; s.lk = [(f(k[0]), *k[1:]) for k in s.lk]; s.lh = [(f(t), w) for t, w in s.lh]
        for k in 'LR': s.st[k] = [(f(a), f(b), *r) for a, b, *r in s.st[k]]; s.hl[k] = [(f(a), b) for a, b in s.hl[k]]; s.pv[k] = [(f(a), b) for a, b in s.pv[k]]
        for k in 'rl':
            if k in s.el_: s.el_[k] = [(f(a), *r) for a, *r in s.el_[k]]
        for k in ('pl', 'fl'):
            if getattr(s, k): h, w = getattr(s, k); setattr(s, k, (h, tuple((f(a), b) for a, b in w)))
        if s.fk_: s.fk_ = [(f(a), b) for a, b in s.fk_]
        s.dur = f(s.dur); e = s.ev_
        for k in ('hit', 'track', 'edge'):
            if k in e: e[k] = [[f(x[0]), f(x[1]), *x[2:]] for x in e[k]]
        for k in ('combo', 'air', 'swoosh', 'steps', 'impaled'):
            if k in e: e[k] = [f(t) for t in e[k]]
        if 'cancel' in e: e['cancel'] = f(e['cancel'])
        if 'fx' in e: e['fx'] = [{**x, 't': f(x['t'])} for x in e['fx']]
    def info(s, **k): s.ev_.update(k); return s
    def step(s, foot, t0, t1, x, z, yaw, lift=.10, heel=34, toe=-14, orbit=False): s.st[foot].append((t0, t1, x, z, yaw, lift, heel, toe, orbit)); return s      # orbit: the free foot is carried round by the turning pelvis
    def heel(s, foot, *keys): s.hl[foot] += list(keys); return s        # (t, pitch) while planted: + = up on the ball
    def pivot(s, foot, *keys): s.pv[foot] += list(keys); return s       # (t, extra yaw about the ball)
    def arm(s, t, arm, blade, stop=False):
        """sword key in ARM space: arm=(yaw, elevation, extension 0..1) from the real shoulder, blade=(yaw, elevation); actor-space degrees, yaw + = his left.
        A hilt cannot lie in line with the forearm: keep >= 30 deg between arm and blade (forehand: blade yaw smaller, backhand: larger = natural lag)"""
        s.ak_.append((t, arm, blade, stop)); return s
    def arm2(s, t, arm, blade, stop=False):
        """two-handed key around the middle of both shoulders; blade elevation may pass 90 deg (behind the head). In a cut the blade LAGS the arms and snaps at the end"""
        s.ak_.append((t, arm, blade, stop, 2)); return s
    def larm(s, t, arm, hand=(0, 0, 0), stop=False):
        """free left arm: arm=(yaw, elevation, extension), hand=(flex, ulnar dev, pronation) relative to a neutral wrist"""
        s.lk.append((t, arm, hand, stop)); s.lh.append((t, 0.)); return s
    def shoulder(s, t, side):
        e = lambda k: s.tr[k].eval(np.array([t]), s.loop)[0] if k in s.tr else (np.array([s.dense[k][int(round(t*60))]])[0] if k in s.dense else np.zeros(3)); RT = ak.REST
        pd = ypr(e('pelvis_rot')); cv = ypr(e('chest')).as_rotvec(); x = RT['pelvis']+e('pelvis'); d = pd; par = 'pelvis'
        for n, k in (('spine_01', .28), ('spine_02', .62), ('spine_03', 1.)): x = x+d.apply(RT[n]-RT[par]); d = pd*R.from_rotvec(cv*k); par = n
        return x+d.apply(RT[f'upperarm_{side}']-RT['spine_03']+[0, .02, 0]), d
    def resolve(s):
        yd = lambda y, e: np.array([np.sin(np.radians(y))*np.cos(np.radians(e)), np.sin(np.radians(e)), np.cos(np.radians(y))*np.cos(np.radians(e))]); RT = ak.REST
        for t, a, b, st, *two in s.ak_:
            L = np.linalg.norm(RT['lowerarm_r']-RT['upperarm_r'])+np.linalg.norm(RT['hand_r']-RT['lowerarm_r'])+.07; sh, _ = s.shoulder(t, 'r')
            if two: s.key(t, stop=st, sword=S((sh+s.shoulder(t, 'l')[0])/2+[-.02, 0, 0]+yd(a[0], a[1])*(L-.03)*a[2], yd(*b), yd(b[0], b[1]-90))); continue
            s.key(t, stop=st, sword=S(sh+yd(a[0], a[1])*L*.97*a[2], yd(*b), (.01, -1, .02) if abs(b[1]) < 80 else (0, 0, 1)))
        for t, a, h, st in s.lk:
            l1 = np.linalg.norm(RT['lowerarm_l']-RT['upperarm_l']); l2 = np.linalg.norm(RT['hand_l']-RT['lowerarm_l']); sh, d = s.shoulder(t, 'l'); u = yd(a[0], a[1]); D = (l1+l2)*.965*a[2]; T = sh+u*D
            ref = d.apply(unit([.45, -1., -.35])); ref = unit(ref-u*(u@ref)); ca = np.clip((l1*l1+D*D-l2*l2)/(2*l1*D), -1, 1); el = sh+u*l1*ca+ref*l1*np.sqrt(1-ca*ca); f = unit(T-el); up = np.array([0, 1., 0])+d.apply([0, 0, 1.4])*max(0, -f[1]); up = unit(up-f*(f@up))
            q = R.from_matrix(np.stack([np.cross(f, up), f, up], 1))*R.from_euler('y', h[2], True)*R.from_euler('z', h[0], True)*R.from_euler('x', h[1], True); s.tr.setdefault('lp', Track()).add(t, T, st); s.tr.setdefault('lq', Track(True)).add(t, q, st)
        s.ak_ = []; s.lk = []
    def feet(s, F):
        ts = np.arange(F)/60; sm = lambda u: (lambda u: u*u*u*(u*(6*u-15)+10))(np.clip(u, 0, 1))
        for k, t in (('L', 'l'), ('R', 'r')):
            if 'foot'+k in s.tr or 'foot'+k in s.dense: continue
            o = np.zeros((F, 5)); o[:] = [*s.f0[k], 0, 0]; cur = np.array(s.f0[k], float)
            for t0, t1, x, z, yw, li, he, to, orb in sorted(s.st[k]):
                u = (ts-t0)/(t1-t0); g = u >= 0; new = np.array([x, z, yw], float); p = sm((u-.10)/.84); o[g, :3] = (cur+(new-cur)*p[:, None])[g]; v = np.clip(u, 0, 1)
                if orb:
                    rt = s.tr['root'].eval(ts, s.loop); py = s.tr['pelvis_rot'].eval(ts, s.loop)[:, 0]; i0, i1 = np.searchsorted(ts, (t0, t1)); q = lambda i, h: R.from_euler('y', py[i], True).inv().apply([h[0]-rt[i, 0], 0, h[1]-rt[i, 1]])
                    a0, a1 = q(i0, cur), q(i1, new); lc = a0+(a1-a0)*p[:, None]; w = R.from_euler('y', py, True).apply(lc); m = (u >= 0)&(u < 1); o[m, 0] = (rt[:, 0]+w[:, 0])[m]; o[m, 1] = (rt[:, 1]+w[:, 2])[m]; o[m, 2] = (py+(cur[2]-py[i0])*(1-p)+(new[2]-py[i1])*p)[m]
                o[:, 3] += np.where((u > 0)&(u < 1), li*np.sin(np.pi*v**.85)**1.15, 0)
                o[:, 4] += np.where((u > -.25)&(u < 1.25), he*sm((u+.25)/.42)*(1-sm((u-.22)/.40))+to*sm((u-.55)/.32)*(1-sm((u-.93)/.30)), 0); cur = new
            if s.hl[k]: h = Track(); [h.add(a, (b,)) for a, b in s.hl[k]]; o[:, 4] += h.eval(ts, s.loop)[:, 0]
            if s.pv[k]:
                h = Track(); [h.add(a, (b,)) for a, b in s.pv[k]]; dy = h.eval(ts, s.loop)[:, 0]; rb = ak.REST[f'ball_{t}']-ak.REST[f'foot_{t}']; a = R.from_euler('y', o[:, 2:3], True).apply(rb); o[:, 2] += dy; b = R.from_euler('y', o[:, 2:3], True).apply(rb); o[:, 0] += (a-b)[:, 0]; o[:, 1] += (a-b)[:, 2]
            s.dense['foot'+k] = o
    def anchors(s):
        """arm state (elbow swivel, grip, roll) of the clips this one is blended from / into"""
        if s.loop: return {}
        src, t0 = links(s.name, s.ev_)[0]; dst = links(s.name, s.ev_)[1]; A, Z = load(src).report['par'], load(dst).report['par']; i = int(round(t0*60)); return {k: (A[k][i], Z[k][0]) for k in ('r', 'l', 'roll')}
    def go(s, verbose=True):
        s.retime(); F = int(round(s.dur*60))+1; ts = np.arange(F)/60; md = 'wrap' if s.loop else 'nearest'; s.resolve(); s.feet(F)
        for k, tr in s.tr.items():                       # bake once (Act.solve re-evaluates per frame otherwise)
            if k not in s.dense: s.dense[k] = tr.eval(ts, s.loop)
        if s.pl:
            root = s.dense.get('root', np.zeros((F, 3))); sp, sq = s.dense['sp'], s.dense['sq']; w = np.interp(ts, *zip(*s.pl[1])); w = (w*w*(3-2*w))[:, None]; tc = sp+sq.apply([0, BLADE, 0]); T = tc+(s.pl[0]-np.stack([root[:, 0], 0*ts, root[:, 1]], 1)-tc)*w; d = unit(T-sp); y = sq.apply([0, 1., 0]); ax = np.cross(y, d); sn = np.linalg.norm(ax, axis=1); an = np.arctan2(sn, (y*d).sum(1)); s.dense['sq'] = R.from_rotvec(ax/np.maximum(sn, 1e-9)[:, None]*an[:, None])*sq; s.dense['sp'] = T-d*BLADE
        if s.fl:
            sp, sq = s.dense['sp'], s.dense['sq']; w = np.interp(ts, *zip(*s.fl[1])); w = w*w*(3-2*w); y = sq.apply([0, 1., 0]); e = np.arcsin(np.clip(y[:, 1], -1, 1)); g = np.arcsin(np.clip((s.fl[0]-sp[:, 1])/BLADE, -1, 1)); ax = np.cross(y, [0, 1., 0]); ax /= np.maximum(np.linalg.norm(ax, axis=1), 1e-9)[:, None]
            s.dense['sq'] = R.from_rotvec(ax*((g-e)*w)[:, None])*sq
        _W.clear()
        if 'sq' in s.dense:
            root = s.dense.get('root', np.zeros((F, 3))); Ry = R.from_euler('y', root[:, 2:3], degrees=True); sp, sq = s.dense['sp'], s.dense['sq']
            W = Ry.apply(sp)+np.stack([root[:, 0], 0*ts, root[:, 1]], 1); Q = Ry*sq; tip = W+Q.apply([0, BLADE*.8, 0]); v = np.gradient(tip, axis=0)*60; y = Q.apply([0, 1., 0]); v = v-y*(v*y).sum(1)[:, None]; vv = np.linalg.norm(v, axis=1)
            lv = Q.inv().apply(v); lv[vv < 5] = [1, 0, 0]; from scipy.ndimage import maximum_filter1d as mf; w = np.clip((vv-6)/7, 0, 1); hw = s.ev_.get('hit'); w = w*np.max([np.clip((ts-h[0]+.10)/.05, 0, 1)*np.clip((h[1]+.02-ts)/.06, 0, 1) for h in hw], axis=0) if hw else w*0; w = np.maximum(w, np.max([np.clip((ts-h[0])/.08, 0, 1)*np.clip((h[1]-ts)/.08, 0, 1) for h in s.ev_.get('edge', [[9e9, 9e9]])], axis=0)); _W.update(on=True, w=gf(mf(w, 5, mode=md), 1.5, mode=md), e=np.arctan2(-lv[:, 2], lv[:, 0]))
        el = {}
        for k, ks in s.el_.items(): t_, b_, w_ = zip(*ks); el[k] = (np.interp(ts, t_, b_), gf(np.interp(ts, t_, w_), 3, mode=md))
        ba.AN.update(loop=s.loop, anc=s.anchors(), par={}, el=el); c = s.solve(verbose=False); par = {k: np.asarray(v) for k, v in ba.AN['par'].items()}; ba.AN.update(loop=False, anc={}, el={}); bad = {}
        for k in 'rl':
            I = _W.get('I'+k)
            if I is None: continue
            m = (np.abs(I[:, 0]) > 74)|(np.abs(I[:, 1]) > 37)|(np.abs(I[:, 2]) > 95); e = np.flatnonzero(np.diff(np.r_[0, m, 0])); bad[k] = [(round(a_/60, 2), round(b_/60, 2), *[int(I[a_:b_, j][np.abs(I[a_:b_, j]).argmax()]) for j in range(3)]) for a_, b_ in zip(e[::2], e[1::2]) if b_-a_ > 2]
        c.report['par'] = par; c.report['wr'] = {k: np.round(_W['I'+k][:, :3]).astype(int) for k in 'rl' if _W.get('I'+k) is not None}; _W.clear()
        if s.fk_: fingers(c, s.fk_)
        elif s.lh and min(x for _, x in s.lh) < 1: fingers(c, [(0, 'claw')])
        gl = np.interp(ts, *zip(*sorted(s.lh))) if s.lh else np.ones(F)
        for n, q in BODY.grip.items(): c.rot[:, IX[n]] = bw._nl(c.rot[:, IX[n]], np.tile(q, (F, 1)), np.ones(F) if n.endswith('_r') else gl)
        for x in ('wrist_r', 'wrist_l'): c.report[x] = tuple(c.report[x].values())
        c.report['bad_wrist'] = bad
        c.events = dict(s.ev_); c.report.update(clear(c)); tp = tip_path(c, BLADE); c.report['tip_y_min'] = round(float(tp[:, 1].min()), 3); c.report['knee_y'] = round(float(min(c.fk(f)[0][[IX['calf_l'], IX['calf_r']], 1].min() for f in range(F))), 2)
        if s.lh and max(x for _, x in s.lh) == 1:
            gw = np.interp(ts, *zip(*sorted(s.lh))); P, Q = (np.stack(z) for z in zip(*[c.fk(f) for f in range(F)])); hp = P[:, IX['weapon_l']]; g = P[:, IX['weapon_r']]+R.from_quat(Q[:, IX['weapon_r']]).apply([0, OY, 0]); c.report['offhand_gap_cm'] = round(float((np.linalg.norm(hp-g, axis=1)*(gw > .98)).max()*100), 1)
        if verbose: print(s.name, s.dur, json.dumps({k: v for k, v in c.report.items() if k not in ('wr', 'par')}), flush=True)
        return c

def segd(a, b, c, d):
    """min distance between segments ab, cd (sampled)"""
    u = np.linspace(0, 1, 14)[:, None]; A = a+(b-a)*u; B = c+(d-c)*u; return np.linalg.norm(A[:, None]-B[None], axis=2).min()
CAPS = [('pelvis', 'spine_03', .17), ('spine_03', 'Head', .13), ('thigh_l', 'calf_l', .11), ('thigh_r', 'calf_r', .11), ('calf_l', 'foot_l', .08), ('calf_r', 'foot_r', .08), ('upperarm_l', 'lowerarm_l', .07), ('lowerarm_l', 'hand_l', .055)]
def clear(c):
    """blade-through-body check: penetration depth (cm) of the blade against body capsules; the off arm is skipped while it holds the hilt"""
    w = (0, None, None); X = IX['weapon_r']
    for f in range(0, c.frames, 2):
        P, Q = c.fk(f); q = RQ(Q[X]); a, b = P[X]+q.apply([0, .14, 0]), P[X]+q.apply([0, BLADE, 0]); near = np.linalg.norm(P[IX['hand_l']]-P[X]) < .34
        for n0, n1, r in CAPS:
            if near and 'arm_l' in n0: continue
            d = r-segd(a, b, P[IX[n0]], P[IX[n1]])
            if d > w[0]: w = (d, f/c.fps, n0)
    return dict(blade_in_body=[round(w[0]*100, 1), w[1], w[2]])

# ------------------------------------------------------------------ stance: towering, blade low and wide on his right, left claw open
FL, FR = (.23, .19, 14, 0, 0), (-.25, -.17, -36, 0, 0)
LH0 = H((.46, .90, .14), (.10, -.84, .50), (-.35, .30, .85))
SW0 = S((-.45, .87, .10), (-.52, -.50, .69), (-.2, -.8, -.5))
IDLE = dict(pelvis=(-.01, -.075, .0), pelvis_rot=(-16, 2, 0), chest=(-8, 9, 1), head=(23, 8, -1), sword=SW0, lhand=LH0)
def _stance():
    a = V('stance', 1.); a.key(0, **{k: IDLE[k] for k in ('pelvis', 'pelvis_rot', 'chest', 'head')}); a.arm(0, (-54, -60, .94), (-37, -30)); a.larm(0, (50, -62, .90), (0, 0, 26)); a.resolve(); g = lambda k: a.tr[k].k[0][1]
    q = g('sq'); return S(np.array(g('sp')), q.apply([0, 1., 0]), q.apply([1., 0, 0])), dict(pos=np.array(g('lp')), rot=g('lq'))
SW0, LH0 = _stance(); IDLE.update(sword=SW0, lhand=LH0)
def idle_key(a, t, **k): d = dict(IDLE); d.update(k); a.key(t, **d); return a
def links(n, ev):
    """((clip, time) it starts from, clip it ends in)"""
    src, t = ev.get('start_from', ('idle', 0)) if n != 'stagger_out' else ('stagger_loop', 0); return (src, warp(src, t)), 'stagger_loop' if n == 'stagger_in' else 'idle'
CL = {}
def clip(f): CL[f.__name__] = f; return f

@clip
def idle():
    """slow giant's breathing, 4.6 s: chest swells, shoulders and blade follow late, weight drifts, one slow look"""
    T = 4.6; a = V('idle', T, loop=True); F = int(round(T*60))+1; ts = np.arange(F)/60; s = lambda k, ph=0., A=1.: A*(np.sin(2*np.pi*(k*ts/T-ph))-np.sin(-2*np.pi*ph)); br = s(1, .0)
    base = {k: np.asarray(IDLE[k], float) for k in ('pelvis', 'pelvis_rot', 'chest', 'head')}
    st = lambda *c: np.stack([np.broadcast_to(x, (F,)) for x in c], 1)
    a.dense['pelvis'] = base['pelvis']+st(s(1, .30, .014), .009*br, s(1, .15, .008)); a.dense['pelvis_rot'] = base['pelvis_rot']+st(s(1, .35, 1.6), -.6*br, s(1, .30, 1.1)); a.dense['chest'] = base['chest']+st(s(1, .42, 1.8), -3.6*br+s(2, .1, .4), s(1, .5, .9)); a.dense['head'] = base['head']+st(s(1, .55, 3.2)+s(2, .2, 1.1), 2.8*s(1, .06), s(1, .6, 1.3))
    a.dense['clavL'] = st(0*ts, 3.8*s(1, .04)); a.dense['clavR'] = st(0*ts, 3.3*s(1, .05))
    a.dense['sp'] = np.asarray(SW0['pos'])+st(s(1, .28, .010), .013*s(1, .09), s(1, .22, .012)); q0 = frame(SW0['dir'], SW0['edge']); a.dense['sq'] = R.concatenate([R.from_euler('yx', [x, y], degrees=True)*q0 for x, y in zip(s(1, .33, 2.4), s(1, .18, 2.0))])
    for k in range(5): t = T*k/4; b = np.sin(2*np.pi*(t/T-.1))+np.sin(.2*np.pi); a.key(t, lhand=dict(pos=np.array(LH0['pos'])+[.008*b, .014*b, .012*(np.cos(2*np.pi*t/T)-1)], rot=R.from_euler('yxz', [2.*b, -3.*b, 1.5*b], degrees=True)*LH0['rot']))
    a.fin((0, 'claw'), (1.4, 'relax'), (2.6, 'claw'), (T, 'claw')); return a

@clip
def a_sweep_r():
    """0.8 s held wind-up, body coiled away, blade out wide on his right; hips fire, huge low right-to-left cut"""
    a = V('a_sweep_r', 2.7); idle_key(a, 0, root=(0, 0, 0))
    a.key(.22, pelvis=(-.03, -.10, -.03), pelvis_rot=(-36, 3, 2), chest=(-15, 10, 3), head=(44, 3, -2)); a.arm(.22, (-88, -42, .90), (-72, -14)); a.larm(.22, (22, -36, .80), (0, 0, 30))
    a.key(.54, pelvis=(-.08, -.20, -.10), pelvis_rot=(-62, 3, 6), chest=(-34, 12, 7), head=(82, -1, -6), root=(0, 0, 0)); a.arm(.54, (-112, 6, .92), (-122, 33)); a.larm(.54, (-12, -12, .90), (-15, 0, 60))
    a.key(.94, pelvis=(-.10, -.25, -.13), pelvis_rot=(-70, 4, 7), chest=(-42, 14, 8), head=(93, -2, -8), root=(0, 0, 0)); a.arm(.94, (-120, 9, .95), (-132, 38)); a.larm(.94, (-20, -10, .92), (-15, 0, 62))
    a.key(1.03, pelvis=(-.05, -.25, -.04), pelvis_rot=(-48, 9, 4)); a.key(1.05, chest=(-45, 16, 7), head=(76, -6, -6)); a.arm(1.075, (-108, -6, .96), (-140, 10)); a.larm(1.07, (0, -14, .92), (-10, 0, 50))
    a.key(1.14, pelvis=(.02, -.30, .05), pelvis_rot=(4, 17, 0), root=(0, .16, 0)); a.key(1.17, chest=(-16, 23, 0), head=(14, -18, 0)); a.arm(1.185, (-52, -27, .97), (-88, -11)); a.larm(1.17, (62, -14, .95), (-20, 0, 20))
    a.arm(1.255, (8, -29, .98), (-26, -17))
    a.key(1.26, pelvis=(.06, -.32, .05), pelvis_rot=(50, 16, -4), root=(0, .29, 0)); a.key(1.30, chest=(24, 23, -6), head=(-46, -14, 4)); a.arm(1.335, (62, -21, .97), (32, -10)); a.larm(1.32, (128, -6, .95), (-20, 0, 0))
    a.arm(1.45, (98, -8, .84), (76, 11)); a.key(1.50, pelvis=(.07, -.35, .04), pelvis_rot=(64, 12, -5), chest=(38, 19, -8), head=(-74, -9, 6), root=(0, .35, 0)); a.larm(1.52, (172, -12, .90), (0, 0, 10))
    a.key(1.72, pelvis=(.07, -.35, .03), pelvis_rot=(66, 11, -5), chest=(41, 17, -8), head=(-78, -8, 6), root=(0, .37, 0)); a.arm(1.72, (124, -4, .74), (98, 24)); a.larm(1.76, (174, -18, .86), (5, 0, 15))
    a.key(2.05, pelvis=(.05, -.22, .06), pelvis_rot=(30, 7, -2), chest=(14, 12, -3), head=(-30, 2, 2), root=(0, .44, 0)); a.arm(2.06, (46, -34, .80), (6, -8)); a.larm(2.1, (100, -46, .86), (0, 0, 20))
    a.key(2.32, pelvis=(.00, -.10, .01), pelvis_rot=(-4, 3, 0), chest=(-2, 9, 0), head=(10, 6, 0)); a.arm(2.34, (-24, -54, .90), (-24, -20)); idle_key(a, 2.7, root=(0, .49, 0))
    a.step('L', .93, 1.15, .26, .64, 20, .10, 14, -22).step('R', 1.24, 1.56, FR[0], FR[1]+.17, FR[2], .045, 0, 0).step('R', 1.90, 2.34, FR[0], FR[1]+.49, FR[2], .10).step('L', 2.38, 2.62, FL[0], FL[1]+.49, FL[2], .03, 14, -4)
    a.heel('R', (0, 0), (1.05, 0), (1.27, 30), (1.72, 34), (1.95, 24), (2.12, 0)).pivot('R', (0, 0), (1.05, 0), (1.29, 36), (1.80, 38), (2.15, 0)).heel('L', (0, 0), (.50, 0), (.8, 4), (1.0, 0))
    a.fin((0, 'claw'), (.5, 'open'), (1.0, 'claw'), (1.25, 'open'), (1.7, 'claw'), (2.7, 'claw'))
    return a.info(hit=[[1.09, 1.40, 'weapon']], combo=[1.50, 1.80], cancel=2.35, track=[[0, .94, 130], [.94, 1.10, 50]], swoosh=[1.12], steps=[1.14, 2.32])

SRZ = -.37      # a_sweep_l starts in a_sweep_r's held follow-through (t = 1.72)
@clip
def a_sweep_l():
    """backhand out of a_sweep_r's follow-through: gathers over the left shoulder, right foot drives through"""
    a = V('a_sweep_l', 2.65); a.f0 = {'L': (.26, .64+SRZ, 20), 'R': (FR[0], FR[1]+.17+SRZ, FR[2])}
    a.key(0, root=(0, 0, 0), pelvis=(.07, -.35, .03), pelvis_rot=(66, 11, -5), chest=(41, 17, -8), head=(-78, -8, 6)); a.arm(0, (124, -4, .74), (98, 24)); a.larm(0, (174, -18, .86), (5, 0, 15))
    a.key(.32, pelvis=(.09, -.27, .03), pelvis_rot=(75, 7, -4), chest=(45, 15, -6), head=(-88, -4, 6)); a.arm(.32, (148, 2, .66), (150, 48)); a.larm(.32, (150, -34, .80), (0, 0, 20))
    a.key(.64, pelvis=(.10, -.29, .02), pelvis_rot=(82, 6, -3), chest=(48, 16, -5), head=(-97, -3, 5), root=(0, 0, 0)); a.arm(.64, (164, 4, .64), (232, 46)); a.larm(.64, (140, -38, .76), (0, 0, 20))
    a.key(.73, pelvis=(.05, -.30, .08), pelvis_rot=(54, 13, -2)); a.key(.75, chest=(50, 21, -4), head=(-78, -10, 5)); a.arm(.775, (128, -7, .84), (198, 20)); a.larm(.78, (108, -40, .74), (0, 0, 20))
    a.key(.84, pelvis=(-.02, -.33, .11), pelvis_rot=(6, 20, 2), root=(0, .16, 0)); a.key(.865, chest=(14, 28, 0), head=(-16, -22, 0)); a.arm(.885, (62, -26, .97), (112, -9)); a.larm(.89, (92, -30, .82), (-10, 0, 20))
    a.arm(.955, (4, -28, .98), (48, -16))
    a.key(.96, pelvis=(-.07, -.34, .11), pelvis_rot=(-36, 20, 4), root=(0, .35, 0)); a.key(1.00, chest=(-30, 27, 6), head=(46, -20, -6)); a.arm(1.035, (-50, -20, .98), (-10, -8)); a.larm(1.04, (72, -8, .93), (-20, 0, 30))
    a.arm(1.17, (-84, -10, .97), (-52, 26)); a.key(1.20, pelvis=(-.08, -.32, .10), pelvis_rot=(-50, 18, 6), chest=(-44, 23, 9), head=(78, -16, -9), root=(0, .43, 0)); a.larm(1.22, (48, 4, .95), (-20, 0, 40))
    a.key(1.46, pelvis=(-.08, -.30, .09), pelvis_rot=(-52, 16, 6), chest=(-47, 21, 9), head=(82, -14, -9), root=(0, .45, 0)); a.arm(1.46, (-96, -5, .94), (-68, 35)); a.larm(1.46, (44, 0, .92), (-15, 0, 40))
    a.key(1.90, pelvis=(-.03, -.17, .06), pelvis_rot=(-32, 8, 2), chest=(-20, 13, 3), head=(48, 0, -3), root=(0, .52, 0)); a.arm(1.92, (-84, -40, .90), (-72, -10)); a.larm(1.90, (46, -34, .84), (0, 0, 30)); idle_key(a, 2.65, root=(0, .60, 0))
    a.step('R', .12, .52, -.20, .02, 4, .08, 26, -8).step('R', .66, .85, -.27, .66, -10, .08, 10, -22).step('L', 1.62, 2.04, FL[0], FL[1]+.60, FL[2], .11).step('R', 2.12, 2.48, FR[0], FR[1]+.60, FR[2], .05, 20, -6)
    a.heel('R', (0, 34), (.10, 30), (.35, 0), (2.65, 0)).pivot('R', (0, 38), (.12, 38), (.5, 0)).heel('L', (0, 0), (.84, 0), (1.05, 26), (1.46, 32), (1.66, 22), (1.82, 0)).pivot('L', (0, 0), (.2, 0), (.60, 14), (.80, 6), (1.06, -20), (1.60, -22), (1.95, 0))
    a.fin((0, 'claw'), (.6, 'fist'), (.95, 'open'), (1.4, 'claw'), (2.65, 'claw'))
    return a.info(hit=[[.80, 1.11, 'weapon']], combo=[1.20, 1.52], cancel=2.25, track=[[0, .64, 110], [.64, .80, 45]], swoosh=[.83], steps=[.52, .85, 2.04, 2.48], start_from=['a_sweep_r', 1.72])

@clip
def a_slam():
    """from the backhand's follow-through: the blade climbs, both hands close on the hilt in front of the brow, he coils, hilt beside the horns so the face stays in view, and hangs there far too long (1.1 s), then drops everything"""
    a = V('a_slam', 3.4); a.f0 = {'L': (.26, .64+SRZ-.45, 20), 'R': (-.27, .21, -10)}
    a.key(0, root=(0, 0, 0), pelvis=(-.08, -.30, .09), pelvis_rot=(-52, 16, 6), chest=(-47, 21, 9), head=(82, -14, -9)); a.arm(0, (-96, -5, .94), (-68, 35)); a.larm(0, (44, 0, .92), (-15, 0, 40))
    a.key(.30, pelvis=(-.02, -.20, .02), pelvis_rot=(-40, 6, 4), chest=(-34, 4, 6), head=(68, -2, -6)); a.arm(.30, (-72, 34, .94), (-88, 74)); a.larm(.30, (4, 14, .86), (-10, 0, 30))
    a.key(.62, pelvis=(.03, -.11, -.08), pelvis_rot=(-22, -4, 0), chest=(-18, -10, 0), head=(38, 12, 0), root=(0, 0, 0)); a.arm2(.62, (-46, 20, .86), (4, 110)); a.key(.50, lhand='grip')
    a.key(1.10, pelvis=(.03, -.06, -.12), pelvis_rot=(-27, -8, 0), chest=(-23, -18, 0), head=(48, 22, 0), root=(0, 0, 0)); a.arm2(1.10, (-47, 33, .88), (7, 124))
    a.key(1.20, pelvis=(.04, -.09, .0), pelvis_rot=(-20, 3, 0), root=(0, .05, 0)); a.key(1.22, chest=(-20, -18, 0), head=(38, 13, 0)); a.arm2(1.23, (-36, 42, .92), (4, 124))
    a.arm2(1.29, (-13, 43, .96), (1, 102))
    a.key(1.32, pelvis=(.01, -.26, .10), pelvis_rot=(2, 22, 0), root=(0, .22, 0)); a.arm2(1.34, (0, 16, .98), (0, 56)); a.key(1.36, chest=(0, 10, 0), head=(0, -18, 0)); a.arm2(1.375, (0, -18, .98), (0, 17))
    a.key(1.43, pelvis=(-.01, -.37, .10), pelvis_rot=(5, 31, 0), chest=(2, 26, 0), head=(-6, -34, 0), root=(0, .30, 0)); a.arm2(1.42, (0, -50, .98), (0, -20.5), stop=True)
    a.arm2(1.47, (0, -48, .97), (0, -19.5)); a.key(1.56, pelvis=(-.01, -.41, .09), pelvis_rot=(6, 33, 0), chest=(2, 30, 0), head=(-8, -40, 0)); a.arm2(1.58, (0, -49, .96), (0, -18.5))
    a.key(1.98, pelvis=(-.01, -.39, .08), pelvis_rot=(5, 31, 0), chest=(2, 27, 0), head=(-7, -36, 0), root=(0, .30, 0), lhand='grip'); a.arm2(1.98, (0, -50, .97), (0, -18.5))
    a.key(2.22, pelvis=(-.02, -.30, .0), pelvis_rot=(-8, 18, 0), chest=(-8, 10, 0), head=(14, -12, 0), lhand='grip', root=(0, .31, 0)); a.arm2(2.22, (-12, -50, .86), (-6, -20))
    a.key(2.62, pelvis=(-.01, -.16, .02), pelvis_rot=(-18, 6, 0), chest=(-10, 10, 1), head=(26, 4, -1), root=(0, .38, 0)); a.arm(2.62, (-44, -44, .90), (-26, -20)); a.larm(2.37, (6, -50, .88), (0, 0, 30)); a.larm(2.70, (30, -40, .84), (0, 0, 20)); idle_key(a, 3.4, root=(0, .43, 0))
    a.heel('L', (0, 32), (.18, 26), (.42, 0), (.70, 0), (1.05, 10), (1.24, 14), (1.42, 38), (2.0, 38), (2.3, 26), (2.5, 0)).pivot('L', (0, -22), (.12, -22), (.5, 0)).step('R', .20, .56, -.24, .02, -24, .09, 20, -6).step('R', 1.14, 1.37, -.26, .56, -14, .15, 24, -16).step('L', 2.34, 2.78, FL[0], FL[1]+.43, FL[2], .12).step('R', 2.86, 3.2, FR[0], FR[1]+.43, FR[2], .06, 18, -4).heel('R', (0, 0), (.62, 0), (.8, 14), (1.08, 20), (1.25, 0))
    a.floor(-.012, (1.39, 0), (1.425, 1), (2.02, 1), (2.24, 0)).fin((0, 'claw'), (.4, 'open'), (.52, 'fist'), (2.3, 'fist'), (2.7, 'claw')).elbow('r', (0, 0, 0), (.5, 0, 0), (.66, 25, 1), (1.20, 25, 1), (1.31, 0, 0)).elbow('l', (0, 0, 0), (.5, 0, 0), (.66, -10, 1), (1.20, -10, 1), (1.31, 0, 0))
    return a.info(edge=[[1.36, 2.16]], hit=[[1.30, 1.43, 'weapon']], combo=[1.75, 2.05], cancel=2.75, track=[[0, 1.10, 120], [1.10, 1.27, 35]], swoosh=[1.27], steps=[.56, 1.37, 2.78, 3.2], fx=[dict(t=1.41, id='slam')], start_from=['a_sweep_l', 1.46])

@clip
def a_thrust():
    """blade levelled at the hip, left claw measuring the distance; a wing-driven 7 m lunge behind the point"""
    a = V('a_thrust', 2.9); idle_key(a, 0, root=(0, 0, 0)); Z = 3.53
    a.key(.28, pelvis=(-.04, -.14, -.05), pelvis_rot=(-42, 4, 3), chest=(-18, 12, 3), head=(54, 0, -3)); a.arm(.28, (-128, -52, .80), (-24, -16)); a.larm(.28, (12, -26, .86), (0, 0, 40))
    a.key(.58, pelvis=(-.07, -.26, -.12), pelvis_rot=(-62, 8, 5), chest=(-26, 18, 5), head=(80, -8, -6), sword=S((-.42, .91, -.42), (.10, -.02, .99), (0, -1, 0)), root=(0, 0, 0)); a.larm(.58, (-4, -8, .94), (-34, 0, 64))
    a.key(.94, pelvis=(-.08, -.33, -.17), pelvis_rot=(-68, 9, 6), chest=(-30, 21, 6), head=(90, -10, -8), sword=S((-.43, .87, -.50), (.10, -.01, .99), (0, -1, 0)), root=(0, 0, 0)); a.larm(.94, (-10, -6, .96), (-38, 0, 66))
    a.key(1.04, pelvis=(-.04, -.30, .10), pelvis_rot=(-42, 20, 3), root=(0, .55, 0)); a.key(1.06, chest=(-28, 24, 4), head=(66, -22, -4), sword=S((-.42, .79, -.26), (.05, -.02, .99), (0, -1, 0))); a.larm(1.06, (20, -14, .92), (-20, 0, 50))
    a.key(1.18, pelvis=(.0, -.28, .14), pelvis_rot=(4, 28, 0), root=(0, 2.05, 0)); a.key(1.19, chest=(12, 22, 0), head=(-14, -30, 0)); a.arm(1.18, (-24, -40, .86), (-1, -6)); a.larm(1.18, (74, -20, .92), (-10, 0, 20))
    a.arm(1.27, (6, -29, 1.), (1, -7))
    a.key(1.30, pelvis=(.04, -.35, .12), pelvis_rot=(34, 24, -3), root=(0, 3.12, 0), chest=(28, 22, -4), head=(-58, -24, 3)); a.larm(1.32, (150, -10, .95), (-10, 0, 0))
    a.key(1.44, pelvis=(.05, -.38, .10), pelvis_rot=(42, 22, -4), chest=(32, 22, -5), head=(-70, -22, 4), root=(0, 3.34, 0)); a.arm(1.42, (10, -28, 1.), (3, -6)); a.larm(1.48, (164, -6, .95), (-10, 0, 0))
    a.key(1.82, pelvis=(.05, -.36, .10), pelvis_rot=(42, 20, -4), chest=(31, 20, -5), head=(-69, -18, 4), root=(0, 3.38, 0)); a.arm(1.82, (10, -30, .98), (2, -3)); a.larm(1.82, (162, -10, .92), (-5, 0, 5))
    a.key(2.25, pelvis=(.02, -.18, .03), pelvis_rot=(8, 8, 0), chest=(6, 12, 0), head=(-8, 0, 0), root=(0, 3.47, 0)); a.arm(2.25, (-14, -46, .84), (-14, -12)); a.larm(2.25, (84, -48, .84), (0, 0, 20)); idle_key(a, 2.9, root=(0, Z, 0))
    f = lambda t, L=None, Rr=None: a.key(t, **({'footL': L} if L else {}), **({'footR': Rr} if Rr else {}))
    f(0, FL, FR); f(.90, FL, FR); f(.96, (*FL[:3], .02, 14)); f(1.03, (.22, .70, 12, .17, 10), (-.25, -.17, -34, 0, 42)); f(1.055, None, (-.25, -.08, -33, .05, 54)); f(1.09, (.21, 1.42, 10, .22, 4), (-.25, .42, -30, .14, 60)); f(1.18, (.21, 2.52, 8, .20, -8), (-.24, 1.62, -26, .22, 64)); f(1.26, (.22, Z+.13, 8, .08, -18), (-.24, 2.44, -26, .15, 48)); f(1.31, (.22, Z+.19, 8, 0, -4), (-.24, 2.84, -28, .09, 40)); f(1.38, None, (-.24, Z-.62, -30, 0, 34)); f(1.95, None, (-.24, Z-.62, -30, 0, 32)); f(2.06, None, (-.24, Z-.58, -30, .02, 34)); f(2.24, None, (-.25, Z-.36, -34, .10, 16)); f(2.42, None, FR[:1]+(Z+FR[1],)+FR[2:]); f(2.9, FL[:1]+(Z+FL[1],)+FL[2:], FR[:1]+(Z+FR[1],)+FR[2:])
    a.fin((0, 'claw'), (.55, 'open'), (1.0, 'open'), (1.3, 'claw'), (2.9, 'claw'))
    return a.info(hit=[[1.10, 1.33, 'weapon']], combo=[1.55, 1.85], cancel=2.4, track=[[0, .94, 150], [.94, 1.06, 30]], swoosh=[1.08], steps=[1.31, 1.38, 2.42], fx=[dict(t=.97, id='flap')])

@clip
def a_spin():
    """coils until his back is almost turned, then a full two-step turn with the blade dragged round at knee height"""
    a = V('a_spin', 2.95); idle_key(a, 0, root=(0, 0, 0))
    a.key(.34, pelvis=(.02, -.18, .02), pelvis_rot=(34, 8, -2), chest=(26, 15, -4), head=(-48, -4, 3)); a.arm(.34, (76, -34, .84), (104, -8)); a.larm(.34, (110, -40, .84), (0, 0, 20))
    a.key(.60, pelvis=(.05, -.27, .08), pelvis_rot=(66, 12, -4), chest=(42, 20, -7), head=(-86, -8, 6), root=(0, 0, 0)); a.arm(.60, (150, -16, .70), (206, 4)); a.larm(.60, (150, -34, .82), (0, 0, 20))
    a.key(.88, pelvis=(.06, -.31, .08), pelvis_rot=(76, 13, -5), chest=(47, 22, -8), head=(-98, -8, 7), root=(0, 0, 0)); a.arm(.88, (166, -14, .68), (228, 6)); a.larm(.88, (158, -34, .80), (0, 0, 20))
    yt = Track(); [yt.add(*x) for x in ((.88, (76.,)), (.97, (44.,)), (1.08, (-52.,)), (1.19, (-158.,)), (1.30, (-262.,)), (1.41, (-352.,)), (1.52, (-402.,)), (1.66, (-416.,)), (1.95, (-420.,)))]
    rel = lambda t, *k: float(PchipInterpolator(k[::2], k[1::2])(np.clip(t, k[0], k[-2])))
    for t in np.arange(54, 118)/60:                    # keyed on every frame: hand and blade follow true circles, not chords
        y = yt.eval(np.array([t]))[0, 0]; cy = rel(t, .88, 47, .99, 48, 1.10, 18, 1.25, -14, 1.52, -34, 1.95, -44); b = y+cy; hy = rel(t, .88, 0, 1.0, 30, 1.95, 0)
        a.key(t, pelvis=(rel(t, .88, .06, 1.1, .0, 1.4, .02, 1.95, -.05), rel(t, .88, -.31, .99, -.35, 1.10, -.20, 1.21, -.10, 1.32, -.22, 1.44, -.38, 1.60, -.37, 1.95, -.30), rel(t, .88, .08, 1.1, .12, 1.4, .10, 1.95, .06)), pelvis_rot=(y, rel(t, .88, 13, 1.1, 10, 1.4, 16, 1.95, 15), rel(t, .88, -5, 1.15, 4, 1.5, 6, 1.95, 6)), chest=(cy, rel(t, .88, 22, 1.1, 26, 1.5, 25, 1.95, 21), rel(t, .88, -8, 1.2, 0, 1.6, 8)),
              head=(rel(t, .88, -98, .97, -76, 1.08, 20, 1.15, 34, 1.22, -20, 1.30, -52, 1.38, -20, 1.52, 40, 1.66, 84, 1.95, 88), rel(t, .88, -8, 1.2, -14, 1.95, -12), 0), root=(0, rel(t, .88, 0, 1.02, .16, 1.41, .72, 1.6, .84, 1.95, .86), 0))
        av = b+rel(t, .88, 43, .98, 36, 1.08, 14, 1.19, -10, 1.30, -26, 1.41, -40, 1.52, -48, 1.66, -50, 1.95, -44); a.arm(t, (av, rel(t, .88, -14, 1.03, -25, 1.45, -25, 1.60, -12, 1.95, -6), rel(t, .88, .68, 1.0, .88, 1.08, .97, 1.95, .95)), (av+rel(t, .88, 62, 1.0, 66, 1.10, 48, 1.41, 40, 1.52, 38, 1.66, 34, 1.95, 32), rel(t, .88, 6, .95, 4, 1.05, -10, 1.45, -16, 1.54, -10, 1.68, 8, 1.95, 22)))
        a.larm(t, (b+rel(t, .88, 35, 1.05, 66, 1.3, 88, 1.5, 104, 1.95, 118), rel(t, .88, -34, .97, -46, 1.1, -26, 1.5, -4), rel(t, .88, .80, 1.1, .88, 1.5, .94)), (-10, 0, 20))
    a.key(2.36, pelvis=(-.03, -.16, .04), pelvis_rot=(-390, 7, 2), chest=(-18, 13, 2), head=(46, 2, -2), root=(0, .90, 0)); a.arm(2.36, (-442, -40, .90), (-430, -12)); a.larm(2.34, (-314, -36, .84), (0, 0, 20))
    d = dict(IDLE); d['pelvis_rot'] = (-376, 2, 0); a.key(2.95, root=(0, .91, 0), **d)
    a.step('R', .30, .62, -.10, .36, 46, .08, 24, -8).step('L', 1.05, 1.45, .16, 1.08, -332, .20, 30, -8, orbit=True).step('R', .99, 1.36, -.27, .60, -396, .20, 26, -6, orbit=True).step('L', 2.02, 2.38, FL[0], FL[1]+.91, FL[2]-360, .08, 18, -6).step('R', 2.45, 2.75, FR[0], FR[1]+.91, FR[2]-360, .05, 18, -4)
    a.pivot('R', (0, 0), (.62, 0), (.88, 8), (.99, -14), (1.2, 0)).pivot('L', (0, 0), (.3, 0), (.6, 22), (.9, 26), (1.05, -34), (1.3, 0))
    a.fin((0, 'claw'), (.6, 'fist'), (1.1, 'open'), (2.0, 'claw'))
    return a.info(edge=[[.99, 1.62]], hit=[[.99, 1.50, 'weapon']], combo=[1.72, 1.98], cancel=2.45, track=[[0, .88, 120], [.88, 1.0, 40]], swoosh=[1.0, 1.25], steps=[.62, 1.36, 1.44, 2.38, 2.75], air=[1.06, 1.35])

@clip
def a_upper():
    """drops low, tip bites the floor behind him, scraped forward in sparks and torn up through the player"""
    a = V('a_upper', 2.7); idle_key(a, 0, root=(0, 0, 0))
    a.key(.26, pelvis=(-.04, -.17, -.02), pelvis_rot=(-40, 8, 3), chest=(-18, 18, 3), head=(52, -4, -3)); a.arm(.26, (-104, -54, .92), (-108, -22)); a.larm(.26, (24, -30, .84), (0, 0, 30))
    a.key(.56, pelvis=(-.08, -.32, -.07), pelvis_rot=(-60, 13, 6), chest=(-32, 29, 5), head=(84, -20, -7), root=(0, 0, 0)); a.arm(.56, (-136, -44, .95), (-168, -22)); a.larm(.56, (0, -22, .90), (-10, 0, 40))
    a.key(.84, pelvis=(-.09, -.35, -.09), pelvis_rot=(-64, 14, 6), chest=(-35, 31, 5), head=(90, -22, -8), root=(0, 0, 0)); a.arm(.84, (-140, -42, .96), (-174, -21)); a.larm(.84, (-6, -20, .91), (-10, 0, 42))
    a.key(.94, pelvis=(-.04, -.36, .02), pelvis_rot=(-42, 18, 4), root=(0, .10, 0)); a.key(.97, chest=(-36, 32, 3), head=(68, -26, -4)); a.arm(.985, (-104, -50, .97), (-136, -18)); a.larm(.99, (30, -16, .90), (-10, 0, 30))
    a.key(1.05, pelvis=(.02, -.33, .08), pelvis_rot=(0, 16, 0), root=(0, .28, 0)); a.key(1.08, chest=(-18, 24, 0), head=(20, -22, 0)); a.arm(1.085, (-48, -52, .97), (-78, -23)); a.larm(1.10, (84, -20, .92), (-10, 0, 15))
    a.arm(1.15, (-8, -26, .99), (-34, -6))
    a.key(1.17, pelvis=(.05, -.22, .06), pelvis_rot=(34, 2, -5), root=(0, .40, 0)); a.key(1.20, chest=(14, 2, -6), head=(-32, -4, 4)); a.arm(1.215, (24, 18, .99), (10, 38)); a.larm(1.22, (140, -30, .94), (-5, 0, 5))
    a.key(1.32, pelvis=(.05, -.06, .08), pelvis_rot=(52, -7, -6), root=(0, .47, 0)); a.key(1.34, chest=(28, -13, -8), head=(-62, 8, 6)); a.arm(1.31, (48, 47, .97), (66, 74)); a.larm(1.38, (166, -42, .94), (0, 0, 0))
    a.key(1.62, pelvis=(.05, -.08, .07), pelvis_rot=(54, -6, -6), chest=(30, -12, -8), head=(-66, 9, 6), root=(0, .50, 0)); a.arm(1.60, (58, 50, .93), (140, 62)); a.larm(1.62, (164, -44, .92), (0, 0, 0))
    a.key(2.02, pelvis=(.02, -.12, .04), pelvis_rot=(20, 3, -2), chest=(8, 7, -2), head=(-14, 4, 1), root=(0, .53, 0)); a.arm(2.0, (-4, 8, .84), (18, 56)); a.larm(2.04, (96, -52, .86), (0, 0, 15)); a.arm(2.3, (-42, -40, .88), (-30, 0)); idle_key(a, 2.7, root=(0, .55, 0))
    a.step('L', .86, 1.10, .24, .74, 16, .10, 18, -18).step('R', 1.06, 1.34, -.24, .20, 4, .05, 30, 26).step('R', 1.90, 2.24, FR[0], FR[1]+.55, FR[2], .06, 14, -4)
    a.heel('R', (0, 0), (1.22, 0), (1.36, 34), (1.72, 32), (1.94, 14), (2.1, 0)).pivot('R', (0, 0), (1.3, 0), (1.45, 12), (1.8, 12), (2.1, 0))
    a.floor(.004, (.30, 0), (.54, 1), (1.09, 1), (1.17, 0)).fin((0, 'claw'), (.6, 'open'), (1.1, 'open'), (1.5, 'claw'))
    return a.info(hit=[[1.03, 1.27, 'weapon']], combo=[1.40, 1.68], cancel=2.3, track=[[0, .84, 120], [.84, 1.0, 45]], swoosh=[1.08], steps=[1.10, 1.34, 2.24], fx=[dict(t=.54, id='scrape'), dict(t=.95, id='scrape'), dict(t=1.05, id='scrape')])

@clip
def a_leap():
    """deep crouch, wing beat, an unnatural hang at the top - and 1.4 tonnes of armour come down behind the blade"""
    a = V('a_leap', 3.5); idle_key(a, 0, root=(0, 0, 0)); Z = 4.0
    a.key(.30, pelvis=(-.02, -.24, -.04), pelvis_rot=(-22, 14, 0), chest=(-10, 20, 1), head=(30, -14, -1)); a.arm(.30, (-104, -46, .92), (-116, -12)); a.larm(.30, (104, -46, .88), (0, 0, 20))
    a.key(.62, pelvis=(-.02, -.43, -.05), pelvis_rot=(-14, 26, 0), chest=(-8, 30, 1), head=(22, -44, -1), root=(0, 0, 0)); a.arm(.62, (-132, -26, .94), (-150, 6)); a.larm(.62, (132, -26, .92), (0, 0, 20)); a.key(.74, pelvis=(-.02, -.45, -.03), pelvis_rot=(-14, 28, 0), root=(0, .02, 0))
    a.key(.86, pelvis=(0, .02, .10), pelvis_rot=(-8, 16, 0), root=(0, .42, 0)); a.key(.86, chest=(-4, -6, 0), head=(12, -6, 0)); a.arm(.86, (-74, -18, .95), (-70, 22)); a.larm(.86, (70, -10, .94), (0, 0, 20))
    a.key(1.02, pelvis=(0, .76, .06), pelvis_rot=(-6, 4, 0), chest=(-4, -14, 0), head=(10, 14, 0), root=(0, 1.75, 0)); a.arm(1.0, (-46, 48, .92), (-50, 92)); a.larm(1.0, (24, 34, .86), (0, 0, 20))
    a.key(1.20, pelvis=(0, 1.02, .02), pelvis_rot=(-20, -4, 0), chest=(-18, -14, 0), head=(36, 24, 0), root=(0, 2.85, 0), lhand='grip'); a.arm2(1.20, (-46, 24, .86), (4, 112))
    a.key(1.36, pelvis=(0, .94, .04), pelvis_rot=(-22, 8, 0), chest=(-22, -20, 0), head=(42, 22, 0), root=(0, 3.45, 0)); a.arm2(1.35, (-46, 36, .88), (7, 126))
    a.arm2(1.42, (-14, 42, .95), (1, 106)); a.key(1.46, pelvis=(0, .34, .08), pelvis_rot=(0, 28, 0), root=(0, 3.82, 0)); a.key(1.47, chest=(0, 8, 0), head=(0, -10, 0)); a.arm2(1.465, (0, 18, .98), (0, 60)); a.arm2(1.50, (0, -16, .98), (0, 18))
    a.key(1.54, pelvis=(-.01, -.42, .08), pelvis_rot=(6, 34, 0), chest=(2, 26, 0), head=(-6, -36, 0), root=(0, 3.98, 0)); a.arm2(1.54, (0, -48, .98), (0, -18.5), stop=True); a.arm2(1.59, (0, -46, .97), (0, -17.5))
    a.key(1.66, pelvis=(-.01, -.47, .06), pelvis_rot=(7, 36, 0), chest=(2, 31, 0), head=(-8, -44, 0), root=(0, Z, 0)); a.arm2(1.70, (0, -47, .96), (0, -16))
    a.key(2.10, pelvis=(-.01, -.45, .05), pelvis_rot=(6, 34, 0), chest=(2, 28, 0), head=(-7, -40, 0), root=(0, Z, 0), lhand='grip'); a.arm2(2.10, (0, -48, .97), (0, -16.5))
    a.key(2.38, pelvis=(-.02, -.33, -.02), pelvis_rot=(-8, 20, 0), chest=(-8, 12, 0), head=(14, -14, 0), lhand='grip'); a.arm2(2.38, (-12, -50, .86), (-6, -20)); a.key(2.80, pelvis=(-.01, -.17, .0), pelvis_rot=(-18, 7, 0), chest=(-10, 11, 1), head=(26, 4, -1)); a.arm(2.80, (-46, -44, .90), (-28, -20)); a.larm(2.53, (6, -50, .88), (0, 0, 30)); a.larm(2.86, (32, -40, .84), (0, 0, 20)); idle_key(a, 3.5, root=(0, Z, 0))
    f = lambda t, L, Rr: a.key(t, footL=L, footR=Rr)
    f(0, FL, FR); f(.62, FL, FR); f(.76, (*FL[:3], 0, 22), (*FR[:3], 0, 26)); f(.85, (FL[0], .27, 14, .11, 62), (FR[0], -.06, -30, .13, 64)); f(1.02, (.20, 1.55, 10, .82, 62), (-.20, 1.32, -14, .80, 70)); f(1.20, (.19, 2.78, 8, 1.18, 46), (-.22, 2.42, -14, 1.16, 74)); f(1.36, (.21, 3.52, 10, 1.02, 24), (-.24, 3.05, -18, 1.06, 60)); f(1.46, (.24, Z+.12, 14, .34, -6), (-.27, 3.62, -28, .36, 20))
    f(1.525, (FL[0], Z+FL[1], FL[2], 0, 0), (-.29, 3.75, -36, 0, 8)); f(1.60, (FL[0], Z+FL[1], FL[2], 0, 0), (-.29, 3.75, -36, 0, 22)); f(2.4, (FL[0], Z+FL[1], FL[2], 0, 0), (-.29, 3.75, -36, 0, 16)); f(2.66, (FL[0], Z+FL[1], FL[2], 0, 0), (-.29, 3.75, -36, 0, 0)); f(2.86, (FL[0], Z+FL[1], FL[2], 0, 0), (-.27, 3.79, -36, .05, 14)); f(3.05, (*(FL[0], FL[1]+Z, FL[2]), 0, 0), (FR[0], FR[1]+Z, FR[2], 0, 0)); f(3.5, (*(FL[0], FL[1]+Z, FL[2]), 0, 0), (FR[0], FR[1]+Z, FR[2], 0, 0))
    a.floor(-.012, (1.515, 0), (1.545, 1), (2.14, 1), (2.40, 0)).fin((0, 'claw'), (.6, 'open'), (1.05, 'open'), (1.2, 'fist'), (2.4, 'fist'), (2.8, 'claw')).elbow('r', (0, 0, 0), (1.05, 0, 0), (1.2, 25, 1), (1.34, 25, 1), (1.44, 0, 0)).elbow('l', (0, 0, 0), (1.05, 0, 0), (1.2, -10, 1), (1.34, -10, 1), (1.44, 0, 0))
    return a.info(edge=[[1.46, 2.30]], hit=[[1.44, 1.55, 'weapon']], combo=[1.85, 2.15], cancel=2.8, track=[[0, .74, 140], [.80, 1.36, 60]], swoosh=[1.42], steps=[1.53], air=[.80, 1.52], fx=[dict(t=.78, id='flap'), dict(t=1.54, id='slam')])

@clip
def a_wings():
    """breath in, arms and wings thrown enormous for 0.9 s, then everything claps shut round the player"""
    a = V('a_wings', 3.1); idle_key(a, 0, root=(0, 0, 0))
    a.key(.24, pelvis=(0, -.20, .03), pelvis_rot=(-8, 14, 0), chest=(-4, 26, 0), head=(12, -4, 0)); a.arm(.24, (-18, -46, .84), (-30, -18)); a.larm(.24, (22, -42, .80), (10, 0, 20))
    a.key(.56, pelvis=(0, -.08, .05), pelvis_rot=(-4, -6, 0), chest=(-2, -20, 0), head=(6, -12, 0), root=(0, 0, 0)); a.arm(.58, (-86, 12, .96), (-66, 52)); a.larm(.56, (96, 14, .96), (-22, 0, 0))
    a.key(1.0, pelvis=(0, -.10, .06), pelvis_rot=(-4, -8, 0), chest=(-2, -24, 0), head=(5, -16, 2)); a.arm(1.0, (-90, 15, .97), (-66, 55)); a.larm(1.0, (101, 17, .97), (-26, 0, 0))
    a.key(1.46, pelvis=(0, -.13, .02), pelvis_rot=(-4, -9, 0), chest=(-2, -27, 0), head=(5, -12, 0), root=(0, 0, 0)); a.arm(1.46, (-95, 17, .97), (-70, 59)); a.larm(1.46, (108, 19, .97), (-30, 0, 0))
    a.key(1.55, pelvis=(0, -.18, .12), pelvis_rot=(-2, 10, 0), root=(0, .12, 0)); a.key(1.575, chest=(0, -6, 0), head=(2, -20, 0)); a.arm(1.60, (-62, 2, .97), (-78, 26)); a.larm(1.59, (70, 6, .95), (-10, 0, 10))
    a.key(1.66, pelvis=(0, -.33, .14), pelvis_rot=(0, 26, 0), root=(0, .24, 0), chest=(0, 30, 0), head=(0, -34, 0)); a.arm(1.70, (-8, -26, .92), (-32, 0)); a.larm(1.69, (0, -18, .88), (20, 0, 30))
    a.key(1.80, pelvis=(0, -.37, .12), pelvis_rot=(0, 29, 0), chest=(0, 38, 0), head=(0, -40, 0), root=(0, .28, 0)); a.arm(1.84, (12, -48, .80), (14, -12)); a.larm(1.82, (-26, -26, .80), (25, 0, 35))
    a.key(2.16, pelvis=(0, -.34, .10), pelvis_rot=(-2, 26, 0), chest=(-1, 34, 0), head=(2, -34, 0), root=(0, .30, 0)); a.arm(2.16, (9, -48, .81), (12, -13)); a.larm(2.16, (-20, -30, .80), (20, 0, 35))
    a.key(2.56, pelvis=(-.01, -.16, .02), pelvis_rot=(-12, 8, 0), chest=(-6, 14, 1), head=(18, 2, -1)); a.arm(2.56, (-38, -50, .88), (-32, -22)); a.larm(2.56, (36, -46, .82), (0, 0, 20)); idle_key(a, 3.1, root=(0, .30, 0))
    a.step('L', 1.46, 1.66, .25, .52, 14, .11, 14, -14).step('R', 2.28, 2.62, FR[0], FR[1]+.30, FR[2], .07).step('L', 2.66, 2.9, FL[0], FL[1]+.30, FL[2], .03, 10, -4).heel('R', (0, 0), (1.52, 0), (1.70, 24), (2.2, 24), (2.44, 0)).heel('L', (0, 0), (.4, 0), (.6, 10), (1.0, 8), (1.4, 10), (1.6, 0))
    a.fin((0, 'claw'), (.08, 'claw'), (.28, 'fist'), (.6, 'open'), (1.55, 'open'), (1.8, 'claw'))
    return a.info(hit=[[1.74, 1.90, 'body']], combo=[2.0, 2.3], cancel=2.55, track=[[0, 1.46, 80]], swoosh=[1.58], steps=[1.66, 2.62], fx=[dict(t=.42, id='flap'), dict(t=1.78, id='burst')])

@clip
def a_back():
    """bounds away behind a sweeping cut that throws a crescent of flame"""
    a = V('a_back', 1.95); idle_key(a, 0, root=(0, 0, 0)); Z = -1.52
    a.key(.22, pelvis=(-.05, -.26, .02), pelvis_rot=(-48, 14, 4), chest=(-32, 20, 5), head=(74, -10, -5), root=(0, 0, 0)); a.arm(.24, (-112, -16, .92), (-136, 16)); a.larm(.24, (6, -18, .90), (-10, 0, 50))
    a.key(.34, pelvis=(-.04, -.31, -.02), pelvis_rot=(-52, 15, 4), root=(0, -.05, 0)); a.key(.37, chest=(-37, 22, 5), head=(82, -12, -6)); a.arm(.385, (-116, -12, .94), (-148, 18)); a.larm(.37, (0, -16, .90), (-10, 0, 52))
    a.key(.46, pelvis=(-.01, -.09, -.06), pelvis_rot=(-14, -2, 0), root=(0, -.52, 0)); a.key(.485, chest=(-26, 10, 2), head=(38, -6, -2)); a.arm(.475, (-80, -30, .97), (-116, -12)); a.larm(.48, (56, -10, .92), (-10, 0, 25))
    a.arm(.535, (-20, -38, .99), (-54, -27))
    a.key(.57, pelvis=(.01, .03, -.04), pelvis_rot=(30, -6, -3), root=(0, -1.00, 0)); a.key(.59, chest=(14, 4, -4), head=(-36, 0, 4)); a.arm(.59, (36, -32, .98), (8, -24)); a.larm(.60, (112, -4, .94), (-10, 0, 5))
    a.arm(.67, (80, -14, .90), (58, 2)); a.key(.72, pelvis=(.02, -.17, -.02), pelvis_rot=(44, 8, -4), chest=(28, 14, -6), head=(-64, -8, 5), root=(0, -1.39, 0)); a.larm(.74, (150, 0, .94), (-10, 0, 0))
    a.key(.88, pelvis=(.02, -.35, .04), pelvis_rot=(46, 16, -4), chest=(32, 23, -6), head=(-70, -18, 6), root=(0, -1.50, 0)); a.arm(.88, (102, -10, .78), (78, 20)); a.larm(.92, (156, -14, .90), (0, 0, 10))
    a.key(1.10, pelvis=(.02, -.30, .03), pelvis_rot=(42, 14, -3), chest=(28, 19, -5), head=(-63, -12, 5), root=(0, Z, 0)); a.arm(1.10, (96, -12, .77), (70, 17)); a.larm(1.12, (148, -24, .88), (0, 0, 15))
    a.key(1.48, pelvis=(.0, -.15, .01), pelvis_rot=(6, 6, 0), chest=(4, 12, 0), head=(-4, 4, 0)); a.arm(1.44, (34, -34, .80), (4, -6)); a.larm(1.5, (84, -48, .86), (0, 0, 20)); a.arm(1.68, (-26, -54, .90), (-26, -20)); idle_key(a, 1.95, root=(0, Z, 0))
    f = lambda t, L, Rr: a.key(t, footL=L, footR=Rr)
    f(0, FL, FR); f(.28, FL, FR); f(.375, (.23, .19, 14, .01, 26), (-.25, -.18, -36, .01, 18)); f(.41, (.23, .06, 14, .07, 40), (-.25, -.29, -35, .08, 28)); f(.48, (.22, -.27, 14, .19, 44), (-.25, -.64, -34, .20, 34)); f(.58, (.22, -.66, 12, .30, 30), (-.26, -1.18, -34, .27, 26)); f(.69, (.23, -1.14, 12, .16, 16), (-.27, -1.81, -38, .07, 16)); f(.735, (.23, -1.235, 13, .10, 12), (-.27, -1.82, -38, 0, 10)); f(.82, (.24, -1.24, 14, 0, 4), (-.27, -1.82, -38, 0, 0)); f(1.2, (.24, -1.24, 14, 0, 0), (-.27, -1.82, -38, 0, 0)); f(1.34, (.24, -1.28, 14, .04, 10), (-.27, -1.82, -38, 0, 0)); f(1.48, (FL[0], Z+FL[1], 14, 0, 0), (-.27, -1.82, -38, 0, 0)); f(1.62, (FL[0], Z+FL[1], 14, 0, 0), (-.26, -1.75, -37, .05, 12)); f(1.78, (FL[0], Z+FL[1], 14, 0, 0), (FR[0], Z+FR[1], FR[2], 0, 0)); f(1.95, (FL[0], Z+FL[1], 14, 0, 0), (FR[0], Z+FR[1], FR[2], 0, 0))
    a.fin((0, 'claw'), (.5, 'open'), (1.0, 'claw'))
    return a.info(hit=[[.46, .65, 'weapon']], combo=[1.0, 1.4], cancel=1.45, track=[[0, .36, 160]], swoosh=[.47], steps=[.73, .82], air=[.42, .72], fx=[dict(t=.36, id='flap'), dict(t=.535, id='crescent')])

@clip
def a_stomp():
    """fast punish for hugging his legs: knee up, weight on the left leg, straight down"""
    a = V('a_stomp', 1.6); idle_key(a, 0, root=(0, 0, 0))
    a.key(.34, pelvis=(.16, -.06, .06), pelvis_rot=(-10, -4, 6), chest=(-8, 14, 8), head=(20, 18, -6)); a.arm(.34, (-88, -14, .94), (-70, 18)); a.larm(.34, (74, -14, .90), (-10, 0, 20))
    a.key(.46, pelvis=(.17, -.04, .06), pelvis_rot=(-9, -6, 7), chest=(-8, 15, 9), head=(20, 22, -6)); a.arm(.47, (-90, -6, .95), (-72, 24)); a.larm(.46, (76, -8, .91), (-12, 0, 20))
    a.key(.58, pelvis=(.05, -.25, .12), pelvis_rot=(-10, 18, -2), chest=(-6, 28, -2), head=(16, -4, 0)); a.arm(.60, (-86, -34, .93), (-72, -6)); a.larm(.60, (80, -36, .88), (0, 0, 20))
    a.key(.68, pelvis=(.04, -.30, .13), pelvis_rot=(-10, 21, -2), chest=(-6, 32, -2), head=(16, -6, 0)); a.arm(.74, (-84, -42, .92), (-68, -14)); a.larm(.72, (80, -44, .86), (0, 0, 20)); a.key(.88, pelvis=(.04, -.27, .11), pelvis_rot=(-11, 18, -1), chest=(-7, 27, -1), head=(18, -2, 0))
    a.key(1.18, pelvis=(.05, -.12, .03), pelvis_rot=(-14, 6, 1), chest=(-8, 13, 1), head=(22, 5, -1)); a.arm(1.18, (-70, -52, .90), (-52, -24)); a.larm(1.18, (52, -50, .84), (0, 0, 20)); idle_key(a, 1.6, root=(0, 0, 0))
    f = lambda t, L, Rr: a.key(t, footL=L, footR=Rr)
    f(0, FL, FR); f(.08, FL, (*FR[:3], 0, 16)); f(.20, FL, (-.25, .02, -28, .28, 34)); f(.36, FL, (-.22, .30, -18, .56, 8)); f(.47, FL, (-.21, .34, -16, .60, -8)); f(.555, FL, (-.21, .40, -14, .20, -4)); f(.59, FL, (-.21, .41, -14, 0, 0)); f(.94, FL, (-.21, .41, -14, 0, 0)); f(1.02, FL, (-.21, .37, -16, .03, 14)); f(1.14, FL, (-.23, .10, -26, .10, 12)); f(1.28, FL, (-.25, -.15, -35, .02, 6)); f(1.34, FL, FR); f(1.6, FL, FR)
    a.fin((0, 'claw'), (.4, 'open'), (.7, 'claw'))
    return a.info(hit=[[.58, .70, 'foot_r']], combo=[.80, 1.05], cancel=1.1, track=[[0, .46, 90]], steps=[.59, 1.34], fx=[dict(t=.585, id='stomp')])

# ------------------------------------------------------------------ reactions
KNEEL = dict(pelvis=(-.02, -.535, .02), pelvis_rot=(-14, 14, 2), chest=(-8, 30, 5), head=(16, 14, -8))      # on the right knee, hanging on the sword
KFL, KFR = (.24, .40, 16), (-.20, -.42, -12); TIP = np.array([-.50, -.03, 1.00])     # tip planted 3 cm into the stone
def kneel_arms(a, t, dy=0., d=0.): a.arm(t, (-26+d, 6+dy, .86), (-8+d, -56)); a.larm(t, (26, -62-dy, .86), (10, 0, 30)); return a

@clip
def hit_flinch():
    """a jolt through the left shoulder; the blade barely moves, he does not give ground"""
    a = V('hit_flinch', .62); idle_key(a, 0, root=(0, 0, 0))
    a.key(.09, pelvis=(-.02, -.085, -.05), pelvis_rot=(-4, -3, -2)); a.key(.12, chest=(17, -7, -9), head=(-6, 22, 8)); a.arm(.14, (-62, -50, .93), (-46, -24)); a.larm(.13, (84, -34, .80), (0, 0, 30))
    a.key(.24, pelvis=(-.01, -.10, -.035), pelvis_rot=(-9, 1, -1), chest=(8, 3, -5), head=(8, 12, 4)); a.arm(.28, (-74, -52, .92), (-54, -26)); a.larm(.27, (74, -46, .84), (0, 0, 24)); idle_key(a, .62, root=(0, 0, 0))
    return a.info(cancel=.3)

@clip
def stagger_in():
    """posture breaks: thrown back two steps, the head snaps up, then the knee goes and the sword catches him"""
    a = V('stagger_in', 1.5); idle_key(a, 0, root=(0, 0, 0)); Z = -.62
    a.key(.13, pelvis=(0, -.12, -.09), pelvis_rot=(-6, -10, -2), root=(0, -.04, 0)); a.key(.16, chest=(4, -28, -5), head=(4, -22, 4)); a.arm(.23, (-84, 2, .92), (-74, 52)); a.larm(.18, (82, 6, .90), (-20, 0, 20))
    a.key(.36, pelvis=(.02, -.24, -.08), pelvis_rot=(4, -9, 3), chest=(10, -24, 4), head=(-10, -16, -6), root=(0, -.34, 0)); a.arm(.42, (-70, 14, .94), (-84, 66)); a.larm(.40, (62, 14, .92), (-25, 0, 30))
    a.key(.62, pelvis=(-.03, -.19, -.02), pelvis_rot=(-20, 6, -4), chest=(-14, 8, -6), head=(26, 6, 6), root=(0, -.56, 0)); a.arm(.62, (-58, 0, .92), (-22, 44)); a.larm(.62, (48, -28, .88), (0, 0, 30))
    a.key(.84, pelvis=(-.03, -.34, .01), pelvis_rot=(-18, 14, 0), chest=(-11, 24, 1), head=(20, 18, -2), root=(0, -.61, 0)); a.arm(.84, (-40, 6, .90), (-4, -12)); a.larm(.86, (30, -50, .88), (0, 0, 30))
    a.key(1.0, pelvis=(-.02, -.555, .02), pelvis_rot=(-15, 17, 2), chest=(-8, 35, 5), head=(17, 24, -8), root=(0, Z, 0)); kneel_arms(a, 1.02, -5); a.key(1.2, pelvis=(-.02, -.53, .02), pelvis_rot=(-14, 13, 2), chest=(-8, 28, 5), head=(16, 12, -8)); a.key(1.5, root=(0, Z, 0), **KNEEL); kneel_arms(a, 1.5); a.plant(TIP+[0, 0, Z], (.86, 0), (1.0, 1), (1.5, 1))
    a.step('R', .10, .34, -.27, -.55, -40, .10, 10, 10).step('L', .27, .54, .25, -.36, 18, .11, 14, 4).step('R', .62, .92, KFR[0], KFR[1]+Z, KFR[2], .06, 20, 0).step('L', .66, .90, KFL[0], KFL[1]+Z, KFL[2], .06, 12, -10)
    a.heel('R', (0, 0), (.70, 0), (.96, 62), (1.5, 62)); a.fin((0, 'claw'), (.2, 'open'), (.9, 'open'), (1.1, 'claw'))
    return a.info(steps=[.34, .56, .92], fx=[dict(t=.98, id='knee', sfx='boss_step'), dict(t=1.0, id='plant', sfx='sword_drag')])

@clip
def stagger_loop():
    """hanging on the blade, heaving for breath - the riposte window"""
    T = 2.4; a = V('stagger_loop', T, loop=True)
    for k in range(9):
        t = T*k/8; w = 2*np.pi*t/T; b, c = np.sin(2*w), np.cos(2*w); s1 = np.sin(w)
        z = lambda k, ph, A: A*(np.sin(k*w-ph)+np.sin(ph)); kn = {k: np.array(v, float) for k, v in KNEEL.items()}
        a.key(t, pelvis=kn['pelvis']+[.010*s1, .008*b, .005*(c-1)], pelvis_rot=kn['pelvis_rot']+[1.5*s1, -1.5*b, 1.2*s1], chest=kn['chest']+[2*s1, -5.5*b, z(1, .5, 1.5)], head=kn['head']+[z(1, .8, 4), z(2, .7, 6), 3*s1], clavL=(0, z(2, .3, 5)), clavR=(0, z(2, .3, 4)), root=(0, 0, 0)); kneel_arms(a, t, 1.2*b, .8*s1)
    a.f0 = {'L': KFL, 'R': KFR}; a.heel('R', (0, 62)); a.plant(TIP, (0, 1), (T, 1)); a.fin((0, 'claw'), (1.2, 'relax'), (T, 'claw')); return a

@clip
def stagger_out():
    """plants the blade, drives up off the left leg, rolls the shoulders and is dangerous again"""
    a = V('stagger_out', 1.7); a.key(0, root=(0, 0, 0), **KNEEL); kneel_arms(a, 0); a.f0 = {'L': KFL, 'R': KFR}
    a.key(.24, pelvis=(.0, -.54, .07), pelvis_rot=(-12, 20, 0), chest=(-8, 34, 3), head=(16, -18, -4), root=(0, .02, 0)); a.arm(.26, (-24, 0, .88), (-8, -58)); a.larm(.26, (26, -58, .84), (10, 0, 30))
    a.key(.62, pelvis=(.05, -.22, .10), pelvis_rot=(-10, 16, -2), chest=(-6, 22, 0), head=(14, -16, 0), root=(0, .12, 0)); a.arm(.62, (-30, -30, .88), (-10, -52)); a.larm(.62, (44, -46, .88), (0, 0, 24)); a.plant(TIP, (0, 1), (.50, 1), (.74, 0))
    a.key(1.0, pelvis=(.02, -.10, .04), pelvis_rot=(-14, 1, 0), chest=(-8, -4, 2), head=(22, 12, 2), root=(0, .16, 0)); a.arm(1.0, (-62, -46, .93), (-48, -16)); a.larm(1.0, (62, -36, .88), (0, 0, 20)); a.key(1.28, pelvis=(-.01, -.11, .0), pelvis_rot=(-17, 4, 0), chest=(-9, 14, 0), head=(24, 4, -2)); idle_key(a, 1.7, root=(0, .16, 0))
    a.heel('R', (0, 62), (.40, 52), (.60, 0)).step('R', .50, .92, FR[0], FR[1]+.16, FR[2], .08, 10, 0).step('L', 1.02, 1.30, FL[0], FL[1]+.16, FL[2], .05, 14, -6); a.fin((0, 'claw'), (.8, 'fist'), (1.4, 'claw'))
    return a.info(cancel=1.35, steps=[.92, 1.30])

RIP_IN, RIP_OUT = .36, 1.20                   # ls.json 'riposte': impale .36, kick 1.20
@clip
def riposted():
    """victim of the riposte, from stagger_loop: impaled at 0.36 s, held, kicked free at 1.20 s, reels up and recovers"""
    a = V('riposted', 3.3); a.key(0, root=(0, 0, 0), **KNEEL); kneel_arms(a, 0); a.f0 = {'L': KFL, 'R': KFR}
    a.key(0.27, pelvis=(-.02, -.535, .02), pelvis_rot=(-13, 13, 2), chest=(-8, 24, 4), head=(14, -6, -6), root=(0, 0, 0)); kneel_arms(a, 0.288)
    a.key(0.411, pelvis=(-.01, -.49, -.05), pelvis_rot=(-10, 2, 0), chest=(-4, -6, 0), head=(6, -30, 0)); a.arm(0.442, (-40, 0, .88), (-12, -52)); a.larm(0.432, (62, 0, .90), (-30, 0, 20))
    a.key(0.606, pelvis=(-.01, -.52, -.01), pelvis_rot=(-11, 9, 1), chest=(-5, 16, 2), head=(8, 4, -4)); a.arm(0.626, (-30, 2, .86), (-8, -56)); a.larm(0.667, (8, -16, .60), (20, 0, 50))
    for i, t in enumerate((0.749, 0.852, 0.954, 1.057)): x = (-1)**i; a.key(t, chest=(-5+1.6*x, 20+2.2*x+i, 2-1.2*x), head=(8-3*x, 8+3*x, -5+2*x))
    a.key(1.118, pelvis=(-.02, -.54, .03), pelvis_rot=(-12, 14, 1)); a.arm(1.118, (-28, 2, .86), (-8, -56)); a.larm(1.118, (6, -20, .58), (24, 0, 50))
    a.key(1.258, pelvis=(-.01, -.42, .13), pelvis_rot=(-6, 20, 0), root=(0, .03, 0)); a.key(1.277, chest=(4, 30, -4), head=(-6, -34, 5)); a.arm(1.296, (-24, -4, .88), (-4, -54)); a.larm(1.316, (44, -24, .88), (-10, 0, 30)); a.plant(TIP, (0, 1), (1.258, 1), (1.45, 0))
    a.arm(1.45, (-48, -6, .90), (-8, -20))
    a.key(1.528, pelvis=(.0, -.20, -.02), pelvis_rot=(-12, -4, -2), chest=(-2, -22, -4), head=(8, -14, 6), root=(0, -.06, 0)); a.arm(1.605, (-68, -12, .90), (-28, 12)); a.larm(1.566, (70, -10, .90), (-15, 0, 20))
    a.key(1.903, pelvis=(-.03, -.24, .0), pelvis_rot=(-22, 10, 3), chest=(-14, 22, 6), head=(30, 16, -8), root=(0, -.30, 0)); a.arm(1.903, (-54, -46, .92), (-40, -26)); a.larm(1.903, (18, -34, .62), (15, 0, 50))
    a.key(2.385, pelvis=(-.02, -.17, .0), pelvis_rot=(-20, 8, 2), chest=(-12, 21, 4), head=(28, 4, -4), root=(0, -.36, 0)); a.arm(2.385, (-58, -50, .92), (-42, -28)); a.larm(2.385, (22, -36, .64), (15, 0, 48)); a.key(2.77, pelvis=(-.01, -.10, .0), chest=(-9, 6, 1), head=(24, 10, 0), pelvis_rot=(-17, 2, 0)); a.larm(2.77, (48, -44, .84), (0, 0, 24)); idle_key(a, 3.3, root=(0, -.36, 0))
    a.heel('R', (0, 62), (1.277, 58), (1.47, 0)).step('R', 1.373, 1.72, -.27, -.62, -40, .08, 10, 8).step('L', 1.662, 1.951, FL[0], FL[1]-.36, FL[2], .09, 14, 0).step('R', 2.433, 2.722, FR[0], FR[1]-.36, FR[2], .05, 14, 0)
    a.fin((0, 'claw'), (0.36, 'claw'), (0.462, 'open'), (0.719, 'claw'), (1.325, 'open'), (1.855, 'claw'))
    return a.info(cancel=2.529, impaled=[RIP_IN, RIP_OUT], steps=[1.72, 1.951, 2.722], fx=[dict(t=RIP_IN, id='impale'), dict(t=RIP_OUT, id='rip_out')], start_from=['stagger_loop', 0])

# ------------------------------------------------------------------ locomotion (in place; feet move at -speed)
def turn(name, sg):
    a = V(name, 1.3); e = lambda p: p*p*p*(p*(6*p-15)+10); T = 1.3; F = int(round(T*60))+1; ts = np.arange(F)/60; pr = e(np.clip((ts-.12)/.86, 0, 1)); a.dense['root'] = np.stack([0*ts, 0*ts, 90*sg*pr], 1)
    lead = lambda t, lag, amp: amp*np.sin(np.pi*np.clip((t-lag)/.85, 0, 1))*e(np.clip(t/.16, 0, 1))*e(np.clip((T-t)/.16, 0, 1))
    for t in np.linspace(0, T, 11):
        w = lead(t, .0, 1); a.key(t, pelvis=np.array(IDLE['pelvis'])+[.02*sg*lead(t, .1, 1), -.05*lead(t, .15, 1), .01*lead(t, .1, 1)], pelvis_rot=np.array(IDLE['pelvis_rot'])+[sg*lead(t, .02, 10), 2*w, -sg*3*w], chest=np.array(IDLE['chest'])+[sg*lead(t, -.05, 15), 3*w, -sg*2*w], head=np.array(IDLE['head'])+[sg*lead(t, -.12, 20), 0, 0])
    lag = lambda t: -sg*lead(t, .16, 1)
    for t in (0, .22, .44, .66, .88, 1.08, T):
        if t in (0, T): a.key(t, sword=SW0, lhand=LH0); continue
        q = lag(t); a.arm(t, (-58+16*q, -56+5*abs(q), .93), (-37+34*q, -29+6*abs(q))); a.larm(t, (56+14*q, -58+8*abs(q), .87), (0, 0, 24))
    r = R.from_euler('y', 90*sg, True); L1, R1 = r.apply([FL[0], 0, FL[1]]), r.apply([FR[0], 0, FR[1]]); mid = R.from_euler('y', 48*sg, True); L2, R2 = mid.apply([FL[0], 0, FL[1]]), mid.apply([FR[0], 0, FR[1]])
    o, i_ = ('L', 'R') if sg > 0 else ('R', 'L'); A = {'L': (L2, FL[2]+48*sg, L1, FL[2]+90*sg), 'R': (R2, FR[2]+48*sg, R1, FR[2]+90*sg)}
    for f_, t0, t1, k in ((o, .12, .44, 0), (i_, .38, .74, 0), (o, .68, .96, 1), (i_, .92, 1.18, 1)): p2 = A[f_][2*k]; a.step(f_, t0, t1, p2[0], p2[2], A[f_][2*k+1], .07, 20, -6)
    return a.info(yaw=90*sg, steps=[.44, .74, .96, 1.18], cancel=.95)
@clip
def turn_l(): return turn('turn_l', 1)
@clip
def turn_r(): return turn('turn_r', -1)

def gait(name, T, v, d, stance=.62, hip=0., lift=.10, foot_yaw=(12, -16), width=.17, lean=(0, 0), bob=.022, swayx=.045, drop=.075, tw=8., arm=None, larm=None, carry=0., run=False, head_down=9, heel=(-20, 42), armswing=1., shift=0.):
    """parametric heavy gait. d = travel heading (deg, 0 = forward, + = to his left); v m/s canonical; hip = pelvis yaw"""
    a = V(name, T, loop=True); F = int(round(T*60))+1; ts = np.arange(F)/60; u = ts/T; dv = np.array([np.sin(np.radians(d)), np.cos(np.radians(d))]); nv = np.array([dv[1], -dv[0]]); A = v*stance*T/2; sm = lambda x: (lambda x: x*x*(3-2*x))(np.clip(x, 0, 1))
    back = abs(d) > 120
    for k, ph, sx, fy in (('L', 0., 1, foot_yaw[0]), ('R', .5, -1, foot_yaw[1])):
        p = (u+ph) % 1; st = p < stance; sw = np.clip((p-stance)/(1-stance), 0, 1); m = 2*A/stance*(1-stance)                    # swing keeps the stance velocity at both ends (hermite)
        s = np.where(st, A-2*A*p/stance, (2*sw**3-3*sw**2+1)*(-A)+(sw**3-2*sw**2+sw)*(-m)+(-2*sw**3+3*sw**2)*A+(sw**3-sw**2)*(-m))
        lat = sx*width*(1 if abs(d) < 60 or back else 1); c = dv[None]*(s+shift)[:, None]+(nv*lat*(1 if not back else -1))[None]
        li = np.where(st, 0, lift*np.sin(np.pi*sw**.8)**1.3)
        hs, to = heel; up = p/stance
        pi = np.where(st, hs*(1-sm(p/.10))+to*sm((up-.62)/.38)**1.4, to*(1-sm(sw/.55))+hs*sm((sw-.5)/.42)) if not back else np.where(st, 26*(1-sm(p/.16))+(-9)*sm((up-.72)/.28), -9*(1-sm(sw/.3))+26*sm((sw-.35)/.5))
        o = np.zeros((F, 5)); o[:, :2] = c; o[:, 2] = fy; o[:, 3] = li; o[:, 4] = pi; o[-1] = o[0]; a.dense['foot'+k] = o
    w = 2*np.pi*u; mid = stance/2; c2 = np.cos(2*(w-2*np.pi*mid)); sL = np.cos(w-2*np.pi*mid)                                   # +1 = mid stance on the left leg
    if run: c2 = -c2
    pel = np.stack([swayx*sL+lean[0]*0, -drop+bob*c2, .012*np.sin(2*w)+0*u], 1); yaw = tw*np.cos(w-2*np.pi*.02)*(-1 if not back else 1)
    a.dense['pelvis'] = pel; a.dense['pelvis_rot'] = np.stack([hip+yaw, lean[1]*.45+1.2*np.sin(2*w+.6), (-3.2 if not run else -2.5)*sL], 1); h0, c0 = hip, -hip*.75
    a.dense['chest'] = np.stack([c0-yaw*1.75-6, lean[1]*.55+3-1.6*np.sin(2*w+.1), 3.4*np.cos(w-2*np.pi*(mid+.04))], 1); a.dense['head'] = np.stack([-(h0+c0)-a.dense['chest'][:, 0]*0+yaw*.7+6, head_down-lean[1]*.85+1.4*np.sin(2*w-.5), -1.2*np.cos(w-2*np.pi*(mid+.08))], 1)
    for k in range(9):
        t = T*k/8; q = np.cos(2*np.pi*(k/8)-2*np.pi*.08); q2 = np.sin(4*np.pi*k/8-.6)                                               # q +1 = left foot forward -> right arm forward
        aa, bb = arm; a.arm(t, (aa[0]+7*q*armswing, aa[1]+1.5*q2, aa[2]), (bb[0]+5*np.cos(2*np.pi*(k/8)-2*np.pi*.16)*armswing, bb[1]+2.2*np.sin(4*np.pi*k/8-1.2))); l = larm; a.larm(t, (l[0]+(22 if not run else 18)*q*armswing, l[1]+4*abs(q), l[2]-.03*q), (0, 0, 24))
    a.fin((0, 'claw')); hz = stance if stance > .5 else .5
    return a.info(speed_c=v, steps=[0., round(T/2, 3)])
WA = ((-62, -57, .93), (-42, -28)); WL = (60, -60, .90)
@clip
def walk_f(): return gait('walk_f', 1.5, .95, 0, arm=WA, larm=WL, lean=(0, 3), hip=-6)
@clip
def walk_b(): return gait('walk_b', 1.5, .95, 180, arm=WA, larm=WL, lean=(0, 1), hip=-8, lift=.08, stance=.64, tw=6, bob=.018, armswing=.6)
@clip
def walk_l(): return gait('walk_l', 1.5, .95, 90, arm=((-52, -56, .92), (-36, -26)), larm=(66, -56, .90), hip=36, foot_yaw=(48, 34), width=.13, lean=(0, 2), stance=.63, lift=.085, tw=6, bob=.018, armswing=.5)
@clip
def walk_r(): return gait('walk_r', 1.5, .95, -90, arm=((-66, -56, .92), (-48, -26)), larm=(48, -56, .90), hip=-44, foot_yaw=(-34, -54), width=.13, lean=(0, 2), stance=.63, lift=.085, tw=6, bob=.018, armswing=.5)
@clip
def run(): return gait('run', .92, 3.2, 0, stance=.30, shift=-.10, lift=.24, arm=((-122, -42, .94), (-150, -10)), larm=(46, -44, .82), lean=(0, 30), hip=-10, bob=.05, drop=.17, swayx=.02, tw=18, width=.10, heel=(-12, 58), run=True, head_down=4, armswing=1.8)

# ------------------------------------------------------------------ wings: (open, flap, sweep, raise) keys, both or (left, right); inertia is added on top
W0 = (.30, 0, 0, 0); DROOP = (.42, -.55, -4, -22)
def WK(n, T):
    k = np.linspace(0, T, 9); s = lambda h, ph=0.: np.sin(2*np.pi*(h*k/T-ph))
    if n == 'idle': return [(t, (.30+.045*a+.02*b, .03*a, 2.5*b, 2.2*a), (.30+.045*a-.02*b, .03*a, -2.5*b, 2.2*a)) for t, a, b in zip(k, s(1, .06), s(1, .40))]
    if n == 'stagger_loop': return [(t, (.42+.03*a, -.55+.05*a, -4+2*a, -22+3*a), (.40+.03*a, -.55+.05*a, -6+2*a, -20+3*a)) for t, a in zip(k, s(2, .06))]
    if n in ('walk_f', 'walk_b', 'walk_l', 'walk_r'):
        L, Rr = dict(walk_f=(.27, .27), walk_b=(.34, .34), walk_l=(.36, .26), walk_r=(.26, .36))[n]; y = dict(walk_f=-4, walk_b=6).get(n, 0)
        return [(t, (L+.02*a, .04*a, y+3.5*b, 2.4*a), (Rr+.02*a, .04*a, y-3.5*b, 2.4*a)) for t, a, b in zip(k, s(2, .16), s(1, .1))]
    if n == 'run': return [(t, (.44+.05*a, .12+.20*a, -26+4*b, 5+4*a), (.44+.05*a, .12+.20*a, -26-4*b, 5+4*a)) for t, a, b in zip(k, s(2, .10), s(1, .1))]
    if n in ('turn_l', 'turn_r'):
        i, o = (.36, .10, 8, 3), (.52, .06, -8, 5); L, Rr = (i, o) if n == 'turn_l' else (o, i); return [(0, W0), (.34, L, Rr), (.70, L, Rr), (T-.2, W0), (T, W0)]
    return dict(
        a_sweep_r=[(0, W0), (.42, (.34, .04, -18, 2), (.50, .22, -4, 6)), (.98, (.28, .06, -32, 2), (.66, .34, -4, 10)), (1.20, (.46, -.06, -20, 0), (.52, .06, -24, 4)), (1.42, (.76, -.16, -4, 2), (.36, .02, -34, 0)), (1.80, (.62, -.04, -4, 0), (.32, 0, -28, 0)), (2.45, W0), (2.7, W0)],
        a_sweep_l=[(0, (.64, -.05, -4, 0), (.32, 0, -30, 0)), (.40, (.62, .22, -4, 6), (.30, .04, -30, 2)), (.70, (.68, .34, -4, 10), (.28, .06, -32, 2)), (.92, (.50, .06, -24, 4), (.46, -.06, -20, 0)), (1.14, (.34, .02, -34, 0), (.78, -.16, -4, 2)), (1.55, (.30, 0, -28, 0), (.62, -.04, -4, 0)), (2.35, W0), (2.65, W0)],
        a_slam=[(0, (.30, 0, -28, 0), (.62, -.04, -4, 0)), (.45, (.70, .55, -8, 2)), (.85, (.94, .86, -8, 4)), (1.20, (.98, .95, -12, 6)), (1.34, (.96, .25, 0, 0)), (1.50, (.94, -.52, 12, 4)), (1.75, (.82, -.30, 4, 2)), (2.20, (.66, -.14, 0, 0)), (2.95, (.34, 0, 0, 0)), (3.2, W0), (3.4, W0)],
        a_thrust=[(0, W0), (.45, (.62, .40, 2, 4)), (.90, (.88, .74, 8, 6)), (1.10, (.72, -.60, -20, 0)), (1.24, (.56, -.30, -34, 0)), (1.42, (.72, .06, -8, 4)), (1.75, (.66, .04, -14, 3)), (2.45, (.36, 0, -4, 0)), (2.7, W0), (2.9, W0)],
        a_spin=[(0, W0), (.45, (.46, .14, -4, 4), (.30, .04, -26, 2)), (.86, (.52, .26, -4, 6), (.28, .05, -30, 2)), (1.05, (.66, .05, -18, 3)), (1.40, (.78, .0, -20, 2)), (1.62, (.40, 0, -28, 0), (.62, -.10, -4, 2)), (2.0, (.32, 0, -24, 0), (.50, -.04, -4, 0)), (2.6, W0), (2.95, W0)],
        a_upper=[(0, W0), (.45, (.56, -.18, -8, 6)), (.92, (.64, -.26, -12, 8)), (1.10, (.80, .10, -4, 4)), (1.30, (.98, .78, 2, 4)), (1.60, (.92, .62, -2, 4)), (2.05, (.60, .10, 0, 2)), (2.5, W0), (2.7, W0)],
        a_leap=[(0, W0), (.34, (.76, .55, -4, 4)), (.68, (1., 1., -10, 8)), (.80, (1., .45, 2, 4)), (.93, (1., -1., 16, 0)), (1.10, (.80, -.25, 0, 0)), (1.26, (1., .62, -8, 4)), (1.38, (1., .85, -10, 6)), (1.54, (.82, .70, -14, 8)), (1.70, (.96, -.12, 10, 6)), (2.05, (.80, -.06, 4, 6)), (2.60, (.52, 0, 0, 3)), (3.2, W0), (3.5, W0)],
        a_wings=[(0, W0), (.24, (.12, -.05, 6, -3)), (.36, (.60, .20, 2, 4)), (.54, (1.05, .30, 0, 4)), (1.0, (1.03, .38, -5, 5)), (1.36, (1.05, .50, -14, 7)), (1.44, (1.03, .20, 14, 4)), (1.545, (.94, -.16, 68, 2)), (1.70, (.84, -.20, 62, 0)), (2.0, (.74, -.15, 46, 0)), (2.56, (.42, 0, 8, 0)), (2.85, W0), (3.1, W0)],
        a_back=[(0, W0), (.20, (.66, .40, -8, 4)), (.35, (.94, .80, -14, 6)), (.52, (1., -.62, 26, 0)), (.66, (.88, -.20, 14, 2)), (.82, (.94, .34, 4, 5)), (1.05, (.74, .12, 0, 3)), (1.6, (.38, 0, 0, 0)), (1.75, W0), (1.95, W0)],
        a_stomp=[(0, W0), (.24, (.56, .28, -4, 5)), (.46, (.74, .50, -6, 8)), (.62, (.62, -.32, 6, 0)), (.85, (.50, -.12, 0, 0)), (1.35, W0), (1.6, W0)],
        hit_flinch=[(0, W0), (.11, (.56, .24, 6, 6), (.42, .14, 0, 4)), (.28, (.44, .02, 0, 2), (.38, .02, 0, 1)), (.5, W0), (.62, W0)],
        stagger_in=[(0, W0), (.20, (.82, .45, 4, 6), (.94, .58, 0, 6)), (.42, (.94, .62, -4, 6), (.80, .40, 6, 6)), (.68, (.66, .10, 8, 2), (.74, .30, 0, 4)), (.98, (.62, -.10, 6, 8), (.60, -.05, 2, 8)), (1.32, DROOP), (1.5, DROOP)],
        stagger_out=[(0, DROOP), (.28, (.36, -.10, -10, 4)), (.66, (.58, .28, -6, 6)), (1.02, (.80, .40, -8, 6)), (1.22, (.56, .05, 0, 2)), (1.5, W0), (1.7, W0)],
        riposted=[(0, DROOP), (0.306, (.40, -.15, -8, 4)), (0.462, (.90, .58, 2, 6), (.80, .48, 0, 6)), (0.688, (.62, .22, 8, 6)), (0.831, (.70, .30, 6, 6)), (0.995, (.60, .20, 8, 6)), (1.159, (.52, .05, 6, 6)), (1.316, (.96, .70, -4, 6)), (1.585, (.90, .30, 0, 6)), (1.903, (.56, -.18, 2, 4)), (2.433, (.42, -.08, 0, 2)), (3.011, W0), (3.3, W0)])[n]
_WC = {}
def with_wings(c, raw=False):
    """clip + helper plates + wings on the boss skeleton. Starts/ends exactly on the wing pose of the clip it is blended from/into"""
    n = c.name; key = (n, os.path.getmtime(f'{OUT}/c/{n}.pkl'))
    if key not in _WC:
        wk = WK(n, c.length); wk = [(warp(n, k[0]), *k[1:]) for k in wk] if n in WARP else wk; w = bw.wings(BODY, c, wk); F = c.frames; ts = np.arange(F)/60; T = ts[-1]; sm = lambda x: (lambda x: x*x*(3-2*x))(np.clip(x, 0, 1))
        if not c.loop:
            (src, t0), dst = links(n, c.events); A = wings_of(src); Z = wings_of(dst); f0 = int(round(t0*60))
            for t in 'lr': w[t] = bw.cross(bw.cross(w[t], A[t][f0], 1-sm(ts/.22)), Z[t][0], sm((ts-T+.30)/.30))
        _WC[key] = w
    return _WC[key] if raw else bw.extend(BODY, c, _WC[key])
def wings_of(n): return with_wings(load(n), raw=True)

# ------------------------------------------------------------------ driver
def persp():
    """adds view 'pl' = the player's low camera ~5 m in front of him (canonical units /2.03)"""
    import view3d, inspect
    if hasattr(view3d, "_draw0"): return
    view3d._draw0 = view3d.draw; view3d.PLS = MS; sm0 = view3d.skin_mats
    def skin_mats(skel, rot, t):
        """real inverse bind matrices for the shipped boss (his node rest has folded wings, the bind pose is spread)"""
        if len(skel.names) != 127 or not os.path.exists(BOSS): return sm0(skel, rot, t)
        if not hasattr(skin_mats, 'ib'): from gltf_kit import Glb; g = Glb(BOSS); s = g.j['skins'][0]; m = np.array(g.acc(s['inverseBindMatrices']), float).reshape(-1, 4, 4).transpose(0, 2, 1); nm = [g.j['nodes'][i]['name'] for i in s['joints']]; o = [nm.index(n) for n in skel.names]; skin_mats.ib = m[o]
        P, Q = skel.fk(rot, t); B = R.from_quat(Q).as_matrix(); ib = skin_mats.ib; M = np.zeros((len(P), 3, 4)); M[:, :, :3] = B@ib[:, :3, :3]; M[:, :, 3] = P+np.einsum('nij,nj->ni', B, ib[:, :3, 3]); return M, P, Q
    view3d.skin_mats = skin_mats
    src = inspect.getsource(view3d.draw); ns = view3d.__dict__; o = view3d.draw
    s2 = src.replace('def draw(', 'def _drawp(').replace('hasattr(draw,', 'hasattr(_drawp,').replace('draw.prog', '_drawp.prog').replace('V[:3, 3] = -V[:3, :3]@center; Pm = np.diag([1/half, 1/half, -1/50, 1.])', 'eye_ = np.array([center[0], .95*PLS, center[2]])+d*2.75*PLS; V[:3, 3] = -V[:3, :3]@eye_; Pm = np.array([[1.9, 0, 0, 0], [0, 1.9, 0, 0], [0, 0, -1.002, -.1], [0, 0, -1., 0]]); _drawp.M = Pm@V')
    exec(s2, ns); dp = ns['_drawp']
    class Pj:
        __array_ufunc__ = None
        def __init__(s, k, M, ce, half): s.k, s.M, s.ce, s.half = k, M, ce, half
        def __rmatmul__(s, v): h = s.M@np.append(np.asarray(v)+s.ce, 1.); return float(np.clip(h[s.k]/max(h[3], .05), -9, 9))*s.half
    def draw(p, view, center, half, size, floor=True):
        if view != 'pl': return o(p, view, center, half, size, floor)
        im, _ = dp(p, (.10, -.07, 1.), center, half, size, floor); return im, (Pj(0, dp.M, center, half), Pj(1, dp.M, center, half))
    view3d.draw = draw; view3d.VIEWS['pl'] = 'pl'
def tmp_mesh():
    """untextured preview mesh from the rig step's cache (scratch only, never shipped)"""
    p = OUT+'/bosstmp.glb'; src = SCRATCH+'/out/rig-boss/cache/skin.pkl'
    if os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(src): return p
    from gltf_kit import save_character
    d = pickle.load(open(src, 'rb')); sk = d['sk']; pr = []
    for m in (0, 1, 2):
        rs = [r for r in d['recs'] if r['MAT'] == m]; o = np.cumsum([0]+[len(r['P']) for r in rs]); ct = lambda k: np.concatenate([np.asarray(r[k]) for r in rs])
        pr.append(dict(P=ct('P'), N=ct('N'), UV=np.zeros((o[-1], 2)), I=np.concatenate([r['F']+a for r, a in zip(rs, o)]).astype('u4'), J=np.vectorize(lambda n: sk.ix.get(n, 0) if n else 0)(ct('J')), W=ct('W').astype(float), material=m, name=f'm{m}'))
    save_character(p, sk, pr, materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=[*c, 1])) for c in ((.42, .36, .33), (.50, .22, .16), (.25, .24, .30))]); return p
def solve_all(names):
    for n in names:
        t = time.time(); c = CL[n]().go(); c.name = n; pickle.dump(dict(rot=c.rot, pos=c.pos, loop=c.loop, ev=c.events, rep=c.report), open(f'{OUT}/c/{n}.pkl', 'wb')); print(f'   {time.time()-t:.0f}s', c.__dict__['events'].get('hit'))
def load(n): d = pickle.load(open(f'{OUT}/c/{n}.pkl', 'rb')); c = Clip(n, SK, d['rot'], d['pos'], 60, d['loop'], d['ev']); c.report = d['rep']; return c
HYPER = dict(a_sweep_r=(.94, 1.40), a_sweep_l=(.64, 1.11), a_slam=(.62, 1.60), a_thrust=(.94, 1.44), a_spin=(.88, 1.60), a_upper=(.84, 1.32), a_leap=(.62, 1.70), a_wings=(.56, 1.94), a_stomp=(.34, .70))   # poise armour: from the commitment to the end of the blow
def step_feet(c, st):
    """the engine reads steps by index parity (even = left, odd = right): pad with -1 (never fires) where the real order does not alternate"""
    P = np.stack([c.fk(f)[0][[IX['ball_l'], IX['ball_r']], 1] for f in range(c.frames)]); o = []; land = [(np.flatnonzero((P[:-1, k] >= .025) & (P[1:, k] < .025))+1)/60 for k in (0, 1)]
    for t in st:
        k = int(np.argmin([np.abs(x-t).min() if len(x) else 9 for x in land]))                  # the foot whose touchdown is nearest
        if len(o) % 2 != k: o.append(-1)
        o.append(t)
    return o
def export():
    """boss1.glb lives on the shipped boss skeleton, so everything with a length is in WORLD METRES of the 3.7 m body: root/pelvis tracks, json root and speed (AnimDB divides by the rig scale)"""
    cs, J = [], {}; rd = lambda x: [rd(v) for v in x] if isinstance(x, (list, tuple)) else (round(float(x), 3) if isinstance(x, (int, float, np.floating)) and not isinstance(x, bool) else x)
    for n in CL:
        c = load(n); ev = c.events or {}; w = with_wings(c); w.pos = {k: np.asarray(v, float)*MS for k, v in w.pos.items()}; w.name = n; assert np.isfinite(w.rot).all() and all(np.isfinite(v).all() for v in w.pos.values()), n
        cs.append(w); r = w.pos['root']; j = dict(len=round(c.length, 3), loop=bool(c.loop), root=[round(float(x), 3)+0. for x in (r[-1]-r[0])[[0, 2]]])
        if 'speed_c' in ev: j['speed'] = round(ev['speed_c']*MS, 3)
        if 'yaw' in ev: j['yaw'] = ev['yaw']
        for k in ('hit', 'combo', 'cancel', 'track', 'swoosh', 'air', 'impaled'):
            if k in ev: j[k] = rd(ev[k])
        if n in HYPER: j['hyper'] = rd([warp(n, t) for t in HYPER[n]])
        if 'steps' in ev: j['steps'] = rd(ev['steps'] if c.loop else step_feet(c, ev['steps']))
        if 'fx' in ev: j['fx'] = [{**f, 't': round(float(f['t']), 3)} for f in ev['fx']]
        (src, t0), dst = links(n, ev)
        if src != 'idle': j['after'] = [src, t0]
        if dst != 'idle': j['ends'] = dst
        if n == 'riposted': j['sync'] = 'riposte'
        J[n] = j
    os.makedirs(OUT+'/ship', exist_ok=True); g = OUT+'/ship/boss1.glb'; save_anims(g, BODY.sk, cs); open(OUT+'/ship/boss1.json', 'w', encoding='utf8').write('{\n'+',\n'.join(json.dumps(k)+': '+json.dumps(v) for k, v in J.items())+'\n}\n')
    for x in ('glb', 'json'): os.replace(f'{OUT}/ship/boss1.{x}', f'{ROOT}/game/anim/boss1.{x}')
    print('exported', len(cs), 'clips', round(os.path.getsize(ROOT+'/game/anim/boss1.glb')/1e6, 2), 'MB')
def main(A):
    cmd = A[0]; opt = {'-v': 'q,front,side,qb', '-n': '12', '-t': '', '-o': '', '-s': '200', '-h': '3.3'}; nm = []; i = 1
    while i < len(A):
        if A[i] in opt: opt[A[i]] = A[i+1]; i += 2
        else: nm.append(A[i]); i += 1
    nm = nm or list(CL)
    if cmd in ('solve', 'both'): solve_all(nm)
    if cmd in ('sheet', 'both'):
        persp(); n = int(opt['-n']); char = BOSS if os.path.exists(BOSS) and '-m' not in A else tmp_mesh()
        for x in nm:
            c = with_wings(load(x)); fr = None; lo, near = bw.check(BODY, c, BLADE*MS); print(x, 'wing floor', lo, 'blade-wing', near)
            if opt['-t']: a, b = [float(v) for v in opt['-t'].split(',')]; fr = [int(round((a+(b-a)*k/(n-1))*60)) for k in range(n)]
            kw = dict(weapon=REQ) if os.path.exists(REQ) else {}
            preview([c], f'{OUT}/{x}{opt["-o"]}.jpg', two_hand=.31, n=n, views=opt['-v'].split(','), size=int(opt['-s']), frames=fr, char=char, scale=MS, blade=BLADE*MS, half=float(opt['-h']), **kw)
    if cmd == 'export': export()
if __name__ == '__main__': main(sys.argv[1:])
