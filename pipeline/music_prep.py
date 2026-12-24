"""Dry run of the score: checks notation, lists harmonic clashes and collects + pre-renders every choir ensemble in parallel.
usage: python pipeline/music_prep.py [-n] piece..   (-n: check only)"""
import sys, os, time, json
if __name__ == '__main__':
    import numpy as np, soundfile as sf, music_lib as M, music_choir as C, music_band as B, music_score as P
    todo = {}; dummy = M.CACHE+'/dummy.wav'; sf.write(dummy, np.zeros((9*M.SR, 2), 'f4'), M.SR); nop = lambda *a, **k: None
    def rec(part, m, vowel='a', dyn=.6, dur=9., n=7, onset='', key=0, spread=.8, late=.035, sus=True): todo[(part, m, vowel, dyn, dur, n, onset, key, spread, late, sus)] = 1; return dummy
    for mod in (B, P): mod.sus = mod.hits = nop
    C.ensemble_ = C.ensemble; C.ensemble = rec; C.render_seg = lambda *a: 0; M.tone = nop; C.fluid = lambda: [(60., np.zeros((99, 2), 'f4'), 10, 90)]; real = C.choir
    def fast(out, part, notes, dyn, *a, **k): k['layers'] = (0, 1.); return real(out, part, notes, dyn, *a, **k)
    C.choir = fast; B.Band.cym = nop
    class NoMix(M.Mix):
        def stem(s, name, **kw): s.stems.setdefault(name, np.zeros((4, 2), 'f4')); s.set.setdefault(name, {}); return s.stems[name]
    B.Mix = NoMix; names = [a for a in sys.argv[1:] if a[0] != '-']
    for n in names:
        b, o = getattr(P, n)(); k0 = len(todo); print('==', n, '%.2f s' % b.T.end, 'ensembles so far', len(todo))
        c = M_ = B.clash(b.v); c = [q for q in c if q[1] > .45]; sec = {}
        for q in c: sec.setdefault((q[2], q[3], q[4], q[5], q[6]), []).append((q[0], q[1]))
        for k, v in list(sec.items())[:40]: print('   ', k, v[:3])
        for st, v in b.v.items(): print('   ', st, 'notes', len(v), 'range %d-%d' % (min(q.m for q in v), max(q.m for q in v)), 'ends %.1f' % max(q.e for q in v))
    todo = [t for t in todo]; print('unique ensembles', len(todo), 'singer-seconds %.0f' % sum(t[4]*t[5] for t in todo)); json.dump(todo, open(M.WIP_ if hasattr(M, 'WIP_') else M.CACHE+'/todo.json', 'w'))
    if '-n' not in sys.argv:
        from concurrent.futures import ProcessPoolExecutor
        import music_choir_job as J; t0 = time.time()
        with ProcessPoolExecutor(2) as ex:
            for i, p in enumerate(ex.map(J.job, todo)):
                if i % 20 == 0: print(i, '%.0fs' % (time.time()-t0), flush=True)
        print('choir ready %.0fs' % (time.time()-t0))
