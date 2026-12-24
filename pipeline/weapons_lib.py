"""Weapon kit: every part is a parametric surface ("chart"). The low-poly mesh samples it coarsely, the texture maps
evaluate it (plus an analytic detail height and masks) at every texel, so normals / wear / paint are exact, no high-poly bake.
WEAPON FRAME, glTF space, metres: +Y tip, +X primary edge, +Z flat, origin = main-hand grip centre."""
import os, sys, io, json, zlib, numpy as np
from scipy.spatial import Delaunay, cKDTree
from scipy import ndimage as ndi
import shapely, shapely.geometry as sg, shapely.ops as so, shapely.affinity as sa
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gltf_kit as kit
SCRATCH = kit.SCRATCH; PH = SCRATCH+'/dl/ph/tex/'; FONTS = SCRATCH+'/dl/fonts_w/'
f4 = np.float32

# ---------------- maths ----------------
def sstep(a, b, x): t = np.clip((np.asarray(x)-a)/(b-a), 0, 1); return t*t*(3-2*t)
def lerp(a, b, t): return a+(b-a)*t
def mix(a, b, m): return a*(1-m[..., None])+np.asarray(b, f4)*m[..., None]
def smin(a, b, k): h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a, b, k): return -smin(-a, -b, k)
def norm(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def crv(pts, n=12, closed=False):
    """centripetal Catmull-Rom through pts. A point given as (x,y,1) is a hard corner."""
    P = [np.array(p[:2], float) for p in pts]; K = [len(p) > 2 and bool(p[2]) for p in pts]; m = len(P); out = []
    for i in range(m if closed else m-1):
        a, b = P[i], P[(i+1) % m]
        z = P[i-1] if (closed or i > 0) and not K[i] else 2*a-b
        c = P[(i+2) % m] if (closed or i+2 < m) and not K[(i+1) % m] else 2*b-a
        t0 = 0; t1 = t0+max(np.linalg.norm(a-z), 1e-6)**.5; t2 = t1+max(np.linalg.norm(b-a), 1e-6)**.5; t3 = t2+max(np.linalg.norm(c-b), 1e-6)**.5
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1-t)/(t1-t0)*z+(t-t0)/(t1-t0)*a; A2 = (t2-t)/(t2-t1)*a+(t-t1)/(t2-t1)*b; A3 = (t3-t)/(t3-t2)*b+(t-t2)/(t3-t2)*c
        B1 = (t2-t)/(t2-t0)*A1+(t-t0)/(t2-t0)*A2; B2 = (t3-t)/(t3-t1)*A2+(t-t1)/(t3-t1)*A3
        out.append((t2-t)/(t2-t1)*B1+(t-t1)/(t2-t1)*B2)
    if not closed: out.append(P[-1][None])
    return np.vstack(out)
def poly(p): g = sg.Polygon(p); return g if g.is_valid else g.buffer(0)
def mirror(g): return sa.scale(g, -1, 1, origin=(0, 0))
def spl(x, xp, yp):
    """smooth monotone-ish interpolation (pchip)"""
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(xp, yp, extrapolate=False)(np.clip(x, xp[0], xp[-1]))

import numba as nb
from concurrent.futures import ThreadPoolExecutor
_pool = ThreadPoolExecutor(4)
def par(f, n, *a):
    """run jitted f(lo,hi,*a) over n rows in 4 threads (numba's own parallel layer deadlocks next to scipy threads on Windows)"""
    if n < 20000: return f(0, n, *a)
    k = np.linspace(0, n, 5).astype(int); list(_pool.map(lambda r: f(r[0], r[1], *a), zip(k[:-1], k[1:])))
_perm = {}
@nb.njit(nogil=True, fastmath=True, cache=True)
def _perlin(lo, hi, P, pm, G, out):
    for n in range(lo, hi):
        x, y, z = P[n, 0], P[n, 1], P[n, 2]; ix, iy, iz = np.floor(x), np.floor(y), np.floor(z); fx, fy, fz = x-ix, y-iy, z-iz; i, j, k = int(ix), int(iy), int(iz)
        u = fx*fx*fx*(fx*(fx*6-15)+10); v = fy*fy*fy*(fy*(fy*6-15)+10); w = fz*fz*fz*(fz*(fz*6-15)+10); t = 0.
        for dx in range(2):
            wx = u if dx else 1-u; hx = pm[(i+dx) & 511]
            for dy in range(2):
                wy = wx*(v if dy else 1-v); hy = pm[(hx+j+dy) & 511]
                for dz in range(2):
                    g = pm[(hy+k+dz) & 511]; t += wy*(w if dz else 1-w)*(G[g, 0]*(fx-dx)+G[g, 1]*(fy-dy)+G[g, 2]*(fz-dz))
        out[n] = t
def perlin(P, seed=0):
    if seed not in _perm:
        r = np.random.default_rng(seed); g = r.normal(size=(512, 3)); g /= np.linalg.norm(g, axis=1, keepdims=True); _perm[seed] = (r.permutation(512).astype(np.int64), g.astype(np.float64)*1.6)
    pm, G = _perm[seed]; Q = np.ascontiguousarray(P, np.float64).reshape(-1, 3); out = np.empty(len(Q), f4); par(_perlin, len(Q), Q, pm, G, out); return out.reshape(np.shape(P)[:-1])
@nb.njit(nogil=True, fastmath=True, cache=True)
def _segd(lo, hi, q, A, E, iL, best):
    for n in range(lo, hi):
        m = 1e18; x = q[n, 0]; y = q[n, 1]
        for i in range(A.shape[0]):
            px = x-A[i, 0]; py = y-A[i, 1]; t = min(max((px*E[i, 0]+py*E[i, 1])*iL[i], 0.), 1.); dx = px-E[i, 0]*t; dy = py-E[i, 1]*t; m = min(m, dx*dx+dy*dy)
        best[n] = np.sqrt(m)
