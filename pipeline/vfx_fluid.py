"""Small 3D fluid solver (numba + spectral projection) that bakes the VFX flipbooks from scratch: no third-party footage.
  python vfx_fluid.py sim <puff|fire|lick|roll> [seed]     -> $VFX_WORK/sim_<name>.npz (uint8 volumes)
  python vfx_fluid.py bake <puff|fire|lick|roll>           -> game/vfx/tex/<...>.png   (8x8 cells)
puff/roll: A = light from right, left, top + opacity ; B = light from bottom, back(rim), front + heat.   fire/lick: R heat, G opacity, B sharp core."""
import os, sys, time
os.environ.setdefault('NUMBA_NUM_THREADS', '2'); os.environ.setdefault('OMP_NUM_THREADS', '2')
import numpy as np, numba as nb, scipy.fft as sf
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
import tempfile
S = os.environ.get('VFX_WORK') or os.path.join(tempfile.gettempdir(), 'vfx_work'); os.makedirs(S, exist_ok=True)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'vfx', 'tex')

@nb.njit(parallel=True, fastmath=True, cache=True)
def advect(fs, out, u, v, w, dt):  # fs [F,x,y,z], clamps at the border, fields fade there
    F, X, Y, Z = fs.shape
    for i in nb.prange(X):
        for j in range(Y):
            for k in range(Z):
                x = min(max(i - dt * u[i, j, k], 0.0), X - 1.001); y = min(max(j - dt * v[i, j, k], 0.0), Y - 1.001); z = min(max(k - dt * w[i, j, k], 0.0), Z - 1.001)
                a = int(x); b = int(y); c = int(z); fx = x - a; fy = y - b; fz = z - c
                for f in range(F):
                    g = fs[f]
                    out[f, i, j, k] = ((g[a, b, c] * (1 - fz) + g[a, b, c + 1] * fz) * (1 - fy) + (g[a, b + 1, c] * (1 - fz) + g[a, b + 1, c + 1] * fz) * fy) * (1 - fx) + \
                        ((g[a + 1, b, c] * (1 - fz) + g[a + 1, b, c + 1] * fz) * (1 - fy) + (g[a + 1, b + 1, c] * (1 - fz) + g[a + 1, b + 1, c + 1] * fz) * fy) * fx

@nb.njit(parallel=True, fastmath=True, cache=True)
def correct(f0, f1, back, u, v, w, dt, out):  # MacCormack correction with local clamping
    F, X, Y, Z = f0.shape
    for i in nb.prange(X):
        for j in range(Y):
            for k in range(Z):
                a = int(min(max(i - dt * u[i, j, k], 0.0), X - 1.001)); b = int(min(max(j - dt * v[i, j, k], 0.0), Y - 1.001)); c = int(min(max(k - dt * w[i, j, k], 0.0), Z - 1.001))
                for f in range(F):
                    lo = 1e9; hi = -1e9
                    for p in range(2):
                        for q in range(2):
                            for r in range(2):
                                t = f0[f, a + p, b + q, c + r]; lo = min(lo, t); hi = max(hi, t)
                    out[f, i, j, k] = min(max(f1[f, i, j, k] + 0.5 * (f0[f, i, j, k] - back[f, i, j, k]), lo), hi)

@nb.njit(parallel=True, fastmath=True, cache=True)
def confine(u, v, w, eps, dt):
    X, Y, Z = u.shape; ox = np.zeros_like(u); oy = np.zeros_like(u); oz = np.zeros_like(u); m = np.zeros_like(u)
    for i in nb.prange(1, X - 1):
        for j in range(1, Y - 1):
            for k in range(1, Z - 1):
                a = 0.5 * ((w[i, j + 1, k] - w[i, j - 1, k]) - (v[i, j, k + 1] - v[i, j, k - 1])); b = 0.5 * ((u[i, j, k + 1] - u[i, j, k - 1]) - (w[i + 1, j, k] - w[i - 1, j, k])); c = 0.5 * ((v[i + 1, j, k] - v[i - 1, j, k]) - (u[i, j + 1, k] - u[i, j - 1, k]))
                ox[i, j, k] = a; oy[i, j, k] = b; oz[i, j, k] = c; m[i, j, k] = (a * a + b * b + c * c) ** 0.5
    for i in nb.prange(2, X - 2):
        for j in range(2, Y - 2):
            for k in range(2, Z - 2):
                a = m[i + 1, j, k] - m[i - 1, j, k]; b = m[i, j + 1, k] - m[i, j - 1, k]; c = m[i, j, k + 1] - m[i, j, k - 1]; l = (a * a + b * b + c * c) ** 0.5 + 1e-5; a /= l; b /= l; c /= l
                u[i, j, k] += dt * eps * (b * oz[i, j, k] - c * oy[i, j, k]); v[i, j, k] += dt * eps * (c * ox[i, j, k] - a * oz[i, j, k]); w[i, j, k] += dt * eps * (a * oy[i, j, k] - b * ox[i, j, k])

