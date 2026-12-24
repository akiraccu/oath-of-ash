"""Layered editing of professional clips for the enemy libraries (owner: animator enemy).
Rig = a clip decomposed into actor-space bone deltas + world foot paths. Rotate the trunk/arms on top of a pro performance, move
the root, and the legs are re-solved so planted feet stay planted. All vectorised over frames."""
import numpy as np, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animkit import *
from scipy.ndimage import gaussian_filter1d as gf1
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = SCRATCH+'/out/anim-enemy/'; os.makedirs(OUT, exist_ok=True)
N = len(SK.names); PAR = SK.parent
def desc(n):
    o = [n]; i = IX[n]
    for k in range(i+1, N):
        if SK.names[PAR[k]] in o: o.append(SK.names[k])
    return o
DESC = {n: desc(n) for n in SK.names}
I1 = lambda F: R.from_quat(np.tile([0, 0, 0, 1.], (F, 1)))
def E3(v):
    """(F,3) euler yaw,pitch,roll deg -> Rotation"""
    return R.from_euler('YXZ', np.atleast_2d(np.asarray(v, float)), degrees=True)
def powr(q, w): return R.from_rotvec(q.as_rotvec()*np.reshape(w, (-1, 1)) if np.ndim(w) else q.as_rotvec()*w)
def powc(q, w):
    """like powr for a sequence of rotations, but the way round is chosen once: no flip when the angle passes 180 deg"""
    rv = q.as_rotvec(); n = np.linalg.norm(rv, axis=1); u = rv/np.maximum(n, 1e-9)[:, None]
    for f in range(1, len(rv)):
        c = [rv[f], rv[f]-u[f]*2*np.pi] if n[f] > 1.5 else [rv[f]]; rv[f] = min(c, key=lambda v: np.sum((v-rv[f-1])**2)); 
    return R.from_rotvec(rv*np.reshape(w, (-1, 1)))
def curve(ts, keys, loop=False):
    """keys [(t, value[, 's'])] 's' = come to rest"""
    tr = Track()
    for k in keys: tr.add(k[0], np.atleast_1d(np.asarray(k[1], float)), len(k) > 2)
    return tr.eval(ts, loop)
def ease(ts, t0, t1): x = np.clip((np.asarray(ts, float)-t0)/max(t1-t0, 1e-6), 0, 1); return x*x*x*(x*(6*x-15)+10)
def bump(ts, a, b, c, d): return ease(ts, a, b)*(1-ease(ts, c, d))
def rattle(ts, hits, seed=0, freq=11., decay=9.):
    """bones clattering: damped 3-axis oscillation (F,3) after each (t, amp_deg)"""
    rng = np.random.default_rng(seed); o = np.zeros((len(ts), 3))
    for t0, a in hits:
        x = np.maximum(ts-t0, 0); ax = rng.normal(size=3); ax /= np.linalg.norm(ax); f = freq*rng.uniform(.8, 1.25, 3); o += (ts >= t0)[:, None]*a*ax*np.exp(-decay*x)[:, None]*np.sin(2*np.pi*f*x[:, None])
    return o
def bframe(a, b, c):
    """orthonormal frame of a two bone chain: Y along a->b, X = hinge"""
    y = unit(b-a); x = np.cross(b-a, c-b); return x, y
# ---------- vectorised replacements (animkit's per-frame versions are slow on a loaded machine) ----------
import animkit as _ak
def fkv(c):
    """whole clip FK -> X (F,N,3), G (F,N,4)"""
    sk = c.skel; F = c.frames; n = len(sk.names); X = np.zeros((F, n, 3)); G = np.zeros((F, n, 4)); C = [None]*n
    for i, p in enumerate(sk.parent):
        t = c.pos.get(sk.names[i]); t = np.tile(sk.t[i], (F, 1)) if t is None else t; q = RQ(c.rot[:, i])
        if p < 0: X[:, i] = t; C[i] = q
        else: X[:, i] = X[:, p]+C[p].apply(t); C[i] = C[p]*q
        G[:, i] = C[i].as_quat()
    return X, G
def tip_path(c, y=1.0, bone='weapon_r'):
    X, G = fkv(c); i = c.skel.ix[bone]; return X[:, i]+RQ(G[:, i]).apply([0, y, 0])
def qa(c, tip=1.0, speed=None):
    P, G = fkv(c); dt = 1/c.fps; r = {}; ix = c.skel.ix; sl = 0
    for t in 'lr':
        a = P[:, ix[f'ball_{t}']]; v = np.linalg.norm(np.diff(a[:, [0, 2]], axis=0), axis=1)/dt; on = (a[1:, 1] < .035)&(a[:-1, 1] < .035); sl = max(sl, float(np.sum(v[on])*dt*100))
    r['foot_slide_cm'] = round(sl, 1); r['min_foot_y_cm'] = round(float(min(P[:, ix['ball_l'], 1].min(), P[:, ix['ball_r'], 1].min())*100), 1)
    if c.frames > 5: a = np.linalg.norm(np.diff(P, 3, axis=0), axis=2)/dt**3; k = np.unravel_index(a.argmax(), a.shape); r['max_jerk'] = f'{int(a.max()/1000)}@{k[0]*dt:.2f}{c.skel.names[k[1]]}'
    if 'weapon_r' in ix:
        i = ix['weapon_r']; q = RQ(G[:, i]); tp = P[:, i]+q.apply([0, tip, 0]); v = np.linalg.norm(np.diff(tp, axis=0), axis=1)/dt; k = int(v.argmax()); r['tip_peak_mps'] = round(float(v[k]), 1); r['tip_peak_t'] = round(k*dt, 2); r['tip_min_y'] = round(float(tp[:, 1].min()), 2)
        k = min(max(k, 1), c.frames-2); vv = tp[k+1]-tp[k-1]; y = q[k].apply([0, 1, 0]); vv = unit(vv-y*(vv@y)); r['edge_lead_deg'] = int(np.degrees(np.arccos(np.clip(q[k].apply([1, 0, 0])@vv, -1, 1))))
    r['root'] = [round(float(x), 2) for x in (P[-1, 0]-P[0, 0])[[0, 2]]]; return r
def _rq(q): return q if isinstance(q, R) else R.concatenate(list(q))
def solve_arm_v(sh, chest, wq, wp, side, grip_y=0., slack=True, sw_bias=0., free=None, loop=False, stiff=1., eref=(.45, -1., -.35), cost_only=False):
    if loop:        # solve three turns, keep the middle one: elbows and wrists close the loop
        F = len(sh); tl = lambda a: R.from_quat(np.concatenate([a.as_quat()[:-1]]*2+[a.as_quat()])) if isinstance(a, R) else np.concatenate([a[:-1]]*2+[a]); pf = lambda v: tl(np.broadcast_to(np.asarray(v, float), (F,)))
        r = solve_arm_v(tl(sh), tl(chest), tl(wq), tl(np.asarray(wp)), side, pf(grip_y), slack, pf(sw_bias), None, False, stiff, eref); return {k: v[F-1:2*F-1] for k, v in r.items()}
    """same model as animkit.solve_arm, all frames at once. grip_y, sw_bias may be per frame. returns dict of arrays/rotations"""
    F = len(sh); up, lo, hd = f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}'; l1 = np.linalg.norm(REST[lo]-REST[up]); l2 = np.linalg.norm(REST[hd]-REST[lo]); sock = IX[f'weapon_{side}']; st, sr = SK.t[sock], RQ(SK.r[sock]); chest = _rq(chest); reach = l1+l2
    SW = np.radians(np.arange(-150, 151, 12)); ro = np.radians([-36, -18, 0, 18, 36]) if slack and free is None else np.zeros(1); ti = np.radians([0, 16, 32]) if slack and free is None else np.zeros(1); out = 1. if side == 'l' else -1.; gy = np.broadcast_to(np.asarray(grip_y, float), (F,)); sb = np.radians(np.broadcast_to(np.asarray(sw_bias, float), (F,)))
    S = np.array([(a, b, c) for a in SW for b in ro for c in ti]); nS = len(S); ref0 = chest.apply(unit([out*eref[0], eref[1], eref[2]])); ci = chest.inv(); wp = None if wp is None else np.asarray(wp); wq = None if wq is None else _rq(wq)
    def ev(sw, b, c):
        """all (F,) -> pose arrays"""
        if free is None: hq = wq*R.from_euler('y', b[:, None])*sr.inv()*R.from_euler('x', c[:, None]); T0 = wp+wq.apply(np.stack([0*gy, gy, 0*gy], 1))-hq.apply(st)
        else: hq = _rq(free[1]); T0 = np.asarray(free[0])
        d = T0-sh; D = np.linalg.norm(d, axis=1); Dc = np.clip(D, abs(l1-l2)+.02, reach*.985); u = d/np.maximum(D, 1e-6)[:, None]; T = sh+u*Dc[:, None]
        ref = unit(ref0-u*np.sum(u*ref0, 1)[:, None]); h = ref*np.cos(sw)[:, None]+np.cross(u, ref)*np.sin(sw)[:, None]; ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); e = sh+u*(l1*ca)[:, None]+h*(l1*np.sqrt(1-ca*ca))[:, None]
        du, df = unit(e-sh), unit(T-e); X = np.cross(du, df); n = np.linalg.norm(X, axis=1); w = np.clip(n/.12, 0, 1)[:, None]; X = unit(unit(X)*w+unit(np.cross(du, -h))*(1-w)); M = np.stack([X, df, np.cross(X, df)], 2); rel = np.einsum('nji,njk->nik', M, hq.as_matrix())
        q = R.from_matrix(rel).as_quat(); tw = 2*np.arctan2(q[:, 1], q[:, 3]); tw = (tw+np.pi) % (2*np.pi)-np.pi; ax = rel[:, :, 1]; dev = np.degrees(np.arcsin(np.clip(ax[:, 2], -1, 1))); flex = np.degrees(np.arctan2(ax[:, 0], ax[:, 1]))
        return e, T, hq, X, du, M, tw, flex, dev, D-Dc
    C = np.zeros((F, nS)); nW = len(SW); cs, sn = np.cos(SW), np.sin(SW); ciM = ci.as_matrix(); pr = (SW[None]-sb[:, None])/1.25
    for g, (b, c) in enumerate([(b, c) for b in ro for c in ti]):       # grip variants; the elbow swivels are done together
        if free is None: hq = wq*R.from_euler('y', b)*sr.inv()*R.from_euler('x', c); T0 = wp+wq.apply(np.stack([0*gy, gy, 0*gy], 1))-hq.apply(st)
        else: hq = _rq(free[1]); T0 = np.asarray(free[0])
        hM = hq.as_matrix(); d = T0-sh; D = np.linalg.norm(d, axis=1); Dc = np.clip(D, abs(l1-l2)+.02, reach*.985); u = d/np.maximum(D, 1e-6)[:, None]; T = sh+u*Dc[:, None]; ref = unit(ref0-u*np.sum(u*ref0, 1)[:, None]); ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1)
        h = ref[:, None]*cs[None, :, None]+np.cross(u, ref)[:, None]*sn[None, :, None]; el = u[:, None]*(l1*ca)[:, None, None]+h*(l1*np.sqrt(1-ca*ca))[:, None, None]; du = el/l1; df = unit((T-sh)[:, None]-el); X = np.cross(du, df); n = np.linalg.norm(X, axis=2); w = np.clip(n/.12, 0, 1)[..., None]
        X = unit(unit(X)*w+unit(np.cross(du, -h))*(1-w)); Z = np.cross(X, df); m = [[np.einsum('fsi,fi->fs', A, hM[:, :, j]) for j in range(3)] for A in (X, df, Z)]; td = np.degrees(2*np.arctan2(m[0][2]-m[2][0], 1+m[0][0]+m[1][1]+m[2][2])); td = (td+180) % 360-180
        dev = np.degrees(np.arcsin(np.clip(m[2][1], -1, 1))); flex = np.degrees(np.arctan2(m[0][1], m[1][1])); ec = np.einsum('fij,fsj->fsi', ciM, el); ov = np.maximum(D-Dc, 0)[:, None]
        cost = (flex/55)**2+np.abs(flex/72)**6+(dev/30)**2+np.abs(dev/38)**6+(td/80)**2+np.abs(td/95)**6+pr**2*.55+(b/.6)**2*.4+(c/.5)**2*.25+np.maximum(0, -ec[..., 2]-.16)*6+np.maximum(0, -ec[..., 0]*out-.12)*5+ov*60
        C[:, g::len(ro)*len(ti)] = cost
    if cost_only: return C.min(1)
    dS = np.abs(S[:, None, 0]-S[None, :, 0])*1.6+np.abs(S[:, None, 1]-S[None, :, 1])*1.2+np.abs(S[:, None, 2]-S[None, :, 2])*1.2; tr = (dS**2*2.2+dS*.18)*stiff; B = np.zeros((F, nS), int); c = C[0].copy(); ar = np.arange(nS)
    for f in range(1, F): m = c[None, :]+tr; B[f] = m.argmin(1); c = m[ar, B[f]]+C[f]
    p = np.zeros(F, int); p[-1] = c.argmin()
    for f in range(F-1, 0, -1): p[f-1] = B[f][p[f]]
    par = gf1(S[p], 4., axis=0, mode='nearest'); e, T, hq, X, du, M, tw, flex, dev, ov = ev(*par.T)
    U = R.from_matrix(np.stack([X, du, np.cross(X, du)], 2))*R.from_rotvec(np.outer(tw*.08, [0, 1, 0])); L = R.from_matrix(M)*R.from_rotvec(np.outer(tw*.5, [0, 1, 0]))
    return dict(e=e, T=T, H=hq, U=U, L=L, flex=flex, dev=dev, tw=np.degrees(tw), over=ov)
