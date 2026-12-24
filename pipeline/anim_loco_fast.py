"""Vectorised drop-ins for animkit (same maths, ~30x faster): batch FK, qa, solve_arm. import patches animkit in place."""
from animkit import *
import animkit as AK
from scipy.ndimage import gaussian_filter1d as gf
def qmat(q): return R.from_quat(q).as_matrix()
def fkb(c):
    """all frames at once -> gpos (F,N,3), grot Rotation-quats (F,N,4)"""
    s = c.skel; F = c.frames; N = len(s.names); P = np.zeros((F, N, 3)); M = np.zeros((F, N, 3, 3)); L = R.from_quat(c.rot.reshape(-1, 4)).as_matrix().reshape(F, N, 3, 3)
    for i, p in enumerate(s.parent):
        t = c.pos[s.names[i]] if s.names[i] in c.pos else np.broadcast_to(s.t[i], (F, 3))
        if p < 0: P[:, i] = t; M[:, i] = L[:, i]
        else: P[:, i] = P[:, p]+np.einsum('fij,fj->fi', M[:, p], t); M[:, i] = M[:, p]@L[:, i]
    return P, M
def tip_path(c, y=1.0, bone='weapon_r'): P, M = fkb(c); i = c.skel.ix[bone]; return P[:, i]+M[:, i, :, 1]*y
def qa(c, tip=1.0):
    P, M = fkb(c); dt = 1/c.fps; r = {}; ix = c.skel.ix; sl = 0
    for t in 'lr':
        a = P[:, ix[f'ball_{t}']]; v = np.linalg.norm(np.diff(a[:, [0, 2]], axis=0), axis=1)/dt; on = (a[1:, 1] < .035)&(a[:-1, 1] < .035); sl = max(sl, float(np.sum(v[on])*dt*100))
    r['foot_slide_cm'] = round(sl, 1); r['min_foot_y_cm'] = round(float(min(P[:, ix['ball_l'], 1].min(), P[:, ix['ball_r'], 1].min())*100), 1)
    a = np.linalg.norm(np.diff(P, 3, axis=0), axis=2)/dt**3 if c.frames > 5 else np.zeros((1, 1)); r['max_jerk'] = int(a.max()/1000)
    if 'weapon_r' in ix:
        i = ix['weapon_r']; tp = P[:, i]+M[:, i, :, 1]*tip; v = np.linalg.norm(np.diff(tp, axis=0), axis=1)/dt; k = int(v.argmax()); r['tip_peak_mps'] = round(float(v[k]), 1); r['tip_peak_t'] = round(k*dt, 2)
        k = min(max(k, 1), c.frames-2); d = tp[k+1]-tp[k-1]; y = M[k, i, :, 1]; d = unit(d-y*(d@y)); r['edge_lead_deg'] = int(np.degrees(np.arccos(np.clip(M[k, i, :, 0]@d, -1, 1))))
    r['root'] = [round(float(x), 2) for x in (P[-1, 0]-P[0, 0])[[0, 2]]]; return r
_dot = lambda a, b: np.einsum('...i,...i->...', a, b)
def _tw_swing(rel):
    """rel matrices (...,3,3) -> twist about y (rad), flex, dev (deg)"""
    sh = rel.shape[:-2]; q = R.from_matrix(rel.reshape(-1, 3, 3)).as_quat().reshape(*sh, 4); tw = 2*np.arctan2(q[..., 1], q[..., 3]); tw = (tw+np.pi) % (2*np.pi)-np.pi
    ax = rel[..., :, 1]; return tw, np.degrees(np.arctan2(ax[..., 0], ax[..., 1])), np.degrees(np.arcsin(np.clip(ax[..., 2], -1, 1)))
PIN = {}; PIN_T = .22   # side -> (start, end), each None or (elbow swivel, grip roll, grip tilt) in this solver's own parameters
def arm_params(P, M, side):
    """the solver parameters of a finished pose (P (N,3), M (N,3,3)): swivel of the elbow about the shoulder-wrist line, roll and tilt of the hand on the grip"""
    from scipy.optimize import least_squares
    up, lo, hd, wn = (IX[f'{x}_{side}'] for x in ('upperarm', 'lowerarm', 'hand', 'weapon')); out = 1. if side == 'l' else -1.; ch = M[IX['spine_03']]@R0['spine_03'].as_matrix().T; ref = ch@unit([out*.45, -1., -.35]); u = unit(P[hd]-P[up]); r_ = unit(ref-u*(u@ref)); h = P[lo]-P[up]; h = unit(h-u*(h@u)); sw = np.arctan2(h@np.cross(u, r_), h@r_)
    srM = RQ(SK.r[wn]).as_matrix(); rel = M[wn].T@M[hd]; f = lambda x: (R.from_rotvec([0, x[0], 0]).as_matrix()@srM.T@R.from_rotvec([x[1], 0, 0]).as_matrix()-rel).ravel(); b, c = least_squares(f, [0., 0.]).x; return np.array([sw, b, c])