class Proj:
    def __init__(s, shape):
        k = [sf.fftfreq(shape[0]).astype('f4') * 2 * np.pi, sf.fftfreq(shape[1]).astype('f4') * 2 * np.pi, sf.rfftfreq(shape[2]).astype('f4') * 2 * np.pi]
        s.kx = k[0][:, None, None]; s.ky = k[1][None, :, None]; s.kz = k[2][None, None, :]; s.k2 = s.kx ** 2 + s.ky ** 2 + s.kz ** 2; s.k2[0, 0, 0] = 1; s.shape = shape
    def __call__(s, u, v, w, div=None):
        a, b, c = (sf.rfftn(q, workers=2) for q in (u, v, w)); p = (s.kx * a + s.ky * b + s.kz * c)
        if div is not None: p = p + 1j * sf.rfftn(div, workers=2)      # ask for expansion (combustion)
        p /= s.k2
        return tuple(sf.irfftn(q - kk * p, s=s.shape, workers=2).astype('f4') for q, kk in ((a, s.kx), (b, s.ky), (c, s.kz)))

def noise3(shape, octs, seed, base=4):
    r = np.random.default_rng(seed); o = np.zeros(shape, 'f4'); a = 1.0
    for i in range(octs):
        n = base * 2 ** i; g = r.standard_normal((n + 3,) * 3).astype('f4')
        o += a * zoom(g, [(s + 0.0) / (n + 3) for s in shape], order=2, mode='nearest')[:shape[0], :shape[1], :shape[2]]; a *= 0.55
    return o / o.std()

