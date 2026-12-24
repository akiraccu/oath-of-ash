"""Valzein's body and wings for anim_boss1.py: solve on the boss's own limb lengths, wing pose space, automatic inertia (follow-through), checks.
Wing key = (open, flap, sweep, raise): open 0 folded / .5 half / 1 spread; flap +1 top of a beat, -1 bottom; sweep deg, + = forward round the body; raise deg.
Every wing joint reads the keys later than its parent and lags the chest's real rotation and travel, so tips always trail."""
import os, pickle, sys, numpy as np
import animkit as ak
from gltf_kit import load_skeleton, Clip, continuous
R = ak.R; RQ = ak.RQ
WB = ['1', '2', '3a', '3a_tip', '3b', '3b_tip', '3c', '3c_tip']; WP = {'1': None, '2': '1', '3a': '2', '3a_tip': '3a', '3b': '2', '3b_tip': '3b', '3c': '2', '3c_tip': '3c'}
TIPL = {'3a_tip': 1.63, '3b_tip': 1.72, '3c_tip': 1.65}; DELAY = {'1': 0., '2': .045, '3a': .085, '3a_tip': .15, '3b': .10, '3b_tip': .17, '3c': .115, '3c_tip': .19}
def frame(y, z): y = ak.unit(y); z = np.asarray(z, float); z = ak.unit(z-y*(z@y)); return R.from_matrix(np.stack([np.cross(y, z), y, z], 1))
def _p(h, f, a, at, b, bt, c, ct, n): return dict(zip(WB, [(x, n) for x in (h, f, a, at, b, bt, c, ct)]))
POSE = dict(                                                 # same pose directions as pipeline/rig_boss.py (left side, actor frame); 'spread' = bind pose
 fold=_p((.58, -.34, -.74), (.13, .975, .16), (.26, -.96, -.10), (-.02, -1., .04), (.15, -.985, -.10), (-.04, -1., .0), (.05, -.995, -.12), (-.05, -1., -.03), (-.38, .04, .92)),
 half=_p((.62, .30, -.72), (.42, .90, -.08), (.90, -.42, -.10), (.45, -.89, .05), (.56, -.82, -.12), (.22, -.97, .0), (.20, -.97, -.14), (.0, -1., -.05), (-.22, .0, .97)),
 up=_p((.55, .68, -.48), (.55, .83, -.05), (.72, .69, .02), (.86, .51, .04), (.92, .35, -.18), (.88, .05, -.46), (.72, -.35, -.60), (.50, -.62, -.60), (-.12, .45, .88)),
 down=_p((.90, .10, -.42), (.96, -.26, .06), (.86, -.44, .26), (.55, -.80, .22), (.52, -.82, .24), (.22, -.95, .20), (.12, -.96, .24), (-.10, -.98, .15), (.10, -.32, .94)))
