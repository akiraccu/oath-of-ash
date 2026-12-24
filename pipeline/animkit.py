"""Control-rig animation authoring for OATH OF ASH (numpy). You key the BODY and the WEAPON PATH; the solver finds arms/legs.
Actor space: +Z forward, +X actor's LEFT, +Y up, metres, canonical 1.82 m body (kit skeleton + sockets).
Eulers are degrees (yaw, pitch, roll): yaw + = turn to own left, pitch + = lean/look forward-down, roll + = lean toward own right (-X).
See demo at the bottom, and docs/ANIMKIT.md."""
import numpy as np, sys, os, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltf_kit import *
from scipy.interpolate import CubicHermiteSpline
SK = add_sockets(load_skeleton()); P0, Q0 = SK.fk(); IX = SK.ix; REST = {n: P0[i] for n, i in IX.items()}
RQ = lambda q: R.from_quat(q)
R0 = {n: RQ(Q0[i]) for n, i in IX.items()}
UAL = None
def ual():
    global UAL
    if UAL is None:
        import pickle; p = os.path.join(SCRATCH, 'out', 'ual_cache.pkl')
        if os.path.exists(p): UAL = pickle.load(open(p, 'rb'))
        else: UAL = all_ual_clips(); t = p+str(os.getpid()); pickle.dump(UAL, open(t, 'wb')); os.replace(t, p)
    return UAL
def ypr(e):
    y, p, r = e; return R.from_euler('y', y, degrees=True)*R.from_euler('x', p, degrees=True)*R.from_euler('z', r, degrees=True)
def unit(v): v = np.asarray(v, float); return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def frame(dir_, edge):
    """weapon orientation from blade direction and (approximate) edge direction"""
    y = unit(dir_); x = np.asarray(edge, float); x = unit(x-y*(x@y)); return R.from_matrix(np.stack([x, y, np.cross(x, y)], 1))

# ---------- timing + path splines: the ARC goes through the keys, the SPACING comes from key times ----------
def _spacing(t, stops, loop):
    t = np.asarray(t, float); n = len(t); i = np.arange(n, dtype=float); h = np.diff(t); s = 1/h; m = np.zeros(n)
    for k in range(1, n-1): m[k] = 0 if stops[k] else (h[k-1]+h[k])*3/((2*h[k]+h[k-1])/s[k-1]+(h[k]+2*h[k-1])/s[k])
    if loop and n > 2: m[0] = m[-1] = 2/(h[0]+h[-1])
    return CubicHermiteSpline(t, i, m)
class Track:
    def __init__(s, rot=False): s.k = []; s.rot = rot
    def add(s, t, v, stop=False): s.k.append((t, v, stop)); s.k.sort(key=lambda a: a[0])
    def eval(s, ts, loop=False):
        t = [a[0] for a in s.k]; n = len(t)
        if n == 1: return R.concatenate([s.k[0][1]]*len(ts)) if s.rot else np.tile(np.asarray(s.k[0][1], float), (len(ts), 1))
        u = np.clip(_spacing(t, [a[2] for a in s.k], loop)(np.clip(ts, t[0], t[-1])), 0, n-1); g = np.minimum(u.astype(int), n-2); f = u-g
        if s.rot:
            q = [a[1] for a in s.k]; d = [(q[i].inv()*q[i+1]).as_rotvec() for i in range(n-1)]
            def tan(a, b):
                la, lb = np.linalg.norm(a), np.linalg.norm(b); return np.zeros(3) if min(la, lb) < .02 else (a+b)/2*min(1, 3*min(la, lb)/max(np.linalg.norm((a+b)/2), 1e-6))
            m = [d[0]*.5 if not loop else tan(d[-1], d[0])]+[tan(d[i-1], d[i]) for i in range(1, n-1)]+[d[-1]*.5 if not loop else tan(d[-1], d[0])]
            out = []
            for gi, x in zip(g, f):
                a, b = m[gi]/3, m[gi+1]/3; mid = ((q[gi]*R.from_rotvec(a)).inv()*(q[gi+1]*R.from_rotvec(-b))).as_rotvec()
                out.append(q[gi]*R.from_rotvec(a*(1-(1-x)**3))*R.from_rotvec(mid*(3*x*x-2*x**3))*R.from_rotvec(b*x**3))
            return R.concatenate(out)
        v = np.stack([np.atleast_1d(np.asarray(a[1], float)) for a in s.k]); d = np.diff(v, axis=0); m = np.zeros_like(v)
        for i in range(1, n-1): a, b = d[i-1], d[i]; m[i] = np.where(a*b > 0, 2*a*b/np.where(a+b == 0, 1, a+b), 0)*.6+np.where(a*b > 0, (a+b)/2, 0)*.4
        if loop and n > 2: a, b = d[-1], d[0]; m[0] = m[-1] = np.where(a*b > 0, (a+b)/2, 0)
        else: m[0] = d[0]*.5; m[-1] = d[-1]*.5
        x = f[:, None]; return v[g]*(2*x**3-3*x**2+1)+m[g]*(x**3-2*x**2+x)+v[g+1]*(-2*x**3+3*x**2)+m[g+1]*(x**3-x**2)

# ---------- arm solver: elbow swivel + grip roll/tilt chosen by dynamic programming over the whole clip ----------
_SW = np.radians(np.arange(-150, 151, 12)); _RO = np.radians([-36, -18, 0, 18, 36]); _TI = np.radians([0, 16, 32])
def _arm_orient(du, df, side):
    x = np.cross(du, df); n = np.linalg.norm(x, axis=-1, keepdims=True); return x/np.maximum(n, 1e-9), n[..., 0]
