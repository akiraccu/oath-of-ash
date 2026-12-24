"""The Ilvareth choir. Two layers glued together in the same nave:
 1. "Ahh Choir" of MuseScore_General.sf2 (real stereo ensemble, MIT) with random-walk looping instead of static loops
 2. a WORLD-resynthesised ensemble grown from one real CC0 bass-baritone (Hadzi-Fia 'a', Karoryfer): every singer gets
    his/her own vocal tract length, vowel colour, vibrato, drift and timing. That gives us vowels, dynamics and syllables."""
import os, glob, functools, hashlib, json, sys
import numpy as np, soundfile as sf
import pyworld as pw
from scipy import signal
from music_lib import SR, SMP, CACHE, SINC, CT, rng, hz, db, render_seg, smooth_noise, kw, rmsdb, load
FP = 5.0
PART = dict(S=(1.24, 1.32), A=(1.13, 1.21), T=(1.0, 1.08), B=(.90, .97))      # vocal-tract scale relative to the source voice
FORM = {  # F1 F2 F3 F4 F5 (Hz, bw) for a male tract
 'a': ((640, 80), (1080, 95), (2500, 140), (2900, 160), (3400, 200)), 'o': ((430, 60), (800, 80), (2450, 130), (2800, 150), (3300, 200)),
 'u': ((310, 50), (680, 70), (2350, 130), (2750, 150), (3300, 200)), 'e': ((480, 70), (1680, 100), (2450, 130), (2950, 150), (3500, 200)),
 'i': ((290, 50), (2150, 110), (2850, 150), (3250, 180), (3700, 220)), 'm': ((250, 60), (950, 300), (2200, 350), (2800, 350), (3500, 400))}

@functools.lru_cache(40)
def source(path):
    p = CACHE+'/w_'+os.path.basename(path)[:-4]+'.npz'
    if not os.path.exists(p):
        x, sr = sf.read(path); x = x.mean(1); f, t = pw.harvest(x, sr, f0_floor=55, f0_ceil=300, frame_period=FP); f = pw.stonemask(x, f, t, sr)
        sp = pw.cheaptrick(x, f, t, sr, f0_floor=55); ap = pw.d4c(x, f, t, sr, fft_size=(sp.shape[1]-1)*2); np.savez(p, f=f, sp=sp.astype('f4'), ap=ap.astype('f4'))
    z = np.load(p); return z['f'], z['sp'].astype('f8'), z['ap'].astype('f8')
@functools.lru_cache(1)
def sources():
    r = []
    for f in sorted(glob.glob(SMP+'/vocal/Samples/vowel_sustain/a/*.wav')):
        f0 = source(f)[0]; v = f0[f0 > 0]; r.append((69+12*np.log2(np.median(v)/440), f))
    return sorted(r)

@functools.lru_cache(40)
def logsource(path): f, sp, ap = source(path); return np.log(sp+1e-16).astype('f4'), ap.astype('f4')
@functools.lru_cache(400)
def resp(forms, K, scale):
    f = np.arange(K)*SR/((K-1)*2); h = np.ones(K)
    for fc, bw in forms:
        fc, bw = fc*scale, bw*scale; h *= fc**2/np.sqrt((f**2-fc**2)**2+(bw*f)**2)
    return h
