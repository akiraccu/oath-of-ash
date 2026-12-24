"""Authoring layer of animator gskt (claymore + katana) on top of animkit.Act.
World coordinates of the clip start: hips / feet are keyed where they really are, the root motion is derived from the hips.
 hips=(x,dy,z) pelvis position (dy = offset from standing height) | pel, chest, look = (yaw,pitch,roll) ABSOLUTE in actor space (look = where the head points)
 bl/br=(x,z,yaw,lift,pitch) BALL of the foot; pitch + = heel up, pivots on the ball | sw=S(...) weapon relative to the point under the hips
 lh='grip' or dict(pos,rot) relative to the same point.
S(pos,u,phi,tilt): blade inside one cutting PLANE. u = clock angle of the side the cut comes from, seen from behind (0 = above, 90 = own right, -90 = own left,
 180 = below); phi = angle still to travel to straight ahead (+ = not there yet, - = follow-through); tilt = pitches the plane's forward axis down.
 The edge direction follows from the plane, so the edge always leads."""
from animkit import *
from scipy.ndimage import gaussian_filter1d as gf1
import animkit as AK

class Track(AK.Track):
    def add(s, t, v, stop=False): s.k = [a for a in s.k if abs(a[0]-t) > 5e-3]; super().add(t, v, stop)
    def eval(s, ts, loop=False):
        if not s.rot or len(s.k) < 2: return super().eval(ts, loop)
        t = [a[0] for a in s.k]; n = len(t); u = np.clip(AK._spacing(t, [a[2] for a in s.k], loop)(np.clip(ts, t[0], t[-1])), 0, n-1); g = np.minimum(u.astype(int), n-2); f = (u-g)[:, None]; q = R.concatenate([a[1] for a in s.k]); d = (q[:-1].inv()*q[1:]).as_rotvec()
        def tan(a, b): la, lb = np.linalg.norm(a), np.linalg.norm(b); return np.zeros(3) if min(la, lb) < .02 else (a+b)/2*min(1, 3*min(la, lb)/max(np.linalg.norm((a+b)/2), 1e-6))
        m = np.array([d[0]*.5 if not loop else tan(d[-1], d[0])]+[tan(d[i-1], d[i]) for i in range(1, n-1)]+[d[-1]*.5 if not loop else tan(d[-1], d[0])])/3; E = R.from_rotvec; mid = ((q[:-1]*E(m[:-1])).inv()*(q[1:]*E(-m[1:]))).as_rotvec()
        return q[g]*E(m[g]*(1-(1-f)**3))*E(mid[g]*(3*f*f-2*f**3))*E(m[g+1]*f**3)
def S(pos, u, phi, tilt=0., yaw=0., rollx=0., free=False):
    a, p = np.radians(u), np.radians(phi); Z = R.from_euler('YX', [yaw, tilt], degrees=True).apply([0, 0, 1.]); U = R.from_euler('YX', [yaw, tilt], degrees=True).apply([-np.sin(a), np.cos(a), 0.])
    d = np.cos(p)*Z+np.sin(p)*U; e = np.sin(p)*Z-np.cos(p)*U; q = frame(d, e)
    if rollx: q = q*R.from_euler('y', rollx, degrees=True)
    return dict(pos=pos, q=q, free=free)
def A(pos, tip, edge=None):
    """blade from the grip towards a given tip point (same space as pos)"""
    return D(pos, np.asarray(tip, float)-np.asarray(pos, float), edge)
def D(pos, dir, edge=None, free=None): return dict(pos=pos, q=frame(dir, edge if edge is not None else (.13, -.9, .41)), free=(edge is None) if free is None else free)
def inv_ypr(r): return r.as_euler('YXZ', degrees=True)
RB = {t: REST[f'ball_{t}']-REST[f'foot_{t}'] for t in 'lr'}

# ---------- fast batched math ----------
_M0 = np.stack([RQ(q).as_matrix() for q in Q0]); _T0 = SK.t; _ML = np.stack([RQ(q).as_matrix() for q in SK.r])
def EU(ax, a, deg=True): return R.from_euler(ax, np.asarray(a, float).reshape(-1, 1), degrees=deg)
mm = lambda a, b: np.einsum('...ij,...jk->...ik', a, b)
mv = lambda a, v: np.einsum('...ij,...j->...i', a, v)
tr_ = lambda a: np.swapaxes(a, -1, -2)
dot = lambda a, b: np.einsum('...i,...i->...', a, b)
def ypr_m(e): e = np.asarray(e, float); return R.from_euler('YXZ', e, degrees=True).as_matrix()
def m_ypr(m): return R.from_matrix(m).as_euler('YXZ', degrees=True)
def fk_all(c):
    """(P (F,N,3), M (F,N,3,3)) of a whole clip"""
    if getattr(c, '_fka', None) is None:
        F, N = c.frames, len(c.skel.names); L = R.from_quat(c.rot.reshape(-1, 4)).as_matrix().reshape(F, N, 3, 3); T = np.tile(c.skel.t, (F, 1, 1)); P = np.zeros((F, N, 3)); M = np.zeros((F, N, 3, 3))
        for b, v in c.pos.items(): T[:, c.skel.ix[b]] = v
        for i, p in enumerate(c.skel.parent):
            if p < 0: P[:, i] = T[:, i]; M[:, i] = L[:, i]
            else: P[:, i] = P[:, p]+mv(M[:, p], T[:, i]); M[:, i] = mm(M[:, p], L[:, i])
        c._fka = (P, M)
    return c._fka
def _qmul(a, b): ax, ay, az, aw = a; bx, by, bz, bw = b; return (aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz)
def _qrot(q, v): x, y, z, w = q; vx, vy, vz = v; tx, ty, tz = 2*(y*vz-z*vy), 2*(z*vx-x*vz), 2*(x*vy-y*vx); return (vx+w*tx+y*tz-z*ty, vy+w*ty+z*tx-x*tz, vz+w*tz+x*ty-y*tx)
def _fk(s, rot=None, t=None):
    rot = (s.r if rot is None else np.asarray(rot)); rot = (rot/np.linalg.norm(rot, axis=1, keepdims=True)).tolist(); t = np.asarray(s.t if t is None else t).tolist(); P, Q = [], []
    for i, p in enumerate(s.parent):
        if p < 0: P.append(tuple(t[i])); Q.append(tuple(rot[i]))
        else: v = _qrot(Q[p], t[i]); q = P[p]; P.append((q[0]+v[0], q[1]+v[1], q[2]+v[2])); Q.append(_qmul(Q[p], rot[i]))
    return np.array(P), np.array(Q)
Skeleton.fk = _fk      # same result as gltf_kit's, ~20x faster (this process only)

# ---------- arms (same anatomy model as animkit.solve_arm, batched; plus torso avoidance and time varying elbow bias) ----------
_SWV = np.radians(np.arange(-150, 151, 12)); _GR = {'r': [(b, c) for b in np.radians([-36, -18, 0, 18, 36]) for c in np.radians([0, 16, 32])], 'l': [(b, c) for b in np.radians([-60, -40, -20, 0, 20, 40, 60]) for c in np.radians([0, 16, 32])]}   # the pommel hand is loose: the hilt turns inside it
_SOCK = {t: (SK.t[IX[f'weapon_{t}']], RQ(SK.r[IX[f'weapon_{t}']]).as_matrix()) for t in 'lr'}
_LEN = {t: (np.linalg.norm(REST[f'lowerarm_{t}']-REST[f'upperarm_{t}']), np.linalg.norm(REST[f'hand_{t}']-REST[f'lowerarm_{t}'])) for t in 'lr'}
def _hands(W, G, side, b, c):
    """weapon orientation (...,3,3) + grip point -> hand orientation / wrist position for grip roll b, tilt c"""
    b, c = np.asarray(b), np.asarray(c); Ry = EU('y', b.ravel(), False).as_matrix().reshape(*b.shape, 3, 3); Rx = EU('x', c.ravel(), False).as_matrix().reshape(*c.shape, 3, 3); st, sr = _SOCK[side]
    H = mm(mm(mm(W, Ry), sr.T), Rx); return H, G-mv(H, st)
