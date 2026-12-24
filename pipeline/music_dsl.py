"""Score notation for OATH OF ASH: tempo maps with rubato, note strings, dynamics curves, SATB part writing."""
import re, itertools, functools
import numpy as np
from music_lib import midi, N, rng

class Tempo:
    """beats -> seconds. pts = [(beat, tempo multiplier)]; if total is given the whole map is scaled to end exactly there"""
    def __init__(s, bpm, beats, pts=((0, 1.),), total=None, sway=0., per=12, seed=1):
        b = np.arange(0, beats+64+1e-9, 1/16); m = np.interp(b, [p[0] for p in pts], [p[1] for p in pts])
        if sway: m = m*(1+sway*np.sin(np.pi*((b % per)/per))-sway*.6)          # phrase breathing: lean in, settle at the phrase end
        d = np.concatenate([[0], np.cumsum(60/bpm/(.5*(m[1:]+m[:-1]))/16)]); k = 1.
        if total: k = total/np.interp(beats, b, d)
        s.b, s.s, s.beats, s.end = b, d*k, beats, float(np.interp(beats, b, d)*k)
    def __call__(s, b): return np.interp(b, s.b, s.s)
    def inv(s, t): return np.interp(t, s.s, s.b)

def parse(txt, start=0.):
    """'D4:2 A4:1 | >Bb4:2' -> [(beat, dur, [midi..], flags)]. Prefix > accent, ^ strong accent, = detached (no legato in); suffix ' short. _ rest, + chord"""
    r, b = [], start
    for tk in txt.replace('|', ' ').split():
        m = re.match(r"^([>^=~]*)([A-G_][A-Ga-g#b0-9+\-]*)('?):([\d./]+)$", tk); assert m, tk
        d = float(eval(m[4])); 
        if m[2] != '_': r.append((b, d, [midi(q) for q in m[2].split('+')], m[1]+m[3]))
        b += d
    return r
def length(txt): return sum(float(eval(t.split(':')[1])) for t in txt.replace('|', ' ').split())

def line(T, txt, start=0., tr=0, gate=1., leg=True):
    """legato melody -> list of engine notes"""
    o = []; ev = parse(txt, start)
    for i, (b, d, ms, f) in enumerate(ev):
        sh = .45 if "'" in f else gate; a = 4.5 if '^' in f else 2.5 if '>' in f else 0
        for m in ms: o.append(N(float(T(b)), float(T(b+d*sh)), m+tr, a, leg and '=' not in f, .16 if '~' in f else None))
    return o
def stabs(T, txt, start=0., tr=0, vel=.7, acc=.18, dur=None, gate=.55):
    """short notes -> (t, midi, vel, dur)"""
    o = []
    for b, d, ms, f in parse(txt, start):
        v = vel(b) if callable(vel) else vel; v += acc*(('>' in f)+1.6*('^' in f))
        for m in ms: o.append((float(T(b)), m+tr, v, dur or float(T(b+d*gate)-T(b))))
    return o
def curve(T, pts):
    """[(beat, level)] -> dyn(t) with smooth (raised-cosine) interpolation"""
    x = np.array([float(T(p[0])) for p in pts]); y = np.array([p[1] for p in pts], float)
    def f(t):
        t = np.asarray(t, float); i = np.clip(np.searchsorted(x, t)-1, 0, len(x)-2 if len(x) > 1 else 0)
        if len(x) < 2: return np.full(t.shape, y[0])
        q = np.clip((t-x[i])/np.maximum(x[i+1]-x[i], 1e-6), 0, 1); q = q*q*(3-2*q); return y[i]+(y[i+1]-y[i])*q
    return f

Q = {'': (0,4,7), 'm': (0,3,7), '7': (0,4,7,10), 'm7': (0,3,7,10), 'M7': (0,4,7,11), 'mM7': (0,3,7,11), 'o': (0,3,6), 'o7': (0,3,6,9), 'h7': (0,3,6,10), 'sus4': (0,5,7), 'sus2': (0,2,7), '5': (0,7),
     'm9': (0,3,7,2), 'add9': (0,4,7,2), 'm6': (0,3,7,9), '7sus4': (0,5,7,10), 'M7#11': (0,4,11,6), '+': (0,4,8), '7b9': (0,4,7,10,1), 'm11': (0,3,10,5)}
