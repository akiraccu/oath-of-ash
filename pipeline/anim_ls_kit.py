"""Layered retarget kit used by anim_ls.py (longsword + shield).
Pro clips (30 fps keys) are spline-resampled through a time warp, then layered: stance blend in/out, footstep warping (planted balls never
move, swings are re-timed), body offsets, shield-arm poses, optional keyed sword path with a two-bone arm, leg IK with the pro knee plane.
All arrays are per frame; quaternions xyzw; clip space = actor space at t=0 (+Z forward, +X own left). Root never yaws."""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animkit import *
import animkit as AK
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
OUT = SCRATCH+'/out/anim-ls'; ROOTD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); GAME = os.path.join(ROOTD, 'game')
os.makedirs(OUT, exist_ok=True)
N = len(SK.names); PAR = SK.parent; FPS = 60; TIP = .885

# ---------- vectorised quaternion algebra ----------
def qm(a, b):
    ax, ay, az, aw = np.moveaxis(np.asarray(a, float), -1, 0); bx, by, bz, bw = np.moveaxis(np.asarray(b, float), -1, 0)
    return np.stack([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz], -1)
def qi(a): return np.asarray(a, float)*np.array([-1., -1, -1, 1])
def qr(q, v):
    q = np.asarray(q, float); v = np.asarray(v, float); u = q[..., :3]; t = 2*np.cross(u, v); return v+q[..., 3:]*t+np.cross(u, t)
def qlog(q):
    q = np.where(q[..., 3:] < 0, -q, q); n = np.linalg.norm(q[..., :3], axis=-1, keepdims=True); return q[..., :3]*np.where(n > 1e-9, 2*np.arctan2(n, q[..., 3:])/np.maximum(n, 1e-12), 2.)
def qexp(v):
    v = np.asarray(v, float); a = np.linalg.norm(v, axis=-1, keepdims=True); return np.concatenate([v*np.where(a > 1e-9, np.sin(a/2)/np.maximum(a, 1e-12), .5), np.cos(a/2)], -1)
def qs(a, b, w):
    """slerp a->b"""
    w = np.asarray(w, float); w = w.reshape(w.shape+(1,)*(np.ndim(a)-w.ndim)); return qm(a, qexp(qlog(qm(qi(a), b))*w))
def qe(e):
    """(yaw,pitch,roll) degrees -> quat, same convention as animkit.ypr"""
    e = np.radians(np.atleast_2d(np.asarray(e, float))); y, p, r = e.T; z = np.zeros_like(y); f = lambda v: qexp(np.stack(v, -1)); return qm(qm(f([z, y, z]), f([p, z, z])), f([z, z, r]))
def qf(y, x):
    """frames from Y axis and approximate X axis (arrays)"""
    y = unit(y); x = np.asarray(x, float); x = unit(x-y*(x*y).sum(-1, keepdims=True)); M = np.stack([x, y, np.cross(x, y)], -1); return R.from_matrix(M).as_quat()
def smooth(t, a, b): x = np.clip((np.asarray(t, float)-a)/max(b-a, 1e-6), 0, 1); return x*x*(3-2*x)
def smoother(t, a, b): x = np.clip((np.asarray(t, float)-a)/max(b-a, 1e-6), 0, 1); return x**3*(10-15*x+6*x*x)
def keyed(ts, ks):
    """[(t, value), ...] -> monotone smooth curve (values scalar or vector); third element 1 = come to rest there"""
    ks = sorted(ks, key=lambda k: k[0])
    if len(ks) == 1: return np.tile(np.atleast_1d(np.asarray(ks[0][1], float)), (len(ts), 1))
    tr = Track()
    for k in ks: tr.add(k[0], np.atleast_1d(np.asarray(k[1], float)), len(k) > 2 and bool(k[2]))
    return tr.eval(np.asarray(ts))
Q0r = np.array(Q0); RI = lambda n: IX[n]

# ---------- pro sources at their native 30 fps keys ----------
_SRC = None
def sources():
    global _SRC
    if _SRC is None:
        p = OUT+'/src30_cc0.pkl'
        if os.path.exists(p): _SRC = pickle.load(open(p, 'rb'))
        else:
            _SRC = {}
            for path in (UAL1, UAL2):
                for k, c in load_clips(path, SK, 30).items():
                    if k in _SRC: continue
                    pw = np.stack([c.fk(f)[0][IX['pelvis']] for f in range(c.frames)]); rz = c.pos['root'][:, 2] if 'root' in c.pos else np.zeros(c.frames); _SRC[k] = (continuous(c.rot), pw, rz)
            pickle.dump(_SRC, open(p, 'wb'))
    return _SRC
class Src:
    """concatenation of pro clips as one 30 fps key list (last key of one = first key of the next)"""
    def __init__(s, *names):
        q, p, r = [], [], []; off = 0.; s.start = {}
        for n in names:
            a, b, c = sources()[n]; z = c[0] if q else 0.; j = 1 if q else 0; s.start[n] = (len(q) and sum(map(len, q))-1)/30
            b = b.copy();
            if q: b[:, 2] += r[-1][-1]-c[0]; c = c+r[-1][-1]-c[0]
            q.append(a[j:]); p.append(b[j:]); r.append(c[j:])
        s.q = continuous(np.concatenate(q)); s.p = np.concatenate(p); s.r = np.concatenate(r); s.K = len(s.q); s.T = (s.K-1)/30
        d = qlog(qm(qi(s.q[:-1]), s.q[1:])); s.d = d; m = np.zeros_like(s.q[..., :3]); la, lb = np.linalg.norm(d[:-1], axis=-1, keepdims=True), np.linalg.norm(d[1:], axis=-1, keepdims=True)
        av = (d[:-1]+d[1:])/2; n = np.linalg.norm(av, axis=-1, keepdims=True); lim = np.minimum(1, 2.2*np.minimum(la, lb)/np.maximum(n, 1e-9)); m[1:-1] = av*lim; m[0] = d[0]*.5; m[-1] = d[-1]*.5; s.m = m
        dp = np.diff(s.p, axis=0); mp = np.zeros_like(s.p); a, b = dp[:-1], dp[1:]; mp[1:-1] = np.where(a*b > 0, np.sign(a)*np.minimum(abs(a+b)/2, 2.5*np.minimum(abs(a), abs(b))), 0); s.mp = mp
    def ev(s, ts):
        u = np.clip(np.asarray(ts, float)*30, 0, s.K-1-1e-9); g = u.astype(int); x = (u-g); X = x[:, None, None]; a, b = s.m[g]/3, s.m[g+1]/3
        q0, q1 = s.q[g], s.q[g+1]; mid = qlog(qm(qi(qm(q0, qexp(a))), qm(q1, qexp(-b)))); q = qm(qm(qm(q0, qexp(a*(1-(1-X)**3))), qexp(mid*(3*X*X-2*X**3))), qexp(b*X**3))
        x = x[:, None]; p = s.p[g]*(2*x**3-3*x*x+1)+s.mp[g]*(x**3-2*x*x+x)+s.p[g+1]*(-2*x**3+3*x*x)+s.mp[g+1]*(x**3-x*x); return q, p
def warp(pairs, ts):
    a = np.array(pairs, float); return PchipInterpolator(a[:, 0], a[:, 1])(np.clip(ts, a[0, 0], a[-1, 0]))