class Body:
    """boss skeleton (metres) + scale; patches animkit's rest data so clips are solved on his real proportions (divided by motion_scale)"""
    def __init__(s, sk, doc=None):
        s.sk = sk; P, Q = sk.fk(); ix = sk.ix; s.ms = P[ix['pelvis'], 1]/.917; SK, IX, RE, R0 = ak.SK, ak.IX, ak.REST, ak.R0; ms = s.ms
        C0 = {n: v.copy() for n, v in RE.items()}
        for n, i in IX.items():
            if n in ix and i > 0: SK.t[i] = sk.t[ix[n]]/ms
            if n in ix and n.startswith('weapon'): SK.r[i] = sk.r[ix[n]]
        for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head', 'clavicle_l', 'clavicle_r', 'thigh_l', 'thigh_r', 'upperarm_l', 'upperarm_r'):
            RE[n] = P[ix[n]]/ms
            if not n.startswith(('thigh', 'upperarm')): R0[n] = RQ(Q[ix[n]])
        L = lambda a, b: np.linalg.norm(P[ix[a]]-P[ix[b]])/ms
        for t in 'lr':
            for a, b in ((f'upperarm_{t}', f'lowerarm_{t}'), (f'lowerarm_{t}', f'hand_{t}')): RE[b] = RE[a]+ak.unit(C0[b]-C0[a])*L(a, b)
            RE[f'calf_{t}'] = RE[f'thigh_{t}']+[0, -L(f'thigh_{t}', f'calf_{t}'), 0]; f, b = P[ix[f'foot_{t}']]/ms, P[ix[f'ball_{t}']]/ms; Y = R.from_euler('y', -np.arctan2(b[0]-f[0], b[2]-f[2]))
            RE[f'foot_{t}'] = np.array([RE[f'thigh_{t}'][0], f[1], f[2]]); RE[f'ball_{t}'] = RE[f'foot_{t}']+Y.apply(b-f)                                  # soles flat, toes straight ahead at yaw 0
            for n in (f'foot_{t}', f'ball_{t}'): R0[n] = Y*RQ(Q[ix[n]])
        s.Q3 = RQ(Q[ix['spine_03']]); s.G = {}
        for t, m in (('l', 1), ('r', -1)):
            if doc:                                          # poses published in boss.json (local rotations); the node REST is folded, the mesh is BOUND spread
                for n, v in doc['wing']['poses'].items():
                    g = {}
                    for k in WB: g[k] = (g[WP[k]] if WP[k] else s.Q3)*RQ(np.array(v[f'wing_{t}_{k}']))
                    s.G[t, n.replace('flap_', '')] = np.stack([g[k].as_quat() for k in WB])
                continue
            g = {n: {k: frame(np.array(p[k][0])*[m, 1, 1], np.array(p[k][1])*[m, 1, 1]) for k in WB} for n, p in POSE.items()}; g['spread'] = {k: RQ(Q[ix[f'wing_{t}_{k}']]) for k in WB}
            for n in g: s.G[t, n] = np.stack([g[n][k].as_quat() for k in WB])
        s.grip = {k: np.array(v) for k, v in doc['grip']['rotations'].items()} if doc else {}
        s.helpers = [(f'{n}_{t}', f'{d}_{t}') for n, d in (('pauldron', 'upperarm'), ('tasset', 'thigh'), ('kneecop', 'calf')) for t in 'lr' if f'{n}_{t}' in ix]
def _nl(a, b, w):
    """normalised lerp between quaternion arrays (F,4), w (F,)"""
    sg = np.sign((a*b).sum(-1, keepdims=True)); sg[sg == 0] = 1; q = a*(1-w[:, None])+b*sg*w[:, None]; return q/np.linalg.norm(q, axis=1, keepdims=True)
def spring(x, w, z, loop, sub=4):
    """second-order follower of the signal x (F,k): what a heavy limp thing hanging on it would do"""
    F = len(x); y = x[0].copy(); v = np.zeros_like(y); o = np.zeros_like(x); h = 1/60/sub; jump = x[-1]-x[0] if loop else 0*x[0]; cyc = 3 if loop else 1
    for c in range(cyc):
        off = jump*c; n = F if c == cyc-1 else F-1
        for f in range(n):
            if f > 0 or c > 0:
                for _ in range(sub): v += (w*w*(x[f]+off-y)-2*z*w*v)*h; y += v*h
            o[f] = y-off
    return o
def chest_motion(c):
    G = []; P = []; i = ak.IX['spine_03']
    for f in range(c.frames): p, q = c.fk(f); G.append(q[i]); P.append(p[i])
    D = RQ(np.array(G))*ak.R0['spine_03'].inv(); m = D.as_matrix(); yaw = np.degrees(np.unwrap(np.arctan2(m[:, 0, 2], m[:, 2, 2]))); pit = np.degrees(np.arctan2(-m[:, 1, 2], np.hypot(m[:, 0, 2], m[:, 2, 2]))); rol = np.degrees(np.arctan2(m[:, 1, 0], m[:, 1, 1])); return np.stack([yaw, pit, rol], 1), np.array(P)
