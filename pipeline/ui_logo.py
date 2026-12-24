"""Logotype distance map: OATH OF ASH, Cinzel capitals, the T of OATH is a sword driven downward. R = signed distance (0.5 = edge), G = bevel height, B = coverage, A = 1.  -> game/ui/tex/logo.png"""
import os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf, zoom
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); W, HH, K = 2560, 640, 2  # final size, supersampling
F = f'{H}/game/ui/fonts/cz_b.ttf'; im = Image.new('L', (W*K, HH*K), 0); d = ImageDraw.Draw(im); base = 390*K; cap = 236
def fnt(px): return ImageFont.truetype(F, int(px*K))
def capf(h):  # font size whose capital height is h px
    f = fnt(1000/K*1.); b = f.getbbox('H'); return h/(b[3]-b[1])*1000/K*K
big, mid = fnt(capf(cap*1.0)), fnt(capf(cap*.46))
def glyph(c, f, x, y, dry=False):
    b = f.getbbox(c, anchor='ls')
    if not dry: d.text((x-b[0], y), c, font=f, fill=255, anchor='ls')
    return b[2]-b[0]
# layout with optical gaps (final px)
seq = [('O', big, 0), ('A', big, -6), ('T', big, 8), ('H', big, 40), ('o', None, 74), ('A', big, 70), ('S', big, 34), ('H', big, 44)]
def ofw(): return glyph('O', mid, 0, 0, True)+10*K+glyph('F', mid, 0, 0, True)
def width():
    x = 0
    for c, f, g in seq: x += g*K+(ofw() if c == 'o' else glyph(c, f, 0, 0, True))
    return x
x = (W*K-width())/2; pos = {}
for i, (c, f, g) in enumerate(seq):
    x += g*K
    if c == 'o':
        y = base-int(cap*.27*K); pos['of'] = (x, x+ofw(), y); w = glyph('O', mid, x, y); glyph('F', mid, x+w+10*K, y); x += ofw(); continue
    w = glyph(c, f, x, base) if c != 'T' else glyph('T', f, x, base, True); pos[f'{c}{i}'] = (x, x+w); x += w
# sword T
x0, x1 = pos['T2']; cx = (x0+x1)/2; top = base-cap*K; k = K*cap/300; P = lambda pts: d.polygon([(cx+a*k, b*1.) for a, b in pts], fill=255)
hw = (x1-x0)/2/k+10; gy = top+16*k
# guard: a T bar whose ends flare down like serifs
def bar(s):
    return [(0, gy-13*k), (s*34, gy-12*k), (s*(hw-26), gy-9*k), (s*(hw-6), gy-20*k), (s*(hw+4), gy-14*k), (s*(hw+1), gy+14*k), (s*(hw-3), gy+44*k), (s*(hw-9), gy+46*k), (s*(hw-15), gy+22*k), (s*(hw-40), gy+13*k), (s*34, gy+13*k), (s*21, gy+24*k), (0, gy+30*k)]
P(bar(1)); P(bar(-1))
tip = base+205*k; P([(-19, gy), (19, gy), (17.5, base-10*k), (13, base+110*k), (8, tip-34*k), (0, tip), (-8, tip-34*k), (-13, base+110*k), (-17.5, base-10*k)])  # blade
P([(-9.5, gy), (9.5, gy), (8, gy-46*k), (11, gy-60*k), (10, gy-98*k), (-10, gy-98*k), (-11, gy-60*k), (-8, gy-46*k)])  # grip
r = 21*k; py = gy-116*k; d.polygon([(cx, py-r*1.25), (cx+r, py), (cx, py+r*1.1), (cx-r, py)], fill=255)  # pommel
for yy in (gy-28*k, gy-60*k, gy-88*k): d.rectangle([cx-13*k, yy-3*k, cx+13*k, yy+3*k], fill=255)
a = np.asarray(im, np.float32)/255
# hairlines above and below OF
ox0, ox1, oy = pos['of']; 
for yy in (oy-cap*.46*K-34*K, oy+34*K):
    m = (ox0+ox1)/2; ww = (ox1-ox0)/2+6*K; yv = np.arange(HH*K)[:, None]; xv = np.arange(W*K)[None]; t = np.clip(1-np.abs(xv-m)/ww, 0, 1); a = np.maximum(a, (np.abs(yv-yy) < 3.4*K*np.sqrt(t)).astype(np.float32))
    t = np.abs(xv-m)+np.abs(yv-yy)*.9; a = np.maximum(a, (t < 10*K).astype(np.float32))
# engraved fuller line in the blade
fy0, fy1 = gy+34*k, base+92*k; yv = np.arange(HH*K)[:, None]; xv = np.arange(W*K)[None]; tt = np.clip((yv-fy0)/(fy1-fy0), 0, 1); a = np.where((np.abs(xv-cx) < 3.2*k*(1-tt*.7)) & (yv > fy0) & (yv < fy1), 0, a)
ins = a > .5; sd = edt(ins)-edt(~ins); D = 34*K; R = np.clip(.5+sd/(2*D), 0, 1); hgt = np.sqrt(np.clip(edt(ins)/(17*K), 0, 1)); hgt = gf(hgt, 1.2*K)*ins
def dn(z): return z.reshape(HH, K, W, K).mean((1, 3))
out = np.stack([dn(R), dn(hgt), dn(a), np.ones((HH, W))], -1); os.makedirs(f'{H}/game/ui/tex', exist_ok=True)
Image.fromarray((out*255+.5).astype(np.uint8)[..., :3], 'RGB').save(f'{H}/game/ui/tex/logo.png'); print({q: [v/K for v in p] for q, p in pos.items()}, 'cx', cx/K, 'tip', tip/K)
if len(sys.argv) > 1: Image.fromarray((dn(a)*255).astype(np.uint8)).resize((W//2, HH//2)).save(sys.argv[1])