def solve_arm(sh, chest, wq, wp, side, grip_y=0., slack=True, sw_bias=0., free=None):
    """sh (F,3) shoulder positions, chest list[Rotation], weapon pose wq/wp (F). free: optional (hand_pos, hand_rot) instead of a grip.
    -> elbow (F,3), wrist (F,3), hand Rotation, upper Rotation, lower Rotation, cost info"""
    F = len(sh); up, lo, hd = f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}'; l1 = np.linalg.norm(REST[lo]-REST[up]); l2 = np.linalg.norm(REST[hd]-REST[lo])
    sock = IX[f'weapon_{side}']; st, sr = SK.t[sock], RQ(SK.r[sock]); ro = _RO if slack and free is None else np.zeros(1); ti = _TI if slack and free is None else np.zeros(1)
    S = [(a, b, c) for a in _SW for b in ro for c in ti]; nS = len(S); sw = np.array([a for a, _, _ in S]); C = np.zeros((F, nS)); E = np.zeros((F, nS, 3)); W = np.zeros((F, nS, 3)); H = np.zeros((F, nS, 4)); L = np.zeros((F, nS, 4)); U = np.zeros((F, nS, 4)); inf = np.zeros((F, nS, 3))
    out = 1. if side == 'l' else -1.
    grips = [(b, c) for b in ro for c in ti]; gi = np.array([grips.index((b, c)) for _, b, c in S])
    # tilt = blade leaning toward the fingers (handshake grip), roll = hilt turning inside the fist
    loc = [(R.from_euler('y', b)*sr.inv()*R.from_rotvec([0, 0, 0])) for b, c in grips]
    for f in range(F):
        if free is None:
            hq = [wq[f]*R.from_euler('y', b)*sr.inv()*R.from_euler('x', (1 if side == 'l' else 1)*c) for b, c in grips]; gp = wp[f]+wq[f].apply([0, grip_y, 0]); hp = [gp-h.apply(st) for h in hq]
        else: hq = [free[1][f]]; hp = [free[0][f]]
        hqM = np.stack([h.as_matrix() for h in hq])[gi]; T = np.stack(hp)[gi]; d = T-sh[f]; D = np.linalg.norm(d, axis=1); reach = l1+l2
        over = np.maximum(0, D-reach*.985); Dc = np.clip(D, abs(l1-l2)+.02, reach*.985); u = d/np.maximum(D, 1e-6)[:, None]; T = sh[f]+u*Dc[:, None]
        ref = chest[f].apply(unit([out*.45, -1., -.35])); ref = ref-u*(u@ref)[:, None]; ref = unit(ref); side_v = np.cross(u, ref)
        h = ref*np.cos(sw)[:, None]+side_v*np.sin(sw)[:, None]; ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); e = sh[f]+u*(l1*ca)[:, None]+h*(l1*np.sqrt(1-ca*ca))[:, None]
        du = unit(e-sh[f]); df = unit(T-e); X, n = _arm_orient(du, df, side)
        Xp = unit(np.cross(du, -h)); w = np.clip(n/.12, 0, 1)[:, None]; X = unit(X*w+Xp*(1-w)); Zf = np.cross(X, df); M = np.stack([X, df, Zf], 2); rel = np.einsum('nji,njk->nik', M, hqM)
        q = R.from_matrix(rel).as_quat(); tw = 2*np.arctan2(q[:, 1], q[:, 3]); tw = (tw+np.pi) % (2*np.pi)-np.pi; swng = 2*np.arccos(np.clip(np.sqrt(q[:, 1]**2+q[:, 3]**2), 0, 1))
        # anatomical direction limits: flex/extend about hand Z ~ 70 deg, radial/ulnar about hand X ~ 30 deg
        ax = R.from_matrix(rel).as_matrix()[:, :, 1]; dev = np.degrees(np.arcsin(np.clip(ax[:, 2], -1, 1))); flex = np.degrees(np.arctan2(ax[:, 0], ax[:, 1]))
        chl = chest[f].inv(); el = chl.apply(e-sh[f]); behind = np.maximum(0, -el[:, 2]-.16)*6; cross = np.maximum(0, -el[:, 0]*out-.12)*5
        rr = np.array([b for _, b, _ in S]); tt = np.array([c for _, _, c in S])
        C[f] = (flex/55)**2+np.abs(flex/72)**6+(dev/30)**2+np.abs(dev/38)**6+(np.degrees(tw)/80)**2+np.abs(np.degrees(tw)/95)**6+((sw-np.radians(sw_bias))/1.25)**2*.55+(rr/.6)**2*.4+(tt/.5)**2*.25+behind+cross+over*60
        E[f] = e; W[f] = T; H[f] = R.from_matrix(hqM).as_quat(); inf[f] = np.stack([flex, dev, np.degrees(tw)], 1)
        Lr = R.from_matrix(M)*R.from_rotvec(np.outer(tw*.5, [0, 1, 0])); L[f] = Lr.as_quat(); Mu = np.stack([X, du, np.cross(X, du)], 2); U[f] = (R.from_matrix(Mu)*R.from_rotvec(np.outer(tw*.08, [0, 1, 0]))).as_quat()
    st_ = np.array(S); dS = np.abs(st_[:, None, 0]-st_[None, :, 0])*1.6+np.abs(st_[:, None, 1]-st_[None, :, 1])*1.2+np.abs(st_[:, None, 2]-st_[None, :, 2])*1.2; trans = dS**2*2.2+dS*.18
    B = np.zeros((F, nS), int); c = C[0].copy()
    for f in range(1, F): m = c[None, :]+trans; B[f] = m.argmin(1); c = m.min(1)+C[f]
    p = np.zeros(F, int); p[-1] = c.argmin()
    for f in range(F-1, 0, -1): p[f-1] = B[f][p[f]]
    # smooth the discrete choices, then re-solve exactly at the smoothed parameters
    from scipy.ndimage import gaussian_filter1d as gf
    par = gf(st_[p], 4.0, axis=0, mode='nearest'); res = []
    for f in range(F):
        a, b, ct = par[f]
        if free is None: hq = wq[f]*R.from_euler('y', b)*sr.inv()*R.from_euler('x', ct); T = wp[f]+wq[f].apply([0, grip_y, 0])-hq.apply(st)
        else: hq = free[1][f]; T = free[0][f]
        d = T-sh[f]; D = np.linalg.norm(d); Dc = np.clip(D, abs(l1-l2)+.02, (l1+l2)*.985); u = d/D; T2 = sh[f]+u*Dc
        ref = chest[f].apply(unit([out*.45, -1., -.35])); ref = unit(ref-u*(u@ref)); h = ref*np.cos(a)+np.cross(u, ref)*np.sin(a); ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); e = sh[f]+u*l1*ca+h*l1*np.sqrt(1-ca*ca)
        du, df = unit(e-sh[f]), unit(T2-e); X = np.cross(du, df); n = np.linalg.norm(X); w = min(1, n/.12); X = unit(unit(X)*w+unit(np.cross(du, -h))*(1-w)); M = R.from_matrix(np.stack([X, df, np.cross(X, df)], 1))
        rel = M.inv()*hq; q = rel.as_quat(); tw = 2*np.arctan2(q[1], q[3]); tw = (tw+np.pi) % (2*np.pi)-np.pi; ax = rel.as_matrix()[:, 1]
        res.append((e, T2, hq, R.from_matrix(np.stack([X, du, np.cross(X, du)], 1))*R.from_rotvec([0, tw*.08, 0]), M*R.from_rotvec([0, tw*.5, 0]), (np.degrees(np.arctan2(ax[0], ax[1])), np.degrees(np.arcsin(np.clip(ax[2], -1, 1))), np.degrees(tw), D-Dc)))
    return res