def sim(name, seed=1):
    lick = name == 'lick'; name = 'fire' if lick else name; cut = 14 + seed * 3 if lick else 10 ** 6   # licks = the same fire with its fuel cut off
    cfg = dict(
        puff=dict(sh=(112, 128, 112), n=64, sub=2, eps=0.42, buoy=1.15, cool=0.965, fade=0.988, dens_w=0.10),
        roll=dict(sh=(112, 128, 112), n=64, sub=2, eps=0.55, buoy=2.7, cool=0.955, fade=0.993, dens_w=0.05),
        fire=dict(sh=(96, 136, 96), n=96, sub=2, eps=0.34, buoy=9.5, cool=0.952, fade=0.96, dens_w=0.0),
        lick=dict(sh=(72, 120, 72), n=16, sub=3, eps=0.5, buoy=12.0, cool=0.95, fade=0.96, dens_w=0.0))[name]
    sh = cfg['sh']; X, Y, Z = np.meshgrid(*[np.arange(n, dtype='f4') for n in sh], indexing='ij'); cx, cz = sh[0] / 2, sh[2] / 2; pj = Proj(sh); rng = np.random.default_rng(seed)
    edge = np.ones(sh, 'f4')
    for ax, C in ((0, X), (1, Y), (2, Z)): edge *= np.clip(np.minimum(C, sh[ax] - 1 - C) / 7.0, 0, 1)
    f = np.zeros((2,) + sh, 'f4'); u = np.zeros(sh, 'f4'); v = u.copy(); w = u.copy(); t0 = time.time(); rec = []
    N1 = [noise3(sh, 4, seed * 10 + i) for i in range(4)]
    if name in ('puff', 'roll', 'lick'):
        cy = sh[1] * (0.34 if name == 'puff' else 0.27 if name == 'roll' else 0.2); R = sh[0] * (0.155 if name != 'lick' else 0.2)
        dx, dy, dz = X - cx, Y - cy, Z - cz
        if name == 'lick': dx = dx * 0.95; dy = dy * 0.62
        r = np.sqrt(dx * dx + dy * dy + dz * dz) + 1e-3; q = np.clip((R * (1 + 0.28 * N1[0]) - r) / 3.5, 0, 1); f[0] = q; f[1] = q * (0.8 + 0.2 * np.clip(N1[1], -1, 1))
        k = (3.4 if name == 'puff' else 3.0 if name == 'roll' else 0.7) * np.exp(-(r / (R * 1.25)) ** 2) * (1 + 0.5 * N1[1]); u += k * dx / r * (r / R); v += k * dy / r * (r / R); w += k * dz / r * (r / R)
        for a, n in ((u, N1[1]), (v, N1[2]), (w, N1[3])): a += 1.1 * n * np.exp(-(r / (R * 1.4)) ** 2)
        if name == 'lick': v += 1.4 * q
    for fr in range(cut + 16 if lick else cfg['n']):
        for s in range(cfg['sub']):
            if name == 'fire':
                T = (fr + s / cfg['sub']) * 0.33; ph = rng.standard_normal(6) * 0.0; ox = 2.4 * np.sin(T * 1.7) + 1.6 * np.sin(T * 3.1 + 1); oz = 2.4 * np.cos(T * 1.3 + 2) + 1.4 * np.sin(T * 2.7)
                sy = 15.0; r = np.sqrt((X - cx - ox) ** 2 + (Z - cz - oz) ** 2); rr = sh[0] * 0.165; q = np.roll(N1[1], (int(T * 5), int(T * 11), int(-T * 4)), (0, 1, 2))
                src = np.exp(-(r / rr) ** 4) * np.exp(-((Y - sy - 4 * (1 - (r / rr) ** 2)) / 4.0) ** 2) * np.clip(0.62 + 0.55 * q, 0, 1); src = src * float(fr < cut); f[0] = np.maximum(f[0], src); f[1] = np.maximum(f[1], src * 0.92)
                u += 0.5 * q * src; w += 0.5 * np.roll(N1[2], int(T * 7), 1) * src; u -= 0.5 * u.mean((0, 2), keepdims=True); w -= 0.5 * w.mean((0, 2), keepdims=True); u -= 0.0016 * (X - cx) * f[1]; w -= 0.0016 * (Z - cz) * f[1]
            dt = 0.72; v += dt * (cfg['buoy'] * 0.11 * f[1] - cfg['dens_w'] * 0.11 * f[0]); confine(u, v, w, cfg['eps'], dt)
            div = None
            if name == 'roll' and fr < 14: div = 0.30 * f[1] * (1 - fr / 14)
            elif name == 'puff' and fr < 6: div = 0.16 * f[1] * (1 - fr / 6)
            elif name == 'fire': div = 0.05 * f[1]
            u, v, w = pj(u, v, w, div); u *= edge; v *= edge; w *= edge
            vel = np.stack([u, v, w]); o = np.empty_like(vel); advect(vel, o, u, v, w, dt); drag = 0.985 if name in ('puff',) else 0.993
            f1 = np.empty_like(f); bk = np.empty_like(f); g = np.empty_like(f); advect(f, f1, u, v, w, dt); advect(f1, bk, u, v, w, -dt); correct(f, f1, bk, u, v, w, dt, g); f = g
            u, v, w = o[0] * drag, o[1] * drag, o[2] * drag; f[0] *= cfg['fade'] ** 0.5; f[1] *= cfg['cool'] ** 0.5; f[1] = np.maximum(0, f[1] - (0.006 if name in ('fire', 'lick') else 0.002)); f *= edge
        rec.append((np.clip(f, 0, 1) * 255).astype('u1'))
        if fr % 8 == 0: print(name, fr, round(time.time() - t0, 1), 's  max', f[0].max().round(2), f[1].max().round(2), 'vmax', np.abs(v).max().round(2), flush=True)
    if lick: name = 'lick'; rec = rec[cut - 1:]
    np.save(f'{S}/sim_{name}_{seed}.npy', np.stack(rec)); print('done', round(time.time() - t0, 1))