def _arm(sh, Ch, H, T, side, sw, bias=0., rr=0., tt=0.):
    """all args broadcast over (F,...); -> cost, elbow, wrist, X axis, du, df, info"""
    l1, l2 = _LEN[side]; out = 1. if side == 'l' else -1.; d = T-sh; D = np.linalg.norm(d, axis=-1); mx = (l1+l2)*.985; over = np.maximum(0, D-mx); Dc = np.clip(D, abs(l1-l2)+.02, mx); u = d/np.maximum(D, 1e-6)[..., None]; T2 = sh+u*Dc[..., None]
    ref = mv(Ch, unit([out*.45, -1., -.35])); ref = unit(ref-u*dot(u, ref)[..., None]); h = ref*np.cos(sw)[..., None]+np.cross(u, ref)*np.sin(sw)[..., None]; ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1)
    e = sh+u*(l1*ca)[..., None]+h*(l1*np.sqrt(1-ca*ca))[..., None]; du = unit(e-sh); df = unit(T2-e); X = np.cross(du, df); n = np.linalg.norm(X, axis=-1); w = np.clip(n/.12, 0, 1)[..., None]; X = unit(unit(X)*w+unit(np.cross(du, -h))*(1-w)); X = unit(X-df*dot(X, df)[..., None]); Z = np.cross(X, df)
    hx, hy, hz = H[..., 0], H[..., 1], H[..., 2]; tw = 2*np.arctan2(dot(X, hz)-dot(Z, hx), 1+dot(X, hx)+dot(df, hy)+dot(Z, hz)); tw = (tw+np.pi) % (2*np.pi)-np.pi
    flex = np.degrees(np.arctan2(dot(X, hy), dot(df, hy))); dev = np.degrees(np.arcsin(np.clip(dot(Z, hy), -1, 1))); td = np.degrees(tw)
    el = mv(tr_(Ch), e-sh); behind = np.maximum(0, -el[..., 2]-.16)*6; cross = np.maximum(0, -el[..., 0]*out-.12)*5
    # elbow / mid forearm must stay out of the rib cage (ellipse around the spine, chest space)
    pen = 0
    for q in (e, e*.5+T2*.5):
        l = mv(tr_(Ch), q-sh); x = (l[..., 0]+out*.192)/.16; z = (l[..., 2]-.075)/.125; pen = pen+np.maximum(0, 1-np.sqrt(x*x+z*z+1e-9))*(l[..., 1] < .06)*14
    C = (flex/55)**2+np.abs(flex/72)**6+(dev/30)**2+np.abs(dev/38)**6+(td/80)**2+np.abs(td/95)**6+((sw-np.radians(bias))/1.25)**2*.55+(rr/(.6 if side == 'r' else 1.))**2*.4+(tt/.5)**2*.25+behind+cross+over*60+pen
    return C, e, T2, X, du, df, np.stack(np.broadcast_arrays(flex, dev, td, over*100), -1)
def solve_arm2(sh, Ch, side, W=None, G=None, free=None, bias=None, loop=False, pins=()):
    """pins: [(frame, (swivel, grip roll, grip tilt) rad)] - the arm must be in exactly this posture there (seams between clips)"""
    F = len(sh); grips = _GR[side] if free is None else [(0., 0.)]; nG = len(grips); nA = len(_SWV); gb = np.array([g[0] for g in grips]); gc = np.array([g[1] for g in grips]); bias = np.zeros(F) if bias is None else bias
    if free is None: H, T = _hands(W[:, None], G[:, None], side, gb[None], gc[None])
    else: H, T = free[0][:, None], free[1][:, None]
    ex = lambda a: a[:, None]
    C = _arm(sh[:, None, None], Ch[:, None, None], ex(H), ex(T), side, _SWV[None, :, None], bias[:, None, None], gb[None, None], gc[None, None])[0]; C = np.broadcast_to(C, (F, nA, nG)).reshape(F, -1)
    st = np.array([(a, b, c) for a in _SWV for b, c in grips]); dS = np.abs(st[:, None, 0]-st[None, :, 0])*1.6+np.abs(st[:, None, 1]-st[None, :, 1])*1.2+np.abs(st[:, None, 2]-st[None, :, 2])*1.2; trn = dS**2*2.2+dS*.18
    if pins:
        C = C.copy()
        for f0, pv in pins: C[f0] = C[f0]+(((st-np.asarray(pv)*([1, 1, 1] if free is None else [1, 0, 0]))/[.12, .2, .2])**2).sum(1)*3
    if loop: C = np.concatenate([C[:-1], C[:-1], C])
    n = len(C); B = np.zeros((n, C.shape[1]), int); c = C[0].copy()
    for f in range(1, n): m = c[None, :]+trn; B[f] = m.argmin(1); c = m[np.arange(len(c)), B[f]]+C[f]
    p = np.zeros(n, int); p[-1] = c.argmin()
    for f in range(n-1, 0, -1): p[f-1] = B[f][p[f]]
    par = gf1(st[p], 4., axis=0, mode='nearest')
    if loop: par = par[F-1:2*(F-1)+1]
    for f0, pv in pins:
        w_ = np.clip(1-np.abs(np.arange(F)-f0)/min(18, (F-1)*.45), 0, 1); w_ = w_*w_*(3-2*w_); par = par+(np.asarray(pv)-par[f0])*w_[:, None]
    if free is None: H, T = _hands(W, G, side, par[:, 1], par[:, 2])
    else: H, T = free
    _, e, T2, X, du, df, inf = _arm(sh, Ch, H, T, side, par[:, 0], bias); tw = np.radians(inf[:, 2]); rt = lambda k: R.from_rotvec(np.outer(tw*k, [0, 1, 0])).as_matrix()
    U = mm(np.stack([unit(np.cross(du, np.cross(X, du))), du, unit(np.cross(X, du))], -1), rt(.08)); L = mm(np.stack([X, df, np.cross(X, df)], -1), rt(.5)); return dict(e=e, w=T2, H=H, U=U, L=L, inf=inf, par=np.degrees(par))
_EV = 4
_GRC = {'r': [(b, c) for b in np.radians([-24, 0, 24]) for c in np.radians([4, 26])], 'l': [(b, c) for b in np.radians([-45, -15, 15, 45]) for c in np.radians([4, 26])]}
def comfort(sh, Ch, side, W, G, coarse=False):
    g_ = (_GRC if coarse else _GR)[side]; sw_ = _SWV[1::2] if coarse else _SWV; gb = np.array([g[0] for g in g_]); gc = np.array([g[1] for g in g_]); H, T = _hands(W[..., None, :, :], G[..., None, :], side, np.broadcast_to(gb, W.shape[:-2]+gb.shape), np.broadcast_to(gc, W.shape[:-2]+gb.shape))
    C = _arm(sh[..., None, None, :], Ch[..., None, None, :, :], H[..., None, :, :, :], T[..., None, :, :], side, sw_[:, None], 0., gb[None], gc[None])[0]; return C.reshape(*W.shape[:-2], -1).min(-1)