def solve_arm(sh, chest, wq, wp, side, grip_y=0., slack=True, sw_bias=0., free=None):
    F = len(sh); up, lo, hd = f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}'; l1 = np.linalg.norm(REST[lo]-REST[up]); l2 = np.linalg.norm(REST[hd]-REST[lo]); reach = l1+l2
    sock = IX[f'weapon_{side}']; st, srM = SK.t[sock], RQ(SK.r[sock]).as_matrix(); g_ = slack and free is None; ro = AK._RO if g_ else np.zeros(1); ti = AK._TI if g_ else np.zeros(1); SW = AK._SW
    S = np.array([(a, b, c) for a in SW for b in ro for c in ti]); nS = len(S); sw = S[:, 0]; ng = len(ro)*len(ti); out = 1. if side == 'l' else -1.
    sh = np.asarray(sh, float); cM = R.concatenate(list(chest)).as_matrix(); gb, gc = np.array([(b, c) for b in ro for c in ti]).T
    refl = unit([out*.45, -1., -.35]); ref0 = np.einsum('fij,j->fi', cM, refl)
    if free is None: WM = R.concatenate(list(wq)).as_matrix(); WP = np.asarray(wp, float); gp = WP+WM[:, :, 1]*grip_y
    def hands(b, c):   # b,c (...,) broadcast against frames -> hand matrices
        return R.from_rotvec(np.outer(b, [0, 1., 0])).as_matrix()@srM.T@R.from_rotvec(np.outer(c, [1., 0, 0])).as_matrix()
    if free is None: loc = hands(gb, gc); HM = np.einsum('fij,gjk->fgik', WM, loc); HP = gp[:, None]-np.einsum('fgij,j->fgi', HM, st)
    else: HM = R.concatenate(list(free[1])).as_matrix()[:, None]; HP = np.asarray(free[0], float)[:, None]
    d = HP-sh[:, None]; D = np.linalg.norm(d, axis=-1); over = np.maximum(0, D-reach*.985); Dc = np.clip(D, abs(l1-l2)+.02, reach*.985); u = d/np.maximum(D, 1e-6)[..., None]; T = sh[:, None]+u*Dc[..., None]
    r_ = ref0[:, None]-u*_dot(u, ref0[:, None])[..., None]; r_ = unit(r_); sv = np.cross(u, r_); ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); sa = np.sqrt(1-ca*ca)
    h = r_[:, None]*np.cos(SW)[None, :, None, None]+sv[:, None]*np.sin(SW)[None, :, None, None]; e = sh[:, None, None]+(u*(l1*ca)[..., None])[:, None]+h*(l1*sa)[:, None, :, None]   # (F,nsw,ng,3)
    def frames_(e, T, sh, h):
        du = unit(e-sh); df = unit(T-e); x = np.cross(du, df); n = np.linalg.norm(x, axis=-1, keepdims=True); X = x/np.maximum(n, 1e-9); Xp = unit(np.cross(du, -h)); w = np.clip(n/.12, 0, 1); X = unit(X*w+Xp*(1-w)); return du, df, X
    du, df, X = frames_(e, T[:, None], sh[:, None, None], h); M = np.stack([X, df, np.cross(X, df)], -1); rel = np.einsum('fsgji,fgjk->fsgik', M, HM); tw, flex, dev = _tw_swing(rel); twd = np.degrees(tw)
    el = np.einsum('fji,fsgj->fsgi', cM, e-sh[:, None, None]); behind = np.maximum(0, -el[..., 2]-.16)*6; cross = np.maximum(0, -el[..., 0]*out-.12)*5; under = np.maximum(0, .10-e[..., 1])*60   # elbows never go through the floor (a couter is 10 cm deep)
    C = (flex/55)**2+np.abs(flex/72)**6+(dev/30)**2+np.abs(dev/38)**6+(twd/80)**2+np.abs(twd/95)**6+((SW[None]-np.radians(np.broadcast_to(np.asarray(sw_bias, float), (F,)))[:, None])/1.25)[:, :, None]**2*.55+((gb/.6)**2*.4+(gc/.5)**2*.25)[None, None]+behind+under+cross+over[:, None]*60
    C = C.reshape(F, nS); dS = np.abs(S[:, None, 0]-S[None, :, 0])*1.6+np.abs(S[:, None, 1]-S[None, :, 1])*1.2+np.abs(S[:, None, 2]-S[None, :, 2])*1.2; trans = dS**2*2.2+dS*.18
    B = np.zeros((F, nS), int); c = C[0].copy(); ar = np.arange(nS)
    for f in range(1, F): m = c[None, :]+trans; k = m.argmin(1); B[f] = k; c = m[ar, k]+C[f]
    p = np.zeros(F, int); p[-1] = c.argmin()
    for f in range(F-1, 0, -1): p[f-1] = B[f][p[f]]
    par = gf(S[p], 4.0, axis=0, mode='nearest')
    if side in PIN and F > 2:   # land exactly on the elbow (and grip) of the pose this clip starts from / returns to
        t = np.arange(F)/60.; n = min(PIN_T, t[-1]*.4); x0, x1 = PIN[side]; sm = lambda x: (lambda y: y*y*y*(y*(y*6-15)+10))(np.clip(x, 0, 1)); k = 1 if free is not None else 3
        for x, w, i in ((x0, 1-sm(t/n), 0), (x1, sm((t-t[-1]+n)/n), -1)):
            if x is not None: dlt = np.asarray(x, float)-par[i]; dlt[0] = (dlt[0]+np.pi) % (2*np.pi)-np.pi; par[:, :k] = par[:, :k]+np.outer(w, dlt[:k])
    a, b, ct = par.T
    if free is None: H = WM@hands(b, ct); T = gp-np.einsum('fij,j->fi', H, st)
    else: H = HM[:, 0]; T = HP[:, 0]
    d = T-sh; D = np.linalg.norm(d, axis=1); Dc = np.clip(D, abs(l1-l2)+.02, reach*.985); u = d/D[:, None]; T2 = sh+u*Dc[:, None]; r_ = unit(ref0-u*_dot(u, ref0)[:, None]); h = r_*np.cos(a)[:, None]+np.cross(u, r_)*np.sin(a)[:, None]; ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1)
    e = sh+u*(l1*ca)[:, None]+h*(l1*np.sqrt(1-ca*ca))[:, None]; du, df, X = frames_(e, T2, sh, h); M = np.stack([X, df, np.cross(X, df)], -1); rel = np.einsum('fji,fjk->fik', M, H); tw, flex, dev = _tw_swing(rel)
    U = R.from_matrix(np.stack([X, du, np.cross(X, du)], -1))*R.from_rotvec(np.outer(tw*.08, [0, 1, 0])); Lr = R.from_matrix(M)*R.from_rotvec(np.outer(tw*.5, [0, 1, 0])); Hr = R.from_matrix(H)
    return [(e[f], T2[f], Hr[f], U[f], Lr[f], (flex[f], dev[f], np.degrees(tw[f]), D[f]-Dc[f])) for f in range(F)]
_slow = AK.solve_arm; AK.solve_arm = solve_arm; AK.qa = qa; AK.tip_path = tip_path
if __name__ == '__main__':   # equivalence test against the original
    import time
    F = 24; t = np.linspace(0, 1, F); sh = np.stack([-.19+0*t, 1.44+0*t, -.06+.05*t], 1); ch = [R.from_euler('y', 30*x, degrees=True) for x in t]; wq = [frame((.2*x, .5-x, .8), (0, -.8, -.5)) for x in t]; wp = [np.array([-.2+.3*x, 1.0, .35]) for x in t]
    for kw in (dict(side='r'), dict(side='l', grip_y=-.2)):
        t0 = time.time(); A = _slow(sh, ch, wq, wp, **kw); t1 = time.time(); B = solve_arm(sh, ch, wq, wp, **kw); t2 = time.time()
        print(kw, 'slow %.2fs fast %.2fs'%(t1-t0, t2-t1), 'elbow err', max(np.abs(a[0]-b[0]).max() for a, b in zip(A, B)), 'rot err deg', max(np.degrees((a[k].inv()*b[k]).magnitude()) for a, b in zip(A, B) for k in (2, 3, 4)))
