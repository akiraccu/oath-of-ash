"""Shared audio DSP for OATH OF ASH (voices + sound effects). numpy / scipy only, 48 kHz float.
Signals are 1-D (mono) or (n,2) stereo arrays. Every impulse response is synthesised here."""
import os, subprocess, numpy as np, soundfile as sf
from scipy import signal as sg

SR = 48000
def _scratch():
    """Work folder with dl/usc_sfx (source recordings) and out/audio: $OOA_SCRATCH, else the session scratchpad under the temp folder."""
    import glob, tempfile
    c = [os.environ.get('OOA_SCRATCH')] if os.environ.get('OOA_SCRATCH') else sorted(d for d in glob.glob(tempfile.gettempdir() + '/claude/s/*/scratchpad') if os.path.isdir(d + '/dl/usc_sfx'))
    return (c[-1] if c else tempfile.gettempdir() + '/oath_of_ash').replace('\\', '/')
SCRATCH = _scratch()
OUT = SCRATCH + '/out/audio'

def db(x): return 10 ** (x / 20.0)
def st(x): return 2 ** (x / 12.0)
def n(sec): return int(round(sec * SR))
def rng(seed): return np.random.default_rng(seed)

# ---------- IO ----------
def load(path, mono=True):
    if path.lower().endswith(('.mp3', '.ogg', '.m4a')):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '1' if mono else '2', '-ar', str(SR), '-'],
                             capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(float)
        return x if mono else x.reshape(-1, 2)
    x, sr = sf.read(path, dtype='float64')
    if x.ndim > 1 and mono: x = x.mean(1)
    if sr != SR:
        g = np.gcd(sr, SR); x = sg.resample_poly(x, SR // g, sr // g, axis=0)
    return x

def save_ogg(path, x, q=6):
    """Vorbis through ffmpeg, no metadata."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    x = np.asarray(x, np.float32); ch = 1 if x.ndim == 1 else 2
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', '-', '-map_metadata', '-1',
                        '-fflags', '+bitexact', '-flags:a', '+bitexact', '-c:a', 'libvorbis', '-q:a', str(q), path],
                       input=x.tobytes(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr.decode())

# ---------- filters (zero latency IIR) ----------
def lp(x, f, o=2): return sg.sosfilt(sg.butter(o, min(f, SR * .49), 'low', fs=SR, output='sos'), x, axis=0)
def hp(x, f, o=2): return sg.sosfilt(sg.butter(o, f, 'high', fs=SR, output='sos'), x, axis=0)
def bp(x, a, b, o=2): return sg.sosfilt(sg.butter(o, [a, min(b, SR * .49)], 'band', fs=SR, output='sos'), x, axis=0)
def _rbj(kind, f, g, q):
    A = 10 ** (g / 40); w = 2 * np.pi * f / SR; c = np.cos(w); s = np.sin(w); al = s / (2 * q)
    if kind == 'peak': b = [1 + al * A, -2 * c, 1 - al * A]; a = [1 + al / A, -2 * c, 1 - al / A]
    else:
        r = 2 * np.sqrt(A) * al; k = 1 if kind == 'low' else -1
        b = [A * ((A + 1) - k * (A - 1) * c + r), 2 * k * A * ((A - 1) - k * (A + 1) * c), A * ((A + 1) - k * (A - 1) * c - r)]
        a = [(A + 1) + k * (A - 1) * c + r, -2 * k * ((A - 1) + k * (A + 1) * c), (A + 1) + k * (A - 1) * c - r]
    return np.array(b) / a[0], np.array(a) / a[0]
def peq(x, f, g, q=1.0): b, a = _rbj('peak', f, g, q); return sg.lfilter(b, a, x, axis=0)
def lowshelf(x, f, g, q=.7): b, a = _rbj('low', f, g, q); return sg.lfilter(b, a, x, axis=0)
def highshelf(x, f, g, q=.7): b, a = _rbj('high', f, g, q); return sg.lfilter(b, a, x, axis=0)
def sweep_bp(x, f, bw=1.0, tail=0.0, win=1024):
    """Time-varying log-gaussian band-pass (STFT mask). f = centre curve (Hz), bw = width in octaves (curve or scalar),
    tail = extra energy floor below the centre (0..1) so sweeps keep body."""
    L = len(x); hop = win // 4; fr, t, Z = sg.stft(x, SR, nperseg=win, noverlap=win - hop, boundary='zeros', padded=True)
    i = np.clip((t * SR).astype(int), 0, L - 1); f = np.broadcast_to(np.asarray(f, float), (L,))[i]; bw = np.broadcast_to(np.asarray(bw, float), (L,))[i]
    o = np.log2(np.maximum(fr, 10))[:, None] - np.log2(f)[None]; M = np.exp(-.5 * (o / (bw[None] * .5)) ** 2)
    if tail: M = np.maximum(M, tail * (o < 0) * np.exp(-.5 * (o / 3.5) ** 2))
    return pad(sg.istft(Z * M, SR, nperseg=win, noverlap=win - hop)[1], L)

# ---------- envelopes / time ----------
def curve(pts, length):
    """pts [(sec,val)...] -> linear envelope of `length` samples."""
    t, v = zip(*pts); return np.interp(np.arange(length) / SR, t, v)
def expcurve(pts, length):
    t, v = zip(*pts); return np.exp(np.interp(np.arange(length) / SR, t, np.log(np.maximum(v, 1e-5))))
def fade(x, a=.002, b=.01):
    x = np.array(x, float); i, o = max(1, n(a)), max(1, n(b)); i = min(i, len(x) // 2); o = min(o, len(x) // 2)
    wi = .5 - .5 * np.cos(np.pi * np.arange(i) / i); wo = .5 + .5 * np.cos(np.pi * (np.arange(o) + 1) / o)
    if x.ndim == 2: wi = wi[:, None]; wo = wo[:, None]
    x[:i] *= wi; x[len(x) - o:] *= wo; return x
def pad(x, length):
    if len(x) >= length: return x[:length]
    return np.concatenate([x, np.zeros((length - len(x),) + x.shape[1:])])
def mix(*layers):
    """layers = (signal, gain_dB, offset_sec) ; result long enough for all."""
    L = max(len(s) + n(o) for s, g, o in layers); st2 = any(s.ndim == 2 for s, _, _ in layers); y = np.zeros((L, 2) if st2 else L)
    for s, g, o in layers:
        if st2 and s.ndim == 1: s = np.repeat(s[:, None], 2, 1) * .7071
        y[n(o):n(o) + len(s)] += s * db(g)
    return y
def vari(x, semis):
    """Varispeed: pitch and formants move together, no artefacts, length changes."""
    r = st(semis); m = int(len(x) / r); t = np.arange(m) * r
    if r > 1: x = lp(x, SR * .47 / r, 6)
    from scipy.ndimage import map_coordinates
    f = lambda c: map_coordinates(c, [t], order=3, mode='constant')
    return f(x) if x.ndim == 1 else np.stack([f(x[:, 0]), f(x[:, 1])], 1)
def deess(x, f=4200, thr=-20, amount=.7):
    """Tame sibilant bursts: the band above f is turned down when it rises over `thr` dB relative to the voice level."""
    h = hp(x, f, 2); b = x - h; p = h ** 2 if x.ndim == 1 else (h ** 2).mean(1); q = x ** 2 if x.ndim == 1 else (x ** 2).mean(1); k = np.exp(-1 / (.004 * SR))
    e = 10 * np.log10(sg.filtfilt([1 - k], [1, -k], p) + 1e-12); ref = 10 * np.log10(np.mean(q[q > q.max() * 1e-4]) + 1e-12); g = db(-np.maximum(0, e - ref - thr) * amount); return b + h * (g if x.ndim == 1 else g[:, None])
def wow(x, cents=12, rate=1.2, seed=0, trem=0.0, trem_hz=5.3):
    """Slow random pitch drift (+ optional tremor in cents) - takes the ruler-straight pitch out of synthetic vowels."""
    from scipy.ndimage import map_coordinates
    m = len(x); r = rng(seed); k = max(4, int(m / SR * rate * 2) + 4); d = np.interp(np.arange(m), np.linspace(0, m, k), r.normal(0, cents, k))
    if trem:
        ph = 2 * np.pi * np.cumsum(trem_hz * (1 + .15 * np.interp(np.arange(m), np.linspace(0, m, k), r.normal(0, 1, k)))) / SR; d = d + trem * np.sin(ph)
    t = np.cumsum(2 ** (d / 1200)); t = np.clip(t - t[0] - (t[-1] - t[0] - (m - 1)) * np.arange(m) / m, 0, m - 1); return map_coordinates(x, [t], order=3)
def comp(x, thr=-22, ratio=2.5, atk=.006, rel=.12, knee=6):
    """Feed-forward compressor, threshold relative to the programme's own loud level."""
    p = x ** 2 if x.ndim == 1 else (x ** 2).mean(1); a, b = np.exp(-1 / (atk * SR)), np.exp(-1 / (rel * SR))
    e = np.maximum(sg.lfilter([1 - a], [1, -a], p), sg.lfilter([1 - b], [1, -b], p)); l = 10 * np.log10(e + 1e-10); ref = np.percentile(l[l > l.max() - 30], 95)
    o = l - ref - (thr + 20); g = np.where(o > knee / 2, o, np.where(o < -knee / 2, 0, (o + knee / 2) ** 2 / (2 * knee))) * (1 / ratio - 1); g = db(g); return x * (g if x.ndim == 1 else g[:, None])
def rubber(x, semis=0.0, tempo=1.0, formant='shifted'):
    """Rubber Band (via ffmpeg) for independent pitch / time."""
    ch = 1 if x.ndim == 1 else 2
    f = f'rubberband=pitch={st(semis):.6f}:tempo={tempo:.6f}:formant={formant}:pitchq=quality:channels=together'
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(ch), '-i', '-', '-af', f, '-f', 'f32le', '-'],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    y = np.frombuffer(p.stdout, np.float32).astype(float); return y if ch == 1 else y.reshape(-1, 2)
def trim(x, thr=-50, pre=.002, post=.02):
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); e = sg.lfilter(np.ones(96) / 96, 1, m); k = np.where(e > e.max() * db(thr))[0]
    if not len(k): return x
    return x[max(0, k[0] - 96 - n(pre)):min(len(x), k[-1] + n(post))]