PC = {'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def chord(name):
    m = re.match(r'^([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$', name); assert m, name
    p = lambda s: (PC[s[0]]+s.count('#')-s[1:].count('b')) % 12; r = p(m[1]); return r, [(r+i) % 12 for i in Q[m[2]]], p(m[3]) if m[3] else r

RANGES = dict(S=(60, 79), A=(55, 72), T=(47, 67), B=(38, 60))
def satb(names, ranges=RANGES, parts='SATB', top=None, seed=0, keep=1.0):
    """voice-leading by dynamic programming. top: optional list of soprano pitches (or None) per chord. Returns {part: [midi per chord]}"""
    np_ = len(parts); cand = []
    for i, nm in enumerate(names):
        r, tones, bass = chord(nm); need = set(tones[:1]+tones[1:2]) if len(tones) > 1 else set(tones); third = tones[1] if len(tones) > 2 else None; o = []
        lists = []
        for k, p in enumerate(parts):
            lo, hi = ranges[p]
            if p == 'B': c = [m for m in range(lo, hi+1) if m % 12 == bass]
            elif k == 0 and top and top[i] is not None: c = [top[i]]
            else: c = [m for m in range(lo, hi+1) if m % 12 in tones]
            lists.append(c)
        for v in itertools.product(*lists):
            if any(v[a] < v[a+1] for a in range(np_-1)): continue                              # no crossing
            if any(v[a]-v[a+1] > 12 for a in range(np_-2)): continue
            pcs = [m % 12 for m in v]
            if not need <= set(pcs): continue
            c = 0.
            if third is not None and pcs.count(third) > 1: c += 4
            if len(set(tones)-set(pcs)) and len(tones) <= np_: c += 2.5
            c += sum(1.5 for a in range(np_-1) if v[a] == v[a+1]); c += .02*sum(abs(m-sum(ranges[p])/2) for m, p in zip(v, parts))
            if v[-2]-v[-1] < 5 and v[-1] < 48: c += 4                                           # keep the bottom open: no mud
            o.append((c, v))
        assert o, ('no voicing', nm, top and top[i]); cand.append(sorted(o)[:160])
    best = [[(c, None) for c, _ in cand[0]]]
    for i in range(1, len(cand)):
        row = []
        for c, v in cand[i]:
            q = []
            for j, (c0, u) in enumerate(cand[i-1]):
                mv = [b-a for a, b in zip(u, v)]; s = sum(abs(m)*keep+(2 if abs(m) > 4 else 0)+(3 if abs(m) > 7 else 0) for m in mv[:-1])+.25*abs(mv[-1])
                for a in range(np_):
                    for b in range(a+1, np_):
                        d0, d1 = (u[a]-u[b]) % 12, (v[a]-v[b]) % 12
                        if d0 == d1 and d1 in (0, 7) and mv[a] and mv[b] and mv[a]*mv[b] > 0: s += 7
                q.append(best[-1][j][0]+s)
            j = int(np.argmin(q)); row.append((q[j]+c, j))
        best.append(row)
    j = int(np.argmin([x[0] for x in best[-1]])); path = []
    for i in range(len(cand)-1, -1, -1): path.append(cand[i][j][1]); j = best[i][j][1]
    path.reverse(); return {p: [v[k] for v in path] for k, p in enumerate(parts)}

def prog(txt, start=0.):
    """'Dm:6 Gm/D:3' -> names, [(beat, dur)]"""
    n, s, b = [], [], start
    for tk in txt.replace('|', ' ').split(): a, d = tk.split(':'); d = float(eval(d)); n.append(a); s.append((b, d)); b += d
    return n, s
def tied(T, pitches, spans, tr=0, retie=True, breathe=0., acc=0.):
    """one part of a progression -> legato notes, common tones tied together"""
    o = []
    for m, (b, d) in zip(pitches, spans):
        a, e = float(T(b)), float(T(b+d))
        if retie and o and o[-1].m == m+tr and abs(o[-1].e-a) < .02: o[-1].e = e
        else: o.append(N(a, e, m+tr, acc))
    if breathe:
        for n in o: n.e -= breathe*min(1, (n.e-n.t)*.1); n.leg = False
    return o
def clash(voices, T=None):
    """report simultaneous minor seconds / minor ninths and low close intervals between engine note lists {name:[N]}"""
    r = []; A = [(n.t, n.e, n.m, k) for k, v in voices.items() for n in v]
    for i, (a, b, m, k) in enumerate(A):
        for c, d, q, l in A[i+1:]:
            ov = min(b, d)-max(a, c)
            if ov < .25: continue
            iv = abs(m-q)
            if iv % 12 in (1, 11) and iv < 25: r.append((round(max(a, c), 1), round(ov, 1), k, l, m, q, 'semitone'))
            elif 0 < iv < 5 and min(m, q) < 43: r.append((round(max(a, c), 1), round(ov, 1), k, l, m, q, 'mud'))
    return sorted(r)