@nb.njit(nogil=True, fastmath=True, cache=True)
def _cells2(lo, hi, q, jx, jy, rid, W, I, V):
    for n in range(lo, hi):
        x = q[n, 0]; y = q[n, 1]; i0 = int(np.floor(x)); j0 = int(np.floor(y)); m = 1e18; bx = by = 0.; bi = 0
        for i in range(i0-1, i0+2):
            for j in range(j0-1, j0+2):
                h = ((i*73856093) ^ (j*19349663)) & 65535; sx = i+jx[h]; sy = j+jy[h]; d = (sx-x)**2+(sy-y)**2
                if d < m: m = d; bx = sx; by = sy; bi = h
        w = 1e9
        for i in range(i0-2, i0+3):
            for j in range(j0-2, j0+3):
                h = ((i*73856093) ^ (j*19349663)) & 65535; sx = i+jx[h]; sy = j+jy[h]; ex = sx-bx; ey = sy-by; L = ex*ex+ey*ey
                if L > 1e-9: w = min(w, (((sx+bx)/2-x)*ex+((sy+by)/2-y)*ey)/np.sqrt(L))
        W[n] = w; I[n] = rid[bi]; V[n, 0] = bx-x; V[n, 1] = by-y
@nb.njit(nogil=True, fastmath=True, cache=True)
def _cells3(lo, hi, q, jx, jy, jz, rid, W, I, V):
    for n in range(lo, hi):
        x = q[n, 0]; y = q[n, 1]; z = q[n, 2]; i0 = int(np.floor(x)); j0 = int(np.floor(y)); k0 = int(np.floor(z)); m = 1e18; bx = by = bz = 0.; bi = 0
        for i in range(i0-1, i0+2):
            for j in range(j0-1, j0+2):
                for k in range(k0-1, k0+2):
                    h = ((i*73856093) ^ (j*19349663) ^ (k*83492791)) & 65535; sx = i+jx[h]; sy = j+jy[h]; sz = k+jz[h]; d = (sx-x)**2+(sy-y)**2+(sz-z)**2
                    if d < m: m = d; bx = sx; by = sy; bz = sz; bi = h
        w = 1e9
        for i in range(i0-2, i0+3):
            for j in range(j0-2, j0+3):
                for k in range(k0-2, k0+3):
                    h = ((i*73856093) ^ (j*19349663) ^ (k*83492791)) & 65535; sx = i+jx[h]; sy = j+jy[h]; sz = k+jz[h]; ex = sx-bx; ey = sy-by; ez = sz-bz; L = ex*ex+ey*ey+ez*ez
                    if L > 1e-9: w = min(w, (((sx+bx)/2-x)*ex+((sy+by)/2-y)*ey+((sz+bz)/2-z)*ez)/np.sqrt(L))
        W[n] = w; I[n] = rid[bi]; V[n, 0] = bx-x; V[n, 1] = by-y; V[n, 2] = bz-z
@nb.njit(nogil=True, fastmath=True, cache=True)
def _bil(lo, hi, u, v, img, out):
    h, w, c = img.shape
    for n in range(lo, hi):
        x = (u[n]-np.floor(u[n]))*w-.5; y = (v[n]-np.floor(v[n]))*h-.5; x0 = int(np.floor(x)); y0 = int(np.floor(y)); fx = x-x0; fy = y-y0; xa = x0 % w; xb = (x0+1) % w; ya = y0 % h; yb = (y0+1) % h
        for k in range(c): out[n, k] = (img[ya, xa, k]*(1-fx)+img[ya, xb, k]*fx)*(1-fy)+(img[yb, xa, k]*(1-fx)+img[yb, xb, k]*fx)*fy
@nb.njit(nogil=True, fastmath=True, cache=True)
def _rast(q, tri, N, T, oN, oT, cov):
    h, w = cov.shape
    for t in range(tri.shape[0]):
        ax, ay = q[tri[t, 0]]; bx, by = q[tri[t, 1]]; dx, dy = q[tri[t, 2]]; de = (bx-ax)*(dy-ay)-(dx-ax)*(by-ay)
        if abs(de) < 1e-9: continue
        x0 = max(int(np.floor(min(ax, bx, dx)-.5)), 0); y0 = max(int(np.floor(min(ay, by, dy)-.5)), 0); x1 = min(int(np.ceil(max(ax, bx, dx)+.5)), w); y1 = min(int(np.ceil(max(ay, by, dy)+.5)), h)
        for j in range(y0, y1):
            for i in range(x0, x1):
                X = i+.5; Y = j+.5; v = ((X-ax)*(dy-ay)-(dx-ax)*(Y-ay))/de; u = ((bx-ax)*(Y-ay)-(X-ax)*(by-ay))/de; o = 1-u-v
                if u > -1e-3 and v > -1e-3 and o > -1e-3:
                    cov[j, i] = True
                    for k in range(3): oN[j, i, k] = o*N[tri[t, 0], k]+v*N[tri[t, 1], k]+u*N[tri[t, 2], k]; oT[j, i, k] = o*T[tri[t, 0], k]+v*T[tri[t, 1], k]+u*T[tri[t, 2], k]
@nb.njit(nogil=True, fastmath=True, cache=True)
def _inside(lo, hi, q, A, B, out):
    """even-odd test against all segments"""
    for n in range(lo, hi):
        c = False; x = q[n, 0]; y = q[n, 1]
        for i in range(A.shape[0]):
            if (A[i, 1] > y) != (B[i, 1] > y) and x < (B[i, 0]-A[i, 0])*(y-A[i, 1])/(B[i, 1]-A[i, 1])+A[i, 0]: c = not c
        out[n] = c
def fbm(P, freq, oct=4, seed=0, gain=.5):
    """~[-1,1]. freq in cycles / metre (scalar or xyz)."""
    P = np.asarray(P, f4)*np.asarray(freq, f4); a = 1; s = 0; t = 0
    for o in range(oct): s = s+a*perlin(P*2**o+o*7.3, seed+o); t += a; a *= gain
    return s/t*1.5
_jit = {}
def cells(P, size, seed=0, jit=.9):
    """jittered-grid Voronoi in 2D/3D. -> (distance to nearest wall, id random in 0..1, vector to seed)"""
    if (seed, jit) not in _jit: r = np.random.default_rng(seed); _jit[(seed, jit)] = [*(.5+(r.random((3, 65536))-.5)*jit), r.random(65536)]
    jx, jy, jz, rid = _jit[(seed, jit)]; P = np.asarray(P, np.float64); d = P.shape[-1]; q = np.ascontiguousarray(P.reshape(-1, d)/size+1000.); n = len(q); W = np.empty(n, f4); I = np.empty(n, f4); V = np.empty((n, d), f4)
    if d == 2: par(_cells2, n, q, jx, jy, rid, W, I, V)
    else: par(_cells3, n, q, jx, jy, jz, rid, W, I, V)
    sh = P.shape[:-1]; return (W*size).reshape(sh), I.reshape(sh), (V*size).reshape(P.shape)