def singer(m, dur, vowel, dyn, scale, r, src, onset='', vibd=None, sus=True):
    """one voice. vowel: 'a' or path [(t, vowel)]. dyn 0..1 (vocal effort)"""
    near = sorted(src, key=lambda q: abs(q[0]-m)); z = near[int(r.integers(0, 4))]; f0, sp, ap = source(z[1]); nf = int(dur*1000/FP)+1; t = np.arange(nf)*FP/1000
    ok = np.nonzero(f0 > 0)[0]; a, b = ok[0]+int(.35*1000/FP), ok[-1]-int(.45*1000/FP); a = min(a, b-60)
    k = a+r.uniform(0, .5)*(b-a); d = r.choice([-1, 1]); pos = np.zeros(nf); sp_r = r.uniform(.8, 1.15)       # reflecting walk through the real recording
    for i in range(nf):
        pos[i] = k; k += d*sp_r
        if k > b: k = 2*b-k; d = -1
        if k < a: k = 2*a-k; d = 1
    med = np.median(f0[f0 > 0]); ip = np.clip(pos.astype(int), 0, len(f0)-1); micro = 1200*np.log2(np.maximum(np.interp(pos, np.arange(len(f0)), np.where(f0 > 0, f0, med)), 40)/med); micro = np.clip(micro-np.convolve(micro, np.ones(81)/81, 'same'), -25, 25)
    rate = r.uniform(4.7, 6.0); dep = vibd if vibd is not None else (8+26*dyn)*r.uniform(.5, 1.25); on = r.uniform(.25, .7)
    vib = dep*np.clip((t-on)/.5, 0, 1)*(1+.25*smooth_noise(r, nf, 1, FP/1000))*np.sin(2*np.pi*np.cumsum(rate*(1+.06*smooth_noise(r, nf, .7, FP/1000)))*FP/1000+r.random()*6.28)
    cents = r.normal(0, 7)+7*smooth_noise(r, nf, .9, FP/1000)+micro*.8+vib-r.uniform(20, 90)*np.exp(-t/r.uniform(.03, .08))
    F = hz(m)*2**(cents/1200); fr = np.arange(sp.shape[1])*SR/((sp.shape[1]-1)*2)
    K = sp.shape[1]; q = np.minimum(np.arange(K)/scale, K-1.001); i0 = q.astype(int); w1 = (q-i0).astype('f4'); lsp, ap4 = logsource(z[1]); A_ = lsp[ip]; LS = A_[:, i0]*(1-w1)+A_[:, i0+1]*w1; A_ = ap4[ip]; Ap = A_[:, i0]*(1-w1)+A_[:, i0+1]*w1
    path = [(0, vowel)] if isinstance(vowel, str) else vowel; col = r.uniform(.94, 1.06, 5); T = lambda v: np.log(resp(tuple((c*g, w) for (c, w), g in zip(FORM[v], col)), K, scale)); base = np.log(resp(FORM['a'], K, scale)); hs = np.stack([T(v)-base for _, v in path]); tv = np.array([p[0] for p in path], float)
    W = np.stack([np.interp(t, tv, np.eye(len(path))[i]) for i in range(len(path))], 1); lg = 2*(W@hs)
    # vocal effort: source tilt + singer's formant
    oct_ = np.log2(np.maximum(fr, 200)/700.); tilt = np.where(oct_ > 0, -(1-dyn)*7.5*oct_, 0)-1.0*np.maximum(oct_, 0); ring = 7*dyn*np.exp(-((fr-2850*scale**.4)/520)**2)*(1. if scale < 1.12 else .35)
    lg = lg+(tilt+ring)*np.log(10)/10; lg = np.clip(lg, -16, 9).astype('f4'); S = np.exp(LS+lg)
    e = np.interp(t, [0, r.uniform(.05, .11) if sus else .025, dur-.25 if sus else dur-.12, dur], [0, 1, 1, 0])**1.3
    if onset in ('n', 'm', 'v', 'd', 'r'):                                 # voiced closure: murmur, then the mouth opens
        c = {'n': .10, 'm': .11, 'v': .07, 'd': .05, 'r': .07}[onset]; o = np.clip((t-c)/.045, 0, 1)[:, None]; mur = 2*(np.log(resp(FORM['m'], K, scale))-base)-np.maximum(oct_, 0)*2.2; S = S*np.exp((1-o)*np.clip(mur-lg-1.2, -14, 3)); e = np.maximum(e, 0)*(.55+.45*o[:, 0])
    ener = np.sqrt((S.mean(1))); S = S/np.maximum(np.convolve(ener, np.ones(61)/61, 'same')[:, None], 1e-9)**2*1e-4      # keep singers level
    S = S*(e**2)[:, None]; Ap = np.clip(Ap+(.10*(1-dyn)*np.clip(fr/4000, 0, 1))[None], 1e-3, .999); Ap[:, 0] = np.minimum(Ap[:, 0], .3)
    return pw.synthesize(np.ascontiguousarray(F), np.ascontiguousarray(S, 'f8'), np.ascontiguousarray(Ap, 'f8'), SR, FP)

CONS = {'s': ('s_from_send', 5200, .085, -9), 'k': ('c_from_cat', 1500, .03, -7), 't': ('t_from_time', 3000, .03, -9), 'd': ('d_from_door', 700, .02, -13), 'v': ('v_from_van', 500, .05, -14), 'r': ('r_from_rat', 400, .03, -16), 'g': ('g_from_get', 900, .02, -9)}
def consonant(c, r, up):
    nm, hp, lead, g = CONS[c]; f = sorted(glob.glob(SMP+f'/orks/samples/consonants/{nm}_rr*.wav')); x = load(f[int(r.integers(0, len(f)))])[:, 0]; pos = np.arange(0, len(x)-2, up); x = np.interp(pos, np.arange(len(x)), x)
    x = signal.sosfilt(signal.butter(2, hp, 'hp', fs=SR, output='sos'), x); x = x[:int(.16*SR)]; x = x*np.interp(np.arange(len(x)), [0, len(x)*.7, len(x)], [1, 1, 0]); return x/np.abs(x).max()*db(g), lead