FINGERS = ('index', 'middle', 'ring', 'pinky', 'thumb')
def finger_pose(kind, side):
    """local rotations {bone: quat} : 'grip' (around a hilt), 'relax', 'open', 'fist'"""
    src = {'grip': ('Sword_Idle', 0, 'r'), 'fist': ('Punch_Jab', 10, 'r'), 'relax': ('Idle_Loop', 0, 'r'), 'open': ('A_TPose', 0, 'r')}[kind]; c = ual()[src[0]]; rot = c.rot[min(src[1], c.frames-1)]; o = {}
    for fn in FINGERS:
        for k in ('01', '02', '03'):
            q = rot[IX[f'{fn}_{k}_{src[2]}']]
            if side != src[2]: d = RQ(SK.r[IX[f'{fn}_{k}_{src[2]}']]).inv()*RQ(q); rv = d.as_rotvec(); q = (RQ(SK.r[IX[f'{fn}_{k}_{side}']])*R.from_rotvec([rv[0], -rv[1], -rv[2]] if False else _mir_local(fn, k, src[2], side, d))).as_quat()
            o[f'{fn}_{k}_{side}'] = q
    return o
def _mir_local(fn, k, s0, s1, d):
    S = np.diag([-1., 1, 1]); a = R0[f'{fn}_{k}_{s0}']; b = R0[f'{fn}_{k}_{s1}']; g = (a*d*a.inv()).as_matrix(); return (b.inv()*R.from_matrix(S@g@S)*b).as_rotvec()

