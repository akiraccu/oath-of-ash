"""Wings for Valzein phase 2: turns the authored wing channel (flap, sweep, open, twist, curl) of every clip into rotations for the 16 wing bones and puts body + wings on the full boss skeleton.
flap deg (+ up, - down; 60 = a full beat pose), sweep deg (+ forward), open 0 folded .. 1 full span .. 1.1 strained, twist deg (tips feather), curl 0..1 = wrapped round the body like a cocoon (body-yaw space, not chest space).
Joints read the channel later the further out they sit and lag the chest's real rotation and travel, so the tips always arrive last. The floor pushes the wing up, never cuts it."""
import json, numpy as np
from scipy.ndimage import maximum_filter1d as mf, gaussian_filter1d as gf
import animkit as ak
from gltf_kit import Clip, continuous
R = ak.R; RQ = ak.RQ; IX = ak.IX; unit = ak.unit
WB = ['1', '2', '3a', '3a_tip', '3b', '3b_tip', '3c', '3c_tip']; WP = {'1': None, '2': '1', '3a': '2', '3a_tip': '3a', '3b': '2', '3b_tip': '3b', '3c': '2', '3c_tip': '3c'}
TIPL = {'3a_tip': 1.63, '3b_tip': 1.72, '3c_tip': 1.65}; DEP = {'1': 0, '2': 1, '3a': 2, '3b': 2, '3c': 2, '3a_tip': 3, '3b_tip': 3, '3c_tip': 3}
DELAY = {'1': 0., '2': .040, '3a': .080, '3a_tip': .145, '3b': .095, '3b_tip': .165, '3c': .110, '3c_tip': .185}
def _f(y, z): y = unit(y); z = np.asarray(z, float); z = unit(z-y*(z@y)); return R.from_matrix(np.stack([np.cross(y, z), y, z], 1))
# cocoon: a mantle. The arm rises behind the shoulder, the long fingers fall past the ribs and close towards the front (left side, body-yaw frame)
COCOON = {'1': ((.70, .50, -.51), (-.5, .1, .85)), '2': ((-.04, .945, .32), (-.95, .0, .1)), '3a': ((.02, -.88, .47), (-1., .0, .05)), '3a_tip': ((-.26, -.95, .17), (-.93, .28, .1)),
    '3b': ((.15, -.98, .15), (-1., -.1, .0)), '3b_tip': ((-.13, -.99, .02), (-.98, .15, .0)), '3c': ((.05, -.985, -.17), (-1., .0, -.1)), '3c_tip': ((-.10, -.985, -.12), (-.98, .1, -.05))}
FOLLOW = np.array([1., .45, .65])     # how much of the chest's yaw / pitch / roll the wings follow: gravity, not the spine, tells a wing where down is
class Wings:
    def __init__(s, sk, doc):
        s.sk = sk; P, Q = sk.fk(); s.ms = P[sk.ix['pelvis'], 1]/.917; s.Q3 = RQ(Q[sk.ix['spine_03']]); s.G = {}
        for t, m in (('l', 1), ('r', -1)):
            for n, v in doc['wing']['poses'].items():
                g = {}
                for k in WB: g[k] = (g[WP[k]] if WP[k] else s.Q3)*RQ(np.array(v[f'wing_{t}_{k}']))
                s.G[t, n.replace('flap_', '')] = np.stack([g[k].as_quat() for k in WB])
            c = []
            for k in WB:
                y, z = (np.array(v)*[m, 1, 1] for v in COCOON[k]); q = _f(y, z); ref = RQ(s.G[t, 'fold'][WB.index(k)]); c.append(min((q, q*R.from_euler('y', 180, degrees=True)), key=lambda r: (ref.inv()*r).magnitude()).as_quat())
            s.G[t, 'cocoon'] = np.stack(c)
        s.helpers = [(d['bone'], d['driver'], d['amount']) for d in doc['drivers']]
def _nl(a, b, w):
    sg = np.sign((a*b).sum(-1, keepdims=True)); sg[sg == 0] = 1; q = a*(1-w[:, None])+b*sg*w[:, None]; return q/np.linalg.norm(q, axis=1, keepdims=True)
def spring(x, w, z, loop, sub=4):
    F = len(x); y = x[0].copy(); v = np.zeros_like(y); o = np.zeros_like(x); h = 1/60/sub; jump = x[-1]-x[0] if loop else 0*x[0]; cyc = 4 if loop else 1
    for c in range(cyc):
        off = jump*c; n = F if c == cyc-1 else F-1
        for f in range(n):
            if f or c:
                for _ in range(sub): v += (w*w*(x[f]+off-y)-2*z*w*v)*h; y += v*h
            o[f] = y-off
    return o
