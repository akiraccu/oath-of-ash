"""Procedural VFX textures (all original, generated): python vfx_tex.py [all|noise|noise3|splat|stain|crack|feather|bits|veins|misc|imports]"""
import os, sys
os.environ.setdefault('OMP_NUM_THREADS', '2')
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'vfx', 'tex')
def save(n, a): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(f'{OUT}/{n}.png'); print(n, a.shape)
def nrm(a, lo=1, hi=99): p, q = np.percentile(a, [lo, hi]); return np.clip((a - p) / (q - p), 0, 1)
def fbm(n, beta, seed, lo=2, hi=1e9, ax=(1, 1)):  # tileable spectral noise
    r = np.random.default_rng(seed); k = np.fft.fftfreq(n) * n; kx, ky = np.meshgrid(k * ax[0], k * ax[1]); f = np.hypot(kx, ky); f[0, 0] = 1
    a = np.where((f >= lo) & (f <= hi), f ** -beta, 0); a[0, 0] = 0; s = np.fft.fft2(r.standard_normal((n, n))) * a; g = np.fft.ifft2(s).real; return g / g.std()
def worley(n, cells, seed, k=2):
    r = np.random.default_rng(seed); g = np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1).reshape(-1, 2) + r.random((cells * cells, 2)) * .95; p = np.concatenate([g + np.array([i, j]) * cells for i in (-1, 0, 1) for j in (-1, 0, 1)])
    y, x = np.mgrid[0:n, 0:n] / n * cells; d, _ = cKDTree(p).query(np.stack([x, y], -1).reshape(-1, 2), k=k); return d.reshape(n, n, k)
def noise():
    n = 512; a = fbm(n, 1.75, 1, 3); r = 1 - nrm(np.abs(fbm(n, 2.05, 2, 4)), 0, 97); w = sum(worley(n, c, 3 + i)[..., 0] * k for i, (c, k) in enumerate(((6, .55), (13, .3), (27, .15)))); w = 1 - nrm(w, .5, 99)
    s = nrm(fbm(n, 1.15, 9, 2, 1e9, (0.12, 1.0)))   # long streaks along u (trails)
    save('noise', np.stack([nrm(a, .3, 99.7), r ** 1.6, w, s], -1))
    p = fbm(n, 2.3, 21, 2, 60); q = fbm(n, 2.3, 22, 2, 60); gy, gx = np.gradient(gaussian_filter(p, 2, mode='wrap')); qy, qx = np.gradient(gaussian_filter(q, 2, mode='wrap')); v = np.stack([gy, -gx], -1); v /= np.abs(v).max() * .6
    save('flow', np.concatenate([np.clip(v * .5 + .5, 0, 1), nrm(fbm(n, 2.4, 5, 2, 40))[..., None]], -1))
def noise3():  # 32^3 tileable, stored as a 32x1024 strip; the same bytes drive dissolve on GPU and CPU
    n = 32; r = np.random.default_rng(5); k = np.fft.fftfreq(n) * n; K = np.sqrt(sum(q ** 2 for q in np.meshgrid(k, k, k, indexing='ij'))); K[0, 0, 0] = 1; A = np.where(K >= 1.5, K ** -1.7, 0); g = np.fft.ifftn(np.fft.fftn(r.standard_normal((n,) * 3)) * A).real
    rk = np.argsort(np.argsort(g.ravel())).reshape(g.shape) / (n ** 3 - 1); save('noise3', rk.reshape(n * n, n))   # z slices stacked vertically ; perfectly uniform histogram
