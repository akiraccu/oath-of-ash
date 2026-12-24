"""Arm solver for boss1: same maths as animkit.solve_arm, but the elbow swivel / grip roll / grip tilt are
  - PERIODIC for loops (no elbow pop at the seam) and
  - ANCHORED at both ends of a one-shot to the state of the clip it is blended from / into (no elbow pop at a clip change).
AN is filled by V.go(): loop flag, anchors {side: (start state, end state)}; the final per-frame state is returned in AN['par'][side]."""
import numpy as np, animkit as ak
from animkit import R, RQ, unit
from scipy.ndimage import gaussian_filter1d as gf
AN = dict(loop=False, anc={}, par={}, el={})        # el[side] = (swivel bias deg, extra weight) per frame, from V.elbow()
wrap = lambda a: (a+np.pi) % (2*np.pi)-np.pi
def ease(F, n): x = np.clip(1-np.arange(F)/n, 0, 1); return x*x*(3-2*x)
def dp(C, trans):
    B = np.zeros(C.shape, int); c = C[0].copy(); F = len(C)
    for f in range(1, F): m = c[None, :]+trans; B[f] = m.argmin(1); c = m.min(1)+C[f]
    p = np.zeros(F, int); p[-1] = c.argmin()
    for f in range(F-1, 0, -1): p[f-1] = B[f][p[f]]
    return p