def wing_points(B, c, W):
    """lowest world height (m) of each wing's joints and claw tips per frame -> {'l','r': (F,)}"""
    G = []; P = []; i = ak.IX['spine_03']
    for f in range(c.frames): p, q = c.fk(f); G.append(q[i]); P.append(p[i])
    G = RQ(np.array(G)); P = np.array(P)*B.ms; o = {}
    for t in 'lr':
        X = {None: P}; Q = {None: G}; lo = np.full(c.frames, 9.)
        for j, k in enumerate(WB):
            pa = WP[k]; X[k] = X[pa]+Q[pa].apply(np.tile(B.sk.t[B.sk.ix[f'wing_{t}_{k}']], (c.frames, 1))); Q[k] = Q[pa]*RQ(W[t][:, j]); lo = np.minimum(lo, X[k][:, 1])
            if k in TIPL: lo = np.minimum(lo, (X[k]+Q[k].apply(np.tile([0, TIPL[k], 0], (c.frames, 1))))[:, 1])
        o[t] = lo
    return o
def wings(B, c, keys, floor=.14):
    """wing_rots + claw tips never enter the ground: the wing is lifted (smoothly, a little early) by whatever it would sink in"""
    from scipy.ndimage import maximum_filter1d as mf, gaussian_filter1d as gf
    md = 'wrap' if c.loop else 'nearest'; ex = {t: np.zeros(c.frames) for t in 'lr'}; W = wing_rots(B, c, keys, extra=ex)
    for _ in range(4):
        lo = wing_points(B, c, W); need = {t: np.maximum(0, floor-lo[t]) for t in 'lr'}
        if max(n.max() for n in need.values()) < .03: break
        for t in 'lr': ex[t] += gf(mf(np.degrees(need[t]/2.6), 9, mode=md), 4, mode=md)*1.15
        W = wing_rots(B, c, keys, extra=ex)
    return W
def wing_rots(B, c, keys, gain=1., amp=1., extra=None):
    """keys [(t, both) or (t, left, right)] -> {'l'|'r': (F,8,4) local rotations}"""
    F = c.frames; ts = np.arange(F)/60; T = ts[-1]; A, P = chest_motion(c); E = {}; soft = lambda x, m: m*np.tanh(x/m); lin = {}
    for k, w in zip(range(4), (11., 8., 6.5, 5.)): E[k] = spring(A, w, .42, c.loop)-A
    ey = spring(P, 9., .5, c.loop)-P; yw = np.radians(A[:, 0]); fw = np.stack([np.sin(yw), 0*yw, np.cos(yw)], 1); lift = soft(ey[:, 1]*95, 26); back = soft((ey*fw).sum(1)*85, 26); out = {}
    for t, m, col in (('l', 1, 1), ('r', -1, 2)):
        tr = ak.Track(); [tr.add(k[0], np.array(k[col] if len(k) > 2 else k[1], float)) for k in keys]; L = {}
        for j, k in enumerate(WB):
            d = DELAY[k]; u = (ts-d) % T if c.loop else np.maximum(ts-d, 0); K = tr.eval(u, c.loop) if len(keys) > 1 else np.tile(np.array(keys[0][col if len(keys[0]) > 2 else 1], float), (F, 1)); o, fl, sw, ra = np.clip(K[:, 0], 0, 1.05), K[:, 1], K[:, 2], K[:, 3]
            g = {n: np.tile(B.G[t, n][j], (F, 1)) for n in ('fold', 'half', 'spread', 'up', 'down')}; q = _nl(_nl(g['fold'], g['half'], np.clip(o*2, 0, 1)), g['spread'], np.clip(o*2-1, 0, 1.1)); q = _nl(q, g['up'], np.clip(fl, 0, 1.1)); q = _nl(q, g['down'], np.clip(-fl, 0, 1.1))
            dep = {'1': 0, '2': 1}.get(k, 3 if 'tip' in k else 2); e = sum(E[i]*a for i, a in zip(range(dep+1), (.42, .16, .16, .16))); e = np.stack([soft(e[:, 0], 30+8*dep), soft(e[:, 1], 18+5*dep), soft(e[:, 2], 16+4*dep)], 1)*gain
            ph = 2*np.pi*ts/T*max(1, round(T*.9)); al = amp*(1+.6*dep)*np.sin(ph-d*7+(0 if t == 'l' else 1.3)); s1 = {0: .55, 1: 1., 2: 1.18, 3: 1.3}[dep]
            ex = R.from_euler('y', (e[:, 0]-m*(sw*s1+back*(.6+.2*dep)*gain))[:, None], degrees=True)*R.from_euler('x', e[:, 1:2], degrees=True)*R.from_euler('z', (e[:, 2]+m*(ra+al+(extra[t] if extra else 0)+lift*(.5+.25*dep)*gain))[:, None], degrees=True); L[k] = ex*RQ(q)
        o = np.zeros((F, 8, 4))
        for j, k in enumerate(WB): p = WP[k]; o[:, j] = ((B.Q3 if p is None else L[p]).inv()*L[k]).as_quat() if p else (B.Q3.inv()*L[k]).as_quat()
        out[t] = continuous(o)
    return out