def _blob(H, x, y, r, k=1.0):  # stamp a ball of radius r (px) into the height field
    n = H.shape[0]; R = int(np.ceil(r)) + 1; x0, x1, y0, y1 = max(0, int(x) - R), min(H.shape[1], int(x) + R + 1), max(0, int(y) - R), min(n, int(y) + R + 1)
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1]; h = np.sqrt(np.clip(r * r - (xx - x) ** 2 - (yy - y) ** 2, 0, None)) * k; H[y0:y1, x0:x1] = np.maximum(H[y0:y1, x0:x1], h)
def splat():  # 4x4 atlas, 256 px : thrown liquid. R mask, G glint, B thickness (thin films tear first, beads stay). rows 0-1 jets along +x, row 2 bursts, row 3 clots
    N = 256; SS = 3; n = N * SS; O = np.zeros((N * 4, N * 4, 3)); r = np.random.default_rng(23); F = nrm(fbm(1024, 1.5, 300, 4)); G = nrm(fbm(1024, 1.9, 301, 3))
    for t in range(16):
        row = t // 4; H = np.zeros((n, n)); radial = row >= 2; ox = n * (.5 if radial else .09); oy = n * .5; S = n * (.46 if radial else .86); cone = (.20, .36, 3.14, 3.14)[row]; m = (9, 13, 22, 22)[row]
        if row < 3:
            lobes = r.normal(0, cone, 4) if not radial else r.uniform(-3.14, 3.14, 6); an = []; ln = []
            for i in range(m):
                a = lobes[r.integers(len(lobes))] + r.normal(0, cone * .28 if not radial else .22); L = S * r.uniform(.30, 1.0) ** (.8 if radial else .7) * np.exp(-(a / (cone * 2.6)) ** 2 if not radial else 0); r0 = n * r.uniform(.0045, .0135) * (1.0 if radial else 1.15); an.append(a); ln.append(L)
                bend = r.normal(0, .22); fq, ph = r.uniform(14, 26), r.uniform(0, 6.28); br = r.uniform(.45, .8); u = 0.0; x, y = ox, oy
                while u < 1.0:      # ligament: tapering thread with growing beads, pinched into drops past `br`
                    q = a + bend * u * u; w = r0 * (1.15 - .80 * u) * (1 + np.clip(u / br - .35, 0, 1) * .55 * np.sin(fq * u * 2 + ph)); x = ox + np.cos(q) * L * u; y = oy + np.sin(q) * L * u; _blob(H, x, y, max(w, .9)) if u < br or np.sin(fq * u * 2 + ph) > .35 else None; u += .6 * max(w, 1.5) / max(L, 1)
                for k in range(r.integers(1, 4)): d = L * r.uniform(.8, 1.12); q = a + bend + r.normal(0, .05); _blob(H, ox + np.cos(q) * d, oy + np.sin(q) * d, r0 * r.uniform(.35, .95))
            y, x = np.mgrid[0:n, 0:n]; X, Y = x - ox, y - oy; rad = np.hypot(X, Y); ang = np.arctan2(Y, X); o = np.argsort(an); aa, ll = np.array(an)[o], np.array(ln)[o]      # films stretched between neighbouring threads, rim bitten by surface tension
            reach = np.interp(ang, aa, gaussian_filter(ll, .8), left=0, right=0) * .55; f = map_coordinates(F, [np.mod(ang * 160 + t * 97, 1024), np.mod(rad / n * 150 + t * 31, 1024)], order=1, mode='wrap'); g = map_coordinates(G, [np.mod(y * .8 + t * 71, 1024), np.mod(x * .8, 1024)], order=1, mode='wrap')
            lim = reach * (.45 + .9 * g); film = np.clip((lim - rad) / (n * .012), 0, 1) * (f + (1 - rad / np.maximum(lim, 1)) * .55 > .52); rim = np.exp(-((lim - rad) / (n * .008)) ** 2) * film; H = np.maximum(H, (gaussian_filter(film * (.25 + .75 * f), 1.5) * .0075 + rim * .008) * n)
        else:
            for i in range(m): a, d = r.uniform(0, 6.28), abs(r.normal(0, .42)) * S; _blob(H, ox + np.cos(a) * d, oy + np.sin(a) * d, n * r.uniform(.012, .085) * np.exp(-d / S * 1.6))
            for i in range(26): a, d = r.uniform(0, 6.28), r.uniform(.3, 1.0) * S; _blob(H, ox + np.cos(a) * d, oy + np.sin(a) * d, n * r.uniform(.002, .010))
            H = np.where(H > 0, gaussian_filter(H, n * .010), 0)
        yy, xx = np.mgrid[0:n, 0:n]; fall = np.clip((1 - np.maximum(np.abs(xx / n * 2 - 1), np.abs(yy / n * 2 - 1))) / .05, 0, 1); hh = gaussian_filter(H, 1.6); mk = np.clip(H / (n * .0022), 0, 1) * fall; gy, gx = np.gradient(hh); nz = 1 / np.sqrt(1 + (gx * 1.6) ** 2 + (gy * 1.6) ** 2); sp = np.clip((-gx * .55 * 1.6 - gy * .75 * 1.6 + .40) * nz, 0, 1) ** 7 * 1.6
        q = np.stack([mk, np.clip(sp * mk, 0, 1), np.clip(hh / (n * .020), 0, 1) ** .7 * mk], -1).reshape(N, SS, N, SS, 3).mean((1, 3)); y0, x0 = divmod(t, 4); O[y0 * N:y0 * N + N, x0 * N:x0 * N + N] = q
    save('splat', O)