# ---------- pose buffer ----------
LEG = [f'{b}_{t}' for t in 'lr' for b in ('thigh', 'calf', 'foot', 'ball')]
ARM = {t: [f'{b}_{t}' for b in ('clavicle', 'upperarm', 'lowerarm', 'hand')] for t in 'lr'}
FB = {t: [n for n in SK.names if n.startswith(FINGERS) and n.endswith('_'+t)] for t in 'lr'}
SPINE = ['spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head']
BALL0 = {t: REST[f'ball_{t}']-REST[f'foot_{t}'] for t in 'lr'}; ANK = REST['foot_l'][1]; BY = REST['ball_l'][1]
class Pose:
    """one frame: local quats + pelvis position relative to the root"""
    def __init__(s, q, p): s.q = np.array(q, float); s.p = np.array(p, float)
def fkv(q, pel, root):
    """local quats (F,N,4), pelvis WORLD pos (F,3), root world (F,3) -> P (F,N,3), G (F,N,4)"""
    F = len(q); P = np.zeros((F, N, 3)); G = np.zeros((F, N, 4))
    for i, p in enumerate(PAR):
        if p < 0: P[:, i] = root; G[:, i] = q[:, i]; continue
        G[:, i] = qm(G[:, p], q[:, i]); P[:, i] = pel if i == IX['pelvis'] else P[:, p]+qr(G[:, p], SK.t[i])
    return P, G
