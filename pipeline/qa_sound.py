"""Judge a recording of tests/qa_sound.tscn.  python pipeline/qa_sound.py <dir/snd_name> [--png out.png] [--from s --to s] [--events] [--sync]
Buses are captured before their fader (the log holds the fader), Master after the limiter and before the master fader."""
import sys, os, json, argparse, numpy as np, soundfile as sf
from scipy import signal
SR = 48000; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BUSES = ['Music', 'Ambience', 'SFX', 'Voice']
import re
_g = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'game')
PRE = float((re.search(r'PRE_GAIN := ([-0-9.]+)', open(_g+'/core/sfx.gd', encoding='utf8').read()) or [0, 0])[1])      # make-up in front of the limiter
def kw(x):  # K weighting at 48 kHz (BS.1770)
    y = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], x, axis=0); return signal.lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], y, axis=0)
def curve(x, w=.4, h=.1):
    y = np.concatenate([[0], np.cumsum((kw(x)**2).sum(1))]); n = int(w*SR); k = np.arange(0, max(1, len(x)-n), int(h*SR)); return (k+n/2)/SR, -.691+10*np.log10((y[np.minimum(k+n, len(x))]-y[k])/n+1e-10)
def gated(x):
    if len(x) < SR//2: return -99.
    t, m = curve(x); p = 10**((m+.691)/10); a = m > -70
    if not a.any(): return -99.
    r = -.691+10*np.log10(p[a].mean())-10; b = a & (m > r); return -.691+10*np.log10(p[b].mean()) if b.any() else -99.
def tp(x): return 20*np.log10(max(np.abs(signal.resample_poly(x[a:a+SR*20], 4, 1, axis=0)).max() for a in range(0, len(x), SR*20))+1e-9)
class Rec:
    def __init__(s, base):
        s.base = base; s.ev = [json.loads(l) for l in open(base+'.jsonl', encoding='utf8') if l.strip().startswith('{')]; s.b = {}
        for f in os.listdir(os.path.dirname(base) or '.'):
            if f.startswith(os.path.basename(base)+'_') and f.endswith('.f32'): s.b[f[len(os.path.basename(base))+1:-4]] = np.fromfile(os.path.join(os.path.dirname(base), f), np.float32).reshape(-1, 2).astype(np.float64)
        n = min(len(x) for x in s.b.values()); s.n = n
        for k in s.b: s.b[k] = s.b[k][:n]
        for k in list(s.b):   # faders
            g = np.ones(n); v = [(e['n'], e['db']) for e in s.ev if e['e'] == 'vol' and e['k'] == k]
            for i, (a, d) in enumerate(v): g[a:] = 10**(d/20)
            s.b[k] = s.b[k]*g[:, None]
        s.pre = sum(s.b[k] for k in s.b if k in BUSES); s.t = lambda e: (e['n']+800)/SR   # a sound that starts in frame N lies in the chunk that is collected one frame later
    def gr(s):  # limiter: loss against the plain sum of the buses, 10 ms windows
        w = 960; q = s.pre[:, 0]+s.pre[:, 1]; z = s.b['Master'][:, 0]+s.b['Master'][:, 1]; cs = np.cumsum(np.abs(q)); i = int(np.argmax(cs[48000:]-cs[:-48000]))+24000 if len(q) > 96000 else len(q)//2; i = min(max(i, 48000), max(48000, s.n-49000)); r = signal.fftconvolve(z[i-24000:i+26000], q[i-24000:i+24000][::-1], 'valid'); lag = int(np.argmax(r)); s.lag = lag   # the limiter looks ahead
        s_pre = np.roll(s.pre, lag, axis=0); m = s.n//w*w; g = [e['db'] for e in s.ev if e['e'] == 'vol' and e['k'] == 'Master']; k = 10**(((g[-1] if g else 0)+PRE)/20)
        a = np.sqrt((s_pre[:m]**2).sum(1).reshape(-1, w).mean(1))+1e-6; b = np.sqrt(((s.b['Master'][:m]/k)**2).sum(1).reshape(-1, w).mean(1))+1e-6; r = 20*np.log10(a/b); r[(a < .02) | (b < 1e-4)] = 0; return r
def speech(R, a, b):  # every spoken line against everything else while the words last
    V = json.load(open(_g+'/audio/voice/voice.json', encoding='utf8')); D = []
    for e in R.ev:
        if e['e'] != 'voice' or not e['k'] or e['k'] not in V or not a <= R.t(e)*SR <= b: continue
        q = V[e['k']]['speech']; i, j = e['n']+int(q[0]*SR), e['n']+int(q[-1]*SR); j = min(j, R.n); bed = R.b['Music'][i:j]+R.b['Ambience'][i:j]+R.b['SFX'][i:j]
        if j-i < SR*.5: continue
        lv = {k: gated(x) for k, x in (('v', R.b['Voice'][i:j]), ('bed', bed), ('mus', R.b['Music'][i:j]), ('amb', R.b['Ambience'][i:j]), ('sfx', R.b['SFX'][i:j]))}
        o = [w['k'] for w in R.ev if w['e'] == 'music' and w['n'] <= i]; D.append(lv['v']-lv['bed']); print(f"   {R.t(e):7.2f} {e['k']} words {(j-i)/SR:4.1f} s  voice {lv['v']:6.1f}  bed {lv['bed']:6.1f}  = {D[-1]:+5.1f} dB   (music {lv['mus']:.1f} {o[-1] if o else ''}, amb {lv['amb']:.1f}, sfx {lv['sfx']:.1f})")