class Perf:
    CH = ('hips', 'pel', 'chest', 'look', 'bl', 'br', 'root', 'clavL', 'clavR', 'elbowL', 'elbowR')
    LEAD = dict(hips=-.03, pel=-.05, chest=-.02)
    def __init__(s, name, dur, oy, loop=False, root_sigma=7): s.name, s.dur, s.oy, s.loop, s.rs = name, dur, oy, loop, root_sigma; s.tr = {}; s.lh = []; s.ev = {}; s.free = {}; s.fix = set(); s.ergo_done = False; s.ergo = 1.; s.pins = {}; s.done = None; s.settle = True
    def k(s, t, stop=False, lead=0., **c):
        """lead 0..1: how strongly hips/chest run ahead of the hands on this key (kinetic chain)"""
        for n, v in c.items():
            tt = float(np.clip(t+s.LEAD.get(n, 0)*lead, 0, s.dur))
            if n == 'par':
                if v is not None: s.pins[int(round(tt*60))] = v
                continue
            if n == 'sw':
                s.tr.setdefault('sp', Track()).add(tt, v['pos'], stop); s.tr.setdefault('sq', Track(True)).add(tt, v['q'], stop); s.free.pop(round(tt, 3), 0)
                s.fix.discard(round(tt, 3))
                if v.get('fix'): s.fix.add(round(tt, 3))
                if v.get('free'): s.free[round(tt, 3)] = 180 if v['free'] is True else v['free']
            elif n == 'lh':
                if isinstance(v, str): s.lh.append((tt, 1.))
                else: s.lh.append((tt, 0.)); s.tr.setdefault('lp', Track()).add(tt, v['pos'], stop); s.tr.setdefault('lq', Track(True)).add(tt, v['rot'], stop)
            elif n in s.CH: s.tr.setdefault(n, Track()).add(tt, np.atleast_1d(np.asarray(v, float)), stop)
            else: raise KeyError(n)
        return s
    def step(s, foot, t0, t1, to, lift=.07, frm=None, roll=28, toe=-14, back=False):
        """a real step: heel peels off, foot swings through, lands heel (or ball, back=True) first and rolls flat. frm = pose where it stands until t0."""
        a = np.array(frm, float); b = np.array(to, float); h = t1-t0; f = lambda k, w: a[k]+(b[k]-a[k])*w; T = s.tr.setdefault(foot, Track())
        T.add(t0, a); T.add(t0+h*.25, np.array([f(0, .12), f(1, .12), f(2, .1), lift*.4, max(a[4], roll)])); T.add(t0+h*.6, np.array([f(0, .7), f(1, .73), f(2, .65), lift, roll*.3]))
        T.add(t0+h*.88, np.array([f(0, .97), f(1, .985), f(2, 1), lift*.22, toe if not back else 16])); T.add(t1, b); return b
    def drag(s, foot, t0, t1, to, frm, lift=.025):
        """quick skip on the ball of the foot, heel stays up"""
        a = np.array(frm, float); b = np.array(to, float); T = s.tr.setdefault(foot, Track()); L_ = max(lift, .038); T.add(t0, a)
        for w, tr, l in ((.2, .07, .6), (.5, .53, 1.), (.8, .94, .6)): m = a+(b-a)*tr; m[3] = L_*l; m[4] = a[4]+(max(a[4], b[4])-a[4])*min(1, w*2) if w <= .5 else max(a[4], b[4])+(b[4]-max(a[4], b[4]))*(w-.5)*1.4; T.add(t0+(t1-t0)*w, m)
        T.add(t1, b); return b
    def _trunk(s, ts):
        F = len(ts); ev = lambda n, d: s.tr[n].eval(ts, s.loop) if n in s.tr else np.tile(np.asarray(d, float), (F, 1)); H = ev('hips', (0, 0, 0)); P = ypr_m(ev('pel', (0, 0, 0))); C = ypr_m(ev('chest', (0, 0, 0))); L = ypr_m(ev('look', (0, 0, 0)))
        cv = R.from_matrix(mm(tr_(P), C)).as_rotvec(); n = np.linalg.norm(cv, axis=1); s.xf = float(np.degrees(n.max())); Dl = [mm(P, R.from_rotvec(cv*k).as_matrix()) for k in (.28, .62, 1.)]
        v = R.from_matrix(mm(tr_(C), L)).as_rotvec(); n = np.degrees(np.linalg.norm(v, axis=1)); n2 = np.where(n < 45, n, 45+17*np.tanh((n-45)/17)); v = v*(n2/np.maximum(n, 1e-6))[:, None]; hD = [mm(C, R.from_rotvec(v*k).as_matrix()) for k in (.4, 1.)]
        X = {'pelvis': REST['pelvis']+H}; M = {'pelvis': P}; par = 'pelvis'
        for nm, d in zip(('spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head'), Dl+hD): X[nm] = X[par]+mv(M[par], REST[nm]-REST[par]); M[nm] = d; par = nm
        return H, X, M
    def _shoulder(s, X, M, side, tgt, ts, cl):
        sg = 1 if side == 'l' else -1; A = M['spine_03']; c0 = X['spine_03']+mv(A, REST[f'clavicle_{side}']-REST['spine_03']); v = mv(tr_(A), tgt-c0); n = np.linalg.norm(v, axis=1); el = np.degrees(np.arcsin(np.clip(v[:, 1]/n, -1, 1))); az = np.degrees(np.arctan2(v[:, 2], np.abs(v[:, 0])+.12)); rch = np.clip((n-.45)/.25, 0, 1)
        lift = np.clip(el*.24+4, -4, 28)+cl[:, 1]; pro = np.clip(az*.2*rch, -10, 20)+cl[:, 0]; rv = (EU('z', lift*sg)*EU('y', -pro*sg)).as_rotvec()
        if len(ts) > 8: rv = gf1(rv, 3, axis=0, mode='wrap' if s.loop else 'nearest')
        d = mm(A, R.from_rotvec(rv).as_matrix()); return c0, d, c0+mv(d, REST[f'upperarm_{side}']-REST[f'clavicle_{side}'])
    def _autoroll(s):
        """keys flagged free: rotate the hilt inside the plane of the hands until both wrists are comfortable; cut keys stay exact"""
        if s.ergo_done or 'sq' not in s.tr: return
        if not s.loop and s.ergo > 0 and len(s.tr['sq'].k) > 3:      # long way home: give the ergonomics pass a key to work with
            t1, t2 = s.tr['sq'].k[-2][0], s.tr['sq'].k[-1][0]
            if t2-t1 > .22:
                for w in (.4, .72): t = np.array([t1+w*(t2-t1)]); s._mid = getattr(s, '_mid', [])+[(float(t[0]), s.tr['sp'].eval(t, False)[0], s.tr['sq'].eval(t, False)[0])]
                for t, a_, b_ in s._mid: s.tr['sp'].add(t, a_); s.tr['sq'].add(t, b_)
        s.ergo_done = True; cut = {round(a[0], 3): (8 if round(a[0], 3) not in s.free else 14) for a in s.tr['sq'].k if s.free.get(round(a[0], 3), 0) < 90}
        if s.free: s._roll()
        if s.ergo > 0: s._ergo(cut)
    def _roll(s):
        K = s.tr['sq'].k; ts = np.array([a[0] for a in K]); P = np.stack([a[1] for a in s.tr['sp'].k]); Q = [a[1] for a in K]; H, X, M = s._trunk(ts); off = np.stack([H[:, 0], 0*H[:, 0], H[:, 2]], 1); gr = np.interp(ts, *zip(*sorted(s.lh))) if s.lh else np.zeros(len(ts))
        ro = np.radians(np.arange(-180, 180, 10)); n = len(ts); C = np.zeros((n, len(ro))); W = np.stack([np.stack([(q*R.from_euler('y', r)).as_matrix() for r in ro]) for q in Q]); G = P+off
        for side in 'rl':
            g = G if side == 'r' else G+mv(W[:, 0], np.array([0, s.oy, 0])); _, _, sh = s._shoulder(X, M, side, g, ts, np.zeros((n, 2))); c = comfort(np.repeat(sh[:, None], len(ro), 1), np.repeat(M['spine_03'][:, None], len(ro), 1), side, W, np.repeat(g[:, None], len(ro), 1)); C += c*(1 if side == 'r' else (gr > .5)[:, None])
        lim = np.array([s.free.get(round(t, 3), 0) for t in ts]); fr = lim > 0; C = np.where(np.abs(np.degrees(ro))[None] <= lim[:, None]+.1, C, 1e6); C[~fr, len(ro)//2] = 0; A = R.from_matrix(W.reshape(-1, 3, 3)); B = np.zeros((n, len(ro)), int); c = C[0].copy()
        for i in range(1, n):      # transition cost = real rotation of the hilt between keys, so it never spins needlessly
            E = np.einsum('aij,bij->ab', W[i], W[i-1]); an = np.degrees(np.arccos(np.clip((E-1)/2, -1, 1))); m = c[None]+(an/50)**2*.7*float(np.clip(.2/max(ts[i]-ts[i-1], .02), .5, 3)); B[i] = m.argmin(1); c = m.min(1)+C[i]
        p = [int(c.argmin())]
        for i in range(n-1, 0, -1): p.append(int(B[i][p[-1]]))
        p = p[::-1]; s.rolls = [int(np.degrees(ro[x])) if f else None for x, f in zip(p, fr)]
        for i, a in enumerate(K): K[i] = (a[0], a[1]*R.from_euler('y', ro[p[i]]), a[2])
        s.free = {}
    def _ergo(s, cut):
        """nudge hands / blade / hilt roll at every weapon key towards relaxed wrists. Small, smooth in time, cut keys may roll at most 8-14 deg, first / last / fixed keys stay."""
        import hashlib, pickle
        K = s.tr['sq'].k; ts = np.array([a[0] for a in K]); n = len(ts); PS = np.stack([np.asarray(a[1], float) for a in s.tr['sp'].k]); Q = [a[1] for a in K]; H, X, M = s._trunk(ts); gr = np.interp(ts, *zip(*sorted(s.lh))) if s.lh else np.zeros(n)
        key = hashlib.md5(repr([np.round(v, 4).tolist() for v in (ts, PS, np.stack([q.as_matrix() for q in Q]), H, M['spine_03'], M['pelvis'], gr)]+[s.oy, s.ergo, sorted(cut.items()), sorted(s.fix), _EV]).encode()).hexdigest(); cp = f'{SCRATCH}/out/anim-gskt/ergo/{key}.npy'
        if os.path.exists(cp): Z = np.load(cp)
        else:
            Z = np.zeros((n, 6)); off = np.stack([H[:, 0], 0*H[:, 0], H[:, 2]], 1); rg = np.random.default_rng(7); U = rg.normal(size=(150, 6)); U[0] = 0; mv_ = [i for i in range(1, n-1) if round(ts[i], 3) not in s.fix]; shc = s.__class__.__new__(s.__class__); shc.loop = False
            for it, sc in enumerate((1., .6, .4, .25)):
                for i in mv_:
                    st = round(ts[i], 3) in cut; z = Z[i]+U*sc*np.array([.05, .05, .05, 11, 11, 5 if st else 18]); z[:, :3] = np.clip(z[:, :3], -.10, .10); z[:, 3:5] = np.clip(z[:, 3:5], -24, 24); rl = cut.get(round(ts[i], 3), 45); z[:, 5] = np.clip(z[:, 5], -rl, rl); m = len(z)
                    W = (Q[i]*R.from_euler('XZY', z[:, 3:6], degrees=True)).as_matrix(); G = PS[i]+off[i]+z[:, :3]; c = np.zeros(m); Xi = {k: np.repeat(v[i:i+1], m, 0) for k, v in X.items()}; Mi = {k: np.repeat(v[i:i+1], m, 0) for k, v in M.items()}
                    for side in 'rl':
                        if side == 'l' and gr[i] < .5: continue
                        g = G if side == 'r' else G+W[:, :, 1]*s.oy; sh = s.__class__._shoulder(shc, Xi, Mi, side, g, [0], np.zeros((m, 2)))[2]; c += np.maximum(comfort(sh, Mi['spine_03'], side, W, g, True)-.8, 0)
                    pen = (np.linalg.norm(z[:, :3], axis=1)/.06)**2*.5+(np.linalg.norm(z[:, 3:5], axis=1)/12)**2*.5+(z[:, 5]/(12 if st else 25))**2*.4
                    if it: wa, wb = 1/(ts[i]-ts[i-1]), 1/(ts[i+1]-ts[i]); mean = (Z[i-1]*wa+Z[i+1]*wb)/(wa+wb); d = (z-mean)/np.array([.03, .03, .03, 8, 8, 12]); pen = pen+(d*d).sum(1)*float(np.clip(.06*(wa+wb)/2, .1, 1.5))*.6
                    Z[i] = z[int(np.argmin(c+pen))]
            os.makedirs(os.path.dirname(cp), exist_ok=True); np.save(cp, Z)
        s.Z = Z
        for i in range(n): s.tr['sp'].k[i] = (ts[i], PS[i]+Z[i, :3]*s.ergo, s.tr['sp'].k[i][2]); K[i] = (ts[i], Q[i]*R.from_euler('XZY', Z[i, 3:6]*s.ergo, degrees=True), K[i][2])
    def _root(s, H, ts):
        ev = lambda n, d: s.tr[n].eval(ts, s.loop)
        if 'root' in s.tr: return ev('root', 0)[:, 0]
        if s.loop: return np.zeros(len(ts))
        z = H[:, 2]-H[0, 2]; m = np.maximum.accumulate(z)
        if z[-1] < m[-1]-.008: k = int(np.nonzero(z >= m[-1]-.012)[0][-1]); m[k:] = np.maximum(np.minimum.accumulate(z[k:]), z[-1]); g = gf1(m, s.rs, mode='nearest'); w = np.linspace(0, 1, len(ts)); g = g-g[0]*(1-w)+(z[-1]-g[-1])*w; return g*(H[-1, 2]/g[-1]) if s.settle and g[-1] > .1 else g
        g = gf1(m, s.rs, mode='nearest'); w = np.linspace(0, 1, len(ts)); g = np.maximum.accumulate(g-g[0]*(1-w)+(z[-1]-g[-1])*w); return g*(H[-1, 2]/g[-1]) if s.settle and g[-1] > .1 else g      # the hips end exactly over the root, as in the idle
    def pose(s, t, par=True):
        """channel values at time t, re-based on the root motion there: the start of a chained attack"""
        s._autoroll(); ts = np.arange(int(round(s.dur*60))+1)/60; f = int(round(t*60)); rz = s._root(s.tr['hips'].eval(ts, s.loop), ts)[f]; o = {}
        for n in ('hips', 'pel', 'chest', 'look', 'bl', 'br'): o[n] = np.array(s.tr[n].eval(ts, s.loop)[f])
        if par: s.solved()
        for n in ('clavL', 'clavR'):
            if n in s.tr: o[n] = np.array(s.tr[n].eval(ts, s.loop)[f])
        o['hips'][2] -= rz; o['bl'][1] -= rz; o['br'][1] -= rz; o['sw'] = dict(pos=s.tr['sp'].eval(ts, s.loop)[f], q=s.tr['sq'].eval(ts, s.loop)[f])
        if par: i = s.solved().perf.info; o['par'] = {k: np.radians(i[k]['par'][f]) for k in 'rl'}
        return o
    def solved(s):
        if s.done is None: s.done = s.build()
        return s.done
    def build(s):
        if not s.loop and s.dur > .7:      # shoulders: set of the stance at the seams, free in between
            for n in ('clavL', 'clavR'):
                if n in s.tr and len(s.tr[n].k) <= 2: s.k(.24, **{n: (0, 0)}); s.k(s.dur-.30, **{n: (0, 0)})
        s._autoroll(); F = int(round(s.dur*60))+1; ts = np.arange(F)/60; ev = lambda n, d: s.tr[n].eval(ts, s.loop) if n in s.tr else np.tile(np.asarray(d, float), (F, 1)); H, X, M = s._trunk(ts); md = 'wrap' if s.loop else 'nearest'
        rz = s._root(H, ts)
        # legs first (pelvis may have to come down to reach)
        l1 = np.linalg.norm(REST['calf_l']-REST['thigh_l']); l2 = np.linalg.norm(REST['foot_l']-REST['calf_l']); ank = {}; drop = np.zeros(F); G = {}
        for t in 'lr':
            v = ev('bl' if t == 'l' else 'br', 0).copy(); v[:, 3] = np.maximum(v[:, 3], 0); Y = EU('y', v[:, 2]).as_matrix(); q = mm(Y, EU('x', v[:, 4]).as_matrix()); rel = RB[t]; a0 = np.stack([v[:, 0], np.full(F, REST[f'foot_{t}'][1]), v[:, 1]], 1)-mv(Y, rel)*[1, 0, 1]
            hl = np.array([0, -REST[f'foot_{t}'][1], -.05]); up = v[:, 4] > 0; pv = np.where(up[:, None], a0+mv(Y, rel), a0+mv(Y, hl)); loc = np.where(up[:, None], -rel, -hl); pos = pv+mv(q, loc)+np.stack([0*v[:, 3], v[:, 3], 0*v[:, 3]], 1); ank[t] = (pos, q, Y, up)
            th = X['pelvis']+mv(M['pelvis'], REST[f'thigh_{t}']-REST['pelvis']); d = pos-th; mx = (l1+l2)*.994; nd = -d[:, 1]-np.sqrt(np.maximum(mx*mx-d[:, 0]**2-d[:, 2]**2, .01)); drop = np.maximum(drop, np.where(v[:, 3] < .010, nd, 0))      # only planted feet hold the pelvis down
        s.drop = float(drop.max()*100)
        if drop.max() > 0:
            from scipy.ndimage import maximum_filter1d; dd = gf1(maximum_filter1d(np.maximum(drop, 0), 7, mode=md), 3, mode=md)
            for n in X: X[n] = X[n]-dd[:, None]*[0, 1, 0]
        s.knee = {}
        for t in 'lr':
            pos, q, Y, up = ank[t]; th = X['pelvis']+mv(M['pelvis'], REST[f'thigh_{t}']-REST['pelvis']); fw = unit(q[:, :, 2]*[1, .2, 1]); pf = unit(M['pelvis'][:, :, 2]*[1, .2, 1]); d = pos-th; D_ = np.linalg.norm(d, axis=1); Lc = np.clip(D_, abs(l1-l2)+1e-4, (l1+l2)*.9995); u = d/D_[:, None]
            pole = unit(fw*.65+pf*.35+np.array([(.12 if t == 'l' else -.12), 0, 0])); h = unit(pole-u*dot(u, pole)[:, None]); ca = np.clip((l1*l1+Lc*Lc-l2*l2)/(2*l1*Lc), -1, 1); kn = th+u*(l1*ca)[:, None]+h*(l1*np.sqrt(1-ca*ca))[:, None]; an = th+u*Lc[:, None]
            du, df = unit(kn-th), unit(an-kn); x = np.cross(du, df); n = np.linalg.norm(x, axis=1); xp = unit(np.cross(h, du)); w = np.minimum(1, n/.1)[:, None]; x = unit(x)*w+np.where(dot(xp, x)[:, None] >= 0, xp, -xp)*(1-w); x1 = unit(x-du*dot(x, du)[:, None]); x2 = unit(x-df*dot(x, df)[:, None])
            X[f'thigh_{t}'], X[f'calf_{t}'], X[f'foot_{t}'] = th, kn, an; G[f'thigh_{t}'] = np.stack([x1, du, np.cross(x1, du)], -1); G[f'calf_{t}'] = np.stack([x2, df, np.cross(x2, df)], -1); G[f'foot_{t}'] = mm(q, _M0[IX[f'foot_{t}']]); G[f'ball_{t}'] = mm(np.where(up[:, None, None], Y, q), _M0[IX[f'ball_{t}']]); s.knee[t] = np.degrees(np.arccos(np.clip(dot(du, df), -1, 1)))
        off = np.stack([H[:, 0], 0*rz, H[:, 2]], 1); dy = X['pelvis'][:, 1]-REST['pelvis'][1]-H[:, 1]
        # weapon + arms
        Wm = None; info = {}
        if 'sp' in s.tr: sp = ev('sp', 0)+off; sp[:, 1] += dy; Wm = s.tr['sq'].eval(ts, s.loop).as_matrix()
        gw = np.interp(ts, *zip(*sorted(s.lh))) if s.lh else np.zeros(F); gw = gw*gw*(3-2*gw); wp = None; s.gw = gw
        for t in 'rl':
            cl = ev('clavL' if t == 'l' else 'clavR', (0, 0)); eb = ev('elbowL' if t == 'l' else 'elbowR', (0,))[:, 0]; grip = sp if t == 'r' and Wm is not None else (wp+mv(Wm, np.array([0, s.oy, 0])) if Wm is not None else None)
            if t == 'l' and 'lp' in s.tr: fp = ev('lp', 0)+off; fp[:, 1] += dy; fq = s.tr['lq'].eval(ts, s.loop); tgt = grip*gw[:, None]+fp*(1-gw)[:, None] if grip is not None else fp
            else: tgt = grip
            pn = [(f, v[t]) for f, v in s.pins.items()]
            c0, cd, sh = s._shoulder(X, M, t, tgt, ts, cl); X[f'clavicle_{t}'] = c0; G[f'clavicle_{t}'] = mm(cd, _M0[IX[f'clavicle_{t}']]); X[f'upperarm_{t}'] = sh; Ch = M['spine_03']
            if t == 'r' or 'lp' not in s.tr: r = solve_arm2(sh, Ch, t, Wm, grip, bias=eb, loop=s.loop, pins=pn)
            else:
                Hh, Tt = fq.as_matrix(), fp
                if gw.max() > 0: g = solve_arm2(sh, Ch, t, Wm, grip, bias=eb, loop=s.loop, pins=pn); a = fq; Hh = (a*R.from_rotvec((a.inv()*R.from_matrix(g['H'])).as_rotvec()*gw[:, None])).as_matrix(); Tt = g['w']*gw[:, None]+fp*(1-gw)[:, None]
                r = solve_arm2(sh, Ch, t, free=(Hh, Tt), bias=eb, loop=s.loop, pins=pn)
            info[t] = r; X[f'lowerarm_{t}'], X[f'hand_{t}'] = r['e'], r['w']; G[f'upperarm_{t}'], G[f'lowerarm_{t}'], G[f'hand_{t}'] = r['U'], r['L'], r['H']
            if t == 'r' and Wm is not None: wp = r['w']+mv(r['H'], _SOCK['r'][0]); G['weapon_r'] = Wm
        s.info = info
        for n in ('pelvis', 'spine_01', 'spine_02', 'spine_03', 'neck_01', 'Head'): G[n] = mm(M[n], _M0[IX[n]])
        rot = np.repeat(SK.r[None], F, 0); G['root'] = np.tile(_M0[0], (F, 1, 1))
        for i, p in enumerate(SK.parent):
            n = SK.names[i]
            if n in G and p >= 0: rot[:, i] = R.from_matrix(mm(tr_(G[SK.names[p]]), G[n])).as_quat()
        for t in 'lr':
            fp = finger_pose('grip', t); fr = finger_pose('relax', t) if t == 'l' and gw.min() < 1 else None
            for n, q in fp.items(): rot[:, IX[n]] = q if fr is None else (RQ(fr[n])*R.from_rotvec(np.outer(gw, (RQ(fr[n]).inv()*RQ(q)).as_rotvec()))).as_quat()
        root = np.stack([0*rz, 0*rz, rz], 1); c = Clip(s.name, SK, rot, dict(root=root, pelvis=mv(tr_(G['root']), X['pelvis']-root)), 60, s.loop, dict(s.ev)); c.perf = s; c.report = report(c); return c
def report(c):
    s = c.perf; r = {}
    for t in 'rl':
        i = s.info[t]['inf']; ts = np.arange(len(i))/60; j = np.abs(i); r['wrist_'+t] = dict(flex=round(float(j[:, 0].max()), 1), dev=round(float(j[:, 1].max()), 1), twist=round(float(j[:, 2].max()), 1), overreach_cm=round(float(i[:, 3].max()), 1), worst_t=round(float(ts[np.argmax(j[:, 0]/70+j[:, 1]/32+j[:, 3]/10)]), 2))
    r['pelvis_drop_cm'] = round(s.drop, 1); P, M = fk_all(c); r['min_foot_y_cm'] = round(float(min(P[:, IX['ball_l'], 1].min(), P[:, IX['ball_r'], 1].min())*100), 1); r['root'] = [0., round(float(c.pos['root'][-1, 2]), 2)]
    j = np.linalg.norm(np.diff(P, 3, axis=0), axis=2)*216; r['max_jerk'] = int(j.max()); return r

# ---------- extra QA ----------
_CAPS = [('head', 'Head', None, .125, (0, .09, .02)), ('torso', 'pelvis', 'neck_01', .15, None), ('thigh_l', 'thigh_l', 'calf_l', .085, None), ('thigh_r', 'thigh_r', 'calf_r', .085, None), ('calf_l', 'calf_l', 'foot_l', .06, None), ('calf_r', 'calf_r', 'foot_r', .06, None),
         ('uarm_l', 'upperarm_l', 'lowerarm_l', .055, None), ('uarm_r', 'upperarm_r', 'lowerarm_r', .055, None)]
def seg_seg(p1, q1, p2, q2):
    s = np.linspace(0, 1, 24)[:, None]; a = p1+(q1-p1)*s; b = p2+(q2-p2)*s; return float(np.sqrt(((a[:, None]-b[None])**2).sum(-1)).min())
_MASS = [('pelvis', 'spine_02', .5, .22), ('spine_02', 'neck_01', .5, .26), ('Head', 'Head', 0, .08), ('upperarm_l', 'lowerarm_l', .45, .028), ('upperarm_r', 'lowerarm_r', .45, .028), ('lowerarm_l', 'hand_l', .6, .022), ('lowerarm_r', 'hand_r', .6, .022),
         ('thigh_l', 'calf_l', .43, .1), ('thigh_r', 'calf_r', .43, .1), ('calf_l', 'foot_l', .45, .06), ('calf_r', 'foot_r', .45, .06)]
def analyse(c, tip, wkg=0., pommel=-.3, oy=-.24):
    P, M = fk_all(c); F = c.frames; Wm = M[:, IX['weapon_r']]; W = R.from_matrix(Wm); O = P[:, IX['weapon_r']]; T = O+W.apply([0, tip, 0]); r = {}
    v = np.r_[0, np.linalg.norm(np.diff(T, axis=0), axis=1)*60]; hv = np.r_[0, np.linalg.norm(np.diff(O, axis=0), axis=1)*60]
    B_ = lambda n: mm(M[:, IX[n]], _M0[IX[n]].T); yaw = lambda n: np.unwrap(np.arctan2(B_(n)[:, 0, 2], B_(n)[:, 2, 2])); wv = lambda n: np.r_[0, np.abs(np.diff(gf1(yaw(n), 1.5)))*60]
    k = int(v.argmax()); lo, hi = max(0, k-20), min(F, k+8); r['tip'] = v; r['hand'] = hv; r['peak'] = dict(hips=round((lo+int(wv('pelvis')[lo:hi].argmax()))/60, 2), chest=round((lo+int(wv('spine_03')[lo:hi].argmax()))/60, 2), hand=round((lo+int(hv[lo:hi].argmax()))/60, 2), tip=round(k/60, 2), tip_mps=round(float(v[k]), 1), hand_mps=round(float(hv[lo:hi].max()), 1))
    best = {}; hd = B_('Head'); sg = np.linspace(0, 1, 22)[:, None]
    for nm, a, b, rad, off in _CAPS:
        A = P[:, IX[a]]+(mv(hd, np.array([0, .06, .02])) if nm == 'head' else 0); B = P[:, IX[b]] if b else A+[0, .05, 0]
        for w, y0, y1 in (('blade', .1, tip), ('pommel', pommel, -.06)):
            if nm.startswith('uarm') and w == 'pommel': continue
            a1, b1 = O+Wm[:, :, 1]*y0, O+Wm[:, :, 1]*y1; X1 = a1[:, None]+(b1-a1)[:, None]*sg; X2 = A[:, None]+(B-A)[:, None]*sg; g = np.sqrt(((X1[:, :, None]-X2[:, None])**2).sum(-1)).min((1, 2))-rad; f = int(g.argmin()); best[w, nm] = (round(float(g[f]), 3), round(f/60, 2))
    r['clear'] = {f'{a}-{b}': v_ for (a, b), v_ in best.items() if v_[0] < .03}
    ty = T[:, 1]; r['tip_min_y'] = (round(float(ty.min()), 3), round(int(ty.argmin())/60, 2))
    # balance: ground projection of the centre of mass against the feet (outside distance, cm)
    com = np.zeros((F, 3)); m = 0
    for a, b, w, ms in _MASS: com += (P[:, IX[a]]*(1-w)+P[:, IX[b]]*w)*ms; m += ms
    com = (com+ (O+W.apply([0, tip*.12, 0]))*wkg/80)/(m+wkg/80); bal = []
    from scipy.spatial import ConvexHull
    for f in range(F):
        pts = []
        for t in 'lr':
            if P[f, IX[f'ball_{t}'], 1] < .06: b = P[f, IX[f'ball_{t}']]; h = P[f, IX[f'foot_{t}']]; d = unit((b-h)*[1, 0, 1]); s_ = np.array([d[2], 0, -d[0]])*.045; pts += [b+d*.08+s_, b+d*.08-s_]+([h-d*.05+s_, h-d*.05-s_] if h[1] < .15 else [])
        if not pts: bal.append(np.nan); continue
        if len(pts) < 3: bal.append(float(np.linalg.norm(np.mean(pts, 0)[[0, 2]]-com[f, [0, 2]])*100)); continue
        p2 = np.array(pts)[:, [0, 2]]; hu = ConvexHull(p2); bal.append(float((hu.equations[:, :2]@com[f, [0, 2]]+hu.equations[:, 2]).max()*100))
    r['bal'] = np.array(bal); r['com'] = com
    gl = O+W.apply([0, oy, 0]); lh = P[:, IX['hand_l']]+mv(M[:, IX['hand_l']], SK.t[IX['weapon_l']]); r['lh_gap'] = np.linalg.norm(gl-lh, axis=1)*100*(c.perf.gw > .99); v_ = T[min(k+1, F-1)]-T[max(k-1, 0)]; y_ = Wm[k, :, 1]; v_ = unit(v_-y_*(v_@y_)); r['edge'] = int(np.degrees(np.arccos(np.clip(Wm[k, :, 0]@v_, -1, 1)))); tv = np.gradient(T, axis=0); tv = unit(tv-Wm[:, :, 1]*dot(tv, Wm[:, :, 1])[:, None]); el = np.degrees(np.arccos(np.clip(dot(Wm[:, :, 0], tv), -1, 1))); fast = (v > .6*v[k])&(np.abs(np.arange(F)-k) < 12); r['edge_fast'] = (int(el[fast].mean()), int(el[fast].max()))
    # foot planting quality
    for t in 'lr':
        b = P[:, IX[f'ball_{t}']]; vv = np.r_[0, np.linalg.norm(np.diff(b[:, [0, 2]], axis=0), axis=1)*60]; on = b[:, 1] < .03; r['slide_'+t] = round(float((vv*on).sum()/60*100), 1)
    ka = [np.degrees(np.arccos(np.clip(np.sum(unit(P[:, IX[f'thigh_{t}']]-P[:, IX[f'calf_{t}']])*unit(P[:, IX[f'foot_{t}']]-P[:, IX[f'calf_{t}']]), 1), -1, 1))) for t in 'lr']; r['knee_min'] = [int(x.min()) for x in ka]; r['knee_max'] = [int(x.max()) for x in ka]
    return r
def spark(v, n=60, top=None):
    v = np.asarray(v, float); i = np.linspace(0, len(v)-1, min(n, len(v))).astype(int); top = top or np.nanmax(v); return ''.join(' .:-=+*#%@'[int(np.clip(np.nan_to_num(x)/max(top, 1e-6)*9, 0, 9))] for x in v[i])
def show(c, tip, wkg, oy, pommel=-.3):
    np.seterr(all='ignore')
    a = analyse(c, tip, wkg, pommel, oy); c.ana = a; q = c.report; out = []
    out.append(f"== {c.name} {c.length:.2f}s root={q['root']} drop={q['pelvis_drop_cm']} slide l{a['slide_l']} r{a['slide_r']} footY={q['min_foot_y_cm']} edge={a['edge']} fast(mean,max)={a['edge_fast']} X={c.perf.xf:.0f} jerk={q['max_jerk']}")
    out.append('   wr '+str({k: v for k, v in q['wrist_r'].items()})+'  wl '+str({k: v for k, v in q['wrist_l'].items()}))
    out.append(f"   chain {a['peak']}  knees min{a['knee_min']} max{a['knee_max']} tipMinY={a['tip_min_y']} lhGap={a['lh_gap'].max():.1f}@{a['lh_gap'].argmax()/60:.2f}")
    out.append('   tip  |'+spark(a['tip'])+'|'); out.append('   hand |'+spark(a['hand'])+'|'); out.append('   offb |'+spark(np.maximum(a['bal'], 0), top=30)+f"| max {np.nanmax(a['bal']):.0f}cm")
    for t in 'rl': i = np.abs(c.perf.info[t]['inf']); out.append(f'   wr_{t} |'+spark(np.maximum(np.maximum(i[:, 0]/75, i[:, 1]/35), i[:, 2]/95), top=1.2)+'| (@ = over limit)')
    rch = {t: np.linalg.norm(fk_all(c)[0][:, IX[f'hand_{t}']]-fk_all(c)[0][:, IX[f'upperarm_{t}']], axis=1) for t in 'rl'}; out += [f'   ext_{t} |'+spark(rch[t], top=.55)+f'| {rch[t].min():.2f}-{rch[t].max():.2f}' for t in 'rl']
    if getattr(c.perf, 'rolls', None): out.append('   rolls '+str([x for x in c.perf.rolls]))
    if a['clear']: out.append('   CLEAR '+str(a['clear']))
    print('\n'.join(out), flush=True); return a

# ---------- poses out of existing clips (stance idles, pro reference poses) ----------
def grab(c, f, oy=None):
    """clip frame -> Perf channel values (hips x,z are relative to the root of that frame)"""
    c = common(c); P, Q = c.fk(f); r = P[0]*[1, 0, 1]; b = lambda n: RQ(Q[IX[n]])*R0[n].inv(); o = {}; p = P[IX['pelvis']]-r-REST['pelvis']; o['hips'] = (p[0], p[1], p[2]); o['pel'] = tuple(inv_ypr(b('pelvis'))); o['chest'] = tuple(inv_ypr(b('spine_03'))); o['look'] = tuple(inv_ypr(b('Head')))
    for t, n in (('l', 'bl'), ('r', 'br')):
        B = P[IX[f'ball_{t}']]-r; q = b(f'foot_{t}'); e = inv_ypr(q); o[n] = (B[0], B[2], e[0], max(0., B[1]-REST[f'ball_{t}'][1]) if e[1] >= 0 else 0., e[1])
    o['sw'] = dict(pos=tuple(P[IX['weapon_r']]-r-np.array([p[0], 0, p[2]])), q=RQ(Q[IX['weapon_r']])); return o
def conform(c, ref, head=.12, tail=.2, end=True, start=True):
    """bend the first / last frames onto the first pose of the stance idle (joint space, tiny corrections only)"""
    ref = common(ref); F = c.frames; t = np.arange(F)/c.fps; w = np.zeros(F); sm = lambda x: x*x*(3-2*x)
    if start: w = np.maximum(w, sm(np.clip(1-t/head, 0, 1)))
    if end: w = np.maximum(w, sm(np.clip((t-(t[-1]-tail))/tail, 0, 1)))
    rot = c.rot.copy(); d0 = R.from_quat(ref.rot[0]); 
    for i in range(rot.shape[1]):
        a = R.from_quat(c.rot[:, i]); s_, e_ = (a[0].inv()*d0[i]).as_rotvec() if start else np.zeros(3), (a[-1].inv()*d0[i]).as_rotvec() if end else np.zeros(3); half = (t > t[-1]/2)[:, None]; rot[:, i] = (a*R.from_rotvec(np.where(half, e_, s_)*w[:, None])).as_quat()
    pos = dict(c.pos); p = pos['pelvis'].copy(); h = t > t[-1]/2; p += np.where(h[:, None], ref.pos['pelvis'][0]-p[-1] if end else 0, ref.pos['pelvis'][0]-p[0] if start else 0)*w[:, None]; pos['pelvis'] = p; o = Clip(c.name, SK, rot, pos, c.fps, c.loop, c.events); o.report = getattr(c, 'report', None); return o

def wr(c, *t):
    """signed wrist angles (flex, dev, twist) + grip parameters at given times"""
    for x in t: f = int(round(x*60)); print(f'  {x:.2f}', ' '.join(f"{k}: flex {i['inf'][f, 0]:.0f} dev {i['inf'][f, 1]:.0f} tw {i['inf'][f, 2]:.0f} | swivel {i['par'][f, 0]:.0f} roll {i['par'][f, 1]:.0f} tilt {i['par'][f, 2]:.0f} elbow {np.round(i['e'][f]-c.pos['root'][f]*[1, 1, 0]-[0, 0, c.pos['root'][f, 2]], 2)}" for k, i in c.perf.info.items()))
def cmap(p, *t):
    """wrist comfort of each hand for every hilt roll at the weapon keys nearest t (after autoroll); 1-3 good, >8 bad"""
    p._autoroll(); K = p.tr['sq'].k; ts = np.array([a[0] for a in K]); ro = np.radians(np.arange(-180, 180, 20)); H, X, M = p._trunk(ts); print('   roll      '+' '.join(f'{int(round(np.degrees(r))):4d}' for r in ro))
    for x in t:
        i = int(np.argmin(abs(ts-x))); G = p.tr['sp'].k[i][1]+np.array([H[i, 0], 0, H[i, 2]]); W = np.stack([(K[i][1]*R.from_euler('y', r)).as_matrix() for r in ro])
        for side in 'rl':
            g = G if side == 'r' else G+W[0][:, 1]*p.oy; _, _, sh = p._shoulder({k: v[i:i+1] for k, v in X.items()}, {k: v[i:i+1] for k, v in M.items()}, side, g[None], [0], np.zeros((1, 2))); n = len(ro)
            c = comfort(np.repeat(sh, n, 0), np.repeat(M['spine_03'][i:i+1], n, 0), side, W, np.repeat(g[None], n, 0)); print(f'  {ts[i]:.2f} {side} d={np.linalg.norm(g-sh[0]):.2f} '+' '.join(f'{min(v, 999):4.0f}' for v in c))

def LH(pos, fingers, palm):
    """free left hand: finger direction + palm direction"""
    y = unit(fingers); x = np.asarray(palm, float); x = unit(x-y*(x@y)); return dict(pos=np.asarray(pos, float), rot=R.from_matrix(np.stack([x, y, np.cross(x, y)], 1)))
def tune(p, *t, dp=.10, da=22, roll=30, n=700, seed=1):
    """search around a weapon key: hand offset, blade tilt, hilt roll -> the most relaxed pair of wrists nearby (prints new pos + S/D independent quaternion delta)"""
    p._autoroll(); K = p.tr['sq'].k; ts = np.array([a[0] for a in K]); H, X, M = p._trunk(ts); rg = np.random.default_rng(seed); gr = np.interp(ts, *zip(*sorted(p.lh))) if p.lh else np.zeros(len(ts))
    for x in t:
        i = int(np.argmin(abs(ts-x))); pos = np.array(p.tr['sp'].k[i][1]); off = np.array([H[i, 0], 0, H[i, 2]]); best = None; mu = np.zeros(7); sg = np.array([dp*.5]*3+[da*.5]*2+[roll*.6]+[0])
        for it in range(5):
            z = rg.normal(size=(n//5, 7))*sg*(.65**it)+mu; z[0] = mu; z[:, :3] = np.clip(z[:, :3], -dp, dp); z[:, 3:5] = np.clip(z[:, 3:5], -da, da); z[:, 5] = np.clip(z[:, 5], -roll, roll)
            q = K[i][1]*R.from_euler('XZY', z[:, 3:6], degrees=True); W = q.as_matrix(); G = pos+off+z[:, :3]; c = 0; m = len(z); parts = []
            for side in 'rl':
                g = G if side == 'r' else G+W[:, :, 1]*p.oy; Xi = {k: np.repeat(v[i:i+1], m, 0) for k, v in X.items()}; Mi = {k: np.repeat(v[i:i+1], m, 0) for k, v in M.items()}; s_ = p._shoulder.__func__(type('o', (), dict(loop=False))(), Xi, Mi, side, g, [0], np.zeros((m, 2)))[2]; cc = comfort(s_, Mi['spine_03'], side, W, g)*(1 if side == 'r' or gr[i] > .5 else 0); parts.append(cc); c = c+cc
            tot = c+(np.linalg.norm(z[:, :3], axis=1)/.07)**2*.5+(np.linalg.norm(z[:, 3:5], axis=1)/12)**2*.4+(z[:, 5]/20)**2*.4; j = int(tot.argmin())
            if it == 0: c0 = (parts[0][0], parts[1][0])
            if best is None or tot[j] < best[0]: best = (tot[j], z[j].copy(), parts[0][j], parts[1][j], W[j]); mu = best[1]
        z = best[1]; d = best[4][:, 1]; e = best[4][:, 0]; print(f'  {ts[i]:.3f} r {c0[0]:.1f}->{best[2]:.1f}  l {c0[1]:.1f}->{best[3]:.1f}  pos {np.round(pos, 2)} -> {np.round(pos+z[:3], 2)}  tilt {np.round(z[3:5])} roll {z[5]:.0f}  dir {np.round(K[i][1].apply([0,1,0]), 2)} -> {np.round(d, 2)} edge {np.round(e, 2)}')

def brief(c, tip, wkg, oy, pommel):
    np.seterr(all='ignore'); a = analyse(c, tip, wkg, pommel, oy); c.ana = a; q = c.report; r, l = q['wrist_r'], q['wrist_l']; pk = a['peak']; cl = {k: v for k, v in a['clear'].items() if v[0] < 0 and not k.startswith('pommel')}; pc = [f'{k[7:]}{v}' for k, v in a['clear'].items() if k.startswith('pommel') and v[0] < 0]
    print(f"{c.name:13s}{c.length:5.2f}s root {q['root'][1]:5.2f} drop {q['pelvis_drop_cm']:4.1f} slide {a['slide_l']:4.1f}/{a['slide_r']:4.1f} | R f{r['flex']:3.0f} d{r['dev']:3.0f} t{r['twist']:4.0f} o{r['overreach_cm']:4.1f} @{r['worst_t']:.2f} | L f{l['flex']:3.0f} d{l['dev']:3.0f} t{l['twist']:4.0f} o{l['overreach_cm']:4.1f} @{l['worst_t']:.2f} | tip {pk['tip_mps']:4.1f}@{pk['tip']:.2f} chain {pk['hips']:.2f}>{pk['chest']:.2f}>{pk['hand']:.2f}>{pk['tip']:.2f} edge {a['edge']}/{a['edge_fast'][0]} tipY {a['tip_min_y'][0]:.2f} jerk {q['max_jerk']} gap {a['lh_gap'].max():.1f} {cl or ''} {pc or ''}", flush=True)
def why(c, tip=None, *_):
    """time spans where a limit is broken, and every moment a planted foot travels"""
    P, M = fk_all(c); out = []
    def spans(ok, val, nm):
        f = 0; F = len(ok)
        while f < F:
            if ok[f]:
                g = f
                while g+1 < F and ok[g+1]: g += 1
                out.append(f'{nm} {f/60:.2f}-{g/60:.2f} max {np.abs(val[f:g+1]).max():.0f}'); f = g
            f += 1
    for t in 'rl':
        i = np.abs(c.perf.info[t]['inf'])
        for j, (n, l) in enumerate((('flex', 75), ('dev', 35), ('twist', 90))): spans(i[:, j] > l, i[:, j], f'{t.upper()} {n}')
        b = P[:, IX[f'ball_{t}']]; vv = np.r_[0, np.linalg.norm(np.diff(b[:, [0, 2]], axis=0), axis=1)*100]; on = (b[:, 1] < .03)&(vv > .25); f = 0
        while f < len(on):
            if on[f]:
                g = f
                while g+1 < len(on) and on[g+1]: g += 1
                d = vv[f:g+1].sum()
                if d > 2: out.append(f'slide_{t} {f/60:.2f}-{g/60:.2f} {d:.0f}cm')
                f = g
            f += 1
    print(f'{c.name}: '+' | '.join(out), flush=True)
def gap(a, fa, b, fb, k=4):
    """largest joint-rotation differences (deg) between frame fa of a and frame fb of b, hip offset relative to the root (cm)"""
    a, b = common(a), common(b); d = np.degrees((R.from_quat(a.rot[fa]).inv()*R.from_quat(b.rot[fb])).magnitude()); d[IX['root']] = 0; o = np.argsort(-d)[:k]; h = np.linalg.norm((a.pos['pelvis'][fa]-b.pos['pelvis'][fb]))*100
    Pa, Ma = fk_all(a); Pb, Mb = fk_all(b); w = IX['weapon_r']; ra, rb = Pa[fa, IX['root']], Pb[fb, IX['root']]; ang = np.degrees(R.from_matrix(Ma[fa, w].T@Mb[fb, w]).magnitude())
    return ' '.join(f'{SK.names[i]}:{d[i]:.0f}' for i in o)+f' hip {h:.1f}cm sword {np.linalg.norm((Pa[fa, w]-ra)-(Pb[fb, w]-rb))*100:.1f}cm/{ang:.0f}deg'

def arm_par(c, f):
    """swivel / grip roll / grip tilt (rad) of both arms in a finished clip: lets a combat clip begin exactly in the idle's arm posture"""
    from scipy.optimize import least_squares
    c = common(c); P, M = fk_all(c); P, M = P[f], M[f]; Ch = M[IX['spine_03']]@_M0[IX['spine_03']].T; W = M[IX['weapon_r']]; o = {}
    for t, out in (('r', -1.), ('l', 1.)):
        sh, e, T = P[IX[f'upperarm_{t}']], P[IX[f'lowerarm_{t}']], P[IX[f'hand_{t}']]; u = unit(T-sh); ref = Ch@unit([out*.45, -1., -.35]); ref = unit(ref-u*(u@ref)); h = e-sh; h = unit(h-u*(h@u)); sw = np.arctan2(h@np.cross(u, ref), h@ref); H = M[IX[f'hand_{t}']]
        f_ = lambda x: (_hands(W[None], np.zeros((1, 3)), t, np.array([x[0]]), np.array([x[1]]))[0][0]-H).ravel(); r = min((least_squares(f_, x0) for x0 in ((0, 0), (1, .2), (-1, .2))), key=lambda r: r.cost); o[t] = np.array([sw, *r.x]); o['err_'+t] = float(np.degrees(2*np.arcsin(min(1, np.sqrt(r.cost)/2))))
    return o
def edge_curve(c, tip, a, b):
    """angle (deg) between cutting edge and the direction the tip travels, per frame of a hit window"""
    P, M = fk_all(c); W = M[:, IX['weapon_r']]; T = P[:, IX['weapon_r']]+W[:, :, 1]*tip; v = np.gradient(T, axis=0); v = unit(v-W[:, :, 1]*dot(v, W[:, :, 1])[:, None]); e = np.degrees(np.arccos(np.clip(dot(W[:, :, 0], v), -1, 1))); return e[int(round(a*60)):int(round(b*60))+1].astype(int)
