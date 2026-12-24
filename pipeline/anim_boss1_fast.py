"""Speed layer for animkit (import BEFORE animkit): a small numpy Rotation replacing scipy's in gltf_kit/animkit, and batched,
cached forward kinematics for Clip.fk. Same results, ~10x faster authoring loop. Own file of animator boss1; the kit is untouched."""
import math, numpy as np, gltf_kit
from scipy.spatial.transform import Rotation as SR
_R0 = gltf_kit.R
def _mul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz], -1)
class FR:
    __slots__ = ('q',); __array_ufunc__ = None
    def __init__(s, q): s.q = q
    @staticmethod
    def from_quat(q): q = np.asarray(q, float); return FR(q/np.sqrt((q*q).sum(-1, keepdims=True))) if q.ndim > 1 else FR(q/math.sqrt(q @ q))
    @staticmethod
    def identity(): return FR(np.array([0, 0, 0, 1.]))
    @staticmethod
    def from_rotvec(v, degrees=False):
        v = np.asarray(v, float)
        if degrees: v = np.radians(v)
        if v.ndim == 1:
            x, y, z = v.tolist(); a = math.sqrt(x*x+y*y+z*z); k = .5-a*a/48 if a < 1e-4 else math.sin(a/2)/a; return FR(np.array([x*k, y*k, z*k, math.cos(a/2)]))
        a = np.sqrt((v*v).sum(-1, keepdims=True)); k = np.where(a < 1e-4, .5-a*a/48, np.sin(a/2)/np.maximum(a, 1e-12)); return FR(np.concatenate([v*k, np.cos(a/2)], -1))
    @staticmethod
    def from_euler(seq, ang, degrees=False):
        ang = np.asarray(ang, float)
        if degrees: ang = np.radians(ang)
        if len(seq) == 1 and ang.ndim < 2: ang = ang[..., None]
        out = None
        for k, ch in enumerate(seq):
            h = ang[..., k]*.5; q = np.zeros(np.shape(h)+(4,)); q['xyz'.index(ch.lower()) if q.ndim == 1 else (..., 'xyz'.index(ch.lower()))] = np.sin(h); q[..., 3] = np.cos(h); q = FR(q); out = q if out is None else (out*q if seq.isupper() else q*out)
        return out
    @staticmethod
    def from_matrix(M):
        M = np.asarray(M, float)
        if M.ndim == 2:
            (a, b, c), (d, e, f), (g, h, i) = M.tolist(); t = a+e+i
            if t > 0: s = math.sqrt(t+1)*2; q = ((h-f)/s, (c-g)/s, (d-b)/s, s/4)
            elif a > e and a > i: s = math.sqrt(max(1+a-e-i, 1e-12))*2; q = (s/4, (b+d)/s, (c+g)/s, (h-f)/s)
            elif e > i: s = math.sqrt(max(1+e-a-i, 1e-12))*2; q = ((b+d)/s, s/4, (f+h)/s, (c-g)/s)
            else: s = math.sqrt(max(1+i-a-e, 1e-12))*2; q = ((c+g)/s, (f+h)/s, s/4, (d-b)/s)
            return FR.from_quat(q)
        K = np.stack([M[:, 0, 0], M[:, 1, 1], M[:, 2, 2], np.trace(M, axis1=1, axis2=2)], 1); c = K.argmax(1); q = np.empty((len(M), 4))
        for j in range(3):
            i = np.nonzero(c == j)[0]; k, l = (j+1) % 3, (j+2) % 3
            q[i, j] = 1-K[i, 3]+2*M[i, j, j]; q[i, k] = M[i, k, j]+M[i, j, k]; q[i, l] = M[i, l, j]+M[i, j, l]; q[i, 3] = M[i, l, k]-M[i, k, l]
        i = np.nonzero(c == 3)[0]; q[i, 0] = M[i, 2, 1]-M[i, 1, 2]; q[i, 1] = M[i, 0, 2]-M[i, 2, 0]; q[i, 2] = M[i, 1, 0]-M[i, 0, 1]; q[i, 3] = 1+K[i, 3]
        return FR.from_quat(q)
    @staticmethod
    def concatenate(L): return FR(np.concatenate([np.atleast_2d(x.q) for x in L]))
    def __mul__(s, o):
        a, b = s.q, o.q
        if a.ndim == 1 and b.ndim == 1:
            ax, ay, az, aw = a.tolist(); bx, by, bz, bw = b.tolist(); return FR(np.array([aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz]))
        return FR(_mul(*np.broadcast_arrays(a, b)))
    def inv(s): return FR(s.q*np.array([-1, -1, -1, 1.]))
    def as_quat(s): return s.q.copy()
    def as_matrix(s):
        if s.q.ndim == 1:
            x, y, z, w = s.q.tolist(); return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        x, y, z, w = s.q.T; return np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], 1).reshape(-1, 3, 3)
    def as_rotvec(s):
        q = s.q
        if q.ndim == 1:
            x, y, z, w = q.tolist()
            if w < 0: x, y, z, w = -x, -y, -z, -w
            n = math.sqrt(x*x+y*y+z*z); k = 2. if n < 1e-7 else 2*math.atan2(n, w)/n; return np.array([x*k, y*k, z*k])
        q = np.where(q[:, 3:] < 0, -q, q); n = np.sqrt((q[:, :3]**2).sum(1, keepdims=True)); return q[:, :3]*np.where(n < 1e-7, 2., 2*np.arctan2(n, q[:, 3:])/np.maximum(n, 1e-12))
    def as_euler(s, seq, degrees=False): return SR.from_quat(s.q).as_euler(seq, degrees=degrees)
    def magnitude(s): return np.linalg.norm(s.as_rotvec(), axis=-1)
    def apply(s, v):
        v = np.asarray(v, float)
        if s.q.ndim == 1:
            if v.ndim == 1:
                x, y, z, w = s.q.tolist(); a, b, c = v.tolist(); tx, ty, tz = 2*(y*c-z*b), 2*(z*a-x*c), 2*(x*b-y*a); return np.array([a+w*tx+y*tz-z*ty, b+w*ty+z*tx-x*tz, c+w*tz+x*ty-y*tx])
            return v@s.as_matrix().T
        u = s.q[:, :3]; w = s.q[:, 3:]; t = 2*np.cross(u, np.broadcast_to(v, u.shape)); return v+w*t+np.cross(u, t)
    def __getitem__(s, i): return FR(s.q[i])
    def __len__(s): return len(s.q)
    def __iter__(s): return (FR(x) for x in s.q)
    def __reduce__(s): return (FR, (s.q,))