class SDF:
    """exact signed distance to a shapely polygon (positive inside)"""
    def __init__(s, g):
        s.g = g; A = []; B = []
        for p in (g.geoms if hasattr(g, 'geoms') else [g]):
            for r in [p.exterior, *p.interiors]: c = np.asarray(r.coords); A.append(c[:-1]); B.append(c[1:])
        s.set(np.vstack(A), np.vstack(B))
    def set(s, a, b): s.a = np.ascontiguousarray(a, np.float64); s.b = np.ascontiguousarray(b, np.float64); s.e = s.b-s.a; s.il = 1/np.maximum((s.e**2).sum(1), 1e-18); return s
    def __call__(s, x, y, sign=True):
        x, y = np.broadcast_arrays(x, y); q = np.stack([x, y], -1).reshape(-1, 2).astype(np.float64); best = np.empty(len(q)); par(_segd, len(q), q, s.a, s.e, s.il, best)
        if sign: c = np.empty(len(q), np.bool_); par(_inside, len(q), q, s.a, s.b, c); best = np.where(c, best, -best)
        return best.reshape(x.shape)
def SDF_line(ls):
    """unsigned exact distance to one polyline or a list of them"""
    ls = [l for l in (ls if isinstance(ls, (list, tuple)) else [ls])]
    if not ls: return lambda x, y: np.full(np.shape(x), 9.)
    s = SDF.__new__(SDF); C = [np.asarray(l.coords) for l in ls]; s.set(np.vstack([c[:-1] for c in C]), np.vstack([c[1:] for c in C])); return lambda x, y: s(x, y, False)

class TextSDF:
    """glyph string rasterised once, sampled as a signed distance (metres, + inside). Text runs along +u, height h (metres)."""
    def __init__(s, txt, font, h, px=96, vertical=False, spacing=0):
        f = ImageFont.truetype(FONTS+font, px); ch = list(txt)
        if vertical: W = int(px*1.4); H = int(px*1.12*len(ch))+px//2; im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); [d.text((px*.2, px*.1+i*px*1.12), c, 255, f) for i, c in enumerate(ch)]
        else:
            w = [f.getlength(c)+spacing*px for c in ch]; W = int(sum(w)+px); H = int(px*1.7); im = Image.new('L', (W, H)); d = ImageDraw.Draw(im); x = px*.5
            for c, q in zip(ch, w): d.text((x, px*.2), c, 255, f); x += q
        a = np.asarray(im) > 127; s.d = (ndi.distance_transform_edt(a)-ndi.distance_transform_edt(~a)).astype(f4)*h/px; s.k = px/h
        r = np.where(a.any(1))[0]; c = np.where(a.any(0))[0]; s.cy = (r[0]+r[-1])/2; s.cx = (c[0]+c[-1])/2; s.w = (c[-1]-c[0])/s.k; s.h = (r[-1]-r[0])/s.k
    def __call__(s, u, v):
        """u along the text, v up; (0,0) = centre of the text"""
        return ndi.map_coordinates(s.d, [s.cy-v*s.k, s.cx+u*s.k], order=1, cval=-1., mode='constant')

_ph = {}
def ph(name, u, v, scale, m='Diffuse'):
    """sample a Poly Haven tile; scale = metres per repeat; returns sRGB 0..1 (n,3) or grey"""
    k = (name, m)
    if k not in _ph:
        p = next(PH+name+'/'+m+e for e in ('.jpg', '.png') if os.path.exists(PH+name+'/'+m+e)); im = np.asarray(Image.open(p).convert('RGB'), f4)/255; _ph[k] = im if m == 'Diffuse' else im[..., 0]
    a = _ph[k]; a = a if a.ndim == 3 else a[..., None]; u, v = np.broadcast_arrays(np.asarray(u, np.float64)/scale, -np.asarray(v, np.float64)/scale); out = np.empty((u.size, a.shape[2]), f4)
    par(_bil, u.size, np.ascontiguousarray(u).ravel(), np.ascontiguousarray(v).ravel(), a, out); return out.reshape(u.shape+(3,)) if a.shape[2] == 3 else out.reshape(u.shape)

# ---------------- charts ----------------
class Chart:
    """st (n,2) chart coordinates in metres, tris, pos(s,t,h)->xyz, detail(c)->height, paint(c)->dict(col,rough,metal[,emit])"""
    def __init__(s, name, st, tri, pos, detail=None, paint=None, dens=1., flat=False, part='', N=None, P=None, maxd=None):
        s.name = name; s.st = np.asarray(st, float); s.tri = np.asarray(tri, int); s.pos = pos; s.detail = detail; s.paint = paint; s.dens = dens; s.flat = flat; s.part = part or name; s.m = {}
        e = 2e-5; S, T = s.st.T
        if P is None: P = pos(S, T, 0*S)
        a = pos(S+e, T, 0*S)-pos(S-e, T, 0*S); b = pos(S, T+e, 0*S)-pos(S, T-e, 0*S); s.Ps = a/(2*e)
        if N is None:
            N = np.cross(a, b); L = np.linalg.norm(N, axis=1); bad = L < 1e-14
            if bad.any():
                fn = np.zeros_like(P); q = np.cross(P[s.tri[:, 1]]-P[s.tri[:, 0]], P[s.tri[:, 2]]-P[s.tri[:, 0]]); [np.add.at(fn, s.tri[:, k], q) for k in range(3)]
                N[bad] = fn[bad]
            N = norm(N)
        s.P = P; s.N = N
        fn = np.cross(P[s.tri[:, 1]]-P[s.tri[:, 0]], P[s.tri[:, 2]]-P[s.tri[:, 0]]); ar = np.linalg.norm(fn, axis=1); s.tri = s.tri[ar > 1e-10]; fn = fn[ar > 1e-10]
        fl = (fn*N[s.tri].sum(1)).sum(1) < 0; s.tri[fl] = s.tri[fl][:, ::-1]
        T_ = s.Ps-N*(s.Ps*N).sum(1, keepdims=True); bad = np.linalg.norm(T_, axis=1) < 1e-6; T_[bad] = np.cross(N[bad], [0.3, .1, .9]); s.T = norm(T_)
        s.lo = s.st.min(0); s.hi = s.st.max(0)

