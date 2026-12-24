"""Look at the music: mel spectrogram + short-term loudness + octave balance + stereo; numeric seam and level checks.
usage: python pipeline/music_check.py out.png file [file..]"""
import sys, os, json
import numpy as np, soundfile as sf
from scipy import signal
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from music_lib import kw, SR
BANDS = [(20, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]
def mel(x, sr=SR, n=4096, hop=1024, nm=160, lo=30, hi=16000):
    f, t, Z = signal.stft(x, sr, nperseg=n, noverlap=n-hop, padded=False); P = np.abs(Z)**2; m = lambda h: 2595*np.log10(1+h/700); e = 700*(10**(np.linspace(m(lo), m(hi), nm+2)/2595)-1)
    W = np.array([np.interp(f, e[i:i+3], [0, 1, 0]) for i in range(nm)]); W[W.sum(1) == 0] = 0; W /= np.maximum(W.sum(1, keepdims=True), 1e-9); return t, e[1:-1], 10*np.log10(W@P+1e-12)
def short(x, w=3., h=.25):
    y = (kw(x)**2).sum(1); c = np.concatenate([[0], np.cumsum(y)]); n = int(w*SR); k = np.arange(0, len(x), int(h*SR)); a, b = np.maximum(k-n//2, 0), np.minimum(k+n//2, len(x)); return k/SR, -.691+10*np.log10((c[b]-c[a])/np.maximum(b-a, 1)+1e-12)
def bands(x):
    f, P = signal.welch(x.mean(1), SR, nperseg=8192); t = P.sum(); return [10*np.log10(P[(f >= a) & (f < b)].sum()/t+1e-9) for a, b in BANDS]
def report(p, x, loop=None):
    import pyloudnorm; m = pyloudnorm.Meter(SR); L = m.integrated_loudness(x); t, s = short(x); q = s[s > L-20]; lra = np.percentile(q, 95)-np.percentile(q, 10); tp = 20*np.log10(max(np.abs(signal.resample_poly(x[a:a+SR*20], 4, 1, axis=0)).max() for a in range(0, len(x), SR*20)))
    c = np.corrcoef(x.T)[0, 1]; b = bands(x); f, P = signal.welch(x.mean(1), SR, nperseg=8192); cen = (f*P).sum()/P.sum()
    print(f"{os.path.basename(p)}: {len(x)/SR:.2f}s LUFS {L:.1f} LRA {lra:.1f} TP {tp:.2f} corr {c:.2f} crest {20*np.log10(np.abs(x).max()/np.sqrt((x**2).mean())):.1f} centroid {cen:.0f}Hz | "+' '.join(f'{a}:{v:.0f}' for (a, _), v in zip(BANDS, b)))
    if loop:
        a, e = int(round(loop[0]*SR)), int(round(loop[1]*SR)); k = 4096; w0 = x[max(0, a-k):a+k]; w1 = x[e-k:e]; j = np.abs(x[a]-x[e-1]).max(); d = np.median(np.abs(np.diff(x[e-k:e], axis=0))).max(); r = 10*np.log10(np.mean((x[a-k:a]-x[e-k:e])**2)/np.mean(x[e-k:e]**2)+1e-9) if a >= k else float('nan')
        print(f'    loop {loop[0]:.3f}-{loop[1]:.3f}: seam jump {j:.4f} vs typical step {d:.4f}; pre-seam mismatch {r:.0f} dB; file end {len(x)-e} samples after loop end')
    return L
def plot(png, items):
    fig, ax = plt.subplots(len(items)*2, 1, figsize=(17, 5.2*len(items)), gridspec_kw=dict(height_ratios=[3.2, 1]*len(items)), squeeze=False)
    for i, (p, x) in enumerate(items):
        t, f, M = mel(x.mean(1)); a = ax[2*i, 0]; hop = max(1, len(t)//2400); v = np.percentile(M, 99.7); a.imshow(M[:, ::hop], origin='lower', aspect='auto', cmap='magma', vmin=v-75, vmax=v, extent=[0, t[-1], 0, len(f)])
        k = [np.argmin(abs(f-h)) for h in (60, 120, 250, 500, 1000, 2000, 4000, 8000)]; a.set_yticks(k); a.set_yticklabels(['60', '120', '250', '500', '1k', '2k', '4k', '8k']); a.set_title(os.path.basename(p), loc='left', fontsize=10); a.set_xlim(0, len(x)/SR)
        b = ax[2*i+1, 0]; tt, s = short(x); b.plot(tt, s, lw=1.4); tt, s = short(x, .4, .1); b.plot(tt, s, lw=.6, alpha=.6); b.set_ylim(-50, -6); b.grid(alpha=.3); b.set_xlim(0, len(x)/SR); b.set_ylabel('LUFS')
    plt.tight_layout(); plt.savefig(png, dpi=70); plt.close(fig)
def read(p):
    x, sr = sf.read(p, always_2d=True); assert sr == SR; return x if x.shape[1] == 2 else np.repeat(x, 2, 1)
if __name__ == '__main__':
    it = [(p, read(p)) for p in sys.argv[2:]]; j = {}
    q = os.path.join(os.path.dirname(it[0][0]), 'music.json')
    if os.path.exists(q): j = json.load(open(q))
    for p, x in it:
        d = j.get(os.path.splitext(os.path.basename(p))[0], {}); report(p, x, (d['loop_start'], d['loop_end']) if d.get('loop') else None)
    if sys.argv[1] != '-': plot(sys.argv[1], it)