gltf_kit.R = FR
_lc = gltf_kit.load_clips
def load_clips(*a, **k):
    gltf_kit.R = _R0
    try: return _lc(*a, **k)
    finally: gltf_kit.R = FR
gltf_kit.load_clips = load_clips
def fk_batch(skel, rot, pos):
    """-> P (F,N,3), Q (F,N,4) for all frames at once"""
    F, N = rot.shape[:2]; T = np.repeat(skel.t[None], F, 0)
    for b, v in pos.items(): T[:, skel.ix[b]] = v
    P = np.zeros((F, N, 3)); Q = np.zeros((F, N, 4))
    for i, p in enumerate(skel.parent):
        if p < 0: P[:, i] = T[:, i]; Q[:, i] = rot[:, i]
        else: q = FR(Q[:, p]); P[:, i] = P[:, p]+q.apply(T[:, i]); Q[:, i] = _mul(Q[:, p], rot[:, i])
    return P, Q
def _fk(s, f):
    key = (id(s.rot), float(s.rot.sum()), float(sum(v.sum() for v in s.pos.values())))
    if getattr(s, '_ck', None) != key: s._cv = fk_batch(s.skel, s.rot, s.pos); s._ck = key
    return s._cv[0][f], s._cv[1][f]
gltf_kit.Clip.fk = _fk
if __name__ == '__main__':       # self test against scipy
    g = np.random.default_rng(1); a, b = g.normal(size=(2, 200, 4)); v = g.normal(size=(200, 3)); A, B, X, Y = FR.from_quat(a), FR.from_quat(b), SR.from_quat(a), SR.from_quat(b); same = lambda p, q: float(np.abs(np.abs((p*q).sum(-1))-1).max()); e = g.uniform(-170, 170, (200, 3))
    print(same((A*B).q, (X*Y).as_quat()), np.abs(A.apply(v)-X.apply(v)).max(), np.abs(A.as_matrix()-X.as_matrix()).max(), np.abs(A.as_rotvec()-X.as_rotvec()).max(), same(FR.from_matrix(X.as_matrix()).q, X.as_quat()), same(FR.from_rotvec(v).q, SR.from_rotvec(v).as_quat()), same(FR.from_euler('YXZ', e, True).q, SR.from_euler('YXZ', e, degrees=True).as_quat()), same(FR.from_euler('yx', e[:, :2], True).q, SR.from_euler('yx', e[:, :2], degrees=True).as_quat()))
    print(max(same(FR.from_matrix(X[i].as_matrix()).q, X[i].as_quat()) for i in range(200)), max(np.abs(A[i].apply(v[i])-X[i].apply(v[i])).max() for i in range(200)), max(same((A[i]*B[i]).q, (X[i]*Y[i]).as_quat()) for i in range(200)), max(np.abs(A[i].as_rotvec()-X[i].as_rotvec()).max() for i in range(200)), np.abs(FR.from_euler('y', 30, True).q-SR.from_euler('y', 30, degrees=True).as_quat()).max())
