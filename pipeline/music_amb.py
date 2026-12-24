"""Ambience beds. Everything lives on a circle: noise is filtered with circular FFTs, events and reverb tails wrap around,
so each file loops from its last sample to its first with nothing to hide. usage: python pipeline/music_amb.py [name..]"""
import sys, os, json
import numpy as np, soundfile as sf
import music_lib as M
from music_lib import SR, db, rng, tail, lufs, write_ogg
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT+'/game/audio/amb'; WIP = M.SCRATCH+'/out/music'
def cconv(x, h):
    n = len(x); k = int(np.ceil(len(h)/n))*n; H = np.zeros((n, h.shape[1])); q = np.pad(h, ((0, k-len(h)), (0, 0))).reshape(k//n, n, -1).sum(0); return np.fft.irfft(np.fft.rfft(x, axis=0)*np.fft.rfft(q, axis=0), n, axis=0)
def nave(x, rt, dark=1., wet=0., pre=.03):
    h = tail(rt, dark, pre); L, R = x[:, :1], x[:, 1:]; return (cconv(L, h[:, [0, 2]])+cconv(R, h[:, [1, 3]]))*db(wet)
def slow(r, n, lo, hi, slope=1., k=None):
    """periodic random curve, unit variance, energy between lo..hi Hz with 1/f**slope"""
    c = max(64, n//441); f = np.fft.rfftfreq(c, n/SR/c); a = np.where((f >= lo) & (f <= hi), 1/np.maximum(f, 1e-6)**slope, 0); s = np.fft.irfft(a*np.exp(2j*np.pi*r.random(len(f)))*(1+.3*r.standard_normal(len(f))), c); s = (s-s.mean())/s.std(); t = np.arange(n)*c/n; i = t.astype(int); w = t-i; w = w*w*(3-2*w); return s[i % c]*(1-w)+s[(i+1) % c]*w
def noise(r, n, shape):
    """periodic noise with an arbitrary magnitude response shape(f)"""
    f = np.fft.rfftfreq(n, 1/SR); s = np.fft.irfft(shape(np.maximum(f, 1))*(r.standard_normal(len(f))+1j*r.standard_normal(len(f))), n); return s/s.std()
def bandset(r, n, cs, width=.22):
    f = np.fft.rfftfreq(n, 1/SR); lf = np.log2(np.maximum(f, 1)); o = []
    for c in cs:
        z = (r.standard_normal(len(f))+1j*r.standard_normal(len(f)))*np.exp(-.5*((lf-np.log2(c))/width)**2); s = np.fft.irfft(z, n); o.append((s/s.std()).astype('f4'))
    return o
def add(x, y, k, g=(1, 1)):
    i = (k+np.arange(len(y))) % len(x); np.add.at(x[:, 0], i, y*g[0]); np.add.at(x[:, 1], i, y*g[1])
def wind(r, n, lo, hi, nb, gust, tilt, whistles, move=.35):
    """gusts open the spectrum upwards as they grow; whistles are narrow resonances whose pitch follows the pressure"""
    cs = np.geomspace(lo, hi, nb); out = np.zeros((n, 2)); g = slow(r, n, 1/26, .30, .55); fl = slow(r, n, .5, 7, .7); d = int(move*SR)
    for ch in range(2):
        G = np.roll(g, ch*d)*.85+.35*slow(r, n, 1/22, .5, .6); P = np.clip(.52+.24*G, .06, 1.25); fr = 1+.16*np.roll(fl, ch*d//3)*np.clip(P, .3, 1)
        for c, b in zip(cs, bandset(r, n, cs, np.log2(hi/lo)/nb*.6)):
            x = np.log2(c/lo)/np.log2(hi/lo); out[:, ch] += b*fr*db(-tilt*np.log2(c/lo)-(1-np.clip(P, 0, 1))*(gust*(.35+x)))*(1+.25*slow(r, n, .3, 4, .8))
        for f0, q, dep, lv in whistles:
            B = np.geomspace(f0*2**-dep, f0*2**dep, 9); fc = np.log2(f0)+dep*.8*np.clip((P-.55)*1.6, -1, 1)+.03*slow(r, n, .4, 5, .5); a = np.clip((P-.30)*1.35, 0, 1.2)**2
            for c, b in zip(B, bandset(r, n, B, dep*2/9*.55)): out[:, ch] += b*np.exp(-.5*((np.log2(c)-fc)/(q))**2)*a*db(lv)
    return out
def wind_night():
    n = 48*SR; r = rng('wind_night'); x = wind(r, n, 100, 15000, 32, 21, 2.5, [(430, .05, .5, 1), (720, .035, .42, -4), (245, .06, .4, 0), (1150, .03, .3, -12)])
    ash = noise(r, n, lambda f: 1/(1+(2600/f)**4)/(1+(f/8500)**4))                         # ash and dead grass moved by the same gusts, in small grains
    gr = np.zeros(n); k = r.integers(0, n, 2600); a = np.minimum(r.pareto(2.2, 2600)*.25, .9); p = np.clip(.5+.3*slow(rng('g'), n, 1/60, .35, .9), 0, 1)
    for i, v in zip(k, a): L = int(r.uniform(.004, .05)*SR); j = (i+np.arange(L)) % n; gr[j] += v*p[i]*np.hanning(L)
    for ch in range(2): x[:, ch] += .05*x.std()*np.roll(ash, ch*3001)*np.roll(gr, ch*700)*1.6
    return x*.8+nave(x, 3.5, 1.2, -13), -27
def ravine_wind():
    n = 56*SR; r = rng('ravine'); x = wind(r, n, 62, 13000, 30, 20, 2.9, [(152, .05, .45, 5), (318, .03, .45, 1), (534, .026, .38, -4), (893, .02, .3, -11)], move=.8); rum = noise(r, n, lambda f: 1/(1+(24/f)**6)/(1+(f/58)**4)); 
    for ch in range(2): x[:, ch] += rum*x.std()*.17*np.clip(1+.5*slow(r, n, 1/50, .4, .8), .1, 2.5)
    e = np.zeros((SR*2, 2)); 
    for i in range(7): e[int((.21+.17*i+.02*r.random())*SR), i % 2] = .62**i                  # cliff-to-cliff echoes under the reverb
    return x*.55+cconv(x, e)*.45+nave(x, 6.5, 1.3, -5), -26
def cathedral_hum():
    n = 60*SR; r = rng('hum'); t = np.arange(n)/SR; x = np.zeros((n, 2)); L = n/SR; q = lambda f: round(f*L)/L
    for f, a in ((36.7, .5), (73.4, 1.), (73.75, .55), (110.1, .5), (146.8, .34), (147.3, .2), (174.4, .10), (220.2, .13), (293.6, .07), (311.5, .035), (440.3, .03)):
        for ch in range(2): x[:, ch] += a*np.sin(2*np.pi*q(f*(1+(ch-.5)*.0009))*t+r.random()*6.28)*np.clip(.62+.3*slow(r, n, 1/60, .12, .8), .05, 1.5)
    x *= .10/x.std(); air = wind(r, n, 60, 9000, 26, 12, 3.6, [(196, .05, .3, -10), (392, .03, .25, -19)]); x += air/air.std()*.055
    import music_choir as C; g = np.zeros((n, 2))                                              # those who may not sleep: a choir smeared until it is only stone
    for i, (m, st, pn) in enumerate(((38, 4, .3), (45, 9, .7), (39, 27, .6), (46, 31, .35), (38, 46, .5), (50, 50, .6))):
        y = M.load(C.ensemble('B' if m < 45 else 'T', m, 'u', .25, 7., 6))[int(.4*SR):int(6.9*SR)].mean(1); y = y*np.hanning(len(y)); add(g, y, int(st*SR), (1-pn, pn))
    g = nave(g, 8., 1.5); x += g/g.std()*.020; k = np.zeros((n, 2))
    for i in range(9):                                                                        # settling stone, a grain of mortar, somewhere far off
        f = r.uniform(260, 1300); m = int(.25*SR); tt = np.arange(m)/SR; y = sum(np.sin(2*np.pi*f*z*tt+r.random()*6)*np.exp(-tt/(.010/z)) for z in (1, 1.53, 2.31, 3.4))*r.uniform(.2, 1); y += r.standard_normal(m)*np.exp(-tt/.006)*1.3; p = r.random(); add(k, y, int(r.random()*n), (1-p, p))
    return x+nave(k, 6.5, 1.1)*.35*.06/.02*.12+0, -29
def water_drip():
    n = 44*SR; r = rng('drip'); d = np.zeros((n, 2)); far = np.zeros((n, 2))
    spots = [(1080, 4.3, .25, 1., .2), (1530, 6.7, .72, .7, .35), (820, 9.9, .5, .85, .5), (2090, 8.6, .9, .4, .6), (1290, 13.8, .1, .55, .75), (660, 17.0, .62, .8, .8)]
    for f, per, pan, lv, dist in spots:                                                       # each leak in the vault keeps its own nervous rhythm
        t = r.random()*per
        while t < n/SR:
            k = int(t*SR)
            for b in range(1+(r.random() < .35)+(r.random() < .12)):
                v = lv*r.uniform(.45, 1)*(.45**b); m = int(.32*SR); tt = np.arange(m)/SR; f1 = f*r.uniform(.93, 1.08)*(1+.35*b); tau = r.uniform(.010, .026)*(1000/f1)**.4; sw = f1*(.82+.75*(1-np.exp(-tt/.026)))
                y = np.sin(2*np.pi*np.cumsum(sw)/SR)*np.exp(-tt/tau)*(1-np.exp(-tt/.0012)); y += .5*np.sin(2*np.pi*np.cumsum(sw*.47)/SR)*np.exp(-tt/(tau*1.6))*(1-np.exp(-tt/.003)); y += .5*r.standard_normal(m)*np.exp(-tt/.0014)+.10*r.standard_normal(m)*np.exp(-tt/.012); add(d, y*v*(1-dist*.6), k+int(b*r.uniform(.055, .13)*SR), (np.cos(pan*np.pi/2), np.sin(pan*np.pi/2))); add(far, y*v, k+int(b*.09*SR), (1-pan*.7, .3+pan*.7))
            t += per*r.uniform(.55, 1.5)
    x = d*.55+nave(far, 4.2, .85, -6.5, .045); lap = np.stack([noise(r, n, lambda f: 1/(1+(180/f)**4)/(1+(f/900)**3))*np.clip(slow(r, n, .15, 2.2, .7)*.5+.3, 0, 3) for _ in range(2)], 1); x += lap*x.std()*.16; room = np.stack([noise(r, n, lambda f: 1/(1+(50/f)**4)/(1+(f/260)**2.6)) for _ in range(2)], 1); return x+room*x.std()*.16, -31
def ember_crackle():
    n = 36*SR; r = rng('ember'); x = np.zeros((n, 2)); roar = lambda: noise(r, n, lambda f: 1/(1+(55/f)**4)/(1+(f/210)**2.2)); fl = slow(r, n, .3, 9, .55); br = slow(r, n, 1/18, .5, .8)
    for ch in range(2): x[:, ch] = roar()*np.clip(1+.26*fl+.25*br+.10*slow(r, n, 1, 11, .5), .35, 2.2)*.015+noise(r, n, lambda f: 1/(1+(1500/f)**3)/(1+(f/6500)**3))*np.clip(1+.22*fl+.25*br, .45, 2)*.0024
    act = np.clip(.62+.34*slow(r, n, 1/14, 1.2, .5), .22, 2); t = 0.
    def snap(k, v, p, bright):
        m = int(r.uniform(.006, .030)*SR); tt = np.arange(m)/SR; y = r.standard_normal(m)*np.exp(-tt/(m/SR*.16)); f = r.uniform(900, 3400)*bright; y += 1.3*np.sin(2*np.pi*f*tt*(1-.8*tt/.03*.2)+r.random()*6)*np.exp(-tt/r.uniform(.0014, .005)); y[0] *= .4; y = np.diff(y, prepend=0)*.6+y*.4; add(x, y*v, k, (np.cos(p*np.pi/2), np.sin(p*np.pi/2)))
    while t < n/SR:
        k = int(t*SR) % n; v = min(r.pareto(1.6)*.036+.016, .42); p = np.clip(r.normal(.5, .16), .05, .95); snap(k, v, p, r.uniform(.6, 1.8))
        if v > .16:                                                                           # a log gives way: body thump and a spill of sparks
            m = int(.12*SR); tt = np.arange(m)/SR; add(x, np.sin(2*np.pi*(118+60*np.exp(-tt/.01))*tt)*np.exp(-tt/.028)*v*.8, k, (.7, .7))
            for j in range(r.integers(4, 14)): snap(k+int(r.exponential(.09)*SR), v*r.uniform(.05, .3), np.clip(p+r.normal(0, .12), 0, 1), r.uniform(.9, 2.2))
        t += r.exponential(1/(14*act[k]))
    return x+nave(x, 1.6, 1.2, -19), -30
def norm(x, L):
    f = np.fft.rfftfreq(len(x), 1/SR); x = np.fft.irfft(np.fft.rfft(x, axis=0)*(1/np.sqrt(1+(24/np.maximum(f, .1))**4)*(f > 0))[:, None], len(x), axis=0); x = x*db(L-lufs(np.concatenate([x, x[:SR*3]]))); p = np.abs(x).max(); c = db(-4.5)
    if p > c: h = np.abs(x) > c*.6; x = np.where(h, np.sign(x)*(c*.6+c*.4*np.tanh((np.abs(x)-c*.6)/(c*.4))), x)
    return x.astype('f4')
if __name__ == '__main__':
    j = {}; p = OUT+'/amb.json'; os.makedirs(OUT, exist_ok=True)
    if os.path.exists(p): j = json.load(open(p))
    for k in sys.argv[1:] or ['wind_night', 'ravine_wind', 'cathedral_hum', 'water_drip', 'ember_crackle']:
        x, L = globals()[k](); x = norm(x, L); write_ogg(f'{OUT}/{k}.ogg', x, .5); sf.write(f'{WIP}/{k}.wav', x, SR); j[k] = dict(file=k+'.ogg', loop_start=0., loop_end=len(x)/SR, lufs=L, gain=3.5); print(k, j[k], 'peak %.2f' % np.abs(x).max(), flush=True)
    json.dump(j, open(p, 'w'), indent=1)