# ---------- colour ----------
def sat(x, drive=6.0, asym=.0):
    """2x oversampled tanh; level-matched for small signals."""
    g = db(drive); u = sg.resample_poly(x, 2, 1, axis=0) * g; y = np.tanh(u + asym) - np.tanh(asym)
    return sg.resample_poly(y, 1, 2, axis=0)[:len(x)] / g ** .55
def noise(length, seed=0, color=0.0):
    """color 0 white, -3 pink, -6 brown (dB/oct)."""
    X = np.fft.rfft(rng(seed).standard_normal(length)); f = np.fft.rfftfreq(length, 1 / SR); f[0] = f[1] if length > 1 else 1
    y = np.fft.irfft(X * (f / 1000) ** (color / 6.0206), length); return y / (np.std(y) + 1e-9)
def modal(freqs, t60s, amps, length, seed=0, beat=0.0):
    """Sum of decaying sines; `beat` splits every mode into a slightly detuned pair (Hz)."""
    r = rng(seed); t = np.arange(length) / SR; y = np.zeros(length)
    for f, d, a in zip(freqs, t60s, amps):
        if f > SR * .45: continue
        e = np.exp(-6.9078 * t / d); y += a * e * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28))
        if beat: y += .6 * a * e * np.sin(2 * np.pi * (f + beat * r.uniform(.5, 1.5)) * t + r.uniform(0, 6.28))
    return y