def cross(rot, ref, w):
    """blend local rotations (F,8,4) toward ref (8,4) with weights w"""
    o = rot.copy()
    for j in range(8): o[:, j] = _nl(rot[:, j], np.tile(ref[j], (len(rot), 1)), w)
    return o
def extend(B, c, W=None):
    """clip on the full boss skeleton (metres rest, canonical root/pelvis tracks): body + helper plates (half of their driver) + wings"""
    sk = B.sk; r = np.repeat(sk.r[None], c.frames, 0)
    for n, i in ak.IX.items():
        if n in sk.ix and n != 'shield_l': r[:, sk.ix[n]] = c.rot[:, i]
    for h, d in B.helpers: r[:, sk.ix[h]] = _nl(np.tile(sk.r[sk.ix[h]], (c.frames, 1)), r[:, sk.ix[d]], np.full(c.frames, .5))
    if W:
        for t in 'lr':
            for j, k in enumerate(WB): r[:, sk.ix[f'wing_{t}_{k}']] = W[t][:, j]
    o = Clip(c.name, sk, r, dict(c.pos), 60, c.loop, c.events); o.report = getattr(c, 'report', {}); return o
def world(B, x, f):
    t = B.sk.t.copy()
    for b, v in x.pos.items(): t[B.sk.ix[b]] = v[f]*B.ms
    return B.sk.fk(x.rot[f], t)
def seg(a, b, c, d): u = np.linspace(0, 1, 16)[:, None]; return np.linalg.norm((a+(b-a)*u)[:, None]-(c+(d-c)*u)[None], axis=2).min()
def check(B, x, blade):
    """lowest wing point (m) and how close the blade passes to a wing bone (m) -> (y, t), (d, t, bone); metres"""
    ix = B.sk.ix; lo = (9, 0, ''); near = (9, 0, '')
    for f in range(0, x.frames, 2):
        P, Q = world(B, x, f); w = ix['weapon_r']; q = RQ(Q[w]); a, b = P[w]+q.apply([0, .5, 0]), P[w]+q.apply([0, blade, 0])
        for t in 'lr':
            en = {k: P[ix[f'wing_{t}_{k}']]+RQ(Q[ix[f'wing_{t}_{k}']]).apply([0, TIPL[k], 0]) for k in TIPL}; J = {'1': '2', '2': '3a', '3a': '3a_tip', '3b': '3b_tip', '3c': '3c_tip'}
            for k in WB:
                p0 = P[ix[f'wing_{t}_{k}']]; p1 = en[k] if k in en else P[ix[f'wing_{t}_{J[k]}']]
                if p1[1] < lo[0]: lo = (round(float(p1[1]), 2), round(f/60, 2), t+k)
                d = seg(a, b, p0, p1)
                if d < near[0]: near = (round(float(d), 2), round(f/60, 2), t+k)
    return lo, near
