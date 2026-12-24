"""OATH OF ASH score engine: sample index, sampler, reverb, mastering. numpy + numba only.
Everything is 44.1 kHz float32 stereo (n,2). Pitches are MIDI floats (60 = C4). Times are seconds.
Dynamics ("expression") run 0..1 and drive level, velocity-layer crossfades and brightness together."""
import os, re, glob, json, math, zlib, functools
import numpy as np, soundfile as sf
from numba import njit
from scipy import signal
SR = 44100
import sys
SCRATCH = os.environ.get('OOA_SCRATCH') or os.path.dirname(os.path.dirname(os.path.abspath(sys.prefix))).replace('\\', '/')          # default: the folder that holds tools/py
SMP = SCRATCH + '/dl/samples'; CACHE = SCRATCH + '/out/music/cache'; os.makedirs(CACHE, exist_ok=True)
NN = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}

def midi(s):
    """'Bb3' 'C#4' -> midi number"""
    if isinstance(s, (int, float)): return float(s)
    m = re.match(r'([A-Ga-g])([#b]*)(-?\d)$', s); assert m, s
    return NN[m[1].upper()] + m[2].count('#') - m[2].count('b') + 12*(int(m[3])+1)
def hz(m): return 440*2**((np.asarray(m, float)-69)/12)
def db(x): return 10**(np.asarray(x, float)/20)
def rng(*k): return np.random.default_rng(zlib.crc32(repr(k).encode()))

# ---------------------------------------------------------------- K weighting / levels
def kw(x):
    b1, a1 = [1.53090959966, -2.65116903197, 1.16916686231], [1.0, -1.66363794186, 0.71259543123]   # 44.1 k
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.98916967, 0.98919159]
    return signal.lfilter(b2, a2, signal.lfilter(b1, a1, x, axis=0), axis=0)
def rmsdb(x): return 10*np.log10(np.mean(np.square(x))*(x.shape[1] if x.ndim > 1 else 1)+1e-14)