BANDS = [100*2**(k/2) for k in range(14)]      # half-octave edges, 100 Hz - 9 kHz
def bandpow(x):
    x = x.mean(1); P = np.abs(np.fft.rfft(x*np.hanning(len(x))))**2; f = np.fft.rfftfreq(len(x), 1/SR); return np.array([P[(f >= a) & (f < b)].sum() for a, b in zip(BANDS, BANDS[1:])])+1e-9
def mask(R, a, b, pre):  # does the ear get it? energy of the effects against music, ambience and voice, band by band, in the first 0.3 s
    O = {}
    for e in R.ev:
        if e['e'] != 'sfx' or not e['k'].startswith(tuple(pre)) or not a <= e['n'] <= b-SR*.4 or e.get('d', 0) > 25: continue
        i = e['n']+800; j = i+int(.3*SR); q = 10*np.log10(bandpow(R.b['SFX'][i:j])/bandpow(R.b['Music'][i:j]+R.b['Ambience'][i:j]+R.b['Voice'][i:j])); bef = 10*np.log10(bandpow(R.b['SFX'][i:j])/bandpow(R.b['Master'][i-int(.3*SR):i])) if i > .3*SR else q
        O.setdefault(e['k'], []).append((q.max(), (q > 3).sum(), BANDS[int(q.argmax())], bef.max(), (bef > 6).sum()))
    for k, v in sorted(O.items()): v = np.array(v); print(f"   {k:16s} n={len(v):3d}  best band {np.median(v[:, 0]):+5.1f} dB over the bed near {np.median(v[:, 2]):5.0f} Hz (worst {v[:, 0].min():+5.1f}), {np.median(v[:, 1]):.0f} of 13 bands over +3; against the moment before {np.median(v[:, 3]):+5.1f}, {np.median(v[:, 4]):.0f} bands over +6")
def leads(R):  # warning -> first blow of the same move
    O = {}; cur = None
    for e in R.ev:
        if e['e'] == 'move': cur = [e['k'], None]
        elif e['e'] == 'sfx' and e['k'].startswith('tell_') and cur: cur[1] = e['n']
        elif e['e'] == 'anim' and e.get('k') == 'hit_on' and e.get('a') == 'boss' and cur: O.setdefault(cur[0], []).append((e['n']-cur[1])/SR if cur[1] else None); cur = None
    for k, v in sorted(O.items()): w = [x for x in v if x is not None]; print(f"   {k:10s} n={len(v)}  "+(f"warning {np.median(w):.2f} s before the blow (shortest {min(w):.2f})" if w else '')+(f"  without: {len(v)-len(w)}" if len(w) < len(v) else ''))