def pin(x, a, b, ang=False, n=16):
    """shift the curve x so that it starts exactly at a and ends exactly at b (offset fades over n frames)"""
    F = len(x); n = min(n, F//2); d = (lambda v: wrap(v)) if ang else (lambda v: v); w = ease(F, n); w = w[:, None] if x.ndim == 2 else w
    if a is not None: x = x+d(np.asarray(a)-x[0])*w
    if b is not None: x = x+d(np.asarray(b)-x[-1])*w[::-1]
    return x
def solve_arm(sh, chest, wq, wp, side, grip_y=0., slack=True, sw_bias=0., free=None):
    REST, IX, SK = ak.REST, ak.IX, ak.SK; F = len(sh); up, lo, hd = f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}'; l1 = np.linalg.norm(REST[lo]-REST[up]); l2 = np.linalg.norm(REST[hd]-REST[lo])
    sock = IX[f'weapon_{side}']; st, sr = SK.t[sock], RQ(SK.r[sock]); ro = ak._RO if slack and free is None else np.zeros(1); ti = ak._TI if slack and free is None else np.zeros(1); out = 1. if side == 'l' else -1.; use = side == 'r' or free is not None
    S = np.array([(a, b, c) for a in ak._SW for b in ro for c in ti]); nS = len(S); sw = S[:, 0]; C = np.zeros((F, nS)); grips = [(b, c) for b in ro for c in ti]; gi = np.tile(np.arange(len(grips)), len(ak._SW))
    hl = R.concatenate([R.from_euler('y', b)*sr.inv()*R.from_euler('x', c) for b, c in grips]); hp0 = hl.apply(st)
    for f in range(F):
        if free is None: hqM = (R.concatenate([wq[f]])*hl).as_matrix()[gi]; T = (wp[f]+wq[f].apply([0, grip_y, 0])-wq[f].apply(hp0))[gi]
        else: hqM = np.repeat(free[1][f].as_matrix()[None], nS, 0); T = np.repeat(np.asarray(free[0][f])[None], nS, 0)
        d = T-sh[f]; D = np.linalg.norm(d, axis=1); over = np.maximum(0, D-(l1+l2)*.985); Dc = np.clip(D, abs(l1-l2)+.02, (l1+l2)*.985); u = d/np.maximum(D, 1e-6)[:, None]; T = sh[f]+u*Dc[:, None]
        ref = chest[f].apply(unit([out*.45, -1., -.35])); ref = unit(ref-u*(u@ref)[:, None]); h = ref*np.cos(sw)[:, None]+np.cross(u, ref)*np.sin(sw)[:, None]; ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); e = sh[f]+u*(l1*ca)[:, None]+h*(l1*np.sqrt(1-ca*ca))[:, None]
        du = unit(e-sh[f]); df = unit(T-e); X, n = ak._arm_orient(du, df, side); w = np.clip(n/.12, 0, 1)[:, None]; X = unit(X*w+unit(np.cross(du, -h))*(1-w)); M = np.stack([X, df, np.cross(X, df)], 2); rel = np.einsum('nji,njk->nik', M, hqM)
        q = R.from_matrix(rel).as_quat(); tw = np.degrees(wrap(2*np.arctan2(q[:, 1], q[:, 3]))); ax = rel[:, :, 1]; dev = np.degrees(np.arcsin(np.clip(ax[:, 2], -1, 1))); flex = np.degrees(np.arctan2(ax[:, 0], ax[:, 1])); el = chest[f].inv().apply(e-sh[f])
        C[f] = (flex/55)**2+np.abs(flex/72)**6+(dev/30)**2+np.abs(dev/38)**6+(tw/80)**2+np.abs(tw/95)**6+((sw-np.radians(sw_bias))/1.25)**2*.55+(S[:, 1]/.6)**2*.4+(S[:, 2]/.5)**2*.25+np.maximum(0, -el[:, 2]-.16)*6+np.maximum(0, -el[:, 0]*out-.12)*5+over*60
        if side in AN['el']: b, w = AN['el'][side]; C[f] += ((sw-np.radians(b[f]))/.35)**2*w[f]
    dS = np.abs(S[:, None]-S[None])@np.array([1.6, 1.2, 1.2]); trans = dS**2*2.2+dS*.18; A = AN['anc'].get(side, (None, None)) if use else (None, None)
    if AN['loop'] and use: c = C[:-1]; p = dp(np.concatenate([c, c, c]), trans)[F-1:2*F-2]; par = gf(S[p], 4., axis=0, mode='wrap'); par = np.concatenate([par, par[:1]])
    else:
        for i, a in ((0, A[0]), (-1, A[1])):
            if a is not None: C[i] = np.where(np.arange(nS) == (np.abs(S-np.asarray(a)[:3])@np.array([1., 1., 1.])).argmin(), 0, 1e6)
        par = pin(gf(S[dp(C, trans)], 4., axis=0, mode='nearest'), None if A[0] is None else A[0][:3], None if A[1] is None else A[1][:3])
    if use: AN['par'][side] = par.copy()
    res = []
    for f in range(F):
        a, b, ct = par[f]
        if free is None: hq = wq[f]*R.from_euler('y', b)*sr.inv()*R.from_euler('x', ct); T = wp[f]+wq[f].apply([0, grip_y, 0])-hq.apply(st)
        else: hq = free[1][f]; T = free[0][f]
        d = T-sh[f]; D = np.linalg.norm(d); Dc = np.clip(D, abs(l1-l2)+.02, (l1+l2)*.985); u = d/D; T2 = sh[f]+u*Dc
        ref = chest[f].apply(unit([out*.45, -1., -.35])); ref = unit(ref-u*(u@ref)); h = ref*np.cos(a)+np.cross(u, ref)*np.sin(a); ca = np.clip((l1*l1+Dc*Dc-l2*l2)/(2*l1*Dc), -1, 1); e = sh[f]+u*l1*ca+h*l1*np.sqrt(1-ca*ca)
        du, df = unit(e-sh[f]), unit(T2-e); X = np.cross(du, df); n = np.linalg.norm(X); w = min(1, n/.12); X = unit(unit(X)*w+unit(np.cross(du, -h))*(1-w)); M = R.from_matrix(np.stack([X, df, np.cross(X, df)], 1))
        rel = M.inv()*hq; q = rel.as_quat(); tw = wrap(2*np.arctan2(q[1], q[3])); ax = rel.as_matrix()[:, 1]
        res.append((e, T2, hq, R.from_matrix(np.stack([X, du, np.cross(X, du)], 1))*R.from_rotvec([0, tw*.08, 0]), M*R.from_rotvec([0, tw*.5, 0]), (np.degrees(np.arctan2(ax[0], ax[1])), np.degrees(np.arcsin(np.clip(ax[2], -1, 1))), np.degrees(tw), D-Dc)))
    return res