def xform(f, *charts):
    """apply a rigid/bending map P->P' to charts (positions, normals recomputed)"""
    out = []
    for c in charts:
        for q in (c if isinstance(c, (list, tuple)) else [c]):
            p0 = q.pos; pos = (lambda p0: lambda s, t, h: f(p0(s, t, h)))(p0)
            if q.flat:
                e = 1e-5; P = f(q.P); n = norm(f(q.P+q.N*e)-P); out.append(Chart(q.name, q.st, q.tri, pos, q.detail, q.paint, q.dens, True, q.part, N=n, P=P))
            else: out.append(Chart(q.name, q.st, q.tri, pos, q.detail, q.paint, q.dens, False, q.part, P=f(q.P)))
    return out
def rigid(rot=None, off=(0, 0, 0), sc=1.):
    from scipy.spatial.transform import Rotation as R
    M = np.eye(3) if rot is None else R.from_euler('xyz', rot, degrees=True).as_matrix(); o = np.asarray(off, float)
    return lambda P: P@(M.T*sc)+o

def _ring(c, tol, step, ky):
    """simplify + resample a closed ring for the low mesh"""
    r = sg.LinearRing(c).simplify(tol); p = np.asarray(r.coords); out = []
    for a, b in zip(p[:-1], p[1:]):
        d = b-a; k = max(1, int(np.ceil(np.hypot(d[0], d[1]/ky)/step))); out += [a+d*i/k for i in range(k)]
    return np.array(out)
def cdt(g, step, tol=.0008, ky=1., feats=(), bstep=None, inner=.6):
    """conforming Delaunay of polygon g; ky stretches triangles along y. -> pts, tris, rings(list of index arrays), boundary mask"""
    rings = []; pts = []
    for r in [g.exterior, *g.interiors]: c = _ring(np.asarray(r.coords), tol, bstep or step, ky); rings.append([len(pts)+i for i in range(len(c))]); pts += list(c)
    nb = len(pts); segs = [(r[i], r[(i+1) % len(r)]) for r in rings for i in range(len(r))]; B = sg.Polygon(np.array(pts)[rings[0]], [np.array(pts)[r] for r in rings[1:]])
    if not B.is_valid: print('   cdt: simplified polygon invalid, tol too big', shapely.is_valid_reason(B))
    F = []
    for l in feats:
        l = np.asarray(l, float)
        for a, b in zip(l[:-1], l[1:]): d = b-a; k = max(1, int(np.ceil(np.hypot(d[0], d[1]/ky)/step))); F += [a+d*i/k for i in range(k)]
        F.append(l[-1])
    x0, y0, x1, y1 = g.bounds; dy = step*ky*.866; G = [(x0+(i+.5*(j % 2))*step, y0+j*dy) for j in range(int((y1-y0)/dy)+2) for i in range(int((x1-x0)/step)+2)]
    S = np.array([1, 1/ky]); bt = cKDTree(np.array(pts)*S); keep = []
    F = [f for f in F if B.contains(sg.Point(f)) and bt.query(f*S)[0] > step*.25]; ft = cKDTree(np.array(F)*S) if F else None
    for q in G:
        q = np.array(q)
        if B.contains(sg.Point(q)) and bt.query(q*S)[0] > step*inner and (ft is None or ft.query(q*S)[0] > step*inner): keep.append(q)
    pts = [np.array(p) for p in pts]+F+keep; segs = list(segs)
    for it in range(12):
        A = np.array(pts); D = Delaunay(A*S); E = {tuple(sorted((t[i], t[j]))) for t in D.simplices for i, j in ((0, 1), (1, 2), (2, 0))}; miss = [s for s in segs if tuple(sorted(s)) not in E]
        if not miss: break
        for a, b in miss:
            n = len(pts); pts.append((pts[a]+pts[b])/2); segs.remove((a, b)); segs += [(a, n), (n, b)]
            for r in rings:
                if a in r and b in r:
                    i = r.index(a)
                    if r[(i+1) % len(r)] == b: r.insert(i+1, n)
    A = np.array(pts); T = D.simplices; c = A[T].mean(1); T = T[shapely.contains_xy(B, c[:, 0], c[:, 1])]; bd = np.zeros(len(A), bool)
    for r in rings: bd[r] = True
    return A, T, rings, bd