def main():
    P = argparse.ArgumentParser(); P.add_argument('base'); P.add_argument('--png'); P.add_argument('--mask'); P.add_argument('--leads', action='store_true'); P.add_argument('--speech', action='store_true'); P.add_argument('--a', type=float, default=0); P.add_argument('--b', type=float, default=1e9); P.add_argument('--events', action='store_true'); P.add_argument('--sync', action='store_true'); P.add_argument('--each', type=float, default=0); A = P.parse_args(); R = Rec(A.base)
    a, b = int(A.a*SR), int(min(A.b*SR, R.n)); M = R.b['Master'][a:b]; g = R.gr()[a//960:b//960]
    print(f"{os.path.basename(A.base)}  {A.a:.1f}-{b/SR:.1f} s   MIX {gated(M):.1f} LUFS  peak {tp(M):.1f} dBTP  sample peak {20*np.log10(np.abs(M).max()+1e-9):.1f}   limiter max {g.max() if len(g) else 0:.1f} dB, over 1 dB {100*(g > 1).mean():.1f} %, over 3 dB {100*(g > 3).mean():.2f} %")
    print('   '+'  '.join(f"{k} {gated(R.b[k][a:b]):.1f}" for k in BUSES if k in R.b))
    if A.each:
        for x in np.arange(A.a, b/SR-1, A.each):
            i, j = int(x*SR), int(min((x+A.each)*SR, R.n)); print(f"   {x:6.1f}  mix {gated(R.b['Master'][i:j]):6.1f} | "+'  '.join(f"{k} {gated(R.b[k][i:j]):6.1f}" for k in BUSES if k in R.b))
    if A.events:
        for e in R.ev:
            if a/SR <= R.t(e) <= b/SR and e['e'] != 'vol': print(f"   {R.t(e):7.2f} {e['e']:6s} "+' '.join(f'{k}={v}' for k, v in e.items() if k not in ('e', 'n', 'fr') and v is not None))
    if A.speech: speech(R, a, b)
    if A.mask: mask(R, a, b, A.mask.split(','))
    if A.leads: leads(R)
    if A.sync: sync(R, a/SR, b/SR)
    if A.png: plot(R, A.png, a, b)
_C = {}
def clip_(f):
    if f not in _C:
        for d in ('sfx', 'voice', 'music', 'amb'):
            p = f'{ROOT}/game/audio/{d}/{f}'
            if os.path.exists(p): x, sr = sf.read(p, always_2d=True); x = x.mean(1); _C[f] = x if sr == SR else signal.resample_poly(x, SR, sr); break
        else: _C[f] = None
    return _C[f]
def sync(R, a, b):  # where does each one-shot really start in the recorded bus?
    S = R.b['SFX'].mean(1); out = {}
    for e in R.ev:
        if e['e'] != 'sfx' or not a <= R.t(e) <= b: continue
        c = clip_(e['f'])
        if c is None: continue
        c = np.interp(np.arange(0, len(c), e['pitch']), np.arange(len(c)), c)[:int(.35*SR)]; i = int(R.t(e)*SR); w = 4800
        if i-w < 0 or i+w+len(c) > len(S): continue
        y = S[i-w:i+w+len(c)]; r = signal.fftconvolve(y, c[::-1], 'valid'); n = np.sqrt(np.convolve(y**2, np.ones(len(c)), 'valid')*(c**2).sum())+1e-9; q = r/n; j = int(np.argmax(np.abs(q))); out.setdefault(e['k'], []).append(((j-w)/SR*1000, abs(q[j]), e['d']))
    for k, v in sorted(out.items()): good = [x for x in v if x[1] > .35]; print(f"   {k:16s} n={len(v):3d} found {len(good):3d}  offset ms {np.median([x[0] for x in good]) if good else float('nan'):6.1f}  worst {max([abs(x[0]) for x in good], default=float('nan')):6.1f}")
def plot(R, png, a, b):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(3, 1, figsize=(20, 13), gridspec_kw=dict(height_ratios=[3, 2.2, 1])); M = R.b['Master'][a:b].mean(1); f, t, Z = signal.stft(M, SR, nperseg=2048, noverlap=1024); P = np.abs(Z)**2; m = lambda h: 2595*np.log10(1+h/700); e = 700*(10**(np.linspace(m(40), m(16000), 142)/2595)-1); W = np.array([np.interp(f, e[i:i+3], [0, 1, 0]) for i in range(140)]); D = 10*np.log10(W@P/np.maximum(W.sum(1, keepdims=True), 1e-9)+1e-12); v = np.percentile(D, 99.8); ax[0].imshow(D, origin='lower', aspect='auto', cmap='magma', vmin=v-75, vmax=v, extent=[a/SR, b/SR, 0, 140]); k = [int(np.argmin(abs(e[1:-1]-h))) for h in (100, 250, 500, 1000, 2000, 4000, 8000)]; ax[0].set_yticks(k); ax[0].set_yticklabels(['100', '250', '500', '1k', '2k', '4k', '8k'])
    for k, c in zip(['Master']+BUSES, ['k', 'tab:blue', 'tab:green', 'tab:red', 'tab:purple']):
        if k in R.b: t, l = curve(R.b[k][a:b]); ax[1].plot(t+a/SR, l, color=c, lw=1.8 if k == 'Master' else 1, label=k)
    ax[1].set_ylim(-60, -4); ax[1].set_xlim(a/SR, b/SR); ax[1].grid(alpha=.3); ax[1].legend(loc='lower right', ncol=5); g = R.gr()[a//960:b//960]; ax[2].plot(np.arange(len(g))*.02+a/SR, -g, lw=.8); ax[2].set_xlim(a/SR, b/SR); ax[2].set_ylim(-9, 1); ax[2].grid(alpha=.3); y = 0
    for q in R.ev:
        if q['e'] == 'sfx' and a/SR <= R.t(q) <= b/SR: ax[2].text(R.t(q), -8.5+(y % 9)*.95, q['k'], fontsize=6); y += 1
        if q['e'] in ('voice', 'music') and q['k'] and a/SR <= R.t(q) <= b/SR: ax[1].text(R.t(q), -7, q['k'], fontsize=9, color='tab:purple' if q['e'] == 'voice' else 'tab:blue')
    plt.tight_layout(); plt.savefig(png, dpi=62); plt.close(fig)
if __name__ == '__main__': main()