class Act:
    """act.key(t, channel=value, ...). Any channel you never key comes from `base` (a Clip, resampled) or the rest pose.
    channels: root=(x,z,yaw) | pelvis=(dx,dy,dz) offset from standing | pelvis_rot, chest (relative to pelvis), head (relative to chest) =(yaw,pitch,roll)
      | sword=dict(pos=(x,y,z) grip centre in actor space, dir=blade direction, edge=leading edge) | lhand='grip' or dict(pos=,rot=Rotation of hand bone,fingers=)
      | rhand=dict(pos=,rot=) when no weapon path is wanted | footL/footR=(x,z,yaw,lift,pitch) in WORLD space of the clip start (pitch + = heel up)
      | clavL/clavR=(yaw,lift) extra | elbowL/elbowR=swivel bias deg (+ = elbow up/outward)
    stop=True on a key makes every channel in it come to rest there (holds, impacts)."""
    CH = ('root', 'pelvis', 'pelvis_rot', 'chest', 'head', 'footL', 'footR', 'clavL', 'clavR', 'elbowL', 'elbowR')
    def __init__(s, name, dur, fps=60, base=None, loop=False, offhand_y=-.22): s.name, s.dur, s.fps, s.base, s.loop, s.oy = name, dur, fps, base, loop, offhand_y; s.tr = {}; s.lh = []; s.events = {}; s.dense = {}
    def key(s, t, stop=False, **c):
        for k, v in c.items():
            if k == 'sword': s.tr.setdefault('sp', Track()).add(t, v['pos'], stop); s.tr.setdefault('sq', Track(True)).add(t, v['q'] if 'q' in v else frame(v['dir'], v['edge']), stop)
            elif k in ('lhand', 'rhand'):
                if v == 'grip': s.lh.append((t, 1.)); continue
                if k == 'lhand': s.lh.append((t, 0.))
                s.tr.setdefault(k[0]+'p', Track()).add(t, v['pos'], stop); s.tr.setdefault(k[0]+'q', Track(True)).add(t, v['rot'], stop)
            elif k in s.CH: s.tr.setdefault(k, Track()).add(t, np.atleast_1d(v), stop)
            else: raise KeyError(k)
        return s
    def mark(s, **ev): s.events.update(ev); return s
    def solve(s, lag=True, verbose=True):
        F = int(round(s.dur*s.fps))+1; ts = np.arange(F)/s.fps; ev = lambda k, d: s.dense[k] if k in s.dense else (s.tr[k].eval(ts, s.loop) if k in s.tr else np.tile(np.asarray(d, float), (F, 1)))
        b = s.base; bfk = None
        if b is not None: bi = np.clip(np.round(ts/max(ts[-1], 1e-6)*(b.frames-1)).astype(int) if abs(b.length-s.dur) > 2/s.fps else np.arange(F), 0, b.frames-1); bfk = [b.fk(i) for i in bi]
        root = ev('root', (0, 0, 0)); Ry = [R.from_euler('y', y, degrees=True) for y in root[:, 2]]; Rp = np.stack([root[:, 0], np.zeros(F), root[:, 1]], 1)
        if b is not None and 'root' not in s.tr and 'root' in b.pos: Rp = np.stack([bfk[f][0][0] for f in range(F)]); Ry = [RQ(bfk[f][1][0])*R0['root'].inv() for f in range(F)]
        pel = ev('pelvis', (0, 0, 0)); pr = ev('pelvis_rot', (0, 0, 0)); ch = ev('chest', (0, 0, 0)); hd = ev('head', (0, 0, 0)); N = len(SK.names); G = [[None]*N for _ in range(F)]; X = np.zeros((F, N, 3))
        has = lambda *k: any(x in s.tr or x in s.dense for x in k)
        def bd(f, n): return Ry[f].inv()*RQ(bfk[f][1][IX[n]])*R0[n].inv()       # base delta from rest, actor space
        def bp(f, n): return Ry[f].inv().apply(bfk[f][0][IX[n]]-Rp[f])
        feet = {}
        for t, k in (('l', 'footL'), ('r', 'footR')):
            if has(k): v = ev(k, 0); feet[t] = v
            elif b is None: feet[t] = np.tile([REST[f'foot_{t}'][0], REST[f'foot_{t}'][2], 0, 0, 0], (F, 1))
            else: feet[t] = None
        PD, CD, HD = [], [], []
        for f in range(F):
            A = Ry[f]; pd = ypr(pr[f]) if has('pelvis_rot') or b is None else bd(f, 'pelvis'); PD.append(pd); pp = REST['pelvis']+pel[f] if has('pelvis') or b is None else bp(f, 'pelvis')
            X[f, IX['root']] = Rp[f]; G[f][0] = A*R0['root']; i = IX['pelvis']; X[f, i] = Rp[f]+A.apply(pp); G[f][i] = A*pd*R0['pelvis']
            if has('chest') or b is None: cv = ypr(ch[f]).as_rotvec(); D = [pd*R.from_rotvec(cv*k) for k in (.28, .62, 1.)]
            else: D = [bd(f, n) for n in ('spine_01', 'spine_02', 'spine_03')]
            CD.append(D[2]); par = 'pelvis'; pdlt = pd
            for n, d in zip(('spine_01', 'spine_02', 'spine_03'), D): X[f, IX[n]] = X[f, IX[par]]+(A*pdlt).apply(REST[n]-REST[par]); G[f][IX[n]] = A*d*R0[n]; par, pdlt = n, d
            if has('head') or b is None: hv = ypr(hd[f]).as_rotvec(); hD = [D[2]*R.from_rotvec(hv*.4), D[2]*R.from_rotvec(hv)]
            else: hD = [bd(f, 'neck_01'), bd(f, 'Head')]
            HD.append(hD[1])
            for n, d in zip(('neck_01', 'Head'), hD): X[f, IX[n]] = X[f, IX[par]]+(A*pdlt).apply(REST[n]-REST[par]); G[f][IX[n]] = A*d*R0[n]; par, pdlt = n, d
        rep = {}
        # --- weapon path / hands
        W = None
        if has('sp') or has('sq'): sp = ev('sp', 0); sq = s.tr['sq'].eval(ts, s.loop) if 'sq' not in s.dense else s.dense['sq']; W = [Rp[f]+Ry[f].apply(sp[f]) for f in range(F)], [Ry[f]*sq[f] for f in range(F)]
        gw = np.interp(ts, [a for a, _ in sorted(s.lh)], [c for _, c in sorted(s.lh)]) if s.lh else np.zeros(F); gw = gw*gw*(3-2*gw)
        for t, k in (('r', 'rp'), ('l', 'lp')):
            sgn = 1 if t == 'l' else -1; mode = None
            if t == 'r' and W is not None: mode = 'grip'
            elif t == 'l' and s.lh and gw.max() > .999 and gw.min() > .999: mode = 'grip'
            elif has(k) or (t == 'l' and s.lh): mode = 'mix'
            elif b is not None: mode = 'base'
            else: mode = 'rest'
            oy = 0 if t == 'r' else s.oy
            tgt = []
            for f in range(F):
                if mode == 'grip' or (mode == 'mix' and t == 'l' and gw[f] > .5 and W is not None): tgt.append(W[0][f]+W[1][f].apply([0, oy, 0]))
                elif has(k): tgt.append(Rp[f]+Ry[f].apply(ev(k, 0)[f]) if f == 0 or True else 0)
                elif mode == 'base': tgt.append(bfk[f][0][IX[f'hand_{t}']])
                else: tgt.append(X[f, IX['spine_03']]+(Ry[f]*CD[f]).apply(R.from_euler('z', -68*sgn, degrees=True).apply(REST[f'hand_{t}']-REST[f'upperarm_{t}'])+REST[f'upperarm_{t}']-REST['spine_03']))
            cl = ev('clavL' if t == 'l' else 'clavR', (0, 0)); sh = np.zeros((F, 3)); cD = []
            for f in range(F):
                A = Ry[f]*CD[f]; c0 = X[f, IX['spine_03']]+A.apply(REST[f'clavicle_{t}']-REST['spine_03']); v = A.inv().apply(tgt[f]-c0); n = np.linalg.norm(v); el = np.degrees(np.arcsin(np.clip(v[1]/n, -1, 1))); az = np.degrees(np.arctan2(v[2], abs(v[0])+.12)); rch = np.clip((n-.45)/.25, 0, 1)
                lift = np.clip(el*.24+4, -4, 26)+cl[f][1]; pro = np.clip(az*.2*rch, -10, 20)*1+cl[f][0]; cD.append(R.from_euler('z', lift*sgn, degrees=True)*R.from_euler('y', -pro*sgn, degrees=True)); X[f, IX[f'clavicle_{t}']] = c0
            rv = np.stack([c.as_rotvec() for c in cD]); from scipy.ndimage import gaussian_filter1d as gf; rv = gf(rv, 3, axis=0, mode='wrap' if s.loop else 'nearest')
            for f in range(F):
                d = CD[f]*R.from_rotvec(rv[f]); G[f][IX[f'clavicle_{t}']] = Ry[f]*d*R0[f'clavicle_{t}']; sh[f] = X[f, IX[f'clavicle_{t}']]+(Ry[f]*d).apply(REST[f'upperarm_{t}']-REST[f'clavicle_{t}']); X[f, IX[f'upperarm_{t}']] = sh[f]
            chest = [Ry[f]*CD[f] for f in range(F)]; eb = ev('elbowL' if t == 'l' else 'elbowR', (0,)); eb = float(np.mean(eb))
            free = None
            if mode in ('base', 'rest') or (mode == 'mix' and has(k)):
                hp, hq = [], []
                hr = (s.tr[k[0]+'q'].eval(ts, s.loop) if k[0]+'q' in s.tr else None)
                for f in range(F):
                    if mode == 'base': hp.append(bfk[f][0][IX[f'hand_{t}']]); hq.append(RQ(bfk[f][1][IX[f'hand_{t}']]))
                    elif mode == 'rest': hp.append(tgt[f]); hq.append(chest[f]*R.from_euler('z', -68*sgn, degrees=True)*R0[f'hand_{t}'])
                    else: hp.append(Rp[f]+Ry[f].apply(ev(k, 0)[f]) if False else tgt[f]); hq.append(Ry[f]*hr[f])
                free = (hp, hq)
            if mode == 'grip': rs = solve_arm(sh, chest, W[1], W[0], t, oy, True, eb)
            elif mode == 'mix' and W is not None and gw.max() > 0:
                rg = solve_arm(sh, chest, W[1], W[0], t, oy, True, eb); fp = s.tr[k].eval(ts, s.loop); hp = [rg[f][1]*gw[f]+(Rp[f]+Ry[f].apply(fp[f]))*(1-gw[f]) for f in range(F)]; hq = []
                for f in range(F): a = Ry[f]*hr[f]; hq.append(a*R.from_rotvec((a.inv()*rg[f][2]).as_rotvec()*gw[f]))
                rs = solve_arm(sh, chest, None, None, t, 0, False, eb, (hp, hq))
            else: rs = solve_arm(sh, chest, None, None, t, 0, False, eb, free)
            for f in range(F): e, w_, hq_, uq, lq, inf_ = rs[f]; X[f, IX[f'lowerarm_{t}']] = e; X[f, IX[f'hand_{t}']] = w_; G[f][IX[f'hand_{t}']] = hq_; G[f][IX[f'upperarm_{t}']] = uq; G[f][IX[f'lowerarm_{t}']] = lq
            I = np.array([r[5] for r in rs]); rep[f'wrist_{t}'] = dict(flex=round(float(np.abs(I[:, 0]).max()), 1), dev=round(float(np.abs(I[:, 1]).max()), 1), twist=round(float(np.abs(I[:, 2]).max()), 1), overreach_cm=round(float(I[:, 3].max()*100), 1), worst_t=round(float(ts[np.argmax(np.abs(I[:, 0])/70+np.abs(I[:, 1])/32+np.maximum(0, I[:, 3])*10)]), 2))
            if mode == 'grip' or W is not None and t == 'r':
                for f in range(F): i = IX[f'weapon_{t}']; X[f, i] = X[f, IX[f'hand_{t}']]+G[f][IX[f'hand_{t}']].apply(SK.t[i]); G[f][i] = W[1][f]
        # --- legs
        l1 = np.linalg.norm(REST['calf_l']-REST['thigh_l']); l2 = np.linalg.norm(REST['foot_l']-REST['calf_l']); ank = {}; drop = np.zeros(F)
        for t in 'lr':
            rel_ball = REST[f'ball_{t}']-REST[f'foot_{t}']; pos, rot = [], []
            for f in range(F):
                if feet[t] is None: pos.append(bfk[f][0][IX[f'foot_{t}']]); rot.append(RQ(bfk[f][1][IX[f'foot_{t}']])*R0[f'foot_{t}'].inv()); continue
                x, z, yw, li, pi = feet[t][f]; Y = R.from_euler('y', yw, degrees=True); q = Y*R.from_euler('x', pi, degrees=True); a0 = np.array([x, REST[f'foot_{t}'][1], z])
                piv = (a0+Y.apply(rel_ball)) if pi > 0 else a0+Y.apply([0, -REST[f'foot_{t}'][1], -.05]); pos.append(piv+q.apply(Y.inv().apply(a0-piv))+np.array([0, li, 0])); rot.append(q)
            ank[t] = (pos, rot)
            for f in range(F): th = X[f, IX['pelvis']]+(Ry[f]*PD[f]).apply(REST[f'thigh_{t}']-REST['pelvis']); v = pos[f]-th; hz = np.hypot(v[0], v[2]); mx = (l1+l2)*.992; need = -v[1]-np.sqrt(max(mx*mx-hz*hz, .01)); drop[f] = max(drop[f], need)
        rep['pelvis_drop_cm'] = round(float(drop.max()*100), 1)
        if drop.max() > 0:
            from scipy.ndimage import maximum_filter1d, gaussian_filter1d as gf; dd = gf(maximum_filter1d(np.maximum(drop, 0), 7, mode='wrap' if s.loop else 'nearest'), 3, mode='wrap' if s.loop else 'nearest'); X[:, :, 1] -= 0; X[:, IX['pelvis'], 1] -= dd
            # arms/spine keep their world pose except vertical shift of the trunk (cheap and invisible for small drops)
            for n in ('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r', 'weapon_l', 'weapon_r'): X[:, IX[n], 1] -= dd
        for t in 'lr':
            pos, rot = ank[t]
            for f in range(F):
                th = X[f, IX['pelvis']]+(Ry[f]*PD[f]).apply(REST[f'thigh_{t}']-REST['pelvis']); fw = rot[f].apply([0, 0, 1.]); pf = (Ry[f]*PD[f]).apply([0, 0, 1.]); mid = (th+pos[f])/2; pole = mid+unit(unit(fw*[1, .2, 1])*.65+unit(pf*[1, .2, 1])*.35+Ry[f].apply([(.12 if t == 'l' else -.12), 0, 0]))*2
                kn, an = two_bone_ik(th, th+np.array([0, -l1, 0]), th+np.array([0, -l1-l2, 0]), pos[f], pole); du, df = unit(kn-th), unit(an-kn); x = np.cross(du, df); n = np.linalg.norm(x); xp = unit(np.cross(pole-mid, du)); x = unit(unit(x)*min(1, n/.1)+(xp if xp@unit(x) > 0 else -xp)*(1-min(1, n/.1)))
                X[f, IX[f'thigh_{t}']] = th; X[f, IX[f'calf_{t}']] = kn; X[f, IX[f'foot_{t}']] = an
                G[f][IX[f'thigh_{t}']] = R.from_matrix(np.stack([x, du, np.cross(x, du)], 1)); G[f][IX[f'calf_{t}']] = R.from_matrix(np.stack([x, df, np.cross(x, df)], 1)); G[f][IX[f'foot_{t}']] = rot[f]*R0[f'foot_{t}']
                pit = feet[t][f][4] if feet[t] is not None else None
                G[f][IX[f'ball_{t}']] = (R.from_euler('y', feet[t][f][2], degrees=True)*R0[f'ball_{t}'] if pit is not None and pit > 0 else rot[f]*R0[f'ball_{t}']) if pit is not None else RQ(bfk[f][1][IX[f'ball_{t}']])
        # --- to local
        rot = np.repeat(SK.r[None], F, 0)
        for f in range(F):
            for i, p in enumerate(SK.parent):
                if G[f][i] is None: continue
                if p < 0: rot[f, i] = G[f][i].as_quat(); continue
                if G[f][p] is None: continue
                rot[f, i] = (G[f][p].inv()*G[f][i]).as_quat()
        if b is not None:
            for n in SK.names:
                if any(n.startswith(x) for x in FINGERS): rot[:, IX[n]] = b.rot[bi][:, IX[n]] if n in b.skel.ix else rot[:, IX[n]]
        for t in 'lr':
            g = ('grip' if (t == 'r' and W is not None) or (t == 'l' and gw.max() > 0) else ('relax' if b is None else None)); 
            if g:
                fp = finger_pose(g, t); fr = finger_pose('relax', t) if g == 'grip' and t == 'l' and gw.min() < 1 else None
                for n, q in fp.items():
                    for f in range(F): rot[f, IX[n]] = q if fr is None else (RQ(fr[n])*R.from_rotvec((RQ(fr[n]).inv()*RQ(q)).as_rotvec()*gw[f])).as_quat()
        rq = R0['root'].inv(); pos = {'root': np.stack([Rp[f] for f in range(F)]), 'pelvis': np.stack([G[f][0].inv().apply(X[f, IX['pelvis']]-X[f, 0]) for f in range(F)])}
        c = Clip(s.name, SK, rot, pos, s.fps, s.loop, s.events); c.report = {**rep, **qa(c)}
        if verbose: print(s.name, json.dumps(c.report))
        return c