def slab(name, g, z, step=.02, tol=.0008, ky=1., feats=(), bstep=None, detail=None, paint=None, dens=1., wall='auto', wdetail=None, wpaint=None, back=True, backz=None, split=None, wdens=None, sides='fb', bdetail=None, bpaint=None, wmax=.22):
    """two faced plate over polygon g with half thickness z(x,y). Front/back charts + rim walls where the rim is thick."""
    A, T, rings, bd = cdt(g, step, tol, ky, feats, bstep); out = []; x, y = A.T; bz = backz or z
    fp = lambda s, t, h: np.stack([s, t, z(s, t)+h], -1); bp = lambda s, t, h: np.stack([-s, t, -bz(-s, t)-h], -1)
    P = fp(x, y, 0*x); Pb = bp(-x, y, 0*x); zb = np.abs(P[bd, 2]).max(); sharp = zb < 6e-4 and np.abs(Pb[bd, 2]).max() < 6e-4
    if (sharp and wall == 'auto') or wall is False: P[bd, 2] = 0; Pb[bd, 2] = 0
    cuts = [(-1e9, 1e9)] if split is None else list(zip([-1e9, *split], [*split, 1e9]))
    for k, (lo, hi) in enumerate(cuts):
        c = A[T][:, :, 1].mean(1); sel = T[(c >= lo) & (c < hi)]
        if not len(sel): continue
        u, inv = np.unique(sel, return_inverse=True); tr = inv.reshape(-1, 3); sfx = '' if split is None else str(k)
        if 'f' in sides: out.append(Chart(name+'F'+sfx, A[u], tr, fp, detail, paint, dens, part=name, P=P[u]))
        if 'b' in sides and back: out.append(Chart(name+'B'+sfx, A[u]*[-1, 1], tr, bp, bdetail or detail, bpaint or paint, dens, part=name, P=Pb[u]))
    if wall and not sharp:
        for k, r in enumerate(rings):
            Q = A[r]; n = len(r); hf = z(Q[:, 0], Q[:, 1]); hb = bz(Q[:, 0], Q[:, 1])
            if max(hf.max(), hb.max()) < 6e-4: continue
            ar = .5*np.sum(Q[:, 0]*np.roll(Q[:, 1], -1)-np.roll(Q[:, 0], -1)*Q[:, 1]); sgn = np.sign(ar)*(1 if k == 0 else 1)
            out_n = 1 if k == 0 else -1; d = np.roll(Q, -1, 0)-Q; L = np.hypot(*d.T); en = np.stack([d[:, 1], -d[:, 0]], 1)/L[:, None]*sgn*out_n; al = np.concatenate([[0], np.cumsum(L)])
            pn = np.roll(en, 1, 0); hard = (pn*en).sum(1) < .75; vn = norm(pn+en); st = []; Nn = []; Pp = []; tr = []; dr = np.sign(ar)*out_n
            seg_ = []
            for i in range(n):
                j = (i+1) % n; na = en[i] if hard[i] else vn[i]; nb_ = en[i] if hard[j] else vn[j]; b0 = len(st)
                for (q, nn, a, f, b) in ((Q[i], na, al[i], hf[i], hb[i]), (Q[j], nb_, al[i+1], hf[j], hb[j])):
                    st += [(a*dr, -b), (a*dr, f)]; Nn += [(*nn, 0)]*2; Pp += [(*q, -b), (*q, f)]
                tr += [(b0, b0+1, b0+2), (b0+1, b0+3, b0+2)]
                if max(hf[i], hf[j], hb[i], hb[j]) > 2e-4: seg_.append(i)
            Qc = np.vstack([Q, Q[:1]]); pos = (lambda Qc, al, dr: lambda s, t, h: np.stack([np.interp(s*dr, al, Qc[:, 0]), np.interp(s*dr, al, Qc[:, 1]), t], -1))(Qc, al, dr)
            st = np.array(st); tr = np.array(tr); Nn = np.array(Nn, float); Pp = np.array(Pp, float); runs = []
            for i in seg_:
                if runs and runs[-1][-1] == i-1 and al[i+1]-al[runs[-1][0]] <= wmax: runs[-1].append(i)
                else: runs.append([i])
            for m_, ru in enumerate(runs):
                v = np.concatenate([np.arange(4*i, 4*i+4) for i in ru]); tt = np.concatenate([tr[2*i:2*i+2] for i in ru]); re = np.zeros(len(st), int); re[v] = np.arange(len(v)); out.append(Chart(f'{name}W{k}_{m_}', st[v], re[tt], pos, wdetail, wpaint or paint, wdens or dens, True, name, N=Nn[v], P=Pp[v]))
    return out

