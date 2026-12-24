"""The orchestra of OATH OF ASH: seating plan, playing styles and percussion batteries on top of the sampler."""
import re, os
import numpy as np
import music_lib as M, music_choir as C
from music_lib import Mix, N, sus, hits, db, midi, SR, rng, index, load
from music_dsl import *
# pan, width, depth, early refl. dB, late send dB, gain, high-pass
SEAT = dict(
 vn1=(-.48, .9, .45, -8, -9, 5, 170), vn2=(-.22, .9, .55, -8, -9, 5, 170), va=(.16, .9, .5, -8, -9.5, 5, 110), vc=(.34, .85, .45, -8, -11, 5, 55), cb=(.22, .6, .55, -9, -15, 5, 30),
 ost=(.18, .95, .30, -8, -13.5, 3, 50), svn=(-.16, .7, .25, -8, -8, 0, 180), svc=(.12, .6, .20, -8, -8.5, 0, 55), hn=(-.34, .8, .75, -6, -8, 6, 70), tb=(.30, .8, .75, -6, -10, 4, 50), tp=(.12, .7, .8, -6, -9, 3, 150),
 tu=(.18, .5, .75, -7, -14, 4, 30), chl=(0, 1.25, .85, -6, -6.5, 0, 90), chw=(0, 1.3, .85, -6, -6, 0, 150), tim=(-.10, .9, .7, -6, -11, 5, 35), tai=(0, 1.1, .5, -6, -13, 3, 28), prc=(.1, 1.2, .8, -7, -9, 4, 60),
 bel=(-.25, 1.1, 1., -7, -5, 9, 60), org=(0, 1.2, .9, -8, -9, 3, 25), hrp=(-.3, .9, .35, -8, -8, 9, 60), pno=(.2, .9, .4, -8, -7, 8, 40), ww=(.0, .7, .55, -8, -8, 4, 120), air=(0, 1.4, .9, -8, -5, 4, 120))