# ---------- clip operations ----------
def common(c):
    """any UAL clip -> skeleton with sockets"""
    if c.skel is SK: return c
    rot = np.repeat(SK.r[None], c.frames, 0)
    for n, i in c.skel.ix.items(): rot[:, IX[n]] = c.rot[:, i]
    return Clip(c.name, SK, rot, dict(c.pos), c.fps, c.loop, c.events)
def sample(c, fi):
    """sample at fractional frame indices"""
    fi = np.clip(np.asarray(fi, float), 0, c.frames-1); a = np.minimum(fi.astype(int), c.frames-2) if c.frames > 1 else fi.astype(int); x = fi-a; q = continuous(c.rot); r = q[a]*(1-x)[:, None, None]+q[np.minimum(a+1, c.frames-1)]*x[:, None, None]; r /= np.linalg.norm(r, axis=-1, keepdims=True)
    return Clip(c.name, c.skel, r, {k: v[a]*(1-x)[:, None]+v[np.minimum(a+1, c.frames-1)]*x[:, None] for k, v in c.pos.items()}, c.fps, c.loop, c.events)
def retime(c, pairs, name=None):
    """pairs [(t_new, t_src), ...] : monotone smooth time warp (anticipation, snap, hit holds)"""
    from scipy.interpolate import PchipInterpolator as PI
    a = np.array(pairs, float); T = a[-1, 0]; ts = np.arange(int(round(T*c.fps))+1)/c.fps; o = sample(c, PI(a[:, 0], a[:, 1])(ts)*c.fps); o.name = name or c.name; return o