def tube(name, C, a, b=None, X=(1, 0, 0), n=2., seg=16, rings=None, detail=None, paint=None, dens=1., closed=False, twist=None, nr=400):
    """swept super-ellipse. C: (m,3) centre line knots; a,b radii per knot (along X and along axis x X); rings: indices/params (0..1) of the low mesh rings."""
    C = np.asarray(C, float); m = len(C); a = np.broadcast_to(np.asarray(a, float), m); b = a if b is None else np.broadcast_to(np.asarray(b, float), m); nn = np.broadcast_to(np.asarray(n, float), m); u = np.linspace(0, 1, m)
    if rings is None: rings = u
    # dense table through the knots
    from scipy.interpolate import PchipInterpolator
    tt = np.unique(np.round(np.concatenate([np.linspace(0, 1, nr), u, np.asarray(rings, float)]), 5)); f = lambda v: PchipInterpolator(u, v)(tt) if m > 2 else np.interp(tt, u, v)
    Cd = np.stack([f(C[:, k]) for k in range(3)], 1); ad = f(a); bd = f(b); nd = np.interp(tt, u, nn); dC = np.gradient(Cd, tt, axis=0)
    if closed: dC[0] = dC[-1] = dC[0]+dC[-1]
    ax = norm(dC); X = np.broadcast_to(np.asarray(X, float), (len(tt), 3)) if not callable(X) else X(tt); Xd = norm(X-ax*(X*ax).sum(1, keepdims=True)); Zd = np.cross(Xd, ax)  # X x axis
    if twist is not None: w = np.interp(tt, u, twist)[:, None]; Xd, Zd = Xd*np.cos(w)+Zd*np.sin(w), Zd*np.cos(w)-Xd*np.sin(w)
    ds = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Cd, axis=0), axis=1)+np.abs(np.diff(ad))*.7)]); Lc = np.pi*(ad.max()+bd.max()); g = lambda v, t: np.interp(t, ds, v)
    def pos(s, t, h):
        th = -2*np.pi*np.asarray(s)/Lc; t = np.asarray(t); c, sn = np.cos(th), np.sin(th); A, B, E = g(ad, t), g(bd, t), g(nd, t)
        r = (np.abs(c/np.maximum(A, 1e-6))**E+np.abs(sn/np.maximum(B, 1e-6))**E)**(-1/E)+h; x, z = r*c, -r*sn
        return np.stack([g(Cd[:, k], t)+x*g(Xd[:, k], t)-z*g(Zd[:, k], t) for k in range(3)], -1)
    rt = np.interp(rings, tt, ds); st = np.array([(j/seg*Lc, r) for r in rt for j in range(seg+1)]); w = seg+1
    tr = [q for i in range(len(rt)-1) for j in range(seg) for q in ((i*w+j, i*w+j+1, (i+1)*w+j), (i*w+j+1, (i+1)*w+j+1, (i+1)*w+j))]
    # outward orientation check
    e = 1e-5; tm = np.array([rt[len(rt)//2]]); s0 = np.array([0.]); nrm = np.cross(pos(s0+e, tm, 0*s0)-pos(s0-e, tm, 0*s0), pos(s0, tm+e, 0*s0)-pos(s0, tm-e, 0*s0))[0]; rad = pos(s0, tm, 0*s0)[0]-np.array([np.interp(tm[0], ds, Cd[:, k]) for k in range(3)])
    if nrm@rad < 0: q = pos; pos = lambda s, t, h: q(-np.asarray(s), t, h)
    ch = Chart(name, st, tr, pos, detail, paint, dens); ch.Lc = Lc; ch.ds = ds; ch.tt = tt
    ch.y2t = lambda y: np.interp(y, Cd[:, 1], ds) if Cd[-1, 1] > Cd[0, 1] else np.interp(-np.asarray(y), -Cd[:, 1], ds)
    return ch

# ---------------- atlas + textures ----------------
def pack(charts, W, H, pad=6, rot=True):
    import rectpack
    dims = [(c.hi-c.lo)*c.dens for c in charts]
    def attempt(k):
        p = rectpack.newPacker(rotation=rot, sort_algo=rectpack.SORT_LSIDE, pack_algo=rectpack.MaxRectsBssf); [p.add_rect(int(np.ceil(d[0]*k))+2*pad, int(np.ceil(d[1]*k))+2*pad, i) for i, d in enumerate(dims)]; p.add_bin(W, H); p.pack()
        return p.rect_list() if len(p.rect_list()) == len(dims) else None
    lo, hi, best = 10., 20000., None
    for _ in range(26):
        k = (lo+hi)/2; r = attempt(k)
        if r: lo = k; best = (k, r)
        else: hi = k
    k, r = best
    for _, x, y, w, h, i in r:
        c = charts[i]; d = dims[i]; c.k = k*c.dens; c.rect = (x, H-y-h, w, h); c.rot = (w, h) != (int(np.ceil(d[0]*k))+2*pad, int(np.ceil(d[1]*k))+2*pad); c.pad = pad
    print(f'   atlas {W}x{H}: {k/1000:.2f} px/mm, fill {sum((d[0]*k)*(d[1]*k) for d in dims)/W/H:.0%}'); return k
def to_px(c, st):
    """chart coords -> pixel coords (x right, y down) in the atlas"""
    x, y, w, h = c.rect; q = (st-c.lo)*c.k; p = c.pad
    return np.stack([x+p+q[..., 1], y+p+q[..., 0]], -1) if c.rot else np.stack([x+p+q[..., 0], y+h-p-q[..., 1]], -1)
def uv_of(c, W, H): return to_px(c, c.st)/[W, H]
def grid(c):
    x, y, w, h = c.rect; X, Y = np.meshgrid(np.arange(w)+.5, np.arange(h)+.5); p = c.pad
    return (c.lo[0]+(Y-p)/c.k, c.lo[1]+(X-p)/c.k) if c.rot else (c.lo[0]+(X-p)/c.k, c.lo[1]+(h-p-Y)/c.k)
def raster_tbn(c):
    """low-poly interpolated normal/tangent per texel, extended outside by nearest"""
    x, y, w, h = c.rect; q = to_px(c, c.st)-[x, y]; N = np.zeros((h, w, 3), f4); T = np.zeros((h, w, 3), f4); cov = np.zeros((h, w), bool)
    tv = c.T  # tangent = +image-x direction
    if c.rot: tv = -np.cross(c.N, c.T)*-1
    c.Tuv = tv
    _rast(np.ascontiguousarray(q, np.float64), c.tri.astype(np.int64), np.ascontiguousarray(c.N, np.float64), np.ascontiguousarray(tv, np.float64), N, T, cov)
    if not cov.all():
        i = ndi.distance_transform_edt(~cov, return_distances=False, return_indices=True); N = N[i[0], i[1]]; T = T[i[0], i[1]]
    else: i = None
    N = norm(N); T = norm(T-N*(T*N).sum(-1, keepdims=True)); return N, T, cov, i

class Cx:
    """per-chart texel context handed to detail()/paint()"""
    def curv(s, r):
        """mean curvature of the detailed surface blurred over r metres (convex > 0), dimensionless ~[-1,1]"""
        k = max(r*s.k, .6); H = ndi.gaussian_filter(s.Hn, k); return H*r
def render(charts, W, H, ao=None, normal_strength=1., verbose=False):
    col = np.zeros((H, W, 3), f4); orm = np.zeros((H, W, 3), f4); nrm = np.zeros((H, W, 3), f4); nrm[:] = (.5, .5, 1); emi = np.zeros((H, W), f4); extra = {}
    for c in charts:
        x, y, w, h = c.rect; s, t = grid(c); q = Cx(); q.s, q.t, q.k, q.chart, q.m = s.astype(float), t.astype(float), c.k, c, {}; q.part = c.part; q.name = c.name
        q.x = q.s if not c.name.rstrip('0123456789').endswith('B') else -q.s; q.y = q.t; P0 = c.pos(q.s, q.t, 0*q.s); q.P0 = P0
        q.h = np.zeros_like(q.s) if c.detail is None else np.asarray(c.detail(q), float)
        Nl, Tl, cov, idx = raster_tbn(c); Bl = np.cross(Nl, Tl); e = 1/c.k
        dax = lambda A: np.gradient(A, axis=1); day = lambda A: np.gradient(A, axis=0)
        if c.flat:  # walls: lo normal + detail gradient
            gx, gy = dax(q.h)/e, -day(q.h)/e; n = norm(np.stack([-gx, -gy, np.ones_like(gx)], -1)); q.P = P0
        else:
            q.P = c.pos(q.s, q.t, q.h); Px, Py = dax(q.P), -day(q.P); Nh = np.cross(Px, Py); L = np.linalg.norm(Nh, axis=-1, keepdims=True); Nh = np.where(L > 1e-16, Nh/np.maximum(L, 1e-16), Nl)
            n = np.stack([(Nh*Tl).sum(-1), (Nh*Bl).sum(-1), (Nh*Nl).sum(-1)], -1); bad = n[..., 2] < .05; n[..., 2] = np.maximum(n[..., 2], .05); n = norm(n)
        if idx is not None: n = n[idx[0], idx[1]]
        q.N = norm(n[..., :1]*Tl+n[..., 1:2]*Bl+n[..., 2:]*Nl)
        # curvature: divergence of the world normal along the surface, minus nothing (macro + detail)
        Px, Py = dax(q.P), -day(q.P); lx = np.maximum((Px*Px).sum(-1), (e*.2)**2); ly = np.maximum((Py*Py).sum(-1), (e*.2)**2); q.Hn = np.clip((dax(q.N)*Px).sum(-1)/lx+(-day(q.N)*Py).sum(-1)/ly, -4000, 4000)/2
        if idx is not None: q.Hn = q.Hn[idx[0], idx[1]]
        q.ao = np.ones_like(s) if ao is None else ao[y:y+h, x:x+w]
        r = c.paint(q); C = np.clip(r['col'], 0, 1)
        sl = (slice(y, y+h), slice(x, x+w)); O = np.stack([np.clip(q.ao*r.get('occ', 1.), 0, 1), np.clip(r['rough'], .04, 1)*np.ones_like(s), np.clip(r['metal'], 0, 1)*np.ones_like(s)], -1); E = r.get('emit', np.zeros_like(s))*np.ones_like(s)
        if idx is not None: C = C[idx[0], idx[1]]; O = O[idx[0], idx[1]]; E = E[idx[0], idx[1]]
        col[sl] = C; orm[sl] = O; nrm[sl] = n*.5+.5; emi[sl] = E
        for kx, v in r.get('extra', {}).items(): v = v if idx is None else v[idx[0], idx[1]]; extra.setdefault(kx, np.zeros((H, W), f4))[sl] = v
        if verbose: print('     ', c.name, w, h)
    return dict(c=col, orm=orm, n=nrm, e=emi, **extra)

def img(a, fmt='JPEG', q=93):
    a = np.clip(a*255+.5, 0, 255).astype(np.uint8); b = io.BytesIO(); Image.fromarray(a).save(b, fmt, **(dict(quality=q, subsampling=0) if fmt == 'JPEG' else dict(optimize=False, compress_level=7))); return b.getvalue(), 'image/jpeg' if fmt == 'JPEG' else 'image/png'

def write_glb(path, groups):
    """groups: list of dict(name, charts, W, H, maps|None, material(dict overrides), images names). One mesh node per group."""
    w = kit.Writer(); nodes = []; meshes = []; mats = []; images = []; texs = []; tot = 0; stem = os.path.basename(path)[:-4]
    def tex(name, a, fmt, q=93):
        b, m = img(a, fmt, q); images.append(dict(name=name, bufferView=w.view(b), mimeType=m)); texs.append(dict(source=len(images)-1, sampler=0)); return dict(index=len(texs)-1)
    for g in groups:
        ch = g['charts']; o = 0; P = []; N = []; T = []; U = []; I = []; C = []
        for c in ch:
            if not hasattr(c, 'Tuv'): c.Tuv = c.T if not getattr(c, 'rot', False) else np.cross(c.N, c.T)
            P.append(c.P); N.append(c.N); T.append(c.Tuv); U.append(uv_of(c, g['W'], g['H']) if 'uv' not in g else g['uv'](c)); I.append(c.tri+o); o += len(c.P)
            if 'color' in g: C.append(g['color'](c))
        P, N, T, U, I = map(np.vstack, (P, N, T, U, I)); tot += len(I); T4 = np.hstack([T, np.ones((len(T), 1))])
        at = dict(POSITION=w.acc(P.astype('f4'), 'VEC3', 34962, True), NORMAL=w.acc(N.astype('f4'), 'VEC3', 34962), TANGENT=w.acc(T4.astype('f4'), 'VEC4', 34962), TEXCOORD_0=w.acc(U.astype('f4'), 'VEC2', 34962))
        if C: at['COLOR_0'] = w.acc(np.vstack(C).astype('f4'), 'VEC4', 34962)
        m = dict(name=g['name'], pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=1, roughnessFactor=1)); mp = g.get('maps')
        if mp:
            sfx = g.get('sfx', ''); m['pbrMetallicRoughness'].update(baseColorTexture=tex('c'+sfx, mp['c'], 'JPEG'), metallicRoughnessTexture=tex('orm'+sfx, mp['orm'], 'JPEG', 90)); m['occlusionTexture'] = dict(m['pbrMetallicRoughness']['metallicRoughnessTexture']); m['normalTexture'] = tex('n'+sfx, mp['n'], 'PNG')
            if mp['e'].max() > 0: m['emissiveTexture'] = tex('e'+sfx, np.repeat(np.asarray(mp['e'])[..., None], 3, -1), 'PNG'); m['emissiveFactor'] = g.get('emissive', [1, .33, .07]); m['extensions'] = dict(KHR_materials_emissive_strength=dict(emissiveStrength=g.get('estr', 4.)))
        for k, v in g.get('material', {}).items():
            if k == 'pbrMetallicRoughness': m[k].update(v)
            elif k == 'extensions': m.setdefault(k, {}).update(v)
            else: m[k] = v
        mats.append(m); meshes.append(dict(name=g['name'], primitives=[dict(attributes=at, indices=w.acc(I.reshape(-1).astype('u4'), 'SCALAR', 34963), material=len(mats)-1)])); nodes.append(dict(name=g['name'], mesh=len(meshes)-1))
    ext = sorted({k for m in mats for k in m.get('extensions', {})})
    w.j.update(nodes=nodes, meshes=meshes, materials=mats, scenes=[dict(name=stem, nodes=list(range(len(nodes))))], scene=0)
    if images: w.j.update(images=images, textures=texs, samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)])
    if ext: w.j['extensionsUsed'] = ext
    w.save(path); return tot