def _chest(c):
    G = np.zeros((c.frames, 4)); P = np.zeros((c.frames, 3)); i = IX['spine_03']
    for f in range(c.frames): p, q = c.fk(f); G[f] = q[i]; P[f] = p[i]
    return RQ(G), P
def angles(D, knee=62., room=10.):
    """yaw, pitch, roll of the chest. Past `knee` degrees of tilt the tilt is eased towards knee+room first: a man folded over his own knees (90 deg) has no readable yaw and the wings would flip"""
    u = D.apply([0, 1., 0]); tilt = np.degrees(np.arccos(np.clip(u[:, 1], -1, 1))); ax = np.cross([0, 1., 0], u); ax = ax/np.maximum(np.linalg.norm(ax, axis=1, keepdims=True), 1e-6); cut = np.where(tilt > knee, tilt-knee-room*np.tanh((tilt-knee)/room), 0); D = R.from_rotvec(-np.radians(cut)[:, None]*ax)*D
    m = D.as_matrix(); return np.stack([np.degrees(np.unwrap(np.arctan2(m[:, 0, 2], m[:, 2, 2]))), np.degrees(np.arctan2(-m[:, 1, 2], np.hypot(m[:, 0, 2], m[:, 2, 2]))), np.degrees(np.arctan2(m[:, 1, 0], m[:, 1, 1]))], 1)
def rots(B, c, extra, C):
    F = c.frames; ts = np.arange(F)/60; T = ts[-1]; Gc, P = C; D = Gc*ak.R0['spine_03'].inv(); A = angles(D); soft = lambda x, m: m*np.tanh(x/m); dc = getattr(c, 'body_yaw', A[:, 0]); E = {}
    for k, w in zip(range(4), (11., 8., 6.5, 5.2)): E[k] = spring(A, w, .45, c.loop)-A
    ey = spring(P, 9., .5, c.loop)-P; yw = np.radians(A[:, 0]); fw = np.stack([np.sin(yw), 0*yw, np.cos(yw)], 1); lift = soft(ey[:, 1]*70, 20); back = soft((ey*fw).sum(1)*60, 18); out = {}; J = {}; Yb = R.from_euler('y', dc[:, None], degrees=True); sh = c.wing.get('shake', np.zeros(F)); br = c.wing.get('br', np.zeros(F))
    for t, m, T_ in (('l', 1, 'L'), ('r', -1, 'R')):
        W = np.asarray(c.wing[T_], float); L = {}; Dw = R.from_euler('YXZ', A*np.asarray(getattr(c, 'meta', {}).get('wing_follow', FOLLOW)), degrees=True)
        for j, k in enumerate(WB):
            d = DELAY[k]; dep = DEP[k]; u = (ts-d) % T if c.loop else np.maximum(ts-d, 0); K = np.stack([np.interp(u, ts, W[:, i]) for i in range(5)], 1); fl, sw, o, tw, cu = K[:, 0]/62, K[:, 1]*.42, np.clip(K[:, 2], 0, 1.1), K[:, 3], np.clip(K[:, 4], 0, 1)
            g = {n: np.tile(B.G[t, n][j], (F, 1)) for n in ('fold', 'half', 'spread', 'up', 'down', 'cocoon')}; q = _nl(_nl(g['fold'], g['half'], np.clip(o*2, 0, 1)), g['spread'], np.clip(o*2-1, 0, 1.2)); amt = np.clip(o*1.5, .12, 1)
            q = _nl(q, g['up'], np.clip(fl*amt, 0, 1.1)); q = _nl(q, g['down'], np.clip(-fl*amt, 0, 1.1)); s1 = (.55, 1., 1.15, 1.25)[dep]
            e = sum(E[i]*a for i, a in zip(range(dep+1), (.40, .15, .15, .15))); e = np.stack([soft(e[:, 0], 26+7*dep), soft(e[:, 1], 15+4*dep), soft(e[:, 2], 14+4*dep)], 1)*(1-.6*cu)[:, None]
            ph = 2*np.pi*ts/T*max(1, round(T*.8)); al = (.8+.7*dep)*np.sin(ph-d*7+(0 if t == 'l' else 1.3))+br*(1.2+.9*dep)+sh*(.5+.6*dep)*(np.sin(2*np.pi*7.3*ts+j)+.6*np.sin(2*np.pi*10.9*ts+2*j+m))
            ex = R.from_euler('y', (e[:, 0]-m*(sw*s1*amt*(1-cu)+back*(.6+.2*dep)))[:, None], degrees=True)*R.from_euler('x', e[:, 1:2], degrees=True)*R.from_euler('z', (e[:, 2]+m*(al+extra[t]+lift*(.5+.22*dep)*(1-.7*cu)))[:, None], degrees=True)
            loc = Dw*ex*RQ(q); coc = Yb*R.from_euler('z', (m*(al+extra[t]))[:, None], degrees=True)*RQ(g['cocoon']); L[k] = RQ(_nl(loc.as_quat(), coc.as_quat(), cu)) if cu.max() > 0 else loc
            if np.abs(tw).max() > .1 and dep >= 2: L[k] = L[k]*R.from_euler('y', (m*tw)[:, None], degrees=True)
        o = np.zeros((F, 8, 4)); X = {None: P*B.ms}; lo = np.full(F, 9.)
        for j, k in enumerate(WB):
            p = WP[k]; G0 = Gc if p is None else L[p]; o[:, j] = (G0.inv()*L[k]).as_quat(); X[k] = X[p]+G0.apply(np.tile(B.sk.t[B.sk.ix[f'wing_{t}_{k}']], (F, 1))); lo = np.minimum(lo, X[k][:, 1])
            if k in TIPL: X[k+'_e'] = X[k]+L[k].apply(np.tile([0, TIPL[k], 0], (F, 1))); lo = np.minimum(lo, X[k+'_e'][:, 1])
        out[t] = continuous(o); J[t] = (lo, X)
    return out, J
