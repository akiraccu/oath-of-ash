"""Building blocks for the sound design: clean takes from CC0 recordings + synthesis primitives + level control."""
import os, json, numpy as np
import sfx_dsp as D
from sfx_dsp import db, n, SR, sg, mix, fade, lp, hp, bp, peq, sat, noise, curve, expcurve, vari, modal, grains, pad, conv, make_ir
USC = D.SCRATCH + '/dl/usc_sfx/wav/'; NPS = D.SCRATCH + '/dl/nps_audio/'
_raw, _prof = {}, {}

def raw(k):
    if k not in _raw: _raw[k] = D.load(NPS + k[4:] + '.mp3' if k.startswith('nps:') else USC + k + '.wav')
    return _raw[k]
def denoise(x, k, amt=1.6, floor=.06):
    """Spectral gate; the noise print is the quietest part of the same recording."""
    N = 1024; f = lambda y: sg.stft(y, SR, nperseg=N, noverlap=N * 3 // 4)[2]
    if k not in _prof:
        r = raw(k); m = len(r) // 4800; e = (r[:m * 4800].reshape(m, 4800) ** 2).mean(1); e[e < 1e-12] = 9; q = np.argsort(e)[:max(2, m // 25)]
        _prof[k] = np.sqrt(np.mean([(np.abs(f(r[i * 4800:(i + 1) * 4800])) ** 2).mean(1) for i in q], 0))
    Z = f(x); A = np.abs(Z); g = np.clip(1 - (amt * _prof[k][:, None] / (A + 1e-12)) ** 2, floor ** 2, 1) ** .5
    from scipy.ndimage import uniform_filter
    g = uniform_filter(g, (3, 3)); return pad(sg.istft(Z * g, SR, nperseg=N, noverlap=N * 3 // 4)[1], len(x))
def nrm(x): return x / (np.abs(x).max() + 1e-9)
def take(k, t, d, st=0.0, a=.002, b=.05, h=45, pre=.006, gate=True, rev=False):
    """One event: [t-pre, t+d] of a recording, cleaned, peak 1; `st` = varispeed semitones."""
    i = max(0, n(t - pre)); r = raw(k); w = n(.12); y = r[max(0, i - w):i + n(d + pre) + w].copy()
    if gate: y = denoise(y, k)
    y = y[min(i, w):][:n(d + pre)]; y = fade(hp(y, h), a, min(b, d * .6)); y = y[::-1] if rev else y
    return nrm(vari(y, st) if st else y)
def hit(k, t, d, st=0.0, dk=None, b=None, h=45, gate=True, hold=.012):
    """An impact take: aligned on its real transient (starts 1.5 ms before it) and forced to die away with time constant dk."""
    x = take(k, t, d + .05, st, a=.0005, b=.04, h=h, pre=.03, gate=gate); m = np.abs(x); e = np.convolve(m, np.ones(24) / 24, 'same')[:n(.12)]; i = max(0, int(np.argmax(e > .32 * e.max())) - n(.0015)); x = x[i:i + n(d)]
    g = np.exp(-np.maximum(0, np.arange(len(x)) / SR - hold) / (dk or d * .36)); return nrm(fade(x * g, .0006, min(.06, d * .3)))
def thump(f0, f1, dur, tau=None, drop=.035, click=.0, drive=4):
    t = np.arange(n(dur)) / SR; f = f1 + (f0 - f1) * np.exp(-t / drop); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (tau or dur / 4)) * np.minimum(1, t / .0015)
    if click: y += click * noise(len(y), 5) * np.exp(-t / .002) * .3
    return nrm(sat(fade(y, .0005, dur * .3), drive))
def whoosh(dur, f, bw=1.2, seed=0, apex=.5, color=-3, lo=.35, sharp=1.0, tail=.0):
    """Air displaced by a blade: band of noise whose centre and level rise to the apex and fall after it."""
    L = n(dur); t = np.linspace(0, 1, L); a = apex; e = np.where(t < a, np.exp(-((t - a) / (a * .38 / sharp)) ** 2), np.exp(-(np.abs(t - a) / ((1 - a) * .42 / sharp)) ** 1.5))
    y = D.sweep_bp(noise(L, seed, color), f * (lo + (1 - lo) * e), bw * (.8 + .5 * e), tail=tail); return nrm(fade(y * e, .004, dur * .2))
BAR = (1, 2.756, 5.404, 8.933, 13.34, 18.6)
def blade(f1, dur, seed=0, t60=1.0, bright=.8, beat=3.0):
    """Struck steel bar: flexural + a few torsional modes, slightly doubled so it shimmers."""
    r = D.rng(seed); F = [f1 * k * r.uniform(.985, 1.015) for k in BAR] + [f1 * k * r.uniform(.98, 1.02) for k in (1.93, 3.71, 6.6, 10.3)]
    T = [t60 / (1 + .18 * i) for i in range(6)] + [t60 * .4] * 4; A = [bright ** i for i in range(6)] + [.35, .3, .25, .15]
    return nrm(fade(modal(F, T, A, n(dur), seed, beat), .0004, dur * .25))
def plate(f1, dur, seed=0, t60=.5, m=26, spread=11.0):
    """Shield / armour plate: dense inharmonic modes, highs die first."""
    r = D.rng(seed); F = np.sort(f1 * r.uniform(1, spread, m)); F[0] = f1; return nrm(fade(modal(F, t60 * (F / f1) ** -.55 * r.uniform(.6, 1.2, m), (F / f1) ** -.35 * r.uniform(.4, 1, m), n(dur), seed), .0004, dur * .25))
def sub(f0, f1, dur, atk=.004, tau=None):
    t = np.arange(n(dur)) / SR; f = f1 + (f0 - f1) * np.exp(-t / (dur * .25)); return nrm(fade(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (tau or dur * .3)) * np.minimum(1, t / atk), .001, dur * .3))
def tone(freqs, dur, atk, rel, seed=0, amps=None, vib=.002):
    """Soft detuned pad partials (used very quietly: warmth, not melody)."""
    r = D.rng(seed); t = np.arange(n(dur)) / SR; y = np.zeros(len(t))
    for i, f in enumerate(freqs):
        for d in (-.0021, .0017):
            y += (amps[i] if amps else 1 / (1 + i * .5)) * np.sin(2 * np.pi * f * (1 + d) * t + vib * f / 5 * np.sin(2 * np.pi * r.uniform(3.5, 5) * t) + r.uniform(0, 6))
    return nrm(y * curve([(0, 0), (atk, 1), (dur - rel, .8), (dur, 0)], len(t)) ** 1.4)
def swell(x, dur, p=2.0): return x[:n(dur)] * np.linspace(0, 1, len(x[:n(dur)])) ** p
def suck(dur, f=900, seed=0): return nrm(swell(D.sweep_bp(noise(n(dur), seed, -3), np.geomspace(f * .25, f * 1.6, n(dur)), 1.6), dur, 3) * np.r_[np.ones(n(dur) - n(.012)), np.linspace(1, 0, n(.012))])
def breath(d, seed=0, vowel=(420, 780, 2300), q=5.0, atk=1.0, rel=2.0):
    """Unpitched choir of breath: noise through three formants. No whistle, no 'ghost' moan."""
    x = noise(n(d), seed, -2); y = sum(g * bp(x, f / (1 + 1 / q), f * (1 + 1 / q)) for f, g in zip(vowel, (1, .7, .35))); return nrm(y * curve([(0, 0), (atk, 1), (max(atk, d - rel), .8), (d, 0)], n(d)))
def rough(x, hz=45, depth=.8, seed=0): return x * (1 + depth * np.clip(lp(noise(len(x), seed), hz, 2) * np.sqrt(SR / 2 / hz) * .8, -1, 1.2))
def crack(seed, dur=.12, f=(700, 3800), k=9, t60=.045):
    """Dry bone / stone crack: a burst of very short modes."""
    r = D.rng(seed); y = np.zeros(n(dur))
    for _ in range(k): i = n(abs(r.normal(0, .012))); m = modal([r.uniform(*f)], [t60 * r.uniform(.4, 1.4)], [r.uniform(.3, 1)], len(y) - i, int(r.integers(1e9))); y[i:] += m
    return nrm(fade(y, .0003, .03))
def scatter(srcs, times, gains, rate=None):
    """Place sources at times (seconds)."""
    return mix(*[(vari(s, r) if r else s, g, t) for s, t, g, r in zip(srcs, times, gains, rate or [0] * len(times))])
def wide(x, ms=11, seed=0):
    """mono -> stereo by complementary allpass-ish decorrelation (mono compatible)."""
    a = conv(x, nrm(noise(n(ms / 1000), seed) * np.exp(-np.arange(n(ms / 1000)) / n(ms / 4000))))[:len(x)]; a *= np.std(x) / (np.std(a) + 1e-9) * .5; return np.stack([x + a, x - a], 1)
def wet(x, level, ir, h=120):
    s = ir['rt'][0]; i = make_ir(**ir, stereo=x.ndim == 2) if 'stereo' not in ir else make_ir(**ir); w = conv(hp(x, h), i) * db(level); return pad(x, len(w)) + w
def loop(x, L, xf=.6):
    """Seamless loop: equal-power crossfade of the overhang into the head."""
    m, k = n(L), n(xf); assert len(x) >= m + k, (len(x) / SR, L, xf); y = x[:m].copy(); a = np.sin(np.linspace(0, np.pi / 2, k)); a = a if x.ndim == 1 else a[:, None]; y[:k] = y[:k] * a + x[m:m + k] * a[::-1]; return y
def level(x, target=-16.0, peak=-1.5, is_loop=False, maxred=5.0, tail=-50):
    """DC off, silence trimmed, faded ends, loudness target reached with at most `maxred` dB of peak limiting."""
    if not is_loop:
        x = hp(x, 30); m = np.abs(x) if x.ndim == 1 else np.abs(x).max(1); e = np.sqrt(sg.lfilter([.004], [1, -.996], m ** 2)); k = np.where(e > e.max() * db(tail))[0]; j = np.where(m > m.max() * db(-52))[0]
        x = fade(x[max(0, j[0] - n(.001)):min(len(x), k[-1] + n(.03))], .0012, min(.15, len(x) / SR * .15))
    g = target - D.st_max(x); p = 20 * np.log10(np.abs(x).max() + 1e-9); g = min(g, peak - p + maxred); y = x * db(g)
    if p + g > peak: y = D.limit(np.r_[y, y, y] if is_loop and y.ndim == 1 else y, peak); y = y[len(x):2 * len(x)] if is_loop and x.ndim == 1 else y
    return y - (y.mean(0) if is_loop else 0)