def stain():  # blood on the floor, thrown along +x : RGBA albedo + ORM (wet, dries at the rim)
    n = 512; SS = 2
    for v in range(2):
        r = np.random.default_rng(51 + v); H = np.zeros((n * SS, n * SS)); m = n * SS; ox, oy = m * .22, m * .5
        for i in range(60 + 14 * v): a = r.normal(0, .42); d = m * .66 * r.random() ** 1.25; R = m * .030 * r.uniform(.18, 1.0) ** 1.5 * (1 - .60 * d / (m * .66)); [_blob(H, ox + np.cos(a) * (d + k * R * .45), oy + np.sin(a) * (d + k * R * .45), R * (1 - k * .075)) for k in range(int(3 + 9 * d / (m * .62)))]
        for i in range(420): a = r.normal(0, .46); d = m * .76 * r.random() ** .75; R = min(m * .008, m * r.pareto(1.8) * .0011 + 1.6); [_blob(H, ox + np.cos(a) * (d + k * R * .7), oy + np.sin(a) * (d + k * R * .7), R * (1 - k * .16)) for k in range(int(1 + 5 * d / m))]
        f = nrm(fbm(m, 1.7, 60 + v, 4)); h = gaussian_filter(H, 2.6) + gaussian_filter(H, 9) * .8; mk = np.clip((h / m * 150 * (.55 + .9 * f) - .16) / .10, 0, 1); inside = distance_transform_edt(mk > .5); ring = np.exp(-inside / 5.0); yy, xx = np.mgrid[0:m, 0:m]; mk *= np.clip((1 - np.maximum(np.abs(xx / m * 2 - 1), np.abs(yy / m * 2 - 1))) / .06, 0, 1)
        dn = lambda q: q.reshape(n, SS, n, SS, -1).mean((1, 3)); al = mk * (.62 + .22 * ring + .16 * f); c = np.array([.150, .0110, .0080]) * (1.15 - .55 * ring[..., None]) * (.75 + .5 * f[..., None]); enc = np.clip(c, 0, 1) ** (1 / 2.2)
        save(f'stain{v}', np.concatenate([dn(enc), dn(al)], -1)); save(f'stain{v}_o', np.concatenate([dn(np.ones_like(mk)), dn(np.clip(.16 + .45 * ring + .15 * f, 0, 1)), dn(np.zeros_like(mk))], -1))