def wings(B, c, floor=.10):
    md = 'wrap' if c.loop else 'nearest'; C = _chest(c); ex = {t: np.zeros(c.frames) for t in 'lr'}; W, J = rots(B, c, ex, C)
    for _ in range(5):
        need = {t: np.maximum(0, floor-J[t][0]) for t in 'lr'}
        if max(n.max() for n in need.values()) < .03: break
        for t in 'lr': ex[t] += gf(mf(np.degrees(need[t]/2.6), 11, mode=md), 5, mode=md)*1.1
        W, J = rots(B, c, ex, C)
    return W, J
def seg(a, b, c, d): u = np.linspace(0, 1, 14)[:, None]; return np.linalg.norm((a+(b-a)*u)[:, None]-(c+(d-c)*u)[None], axis=2).min()
JN = {'1': '2', '2': '3a', '3a': '3a_tip', '3b': '3b_tip', '3c': '3c_tip', '3a_tip': '3a_tip_e', '3b_tip': '3b_tip_e', '3c_tip': '3c_tip_e'}
def extend(B, c, blade=2.46):
    """-> Clip on the full boss skeleton (metres rest, canonical root/pelvis/weapon tracks): body + helper plates + wings; .wrep = lowest wing point, closest blade pass, span"""
    sk = B.sk; r = np.repeat(sk.r[None], c.frames, 0); W, J = wings(B, c)
    for n, i in IX.items():
        if n in sk.ix: r[:, sk.ix[n]] = c.rot[:, i]
    for h, d, a in B.helpers: r[:, sk.ix[h]] = _nl(np.tile(sk.r[sk.ix[d]], (c.frames, 1)), r[:, sk.ix[d]], np.full(c.frames, a))
    for t in 'lr':
        for j, k in enumerate(WB): r[:, sk.ix[f'wing_{t}_{k}']] = W[t][:, j]
    o = Clip(c.name, sk, r, dict(c.pos), 60, c.loop, c.events); near = (9, 0, ''); w = IX['weapon_r']
    for f in range(0, c.frames, 3):
        P, Q = c.fk(f); q = RQ(Q[w]); a, b = P[w]*B.ms+q.apply([0, .6, 0]), P[w]*B.ms+q.apply([0, blade, 0])
        for t in 'lr':
            for k in WB:
                d = seg(a, b, J[t][1][k][f], J[t][1][JN[k]][f])
                if d < near[0]: near = (round(float(d), 2), round(f/60, 2), t+k)
    sp = np.linalg.norm(J['l'][1]['3a_tip_e']-J['r'][1]['3a_tip_e'], axis=1); low = min(((round(float(J[t][0].min()), 2), round(float(J[t][0].argmin()/60), 2), t) for t in 'lr'))
    o.wrep = dict(wing_low_m=low, blade_near_wing_m=near, span_m=[round(float(sp.min()), 1), round(float(sp.max()), 1)]); o.report = c.report; return o