def trim(c, t0, t1, name=None): o = sample(c, np.arange(int(round((t1-t0)*c.fps))+1)+t0*c.fps); o.name = name or c.name; return o
def mirror(c, name=None):
    S = np.diag([-1., 1, 1]); c = common(c); rot = c.rot.copy(); sw = lambda n: n[:-1]+('r' if n.endswith('_l') else 'l') if n.endswith(('_l', '_r')) else n; pos = {k: v*np.array([-1, 1, 1]) for k, v in c.pos.items()}
    for f in range(c.frames):
        _, Q = c.fk(f); M = [None]*len(SK.names)
        for n, i in IX.items(): d = (RQ(Q[i])*R0[n].inv()).as_matrix(); M[IX[sw(n)]] = R.from_matrix(S@d@S)*R0[sw(n)]
        for i, p in enumerate(SK.parent): rot[f, i] = (M[i] if p < 0 else M[p].inv()*M[i]).as_quat()
    return Clip(name or c.name+'_m', SK, rot, pos, c.fps, c.loop, c.events)
def mix(a, b, w, bones=None, name=None):
    """per-frame blend a->b with weight array/scalar w; bones = iterable to restrict (e.g. UPPER)"""
    a, b = common(a), common(b); F = a.frames; w = np.broadcast_to(np.asarray(w, float), (F,)); rot = a.rot.copy()
    for n in (bones or SK.names):
        i = IX[n]; A = RQ(a.rot[:, i]); B = RQ(b.rot[np.minimum(np.arange(F), b.frames-1), i]); rot[:, i] = (A*R.from_rotvec((A.inv()*B).as_rotvec()*w[:, None])).as_quat()
    pos = dict(a.pos)
    for k in pos:
        if (bones is None or k in bones) and k in b.pos: pos[k] = a.pos[k]*(1-w)[:, None]+b.pos[k][np.minimum(np.arange(F), b.frames-1)]*w[:, None]
    return Clip(name or a.name, SK, rot, pos, a.fps, a.loop, a.events)