def crack():  # shattered stone. R crack mask, G arrival (0 centre .. 1 rim), B depth, A halo ; + lit decal textures
    n = 1024
    for vi, seed in enumerate((4, 9)):
        r = np.random.default_rng(seed); P = [[0.0, 0.0]]; rr = .055; a0 = 0
        while rr < 1.5:   # impact fracture: cells grow geometrically away from the hit point
            k = int(r.integers(8, 12) + rr * 9); a0 += r.uniform(.2, .5); P += [[rr * (1 + r.normal(0, .15)) * np.cos(a0 + 6.283 * (i + r.normal(0, .24)) / k), rr * (1 + r.normal(0, .15)) * np.sin(a0 + 6.283 * (i + r.normal(0, .24)) / k)] for i in range(k)]; rr *= 1.62
        P = np.array(P); y, x = np.mgrid[0:n, 0:n]; X = (x - n / 2) / (n / 2); Y = (y - n / 2) / (n / 2); rad = np.hypot(X, Y); wx, wy = fbm(n, 1.75, 40 + vi, 6, 120) * .0065, fbm(n, 1.75, 50 + vi, 6, 120) * .0065; d, i = cKDTree(P).query(np.stack([X + wx, Y + wy], -1).reshape(-1, 2), k=2); d = d.reshape(n, n, 2); i = np.sort(i.reshape(n, n, 2), -1); e = d[..., 1] - d[..., 0]
        pq = P[i]; mid = pq.mean(-2); dv = pq[..., 1, :] - pq[..., 0, :]; mr = np.linalg.norm(mid, axis=-1) + 1e-6; dv /= np.linalg.norm(dv, axis=-1, keepdims=True) + 1e-9; radial = 1 - np.abs((mid / mr[..., None] * dv).sum(-1))     # 1 = this edge runs outwards
        h = np.sin(i[..., 0] * 127.1 + i[..., 1] * 311.7 + seed) * 43758.5453; h = h - np.floor(h); keep = np.clip((1.22 - mr * 1.15 + radial * .52 - h) / .10, 0, 1); keep = np.where(mr < .16, 1, keep)
        wdt = (.0165 * (1 - np.clip(rad, 0, 1)) ** .8 + .0022) * (.45 + 1.0 * h) * (.55 + .75 * radial) * (1 + .35 * fbm(n, 1.3, 60 + vi, 8, 200)); wdt = np.maximum(wdt, .0012) * keep
        m = np.clip((wdt - e * .5) / .0024 + .5, 0, 1) * (keep > .02); fine = worley(n, 34, 85 + vi, 2); fe = fine[..., 1] - fine[..., 0]; m = np.maximum(m, np.clip((.055 - fe) / .05, 0, 1) * np.clip(1 - rad / .30, 0, 1) * .75)
        inside = distance_transform_edt(m > .5); depth = np.clip(inside / 6, 0, 1); arr = np.clip(rad + fbm(n, 1.8, 70 + vi, 3, 40) * .05, 0, 1); m = m * np.clip((1 - rad) / .10, 0, 1); halo = np.exp(-distance_transform_edt(m <= .4) / 15.0) * np.clip((1 - rad) / .3, 0, 1); save(f'crack{vi}', np.stack([m, arr, depth, halo], -1))
        # lit decal: tilted plates -> normal, soot, crushed centre
        ti = np.random.default_rng(70 + vi).normal(0, 1, (len(P), 2)); near = cKDTree(P).query(np.stack([X + wx, Y + wy], -1).reshape(-1, 2), k=1)[1].reshape(n, n); tilt = ti[near] * (np.clip(1 - rad * 1.15, 0, 1) ** .8 * .20)[..., None]
        dust = np.clip(1.0 - rad * 1.7 + fbm(n, 1.5, 33 + vi, 4) * .22, 0, 1); hgt = -gaussian_filter(m, 1.5) * 1.2 - gaussian_filter(m, 5) * .5 + fbm(n, 1.2, 12 + vi, 24) * .05 * dust; gy, gx = np.gradient(hgt); s = 4.5; N = np.stack([-gx * s + tilt[..., 0], gy * s + tilt[..., 1], np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
        a = np.clip(m * 1.15 + halo * .30 * (.5 + .5 * nrm(fbm(n, 1.5, 7 + vi, 6))) + dust * .65 + np.clip(1 - rad * 1.2, 0, 1) * .25, 0, 1) * np.clip((1 - rad) / .15, 0, 1); alb = np.stack([.028 + .085 * (1 - m) * (.55 + .45 * nrm(fbm(n, 1.2, 17 + vi, 6)))] * 3, -1) * np.array([1.0, .95, .90]); save(f'crack{vi}_d', np.concatenate([alb, a[..., None]], -1)); save(f'crack{vi}_n', N * .5 + .5)
    # soft scorch
    n = 512; y, x = np.mgrid[0:n, 0:n]; rad = np.hypot(x - n / 2, y - n / 2) / (n / 2); f = fbm(n, 1.6, 3, 3); a = np.clip(1.05 - rad * 1.25 + f * .17, 0, 1) ** 1.2 * .92 * np.clip((1 - rad) / .15, 0, 1); save('scorch', np.concatenate([np.stack([.03 + .02 * nrm(f)] * 3, -1), a[..., None]], -1))
    # blade scratch (long thin gouge along u)
    n = (128, 512); y, x = np.mgrid[0:128, 0:512]; u = x / 511; v = (y - 64) / 64; r = np.random.default_rng(8); m = np.zeros(n)
    for i in range(7): w = r.uniform(.012, .05); c0 = r.normal(0, .22); a0, a1 = sorted(r.uniform(.03, .97, 2)); a1 = max(a1, a0 + .35); e = np.clip((u - a0) / .1, 0, 1) * np.clip((a1 - u) / .2, 0, 1); m = np.maximum(m, np.exp(-((v - c0 - (u - .5) * r.normal(0, .12)) / w) ** 2) * e * r.uniform(.5, 1))
    m *= .75 + .25 * np.tile(nrm(fbm(512, 1.0, 5, 8))[:128], 1); save('scratch', np.stack([m, np.exp(-(v / .35) ** 2) * np.clip(u / .15, 0, 1) * np.clip((1 - u) / .25, 0, 1), m], -1))
def feather():  # burning seraph feather: R barbs, G rachis/core, B burn threshold (tip and rim first)
    h, w = 512, 128; y, x = np.mgrid[0:h, 0:w]; v = y / (h - 1); u = (x - w / 2 + .5) / (w / 2); bend = .16 * np.sin(v * 2.2); s = u - bend + .08; wid = .62 * np.clip(v / .16, 0, 1) ** .55 * np.clip((1 - v) / .30, 0, 1) ** .62; e = np.clip((wid - np.abs(s) * (1 + .35 * (s > 0))) / .07, 0, 1)
    ph = (v * 58 - np.abs(s) * 17); barb = .55 + .45 * np.cos(ph * 2 * np.pi * .5 + 2 * fbm(512, 1.4, 6, 4)[:h, :w]); f = nrm(fbm(512, 1.2, 8, 3, 1e9, (3, .5)))[:h, :w]; sp = np.clip(1 - np.clip(f - .80, 0, 1) * 9 * np.clip(np.abs(s) * 3, 0, 1), 0, 1)
    core = np.exp(-(s / (.045 * (1.25 - v))) ** 2) * np.clip((v) / .02, 0, 1) * np.clip((1 - v) / .1, 0, 1); save('feather', np.stack([np.clip(e * sp * (0.55 + .45 * barb), 0, 1), core, np.clip(1 - np.abs(s) / np.maximum(wid, .05) * .5 - (1 - v) * .2 + .2 * (f - .5), 0, 1)], -1))
def bits():  # 4x4 atlas 128: rows 0-1 ash flakes, row 2 bone chips, row 3 stone chips. R mask, G,B = normal xy
    N = 128; SS = 2; O = np.zeros((N * 4, N * 4, 4)); r = np.random.default_rng(77)
    for t in range(16):
        n = N * SS; y, x = np.mgrid[0:n, 0:n]; X = (x - n / 2) / (n / 2); Y = (y - n / 2) / (n / 2); row = t // 4
        if row < 2: f = fbm(n, 2.0, 100 + t, 2); a = r.uniform(0, 3.14); p = X * np.cos(a) + Y * np.sin(a); q = -X * np.sin(a) + Y * np.cos(a); d = .62 - np.hypot(p * r.uniform(1.0, 1.5), q * r.uniform(1.1, 2.0)) + f * .15; m = np.clip(d / .05, 0, 1); hh = f * .5 + fbm(n, 1.4, 130 + t, 8) * .12; tone = nrm(f)
        else:
            k = r.integers(5, 8); ang = np.sort(r.uniform(0, 6.283, k)); el = 2.3 if row == 2 else 1.25; rad = r.uniform(.5, .82, k); P = np.stack([np.cos(ang) * rad, np.sin(ang) * rad / el], 1); im = Image.new('L', (n, n)); ImageDraw.Draw(im).polygon([tuple((p + 1) * n / 2) for p in P], fill=255); m = np.asarray(im.filter(ImageFilter.GaussianBlur(1.5))) / 255.; dd = distance_transform_edt(m > .5) / n; pl = worley(n, 4, 200 + t, 1)[..., 0]; hh = np.minimum(dd * 14, 1.0) + pl * 1.1 + fbm(n, 1.5, 230 + t, 8) * .07; tone = nrm(fbm(n, 1.6, 260 + t, 4))
        gy, gx = np.gradient(gaussian_filter(hh, 1.5)); s = 14; q = np.stack([m, np.clip(.5 - gx * s * .5, 0, 1), np.clip(.5 + gy * s * .5, 0, 1), tone], -1).reshape(N, SS, N, SS, 4).mean((1, 3)); y0, x0 = divmod(t, 4); O[y0 * N:y0 * N + N, x0 * N:x0 * N + N] = q
    save('bits', O)
def veins():  # screen edge: burnt parchment / ash veins growing from the rim. R vein, G soft vignette noise, B grow threshold
    h, w = 512, 1024; y, x = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(x, w - 1 - x) / (h * .5), np.minimum(y, h - 1 - y) / (h * .5)); d = np.clip(e, 0, 1); r = np.random.default_rng(3); im = Image.new('L', (w * 2, h * 2)); dr = ImageDraw.Draw(im); B = np.ones((h, w))
    def grow(p, a, L, wd, l):
        t = 0
        while t < L:
            s = r.uniform(8, 20); a += r.normal(0, .33); q = p + np.array([np.cos(a), np.sin(a)]) * s; dr.line([*p, *q], fill=int(255 * min(1, .35 + wd / 7)), width=max(1, int(wd * (1 - .75 * t / L)))); t += s
            if l < 3 and r.random() < .24: grow(q.copy(), a + r.choice([-1, 1]) * r.uniform(.4, 1.0), (L - t) * .7, wd * .6 * (1 - .6 * t / L), l + 1)
            p = q
    P = 2 * (w * 2 + h * 2)
    for i in range(120):
        s = (i + r.uniform(0, 1)) / 120 * P; W2, H2 = w * 2, h * 2
        if s < W2: p, a = (s, 0), np.pi / 2
        elif s < W2 + H2: p, a = (W2, s - W2), np.pi
        elif s < 2 * W2 + H2: p, a = (s - W2 - H2, H2), -np.pi / 2
        else: p, a = (0, s - 2 * W2 - H2), 0
        grow(np.array(p, float), a + r.normal(0, .45), r.uniform(110, 420), r.uniform(4, 11), 0)
    v = np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.; g = nrm(np.tile(fbm(512, 1.6, 14, 3), (1, 2))[:h, :w]); save('veins', np.stack([np.clip(v + gaussian_filter(v, 5) * .5, 0, 1), g, d], -1))
def misc():  # 1-colour helpers + the two decal layers of the blade gouge (dark groove with pale crushed lips, white-hot core that cools)
    save('white', np.ones((8, 8, 3))); save('black', np.zeros((8, 8, 3))); a = np.asarray(Image.open(f'{OUT}/scratch.png')).astype('f4') / 255; m, c = a[..., 0], a[..., 1]
    groove = np.clip(m * 1.6 - .25, 0, 1); lip = np.clip(gaussian_filter(m, 5) * 2.0 - groove, 0, 1); t = groove[..., None] * np.array([.035, .033, .032]) + lip[..., None] * np.array([.42, .40, .38]); w = np.clip(groove + lip, 1e-3, 9)[..., None]
    save('scratch_d', np.concatenate([t / w, np.clip(groove * .95 + lip * .55, 0, 1)[..., None]], -1)); h = np.clip(c * m * 1.3, 0, 1)[..., None]; save('scratch_e', np.clip(np.array([1.0, .52, .16]) * h + np.array([0, .3, .35]) * h ** 3, 0, 1))
def imports():  # Godot import settings, written once: exact data for lookup maps, BC7 for flipbooks, mipmaps everywhere
    exact = 'noise flow noise3 white black'.split(); normal = 'crack0_n crack1_n'.split()
    for f in sorted(os.listdir(OUT)):
        if not f.endswith('.png') or os.path.exists(f'{OUT}/{f}.import'): continue
        n = f[:-4]; ex = n in exact; keys = dict(mode=0 if ex else 2, hq='false' if ex or n in normal else 'true', nm=1 if n in normal else 2, mm='false' if n in ('noise3', 'white', 'black') else 'true', border='false' if n[:4] in ('puff', 'roll') else 'true')
        open(f'{OUT}/{f}.import', 'w', newline='\n').write('''[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://vfx/tex/%s"\n\n[params]\n\ncompress/mode=%d\ncompress/high_quality=%s\ncompress/lossy_quality=0.7\ncompress/hdr_compression=1\ncompress/normal_map=%d\ncompress/channel_pack=0\nmipmaps/generate=%s\nmipmaps/limit=-1\nroughness/mode=0\nroughness/src_normal=""\nprocess/fix_alpha_border=%s\nprocess/premult_alpha=false\nprocess/normal_map_invert_y=false\nprocess/hdr_as_srgb=false\nprocess/hdr_clamp_exposure=false\nprocess/size_limit=0\ndetect_3d/compress_to=0\n''' % (f, keys['mode'], keys['hq'], keys['nm'], keys['mm'], keys['border']))
if __name__ == '__main__':
    F = dict(noise=noise, noise3=noise3, splat=splat, stain=stain, crack=crack, feather=feather, bits=bits, veins=veins, misc=misc, imports=imports)
    for k in (F if len(sys.argv) < 2 or sys.argv[1] == 'all' else sys.argv[1:]): F[k]()