# ---------------------------------------------------------------- pitch
def yin(x, lo, hi, n=None):
    """difference function minimum inside [lo,hi] Hz -> (f0, aperiodicity)"""
    n = n or min(len(x)//2, 16384); x = x[:2*n].astype(np.float64); x = x-x.mean()
    T = min(int(SR/lo)+2, n-2)
    f = np.fft.rfft(x, 4*n); g = np.fft.rfft(x[:n], 4*n); ac = np.fft.irfft(f*np.conj(g), 4*n)[:T+2]
    c = np.concatenate([[0], np.cumsum(x**2)]); e = c[n:n+T+2]-c[:T+2]
    d = np.maximum(e[0]+e-2*ac, 1e-12)
    cm = d*np.arange(T+2)/np.maximum(np.concatenate([[1], np.cumsum(d[1:])]), 1e-12); cm[0] = 1
    a = max(2, int(SR/hi)); k = a+int(np.argmin(cm[a:T])); v = cm[k]
    if 0 < k < T:
        p, q, r = cm[k-1], cm[k], cm[k+1]; den = p-2*q+r
        if abs(den) > 1e-9: return SR/(k+0.5*(p-r)/den), v
    return SR/k, v

# ---------------------------------------------------------------- sample index
VS, VC = SMP+'/vsco/', SMP+'/vcsl/'
ISI, MSM = VC+'Idiophones/Struck Idiophones/', VC+'Membranophones/Struck Membranophones/'
AER = VC+'Aerophones/Edge-blown Aerophones/'
# name: (glob, kind, layer regex -> ordered layer names or None). kind: s=sustain, h=pitched hit, u=unpitched
DEF = {
 'vns':    (VS+'Strings/Violin Section/susVib/*.wav', 's', r'_v(\d)'),
 'vns_t':  (VS+'Strings/Violin Section/Trem/*.wav', 's', r'_v(\d)'),
 'vns_s':  (VS+'Strings/Violin Section/Spic/*.wav', 'h', r'_v(\d)'),
 'vns_p':  (VS+'Strings/Violin Section/Pizz/*.wav', 'h', r'_v(\d)'),
 'vas':    (VS+'Strings/Viola Section/susvib/*.wav', 's', r'_v(\d)'),
 'vas_t':  (VS+'Strings/Viola Section/trem/*.wav', 's', r'_v(\d)'),
 'vas_s':  (VS+'Strings/Viola Section/spic/*.wav', 'h', r'_v(\d)'),
 'vas_p':  (VS+'Strings/Viola Section/pizz/*.wav', 'h', r'_v(\d)'),
 'vcs':    (VS+'Strings/Cello Section/susvib/*.wav', 's', r'_v(\d)'),
 'vcs_t':  (VS+'Strings/Cello Section/trem/*.wav', 's', r'_v(\d)'),
 'vcs_s':  (VS+'Strings/Cello Section/spic/*.wav', 'h', r'_v(\d)'),
 'vcs_p':  (VS+'Strings/Cello Section/pizzT/*.wav', 'h', r'_v(\d)'),
 'vln':    (VS+'Strings/Solo Violin/Arco Vib/*.wav', 's', r'_(p|f)\.'),
 'cb':     (SMP+'/bass/arco/*.wav', 's', r'_(pp|p|mf|f|ff)_'),
 'cb_v':   (VS+'Strings/Solo Contrabass/SusVib/*.wav', 's', r'_v(\d)'),
 'cb_t':   (VS+'Strings/Solo Contrabass/Trem/*.wav', 's', r'_v(\d)'),
 'cb_s':   (VS+'Strings/Solo Contrabass/Spic/*.wav', 'h', r'_v(\d)'),
 'cb_p':   (VS+'Strings/Solo Contrabass/Pizz/*.wav', 'h', r'_v(\d)'),
 'vc':     (SMP+'/cello/Samples/sus/*.wav', 's', r'_(p|mp|mf|f)_'),
 'vc_s':   (SMP+'/cello/Samples/staccato/*.wav', 'h', r'_(p|mp|mf|f)_'),
 'vc_p':   (SMP+'/cello/Samples/pizzcato/*.wav', 'h', None),
 'horn':   (VS+'Brass/F Horn/sus/*.wav', 's', r'_v(\d)'),
 'horn_s': (VS+'Brass/F Horn/stac/*.wav', 'h', r'_v(\d)'),
 'tbn':    (VS+'Brass/Tenor Trombone/sus/*.wav', 's', r'_v(\d)'),
 'tbn_s':  (VS+'Brass/Tenor Trombone/stac/*.wav', 'h', r'_v(\d)'),
 'tpt':    (VS+'Brass/Trumpet/sus/*.wav', 's', r'_v(\d)'),
 'tpt_v':  (VS+'Brass/Trumpet/susvib/*.wav', 's', r'_v(\d)'),
 'tpt_s':  (VS+'Brass/Trumpet/stac/*.wav', 'h', r'_v(\d)'),
 'tuba':   (VS+'Brass/Tuba/sus/*.wav', 's', r'_v(\d)'),
 'tuba_s': (VS+'Brass/Tuba/stac/*.wav', 'h', r'_v(\d)'),
 'bsn':    (VS+'Woodwinds/Bassoon/sus/*.wav', 's', r'_v(\d)'),
 'cl':     (VS+'Woodwinds/Clarinet/susLong/*.wav', 's', r'_v(\d)'),
 'fl':     (VS+'Woodwinds/Flute/susvib/*.wav', 's', r'_v(\d)'),
 'ob':     (VS+'Woodwinds/Oboe/Vib/*.wav', 's', r'_v(\d)'),
 'organ':  (AER+'Pipe Organ/Loud/*.wav', 's', None),
 'organ_q':(AER+'Pipe Organ/Quiet/*.wav', 's', None),
 'ped':    (AER+'Pipe Organ/Loud Pedal/*.wav', 's', None),
 'ped_q':  (AER+'Pipe Organ/Quiet Pedal/*.wav', 's', None),
 'harp':   (VC+'Chordophones/Composite Chordophones/Concert Harp/*.wav', 'h', r'_(p|mf|f)\d?\.'),
 'pno':    (VC+'Chordophones/Zithers/Grand Piano, Kawai - Legacy/Sustains/*.wav', 'h', r'_v(\d)'),
 'glass':  (VC+'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/*.wav', 's', None),
 'bell':   (ISI+'Tubular Bells 1/*.wav', 'h', r'_(pp|p|mf|f|ff)_'),
 'bell2':  (ISI+'Tubular Bells 2/*.wav', 'h', r'_v(\d)'),
 'vibb':   (ISI+'Vibraphone/Bowed/*.wav', 's', None),
 'timp':   (MSM+'Timpani 2/Hit/*.wav', 'h', r'_v(\d)'),
 'timp1':  (MSM+'Timpani 1/Hit/*.wav', 'h', r'_v(\d)'),
 'timp_r': (MSM+'Timpani 1/Roll/*.wav', 's', r'_v(\d)'),
 'gong':   (ISI+'Gong 1/*.wav', 'u', None),
 'cym1':   (ISI+'Suspended Cymbal 1/*.wav', 'u', None),
 'cym2':   (ISI+'Suspended Cymbal 2/*.wav', 'u', None),
 'bd1':    (MSM+'Bass Drum 1/*.wav', 'u', None),
 'bd2':    (MSM+'Bass Drum 2/*.wav', 'u', None),
 'bd3':    (MSM+'Bass Drum 3 - Legacy/*.wav', 'u', None),
 'giant':  (VS+'VSCO 1 Percussion/drums/other/ethnic/giant/**/*.wav', 'u', None),
 'frame':  (MSM+'Frame Drum/*.wav', 'u', None),
 'tom':    (MSM+'Tom 2/Mallet/*.wav', 'u', None),
 'tenor':  (MSM+'Legacy Toms/tenor_lower/*.wav', 'u', None),
 'anvil':  (ISI+'Anvil/*.wav', 'u', None),
 'brake':  (ISI+'Brake Drum/*.wav', 'u', None),
 'hbell':  (ISI+'Hand Bells, Nepalese/*.wav', 'u', None),
 'ocean':  (VC+'Membranophones/Other Membranophones/Ocean Drum/*.wav', 'u', None),
}
ORDER = {k: i for i, k in enumerate(['pp','p','mp','mf','f','ff'])}

TIMP = {(False, k): v for k, v in {'1B':75.7,'1C':82.1,'1D':91.2,'2A':99.4,'2B':112.2,'3A':117.4,'3B':131.2,'3C':147.,'4A':177.8,'5A':198.,'6A':175.3,'6B':164.4,'6C':158.5,'6D':147.5,'6E':138.5,'6':132.6,'7A':102.3,'7B':96.7,
        '7D':92.,'7E':88.8,'8A':172.6,'8E':188.2}.items()} | {(True, k): v for k, v in {'1':90.5,'2':121.,'3':142.5,'4':168.9,'5':191.8}.items()}
FREE = {'timp', 'timp1', 'timp_r'}
def env(x, w=0.01):
    m = np.abs(x).max(1) if x.ndim > 1 else np.abs(x); n = max(1, int(w*SR)); k = len(m)//n
    return m[:k*n].reshape(k, n).max(1), n

def analyse(path, kind, nominal):
    x, sr = sf.read(path, dtype='float32', always_2d=True)
    if sr != SR:
        import soxr; x = soxr.resample(x, sr, SR).astype('f4')
    e, h = env(x); pk = e.max()+1e-9
    on = int(np.argmax(e > pk*(0.06 if kind == 's' else 0.12)))*h
    seg = np.abs(x[max(0, on-h):on+h]).max(1); on = max(0, on-h)+int(np.argmax(seg > pk*0.03))
    r = dict(path=os.path.relpath(path, SMP).replace('\\', '/'), on=on, n=len(x), peak=float(pk))
    er = np.sqrt(np.convolve(e**2, np.ones(9)/9, 'same'))
    if kind == 's':
        a = on//h; med = np.median(er[a+10:max(a+20, int(len(er)*.8))]); hot = np.nonzero(er > med*0.35)[0]
        r['end'] = int(hot[-1])*h
        att = int(np.argmax(er[a:] > med*0.8)); r['att'] = att*h
        s0, s1 = on+max(int(.25*SR), r['att']), r['end']-int(.15*SR)
        if s1-s0 < SR//4: s0, s1 = on, r['end']
        body = x[s0:s1]
    else:
        r['end'] = len(x); body = x[on:on+int(0.35*SR)]; r['att'] = 0
    r['lev'] = float(rmsdb(kw(body)))
    if nominal is not None:
        m = x.mean(1); y = m[on+int(.08*SR):] if kind == 'h' else body.mean(1)
        if len(y) < 9000: y = m[on:]
        best = None
        for o in (-2, -1, 0, 1, 2):
            c = nominal+12*o
            if not 20 < c < 108: continue
            f, v = yin(y, float(hz(c-.9)), float(hz(c+.9)))
            v += 0.012*(o == -1)+0.02*(o < -1)+0.004*(o > 0)   # prefer the higher of period multiples only when really periodic
            if best is None or v < best[1]-1e-3: best = (f, v, o)
        # subharmonics of a true period also score well: walk up while the octave above is nearly as periodic
        f, v, o = best
        while o < 2:
            c = nominal+12*(o+1)
            if c >= 108: break
            f2, v2 = yin(y, float(hz(c-.9)), float(hz(c+.9)))
            if v2 < max(0.12, v*1.6): f, v, o = f2, v2, o+1
            else: break
        r['midi'] = float(69+12*np.log2(f/440)); r['ap'] = float(v); r['oct'] = o; r['nom'] = nominal
        r['alt'] = {}
        for q in (-1, 0, 1, 2):
            c = nominal+12*q
            if 20 < c < 108:
                f, v = yin(y, float(hz(c-.9)), float(hz(c+.9))); r['alt'][str(q)] = (float(69+12*np.log2(f/440)), float(v))
    return r

def fix_octaves(z):
    """one octave convention per library: outliers are detection errors"""
    c = {}
    for r in z: c[r['oct']] = c.get(r['oct'], 0)+1
    o = max(c, key=c.get)
    for r in z:
        if r['oct'] != o and str(o) in r['alt']: r['midi'], r['ap'] = r['alt'][str(o)]; r['oct'] = o; r['fixed'] = 1

def index_one(k):
    g, kind, lay = DEF[k]; z = []
    for f in sorted(glob.glob(g, recursive=True)):
        b = os.path.basename(f); nom = None
        if k in FREE: nom = None
        elif kind != 'u':
            m = re.search(r'(?:^|_)([A-Ga-g][#b]?-?\d)(?=_|\.)', b)
            if not m: print('no note', b); continue
            nom = midi(m[1][0].upper()+m[1][1:])
        try: r = analyse(f, kind, nom)
        except Exception as ex: print('bad', b, ex); continue
        if k in FREE:                                            # timpani: no note names, find the (1,1) mode
            x = load(r['path']); f, v = yin(x[r['on']+int(.06*SR):, :].mean(1), 62, 215, 20000); r.update(midi=float(69+12*np.log2(f/440)), ap=float(v), oct=0, alt={})
        if lay:
            m = re.search(lay, b); r['lay'] = (ORDER.get(m[1]) if m and not m[1].isdigit() else int(m[1])) if m else -1
            if r['lay'] < 0: continue
        else: r['lay'] = 0
        z.append(r)
    if z and kind != 'u' and k not in FREE: fix_octaves(z)
    return z

@functools.lru_cache(1)
def index():
    p = CACHE+'/index.json'
    if not os.path.exists(p):
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(3) as ex: json.dump(dict(zip(DEF, ex.map(index_one, DEF))), open(p, 'w'))
    I = json.load(open(p))
    for k in FREE:                                                 # principal (1,1) modes read off the pooled spectra
        for r in I[k]:
            m = re.match(r'Timpani(\d)([A-E]?)', r['path'].split('/')[-1]); f = TIMP.get((k != 'timp', m[1]+m[2])); r['midi'] = float(69+12*np.log2(f/440)) if f else -99.
        I[k] = [r for r in I[k] if r['midi'] > 0]
    for k in ('bell', 'bell2'):                                    # struck tubes: the strike note is virtual, trust the label
        for r in I[k]: r['midi'] = r['nom']+12*r['oct']
    for k, z in I.items(): I[k] = [r for r in z if r.get('ap', 0) < .7 or k in FREE or 'bell' in k]
    return I

# ================================================================ sampler
@functools.lru_cache(500)
def load(path):
    x, sr = sf.read(path if os.path.isabs(path) else SMP+'/'+path, dtype='float32', always_2d=True)
    if sr != SR:
        import soxr; x = soxr.resample(x, sr, SR).astype('f4')
    return np.ascontiguousarray(np.repeat(x, 2, 1) if x.shape[1] == 1 else x[:, :2])

_P, _TAPS = 512, 16
def _sinc():
    t = np.arange(_TAPS)-(_TAPS//2-1); r = np.zeros((_P+1, _TAPS), 'f4')
    for p in range(_P+1):
        u = t-p/_P; w = np.kaiser(2001, 7.5)[np.clip(((u/(_TAPS/2)+1)*1000).astype(int), 0, 2000)]; k = np.sinc(u*0.965)*w; r[p] = k/k.sum()
    return r
SINC = _sinc(); CT = 32                      # control interval in samples

@njit(fastmath=True, nogil=True, cache=True)
def render_seg(x, pos, ratio, gain, out, o0, tab):
    """read x from fractional position pos with per-control-point pitch ratio and gain, add into out at o0"""
    n = len(x); N = len(out); m = (len(ratio)-1)*32
    for i in range(m):
        c = i >> 5; f = (i & 31)*0.03125
        r = ratio[c]+(ratio[c+1]-ratio[c])*f; g = gain[c]+(gain[c+1]-gain[c])*f
        k = int(pos); o = o0+i
        if k >= n-9: break
        if 0 <= o < N and g > 1e-6 and k >= 7:
            ph = (pos-k)*512; p = int(ph); q = ph-p; a = 0.0; b = 0.0
            for j in range(16):
                w = tab[p, j]+(tab[p+1, j]-tab[p, j])*q; a += x[k-7+j, 0]*w; b += x[k-7+j, 1]*w
            out[o, 0] += a*g; out[o, 1] += b*g
        pos += r
    return pos

@njit(fastmath=True, nogil=True, cache=True)
def tone(x, fc, gdb, out, o0):
    """time-varying high shelf (gdb per control point above fc[]), adds x into out"""
    l0 = 0.0; l1 = 0.0; N = len(out)
    for i in range(len(x)):
        c = i >> 5; f = (i & 31)*0.03125; g = 10**((gdb[c]+(gdb[c+1]-gdb[c])*f)/20); k = 1-math.exp(-6.2832*(fc[c]+(fc[c+1]-fc[c])*f)/44100)
        l0 += k*(x[i, 0]-l0); l1 += k*(x[i, 1]-l1); o = o0+i
        if 0 <= o < N: out[o, 0] += l0+g*(x[i, 0]-l0); out[o, 1] += l1+g*(x[i, 1]-l1)

@njit(fastmath=True, nogil=True, cache=True)
def align(x, start, buf, o0, ratio, period):
    """shift `start` by up to one period so the joined waveform correlates best with what is already in buf at o0"""
    best = -1e30; bs = start; n = min(1400, len(buf)-o0-1); st = max(1, int(period/40))
    if n < 200: return start
    for d in range(0, int(period*ratio)+1, st):
        a = 0.0
        for i in range(0, n, 3):
            k = int(start+d+i*ratio)
            if k >= len(x): break
            a += (x[k, 0]+x[k, 1])*(buf[o0+i, 0]+buf[o0+i, 1])
        if a > best: best = a; bs = start+d
    return bs

def smooth_noise(r, n, rate, dt):
    """band-limited random walk-ish curve, unit variance, `rate` Hz"""
    k = max(4, int(n*dt*rate)+4); p = r.standard_normal(k); return np.interp(np.arange(n)*dt*rate, np.arange(k), signal.lfilter([.5, .5], [1], p)*1.4)

def zones(inst): return index()[inst] if isinstance(inst, str) else inst
def pick(inst, m, k, lay=None, span=4.5):
    """k-th nearest zone (rotates through the round robins of the neighbourhood)"""
    z = [r for r in zones(inst) if (lay is None or r['lay'] == lay)]
    z.sort(key=lambda r: (round(abs(r['midi']-m)*1.0), r['path'])); near = [r for r in z if abs(r['midi']-m) <= max(span, abs(z[0]['midi']-m)+.3)] or z[:1]
    return near[k % len(near)]

class N:
    """one note: start, end (s), pitch, plus optional accent, legato flag and slide"""
    __slots__ = ('t', 'e', 'm', 'acc', 'leg', 'port')
    def __init__(s, t, e, m, acc=0., leg=True, port=None): s.t, s.e, s.m, s.acc, s.leg, s.port = t, e, m, acc, leg, port

def sus(out, inst, notes, dyn, seed=0, gain=0., copies=1, det=5., spread=.35, late=.012, rng_db=24, soft=.0, rel=.25, vib=None, layers=None,
        shelf=(1800, 11), swell=1.2, xf=.09, span=3.2, level=-23., bow=.30, delay=0., tight=.006, zone_k=None, attack=1., keyfc=True, drift=4., scoop=1., pre=.02):
    """Sustained / legato voice. dyn(t)->0..1 may be vectorised. copies = players or stands: each uses other recordings, detune, timing and pan."""
    notes = sorted(notes, key=lambda n: n.t); Z = zones(inst); lays = sorted({z['lay'] for z in Z}) if layers is None else layers; nl = len(lays)
    for c in range(copies):
        r = rng(seed, c, str(inst)[:9] if isinstance(inst, str) else 'x'); cd = 0 if copies == 1 else det*(2*c/(copies-1)-1)+r.normal(0, det*.25)
        pan = 0 if copies == 1 else spread*(2*c/(copies-1)-1); lag = delay+(0 if copies == 1 else late*r.random()+late*.5*c/copies)
        phase0 = r.random()*6.28; pt = None
        for i, n in enumerate(notes):
            pv = notes[i-1] if i else None; nx = notes[i+1] if i+1 < len(notes) else None
            li = pv is not None and n.leg and n.t-pv.e < .03 and pv.m != n.m; lo = nx is not None and nx.leg and nx.t-n.e < .03 and nx.m != n.m
            t0 = pt if li and pt is not None else n.t+lag+r.normal(0, tight)-pre*(not soft); pt = None
            t1 = nx.t+lag+r.normal(0, tight) if lo else n.e+lag
            if lo: pt = t1
            xi = min(xf*(1+.05*min(abs(n.m-pv.m), 7)), .45*(n.e-n.t)) if li else 0
            xo = min(xf*(1+.05*min(abs(nx.m-n.m), 7)), .45*(nx.e-nx.t)) if lo else rel
            s0 = t0-xi*.5; L = t1-s0+(xo*.6 if lo else xo*3.2); nc = int(L*SR/CT)+2; dt = CT/SR; tc = np.arange(nc)*dt; ta = s0+tc
            e = np.clip(np.asarray(dyn(ta), float)*np.ones(nc), 0, 1.05); dur = max(.05, t1-t0)
            # phrase shaping inside each note
            shp = swell*np.sin(np.pi*np.clip((tc-xi)/dur, 0, 1)**.8)*min(1, dur/1.2)-.35*swell
            if n.acc: shp = shp+n.acc*np.exp(-np.maximum(tc-xi, 0)/.13)
            # pitch: detune, slow drift, scoop / portamento, vibrato
            p = np.full(nc, n.m+cd/100.)+drift/100*smooth_noise(r, nc, 1.3, dt)
            if li:
                iv = pv.m-n.m; g = n.port if n.port is not None else .045+.006*min(abs(iv), 9); p += iv*np.clip(1-tc/max(g+xi*.5, .02), 0, 1)**2*(.55 if n.port is None else 1)
            else: p -= scoop*(.10+.08*r.random())*np.exp(-tc/.05)
            if lo: iv = nx.m-n.m; p += iv*.16*np.clip((ta-(t1-xo*.4))/(xo*.8), 0, 1)
            vg = 0
            if vib:
                rate, dep, on = vib; on = min(on, dur*.35) if not li else min(on*.6, dur*.3)
                w = np.clip((tc-xi-on)/.45, 0, 1)*np.clip((dur+.1-tc)/.15, 0, 1); w = w*w*(3-2*w)
                rt = rate*(1+.07*smooth_noise(r, nc, .8, dt)+.05*(e-.5)); ph = phase0+np.cumsum(rt)*dt*2*np.pi
                dp = dep/100*(.55+.75*e)*(1+.25*smooth_noise(r, nc, 1.1, dt)); p += w*dp*np.sin(ph); vg = w*.9*np.sin(ph+.9)
            # envelope
            if li: q = np.clip(tc/max(xi, 1e-3), 0, 1); en = np.sin(q*np.pi/2)
            elif soft: q = np.clip(tc/soft, 0, 1); en = q*q*(3-2*q)
            else: en = np.clip(tc/.006, 0, 1)
            if lo: q = np.clip((ta-(t1-xo*.5))/xo, 0, 1); en = en*np.cos(q*np.pi/2)
            else: en = en*np.exp(-np.maximum(ta-t1, 0)/(rel*.55)); en *= np.clip((L-tc)/.05, 0, 1)
            G = db((e-1)*rng_db+shp+vg+gain)*en/np.sqrt(copies)
            buf = np.zeros(((nc-1)*CT, 2), 'f4')
            u = np.clip(e, 0, 1)*(nl-1) if nl > 1 else np.zeros(nc)
            if copies == 1 and nl > 1 and dur < 1.6: u = np.full(nc, float(round(u[len(u)//2])))      # solo: do not double two recordings on short notes
            for li_, la in enumerate(lays):
                w = np.clip(1-np.abs(u-li_), 0, 1); w = np.sin(w*np.pi/2)
                if w.max() < .03: continue
                zk = (zone_k if zone_k is not None else c+i*(copies > 1)+0) ; z = pick(inst, n.m+cd/100, zk, la, span if copies > 1 else .6)
                seg_t = 0.; k = 0
                while seg_t < L-.05 and k < 40:
                    x = load(z['path']); zg = db(level-z['lev']); on = z['on']; att = min(z['att'], int(.6*SR))
                    if k == 0 and not li: start = on-60 if not soft else on+int(att*.5*(1-attack))
                    elif k == 0: start = on+int(min(att*.55+.05*SR, .22*SR))
                    else: start = on+att+int((.1+.5*r.random())*.35*max(0, z['end']-on-att))
                    start = max(start, 8); ic = int(seg_t/dt); rat = 2**((p[ic:]-z['midi'])/12.)
                    adv = np.concatenate([[0], np.cumsum(rat[:-1])*CT]); fin = z['end']-int(.12*SR)-start; j = int(np.searchsorted(adv, fin)); last = j >= len(rat)-1
                    j = min(j, len(rat)-1); g = (G*w)[ic:ic+j+1]*zg
                    if len(g) < 3: break
                    xb = min(bow, j*dt*.4)
                    if k: g = g*np.sin(np.clip(np.arange(len(g))*dt/xb0, 0, 1)*np.pi/2)
                    if not last: g = g*np.cos(np.clip((np.arange(len(g))*dt-(j*dt-xb))/xb, 0, 1)*np.pi/2)
                    if k and copies == 1: start = align(x, int(start), buf, ic*CT, float(rat[0]), SR/float(hz(n.m)))
                    render_seg(x, float(start), rat[:j+1].astype('f8'), g.astype('f8'), buf, ic*CT, SINC)
                    if last: break
                    seg_t += max(j*dt-xb, .08); xb0 = xb; k += 1; z = pick(inst, n.m+cd/100, zk+k, la, span if copies > 1 else 1.6)
            if pan: a = (pan+1)*np.pi/4; buf *= np.array([np.cos(a), np.sin(a)], 'f4')*1.414
            f0 = float(hz(n.m)); fc = np.full(nc, max(shelf[0], f0*2.2) if keyfc else shelf[0]); gd = (e-.75)*shelf[1]*np.ones(nc)
            tone(buf, fc, gd, out, int(s0*SR))

WRAP = [0]                                                      # loop length in samples while a looping piece is being played, else 0
_pat = {}
def pat(z):
    """perceptual attack: seconds from the zone's onset until it speaks (-6 dB of its attack peak). players anticipate by this much"""
    k = z['path']
    if k not in _pat: x = load(k)[int(z['on']):int(z['on'])+int(.4*SR)].mean(1); e = np.convolve(x**2, np.ones(176)/176, 'same')[::22]; _pat[k] = float(np.argmax(e > .25*e[:int(.25*SR/22)].max())*22/SR)
    return _pat[k]
def hits(out, inst, ev, seed=0, gain=0., copies=1, det=5., spread=.3, late=.010, rng_db=26, layers=None, tight=.006, rel=.09, shelf=(1500, 12), span=2.6,
         level=-20., ring=None, delay=0., trans=0., filt=None, lead=.045):
    """Short notes. ev: (t, midi|None, vel 0..1[, dur]). Round robins rotate over neighbouring recordings, never repeating."""
    Z = [z for z in zones(inst) if not filt or re.search(filt, z['path'])]; lays = sorted({z['lay'] for z in Z}) if layers is None else layers; Z = [z for z in Z if z['lay'] in lays]
    for c in range(copies):
        r = rng(seed, c, 'hit', str(inst)[:9]); cd = 0 if copies == 1 else det*(2*c/(copies-1)-1); pan = 0 if copies == 1 else spread*(2*c/(copies-1)-1); used = []
        for x_ in ev:
            t, m, v = x_[:3]; dur = x_[3] if len(x_) > 3 else None; v = float(np.clip(v+r.normal(0, .025), .02, 1.05))
            la = lays[int(np.clip(round(v*(len(lays)-1)+r.normal(0, .18)), 0, len(lays)-1))]; z = [q for q in Z if q['lay'] == la]
            if m is not None:
                m = m+trans; d0 = min(abs(q['midi']-m) for q in z); z = [q for q in z if abs(q['midi']-m) <= max(span, d0+.4)]
                z.sort(key=lambda q: abs(q['midi']-m)+r.random()*1.6+(6 if q['path'] in used[-2:] else 0)+(2.5 if q['path'] in used[-4:] else 0))
            else: z.sort(key=lambda q: r.random()+(3 if q['path'] in used[-2:] else 0))
            z = z[0]; used.append(z['path']); x = load(z['path']); rt = 2**(((m-z['midi']) if m is not None else trans)/12+(cd+r.normal(0, 3))/1200)
            avail = (len(x)-z['on'])/SR/rt; D = min(avail, (dur+rel*4) if dur else (ring or avail)); nc = int(D*SR/CT)+2; tc = np.arange(nc)*CT/SR
            pa = pat(z)/rt; pa = pa if pa < .17 else 0.; skip = max(0., pa-lead); ld = pa-skip                          # blooming metal (gongs) is left alone
            g = db((v-1)*rng_db+gain+r.normal(0, .5)+level-z['lev'])/np.sqrt(copies)*np.ones(nc)
            if dur: g *= np.exp(-np.maximum(tc-ld-dur, 0)/rel)
            if skip: g *= np.clip((tc+.002)/.008, 0, 1)
            g *= np.clip((D-tc)/min(.05+.1*D, .4), 0, 1)
            buf = np.zeros(((nc-1)*CT, 2), 'f4'); render_seg(x, float(max(8, z['on']-40+skip*rt*SR)), np.full(nc, rt, 'f8'), g.astype('f8'), buf, 0, SINC)
            if pan: a = (pan+1)*np.pi/4; buf *= np.array([np.cos(a), np.sin(a)], 'f4')*1.414
            o = int((t+delay-ld+r.normal(0, tight)+(late*(r.random()-.5) if copies > 1 else 0))*SR); fc, gd = np.full(nc, float(shelf[0])), np.full(nc, (v-.8)*shelf[1]); tone(buf, fc, gd, out, o)
            if o < 0 and WRAP[0]: tone(buf[:-o], fc, gd, out, o+WRAP[0])                                                  # the breath before the first downbeat belongs to the end of the loop

# ================================================================ space
def seat(x, pan=0., width=1., depth=0., hp=None, lp=None, eq=()):
    """place a stereo stem on stage: width, equal power pan with a little inter-aural delay, air absorption with distance"""
    if hp: x = signal.sosfilt(signal.butter(2, hp, 'hp', fs=SR, output='sos'), x, axis=0)
    if lp: x = signal.sosfilt(signal.butter(1, lp, 'lp', fs=SR, output='sos'), x, axis=0)
    for f, g, q in eq: x = signal.sosfilt(shelfq(f, g, .7, hi=q == 'hs') if isinstance(q, str) else peq(f, g, q), x, axis=0)
    if depth: x = signal.sosfilt(shelfq(5200, -7*depth, .6), x, axis=0)
    m, s = (x[:, 0]+x[:, 1])*.5, (x[:, 0]-x[:, 1])*.5*width; a = (pan+1)*np.pi/4; l, r = (m+s)*np.cos(a)*1.414, (m-s)*np.sin(a)*1.414
    d = int(abs(pan)*.00045*SR)
    if d: l, r = (l, np.roll(r, 0)) if pan > 0 else (l, r); (l if pan > 0 else r)[d:] = (l if pan > 0 else r)[:-d].copy()
    return np.stack([l, r], 1).astype('f4')
def peq(f, g, q):
    A = 10**(g/40); w = 2*np.pi*f/SR; al = np.sin(w)/(2*q); b = [1+al*A, -2*np.cos(w), 1-al*A]; a = [1+al/A, -2*np.cos(w), 1-al/A]; return np.array([[*(np.array(b)/a[0]), 1., a[1]/a[0], a[2]/a[0]]])
def shelfq(f, g, q=.7, hi=True):
    A = 10**(g/40); w = 2*np.pi*f/SR; c = np.cos(w); al = np.sin(w)/2*np.sqrt((A+1/A)*(1/q-1)+2) if q < 1 else np.sin(w)/2*1.414; s = 2*np.sqrt(A)*al; k = 1 if hi else -1
    b = [A*((A+1)+k*(A-1)*c+s), -2*k*A*((A-1)+k*(A+1)*c), A*((A+1)+k*(A-1)*c-s)]; a = [(A+1)-k*(A-1)*c+s, 2*k*((A-1)-k*(A+1)*c), (A+1)-k*(A-1)*c-s]
    return np.array([[*(np.array(b)/a[0]), 1., a[1]/a[0], a[2]/a[0]]])

def early(pan, depth, seed=1, room=(27., 46., 24.)):
    """image-source early reflections for a seat: stereo in/out sparse IR (n,2) applied to the mid signal"""
    W, D, H = room; src = np.array([pan*W*.30, 6+depth*22, 1.8]); mic = np.array([0, -3., 3.2]); h = np.zeros((int(.16*SR), 2)); d0 = np.linalg.norm(src-mic); r = rng(seed, pan, depth)
    for ix in range(-2, 3):
        for iy in range(-1, 2):
            for iz in range(0, 3):
                if ix == iy == iz == 0: continue
                p = np.array([ix*W+(src[0] if ix % 2 == 0 else -src[0]), (src[1] if iy == 0 else (2*(D-8)-src[1] if iy == 1 else -14-src[1])), (src[2] if iz == 0 else 2*H-src[2] if iz == 1 else -src[2])])
                v = p-mic; d = np.linalg.norm(v); n = abs(ix)+abs(iy)+(iz > 0); t = (d-d0)/343+r.normal(0, .0006); k = int(t*SR)
                if not 40 < k < len(h)-60: continue
                g = d0/d*.80**n; az = v[0]/d; q = 1-np.exp(-6.28*(9000*.62**n)/SR); ir = q*(1-q)**np.arange(50); a = (np.clip(az*1.15, -1, 1)+1)*np.pi/4
                h[k:k+50, 0] += g*np.cos(a)*ir*r.choice([-1, 1], p=[.25, .75]); h[k+int(az*12)+12:k+int(az*12)+62, 1] += g*np.sin(a)*ir
    return h

@functools.lru_cache(12)
def tail(rt=6.5, dark=1., pre=.032, low=1., seed=7):
    """cathedral late field: band-wise decays (stone + incense-dark air), slow density build-up, decorrelated 2x2 matrix"""
    fn = f'{CACHE}/ir_{rt}_{dark}_{pre}_{low}_{seed}.npy'
    if os.path.exists(fn): return np.load(fn)
    n = int((rt*1.12+.2)*SR); t = np.arange(n)/SR; r = np.random.default_rng(seed); out = []
    bands = [(20, 90, .95*low, -4), (90, 180, 1.06*low, -1), (180, 360, 1.07, 0), (360, 720, 1.0, 0), (720, 1440, .90, -.6), (1440, 2880, .72, -2.2*dark), (2880, 5760, .50, -5*dark), (5760, 11000, .30, -9.5*dark), (11000, 20000, .17, -17*dark)]
    nz = [r.standard_normal(n) for _ in range(4)]
    for ch in range(4):
        y = np.zeros(n)
        for lo, hi, k, g in bands:
            x = nz[ch] if lo >= 180 else .55*nz[ch]+.835*nz[ch % 2]       # lows are more coherent across the input side
            b = signal.sosfilt(signal.butter(3, [lo, min(hi, 21000)], 'bp', fs=SR, output='sos'), x); d = np.exp(-6.91*t/(rt*k)); d = .9*d+.1*np.exp(-6.91*t/(rt*k*.35))
            y += b*d*10**(g/20)
        y *= 1-np.exp(-t/.045); out.append(y)
    p = int(pre*SR); h = np.zeros((n+p, 4)); 
    for ch in range(4): h[p:, ch] = out[ch]
    h *= np.clip((n+p-np.arange(n+p))/(.15*n), 0, 1)[:, None]; h /= np.sqrt((h[:, :2]**2).sum()); np.save(fn, h.astype('f4')); return h.astype('f4')

def conv(x, h): return signal.oaconvolve(np.asarray(x, 'f4'), np.asarray(h, 'f4'), axes=0)

def ride(x, pts):
    """fader automation: [(seconds, dB), ...] with raised-cosine moves"""
    t = np.arange(0, len(x)+512, 512)/SR; p = [q[0] for q in pts]; g = [q[1] for q in pts]; i = np.clip(np.searchsorted(p, t, 'right')-1, 0, max(len(p)-2, 0)); a, e = np.array(p)[i], np.array(p)[np.minimum(i+1, len(p)-1)]
    u = np.clip((t-a)/np.maximum(e-a, 1e-6), 0, 1); u = .5-.5*np.cos(np.pi*u); v = np.array(g)[i]*(1-u)+np.array(g)[np.minimum(i+1, len(p)-1)]*u; return (x*np.interp(np.arange(len(x)), np.arange(len(t))*512, db(v))[:, None]).astype(x.dtype)

class Mix:
    """stems -> seat -> early reflections + shared late reverb -> sum"""
    def __init__(s, dur, rt=6.5, dark=1., pre=.032, low=1., tail_s=None): s.T = tail_s or rt*1.15+.5; s.n = int((dur+s.T)*SR); s.L = int(round(dur*SR)); s.stems = {}; s.rv = (rt, dark, pre, low); s.set = {}
    def stem(s, name, **kw):
        if name not in s.stems: s.stems[name] = np.zeros((s.n, 2), 'f4'); s.set[name] = dict(gain=0., pan=0., width=1., depth=.4, er=-9., send=-12., hp=None, lp=None, eq=(), shp=140, slp=None)
        s.set[name].update(kw); return s.stems[name]
    def render(s, solo=None, wet=0., report=True):
        dry = np.zeros((s.n, 2)); send = np.zeros((s.n, 2)); s.lv = {}
        for k, x in s.stems.items():
            if solo and k not in solo: continue
            q = s.set[k]; x = ride(x, q['auto']) if q.get('auto') else x; y = seat(x, q['pan'], q['width'], q['depth'], q['hp'], q['lp'], q['eq'])*db(q['gain']); er = conv(y.mean(1)[:, None], early(q['pan'], q['depth']))[:s.n]
            y2 = y*db(-3.5*q['depth'])+er*db(q['er']); dry += y2; z = (y+er*.5)*db(q['send'])
            if q['shp']: z = signal.sosfilt(signal.butter(2, q['shp'], 'hp', fs=SR, output='sos'), z, axis=0)
            if q['slp']: z = signal.sosfilt(signal.butter(1, q['slp'], 'lp', fs=SR, output='sos'), z, axis=0)
            send += z; e2 = (kw(y2[:s.L])**2).sum(1); w = int(.4*SR); e2 = np.add.reduceat(e2, np.arange(0, len(e2), w))/w; s.lv[k] = (10*np.log10(e2.mean()+1e-12)-.7, 10*np.log10(np.percentile(e2, 97)+1e-12)-.7)
        h = tail(*s.rv); w = np.stack([conv(send[:, 0], h[:, 0])+conv(send[:, 1], h[:, 1]), conv(send[:, 0], h[:, 2])+conv(send[:, 1], h[:, 3])], 1)[:s.n]; s.wet = w*db(wet); s.dry = dry
        if report: print('  stems mean/loud:', ' '.join(f'{k}:{v[0]:.0f}/{v[1]:.0f}' for k, v in s.lv.items()), '| dry %.1f wet %.1f' % (rmsdb(kw(dry)), rmsdb(kw(s.wet))))
        return dry+s.wet

# ================================================================ loop + master
def unroll(y, L, T):
    """y = single pass incl. tail (n>=L). returns first pass + T seconds of the steady-state loop: play all, then loop from T"""
    n = L+int(T*SR); out = np.zeros((n, 2)); k = 0
    while k < n:
        m = min(len(y), n-k)
        if m <= 0: break
        out[k:k+m] += y[:m]; k += L
    return out

@njit(fastmath=True, cache=True)
def _follow(d, a, r):
    y = np.empty_like(d); s = d[0]
    for i in range(len(d)): c = a if d[i] > s else r; s = d[i]+(s-d[i])*c; y[i] = s
    return y
def comp(x, thr=-22., ratio=1.8, att=.03, rel=.28, knee=8., hpf=90, mix=1.):
    sc = signal.sosfilt(signal.butter(1, hpf, 'hp', fs=SR, output='sos'), x, axis=0); p = (sc**2).mean(1); p = signal.lfilter([1-np.exp(-1/(.012*SR))], [1, -np.exp(-1/(.012*SR))], p); l = 10*np.log10(p+1e-10); o = l-thr
    gr = np.where(o < -knee/2, 0, np.where(o > knee/2, o, (o+knee/2)**2/(2*knee)))*(1/ratio-1); g = _follow(-gr, np.exp(-1/(att*SR)), np.exp(-1/(rel*SR))); return x*(1-mix+mix*db(-g))[:, None], g
def true_peak(x): return max(np.abs(signal.resample_poly(x[a:a+SR*20], 4, 1, axis=0)).max() for a in range(0, len(x), SR*20))
def limit(x, ceil=-1.2, look=.004, rel=.12):
    c = db(ceil); k = int(look*SR); up = np.abs(signal.resample_poly(x, 2, 1, axis=0)).max(1); pk = np.maximum(up[::2], up[1::2])[:len(x)]
    from scipy.ndimage import maximum_filter1d
    need = np.maximum(maximum_filter1d(pk, 2*k+1)/c, 1); g = _follow(20*np.log10(need), np.exp(-1/(.0012*SR)), np.exp(-1/(rel*SR))); g = np.maximum(g, 0)
    g = np.maximum(g, 20*np.log10(np.maximum(pk/c, 1))); g = signal.lfilter(np.ones(32)/32, [1], np.concatenate([g[16:], np.zeros(16)])); return x*db(-g)[:, None], g.max()
def lufs(x):
    import pyloudnorm; return pyloudnorm.Meter(SR).integrated_loudness(x)
def master(x, target, eq=(), thr=-20., ratio=1.7, drive=.0, air=-1.5, hp=30, ceil=-1.2, ref=None, verbose=True):
    """static gain -> eq -> bus comp -> soft saturation -> loudness -> true peak limiter. ref: slice used for loudness measurement"""
    ref = ref or slice(None); x = signal.sosfilt(signal.butter(2, hp, 'hp', fs=SR, output='sos'), x, axis=0); x = signal.sosfilt(shelfq(7500, air, .7), x, axis=0)
    for f, g, q in eq: x = signal.sosfilt(shelfq(f, g, .7, hi=q == 'hs') if isinstance(q, str) else peq(f, g, q), x, axis=0)
    x = x*db(-18-lufs(x[ref])); x, gr = comp(x, thr, ratio)
    if drive: d = db(drive); x = np.tanh(x*d)/d
    for _ in range(2): x = x*db(target-lufs(x[ref])); y, lg = limit(x, ceil); x = x*db(target-lufs(y[ref]))
    y, lg = limit(x, ceil)
    if verbose: print('  master: comp GR max %.1f mean %.1f, limiter max %.1f dB, LUFS %.1f, TP %.2f dBTP' % (gr.max(), gr.mean(), lg, lufs(y[ref]), 20*np.log10(true_peak(y))))
    return y.astype('f4')

def write_ogg(path, x, q=.62):
    """libvorbis through libsndfile in blocks (big single writes overflow its stack)"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with sf.SoundFile(path, 'w', SR, 2, format='OGG', subtype='VORBIS', compression_level=1-q) as f:
        for a in range(0, len(x), 4096): f.write(x[a:a+4096])
