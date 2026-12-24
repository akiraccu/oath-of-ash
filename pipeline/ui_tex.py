"""Small UI textures -> game/ui/tex: noise.png (tileable; R fbm, G ridged cracks, B fine grain), band.png / glow.png (dithered soft falloffs), flakes.png (4 ash flakes)."""
import os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as gf
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'ui', 'tex'); os.makedirs(H, exist_ok=True); r = np.random.default_rng(7)
def spec(n, beta, lo=1, hi=1e9):
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n)*n, np.fft.fftfreq(n)*n)); a = np.where((f >= lo) & (f <= hi), 1/np.maximum(f, 1)**beta, 0); z = np.fft.ifft2(a*np.exp(2j*np.pi*r.random((n, n)))).real; return z
def norm(z): lo, hi = np.percentile(z, [.5, 99.5]); return np.clip((z-lo)/(hi-lo), 0, 1)
n = 512; fbm = norm(spec(n, 1.6, 3)); c = spec(n, 1.7, 4, 90); w = spec(n, 1.7, 5, 60); rid = 1-np.abs(c)/np.percentile(np.abs(c), 60); rid = np.clip(rid, 0, 1)**5; rid *= .35+.65*norm(w); gr = norm(spec(n, .35, 20))
Image.fromarray((np.stack([fbm, norm(rid), gr], -1)*255+.5).astype(np.uint8)).save(f'{H}/noise.png')
def ss(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
def rgba(a, name): a = np.clip(a*255+r.random(a.shape)-.5, 0, 255).round().astype(np.uint8); o = np.full((*a.shape, 4), 255, np.uint8); o[..., 3] = a; Image.fromarray(o).save(f'{H}/{name}')
y, x = np.mgrid[0:64, 0:512]; u = (x+.5)/512*2-1; v = (y+.5)/64*2-1; rgba(ss((1-np.abs(u))/.92)**1.25*ss((1-np.abs(v))/.85), 'band.png')
y, x = np.mgrid[0:256, 0:256]; d = np.hypot((x-127.5)/128, (y-127.5)/128); rgba(np.clip((np.exp(-d*d*5)-np.exp(-5))/(1-np.exp(-5)), 0, 1), 'glow.png')
S = 64; fl = np.zeros((S, S*4))
for k in range(4):
    y, x = np.mgrid[0:S, 0:S]; X, Y = (x-S/2)/S*2, (y-S/2)/S*2; th = np.arctan2(Y, X); R = np.hypot(X*(1+.5*(k % 2)), Y*(1.2+.35*k)); rad = .52+sum(r.uniform(.03, .14)/(1+.4*j)*np.sin(j*th+r.uniform(0, 6)) for j in range(2, 8)); a = ss((rad-R)/.10); a *= .55+.45*norm(gf(r.random((S, S)), 3)); fl[:, k*S:(k+1)*S] = a
rgba(gf(fl, .8), 'flakes.png')
print(os.listdir(H))