def ensemble(part, m, vowel='a', dyn=.6, dur=9., n=7, onset='', key=0, spread=.8, late=.035, sus=True):
    """stereo ensemble sample, cached. note sounds at 0.12 s into the file"""
    h = hashlib.md5(json.dumps([part, m, vowel, dyn, dur, n, onset, key, spread, late, sus, 5]).encode()).hexdigest()[:14]; p = f'{CACHE}/ch_{h}.wav'
    if os.path.exists(p): return p
    r = rng(h); src = sources(); out = np.zeros((int((dur+.35)*SR), 2)); lo, hi = PART[part]
    for i in range(n):
        x = singer(m, dur, vowel, float(np.clip(dyn+r.normal(0, .08), 0, 1)), r.uniform(lo, hi), r, src, onset, sus=sus); d = .12+late*r.random()*(1 if sus else .5); y = np.zeros(len(out)); k = int(d*SR); L = min(len(x), len(y)-k); y[k:k+L] = x[:L]
        if onset in CONS and onset:
            c, lead = consonant(onset, r, 1.0 if part in 'TB' else 1.18); k = max(0, int((d-lead)*SR)); L = min(len(c), len(y)-k); y[k:k+L] += c[:L]*np.sqrt(np.mean(x[SR//8:SR//2]**2))*3.2
        a = (np.clip(spread*(2*(i+.5)/n-1)+r.normal(0, .05), -1, 1)+1)*np.pi/4; out[:, 0] += y*np.cos(a); out[:, 1] += y*np.sin(a)
    out = signal.sosfilt(signal.butter(2, 60, 'hp', fs=SR, output='sos'), out, axis=0); out *= db(-23-rmsdb(kw(out[int(.3*SR):int(min(dur, 3)*SR)]))); sf.write(p, out.astype('f4'), SR, subtype='FLOAT'); return p

@functools.lru_cache(4)
def fluid():
    """zones of the sampled Ahh choir as (midi, stereo float audio at 44.1k, loop start, loop end)"""
    from music_sf2 import SF2; import soxr
    f = SF2(SMP+'/sf2/MuseScore_General.sf2'); z = f.zones(52); o = []
    for a in z:
        if a['pan'] < 0:
            b = next(q for q in z if q['pan'] > 0 and q['key'] == a['key']); L, R = f.audio(a), f.audio(b); k = min(len(L), len(R)); x = soxr.resample(np.stack([L[:k], R[:k]], 1), a['sr'], SR).astype('f4'); s = SR/a['sr']
            ls, le = int((a['ls']-a['start'])*s), int((a['le']-a['start'])*s); x *= db(-23-rmsdb(kw(x[ls:le]))); o.append((a['root'], np.ascontiguousarray(x), ls, le))
    return o

def choir(out, part, notes, dyn, vowel='a', seed=0, gain=0., layers=(1., 1.), rng_db=22, n=6, att=.10, rel=.35, xf=.12, onset=None, late=.0, sing_dyn=(.25, .85)):
    """part: S A T B. notes: engine N list. vowel: quiet->loud morph 'o>a' or a single vowel. layers: (sampled, resynthesised) gains"""
    from music_lib import tone
    vq, vl = (vowel.split('>')+[vowel])[:2] if '>' in vowel else (vowel, vowel); notes = sorted(notes, key=lambda q: q.t); F = fluid()
    for i, q in enumerate(notes):
        r = rng(seed, part, i, 'ch'); pv = notes[i-1] if i else None; nx = notes[i+1] if i+1 < len(notes) else None; li = pv is not None and q.leg and q.t-pv.e < .03; lo = nx is not None and nx.leg and nx.t-q.e < .03
        xi = xf if li else att; t0 = q.t-xi*.5+late; L = q.e+late-t0+(xf*.6 if lo else rel*3); nc = int(L*SR/CT)+2; dt = CT/SR; tc = np.arange(nc)*dt; ta = t0+tc; e = np.clip(dyn(ta)*np.ones(nc), 0, 1.05)
        z = np.clip(tc/xi, 0, 1); en = np.sin(z*np.pi/2) if li else z*z*(3-2*z)
        en = en*(np.cos(np.clip((ta-(q.e+late-xf*.5))/xf, 0, 1)*np.pi/2) if lo else np.exp(-np.maximum(ta-q.e-late, 0)/(rel*.6))*np.clip((L-tc)/.08, 0, 1)); D = max(.05, q.e-q.t)
        G = db((e-1)*rng_db+gain+1.2*np.sin(np.pi*np.clip(tc/D, 0, 1))*min(1, D/1.5)+(q.acc*np.exp(-tc/.2) if q.acc else 0))*en
        buf = np.zeros(((nc-1)*CT, 2), 'f4')
        if layers[0]:
            for c in range(2):                                              # two different recordings of the hall choir
                zs = sorted(F, key=lambda a: abs(a[0]-q.m-(.0 if c == 0 else (1.6 if r.random() < .5 else -1.6))))[0]; m, x, ls, le = zs; seg = 0.; k = 0
                p = q.m+(-4 if c else 4)/100+3/100*smooth_noise(r, nc, .8, dt)+(np.clip(1-tc/.09, 0, 1)*(pv.m-q.m)*.4 if li else 0); rat = 2**((p-m)/12)
                while seg < L-.05 and k < 60:
                    st = (0 if not li else ls*.5) if k == 0 else ls+r.uniform(0, .25)*(le-ls); ic = int(seg/dt); adv = np.concatenate([[0], np.cumsum(rat[ic:-1])*CT]); j = min(int(np.searchsorted(adv, (le if r.random() < .5 else ls+.8*(le-ls))-st-30)), len(rat)-ic-1); last = j >= len(rat)-ic-1
                    g = G[ic:ic+j+1]*layers[0]*.62; xb = min(.32, j*dt*.45); w = np.arange(len(g))*dt
                    if len(g) < 3: break
                    if k: g = g*np.sin(np.clip(w/xb0, 0, 1)*np.pi/2)
                    if not last: g = g*np.cos(np.clip((w-(j*dt-xb))/xb, 0, 1)*np.pi/2)
                    render_seg(x, float(max(st, 8)), rat[ic:ic+j+1], g.astype('f8'), buf, ic*CT, SINC)
                    if last: break
                    seg += max(j*dt-xb, .05); xb0 = xb; k += 1
        if layers[1]:
            m0 = 2*int(round(q.m/2+.01)); shift = 2**((q.m-m0)/12); ons = ({'v': 'n', 'k': 's'}.get(onset[i % len(onset)], onset[i % len(onset)]) if onset and not li else ''); long = 7. if D > 2.6 else 3.6 if D > .9 else 1.6
            for lay, (v, sd) in enumerate(((vq, sing_dyn[0]), (vl, sing_dyn[1]))):
                w = np.cos(e*np.pi/2) if lay == 0 else np.sin(e*np.pi/2)
                if w.max() < .08: continue
                seg = 0.; k = 0
                while seg < L-.05 and k < 30:
                    x = load(ensemble(part, m0, v, sd, min(long, 3.6) if ons and k == 0 else long, n, ons if k == 0 else '', key=i % 2 if long < 2 else 0)); st = int((.12 if not li else .30)*SR) if k == 0 else int((.5+r.random()*.8)*SR)
                    if k == 0 and ons: st = int(.02*SR)
                    ic = int(seg/dt); j = min(int((len(x)-st-.45*SR)/CT/shift), nc-1-ic); last = j >= nc-1-ic; g = (G*w)[ic:ic+j+1]*layers[1]; xb = min(.5, j*dt*.4); wt = np.arange(len(g))*dt
                    if len(g) < 3: break
                    if k: g = g*np.sin(np.clip(wt/xb0, 0, 1)*np.pi/2)
                    if not last: g = g*np.cos(np.clip((wt-(j*dt-xb))/xb, 0, 1)*np.pi/2)
                    render_seg(x, float(max(st, 8)), np.full(len(g), shift), g.astype('f8'), buf, ic*CT-(int(.10*SR) if k == 0 and ons else 0), SINC)
                    if last: break
                    seg += max(j*dt-xb, .1); xb0 = xb; k += 1
        tone(buf, np.full(nc, 1600.), (e-.8)*7*np.ones(nc), out, int(t0*SR))
if __name__ == '__main__':
    print([(round(a, 2), os.path.basename(b)) for a, b in sources()])