class Band:
    def __init__(s, T, rt=6.5, dark=1., pre=.032, low=1., seed=1): s.T = T; s.x = Mix(T.end, rt, dark, pre, low); s.seed = seed; s.n = 0; s.v = {}
    def st(s, name, seat=None, **kw):
        p = SEAT[seat or name.split('.')[0]]; d = dict(pan=p[0], width=p[1], depth=p[2], er=p[3], send=p[4], gain=p[5], hp=p[6]); d.update(kw); d['gain'] = p[5]+kw.get('gain', 0)
        if name in s.x.stems: return s.x.stem(name, **kw)
        return s.x.stem(name, **d)
    def k(s): s.n += 1; return s.seed*1000+s.n
    def cv(s, d): return d if callable(d) else curve(s.T, d if isinstance(d, list) else [(0, d)])
    def ln(s, notes, start=0, tr=0, **k): return line(s.T, notes, start, tr, **k) if isinstance(notes, str) else notes
    # ---- strings
    def _sec(s, stem, inst, nt, d, g, copies, **k):
        s.v.setdefault(stem, []).extend(nt); sus(s.st(stem), inst, nt, s.cv(d), seed=s.k(), gain=g, copies=copies, **{**dict(det=7, spread=.5, late=.022, xf=.13, rel=.32, soft=0, shelf=(1700, 10), pre=.05), **k})
    def vn1(s, nt, d, g=0, start=0, tr=0, **k): s._sec('vn1', 'vns', s.ln(nt, start, tr), d, g, k.pop('copies', 3), **k)
    def vn2(s, nt, d, g=0, start=0, tr=0, **k): s._sec('vn2', 'vns', s.ln(nt, start, tr), d, g, k.pop('copies', 2), **k)
    def va(s, nt, d, g=0, start=0, tr=0, **k): s._sec('va', 'vas', s.ln(nt, start, tr), d, g, k.pop('copies', 2), **k)
    def vc(s, nt, d, g=0, start=0, tr=0, **k): s._sec('vc', 'vcs', s.ln(nt, start, tr), d, g, k.pop('copies', 2), **k)
    def cb(s, nt, d, g=0, start=0, tr=0, **k):
        nt = s.ln(nt, start, tr); s._sec('cb', 'cb', nt, d, g-1, 1, **{**dict(shelf=(500, 9), layers=[0, 1, 3, 4], det=3, spread=.2), **k}); sus(s.st('cb'), 'cb_v', nt, s.cv(d), seed=s.k(), gain=g-3, copies=1, xf=.15, rel=.3, late=.02, delay=.012, shelf=(500, 9), **{a: b for a, b in k.items() if a in ('soft', 'rel')})
    def trem(s, who, nt, d, g=0, start=0, tr=0, **k):
        st = dict(vns='vn1', vas='va', vcs='vc', cb='cb')[who]; s._sec(st, who+'_t', s.ln(nt, start, tr), d, g, k.pop('copies', 2), **{**dict(xf=.12, vib=None), **k})
    def solo_vc(s, nt, d, g=0, start=0, tr=0, **k):
        nt = s.ln(nt, start, tr); s.v.setdefault('svc', []).extend(nt); sus(s.st('svc'), 'vc', nt, s.cv(d), seed=s.k(), gain=g, **{**dict(vib=(5.35, 17, .38), rng_db=20, drift=5, shelf=(1500, 10), xf=.085, rel=.3, swell=1.8), **k})
    def solo_vn(s, nt, d, g=0, start=0, tr=0, **k):
        nt = s.ln(nt, start, tr); s.v.setdefault('svn', []).extend(nt); sus(s.st('svn'), 'vln', nt, s.cv(d), seed=s.k(), gain=g, **{**dict(rng_db=20, drift=4, shelf=(2300, 9), xf=.085, rel=.3, swell=1.8, span=1.2), **k})
    # ---- wind
    def horns(s, nt, d, g=0, start=0, tr=0, n=3, **k):
        nt = s.ln(nt, start, tr); s.v.setdefault('hn', []).extend(nt); sus(s.st('hn'), 'horn', nt, s.cv(d), seed=s.k(), gain=g, copies=n, **{**dict(det=8, spread=.5, late=.018, pre=.035, layers=[1, 2, 3], shelf=(1100, 14), rng_db=24, xf=.07, rel=.22, swell=1.5, span=3.6), **k})
    def bones(s, nt, d, g=0, start=0, tr=0, n=2, **k):
        nt = s.ln(nt, start, tr); s.v.setdefault('tb', []).extend(nt); sus(s.st('tb'), 'tbn', nt, s.cv(d), seed=s.k(), gain=g, copies=n, **{**dict(det=7, spread=.45, late=.016, pre=.03, shelf=(1200, 14), rng_db=24, xf=.07, rel=.2, swell=1.5, span=3.6), **k})
    def trumpets(s, nt, d, g=0, start=0, tr=0, n=2, **k):
        nt = s.ln(nt, start, tr); s.v.setdefault('tp', []).extend(nt); sus(s.st('tp'), 'tpt', nt, s.cv(d), seed=s.k(), gain=g, copies=n, **{**dict(det=7, spread=.4, late=.016, shelf=(1800, 13), rng_db=24, xf=.06, rel=.2, swell=1.5, span=3.6), **k})
    def tuba(s, nt, d, g=0, start=0, tr=0, **k):
        nt = s.ln(nt, start, tr); s.v.setdefault('tu', []).extend(nt); sus(s.st('tu'), 'tuba', nt, s.cv(d), seed=s.k(), gain=g, copies=1, **{**dict(shelf=(600, 12), rng_db=24, xf=.08, rel=.2, span=3.6), **k})
    def brass_hit(s, ev, g=0, who='hn tb tp'):
        """ev from stabs(): staccato brass on the pitches that fit each instrument"""
        for w, inst, lo, hi in (('hn', 'horn_s', 41, 62), ('tb', 'tbn_s', 36, 62), ('tp', 'tpt_s', 58, 80), ('tu', 'tuba_s', 26, 45)):
            if w in who.split():
                e = [q for q in ev if lo <= q[1] <= hi]
                if e: hits(s.st(w), inst, e, seed=s.k(), gain=g, copies=2 if w != 'tu' else 1, det=7, spread=.4, late=.014, shelf=(1200, 12), delay=.004, rel=.12)
    # ---- short strings
    def spic(s, ev, g=0, who='vcs', stem='ost', copies=2, **k): hits(s.st(stem), who+'_s', ev, seed=s.k(), gain=g, copies=copies, **{**dict(det=6, spread=.55, late=.012, tight=.006, delay=.003, shelf=(1500, 9), span=2.8), **k})
    def pizz(s, ev, g=0, who='vcs', stem='ost', copies=2, **k): hits(s.st(stem), who+'_p', ev, seed=s.k(), gain=g, copies=copies, **{**dict(det=6, spread=.5, late=.018, tight=.008, delay=.003, shelf=(1500, 9)), **k})
    # ---- choir: notes per part
    def choir(s, part, nt, d, g=0, vowel='u>a', start=0, tr=0, layers=(1., 1.), **k):
        nt = s.ln(nt, start, tr); st = 'chl' if part in 'TB' else 'chw'; s.v.setdefault('ch'+part, []).extend(nt); C.choir(s.st(st), part, nt, s.cv(d), vowel, seed=s.k(), gain=g, layers=layers, late=.03, **k)
    def chorale(s, names, d, g=0, start=0, vowel='u>a', parts='SATB', ranges=RANGES, top=None, onset=None, retie=True, gains=None, layers=(1., 1.), acc=0., cast={}, **k):
        nm, sp = prog(names, start); v = satb(nm, ranges, parts, top)
        for p in parts: s.choir(cast.get(p, p), tied(s.T, v[p], sp, retie=retie, acc=acc), d, g+(gains or {}).get(p, 0), vowel, onset=onset, layers=layers, **k)
        return v, sp
    def choir_hits(s, l, d, g=0, vowel='a', syl=('d', 'r', 's', 'v'), ranges=RANGES, tops=None, parts='SATB', acc=3., gains=None, **k):
        """wordless Latin-ish stabs. l: [(beat, dur, chord)]"""
        v = satb([q[2] for q in l], ranges, parts, tops); T = s.T
        for p in parts: s.choir(p, [N(float(T(b)), float(T(b+u)), m, acc, False) for (b, u, _), m in zip(l, v[p])], d, g+(gains or {}).get(p, 0), vowel, onset=syl, att=.03, rel=.22, **k)
        return v
    def pads(s, names, d, g=0, start=0, top=None, ranges=None, retie=True, bass=True, gains=None, trem=False, **k):
        """string chorale: vn1 vn2 va vc (+cb octave below)"""
        rg = ranges or dict(S=(66, 81), A=(60, 74), T=(52, 67), B=(41, 57)); nm, sp = prog(names, start); v = satb(nm, rg, 'SATB', top); gn = gains or {}
        for p, f in zip('SATB', (s.vn1, s.vn2, s.va, s.vc)):
            if gn.get(p, 0) is None: continue
            f(tied(s.T, v[p], sp, retie=retie), d, g+gn.get(p, 0), **k)
        if bass: s.cb(tied(s.T, [m-12 if m-12 >= 26 else m for m in v['B']], sp, retie=retie), d, g+gn.get('C', -2), **{a: b for a, b in k.items() if a in ('soft', 'rel')})
        return v, sp
    # ---- keys, bells
    def harp(s, ev, g=0, **k): hits(s.st('hrp'), 'harp', ev, seed=s.k(), gain=g, **{**dict(rng_db=24, layers=[3, 4], span=2.6, tight=.010, shelf=(1600, 12)), **k})
    def piano(s, ev, g=0, **k): hits(s.st('pno'), 'pno', ev, seed=s.k(), gain=g, **{**dict(rng_db=24, span=4.2, tight=.008, shelf=(1300, 16), rel=1.2), **k})
    def bell(s, beat, m, v=.6, g=0, big=True, stem='bel'):
        """cathedral bell: tubular strike pitched down for the hum, plus an octave-true layer above, both far away"""
        t = float(s.T(beat)) if not isinstance(beat, tuple) else beat[0]; m = midi(m); st = s.st(stem)
        hits(st, 'bell2', [(t, m, v)], seed=s.k(), gain=g, layers=[2, 4], span=1.5, tight=.004, shelf=(1500, 12), ring=16)
        if big: hits(st, 'bell', [(t+.006, m-12, v*.9)], seed=s.k(), gain=g-1.5, layers=[4, 5], span=1., tight=.004, shelf=(900, 14), ring=20)
    # ---- percussion
    def timp(s, ev, g=0, **k): hits(s.st('tim'), 'timp', ev, seed=s.k(), gain=g, **{**dict(rng_db=28, layers=[2, 3, 5], span=3.2, tight=.004, delay=.002, shelf=(700, 12), level=-19), **k})
    def timp_roll(s, b0, b1, m, d, g=0): 
        r = [q for q in index()['timp_r']]; sus(s.st('tim'), 'timp_r', [N(float(s.T(b0)), float(s.T(b1)), midi(m), 0, False)], s.cv(d), seed=s.k(), gain=g, layers=[3], rng_db=30, soft=.12, rel=.5, shelf=(700, 14), drift=0, swell=0, span=9, copies=1, scoop=0)
    def taiko(s, ev, g=0, big=True):
        """ev: (t, kind 'O' great drum | 'D' deep hit | 'c' rim/stick | 't' tom, vel)"""
        st = s.st('tai')
        sel = dict(O=[('bd1', None, -5, 0), ('giant', r'Mallet', -2, -1), ('bd2', r'hit|_f|_m|ff', -7, -5)], D=[('giant', r'Mallet|Hand', -1, 0), ('tenor', None, -5, -5)], t=[('tom', None, -3, 0), ('tenor', None, -1, -4)], c=[('giant', r'Stick|rim', 2, -4)], f=[('frame', None, -3, 0)])
        for kd, l in sel.items():
            e = [(t, None, v) for t, a, v in ev if a == kd]
            if e:
                for j, (inst, fl, tr, gg) in enumerate(l): hits(st, inst, e, seed=s.k(), gain=g+gg, trans=tr, filt=fl, rng_db=26, tight=.004, delay=.001*j, shelf=(900, 14), ring=3.2, copies=1, level=-18)
    def drums(s, bar0, pats, vel, g=0, step=.5, big=True):
        """pats: one string per bar, one char per eighth. O great drum, D deep, t tom, c stick, f frame; lower case o/d = ghost"""
        ev = []; r = rng(s.k()); 
        for i, p in enumerate(pats):
            for j, ch in enumerate(p):
                if ch in '. ': continue
                b = bar0+i*len(p)*step+j*step; v = vel(b) if callable(vel) else vel; gh = ch in 'odg'; k = {'o': 'O', 'd': 'D', 'g': 'D'}.get(ch, ch); ev.append((float(s.T(b)), k, v*(.62 if gh else 1.)*(1 if j == 0 else .93)))
        s.taiko(ev, g)
    def cym(s, t, kind='swell', v=.6, g=0, ln=None):
        """suspended cymbal: kind hit | swell (peak aligned to t)"""
        z = [q for q in index()['cym1']+index()['cym2'] if ('cresc' in q['path'] if kind == 'swell' else re.search(r'_hit_[a-z]+\d', q['path']))]
        if not z: return
        r = rng(s.k()); z.sort(key=lambda q: q['lev'] if kind == 'hit' else float(re.search(r'cresc_([\d.]+)s', q['path'])[1])); q = z[int(np.clip(round(v*(len(z)-1)+r.normal(0, .4)), 0, len(z)-1))] if kind == 'hit' else z[int(r.integers(len(z)))] if ln is None else min(z, key=lambda q: abs(float(re.search(r'cresc_([\d.]+)s', q['path'])[1])-ln)); x = load(q['path']); e, h = M.env(x, .03); pk = int(np.argmax(np.convolve(e, np.ones(9)/9, 'same')))*h; st = s.st('prc'); a = int(t*SR)-(pk if kind == 'swell' else q['on']); kp = M.kw(x[max(0, pk-8000):pk+12000]); y = x*M.db(-24-M.rmsdb(kp)+(v-1)*22+g); i0 = max(0, -a); n = min(len(y)-i0, len(st)-max(a, 0)); st[max(a, 0):max(a, 0)+n] += y[i0:i0+n]
    def gong(s, t, v=.6, g=0, tr=-4, filt=None): hits(s.st('prc'), 'gong', [(t, None, v)], seed=s.k(), gain=g, trans=tr, shelf=(700, 14), filt=filt or r'gong')
    def report(s):
        c = clash({k: v for k, v in s.v.items()}); c = [q for q in c if q[1] > .5]
        print('  clashes >0.5s:', len(c), c[:14])