class Buf:
    """a clip under construction"""
    def __init__(s, name, dur, src=None, pairs=None, z0=0.):
        s.name = name; s.F = int(round(dur*FPS))+1; s.ts = np.arange(s.F)/FPS; s.dur = (s.F-1)/FPS; s.root = np.zeros((s.F, 3)); s.ev = {}; s.feet = {}; s.foot_info = {}; s.rep = {}
        if src is not None:
            s.z0 = z0; s.st = warp(pairs, s.ts); s.q, s.pel = src.ev(s.st); s.pel = s.pel-np.array([0, 0, z0]); s.q[:, 0] = R0['root'].as_quat()
        else: s.q = np.repeat(SK.r[None], s.F, 0); s.pel = np.tile(REST['pelvis'], (s.F, 1))
        s.sockt = np.tile(SK.t[IX['weapon_r']], (s.F, 1))
    @property
    def sock(s): return s.q[:, IX['weapon_r']]
    @sock.setter
    def sock(s, v): s.q[:, IX['weapon_r']] = v
    def set_root(s, ks): s.root[:, 2] = keyed(s.ts, ks)[:, 0]; return s
    def travel(s, ks):
        """extra forward travel of the whole body added to the source (list of (t, metres))"""
        d = keyed(s.ts, ks)[:, 0]; s.pel[:, 2] += d; s.trav = d; return s
    def fk(s): return fkv(s.q, s.pel, s.root)
    def blend(s, pose, w, bones=None, pel=True):
        """toward a fixed Pose (relative to the current root) with weight array"""
        w = np.broadcast_to(np.asarray(w, float), (s.F,)); idx = [IX[b] for b in (bones or SK.names) if b != 'root']
        s.q[:, idx] = qs(s.q[:, idx], np.repeat(pose.q[None, idx], s.F, 0), w)
        if pel and bones is None: s.pel += (pose.p+s.root-s.pel)*w[:, None]; s.solved = np.maximum(getattr(s, 'solved', 0*w), w)
        return s
    def blendb(s, b, w, bones=None, pel=True):
        """toward another Buf of the same length"""
        w = np.broadcast_to(np.asarray(w, float), (s.F,)); idx = [IX[x] for x in (bones or SK.names) if x != 'root']; s.q[:, idx] = qs(s.q[:, idx], b.q[:, idx], w)
        if pel and bones is None: s.pel += (b.pel-s.pel)*w[:, None]
        return s
    def add(s, bone, ks, space='actor'):
        """keyed extra rotation (yaw,pitch,roll) deg on a bone. space 'actor': about actor axes; 'local': about bone axes. pelvis-level edits keep the arms attached (FK)."""
        e = qe(keyed(s.ts, ks)); i = IX[bone]
        if space == 'local': s.q[:, i] = qm(s.q[:, i], e); return s
        _, G = s.fk(); g = qm(e, G[:, i]); s.q[:, i] = qm(qi(G[:, PAR[i]]), g); return s
    def bend(s, ks):
        """distributed extra torso rotation over the three spine bones"""
        v = keyed(s.ts, ks)
        for b, k in (('spine_01', .3), ('spine_02', .35), ('spine_03', .35)): s.add(b, list(zip(s.ts, v*k)))
        return s
    def move(s, ks): s.pel += keyed(s.ts, ks); return s
    def temper(s, yaw=(45, 68), lean=(22, 34), w=1.):
        """the pro swings turn the back on the enemy (chest yaw 150 deg) and fold the torso flat: compress twist and tilt of pelvis..chest softly toward the limits
        (pelvis, chest), in the BODY frame, so posture, timing and the arm on top of it survive. yaw entries may be (right, left) pairs."""
        _, G = s.fk(); bs = ('pelvis', 'spine_01', 'spine_02', 'spine_03'); w = keyed(s.ts, w)[:, 0] if isinstance(w, list) else np.full(s.F, float(w)); nw = {}; prev = None
        lim = lambda v, k: np.array([(np.atleast_1d(v[0])*np.ones(2)), (np.atleast_1d(v[1])*np.ones(2))]).T@[1-k, k]
        def soft(x, L): a = .5*L; m = np.abs(x); return np.sign(x)*np.where(m < a, m, a+(L-a)*np.tanh((m-a)/(L-a)))
        for b, k in zip(bs, (0, .3, .65, 1.)):
            i = IX[b]; D = qm(G[:, i], qi(np.tile(Q0r[i], (s.F, 1)))); y = 2*np.arctan2(D[:, 1], D[:, 3]); y = np.unwrap((y+np.pi) % (2*np.pi)-np.pi) if prev is None else prev+(y-prev+np.pi) % (2*np.pi)-np.pi; prev = y; yd = np.degrees(y); T = lambda v: qexp(np.stack([0*v, v, 0*v], -1)); S = qm(qi(T(y)), D); r = qlog(S); a = np.degrees(np.linalg.norm(r, axis=-1))
            L = lim(yaw, k); y2 = np.radians(soft(yd, np.where(yd < 0, L[0], L[1]))); r2 = r*(soft(a, lim(lean, k)[0])/np.maximum(a, 1e-6))[:, None]; nw[b] = qs(D, qm(T(y2), qexp(r2)), w)
        par = G[:, IX['root']]
        for b in bs: i = IX[b]; g = qm(nw[b], np.tile(Q0r[i], (s.F, 1))); s.q[:, i] = qm(qi(par), g); par = g
        return s
    def arc(s, sg=1.6, w=1.):
        """clean weapon arc: the 30 fps keys of the source leave corners in the tip path. Low-pass the hilt path and blade attitude (root space), then re-solve the arm on it, elbow where it was"""
        P, G = s.fk(); wi = IX['weapon_r']; wq = continuous(G[:, wi][:, None])[:, 0]; wp = P[:, wi]-s.root; f = lambda v: gaussian_filter1d(v, sg, axis=0, mode='nearest'); q2 = f(wq); q2 /= np.linalg.norm(q2, axis=-1, keepdims=True); el = f(unit(P[:, IX['lowerarm_r']]-P[:, IX['upperarm_r']])); ww = keyed(s.ts, w)[:, 0] if isinstance(w, list) else np.full(s.F, float(w)); ids = [IX[x] for x in ARM['r']+['weapon_r']]; q0 = s.q[:, ids].copy(); s.hold_sword(f(wp)+s.root, q2, unit(el), 0*s.ts, np.ones(s.F)); s.q[:, ids] = qs(q0, s.q[:, ids], ww); return s
    def look(s, w, tgt=(0, -.06, 1.), yaw=62, pitch=(-28, 34), sm=3.5):
        """aim the head at a direction (actor space) inside the neck's range relative to the chest; 45 % is taken by the neck. w weight keys"""
        w = keyed(s.ts, w)[:, 0] if isinstance(w, list) else np.full(s.F, float(w)); tg = unit(keyed(s.ts, tgt) if isinstance(tgt, list) else np.tile(np.asarray(tgt, float), (s.F, 1)))
        _, G = s.fk(); c = chestq(G); v = qr(qi(c), tg); ya = np.degrees(np.arctan2(v[:, 0], v[:, 2])); pi = np.degrees(-np.arcsin(np.clip(v[:, 1], -1, 1))); ya = np.where(np.abs(ya) > 125, np.sign(ya)*yaw*.4, ya); ya = gaussian_filter1d(np.clip(ya, -yaw, yaw), sm, mode='nearest'); pi = gaussian_filter1d(np.clip(pi, *pitch), sm, mode='nearest'); z = 0*ya
        up = qr(qm(c, qe(np.stack([ya, pi, z], 1))), np.tile([1., 0, 0], (s.F, 1))); roll = gaussian_filter1d(np.clip(np.degrees(np.arcsin(np.clip(up[:, 1], -1, 1))), -24, 24)*.75, sm, mode='nearest')
        for n, k in (('neck_01', .45), ('Head', 1.)):
            _, G = s.fk(); i = IX[n]; g = qm(qm(c, qe(np.stack([ya*k, pi*k, -roll*k], 1))), np.tile(Q0r[i], (s.F, 1))); s.q[:, i] = qs(s.q[:, i], qm(qi(G[:, PAR[i]]), g), w)
        return s
    def wrist_fix(s, dev=32., flex=58., t='r', ramp=0.):
        """anatomical wrist: what the wrist cannot do is taken by the blade tilting in the fist (weapon orientation in space is untouched)"""
        hi = IX[f'hand_{t}']; hq = s.q[:, hi].copy()
        for ax, lim, sg_ in ((0, dev, 2.5), (2, flex, 2.5), (0, dev, 1.6), (2, flex, 1.6), (0, dev, 1.), (2, flex, 1.), (0, dev, .7), (2, flex, .7)):
            y = qr(hq, np.tile([0, 1., 0], (s.F, 1))); v = np.degrees(np.arcsin(np.clip(y[:, 2], -1, 1))) if ax == 0 else np.degrees(np.arctan2(y[:, 0], y[:, 1])); ex = np.sign(v)*np.maximum(0, np.abs(v)-lim); ex = gaussian_filter1d(ex, sg_, mode='nearest')*(smooth(s.ts, 0, ramp) if ramp else 1.); e = np.zeros((s.F, 3)); e[:, ax] = -np.radians(ex) if ax == 0 else np.radians(ex)
            d = qexp(e); n2 = qm(hq, d)
            if t == 'r': s.sock = qm(qi(d), s.sock)
            hq = n2
        s.q[:, hi] = hq; return s
    def reroot(s, src, ks):
        """replace the source's own root travel by a keyed one (body offset from the root is kept)"""
        rz = np.interp(np.clip(s.st*30, 0, src.K-1), np.arange(src.K), src.r); s.root[:, 2] = keyed(s.ts, ks)[:, 0]; s.pel[:, 2] += s.root[:, 2]-(rz-s.z0); return s
    def edge_fix(s, t0, t1, lim=30, ramp=.08):
        """roll the hilt inside the fist (<= lim deg) so that the cutting edge leads the tip velocity between t0 and t1"""
        P, G = s.fk(); wq = G[:, IX['weapon_r']]; tp = P[:, IX['weapon_r']]+qr(wq, np.tile([0, TIP, 0], (s.F, 1))); v = np.gradient(tp, 1/FPS, axis=0); L = qr(qi(wq), v); a = np.arctan2(-L[:, 2], L[:, 0]); sp = np.hypot(L[:, 0], L[:, 2]); a = np.where(np.abs(a) > np.pi/2, 0, a); w = sp**2*((s.ts >= t0)&(s.ts <= t1))+1e-6
        a = gaussian_filter1d(a*w, 2.0)/gaussian_filter1d(w, 2.0); a = np.clip(a, -np.radians(lim), np.radians(lim))*smooth(s.ts, t0-ramp, t0)*(1-smooth(s.ts, t1, t1+ramp*2)); s.sock = qm(s.sock, qexp(np.stack([a*0, a, a*0], -1))); return s
    # --- feet
    def plan(s, foot, plants, lift=.07, src=None, rot=None, air=None):
        """plants [(t_down, t_up, x, z)] in clip space for the BALL of the foot. Foot attitude comes from the buffer (so call after blends).
        rot: optional keyed (yaw,heel_pitch) override [(t, (yaw, pitch)), ...]; lift: height or list per swing"""
        s.feet[foot] = dict(pl=plants, lift=lift, rot=rot, air=air or {}); return s
    def legs(s):
        P, G = s.fk(); s.foot_down = {}; fr_ = getattr(s, 'free', None); q_fk = s.q[:, [IX[x] for x in LEG]].copy(); pel_fk = s.pel.copy()
        l1 = np.linalg.norm(REST['calf_l']-REST['thigh_l']); l2 = np.linalg.norm(REST['foot_l']-REST['calf_l']); tg = {}
        for t in 'lr':
            fi, bi = IX[f'foot_{t}'], IX[f'ball_{t}']; fr = G[:, fi].copy(); b0 = R0[f'ball_{t}'].as_quat(); pl = s.feet[t]['pl']; D = np.zeros(s.F); B = np.zeros((s.F, 3)); lf = s.feet[t]['lift']
            dl = qm(fr, qi(R0[f'foot_{t}'].as_quat()))
            if s.feet[t]['rot']:
                v = keyed(s.ts, s.feet[t]['rot']); dl = qe(np.stack([v[:, 0], v[:, 1], v[:, 0]*0], 1))
            fwd = qr(dl, np.tile([0, 0, 1.], (s.F, 1))); yaw = np.arctan2(fwd[:, 0], fwd[:, 2]); pit = -np.arcsin(np.clip(fwd[:, 1], -1, 1))
            for k, (a, b, x, z) in enumerate(pl):
                on = (s.ts >= a-1e-6)&(s.ts <= b+1e-6); B[on] = (x, 0, z); D[on] = 1
                if k+1 < len(pl):
                    a2, _, x2, z2 = pl[k+1]; sw = (s.ts > b+1e-6)&(s.ts < a2-1e-6); u = (s.ts[sw]-b)/(a2-b); e = u**3*(10-15*u+6*u*u); h = lf[k] if isinstance(lf, (list, tuple)) else lf
                    pz = lambda q: np.where(q < 0, s.pel[0, 2]+(s.pel[1, 2]-s.pel[0, 2])*FPS*q, np.interp(q, s.ts, s.pel[:, 2])); ra, rb = z-pz(np.float64(b)), z2-pz(np.float64(min(a2, s.dur))); rel = pz(s.ts[sw])+ra+(rb-ra)*e; m = np.clip(3.2*u*(1-u), 0, .8); u3 = u*u*(3-2*u)
                    B[sw, 0] = x+(x2-x)*e; B[sw, 2] = (z+(z2-z)*(e*.6+u3*.4))*(1-m)+rel*m; B[sw, 1] = h*np.sin(np.pi*np.clip(u, 0, 1)**.85)**1.3
                    if k in s.feet[t]['air']: B[sw] = keyed(s.ts[sw], [(b, (x, 0, z))]+list(s.feet[t]['air'][k])+[(a2, (x2, 0, z2))])
            D = D if fr_ is None else D*(fr_ < .04); dn = gaussian_filter1d(D, 1.6, mode='nearest')
            # planted: no roll; heel may rise (pivot on the ball) but the toe stays flat; toes-up only when the heel leads
            flat = qe(np.stack([np.degrees(yaw), np.degrees(pit), yaw*0], 1)); dl = qs(dl, flat, dn); hp = qr(dl, np.tile([0, -REST[f'foot_{t}'][1], -.055], (s.F, 1))-0*BALL0[t]) ; ank = B+np.array([0, BY, 0])-qr(dl, np.tile(BALL0[t], (s.F, 1)))
            low = ank[:, 1]+hp[:, 1]; ank[:, 1] += np.maximum(0, -low); yq = qe(np.stack([np.degrees(yaw), yaw*0, yaw*0], 1)); toe = qs(dl, yq, dn*(pit > 0)); G[:, bi] = qm(toe, np.tile(b0, (s.F, 1))); G[:, fi] = qm(dl, np.tile(R0[f'foot_{t}'].as_quat(), (s.F, 1))); tg[t] = ank; s.foot_down[t] = D
        drop = np.zeros(s.F)
        for t in 'lr':
            v = tg[t]-P[:, IX[f'thigh_{t}']]; hz = np.hypot(v[:, 0], v[:, 2]); mx = (l1+l2)*.994; dn = gaussian_filter1d(s.foot_down[t].astype(float), 2, mode='nearest'); drop = np.maximum(drop, (-v[:, 1]-np.sqrt(np.maximum(mx*mx-hz*hz, .01)))*np.clip(dn*1.3, 0, 1))
        s.rep['pelvis_drop_cm'] = round(float(drop.max()*100), 1); dd = gaussian_filter1d(maximum_filter1d(np.maximum(drop, 0), 7, mode='nearest'), 3, mode='nearest'); s.pel[:, 1] -= dd; P[:, :, 1] -= dd[:, None]; P[:, 0, 1] += dd
        for t in 'lr':
            hi, ki, fi, bi = (IX[f'{b}_{t}'] for b in ('thigh', 'calf', 'foot', 'ball')); th, kn, an = P[:, hi], P[:, ki], tg[t]; ax = unit(P[:, fi]-th); kd = (kn-th)-ax*((kn-th)*ax).sum(-1, keepdims=True); fw = qr(G[:, fi], np.tile(qr(qi(R0[f'foot_{t}'].as_quat()), [0, 0, 1.]), (s.F, 1))); fw[:, 1] = 0
            pole = unit(unit(kd)*np.clip(np.linalg.norm(kd, axis=-1, keepdims=True)/.12, 0, 1)*.6+unit(fw)*.4+np.array([.05 if t == 'l' else -.05, .02, .12])); sw_ = getattr(s, 'solved', np.zeros(s.F))[:, None]*np.clip(np.linalg.norm(kd, axis=-1, keepdims=True)/.02, 0, 1); pole = pole*(1-sw_)+unit(kd)*sw_; pole = np.stack([gaussian_filter1d(pole[:, k], 1.5, mode='nearest') for k in range(3)], 1)
            d = an-th; L = np.clip(np.linalg.norm(d, axis=-1, keepdims=True), .12, (l1+l2)*.9985); u = unit(d); h = unit(pole-u*(pole*u).sum(-1, keepdims=True)); ca = np.clip((l1*l1+L*L-l2*l2)/(2*l1*L), -1, 1); k = th+u*l1*ca+h*l1*np.sqrt(1-ca*ca); a = th+u*L; du, df = unit(k-th), unit(a-k); x = unit(np.cross(h, u))
            x = unit(-np.cross(u, h)); x = np.where(((np.cross(du, df)*x).sum(-1, keepdims=True)) < 0, -x, x) if False else x
            Gt = R.from_matrix(np.stack([x, du, np.cross(x, du)], -1)).as_quat(); Gc = R.from_matrix(np.stack([x, df, np.cross(x, df)], -1)).as_quat(); pg = G[:, IX['pelvis']]
            s.q[:, hi] = qm(qi(pg), Gt); s.q[:, ki] = qm(qi(Gt), Gc); s.q[:, fi] = qm(qi(Gc), G[:, fi]); s.q[:, bi] = qm(qi(G[:, fi]), G[:, bi])
        if fr_ is not None: li = [IX[x] for x in LEG]; s.q[:, li] = qs(s.q[:, li], q_fk, fr_); s.pel += (pel_fk-s.pel)*fr_[:, None]
        return s
    # --- arms
    def arm(s, t, ks, w=1., space='chest'):
        """keyed arm poses: ks = [(t, dict(u=upper arm dir, f=forearm dir, n=back-of-forearm dir, [clav=(yaw,lift)], [hand=(flex,dev)]) or 'base'), ...]; dirs in chest or actor space, +X = own left.
        w: weight (array/scalar/keys) of this layer over the buffer."""
        qk = [(k[0], arm_local(s, t, k[1], space, k[0])) for k in ks]; w = keyed(s.ts, w)[:, 0] if isinstance(w, list) else np.broadcast_to(np.asarray(w, float), (s.F,))
        for j, b in enumerate(ARM[t]):
            tr = Track(True)
            for (tt, q) in qk: tr.add(tt, R.from_quat(q[j]))
            v = tr.eval(s.ts).as_quat(); s.q[:, IX[b]] = qs(s.q[:, IX[b]], v, w)
        return s
    def sword(s, ks, w=1., space='root'):
        """keyed weapon path [(t, dict(pos,dir,edge,[pole],[tilt]))]: pos/dir in root-relative actor space. The arm follows: hand from the grip, elbow toward `pole` (direction from the shoulder).
        tilt = how far (deg) the blade leans out of the fist toward the fingers (handshake grip for extended cuts and thrusts)."""
        sp, sq, pl, tl = Track(), Track(True), Track(), Track()
        for k in ks: st = len(k) > 2 and bool(k[2]); d = k[1]; sp.add(k[0], d['pos'], st); sq.add(k[0], frame(d['dir'], d['edge']), st); pl.add(k[0], unit(d.get('pole', (-.55, -.8, -.25))), st); tl.add(k[0], np.array([d.get('tilt', 0.)]), st)
        w = keyed(s.ts, w)[:, 0] if isinstance(w, list) else np.broadcast_to(np.asarray(w, float), (s.F,)); pos = sp.eval(s.ts)+(s.root if space == 'root' else 0); rot = sq.eval(s.ts).as_quat(); s.hold_sword(pos, rot, pl.eval(s.ts), tl.eval(s.ts)[:, 0], w); return s
    def cap(s, t, **kw):
        """the weapon as the pro clip holds it at time t, as a sword() key (for seamless hand-overs)"""
        P, G = s.fk(); f = int(round(t*FPS)); wq = qm(G[f, IX['hand_r']], s.sock[f]); return {'pos': P[f, IX['weapon_r']]-s.root[f], 'dir': qr(wq, np.array([0, 1., 0])), 'edge': qr(wq, np.array([1., 0, 0])), 'pole': unit(P[f, IX['lowerarm_r']]-P[f, IX['upperarm_r']]), **kw}
    def hold_sword(s, pos, rot, pole, tilt, w):
        """solve the right arm for a weapon transform; w blends the weapon path with the buffer's own FK weapon path (in weapon space, so arcs stay clean)"""
        P, G = s.fk(); wi, hi = IX['weapon_r'], IX['hand_r']; hq0 = G[:, hi]; W0q = qm(hq0, s.sock); W0p = P[:, hi]+qr(hq0, s.sockt); W0q = np.where((W0q*rot).sum(-1, keepdims=True) < 0, -W0q, W0q)
        rot = qs(W0q, rot, w); pos = W0p+(pos-W0p)*w[:, None];     # tilt = rotation about weapon Z (flat): tip leans toward +X = fingers
        ei = IX['lowerarm_r']; el0 = unit(P[:, ei]-P[:, IX['upperarm_r']]); pole = unit(el0+(pole-el0)*w[:, None]); sock0 = SK.r[wi]
        tq = qexp(np.stack([0*tilt, 0*tilt, np.radians(tilt)], -1)); inh = qs(s.sock, qm(np.tile(sock0, (s.F, 1)), tq), w); hq = qm(rot, qi(inh)); hp = pos-qr(hq, np.tile(SK.t[wi], (s.F, 1)))
        s.solve_arm('r', hp, hq, pole); s.sock = qm(qi(hq), rot); return s
    def solve_arm(s, t, hp, hq, pole, twist=.55):
        """two-bone arm to a hand transform (clip space); forearm takes `twist` of the pronation, wrist the rest"""
        P, G = s.fk(); ui, li, hi = (IX[f'{b}_{t}'] for b in ('upperarm', 'lowerarm', 'hand')); l1 = np.linalg.norm(SK.t[li]); l2 = np.linalg.norm(SK.t[hi]); ci = PAR[ui]
        # shoulder girdle follows a far or high reach before the elbow locks
        d = hp-P[:, ui]; L = np.linalg.norm(d, axis=-1); over = np.clip((L-(l1+l2)*.93)/.10, 0, 1.6); sg = 1 if t == 'l' else -1; ax = unit(np.cross(P[:, ui]-P[:, ci], d)); g = qm(qexp(ax*np.radians(16*gaussian_filter1d(over, 3, mode='nearest'))[:, None]), G[:, ci]); s.q[:, ci] = qm(qi(G[:, PAR[ci]]), g); P, G = s.fk()
        sh = P[:, ui]; d = hp-sh; D = np.linalg.norm(d, axis=-1, keepdims=True); L = np.clip(D, abs(l1-l2)+.02, (l1+l2)*.992); u = unit(d); h = unit(pole-u*(pole*u).sum(-1, keepdims=True)); ca = np.clip((l1*l1+L*L-l2*l2)/(2*l1*L), -1, 1); e = sh+u*l1*ca+h*l1*np.sqrt(1-ca*ca); w_ = sh+u*L
        du, df = unit(e-sh), unit(w_-e); X = unit(np.cross(u, -h)); M = R.from_matrix(np.stack([X, df, np.cross(X, df)], -1)).as_quat(); rel = qm(qi(M), hq); tw = 2*np.arctan2(rel[:, 1], rel[:, 3]); tw = np.unwrap((tw+np.pi) % (2*np.pi)-np.pi); tw -= 2*np.pi*np.round(np.median(tw)/(2*np.pi)); z = 0*tw
        U = qm(R.from_matrix(np.stack([X, du, np.cross(X, du)], -1)).as_quat(), qexp(np.stack([z, tw*.1, z], -1))); Lw = qm(M, qexp(np.stack([z, tw*twist, z], -1)))
        s.q[:, ui] = qm(qi(G[:, ci]), U); s.q[:, li] = qm(qi(U), Lw); s.q[:, hi] = qm(qi(Lw), hq); s.rep[f'over_{t}_cm'] = round(float((D-L).max()*100), 1); return s
    def floor(s, t0):
        """lying bodies: lift the pelvis so that no body bone sinks below its own thickness after t0"""
        P, _ = s.fk(); pts = {'pelvis': .11, 'spine_02': .12, 'spine_03': .13, 'Head': .06, 'calf_l': .06, 'calf_r': .06, 'foot_l': .05, 'foot_r': .05, 'lowerarm_l': .045, 'lowerarm_r': .045, 'hand_l': .03, 'hand_r': .03}; need = np.max([r-P[:, IX[k], 1] for k, r in pts.items() if not k.startswith(('hand', 'lowerarm'))], 0); s.pel[:, 1] += gaussian_filter1d(np.maximum(0, need)*(s.ts >= t0), 2.0, mode='nearest'); return s
    def tip_floor(s, t0, clear=.02, L=.90):
        """a loosely held blade that would cut into the ground pivots in the slack fist and comes to rest on it"""
        P, G = s.fk(); wi = IX['weapon_r']; wq = G[:, wi]; d = qr(wq, np.tile([0, 1., 0], (s.F, 1))); lo = np.clip((clear-P[:, wi, 1])/L, -.98, .98); a0 = np.arcsin(np.clip(d[:, 1], -1, 1)); a = gaussian_filter1d(np.maximum(0, np.arcsin(lo)-a0)*(s.ts >= t0), 1.6, mode='nearest'); a = np.maximum(a, np.maximum(0, np.arcsin(lo)-a0)*(s.ts >= t0)); h = d.copy(); h[:, 1] = 0; ax = np.cross(unit(h), np.array([0, 1., 0])); g = qm(qexp(ax*a[:, None]), wq); s.sock = qm(qi(G[:, IX['hand_r']]), g); return s
    def shield_clear(s, margin=.015, lim=48., sg=3.2):
        """the real kite shield must not pass through thigh, shin or chest: per frame the smallest outward opening of the shield arm that clears them, then smoothed over time (call last, after legs)"""
        path = asset('weapons/kshield.glb')
        if not path: return s
        from view3d import load_static
        V = np.concatenate([np.concatenate([a, a[np.asarray(i).reshape(-1, 3)].mean(1)]) for a, _, _, i, *_ in load_static(path)]); V = V[::max(1, len(V)//1600)]; q, m = shield_mount(); V = qr(np.tile(q, (len(V), 1)), V)+m
        P, G = s.fk(); li, ui = IX['lowerarm_l'], IX['upperarm_l']; th = np.arange(0, lim+.1, 3.); need = np.zeros(s.F)
        seg = [('thigh_l', 'calf_l', .085), ('calf_l', 'foot_l', .06), ('thigh_r', 'calf_r', .085), ('pelvis', 'spine_03', .13), ('spine_03', 'Head', .10)]
        for f in range(s.F):
            X = qr(np.tile(G[f, li], (len(V), 1)), V)+P[f, li]-P[f, ui]
            for a in th:
                Y = qr(np.tile(qe((0, 0, a))[0], (len(X), 1)), X)+P[f, ui]; ok = True
                for x, y, r in seg:
                    A, B = P[f, IX[x]], P[f, IX[y]]-P[f, IX[x]]; u = np.clip((Y-A)@B/(B@B), 0, 1)
                    if np.linalg.norm(Y-A-u[:, None]*B, axis=1).min() < r+margin: ok = False; break
                if ok: need[f] = a; break
            else: need[f] = need[f-1] if f else 0.
        s.rep['shield_open_deg'] = round(float(need.max()), 1)
        if need.max() > 0:
            w = gaussian_filter1d(maximum_filter1d(need, 7, mode='nearest'), sg, mode='nearest'); g = qm(qe(np.stack([w*0, w*0, w], 1)), G[:, ui]); s.q[:, ui] = qm(qi(G[:, IX['clavicle_l']]), g)
        return s
    def grip(s):
        for n, q in finger_pose('grip', 'r').items(): s.q[:, IX[n]] = q
        for n, q in finger_pose('fist', 'l').items(): s.q[:, IX[n]] = q
        return s
    def retime(s, pairs):
        """final spacing pass on the solved clip: pairs [(new t, old t)], monotone; pose, feet, root and events stretch together (no sliding)"""
        from scipy.interpolate import PchipInterpolator, CubicSpline
        n, o = np.array(pairs, float).T; f = PchipInterpolator(n, o); F = int(round(n[-1]*FPS))+1; t2 = np.arange(F)/FPS; told = np.clip(f(np.minimum(t2, n[-1])), 0, s.ts[-1]); q = continuous(s.q.copy()); g = lambda v: CubicSpline(s.ts, v, axis=0)(told)
        q = g(q); q /= np.linalg.norm(q, axis=-1, keepdims=True); pel, root = g(s.pel), g(s.root); fd = {k: np.interp(told, s.ts, v) > .999 for k, v in getattr(s, 'foot_down', {}).items()}; tt = np.linspace(0, n[-1], 2000); s.tmap = lambda t: float(np.interp(t, f(tt), tt)) if t <= o[-1] else t-o[-1]+n[-1]
        s.q, s.pel, s.root, s.ts, s.F, s.dur, s.foot_down = q, pel, root, t2, F, n[-1], {k: v.astype(float) for k, v in fd.items()}; return s
    def out(s, loop=False, **ev):
        if hasattr(s, 'tmap'):
            m = lambda v: round(s.tmap(v), 3); ev = {k: ([[m(x[0]), m(x[1])]+list(x[2:]) for x in v] if k in ('hit', 'track') else [{**x, 't': m(x['t'])} for x in v] if k == 'fx' else [m(x) for x in v] if isinstance(v, (list, tuple)) else m(v) if k == 'cancel' else v) for k, v in ev.items()}
        q = s.q.copy(); pos = {'root': s.root.copy(), 'pelvis': qr(qi(R0['root'].as_quat()), s.pel-s.root)}; q = continuous(q)
        c = Clip(s.name, SK, q, pos, FPS, loop, ev); c.buf = s; c.report = {**s.rep, **check(c)}; return c

def chestq(G): return qm(G[:, IX['spine_03']], qi(Q0r[IX['spine_03']]))
def arm_local(s, t, d, space, at):
    """-> local quats for clavicle, upperarm, lowerarm, hand"""
    f = int(np.clip(round(at*FPS), 0, s.F-1)); idx = [IX[b] for b in ARM[t]]
    if isinstance(d, str): return s.q[f, idx].copy()
    if isinstance(d, Pose): return d.q[idx].copy()
    space = d.get('sp', space)
    sg = 1. if t == 'l' else -1.; c = chestq(s.fk()[1])[f] if space == 'actor' else np.array([0, 0, 0, 1.]); tc = lambda v: qr(qi(c), unit(v)); u, fo, n = tc(d['u']), tc(d['f']), tc(d['n']); cy, cl = d.get('clav', (0, 0))
    gc = qm(qe((-cy*sg, 0, cl*sg))[0], Q0r[IX[f'clavicle_{t}']]); hg = np.cross(u, fo); hg = unit(hg) if np.linalg.norm(hg) > .05 else unit(np.cross(u, np.array([0, 0, 1.]))); gu = qf(u, hg); gl = qf(fo, -n if t == 'l' else n); fl, dv = d.get('hand', (0, 0)); gh = qm(gl, qexp(np.radians([dv, 0, fl])))
    p = Q0r[IX['spine_03']]; return np.stack([qm(qi(p), gc), qm(qi(gc), gu), qm(qi(gu), gl), qm(qi(gl), gh)])

# ---------- checks ----------
def seg_seg(p1, q1, p2, q2):
    d1, d2, r = q1-p1, q2-p2, p1-p2; a, e = (d1*d1).sum(-1), (d2*d2).sum(-1); f = (d2*r).sum(-1); c = (d1*r).sum(-1); b = (d1*d2).sum(-1); den = a*e-b*b; s = np.where(den > 1e-9, np.clip((b*f-c*e)/np.maximum(den, 1e-9), 0, 1), 0); t = np.clip((b*s+f)/np.maximum(e, 1e-9), 0, 1); s = np.clip((b*t-c)/np.maximum(a, 1e-9), 0, 1)
    return np.linalg.norm((p1+d1*s[..., None])-(p2+d2*t[..., None]), axis=-1)
CAPS = [('pelvis', 'spine_02', .13), ('spine_02', 'neck_01', .15), ('neck_01', 'Head', .08), ('thigh_l', 'calf_l', .08), ('calf_l', 'foot_l', .055), ('thigh_r', 'calf_r', .08), ('calf_r', 'foot_r', .055), ('upperarm_l', 'lowerarm_l', .055), ('lowerarm_l', 'hand_l', .045)]
def arrays(c):
    buf_root = c.pos['root']; pel = buf_root+qr(R0['root'].as_quat(), c.pos['pelvis']); return fkv(c.rot, pel, buf_root)
def blade(c, P=None, G=None):
    if P is None: P, G = arrays(c)
    i = IX['weapon_r']; return P[:, i], G[:, i]
def tipv(c, y=TIP):
    p, q = blade(c); tp = p+qr(q, np.tile([0, y, 0], (len(p), 1))); return tp, np.linalg.norm(np.gradient(tp, 1/c.fps, axis=0), axis=1)
def check(c):
    P, G = arrays(c); r = {}; F = c.frames; dt = 1/c.fps
    for t in 'lr':
        rel = R.from_quat(qm(qi(G[:, IX[f'lowerarm_{t}']]), G[:, IX[f'hand_{t}']])).as_matrix(); ax = rel[:, :, 1]; dev = np.degrees(np.arcsin(np.clip(ax[:, 2], -1, 1))); fl = np.degrees(np.arctan2(ax[:, 0], ax[:, 1])); q = c.rot[:, IX[f'hand_{t}']]; tw = np.degrees(2*np.arctan2(q[:, 1], q[:, 3])); tw = (tw+180) % 360-180
        ql = c.rot[:, IX[f'lowerarm_{t}']]; el = np.degrees(np.arccos(np.clip(qr(ql, np.tile([0, 1., 0], (F, 1)))[:, 1], -1, 1))); tl = np.degrees(2*np.arctan2(ql[:, 1], ql[:, 3])); tl = (tl+180) % 360-180
        r[f'wrist_{t}'] = f'flex {abs(fl).max():.0f}@{abs(fl).argmax()*dt:.2f} dev {abs(dev).max():.0f}@{abs(dev).argmax()*dt:.2f} tw {abs(tw).max():.0f} fore_tw {abs(tl).max():.0f}@{abs(tl).argmax()*dt:.2f} elbow {el.min():.0f}-{el.max():.0f}'
    sl = {}
    for t in 'lr':
        b = P[:, IX[f'ball_{t}']]; D = c.buf.foot_down.get(t) if hasattr(c, 'buf') and hasattr(c.buf, 'foot_down') else None; on = (D[1:] > 0)&(D[:-1] > 0) if D is not None else (b[1:, 1] < .035)&(b[:-1, 1] < .035); sl[t] = float((np.linalg.norm(np.diff(b[:, [0, 2]], axis=0), axis=1)*on).sum()*100)
    r['slide_cm'] = round(max(sl.values()), 1); r['min_foot_y'] = round(float(min(P[:, IX['ball_l'], 1].min(), P[:, IX['ball_r'], 1].min())*100), 1)
    tp, v = tipv(c); k = int(v.argmax()); wp, wq = blade(c, P, G); hot = v >= .5*v[k]; i0 = k-int(np.argmin(hot[:k+1][::-1])) if not hot[:k+1].all() else -1; i1 = k+int(np.argmin(hot[k:])) if not hot[k:].all() else F; hot = (np.arange(F) > i0)&(np.arange(F) < i1); vel = np.gradient(tp, dt, axis=0); y = qr(wq, np.tile([0, 1., 0], (F, 1))); e = qr(wq, np.tile([1., 0, 0], (F, 1))); vp = unit(vel-y*(vel*y).sum(-1, keepdims=True)); lead = np.degrees(np.arccos(np.clip(np.abs((e*vp).sum(-1)), -1, 1)))
    r['tip'] = f'{v[k]:.1f}m/s@{k*dt:.2f} edge@pk {lead[k]:.0f} edge_max_hot {lead[hot].max():.0f} hot {np.flatnonzero(hot)[0]*dt:.2f}-{np.flatnonzero(hot)[-1]*dt:.2f}'
    A = wp+qr(wq, np.tile([0, .13, 0], (F, 1))); hits = []
    for a, b, rad in CAPS:
        d = seg_seg(A, tp, P[:, IX[a]], P[:, IX[b]])-rad; j = int(d.argmin())
        if d[j] < 0: hits.append(f'{b}:{d[j]*100:.0f}cm@{j*dt:.2f}')
    if tp[:, 1].min() < -.01: hits.append(f'floor:{tp[:, 1].min()*100:.0f}cm@{tp[:, 1].argmin()*dt:.2f}')
    r['blade_hits'] = hits; r['root'] = np.round(P[-1, 0]-P[0, 0], 2)[[0, 2]].tolist()
    av = np.linalg.norm(qlog(qm(qi(c.rot[:-1]), c.rot[1:])), axis=-1)/dt; aa = np.abs(np.diff(av, axis=0)).max(0); body = [IX[b] for b in ['pelvis']+SPINE+LEG+ARM['l']+ARM['r']]; j = body[int(aa[body].argmax())]; r['jolt'] = f'{SK.names[j]} {aa[j]:.0f}rad/s/f@{np.abs(np.diff(av[:, j])).argmax()*dt:.2f}'; return r
def pose_err(c, f, pose):
    """how far frame f of a clip is from a Pose: (max bone global angle deg, max bone position cm)"""
    P, G = arrays(c); p2, g2 = fkv(pose.q[None], pose.p[None], np.zeros((1, 3))); idx = [i for i, n in enumerate(SK.names) if n not in ('weapon_l', 'shield_l') and not n.startswith(FINGERS)]
    a = np.degrees(np.linalg.norm(qlog(qm(qi(G[f, idx]), g2[0, idx])), axis=-1)); d = np.linalg.norm(P[f, idx]-P[f, 0]-p2[0, idx], axis=-1)*100; return f'{a.max():.1f}deg({SK.names[idx[a.argmax()]]}) {d.max():.1f}cm({SK.names[idx[d.argmax()]]})'
def pose_at(c, t):
    f = int(round(t*c.fps)); q = c.rot[f].copy(); return Pose(q, qr(R0['root'].as_quat(), c.pos['pelvis'][f]))

# ---------- sheets ----------
def shield_proxy():
    p = OUT+'/shield.glb'
    if not os.path.exists(p):
        from view3d import _vn
        yz = np.array([(.0, .27), (.15, .33), (.30, .27), (.37, .10), (.33, -.14), (.15, -.50), (-.03, -.14), (-.07, .10)]); n = len(yz); dome = lambda y, z: -.075-.05*np.clip(1-((y-.15)/.24)**2, 0, 1)*np.clip(1-((z+.05)/.5)**2, 0, 1); P = [[dome(y, z), y, z] for y, z in yz]+[[-.135, .15, -.02]]; I = [x for i in range(n) for x in (i, (i+1) % n, n)]
        w = Writer(); P = np.array(P)[np.array(I)]; I = np.arange(len(P)); at = dict(POSITION=w.acc(P.astype('f4'), 'VEC3', None, True), NORMAL=w.acc(_vn(P, I).astype('f4'), 'VEC3')); w.j.update(meshes=[dict(primitives=[dict(attributes=at, indices=w.acc(I.astype('u4'), 'SCALAR'), material=0)])], materials=[dict(pbrMetallicRoughness=dict(baseColorFactor=[.35, .42, .6, 1]))], nodes=[dict(mesh=0, name='shield')], scenes=[dict(nodes=[0])], scene=0); w.save(p)
    return p
def shield_mount(hand=(-.19, 0, -.055)):
    """kshield.glb (or bshield.glb, hand=(-.19, 0, -.018)) on the shield_l socket (= lowerarm_l frame): forearm along the strap (-X of the shield), face away from the forearm's back, fist on the grip.
    -> (quat, position); the game needs exactly this as `shield_arm` {q, p}"""
    l2 = np.linalg.norm(SK.t[IX['hand_l']]); fist = np.array([.028, l2+.085, 0]); q = R.from_matrix(np.array([[0, 0, -1.], [-1, 0, 0], [0, 1, 0]])).as_quat(); return q, fist-R.from_quat(q).apply(hand)
_BODY = {}
def body(ch):
    from view3d import load_body
    if ch not in _BODY: _BODY[ch] = load_body(ch or UAL2)
    return _BODY[ch]
def asset(*names):
    for n in names:
        p = os.path.join(GAME, n)
        if os.path.exists(p): return p
class Actor:
    """something to draw: clip + where it stands. weapon/shield: glb path, None = nothing"""
    def __init__(s, clip, x=0., z=0., yaw=0., char=None, weapon='ls', shield='ls', t0=0.):
        s.c, s.x, s.z, s.yaw, s.char, s.t0 = clip, x, z, yaw, char, t0; s.weapon = asset('weapons/longsword.glb') if weapon == 'ls' else weapon; s.shield = (asset('weapons/kshield.glb') or shield_proxy()) if shield == 'ls' else shield; s.arr = arrays(clip)
    def world(s, f): Y = R.from_euler('y', s.yaw, degrees=True); return lambda p: Y.apply(p)+[s.x, 0, s.z], lambda q: (Y*R.from_quat(q)).as_quat()
    def prims(s, f, static):
        from view3d import skin_mats, skin
        c = s.c; f = int(np.clip(f, 0, c.frames-1)); bd, bs = body(s.char); r, t = c.pose(f); rot = np.array([r[IX[nm]] if nm in IX else bs.r[i] for i, nm in enumerate(bs.names)]); tt = bs.t.copy(); ms = bs.fk()[0][bs.ix['pelvis'], 1]/.917
        for b in ('pelvis', 'root'): tt[bs.ix[b]] = t[IX[b]]*(ms if b == 'pelvis' and s.char else 1)
        P, Q = bs.fk(rot, tt); W, _ = s.world(f); M = skin_mats(bs, rot, tt)[0]; Y = R.from_euler('y', s.yaw, degrees=True); o = []
        for p in bd: a, n = skin(p, M); o.append((W(a), Y.apply(n), p['UV'], p['I'], p['color'], p['tex']))
        h = bs.ix['hand_r']; hq = R.from_quat(Q[h]); wq = hq*R.from_quat(r[IX['weapon_r']]); wx = P[h]+hq.apply(t[IX['weapon_r']]); l = bs.ix['lowerarm_l']; lq = R.from_quat(Q[l])
        mq, mp = shield_mount() if s.shield and s.shield.endswith('kshield.glb') else shield_mount((-.19, 0, -.018)) if s.shield and s.shield.endswith('bshield.glb') else (np.array([0, 0, 0, 1.]), np.zeros(3))
        for path, q, x in ((s.weapon, wq, wx), (s.shield, lq*R.from_quat(mq), P[l]+lq.apply(mp))):
            if path:
                if path not in static: from view3d import load_static; static[path] = load_static(path)
                o += [(W(q.apply(a)+x), Y.apply(q.apply(b)), u, i, col, tx) for a, b, u, i, col, tx in static[path]]
        return o, W(P[bs.ix['pelvis']]), W(wx+wq.apply([0, TIP, 0]))
_ST = {}
def show(rows, out, views=('q', 'side', 'front', 'qb'), n=12, size=230, times=None, half=1.25, center=None, trail=.35, follow=True, label=None):
    """rows: list of [Actor,...] (one contact row group per entry; actors share time)."""
    from view3d import draw
    from PIL import Image, ImageDraw
    rows = [r if isinstance(r, list) else [r if isinstance(r, Actor) else Actor(r)] for r in rows]; nn = len(times) if times is not None else n; W = Image.new('RGB', (size*nn, (size+14)*len(rows)*len(views))); dr = ImageDraw.Draw(W); y0 = 0
    for acts in rows:
        T = max(a.c.length for a in acts); tt = times if times is not None else np.linspace(0, T, nn); tl = []
        for t in tt:
            pr, cs, tr = [], [], []
            for a in acts:
                p, pc, tip = a.prims(round((t-a.t0)*60), _ST); pr += p; cs.append(pc)
                if a.weapon and trail: tr.append([a.world(0)[0](x) for x in tipv(a.c)[0][max(0, int((t-a.t0-trail)*60)):int(round((t-a.t0)*60))+1]])
            ce = np.mean(cs, 0) if follow else np.array([0, 0, .5]); ce = np.array([ce[0], .98 if half > .9 else ce[1]+.2, ce[2]]) if center is None else (np.array(center(t)) if callable(center) else ce*[1, 0, 1]+np.array(center)); tl.append((t, pr, ce, tr))
        for v in views:
            dr.text((4, y0+1), f'{"+".join(a.c.name for a in acts)} [{v}] {T:.2f}s', fill=(255, 220, 90))
            for k, (t, pr, ce, tr) in enumerate(tl):
                im, (r_, u_) = draw(pr, v, ce, half, size); q = ImageDraw.Draw(im)
                for path in tr:
                    if len(path) > 1: q.line([(size/2+float((p-ce)@r_)*size/2/half, size/2-float((p-ce)@u_)*size/2/half) for p in path], fill=(255, 150, 60), width=2)
                q.text((3, 3), f'{t:.2f}', fill=(255, 255, 255)); W.paste(im, (k*size, y0+14))
            y0 += size+14
    W.save(out, quality=88); return out
def chain(parts, name='chain'):
    """simulate the game's playback: parts = [(clip, t_start, t_end, blend_in_seconds)], pose offsets decay like inertialization"""
    q, p, r = [], [], []; oq = op = None; z = np.zeros(3)
    for c, a, b, bl in parts:
        fa, fb = int(round(a*60)), int(round(b*60)); nq, np_, nr = c.rot[fa:fb+1].copy(), c.pos['pelvis'][fa:fb+1].copy(), c.pos['root'][fa:fb+1]-c.pos['root'][fa]+z
        if q:
            t = np.arange(len(nq))/60; w = 1-smoother(t, 0, bl); dq = qlog(qm(qi(nq[0]), q[-1][-1])); dp = p[-1][-1]-np_[0]; nq = qm(nq, qexp(dq[None]*w[:, None, None])); np_ = np_+dp*w[:, None]
        q.append(nq); p.append(np_); r.append(nr); z = nr[-1]
    return Clip(name, SK, continuous(np.concatenate(q)), {'root': np.concatenate(r), 'pelvis': np.concatenate(p)}, 60)

# ---------- stance = first pose of the locomotion idle (owned by anim_loco) ----------
_STC = None
def stance_clip(name='ls_idle'):
    global _STC
    if _STC is None:
        p = os.path.join(GAME, 'anim', 'loco.glb')
        if os.path.exists(p):
            c = load_clips(p, SK, 60); k = next((x for x in c if x.replace('-loop', '') == name), None)
            if k: _STC = c[k]; _STC.src = 'loco.glb'
        if _STC is None:
            q = OUT+'/stance.pkl'
            if os.path.exists(q): _STC = pickle.load(open(q, 'rb'))
            else: import anim_loco as AL; _STC = AL.make_idle('ls'); pickle.dump(_STC, open(q, 'wb'))
            _STC.src = 'anim_loco.py'
    return _STC
def stance(): c = stance_clip(); return Pose(c.rot[0], qr(R0['root'].as_quat(), c.pos['pelvis'][0]-0*c.pos['pelvis'][0]))
def ball_of(pose):
    """ball positions (x,z) of a Pose relative to its root"""
    P, _ = fkv(pose.q[None], pose.p[None], np.zeros((1, 3))); return {t: P[0, IX[f'ball_{t}']][[0, 2]] for t in 'lr'}