def grains(length, rate, seed, dur=(.001, .006), f=(1500, 7000), decay=None):
    """Sparse crackle: random short band-limited clicks. `rate` per second, may be a curve."""
    r = rng(seed); y = np.zeros(length); rate = np.broadcast_to(np.asarray(rate, float), (length,))
    for k in np.where(r.random(length) < rate / SR)[0]:
        m = n(r.uniform(*dur)); fr = np.exp(r.uniform(np.log(f[0]), np.log(f[1]))); t = np.arange(m) / SR
        g = np.exp(-5 * t / (m / SR)) * np.sin(2 * np.pi * fr * t + r.uniform(0, 6.28)) * r.pareto(2.2) * .3
        g = np.clip(g, -3, 3); e = min(length, k + m); y[k:e] += g[:e - k]
    return y

# ---------- space ----------
_irs = {}
def make_ir(rt=(2.4, 2.0, .8), dur=3.0, pre=.02, early=.35, n_early=14, early_span=.09, bright=6500, seed=1, stereo=True, attack=.01):
    """Synthetic room: sparse early reflections + three-band decaying diffuse tail. rt = low/mid/high T60."""
    key = (rt, dur, pre, early, n_early, early_span, bright, seed, stereo, attack)
    if key in _irs: return _irs[key]
    r = rng(seed); L = n(dur); chs = []
    for c in range(2 if stereo else 1):
        w = r.standard_normal(L); t = np.arange(L) / SR; lo = lp(w, 350); hi = hp(w, 2600); mid = w - lo - hi
        tail = sum(b * np.exp(-6.9078 * t / d) for b, d in zip((lo, mid, hi), rt)); tail *= 1 - np.exp(-t / attack)
        tail = lp(tail, bright); tail /= np.sqrt((tail ** 2).sum()); e = np.zeros(L)
        for k in range(n_early):
            i = n(early_span * ((k + r.uniform(.2, .8)) / n_early) ** 1.2); e[i:i + 24] += r.choice([-1, 1]) * (1 - k / n_early * .8) * np.hanning(24)
        e = lp(e, bright * .8); e /= np.sqrt((e ** 2).sum()) + 1e-9
        chs.append(np.concatenate([np.zeros(n(pre)), tail * (1 - early) + e * early]))
    _irs[key] = np.stack(chs, 1) if stereo else chs[0]
    return _irs[key]