UPPER = [n for n in SK.names if any(n.startswith(k) for k in ('spine', 'neck', 'Head', 'clav', 'upperarm', 'lowerarm', 'hand', 'weapon', 'shield')+FINGERS)]
def root_from_pelvis(c, axes='z', smooth=9):
    """move travel from pelvis into root motion"""
    from scipy.ndimage import gaussian_filter1d as gf; c = common(c); p = c.pos['pelvis'].copy(); r = c.pos.get('root', np.zeros((c.frames, 3))).copy(); f = -gf(p[:, 1]-p[0, 1], smooth, mode='nearest'); f -= f[0]; r[:, 2] += f; p[:, 1] += f
    if 'x' in axes: x = gf(p[:, 0]-p[0, 0], smooth, mode='nearest'); x -= x[0]; r[:, 0] += x; p[:, 0] -= x
    return Clip(c.name, SK, c.rot, {**c.pos, 'pelvis': p, 'root': r}, c.fps, c.loop, c.events)

# ---------- QA ----------
def tip_path(c, y=1.0, bone='weapon_r'):
    o = []
    for f in range(c.frames): P, Q = c.fk(f); o.append(P[c.skel.ix[bone]]+RQ(Q[c.skel.ix[bone]]).apply([0, y, 0]))
    return np.array(o)