# ---------------- smart materials (sRGB albedo) ----------------
def nz(q, f, o=4, seed=0): return fbm(q.P0, f, o, seed)
def scratches(q, n=200, L=(.01, .06), seed=0, ang=None, w=1):
    """thin random line mask in chart space"""
    r = np.random.default_rng(seed+zlib.crc32(q.name.encode())); h, wd = q.s.shape; im = Image.new('L', (wd, h)); d = ImageDraw.Draw(im); up = (1, 0) if q.chart.rot else (0, 1)
    for _ in range(n):
        x, y = r.random(2)*[wd, h]; a = r.random()*np.pi if ang is None else np.radians(ang)+r.normal()*.25; a += 0 if not q.chart.rot else np.pi/2; l = (L[0]+(L[1]-L[0])*r.random()**2)*q.k; d.line((x, y, x+np.cos(a)*l, y+np.sin(a)*l), fill=int(60+195*r.random()), width=w)
    return ndi.gaussian_filter(np.asarray(im, f4)/255, .45)
def edge_wear(q, r=.0012, amt=1., seed=5):
    c = q.curv(r)+.35*q.curv(r*4); return np.clip(sstep(.12, .75, c*amt*(1+.7*nz(q, 60, 3, seed))+.12*nz(q, 25, 3, seed+1)), 0, 1)