def conv(x, ir):
    if ir.ndim == 1: return sg.fftconvolve(x, ir if x.ndim == 1 else ir[:, None], axes=0)
    if x.ndim == 1: x = np.repeat(x[:, None], 2, 1)
    return np.stack([sg.fftconvolve(x[:, c], ir[:, c]) for c in (0, 1)], 1)
def room(x, wet_db, **k):
    """dry + wet send (unity-energy IR, so wet_db is the real wet/dry energy ratio)."""
    w = conv(x, make_ir(**k)) * db(wet_db); d = x if w.ndim == x.ndim else np.repeat(x[:, None], 2, 1); return pad(d, len(w)) + w
HALL = dict(rt=(5.2, 4.2, 1.5), dur=5.5, pre=.045, early=.22, early_span=.14, bright=5200, seed=11, attack=.03)
NAVE = dict(rt=(3.6, 3.0, 1.2), dur=3.8, pre=.03, early=.3, early_span=.11, bright=6200, seed=12, attack=.02)
YARD = dict(rt=(.7, .55, .3), dur=.9, pre=.012, early=.6, n_early=9, early_span=.12, bright=5000, seed=13, attack=.006)
STONE = dict(rt=(1.1, .9, .45), dur=1.2, pre=.008, early=.45, early_span=.05, bright=7000, seed=14, attack=.006)

# ---------- levels ----------
def _kw(x):
    y = highshelf(x, 1681.97, 4.0, .7072); return hp(y, 38.1, 2)
def lufs(x):
    """BS.1770 gated loudness; clips under 0.4 s are measured as one block."""
    y = _kw(x); y = y[:, None] if y.ndim == 1 else y; w = n(.4); h = n(.1)
    if len(y) <= w: z = (y ** 2).mean(0).sum(); return -.691 + 10 * np.log10(z + 1e-12)
    z = np.array([(y[i:i + w] ** 2).mean(0).sum() for i in range(0, len(y) - w + 1, h)]); l = -.691 + 10 * np.log10(z + 1e-12)
    g = z[l > -70]
    if not len(g): return -99.0
    r = -.691 + 10 * np.log10(g.mean()) - 10; g = g[-.691 + 10 * np.log10(g + 1e-12) > r]; return -.691 + 10 * np.log10(g.mean())
def st_max(x, w=.4):
    """Loudest momentary block (what the ear judges on a one-shot)."""
    y = _kw(x); y = y[:, None] if y.ndim == 1 else y; e = (y ** 2).sum(1); m = min(n(w), len(e)); c = np.cumsum(np.r_[0, e])
    return -.691 + 10 * np.log10(((c[m:] - c[:-m]) / n(w)).max() + 1e-12)
def limit(x, ceil=-1.5, look=.003, rel=.06):
    """Look-ahead peak limiter."""
    p = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); c = db(ceil); w = n(look) * 2 + 1
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    g = np.minimum(1, c / np.maximum(maximum_filter1d(p, w), 1e-9)); a = np.exp(-1 / (rel * SR)); y = np.empty_like(g); s = 1.0
    for i, v in enumerate(g): s = v if v < s else v + (s - v) * a; y[i] = s
    y = uniform_filter1d(y, max(1, w // 2)); q = x * (y if x.ndim == 1 else y[:, None])
    return np.clip(q, -c, c)
def finish(x, peak=-1.5, fin=.001, fout=.02, dc=18):
    x = hp(x, dc) if dc else x; x = fade(x, fin, fout); return x / (np.abs(x).max() + 1e-9) * db(peak)