def qa(c, tip=1.0):
    P = np.stack([c.fk(f)[0] for f in range(c.frames)]); dt = 1/c.fps; r = {}
    sl = 0
    for t in 'lr':
        a = P[:, c.skel.ix[f'ball_{t}']]; v = np.linalg.norm(np.diff(a[:, [0, 2]], axis=0), axis=1)/dt; on = (a[1:, 1] < .035)&(a[:-1, 1] < .035); sl = max(sl, float(np.sum(v[on])*dt*100))
    r['foot_slide_cm'] = round(sl, 1); r['min_foot_y_cm'] = round(float(min(P[:, c.skel.ix['ball_l'], 1].min(), P[:, c.skel.ix['ball_r'], 1].min())*100), 1)
    a = np.linalg.norm(np.diff(P, 3, axis=0), axis=2)/dt**3 if c.frames > 5 else np.zeros((1, 1)); r['max_jerk'] = int(a.max()/1000)
    if 'weapon_r' in c.skel.ix: tp = tip_path(c, tip); v = np.linalg.norm(np.diff(tp, axis=0), axis=1)/dt; k = int(v.argmax()); r['tip_peak_mps'] = round(float(v[k]), 1); r['tip_peak_t'] = round(k*dt, 2); r['edge_lead_deg'] = _edge(c, tp, k)
    r['root'] = [round(float(x), 2) for x in (P[-1, 0]-P[0, 0])[[0, 2]]]; return r
def _edge(c, tp, k):
    """angle between cutting edge and tip velocity at peak speed: 0 = edge perfectly leading, 90 = slapping with the flat"""
    k = min(max(k, 1), c.frames-2); P, Q = c.fk(k); q = RQ(Q[c.skel.ix['weapon_r']]); v = tp[k+1]-tp[k-1]; y = q.apply([0, 1, 0]); v = unit(v-y*(v@y)); e = q.apply([1, 0, 0]); return int(np.degrees(np.arccos(np.clip(e@v, -1, 1))))

# ---------- preview ----------
def preview(clips, out, blade=1.0, two_hand=0., **kw):
    """contact sheet via view3d.sheet (fast). See its docstring: char=, weapon=, off=, n=, views=('side','side_l','front','back','q','qb','top'), size=, scale="""
    from view3d import sheet
    return sheet([common(c) if c.skel is not SK and len(c.skel.names) <= 65 else c for c in clips], out, blade=blade, grip=.12+abs(two_hand), **kw)

if __name__ == '__main__':
    out = sys.argv[1]
    # demo: two-handed right-to-left horizontal cut with a greatsword
    a = Act('demo_gs_cut', 1.5, offhand_y=-.24)
    gs = dict(pos=(-.10, .98, .30), dir=(.18, .75, .62), edge=(0, -.6, .8)); fl, fr = (.13, .16, 8, 0, 0), (-.15, -.22, -38, 0, 0)
    a.key(0, pelvis=(0, -.07, 0), pelvis_rot=(-22, 4, 0), chest=(-12, 6, 0), head=(30, -4, 0), sword=gs, lhand='grip', footL=fl, footR=fr, root=(0, 0, 0))
    a.key(.42, pelvis=(-.05, -.13, -.08), pelvis_rot=(-46, 6, 3), chest=(-38, 8, 4), head=(70, -6, 0), sword=dict(pos=(-.36, 1.22, -.02), dir=(-.35, .35, -.87), edge=(-.85, .3, .3)), root=(0, 0, 0))
    a.key(.56, pelvis=(-.02, -.15, -.02), pelvis_rot=(-30, 8, 2), chest=(-40, 9, 3), head=(60, -4, 0), sword=dict(pos=(-.40, 1.18, .06), dir=(-.75, .25, -.6), edge=(-.6, .1, .8)), footL=(.13, .16, 8, .05, 0), root=(0, .1, 0))
    a.key(.68, pelvis=(.02, -.18, .10), pelvis_rot=(8, 12, 0), chest=(2, 14, 0), head=(-4, -12, 0), sword=dict(pos=(-.12, 1.04, .52), dir=(-.2, -.02, .98), edge=(.98, 0, .2)), footL=(.16, .62, 12, 0, 0))
    a.key(.80, pelvis=(.05, -.19, .12), pelvis_rot=(34, 12, -3), chest=(30, 12, -4), head=(-44, -10, 0), sword=dict(pos=(.26, 1.02, .36), dir=(.93, .1, .2), edge=(.1, 0, -.95)), root=(0, .42, 0), footR=(-.15, -.22, -38, 0, 25))
    a.key(1.0, pelvis=(.05, -.17, .10), pelvis_rot=(40, 10, -3), chest=(36, 10, -4), head=(-50, -8, 0), sword=dict(pos=(.34, 1.10, .20), dir=(.72, .35, -.6), edge=(-.5, .1, -.85)))
    a.key(1.5, pelvis=(0, -.07, 0), pelvis_rot=(-22, 4, 0), chest=(-12, 6, 0), head=(30, -4, 0), sword=gs, lhand='grip', footL=(.13, .62, 8, 0, 0), footR=(-.15, .24, -38, 0, 0), root=(0, .46, 0))
    a.key(1.22, footR=(-.15, 0, -38, .06, 15)); c = a.solve()
    preview([c], out, blade=1.35, two_hand=.24, n=10, views=('q', 'front', 'side'))