def cavity(q, r=.002, amt=1.): return np.clip(sstep(.05, .8, -(q.curv(r)+.4*q.curv(r*4))*amt)+(1-q.ao)*.55, 0, 1)
def rust_layer(q, seed=0, amt=1., tone=1.):
    """dull, dark, flaking rust; orange only in fresh spots"""
    a = ph('rusty_metal_02', q.s+seed*.21, q.t+.07*seed, .28).mean(-1); b = ph('rust_coarse_01', q.s*1.1+.3, q.t+seed*.17, .24).mean(-1); v = np.clip(.42+1.5*(a-.24)+.7*(b-.33)+.38*nz(q, 60, 4, seed+4)+.25*nz(q, 13, 3, seed+6), 0, 1)
    C = lerp(np.array([.085, .068, .060], f4), np.array([.265, .185, .135], f4), sstep(.1, .8, v)[..., None]); C = mix(C, (.43, .265, .140), sstep(.74, 1.0, v)*.6); C = mix(C, (.30, .275, .25), sstep(.25, .8, nz(q, 34, 3, seed+11))*.55); return dict(col=C*tone, rough=.93-.12*v, metal=.05+0*v)
def steel(q, base=(.50, .50, .51), dark=(.17, .165, .165), rough=.36, wear=1., grime=.75, rust=.15, scr=1., rustcol=(.30, .155, .08), seed=0, pits=.0, tile=.35, edge=None):
    """aged steel: photographic tone variation, dark patina in cavities, polished edges, scratches, rust blooms"""
    lum = ph('metal_plate_02', q.s+seed*.37, q.t, tile).mean(-1); lum = (lum-.36)*1.6; r2 = ph('rust_coarse_01', q.s+.13+seed*.2, q.t+.4, tile*.8).mean(-1)-.33; n = nz(q, 9, 4, seed); f = nz(q, 70, 3, seed+3)
    pat = np.clip(.46+.55*n+.9*lum+.5*r2+.12*f, 0, 1); C = lerp(np.asarray(base, f4), np.asarray(dark, f4), (pat*.72)[..., None]); R = rough+.20*pat+.10*lum+.05*f; M = np.ones_like(pat)
    s1 = scratches(q, int(260*scr), (.006, .05), seed) if scr else 0*pat; C = C*(1+.35*s1[..., None]); R = R-.08*s1
    cv = cavity(q); C = mix(C, np.asarray(dark, f4)*.42, cv*grime); R = lerp(R, .82, cv*grime); M = M*(1-.6*cv*grime)
    if rust > 0:
        rm = sstep(1-rust, 1-rust+.35, .5+.55*nz(q, 14, 5, seed+9)+.45*r2+.35*cv); rc = rust_layer(q, seed)['col']; C = mix(C, rc, rm*.9); R = lerp(R, .88, rm); M = M*(1-.9*rm)
    else: rm = 0*pat
    ew = edge_wear(q, amt=wear) if wear else 0*pat
    if edge is not None: ew = np.maximum(ew, edge)
    C = mix(C, np.clip(np.asarray(base, f4)*1.32, 0, .85), ew*(1-.5*rm)); R = lerp(R, .27, ew*.85); M = np.maximum(M, ew*.95)
    return dict(col=C, rough=R, metal=M, rust=rm, wear=ew, cav=cv)
def bronze(q, base=(.52, .40, .24), dark=(.13, .10, .07), rough=.38, green=.25, seed=0, **k):
    r = steel(q, base, dark, rough, rust=0, seed=seed, **k); g = sstep(.35, .9, .4+.6*nz(q, 22, 4, seed+31)+.5*r['cav']-.2)*green; r['col'] = mix(r['col'], (.16, .235, .20), g); r['rough'] = lerp(r['rough'], .85, g); r['metal'] = r['metal']*(1-.8*g); return r
def leather(q, base=(.15, .095, .065), rough=.62, wear=1., seed=0, tile=.16):
    t = ph('brown_leather', q.s+seed*.3, q.t, tile); l = (t.mean(-1)-.17)*2.2; n = nz(q, 18, 4, seed); cv = cavity(q, .0016); ew = edge_wear(q, .0016, .8*wear, seed+2); C = np.asarray(base, f4)*(1+.45*n+1.3*l)[..., None]
    C = mix(C, np.asarray(base, f4)*.28, cv*.85); C = mix(C, np.asarray(base, f4)*1.9+.03, ew*.55); return dict(col=C, rough=np.clip(rough+.18*n-.22*ew+.25*cv, .25, 1), metal=np.zeros_like(n), cav=cv, wear=ew)
def wood(q, base=(.20, .15, .115), rough=.72, seed=0, tile=.6, name='rough_wood', along='t', contrast=1.):
    u, v = (q.s, q.t) if along == 't' else (q.t, q.s); t = ph(name, u+seed*.31, v+seed*.17, tile); l = t.mean(-1); m = l.mean(); C = t/np.maximum(t.mean((0, 1)), .02)*np.asarray(base, f4); C = np.asarray(base, f4)+(C-np.asarray(base, f4))*contrast
    n = nz(q, 6, 4, seed); cv = cavity(q, .003); ew = edge_wear(q, .002, 1, seed); C = C*(1+.28*n)[..., None]; C = mix(C, np.asarray(base, f4)*.2, cv*.85); C = mix(C, np.asarray(base, f4)*1.7+.04, ew*.45)
    return dict(col=C, rough=np.clip(rough-.25*(l-m)+.2*cv, .3, 1), metal=np.zeros_like(l), cav=cv, wear=ew, lum=l-m)
def woodh(u, v, tile=.6, name='rough_wood', seed=0): return ph(name, u+seed*.31, v+seed*.17, tile, 'Displacement')-.5
def over(a, b, m):
    """blend material b over a with mask m"""
    r = dict(a); r['col'] = a['col']*(1-m[..., None])+b['col']*m[..., None]
    for k in ('rough', 'metal'): r[k] = a[k]*(1-m)+b[k]*m
    return r