def _solve_arm_list(sh, chest, wq, wp, side, grip_y=0., slack=True, sw_bias=0., free=None):
    r = solve_arm_v(sh, chest, wq, wp, side, grip_y, slack, sw_bias, free); return [(r['e'][f], r['T'][f], r['H'][f], r['U'][f], r['L'][f], (r['flex'][f], r['dev'][f], r['tw'][f], r['over'][f])) for f in range(len(sh))]
_ak.solve_arm = _solve_arm_list; _ak.qa = qa; _ak.tip_path = tip_path
def arm_rep(r, ts): I = np.abs(r['flex'])/70+np.abs(r['dev'])/32+np.maximum(0, r['over'])*10; return dict(flex=round(float(np.abs(r['flex']).max())), dev=round(float(np.abs(r['dev']).max())), twist=round(float(np.abs(r['tw']).max())), over_cm=round(float(r['over'].max()*100), 1), t=round(float(ts[I.argmax()]), 2))

class Rig:
    def __init__(s, c, name=None):
        c = common(c); s.name = name or c.name; s.fps = c.fps; s.loop = c.loop; s.F = c.frames; s.ts = np.arange(s.F)/s.fps; s.events = dict(c.events) if isinstance(c.events, dict) else {}
        X = np.zeros((s.F, N, 3)); G = [None]*N
        for i, p in enumerate(PAR):
            t = c.pos.get(SK.names[i]); t = np.tile(SK.t[i], (s.F, 1)) if t is None else t
            if p < 0: X[:, i] = t; G[i] = RQ(c.rot[:, i])
            else: X[:, i] = X[:, p]+G[p].apply(t); G[i] = G[p]*RQ(c.rot[:, i])
        s.rp = X[:, 0].copy(); s.ry = G[0]*R0['root'].inv(); inv = s.ry.inv()
        s.D = {n: inv*G[i]*R0[n].inv() for n, i in IX.items()}; s.pp = inv.apply(X[:, IX['pelvis']]-s.rp)
        s.foot = {}; s.rep = {}
        for t in 'lr':
            a, k, h = (X[:, IX[f'{n}_{t}']] for n in ('foot', 'calf', 'thigh')); u = unit(a-h); kv = k-h; kv = kv-u*np.sum(kv*u, 1)[:, None]; ln = np.linalg.norm(kv, axis=1)[:, None]
            fw = G[IX[f'foot_{t}']]*R0[f'foot_{t}'].inv(); s.foot[t] = dict(p=a.copy(), q=fw, ball=G[IX[f'ball_{t}']]*R0[f'ball_{t}'].inv(), pole=inv.apply(unit(unit(kv)*np.clip(ln/.05, 0, 1)+fw.apply([0, 0, 1.])*(1-np.clip(ln/.05, 0, 1)))))
    # ---- helpers
    def cv(s, keys):
        """constant (scalar / tuple), per-frame array, or [(t, value[, 's'])] -> (F,k)"""
        if keys is None: return np.zeros((s.F, 3))
        if isinstance(keys, np.ndarray): return keys[:, None] if keys.ndim == 1 else keys
        if isinstance(keys, list): return curve(s.ts, keys, s.loop)
        return np.tile(np.atleast_1d(np.asarray(keys, float)), (s.F, 1))
    def pre(s, names, q):
        for n in names:
            if not isinstance(s.D[n], tuple): s.D[n] = q*s.D[n]
    # ---- additive body channels (actor space eulers yaw,pitch,roll; + pitch = forward)
    def pelvis(s, d=None, rot=None):
        if d is not None: s.pp = s.pp+s.cv(d)
        if rot is not None:
            q = E3(s.cv(rot)); legs = [b for t in 'lr' for b in DESC[f'thigh_{t}']]; s.pre([n for n in DESC['pelvis'] if n not in legs], q)
        return s
    def spine(s, e, w=(.3, .65, 1.)):
        rv = E3(s.cv(e)).as_rotvec(); s.D['spine_01'] = R.from_rotvec(rv*w[0])*s.D['spine_01']; s.D['spine_02'] = R.from_rotvec(rv*w[1])*s.D['spine_02']; s.pre(DESC['spine_03'], R.from_rotvec(rv*w[2])); return s
    def head(s, e):
        C = s.D['spine_03']; rv = E3(s.cv(e)).as_rotvec()
        a, b = C*R.from_rotvec(rv*.4)*C.inv(), C*R.from_rotvec(rv)*C.inv(); s.D['neck_01'] = a*s.D['neck_01']; s.D['Head'] = b*s.D['Head']; return s
    def look(s, w=1., yaw=0., pitch=0., roll=0.):
        """aim the face along actor forward (+offsets), weight w (F or scalar)"""
        cur = s.D['Head']; tgt = E3(np.stack([np.broadcast_to(yaw, s.F), np.broadcast_to(pitch, s.F), np.broadcast_to(roll, s.F)], 1).astype(float)); d = tgt*cur.inv(); w = np.broadcast_to(w, (s.F,)); rv = d.as_rotvec()
        s.D['neck_01'] = R.from_rotvec(rv*(.45*w)[:, None])*s.D['neck_01']; s.D['Head'] = R.from_rotvec(rv*w[:, None])*cur; return s
    def clav(s, t, e): C = s.D['spine_03']; q = C*E3(s.cv(e))*C.inv(); s.pre(DESC[f'clavicle_{t}'], q); return s
    def arm(s, t, e): C = s.D['spine_03']; q = C*E3(s.cv(e))*C.inv(); s.pre(DESC[f'upperarm_{t}'], q); return s
    def fore(s, t, flex=None, twist=None):
        g = s.D[f'lowerarm_{t}']*R0[f'lowerarm_{t}']; v = np.zeros((s.F, 3))
        if flex is not None: v[:, 0] = s.cv(flex)[:, 0]
        if twist is not None: v[:, 1] = s.cv(twist)[:, 0]
        q = g*R.from_rotvec(np.radians(v))*g.inv(); s.pre(DESC[f'lowerarm_{t}'], q); return s
    def hand(s, t, e):
        """rotvec degrees in hand local axes (Y fingers, Z thumb side, X back of right hand)"""
        g = s.D[f'hand_{t}']*R0[f'hand_{t}']; q = g*R.from_rotvec(np.radians(s.cv(e)))*g.inv(); s.pre(DESC[f'hand_{t}'], q); return s
    def fingers(s, t, kind, w=1.):
        for n, q in finger_pose(kind, t).items(): s.D[n] = ('L', n, q, w)
        return s
    # ---- global orientation target for the weapon (one hand): rotates the hand only, limited by weight
    def aim_weapon(s, d, edge, w=1.):
        g = s.D['hand_r']*R0['hand_r']; cur = g*RQ(SK.r[IX['weapon_r']]); d = np.broadcast_to(s.cv(d), (s.F, 3)); edge = np.broadcast_to(s.cv(edge), (s.F, 3)); tg = R.concatenate([frame(d[f], edge[f]) for f in range(s.F)])
        dq = tg*cur.inv(); s.pre(DESC['hand_r'], powr(dq, np.broadcast_to(w, (s.F,)))); return s
    # ---- weapon path: hands follow (clavicles, elbows and wrists solved)
    def weapon(s, keys, oy=None, grip=1., elR=0., elL=0., clav=1., wr=1., floor=None, stiff=1., erefL=(.45, -1., -.35), erefR=(.45, -1., -.35), _it=0):
        """keys: [(t, dict(pos,dir,edge)|dict(pos,q)[, 's'])] in actor space, or (pos (F,3), Rotation(F)). oy: off-hand y on the shaft (scalar or per frame) or None
        = one handed. grip: per-frame weight of the left hand on the shaft; wr: weight of the right hand on the path (0 = keep the base arm)."""
        if isinstance(keys, tuple): wp, wq = keys
        else:
            tp, tq = Track(), Track(True)
            for k in keys: v = k[1]; tp.add(k[0], v['pos'], len(k) > 2); tq.add(k[0], v['q'] if 'q' in v else frame(v['dir'], v['edge']), len(k) > 2)
            wp, wq = tp.eval(s.ts, s.loop), tq.eval(s.ts, s.loop)
        if floor is not None:       # (blade length, lowest allowed tip height: scalar or keys): the blade is levered up about the grip, never through the ground
            Lb, lo = floor; lo = s.cv(lo)[:, 0]; d = wq.apply([0, 1., 0]); lim = np.clip((lo-wp[:, 1])/Lb, -.999, .95); a0 = np.arcsin(np.clip(d[:, 1], -1, 1)); a1 = np.maximum(a0, np.arcsin(lim)); da = gf1(a1-a0, 1.2, mode='wrap' if s.loop else 'nearest'); da = np.maximum(da, a1-a0); ax = np.cross(d, [0, 1., 0]); ax = unit(ax); wq = R.from_rotvec(ax*da[:, None])*wq
        s.wp, s.wq = wp, wq; md = 'wrap' if s.loop else 'nearest'; D0 = dict(s.D); cor = np.zeros((s.F, 3))
        for t in ('r',)+(('l',) if oy is not None else ()):
            gy = 0. if t == 'r' else oy; W = np.broadcast_to(np.asarray(wr if t == 'r' else grip, float), (s.F,)); tgt = wp+wq.apply(np.stack([np.zeros(s.F), np.broadcast_to(gy, s.F), np.zeros(s.F)], 1)); X = s.solve_pos(); C = s.D['spine_03']; sg = 1 if t == 'l' else -1; b0 = {n: s.D[n] for n in DESC[f'clavicle_{t}'] if not isinstance(s.D[n], tuple)}
            c0 = X[:, IX[f'clavicle_{t}']]; v = C.inv().apply(tgt-c0); n = np.linalg.norm(v, axis=1); el = np.degrees(np.arcsin(np.clip(v[:, 1]/n, -1, 1))); az = np.degrees(np.arctan2(v[:, 2], np.abs(v[:, 0])+.12)); rch = np.clip((n-.45)/.25, 0, 1)
            e = np.stack([-sg*np.clip(az*.2*rch, -10, 20)*clav, 0*n, sg*np.clip(el*.24+4, -4, 26)*clav], 1); dc = C*E3(gf1(e, 3, axis=0, mode=md)); s.D[f'clavicle_{t}'] = dc; sh = c0+dc.apply(REST[f'upperarm_{t}']-REST[f'clavicle_{t}'])
            r = solve_arm_v(sh, C, wq, wp, t, gy, True, elR if t == 'r' else elL, None, s.loop, stiff, erefR if t == 'r' else erefL); s.D[f'upperarm_{t}'] = r['U']*R0[f'upperarm_{t}'].inv(); s.D[f'lowerarm_{t}'] = r['L']*R0[f'lowerarm_{t}'].inv(); h = r['H']*R0[f'hand_{t}'].inv(); s.rep[f'arm_{t}'] = arm_rep(r, s.ts); s.wr = getattr(s, 'wr', {}); s.wr[t] = r; cor -= unit(r['T']-sh)*(r['over']*W)[:, None]
            for n in DESC[f'hand_{t}']: s.D[n] = h
            if t == 'r': s.D['weapon_r'] = wq*R0['weapon_r'].inv()
            if f'shield_{t}' in IX: s.D[f'shield_{t}'] = s.D[f'lowerarm_{t}']
            fp = finger_pose('grip', t)
            if W.min() > .999:
                for n, q in fp.items(): s.D[n] = ('L', n, q, 1.)
            else:   # blend in local space (chain) between the base arm and the solved arm
                s._blend_arm(t, b0, W, fp)
        if oy is not None and _it < 3 and np.linalg.norm(cor, axis=1).max() > .006:
            from scipy.ndimage import maximum_filter1d; n = np.linalg.norm(cor, axis=1); m = gf1(maximum_filter1d(n, 7, mode=md), 2.5, mode=md); u = gf1(cor, 4, axis=0, mode=md); u = unit(u+1e-9); s.D = D0; return s.weapon((wp+u*(m*1.08)[:, None], wq), oy, grip, elR, elL, clav, wr, floor, stiff, erefL, erefR, _it+1)
        return s
    def autoroll(s, wp, wq, w=1., t='r', stiff=.35, prior=.12, ends=(1., 1.)):
        """turn the blade about its own axis (never where w = 0: the cuts) so that wrist and forearm stay in their natural range. whole turns count as zero,
        so the sword may take the natural way round while the arm is hauled up. ends: how firmly the first and last pose keep their edge"""
        X = s.solve_pos(); C = s.D['spine_03']; sh = X[:, IX[f'upperarm_{t}']]; ix = np.unique(np.r_[np.arange(0, s.F, 3), s.F-1]); a0 = np.arange(-180, 180, 15.); an = np.arange(-540, 541, 15.); w = np.broadcast_to(w, (s.F,))[ix].astype(float).copy(); w[0] = 1-ends[0]; w[-1] = 1-ends[1]; W0 = np.zeros((len(ix), len(a0)))
        for k, a in enumerate(a0): W0[:, k] = solve_arm_v(sh[ix], C[ix], wq[ix]*R.from_euler('y', a, degrees=True), wp[ix], t, cost_only=True)
        am = (an+180) % 360-180; W = np.minimum(W0, 60.)[:, ((am+180)/15).astype(int)]+(am/60)**2*(prior+60*(1-w))[:, None]; W[0] += np.where(an == 0, 0, 1e4); tr = ((an[:, None]-an[None])/15)**2*stiff; B = np.zeros(W.shape, int); c = W[0].copy()
        for f in range(1, len(ix)): m = c[None]+tr; B[f] = m.argmin(1); c = m.min(1)+W[f]
        p = np.zeros(len(ix), int); p[-1] = c.argmin()
        for f in range(len(ix)-1, 0, -1): p[f-1] = B[f][p[f]]
        a = gf1(np.interp(np.arange(s.F), ix, an[p]), 3.5, mode='nearest'); s.rep['roll'] = [int(a.min()), int(a.max())]; return wp, wq*R.from_euler('y', a[:, None], degrees=True)
    def wrists(s, lim=(60, 27, 90)):
        """print where a wrist or the forearm twist is outside comfort"""
        for t, r in s.wr.items():
            b = (np.abs(r['flex']) > lim[0]) | (np.abs(r['dev']) > lim[1]) | (np.abs(r['tw']) > lim[2]) | (r['over'] > .005); f = np.flatnonzero(b)
            if len(f): print('  wrist', t, ' '.join(f"{k/60:.2f}:{r['flex'][k]:.0f}/{r['dev'][k]:.0f}/{r['tw'][k]:.0f}/{r['over'][k]*100:.0f}" for k in f[::4]))
    def carry(s, t, off, twist=0., swivel=0., w=1., space=.5, fist='fist', face=None):
        """forearm carried in front of the trunk (shield arm, free hand): off = hand position from spine_03, in a frame that follows the chest with weight `space`
        (0 = actor axes). straight wrist. twist = pronation deg, swivel = elbow deg. face = direction the back of the forearm (shield) should look at, picks the twist"""
        X = s.solve_pos(); C = powr(s.D['spine_03'], space); w = np.broadcast_to(np.asarray(w, float), (s.F,)); sv = {n: s.D[n] for n in DESC[f'clavicle_{t}'] if not isinstance(s.D[n], tuple)}
        s.reach(t, X[:, IX['spine_03']]+C.apply(s.cv(off)), None, 1., s.cv(swivel)[:, 0]); g = s.D[f'lowerarm_{t}']*R0[f'lowerarm_{t}']; tw = np.radians(s.cv(twist)[:, 0])
        if face is not None:
            y = g.apply([0, 1., 0]); d0 = g.apply([-1. if t == 'l' else 1., 0, 0]); f = np.broadcast_to(s.cv(face), (s.F, 3)); f = unit(f-y*np.sum(f*y, 1)[:, None]); an = np.unwrap(np.arctan2(np.sum(np.cross(d0, f)*y, 1), np.sum(d0*f, 1))); s.rep['pron'] = [int(np.degrees(an.min())), int(np.degrees(an.max()))]; tw = tw+np.clip(an, -1.4, 1.4)
        q = g*R.from_rotvec(tw[:, None]*[0, 1., 0])*g.inv(); L = q*s.D[f'lowerarm_{t}']; s.D[f'lowerarm_{t}'] = q*s.D[f'lowerarm_{t}']; hL = L
        for n in DESC[f'hand_{t}']: s.D[n] = hL
        if f'shield_{t}' in IX: s.D[f'shield_{t}'] = L
        fp = finger_pose(fist, t)
        if w.min() > .999:
            for n, q in fp.items(): s.D[n] = ('L', n, q, 1.)
        else: s._blend_arm(t, sv, w, fp)
        return s
    def _blend_arm(s, t, b0, W, fp):
        new = {n: s.D[n] for n in b0}; C = s.D['spine_03']; par = {n: SK.names[PAR[IX[n]]] for n in b0}; res = {}
        for n in DESC[f'clavicle_{t}']:
            if n not in b0: continue
            p = par[n]; bp = b0[p] if p in b0 else C; np_ = new[p] if p in new else C; rp = res[p] if p in res else C
            a = bp.inv()*b0[n]; b = np_.inv()*new[n] if n not in fp else (R0[p]*RQ(fp[n])*R0[n].inv()); res[n] = rp*a*powr(a.inv()*b, W)
        s.D.update(res)
    @staticmethod
    def still(c, dur, frame=0, name='x', loop=False):
        c = common(c); F = int(round(dur*60))+1; return Rig(Clip(name, SK, np.repeat(c.rot[frame][None], F, 0), {k: np.repeat(v[frame][None], F, 0) for k, v in c.pos.items()}, 60, loop, {}))
    def grip_path(s, d=None):
        """where the main-hand grip is in the present pose (actor space) + keyed offset"""
        X = s.solve_pos(); i = IX['weapon_r']; h = s.D['hand_r']; g = X[:, IX['hand_r']]+(h*R0['hand_r']).apply(SK.t[i]); return g if d is None else g+s.cv(d)
    def orient(s, keys):
        """[(t, dir, edge[, 's'])] -> Rotation path"""
        tq = Track(True)
        for k in keys: tq.add(k[0], frame(k[1], k[2]), len(k) > 3)
        return tq.eval(s.ts, s.loop)
    def keep_tip_up(s, blade, lo=.03):
        """wrist lifts just enough that the blade does not go through the floor"""
        g = s.grip_path(); q = s.D['hand_r']*R0['hand_r']*RQ(SK.r[IX['weapon_r']]); d = q.apply([0, 1., 0]); lim = np.arcsin(np.clip((s.cv(lo)[:, 0]-g[:, 1])/blade, -.999, .95)); a0 = np.arcsin(np.clip(d[:, 1], -1, 1)); da = np.maximum(0, lim-a0); da = np.maximum(gf1(da, 1.5), da); ax = unit(np.cross(d, [0, 1., 0])+1e-6); s.pre(DESC['hand_r'], R.from_rotvec(ax*da[:, None])); return s
    def polar(s, keys, rel=1., yaw=None):
        """weapon path in the frame of the turning chest: keys (t, haz, rad, h, az, el, roll[, 's']). hand: azimuth, distance, height from spine_03;
        blade: azimuth, elevation; roll = where the cutting edge looks: 0 down, 90 to the left (right-to-left cut), -90 to the right, 180 up. -> (pos, Rotation)"""
        X = s.solve_pos()[:, IX['spine_03']]; f = s.D['spine_03'].apply([0, 0, 1.]); y = np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 2]))) if yaw is None else np.broadcast_to(yaw, s.F).astype(float); s.chest_yaw = y; y = y*rel
        P = curve(s.ts, [(k[0], k[1:7])+tuple(k[7:]) for k in keys], s.loop); a = np.radians(y+P[:, 0]); pos = X+np.stack([np.sin(a)*P[:, 1], P[:, 2], np.cos(a)*P[:, 1]], 1)
        q = R.from_euler('YXZ', np.stack([y+P[:, 3], -P[:, 4], P[:, 5]], 1), degrees=True)*frame((0, 0, 1.), (0, -1., 0)); return pos, q
    def feet(s, l=None, r=None):
        """set constant feet: (x, z, yaw)"""
        for t, v in (('l', l), ('r', r)):
            if v is None: continue
            q = R.from_euler('y', np.full((s.F, 1), v[2]), degrees=True); s.foot[t] = dict(p=np.tile([v[0], REST[f'foot_{t}'][1], v[1]], (s.F, 1)), q=q, ball=q, pole=q.apply([0, 0, 1.])+np.array([.25 if t == 'l' else -.25, 0, 0]))
        return s
    def lag(s, names, freq=3., zeta=.4, amt=1., drive=None):
        """spring follow-through: each named bone (with everything below it) trails its own motion like a loose joint"""
        for n in names:
            q = s.D[n]; tgt = q.as_quat(); L = 3 if s.loop else 1; seq = np.concatenate([tgt[:-1]]*(L-1)+[tgt]) if L > 1 else tgt; k = (2*np.pi*freq)**2; c = 2*zeta*2*np.pi*freq; dt = 1/s.fps/3; cur = RQ(seq[0]); w = np.zeros(3); o = np.zeros_like(seq); sq = RQ(seq); sl = list(sq)
            for f in range(len(seq)):
                for _ in range(3): w = w+(k*(sl[f]*cur.inv()).as_rotvec()-c*w)*dt; cur = R.from_rotvec(w*dt)*cur
                o[f] = cur.as_quat()
            o = o[-s.F:]
            if s.loop: o[-1] = o[0]
            d = powr(RQ(o)*q.inv(), amt); s.pre(DESC[n], d)
        return s
    # ---- feet
    def contacts(s, hy=.045, sp=.35):
        X = s.foot; o = {}
        for t in 'lr':
            b = X[t]['p']+X[t]['q'].apply(REST[f'ball_{t}']-REST[f'foot_{t}']); v = np.linalg.norm(np.gradient(b[:, [0, 2]], axis=0), axis=1)*s.fps; on = (b[:, 1] < REST[f'ball_{t}'][1]+hy)&(v < sp); iv = []; f = 0
            while f < s.F:
                if on[f]:
                    g = f
                    while g+1 < s.F and on[g+1]: g += 1
                    if g-f >= 3: iv.append((f, g))
                    f = g+1
                else: f += 1
            o[t] = iv
        return o
    def travel(s, new_rp, con=None):
        """replace root path (F,3 or (x,z) keys); foot contacts stay planted, swings are stretched"""
        new = np.asarray(new_rp, float); off = new-s.rp; con = con or s.contacts()
        for t in 'lr':
            iv = con[t]; o = off.copy()
            if iv:
                c = [off[(a+b)//2] if 0 < a and b < s.F-1 else (off[0] if a == 0 else off[-1]) for a, b in iv]; o[:iv[0][0]+1] = off[:iv[0][0]+1]+(c[0]-off[iv[0][0]])*ease(np.arange(iv[0][0]+1), 0, max(iv[0][0], 1))[:, None]
                for k, (a, b) in enumerate(iv):
                    o[a:b+1] = c[k]; e = iv[k+1][0] if k+1 < len(iv) else s.F-1; nx = c[k+1] if k+1 < len(iv) else off[-1]
                    if e > b: w = ease(np.arange(b, e+1), b, e)[:, None]; o[b:e+1] = c[k]*(1-w)+nx*w
            s.foot[t]['p'] = s.foot[t]['p']+o
        s.rp = new; return s
    def plant(s, con=None, soft=5):
        """remove residual sliding inside contacts"""
        con = con or s.contacts()
        for t in 'lr':
            p = s.foot[t]['p']; d = np.zeros_like(p)
            for a, b in con[t]: m = p[a:b+1].mean(0) if not (a == 0) else p[a]; d[a:b+1] = (m-p[a:b+1])*[1, 0, 1]
            iv = con[t]
            for k, (a, b) in enumerate(iv):
                e = iv[k+1][0] if k+1 < len(iv) else min(b+soft*2, s.F-1)
                if e > b+1: w = ease(np.arange(b, e+1), b, e)[:, None]; tgt = d[e] if k+1 < len(iv) else 0*d[0]; d[b:e+1] = d[b]*(1-w)+tgt*w
            if iv and iv[0][0] > 0: a = iv[0][0]; w = ease(np.arange(a+1), max(0, a-soft*2), a)[:, None]; d[:a+1] = d[a]*w
            s.foot[t]['p'] = p+d
        return s
    def footadd(s, t, d=None, yaw=None, pitch=None):
        f = s.foot[t]
        if d is not None: f['p'] = f['p']+s.ry.apply(s.cv(d))
        if yaw is not None: q = s.ry*R.from_euler('y', s.cv(yaw)[:, :1], degrees=True)*s.ry.inv(); f['q'] = q*f['q']; f['ball'] = q*f['ball']; f['pole'] = R.from_euler('y', s.cv(yaw)[:, :1]*.6, degrees=True).apply(f['pole'])
        if pitch is not None: a = f['q'].apply([1., 0, 0]); f['q'] = R.from_rotvec(a*np.radians(s.cv(pitch)[:, :1]))*f['q']
        return s
    def clean_foot_height(s, lo=0.):
        """no toe/heel below the floor"""
        for t in 'lr':
            f = s.foot[t]; an = f['p']; bl = an+f['q'].apply(REST[f'ball_{t}']-REST[f'foot_{t}']); hl = an+f['q'].apply([0, -REST[f'foot_{t}'][1]+.005, -.045]); need = np.maximum(0, np.maximum(REST[f'ball_{t}'][1]-.004-bl[:, 1], lo-hl[:, 1])); f['p'] = an+np.stack([0*need, gf1(need, 1.), 0*need], 1)
        return s
    def step(s, t, steps):
        """extra steps on top of the present foot path. steps: [(t0, t1, dx, dz, lift[, dyaw])]; the offset stays after each step (root-start axes)"""
        f = s.foot[t]; o = np.zeros((s.F, 3)); yw = np.zeros(s.F); pt = np.zeros(s.F)
        for a, b, dx, dz, li, *rest in steps:
            w = ease(s.ts, a, b); x = np.clip((s.ts-a)/(b-a), 0, 1); o += np.stack([dx*w, li*np.sin(np.pi*x)**1.3, dz*w], 1); pt += np.sin(np.pi*np.clip(x*1.6, 0, 1))*np.clip(li*260, 0, 28)*np.sign(1 if dz >= -.02 else .5)-np.sin(np.pi*np.clip((x-.55)/.45, 0, 1))*np.clip(li*120, 0, 14)*(dz > .1)
            if rest: yw += rest[0]*w
        f['p'] = f['p']+s.ry[0].apply(o); q = R.from_euler('y', yw[:, None], degrees=True); f['q'] = q*f['q']; f['ball'] = q*f['ball']; a = f['q'].apply([1., 0, 0]); tip = R.from_rotvec(a*np.radians(pt)[:, None]); ball = REST[f'ball_{t}']-REST[f'foot_{t}']; b0 = f['q'].apply(ball); f['q'] = tip*f['q']; up = np.maximum(0, (b0-f['q'].apply(ball)))*(pt > 0)[:, None]; f['p'] = f['p']+up*[0, 1, 0]; f['pole'] = R.from_euler('y', yw[:, None]*.6, degrees=True).apply(f['pole']); return s
    def move(s, keys):
        """root path offset keys (x, z) without touching the world feet"""
        o = s.cv(keys); s.rp = s.rp+s.ry[0].apply(np.stack([o[:, 0], np.zeros(s.F), o[:, 1]], 1)); return s
    # ---- solve
    def solve_pos(s):
        X = np.zeros((s.F, N, 3)); X[:, IX['pelvis']] = s.pp
        for i, p in enumerate(PAR):
            if p < 0 or SK.names[i] == 'pelvis': continue
            pn = SK.names[p]; d = s.D[pn]
            if isinstance(d, tuple): X[:, i] = X[:, p]; continue
            X[:, i] = X[:, p]+d.apply(REST[SK.names[i]]-REST[pn])
        return X
    def _two(s, t, kind, X, tgt, pole):
        a, b, c = (f'{n}_{t}' for n in kind); l1 = np.linalg.norm(REST[b]-REST[a]); l2 = np.linalg.norm(REST[c]-REST[b]); A = X[:, IX[a]]; d = tgt-A; L = np.linalg.norm(d, axis=1); Lc = np.clip(L, abs(l1-l2)+.02, (l1+l2)*.9985); u = d/L[:, None]
        h = unit(pole-u*np.sum(pole*u, 1)[:, None]); ca = np.clip((l1*l1+Lc*Lc-l2*l2)/(2*l1*Lc), -1, 1); B = A+u*(l1*ca)[:, None]+h*(l1*np.sqrt(1-ca*ca))[:, None]; C = A+u*Lc[:, None]; return A, B, C, h, L-Lc
    def _apply_chain(s, t, kind, X, A, B, C, h):
        """delta rotate the two bones from their present frame to the new one, keeping their roll"""
        a, b, c = (f'{n}_{t}' for n in kind); A0, B0, C0 = X[:, IX[a]], X[:, IX[b]], X[:, IX[c]];
        def fr(A, B, C, h):
            u = unit(C-A); x = np.cross(u, h)*-sg if h is not None else None; return x
        u0 = unit(C0-A0); h0 = B0-A0; h0 = h0-u0*np.sum(h0*u0, 1)[:, None]; n0 = np.linalg.norm(h0, axis=1)[:, None]; u1 = unit(C-A)
        # when the old limb was straight fall back on the bone's own hinge axis (local X)
        hx = (s.D[a]*R0[a]).apply([1., 0, 0]); hh = np.cross(u0, hx); hh = hh-u0*np.sum(hh*u0, 1)[:, None]; w = np.clip(n0/.04, 0, 1); hh = unit(hh); hh = np.where((np.sum(hh*h0, 1) < 0)[:, None], -hh, hh); h0 = unit(unit(h0)*w+hh*(1-w)); x0 = np.cross(u0, h0); x1 = np.cross(u1, h)
        for n, p0, p1, q0, q1 in ((a, A0, B0, A, B), (b, B0, C0, B, C)):
            y0, y1 = unit(p1-p0), unit(q1-q0); m0 = np.stack([x0, y0, np.cross(x0, y0)], 2); m1 = np.stack([x1, y1, np.cross(x1, y1)], 2); s.D[n] = R.from_matrix(m1)*R.from_matrix(m0).inv()*s.D[n]
    def reach(s, t, tgt, rot=None, w=1., swivel=0.):
        """arm IK: move hand_t to tgt (actor space), keep the elbow plane; rot = Rotation of the hand bone (actor space)"""
        X = s.solve_pos(); k = ('upperarm', 'lowerarm', 'hand'); a, b, c = (X[:, IX[f'{n}_{t}']] for n in k); w = np.broadcast_to(w, (s.F,)); tg = c*(1-w)[:, None]+np.asarray(tgt)*w[:, None]; hr0 = s.D[f'hand_{t}']; u = unit(c-a); pole = b-a; pole = pole-u*np.sum(pole*u, 1)[:, None]
        if np.any(swivel): pole = R.from_rotvec(unit(tg-a)*np.radians(np.broadcast_to(swivel, (s.F,)))[:, None]).apply(pole)
        A, B, C, h, ov = s._two(t, k, X, tg, pole); s._apply_chain(t, k, X, A, B, C, h); s.rep[f'reach_{t}'] = round(float(ov.max()*100), 1)
        tgq = hr0 if rot is None else R.concatenate([rot]*s.F) if rot.single else rot; nq = tgq*R0[f'hand_{t}'].inv() if rot is not None else hr0
        d = nq*hr0.inv(); s.D[f'hand_{t}'] = powr(d, w)*hr0
        for n in DESC[f'hand_{t}'][1:]:
            if not isinstance(s.D[n], tuple): s.D[n] = powr(d, w)*s.D[n]
        return s
    def ground(s):
        """put the soles exactly on the floor while they stand, never below it"""
        pp, D = s.pp.copy(), dict(s.D); c = s.clip(drop=True, verbose=False, _g=False); s.pp, s.D = pp, D; so = soles(c); md = 'wrap' if s.loop else 'nearest'; sp = {}
        for t in 'lr':
            f = s.foot[t]; h = so[t]; v = np.linalg.norm(np.gradient(f['p'][:, [0, 2]], axis=0), axis=1)*s.fps; stand = (h < .04)&((v < .5) | s.loop); o = np.where(stand, -h, np.maximum(0, -h)); o = gf1(o, 2., mode=md); o = np.maximum(o, -h) if not s.loop else o; f['p'] = f['p']+np.stack([0*o, o, 0*o], 1)
        return s
    def clip(s, name=None, drop=True, verbose=True, _g=True, **ev):
        if _g: s.ground()
        inv = s.ry.inv(); X = s.solve_pos(); k = ('thigh', 'calf', 'foot'); ank = {t: inv.apply(s.foot[t]['p']-s.rp) for t in 'lr'}; L = sum(np.linalg.norm(REST[a]-REST[b]) for a, b in (('calf_l', 'thigh_l'), ('foot_l', 'calf_l')))*.996; need = np.zeros(s.F)
        if drop and getattr(s, 'heels', False) and not getattr(s, '_heeled', False):
            from scipy.ndimage import maximum_filter1d; s._heeled = True; md = 'wrap' if s.loop else 'nearest'; an = np.radians(np.arange(0, 57, 4))
            for t in 'lr':
                f = s.foot[t]; bv = f['q'].apply(REST[f'ball_{t}']-REST[f'foot_{t}']); bl = f['p']+bv; ax = f['q'].apply([1., 0, 0]); hip = s.rp+s.ry.apply(X[:, IX[f'thigh_{t}']]); D = np.stack([np.linalg.norm(bl-R.from_rotvec(ax*a).apply(bv)-hip, axis=1) for a in an], 1); ok = D < L*.985; kk = np.where(ok.any(1), ok.argmax(1), D.argmin(1)); a = an[kk]*(np.abs(f['q'].apply([0, 0, 1.])[:, 1]) < .5); a = gf1(maximum_filter1d(a, 5, mode=md), 3, mode=md); q = R.from_rotvec(ax*a[:, None]); f['p'] = bl-q.apply(bv); f['q'] = q*f['q']; s.rep[f'heel_{t}'] = int(np.degrees(a.max()))
            ank = {t: inv.apply(s.foot[t]['p']-s.rp) for t in 'lr'}
        for t in 'lr': v = ank[t]-X[:, IX[f'thigh_{t}']]; hz = np.hypot(v[:, 0], v[:, 2]); need = np.maximum(need, -v[:, 1]-np.sqrt(np.maximum(L*L-hz*hz, .01)))
        if drop and need.max() > 0:
            from scipy.ndimage import maximum_filter1d; md = 'wrap' if s.loop else 'nearest'; dd = gf1(maximum_filter1d(np.maximum(need, 0), 9, mode=md), 3, mode=md); s.pp = s.pp-np.stack([0*dd, dd, 0*dd], 1); X = s.solve_pos()
        s.rep['pelvis_drop_cm'] = [round(float(max(need.max(), 0)*100), 1), round(float(s.ts[need.argmax()]), 2)]
        for t in 'lr':
            A, B, C, h, ov = s._two(t, k, X, ank[t], s.foot[t]['pole']); s._apply_chain(t, k, X, A, B, C, h); s.D[f'foot_{t}'] = inv*s.foot[t]['q']; s.D[f'ball_{t}'] = inv*s.foot[t]['ball']
        for n in SK.names:
            if n not in ('root',) and n.endswith('_leaf') and not isinstance(s.D[n], tuple): pass
        rot = np.repeat(SK.r[None], s.F, 0); G = {n: (s.D[n]*R0[n] if not isinstance(s.D[n], tuple) else None) for n in SK.names}; G['root'] = s.ry*R0['root']
        for i, p in enumerate(PAR):
            n = SK.names[i]
            if p < 0: rot[:, i] = G[n].as_quat(); continue
            if isinstance(s.D[n], tuple):
                _, _, q, w = s.D[n]; rot[:, i] = q; continue
            pn = SK.names[p]
            if isinstance(s.D[pn], tuple): continue
            g = s.ry*G[n] if n != 'root' else G[n]; gp = s.ry*G[pn] if pn != 'root' else G[pn]
            rot[:, i] = (gp.inv()*g).as_quat()
        pos = {'root': s.rp.copy(), 'pelvis': R0['root'].inv().apply(s.pp)}; e = dict(s.events); e.update(ev)
        c = Clip(name or s.name, SK, rot, pos, s.fps, s.loop, e)
        c.report = {**getattr(s, 'rep', {}), **qa(c)}
        if verbose: print(c.name, f'{c.length:.2f}s', json.dumps(c.report), flush=True)
        return c
def pole_path(r, keys, s0, yaw=None):
    """a polearm is steered by the hand at the butt. keys (t, lx, ly, lz, az, el, roll[, spacing][, 's']): LEFT hand from spine_03 in the frame of the chest's
    heading (x = his left, y up, z forward: the armour is .20 deep and .24 wide, so the hand needs z > .27 in front or x > .30 beside it); shaft direction az, el in
    ACTOR space (az + = to his left, 0 = at the enemy), roll = where the edge looks (0 down, 90 left, -90 right). spacing (default s0) = distance between the hands.
    the shaft clears the body while az - chest yaw stays between about -130 and -30. -> (right hand pos, Rotation, off-hand y)"""
    X = r.solve_pos()[:, IX['spine_03']]; f = r.D['spine_03'].apply([0, 0, 1.]); y = np.degrees(np.unwrap(np.arctan2(f[:, 0], f[:, 2]))) if yaw is None else np.full(r.F, float(yaw)); r.chest_yaw = y; a = np.radians(y)
    K = [(k[0], tuple(k[1:7])+((k[7],) if len(k) > 7 and k[7] != 's' else (s0,)))+(('s',) if k[-1] == 's' else ()) for k in keys]; P = curve(r.ts, K, r.loop)
    L = X+np.stack([np.cos(a)*P[:, 0]+np.sin(a)*P[:, 2], P[:, 1], -np.sin(a)*P[:, 0]+np.cos(a)*P[:, 2]], 1); q = R.from_euler('YXZ', np.stack([P[:, 3], -P[:, 4], P[:, 5]], 1), degrees=True)*frame((0, 0, 1.), (0, -1., 0)); r.rel = P[:, 3]-y
    return L+q.apply([0, 1., 0])*P[:, 6:7], q, -P[:, 6]
def splice(name, segs, lift=.07, order='lr', loop=False):
    """edit pro clips like film: segs = [(clip, [(t_new, t_src), ...]), ...]; each segment covers its own new-time range, overlaps are crossfaded
    (rotations, pelvis, root velocity) and the feet take a real step (one after the other, lifted) from pose to pose. -> Rig"""
    from scipy.interpolate import PchipInterpolator as PI
    T = segs[-1][1][-1][0]; F = int(round(T*60))+1; ts = np.arange(F)/60; W = []; P = []
    for k, (c, mp) in enumerate(segs):
        c = common(c); a = np.array(mp, float); src = PI(a[:, 0], a[:, 1])(np.clip(ts, a[0, 0], a[-1, 0])) if len(a) > 1 else np.full(F, a[0, 1]); P.append(Rig(sample(c, src*c.fps)))
    for k in range(len(segs)):
        w = np.ones(F)
        if k > 0: w = w*ease(ts, segs[k][1][0][0], segs[k-1][1][-1][0])
        W.append(w)
    r = P[0]; vel = np.diff(r.rp, axis=0); wins = []
    for k in range(1, len(P)):
        b, w = P[k], W[k]; a0, a1 = segs[k][1][0][0], segs[k-1][1][-1][0]; vb = np.diff(b.rp, axis=0); wm = ((w[1:]+w[:-1])/2)[:, None]; vel = vel*(1-wm)+vb*wm; nrp = np.vstack([r.rp[:1], r.rp[:1]+np.cumsum(vel, 0)]); off_a = nrp-r.rp; ib = int(np.searchsorted(ts, a1-1e-9)); ib = min(ib, F-1); off_b = nrp-b.rp; r.pp = r.pp*(1-w)[:, None]+b.pp*w[:, None]
        ra = {n: r.D[n] for n in SK.names}; res = {'root': r.D['root']}
        for i, p in enumerate(PAR):
            n = SK.names[i]
            if p < 0: continue
            q = SK.names[p]; la, lb = ra[q].inv()*ra[n], b.D[q].inv()*b.D[n]; res[n] = res[q]*la*powc(la.inv()*lb, w)
        r.D = res; ia = int(np.searchsorted(ts, a0-1e-9)); r.rp = nrp
        for j, t in enumerate(order):
            fa, fb = r.foot[t], b.foot[t]; pa, pb = fa['p'], fb['p']+off_b[ib]; d = a1-a0; t0, t1 = a0+j*.35*d, a1-(1-j)*.35*d; wf = ease(ts, t0, t1); dist = np.linalg.norm((pb-pa)[min((ia+ib)//2, F-1), [0, 2]]); x = np.clip((ts-t0)/(t1-t0), 0, 1); li = min(lift, dist*.6)*np.sin(np.pi*x)
            fa['p'] = pa*(1-wf)[:, None]+pb*wf[:, None]+np.stack([0*li, li*(pa[:, 1]*(1-wf)+pb[:, 1]*wf < .2), 0*li], 1)
            for key in ('q', 'ball'): fa[key] = fa[key]*powc(fa[key].inv()*fb[key], wf)
            fa['pole'] = unit(fa['pole']*(1-wf)[:, None]+fb['pole']*wf[:, None])
    r.name = name; r.loop = loop; r.rep = {}; r.events = {}; return r
def tips(c, blade):
    """(tip pos (F,3), tip speed (F))"""
    p = tip_path(c, blade); v = np.linalg.norm(np.gradient(p, axis=0), axis=1)*c.fps; return p, v
def speedline(c, blade, step=2):
    p, v = tips(c, blade); return ' '.join(f'{k/c.fps:.2f}:{v[k]:.0f}' for k in range(0, c.frames, step))
def spin(c, names=None, top=4):
    """fastest bone rotations (deg per frame): elbow flips show up here"""
    X, G = fkv(c); o = []
    for n in names or [b+t for b in ('upperarm_', 'lowerarm_', 'hand_', 'thigh_', 'calf_') for t in 'lr']+['spine_03', 'Head']:
        q = RQ(G[:, IX[n]]); w = np.degrees((q[1:]*q[:-1].inv()).magnitude()); o.append((round(float(w.max()), 1), n, round(float(w.argmax()/c.fps), 2)))
    return sorted(o, reverse=True)[:top]
def pose_gap(a, fa, b, fb):
    """how far two poses are apart: (max bone deg, bone, hand cm)"""
    A, B = common(a), common(b); fa %= A.frames; fb %= B.frames; d = np.degrees((RQ(A.rot[fa])*RQ(B.rot[fb]).inv()).magnitude()); d[0] = 0; i = int(d.argmax()); pa, pb = A.fk(fa)[0], B.fk(fb)[0]; h = np.linalg.norm((pa-pa[0])-(pb-pb[0]), axis=1); return round(float(d[i]), 1), SK.names[i], round(float(h.max()*100), 1)
def settle(c, ref, t0, frame=0, name=None):
    """ease the last part of a one-shot onto the first pose of its idle (exact match on the last frame); feet handled by caller"""
    c = common(c); ref = common(ref); w = ease(np.arange(c.frames)/c.fps, t0, c.length); r2 = np.repeat(ref.rot[frame][None], c.frames, 0); rot = (RQ(c.rot.reshape(-1, 4))*R.from_rotvec((RQ(c.rot.reshape(-1, 4)).inv()*RQ(r2.reshape(-1, 4))).as_rotvec()*np.repeat(w, N)[:, None])).as_quat().reshape(c.rot.shape); rot[:, 0] = c.rot[:, 0]
    pos = dict(c.pos); pos['pelvis'] = c.pos['pelvis']*(1-w)[:, None]+ref.pos['pelvis'][frame]*w[:, None]; o = Clip(name or c.name, SK, rot, pos, c.fps, c.loop, c.events); return o
def bridge(c, spans, t='r', lo=None):
    """[(t0, t1[, lift deg])]: the whole arm goes from its pose at t0 to its pose at t1 joint by joint (the way a real arm is raised), instead of being pulled along by the hand"""
    c = common(c); rot = c.rot.copy(); X, G = fkv(c); ch = f'spine_03'; ns = [f'clavicle_{t}', f'upperarm_{t}', f'lowerarm_{t}', f'hand_{t}']+([f'weapon_{t}'] if f'weapon_{t}' in IX else [])
    for sp in spans:
        a, b = int(round(sp[0]*c.fps)), min(int(round(sp[1]*c.fps)), c.frames-1); f = np.arange(a, b+1); x = (f-a)/(b-a); w = x*x*(3-2*x)
        for n in ns: q0, q1 = RQ(c.rot[a, IX[n]]), RQ(c.rot[b, IX[n]]); d = (q0.inv()*q1).as_rotvec(); rot[a:b+1, IX[n]] = (R.concatenate([q0]*len(f))*R.from_rotvec(np.outer(w, d))).as_quat()
        if len(sp) > 2: k = np.sin(np.pi*x)**2*np.radians(sp[2]); j = IX[f'upperarm_{t}']; pj = IX[f'clavicle_{t}']; tmp = Clip(c.name, SK, rot, c.pos, c.fps); _, G = fkv(tmp); ry = RQ(G[a:b+1, 0])*R0['root'].inv(); ax = ry.apply([0, 0, -1.] if t == 'r' else [0, 0, 1.]); P = RQ(G[a:b+1, pj]); rot[a:b+1, j] = (P.inv()*R.from_rotvec(ax*k[:, None])*P*RQ(rot[a:b+1, j])).as_quat()
    o = Clip(c.name, SK, rot, c.pos, c.fps, c.loop, c.events); o.report = getattr(c, 'report', {}); return o
def bookend(c, ref, t_in=.12, t_out=.35, frame=0):
    """first and last pose are exactly the idle's first pose (joint space, eased); feet are already there"""
    c = common(c); ref = common(ref); t = np.arange(c.frames)/c.fps; w = np.maximum(1-ease(t, 0, t_in) if t_in else 0*t, ease(t, c.length-t_out, c.length) if t_out else 0*t); q = RQ(c.rot.reshape(-1, 4)); b = RQ(np.repeat(ref.rot[frame][None], c.frames, 0).reshape(-1, 4)); o = (q*R.from_rotvec((q.inv()*b).as_rotvec()*np.repeat(w, N)[:, None])).as_quat().reshape(c.rot.shape); o[:, 0] = c.rot[:, 0]
    pos = dict(c.pos); pos['pelvis'] = c.pos['pelvis']*(1-w)[:, None]+ref.pos['pelvis'][frame]*w[:, None]; r = Clip(c.name, SK, o, pos, c.fps, c.loop, c.events); r.report = getattr(c, 'report', {}); return r
def sheet_(clips, name, **k):
    k = {**dict(n=11, size=232, views=('q', 'side')), **k}; return preview(clips, OUT+name+'.jpg', **k)

# ---------- proxies for previews until the real assets exist ----------
def _static(path, parts):
    w = Writer(); prims = []; mats = []
    for v, I, col in parts:
        n = np.zeros_like(v); T = I.reshape(-1, 3); fn = np.cross(v[T[:, 1]]-v[T[:, 0]], v[T[:, 2]]-v[T[:, 0]])
        for k in range(3): np.add.at(n, T[:, k], fn)
        prims.append(dict(attributes=dict(POSITION=w.acc(v.astype('f4'), 'VEC3', None, True), NORMAL=w.acc(unit(n).astype('f4'), 'VEC3')), indices=w.acc(I.astype('u4'), 'SCALAR'), material=len(mats))); mats.append(dict(pbrMetallicRoughness=dict(baseColorFactor=[*col, 1.])))
    w.j.update(nodes=[dict(mesh=0)], meshes=[dict(primitives=prims)], materials=mats, scenes=[dict(nodes=[0])], scene=0); w.save(path)
def _box(a, b, c0=None):
    a, b = np.asarray(a, float), np.asarray(b, float); v = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; V = []; I = []
    for f in q: o = len(V); V += [v[i] for i in f]; I += [o, o+1, o+2, o, o+2, o+3]
    return np.array(V), np.array(I)
def _poly(pts, th):
    """flat plate from an outline in the weapon XY plane"""
    p = np.asarray(pts, float); n = len(p); V = []; I = []
    for z, fl in ((th, 1), (-th, -1)):
        o = len(V); V += [[x, y, z] for x, y in p]; I += [i for k in range(1, n-1) for i in ((o, o+k, o+k+1) if fl > 0 else (o, o+k+1, o+k))]
    return np.array(V), np.array(I)
def proxies():
    d = OUT+'proxy/'; os.makedirs(d, exist_ok=True); st, wd, rd = (.6, .66, .75), (.3, .2, .12), (1., .08, .05)
    a = np.linspace(0, 2*np.pi, 25)[:-1]; disc = np.array([[-.075, .17+.31*np.cos(t), .31*np.sin(t)] for t in a]+[[-.12, .17, 0]]); I = np.array([[k, (k+1) % 24, 24] for k in range(24)]).ravel(); d2 = disc.copy(); d2[24, 0] = -.07; I2 = I.reshape(-1, 3)[:, ::-1].ravel()
    _static(d+'shield.glb', [(disc, I, (.55, .33, .18)), (d2, I2, (.25, .2, .16)), (*_box((-.15, .12, -.05), (-.1, .22, .05)), st)])
    ax = [(.02, .78), (.10, .80), (.24, .70), (.27, .86), (.25, 1.02), (.10, .94), (.02, .95)]
    _static(d+'halberd.glb', [(*_box((-.016, -.85, -.016), (.016, .8, .016)), wd), (*_poly(ax, .008), st), (*_poly([(.235, .71), (.27, .86), (.25, 1.01), (.28, .87)], .012), rd), (*_poly([(-.02, .8), (-.02, .92), (-.17, .84)], .008), st), (*_poly([(-.025, .95), (.025, .95), (0, 1.32)], .01), st), (*_box((-.03, -.12, -.03), (.03, -.08, .03)), (.7, .55, .2)), (*_box((-.022, -.87, -.022), (.022, -.8, .022)), st)])
    _static(d+'staff.glb', [(*_box((-.018, -1.0, -.018), (.018, .62, .018)), wd), (*_box((-.08, .6, -.09), (.1, .8, .09)), (.85, .82, .72)), (*_box((-.03, .74, .09), (.03, .86, .24)), (.25, .2, .2)), (*_box((-.03, .74, -.24), (.03, .86, -.09)), (.25, .2, .2)), (*_box((.09, .68, -.05), (.115, .73, .05)), (.2, 1., .3))])
def wpath(name, proxy):
    p = f'{ROOT}/game/weapons/{name}.glb'; return p if os.path.exists(p) else OUT+f'proxy/{proxy}.glb'
def redirect(r, ang, stride=1., hips=0., width=0., counter=1.):
    """turn a forward in-place gait into travel direction ang (deg, + = to own left): foot paths are rotated about their mean, hips turn part way, chest stays forward"""
    a = np.radians(ang); con = None
    for t in 'lr':
        f = r.foot[t]; m = f['p'].mean(0); d = f['p']-m; sg = 1 if t == 'l' else -1; z = d[:, 2]*stride; f['p'] = np.stack([m[0]+sg*width+d[:, 0]*.6+z*np.sin(a), f['p'][:, 1], m[2]*.6+z*np.cos(a)], 1)
        k = abs(np.sin(a))
        if k > .3: y0 = REST[f'foot_{t}'][1]; f['q'] = powr(f['q'], 1-.6*k); f['ball'] = powr(f['ball'], 1-.6*k); f['p'][:, 1] = y0+(f['p'][:, 1]-y0)*(1-.45*k)
        if hips: q = R.from_euler('y', hips, degrees=True); f['q'] = q*f['q']; f['ball'] = q*f['ball']; f['pole'] = q.apply(f['pole'])
    if hips: r.pelvis(rot=(hips, 0, 0)); r.spine((-hips*counter, 0, 0))
    return r
def loop_speed(c):
    """ground speed of an in-place loop from its stance feet: (vx, vz) m/s"""
    X, _ = fkv(c); v = []
    for t in 'lr':
        b = X[:-1, IX[f'ball_{t}']]; d = (np.roll(b, -1, 0)-b)*c.fps; h = b[:, 1]; on = (h < h.min()+.02)&(np.roll(h, -1) < h.min()+.02); v.append(d[on])
    v = np.concatenate(v); m = -np.median(v, 0); s = np.linalg.norm(v[:, [0, 2]]+m[[0, 2]], axis=1); return round(float(m[0]), 3), round(float(m[2]), 3), round(float(np.mean(s)), 3)
import view3d as _v3
if not hasattr(_v3, '_lb0'): _v3._lb0 = _v3.load_body
def _lb(p, *a, **k):
    b, s = _v3._lb0(p, *a, **k); return b, (s if 'shield_l' in s.ix else add_sockets(s.copy()))
_v3.load_body = _lb

_SOLE = {}
def soles(c):
    """lowest skinned point of each mannequin foot per frame -> dict t: (F,) metres"""
    if not _SOLE:
        body, sk = _v3.load_body(UAL2)
        for t in 'lr':
            ids = [sk.ix[f'foot_{t}'], sk.ix[f'ball_{t}']]; P, J, W = [], [], []
            for b in body: w = sum(np.where(np.isin(b['J'], ids), b['W'], 0).T); m = w > .9; P.append(b['P'][m]); J.append(np.where(b['J'][m] == ids[1], b['W'][m], 0).sum(1))
            _SOLE[t] = np.vstack(P), np.concatenate(J)
    X, G = fkv(c); o = {}
    for t in 'lr':
        P, wb = _SOLE[t]; i, j = IX[f'foot_{t}'], IX[f'ball_{t}']; A = RQ(G[:, i])*R0[f'foot_{t}'].inv(); B = RQ(G[:, j])*R0[f'ball_{t}'].inv(); a = np.einsum('fij,vj->fvi', A.as_matrix(), P-REST[f'foot_{t}'])+X[:, None, i]; b = np.einsum('fij,vj->fvi', B.as_matrix(), P-REST[f'ball_{t}'])+X[:, None, j]; o[t] = (a[..., 1]*(1-wb)+b[..., 1]*wb).min(1)
    return o
_qa0 = qa
TIP = [1.]
def qa(c, tip=None, speed=None):
    r = _qa0(c, tip or TIP[0]); s = soles(c); r.pop('min_foot_y_cm'); r['sole_cm'] = [round(float(min(s[t].min() for t in 'lr')*100), 1), round(float(max(np.minimum(s['l'], s['r']))*100), 1)]; return r

def cap_speed(c, blade, vmax=26., pw=.8, name=None, verbose=True):
    """uniformly stretch time where the tip is faster than vmax (keeps the arc, the body and the feet in sync). -> (clip, f(t_old)->t_new)"""
    T = np.arange(c.frames)/c.fps; o = c
    for _ in range(4):
        _, v = tips(o, blade)
        if v.max() < vmax*1.06: break
        s = np.maximum(1, v/vmax)**1.0; s = np.maximum(gf1(s, 1.2, mode='nearest'), 1); t2 = np.concatenate([[0], np.cumsum((s[1:]+s[:-1])/2)])/c.fps; T = np.interp(T, np.arange(o.frames)/c.fps, t2); F = int(round(T[-1]*c.fps)); T = T*(F/c.fps)/T[-1]; o = sample(c, np.interp(np.arange(F+1)/c.fps, T, np.arange(c.frames)))
    o.name = name or c.name; F = o.frames-1
    f = lambda t: round(float(np.interp(t, np.arange(c.frames)/c.fps, T*(F/c.fps)/T[-1])), 3); o.report = qa(o)
    if verbose: print(o.name, f'{o.length:.2f}s after speed cap', json.dumps(o.report), flush=True)
    return o, f

def autohit(c, blade, vmin=8., zmin=.1, ymax=2.3, near=.45, root=None):
    """windows in which the outer blade really cuts through the space in front of the actor: [[t0, t1], ...]"""
    X, G = fkv(c); i = IX['weapon_r']; ry = RQ(G[:, 0])*R0['root'].inv(); on = np.zeros(c.frames, bool)
    for k in (near, 1.):
        p = X[:, i]+RQ(G[:, i]).apply([0, blade*k, 0]); v = np.linalg.norm(np.gradient(p, axis=0), axis=1)*c.fps; a = ry.inv().apply(p-X[:, 0]); on |= (v > vmin*(.5+.5*k))&(a[:, 2] > zmin)&(p[:, 1] < ymax)
    o = []; f = 0
    while f < c.frames:
        if on[f]:
            g = f
            while g+1 < c.frames and on[min(g+1, c.frames-1)]: g += 1
            if o and f/c.fps-o[-1][1] < .05: o[-1][1] = round(g/c.fps, 3)
            elif g-f >= 2: o.append([round(f/c.fps, 3), round(g/c.fps, 3)])
            f = g+1
        else: f += 1
    return o
def finish(r, blade, vmax=26., keep=None, ext=.03, hits=True, name=None, post=None, **ev):
    """solve, cap the blade speed, carry the event times through the time warp, measure hit windows. keep = [(t0, t1)] old-time ranges in which cuts count"""
    c = r.clip(name=name, verbose=False); c = post(c) if post else c; rp = r.rep; o, f = cap_speed(c, blade, vmax, verbose=False)
    m = lambda v: f(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else [m(x) for x in v] if isinstance(v, (list, tuple)) else ({k: (m(x) if k == 't' else x) for k, x in v.items()} if isinstance(v, dict) else v)
    e = {k: ([[f(a), f(b), d] for a, b, d in v] if k == 'track' else m(v)) for k, v in ev.items()}
    if hits:
        w = autohit(o, blade); kp = [(f(a), f(b)) for a, b in keep] if keep else [(0, 99)]; w = [[max(a, k0), min(b+ext, k1), 'weapon'] for a, b in w for k0, k1 in kp if a < k1 and b > k0]; e['hit'] = [[round(a, 3), round(b, 3), n] for a, b, n in w]+e.get('hit', [])
        e.setdefault('swoosh', [round(max(a-.03, 0), 3) for a, _, _ in w])
    o.events = e; o.report = {**{k: v for k, v in rp.items()}, **o.report}; print(o.name, f'{o.length:.2f}s', json.dumps(o.report), 'EV', json.dumps(e), flush=True); return o

def _arc(a, b):
    """shortest rotation a -> b, row-wise"""
    a, b = unit(a), unit(b); x = np.cross(a, b); w = 1+np.sum(a*b, 1); return RQ(np.c_[x, np.maximum(w, 1e-6)])
def _ik2(A, B, C, T):
    """two-bone solve that keeps the bend plane -> elbow, end, d_upper, d_lower (global delta rotations)"""
    l1 = np.linalg.norm(B-A, axis=1); l2 = np.linalg.norm(C-B, axis=1); v = T-A; L = np.clip(np.linalg.norm(v, axis=1), np.abs(l1-l2)+1e-3, (l1+l2)*.9995); u = unit(v); b = B-A; b = unit(b-u*np.sum(b*u, 1)[:, None]); ca = np.clip((l1**2+L**2-l2**2)/(2*l1*L), -1, 1)
    E = A+u*(l1*ca)[:, None]+b*(l1*np.sqrt(1-ca**2))[:, None]; H = A+u*L[:, None]; da = _arc(B-A, E-A); return E, H, da, _arc(da.apply(C-B), H-E)*da
class Fit:
    """a clip made on the canonical body -> the same picture on one character's own bones: planted feet stay planted, the weapon keeps its path and its floor contact,
    the left hand stays exactly where it holds the shaft. the output is still plain local rotations on the common skeleton"""
    def __init__(s, char, weapon=None, wsc=1., two=True):
        s.two = two
        _, s.b = _v3.load_body(f'{ROOT}/game/char/{char}.glb', joints_only=True); s.P, _ = s.b.fk(); s.ms = s.P[s.b.ix['pelvis'], 1]/P0[IX['pelvis'], 1]; s.wsc = wsc; s.pts = None; d = lambda P, ix, a, b: np.linalg.norm(P[ix[a]]-P[ix[b]])
        s.sa = sum(d(s.P, s.b.ix, *k) for k in (('upperarm_r', 'lowerarm_r'), ('lowerarm_r', 'hand_r')))/sum(d(P0, IX, *k) for k in (('upperarm_r', 'lowerarm_r'), ('lowerarm_r', 'hand_r')))
        if weapon:
            from gltf_kit import Glb
            g = Glb(f'{ROOT}/game/weapons/{weapon}.glb'); V = np.concatenate([np.array(g.acc(q['attributes']['POSITION']), float) for m in g.j['meshes'] for q in m['primitives']]); s.pts = np.array([V[i] for i in {int((V@d).argmax()) for d in R.random(240, random_state=1).apply([0, 1., 0])}])
    def body(s, c, rot=None):
        F = c.frames; q = np.tile(s.b.r[None], (F, 1, 1)); src = c.rot if rot is None else rot
        for n in SK.names:
            if n in s.b.ix: q[:, s.b.ix[n]] = src[:, IX[n]]
        return fkv(Clip(c.name, s.b, q, {k: v*s.ms for k, v in c.pos.items() if k in ('root', 'pelvis')}, c.fps))
    def low(s, X, G, k): return (X[:, None]+np.einsum('fij,pj->fpi', RQ(G).as_matrix(), s.pts*k))[..., 1].min(1)
    def __call__(s, c, info=None):
        c = common(c); Xc, Gc = fkv(c); X, G = s.body(c); rot = c.rot.copy(); b = s.b.ix; g = lambda n: RQ(G[:, b[n]]); x = lambda n: X[:, b[n]]; xc = lambda n: Xc[:, IX[n]]
        def put(n0, ns, q):  # new global rotations for a chain below parent n0; the end keeps its orientation
            p = g(n0)
            for n, r in zip(ns, q): rot[:, IX[n]] = (p.inv()*r).as_quat(); p = r
        foot = lambda t: (lambda T: T-g(f'foot_{t}').apply(s.b.t[b[f'ball_{t}']]))(xc(f'ball_{t}')*s.ms+np.array([0, s.P[b[f'ball_{t}'], 1]-P0[IX[f'ball_{t}'], 1]*s.ms, 0]))
        # on his knees: the thighs differ in length, so the hips are lowered until the knees rest on the floor
        kc = (xc('calf_l')[:, 1]+xc('calf_r')[:, 1])/2; w = (1-ease(kc, .08, .24))*ease(xc('pelvis')[:, 1], .22, .31)   # not for a body that already lies on the floor
        if w.max() > 0:
            dy = np.zeros(c.frames)
            for _ in range(5): sh = np.stack([0*dy, dy, 0*dy], 1); kr = sum(_ik2(x(f'thigh_{t}')+sh, x(f'calf_{t}')+sh, x(f'foot_{t}')+sh, foot(t))[0][:, 1] for t in 'lr')/2; dy += w*(kc+.03-kr)
            dy = gf1(np.clip(dy, -.12, .12), 6., mode='nearest'); r0 = RQ(Gc[:, IX['root']]); c = Clip(c.name, SK, c.rot, {**c.pos, 'pelvis': c.pos['pelvis']+r0.inv().apply(np.stack([0*dy, dy/s.ms, 0*dy], 1))}, c.fps, c.loop, c.events); X, G = s.body(c)
        for t in 'lr':
            of = s.b.t[b[f'ball_{t}']]; T = xc(f'ball_{t}')*s.ms; T[:, 1] += s.P[b[f'ball_{t}'], 1]-P0[IX[f'ball_{t}'], 1]*s.ms; T = T-g(f'foot_{t}').apply(of); E, H, da, db = _ik2(x(f'thigh_{t}'), x(f'calf_{t}'), x(f'foot_{t}'), T); put('pelvis', (f'thigh_{t}', f'calf_{t}', f'foot_{t}'), (da*g(f'thigh_{t}'), db*g(f'calf_{t}'), g(f'foot_{t}')))
        if s.pts is not None:
            qw = g('weapon_r'); m = (x('upperarm_l')+x('upperarm_r'))/2; mc = (xc('upperarm_l')+xc('upperarm_r'))/2; W = m+(xc('weapon_r')-mc)*s.sa; lc = s.low(xc('weapon_r'), Gc[:, IX['weapon_r']], 1/s.wsc); w = 1-ease(lc, .06, .40); lr = s.low(W, G[:, b['weapon_r']], 1.); W[:, 1] += w*(np.maximum(lc, 0)*s.ms-lr); lr = lr+w*(np.maximum(lc, 0)*s.ms-lr); W[:, 1] += np.maximum(0, -lr)
            T = W-(x('weapon_r')-x('hand_r')); E, H, da, db = _ik2(x('upperarm_r'), x('lowerarm_r'), x('hand_r'), T); put('clavicle_r', ('upperarm_r', 'lowerarm_r', 'hand_r'), (da*g('upperarm_r'), db*g('lowerarm_r'), g('hand_r'))); W = H+(x('weapon_r')-x('hand_r'))
            pl = RQ(Gc[:, IX['weapon_r']]).inv().apply(xc('weapon_l')-xc('weapon_r')); on = 1-ease(np.hypot(pl[:, 0], pl[:, 2]), .035, .10); on = on*(pl[:, 1] < -.04)*(pl[:, 1] > -.95)*s.two; tg = W+qw.apply(pl*s.wsc); cur = x('weapon_l'); T = x('hand_l')+(tg-cur)*on[:, None]
            E, H, da, db = _ik2(x('upperarm_l'), x('lowerarm_l'), x('hand_l'), T); put('clavicle_l', ('upperarm_l', 'lowerarm_l', 'hand_l'), (da*g('upperarm_l'), db*g('lowerarm_l'), g('hand_l')))
        o = Clip(c.name, SK, rot, c.pos, c.fps, c.loop, c.events)
        for t in ('l' if s.pts is not None and not s.two else ''):  # a free hand never goes through the floor
            X, G = s.body(o); h = [b[n] for n in DESC[f'hand_{t}']]; up = np.maximum(0, .02-X[:, h, 1].min(1))
            if up.max() > 0:
                up = np.maximum(gf1(up, 2.), up); E, H, da, db = _ik2(x(f'upperarm_{t}'), x(f'lowerarm_{t}'), x(f'hand_{t}'), x(f'hand_{t}')+np.stack([0*up, up, 0*up], 1)); put(f'clavicle_{t}', (f'upperarm_{t}', f'lowerarm_{t}', f'hand_{t}'), (da*g(f'upperarm_{t}'), db*g(f'lowerarm_{t}'), g(f'hand_{t}')))
        for n in [f'{k}_{t}' for k in ('upperarm', 'lowerarm', 'hand') for t in 'lr']:  # a nearly straight elbow can snap round its own axis: spread anything above 40 deg/frame over its neighbours
            q = rot[:, IX[n]].copy(); q *= np.cumprod(np.r_[1., np.where(np.sum(q[1:]*q[:-1], 1) < 0, -1., 1.)])[:, None]; v = np.degrees(2*np.arccos(np.clip(np.abs(np.sum(q[1:]*q[:-1], 1)), 0, 1)))
            if v.max() > 40 and not c.loop: m = np.zeros(c.frames); m[1:][v > 40] = 1; m = gf1(np.array([m[max(0, k-5):k+6].max() for k in range(len(m))]), 2.); m[0] = m[-1] = 0; z = gf1(q, 3., axis=0, mode='nearest'); z = q*(1-m)[:, None]+z*m[:, None]; rot[:, IX[n]] = z/np.linalg.norm(z, axis=1)[:, None]
        o = Clip(c.name, SK, rot, c.pos, c.fps, c.loop, c.events)
        if info is not None:
            Y, H = s.body(o); r = dict(name=c.name)
            for t in 'lr': r['ball_'+t] = (round(float(X[:, b[f'ball_{t}'], 1].min()*100), 1), round(float(Y[:, b[f'ball_{t}'], 1].min()*100), 1)); r['knee_'+t] = (round(float(xc(f'calf_{t}')[:, 1].min()*100), 1), round(float(Y[:, b[f'calf_{t}'], 1].min()*100), 1))
            if s.pts is not None:
                q = RQ(H[:, b['weapon_r']]); a = q.inv().apply(Y[:, b['weapon_l']]-Y[:, b['weapon_r']]); q0 = RQ(G[:, b['weapon_r']]); a0 = q0.inv().apply(X[:, b['weapon_l']]-X[:, b['weapon_r']]); k = on > .99
                r['offhand_cm'] = (round(float(np.hypot(a0[k, 0], a0[k, 2]).max()*100), 1), round(float(np.linalg.norm(a-pl*s.wsc, axis=1)[k].max()*100), 1)) if k.any() else None; r['low_cm'] = tuple(round(float(v.min()*100), 1) for v in (lc, s.low(X[:, b['weapon_r']], G[:, b['weapon_r']], 1.), s.low(Y[:, b['weapon_r']], H[:, b['weapon_r']], 1.)))
            r['spin'] = (spin(c)[0], spin(o)[0]); info.append(r)
        return o
def fitter(char, weapon, wsc, two=True):
    """Fit when the character (and its weapon) exist, otherwise the canonical clip is shipped unchanged"""
    if not os.path.exists(f'{ROOT}/game/char/{char}.glb'): return None
    return Fit(char, weapon if os.path.exists(f'{ROOT}/game/weapons/{weapon}.glb') else None, wsc, two)
def strikes(c):
    """[left, right] touch-down times of a locomotion loop: the frame each foot is furthest along the direction of travel"""
    v = np.array(loop_speed(c))[:2]; v = v/max(np.linalg.norm(v), 1e-6); X, _ = fkv(c); return [float((X[:-1, IX[f'ball_{t}']][:, [0, 2]]@v).argmax()/c.fps) for t in 'lr']
def in_phase(clips, names, ref='walk'):
    """the game blends walk / run / strafes by one shared phase: start every loop at the same point of the stride (left touch-down) as the walk"""
    d = {c.name: c for c in clips}; o = []; p0 = strikes(d[ref])[0]/d[ref].length
    for c in clips:
        if c.name in names and c.name != ref:
            k = int(round((strikes(c)[0]/c.length-p0)*(c.frames-1))) % (c.frames-1); ix = (np.arange(c.frames)+k) % (c.frames-1); c = Clip(c.name, SK, c.rot[ix], {b: x[ix] for b, x in c.pos.items()}, c.fps, True, c.events)
        o.append(c)
    return o
def write_lib(lib, clips, speed, blade, extra=None, fit=None):
    """game/anim/<lib>.glb + .json (contract in docs/ANIMKIT.md)"""
    if speed: clips = in_phase(clips, speed)
    d = f'{ROOT}/game/anim/'; os.makedirs(d, exist_ok=True); save_anims(d+lib+'.glb', SK, [fit(c) for c in clips] if fit else clips); J = {}  # events and speeds are measured on the canonical body, as the runtime expects
    for c in clips:
        rp = c.pos['root']; e = {'len': round(c.length, 3), 'loop': bool(c.loop), 'root': [round(float(rp[-1, 0]-rp[0, 0]), 3), round(float(rp[-1, 2]-rp[0, 2]), 3)]}
        ev = {k: v for k, v in (c.events or {}).items() if v not in (None, [], {})}
        if c.name in speed: ev.pop('speed', 0); ev.pop('dir', 0); v = loop_speed(c); e['speed'] = round(float(np.hypot(v[0], v[1])), 2); e['steps'] = [round(x, 3) for x in strikes(c)]; e['dir'] = [round(v[0]/max(e['speed'], .01), 2), round(v[1]/max(e['speed'], .01), 2)]
        e.update(ev); e.update((extra or {}).get(c.name, {})); J[c.name] = e
    open(d+lib+'.json', 'w').write('{\n'+',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k, v in J.items())+'\n}\n'); print('wrote', d+lib, len(clips), 'clips', os.path.getsize(d+lib+'.glb')//1024, 'KB'); return J