def tongues():  # lick.png : torn-off flame tongues, cut out of the developed fire loop with a window that travels with the gas, narrows and erodes while it cools
    from scipy.ndimage import gaussian_filter, shift; F = np.asarray(Image.open(f'{OUT}/fire.png')).astype('f4') / 255; N = 64; fr = np.stack([F[(i // 8) * 256:(i // 8) * 256 + 256, (i % 8) * 256:(i % 8) * 256 + 256] for i in range(N)]); r = np.random.default_rng(5); out = np.zeros((8 * 128, 16 * 128, 3), 'f4'); yy, xx = np.mgrid[0:128, 0:128] / 127. * 2 - 1
    # gas speed (px / frame) from vertical correlation of successive frames
    prof = fr[..., 0].sum(2); v = 0.; c = 0
    for i in range(N - 1):
        e = [np.mean((np.roll(fr[i][40:200, :, 0], -k, 0)[:140] - fr[i + 1][40:180, :, 0]) ** 2) for k in range(0, 14)]; v += np.argmin(e); c += 1
    v /= c; print('gas speed px/frame', v)
    for q in range(8):
        f0 = q * 8 + 3; best = max(range(70, 170, 6), key=lambda y: fr[f0][y - 28:y + 28, :, 0].sum() - .15 * abs(y - 135)); cy = float(best); n = gaussian_filter(r.normal(size=(256, 128)), 9, mode='wrap'); n = np.clip(n / n.std(), -1.6, 1.6)
        for j in range(16):
            im = fr[(f0 + j) % N]; y = cy - v * .8 * j; w = im[:, :, 0].sum(0); band = im[int(np.clip(y - 40, 0, 200)):int(np.clip(y + 40, 40, 256)), :, 0].sum(0) + 1e-3; cx = (band * np.arange(256)).sum() / band.sum(); y0 = int(round(y)) - 64; x0 = int(round(cx)) - 64; pad = np.pad(im, ((160, 160), (160, 160), (0, 0))); t = pad[y0 + 160:y0 + 288, x0 + 160:x0 + 288]
            u = j / 15.; nn = n[(j * 5) % 128:(j * 5) % 128 + 128]; d = np.sqrt((xx / (.72 - .2 * u)) ** 2 + ((yy + .05) / np.where(yy < 0, .92, .72)) ** 2) + nn * .10; win = np.clip((1.0 - d) / .30, 0, 1); win = win * win * (3 - 2 * win); er = .62 * u ** 1.5 + .05; m = np.clip((t * win[..., None] * 1.25 - er * (1 + nn[..., None] * .35)) / (1.0 - er * .85), 0, 1); m[..., 1] = np.clip(np.clip(t[..., 1] * win * 1.25 - er * .8, 0, 1), 0, 1); m[..., 2] *= (1 - u * .6); out[q * 128:q * 128 + 128, j * 128:j * 128 + 128] = m * np.clip((1 - u) * 5, 0, 1)
    Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/lick.png'); print('wrote lick', out.shape)
if __name__ == '__main__':
    if sys.argv[1] == 'tongues': tongues(); sys.exit()
    if sys.argv[1] == 'sim': sim(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1)

# ---------------------------------------------------------------- baking
def cell(img, size=256):  # img [h,w,c] float -> resized
    return np.stack([np.asarray(Image.fromarray(img[..., c].astype('f4'), mode='F').resize((size, size), Image.BICUBIC)) for c in range(img.shape[-1])], -1)
def square(vol):  # crop / pad so that x == y extents
    X, Y, Z = vol.shape
    if X < Y: p = (Y - X) // 2; vol = np.pad(vol, ((p, Y - X - p), (0, 0), (0, 0)))
    elif X > Y: p = (X - Y) // 2; vol = vol[p:p + Y]
    return vol
def up(vol, k): return zoom(vol, (k, k, 1), order=1)
def sixway(d, t, sig):  # d,t [x,y,z] ; camera at +z looking -z
    d = square(d).astype('f4') / 255; t = square(t).astype('f4') / 255; d = up(np.clip((d - 0.035) * 1.05, 0, 1), 1.75); t = up(t, 1.75); a = d * sig / 1.75 * 1.0; az = d * sig
    def T(tau): return 0.72 * np.exp(-tau) + 0.28 * np.exp(-0.22 * tau)
    def cum(q, ax, rev):
        c = np.cumsum(q[tuple(slice(None, None, -1) if i == ax else slice(None) for i in range(3))] if rev else q, axis=ax) - 0.5 * (q[tuple(slice(None, None, -1) if i == ax else slice(None) for i in range(3))] if rev else q)
        return c[tuple(slice(None, None, -1) if i == ax else slice(None) for i in range(3))] if rev else c
    view = np.exp(-cum(az, 2, True)); wgt = view * (1 - np.exp(-az)); al = 1 - np.exp(-az.sum(2)); n = np.maximum(al, 1e-3)
    out = [(wgt * T(cum(a, 0, True))).sum(2) / n, (wgt * T(cum(a, 0, False))).sum(2) / n, (wgt * T(cum(a, 1, True))).sum(2) / n, al, (wgt * T(cum(a, 1, False))).sum(2) / n, (wgt * T(cum(az, 2, False))).sum(2) / n, (wgt * T(cum(az, 2, True))).sum(2) / n]
    heat = (view ** 0.6 * np.clip((t - 0.06) / 0.8, 0, 1) ** 1.3 * d).sum(2) * sig; out.append(1 - np.exp(-heat * 0.9))
    return np.stack(out, -1)[:, ::-1].transpose(1, 0, 2)  # [row, col, ch]
def dilate(rgb, a):  # bleed colours outside the silhouette (no dark fringes)
    w = np.clip(a, 0, 1)[..., None]; num = rgb * w; den = w.copy(); o = num / np.maximum(den, 1e-4); fill = num; d = den
    for s in (2, 5, 12):
        n2 = np.stack([gaussian_filter(num[..., c], s) for c in range(rgb.shape[-1])], -1); d2 = gaussian_filter(den[..., 0], s)[..., None]; k = np.clip(d / 0.04, 0, 1); o = o * k + (n2 / np.maximum(d2, 1e-5)) * (1 - k); d = np.maximum(d, d2)
    return np.clip(o, 0, 1)
def save(name, arr): Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype('u1')).save(f'{OUT}/{name}.png', optimize=False); print('wrote', name, arr.shape)
def bake(name, seed=1):
    v = np.load(f'{S}/sim_{name}_{seed}.npy', mmap_mode='r'); print(v.shape)
    if name in ('puff', 'roll'):
        A = np.zeros((2048, 2048, 4), 'f4'); B = A.copy(); n = 64
        for i in range(n):
            q = sixway(v[i, 0], v[i, 1], 0.115 if name == 'puff' else 0.14); q = cell(q); rgb = dilate(q[..., [0, 1, 2, 4, 5, 6]], q[..., 3]); r, c = divmod(i, 8); y, x = r * 256, c * 256
            m = np.clip(np.minimum.reduce([np.arange(256)[None, :] + 0 * np.arange(256)[:, None], 255 - np.arange(256)[None, :] + 0 * np.arange(256)[:, None], np.arange(256)[:, None] + 0 * np.arange(256)[None, :], 255 - np.arange(256)[:, None] + 0 * np.arange(256)[None, :]]) / 10, 0, 1)
            A[y:y + 256, x:x + 256] = np.concatenate([rgb[..., :3], (q[..., 3] * m)[..., None]], -1); B[y:y + 256, x:x + 256] = np.concatenate([rgb[..., 3:], (q[..., 7] * m)[..., None]], -1)
        save(name + '_a', A); save(name + '_b', B)
    else:
        fr = []
        sel = range(16) if name == 'lick' else range(16, v.shape[0])
        for i in sel:
            d = square(v[i, 0]).astype('f4') / 255; t = square(v[i, 1]).astype('f4') / 255; t = up(t, 1.75); d = up(d, 1.75)
            e = np.clip((t - 0.10) / 0.45, 0, 1); sheet = np.exp(-((t - 0.32) / 0.13) ** 2); core = np.clip((t - 0.45) / 0.4, 0, 1)
            E = (0.45 * e + 0.9 * sheet).sum(2) * 0.052; K = core.sum(2) * 0.11; al = np.clip((t - 0.05) / 0.2, 0, 1).sum(2) * 0.085; yy = np.arange(t.shape[1])[None, :] / t.shape[1]; base = np.clip((yy - .06) / .12, 0, 1); E = E * (.35 + .65 * base); K = K * base
            fr.append(cell(np.stack([1 - np.exp(-E), 1 - np.exp(-al), 1 - np.exp(-K)], -1)[:, ::-1].transpose(1, 0, 2)))
        fr = np.stack(fr)
        if name == 'fire':  # 80 usable frames -> seamless 64 frame loop (cross fade the last 16 over the first 16)
            k = np.linspace(0, 1, 16)[:, None, None, None]; k = k * k * (3 - 2 * k); L = fr[:64].copy(); L[:16] = fr[:16] * k + fr[64:80] * (1 - k); fr = L
        return fr
def bake_fire():
    fr = bake('fire', 3); O = np.zeros((2048, 2048, 3), 'f4')
    for i in range(64): r, c = divmod(i, 8); O[r * 256:r * 256 + 256, c * 256:c * 256 + 256] = fr[i]
    save('fire', O)
def bake_lick():
    O = np.zeros((1024, 2048, 3), 'f4')  # 16 columns x 8 rows of 128 px : 8 variants (4 seeds + mirrored)
    for s in range(4):
        fr = bake('lick', s + 1)
        for i in range(16):
            q = cell(fr[i], 128)
            O[s * 256:s * 256 + 128, i * 128:i * 128 + 128] = q; O[s * 256 + 128:s * 256 + 256, i * 128:i * 128 + 128] = q[:, ::-1]
    save('lick', O)
if __name__ == '__main__' and sys.argv[1] == 'bake':
    dict(puff=lambda: bake('puff', 1), roll=lambda: bake('roll', 2), fire=bake_fire, lick=bake_lick)[sys.argv[2]]()
