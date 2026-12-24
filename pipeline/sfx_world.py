"""World, interface, magic of the small enemies, ambience one-shots."""
from sfx_kit import *
import sfx_dsp as D, sfx_combat as C
from sfx_boss import dec, nave, spectral
K = {}
def key(name, *a, **k):
    def w(f):
        r = C.key(name, *a, **k)(f); K[name] = C.K.pop(name); return r
    return w
def st(x, seed=0, ms=11): return wide(x, ms, seed)
def ember(d, rate, seed, env=((0, 0), (.1, 1), (1, 0))): return grains(n(d), rate * curve([(a * d, b) for a, b in env], n(d)), seed, f=(700, 5200)) * .3
def fblade(f, d, s, t60=1.0, br=.6, beat=2): return blade(f, d, s, t60, br, beat)

# ---------------------------------------------------------------- interface (2D, quiet, tactile: iron, leather, ash - no beeps)
@key('menu_move', -31, 0, .04, flat=True)
def _(): return [mix((crack(600 + i, .05, (1500, 4200), 5, .012), -4, 0), (thump(240, 150, .05, .012, drive=2), -3, 0), (hp(hit('leather', [3.0, 3.81, 6.42][i], .12), 700), -8, 0), (fblade(1760, .22, 603 + i, .16, .4), -19, 0)) for i in range(3)]
@key('menu_confirm', -26, 0, .01, flat=True)
def _(): return [st(mix((thump(130, 62, .22, .05, drive=3), 0, 0), (hit('sword_hits', 3.43, .2, st=-3, dk=.04), -12, 0), (fblade(587.3, 1.3, 610, 1.0, .5, 1.5), -7, 0), (fblade(880, 1.1, 611, .8, .4, 2), -14, .012), (ember(.6, 60, 612), -20, .03)), 613)]
@key('menu_back', -29, 0, .02, flat=True)
def _(): return [mix((thump(150, 74, .14, .035, drive=3), 0, 0), (hp(hit('leather', 5.42, .25, dk=.08), 400), -6, 0), (fblade(440, .6, 620, .4, .4, 1.5), -12, 0))]
@key('ui_deny', -28, 0, .02, flat=True, note='no stamina / empty flask: dull, short')
def _(): return [mix((thump(105, 70, .13, .04, drive=5), 0, 0), (thump(98, 66, .12, .035, drive=5), -2, .085), (hit('rl_wood_thump', .52, .1, st=3), -10, 0))]
@key('item_get', -23, 0, .01, flat=True, note='item card opens')
def _(): return [wet(st(mix((take('cloth_heavy', 3.89, .3, st=2, b=.2), -15, 0), (thump(110, 58, .3, .08), -7, .04), (fblade(587.3, 2.2, 630, 1.8, .5, 1.2), -3, .05), (fblade(880, 2.0, 631, 1.6, .45, 1.6), -6, .16), (fblade(1174.7, 1.8, 632, 1.4, .4, 2), -10, .28), (tone([146.8, 220, 293.7], 2.2, .5, 1.5, 633), -19, 0)), 634), -10, D.HALL)]
@key('banner', -20, 0, .0, flat=True, note='area / oathflame lit / great victory banner: one deep bell with choir-like bloom')
def _(): return [wet(st(mix((bell(73.4, 6.0, 640), 0, .02), (thump(74, 36, .9, .25), -4, .02), (tone([73.4, 110, 146.8, 220, 293.7], 4.6, 1.2, 2.8, 641), -9, 0), (breath(4.6, 643, (560, 960, 2500), atk=1.3, rel=2.6), -13, 0)), 642), -8, D.HALL)]
@key('level_up', -21, 0, .0, flat=True, note='ash turns to strength')
def _(): return [wet(st(mix((suck(.5, 900, 650), -12, 0), (thump(90, 46, .5, .13), -2, .48), (fblade(293.7, 3.0, 651, 2.6, .55, 1.0), -4, .48), (fblade(440, 2.8, 652, 2.2, .5, 1.3), -7, .6), (fblade(587.3, 2.6, 653, 2.0, .5, 1.6), -9, .74), (tone([146.8, 220, 293.7, 440, 587.3], 3.2, .8, 2.0, 654), -14, .2), (ember(2.0, 80, 655), -13, .45), (dec(take('flare', .28, .8, st=-2, b=.5), .2), -12, .47)), 656), -9, D.HALL)]
@key('title_start', -17, 0, .0, flat=True, note='PRESS ANY BUTTON: sword set down in a cathedral')
def _(): return [wet(st(mix((hit('sword_big_hits', 41.46, .8, st=-7, dk=.2), -5, 0), (thump(86, 37, 1.3, .32, click=.5, drive=7), 0, 0), (bell(73.4, 6.5, 660), -3, .01), (dec(take('expl_reverb', .3, 2.4, st=-6, b=1.6), .6), -8, 0), (ember(3.0, 60, 661), -16, .2), (tone([73.4, 110, 146.8], 5.0, .5, 3.6, 662), -11, .05)), 663), -7, D.HALL)]
@key('death_sting', -16, 0, .0, flat=True, note='YOU DIED: 6 s; low bell, breath leaving, minor second in the dark')
def _(): return [wet(st(mix((thump(74, 36, 2.0, .5, drive=8), 0, .02), (bell(55, 7.0, 670), -1, .02), (bell(58.27, 7.0, 671), -9, .35), (tone([55, 82.4, 110, 116.5, 164.8], 6.2, 1.4, 4.0, 672), -7, 0), (breath(6.0, 675, atk=1.4, rel=3.8), -11, .1), (dec(take('expl_reverb', .3, 3.0, st=-9, b=2), .9), -6, 0), (take('chain_rattle', 14.1, 1.4, st=-5, b=.9), -24, .5)), 673), -7, D.HALL)]
def bell(f, d, seed, t60=None):
    """Church bell: hum, prime, tierce, quint, nominal ... each doubled for the slow beat."""
    P = [(.5, 1, 1.0), (1, .85, .75), (1.19, .65, .6), (1.5, .3, .45), (2, .7, .42), (2.52, .28, .28), (3.01, .3, .24), (4.1, .22, .16), (5.4, .14, .1), (6.8, .09, .07)]; T = t60 or d * .8; F, Q, A = [], [], []
    for r, a, k in P:
        if f * r < 32: continue
        F += [f * r, f * r * 1.0035]; Q += [T * k, T * k * .9]; A += [a, a * .7]
    x = modal(F, Q, A, n(d), seed); c = hp(noise(n(.03), seed), 1500) * np.exp(-np.arange(n(.03)) / n(.005)); return nrm(fade(mix((nrm(x), 0, 0), (nrm(c), -22, 0)), .001, d * .35))

# ---------------------------------------------------------------- player resources
@key('flask_drink', -24, 18, .03, note='cork, two swallows, warmth')
def _():
    r = []
    for i in range(2):
        g = lambda f, s: nrm(D.sweep_bp(noise(n(.11), s, -3), np.geomspace(f, f * 2.4, n(.11)), .5) * curve([(0, 0), (.03, 1), (.11, 0)], n(.11)))
        r.append(mix((lp(take('cork', .04, .2, st=-2, b=.12), 3500), -10, 0), (take('leather', 3.0, .3, b=.2), -12, .02), (g(260, 700 + i), -2, .3), (g(300, 703 + i), -3, .33), (g(240, 706 + i), -2, .66), (g(290, 709 + i), -4, .69), (take('steps_water', 12.0, .4, st=5, a=.05, b=.2), -20, .28),
                     (lp(take('wheeze', 5.36, .7, st=-2, a=.05, b=.4), 2600), -11, 1.0), (tone([146.8, 220, 293.7], 1.7, .5, 1.0, 712), -18, .75), (ember(1.2, 45, 713 + i), -15, .8)))
    return r
@key('ash_gain', -27, 0, .04, flat=True, note='ash drawn in: soft granular inhale, faint glint')
def _(): return [st(mix((nrm(ember(.9, 260, 720 + i, ((0, .1), (.6, 1), (1, 0)))), -5, 0), (suck(.75, 1300, 723 + i), -9, 0), (fblade([1174.7, 1318.5, 1046.5][i], 1.0, 726 + i, .8, .4, 3), -13, .68), (thump(120, 70, .15, .04), -11, .7)), 729) for i in range(3)]
@key('ash_retrieve', -22, 0, .0, flat=True, note='own ashes recovered')
def _(): return [wet(st(mix((nrm(ember(1.3, 320, 730, ((0, .1), (.7, 1), (1, 0)))), -5, 0), (suck(1.1, 900, 731), -7, 0), (thump(84, 42, .5, .13), -2, 1.08), (fblade(587.3, 2.0, 732, 1.6, .5), -5, 1.08), (fblade(880, 1.8, 733, 1.4, .4), -10, 1.16)), 734), -11, D.HALL)]

# ---------------------------------------------------------------- oathflame, fog, doors
@key('oath_ignite', -18, 50, .0, note='first lighting of an Oathflame')
def _():
    f = take('flamethrower', 17.7, 2.6, st=-2, b=1.8)
    return [nave(mix((suck(.7, 600, 740), -9, 0), (take('match', .64, .5, st=-4), -14, .45), (dec(take('flare', .26, .9, st=-5, b=.5), .3), -1, .68), (f * expcurve([(0, .3), (.15, 1), (2.6, .02)], len(f)), -2, .7), (thump(84, 38, .8, .19, drive=6), 0, .69), (bell(146.8, 4.0, 741), -9, .7), (tone([146.8, 220, 293.7], 3.4, .8, 2.2, 742), -17, .6), (ember(3.0, 90, 743), -12, .8)), -11)]
@key('oath_rest', -23, 30, .0, note='kneeling at the flame')
def _(): return [mix((take('cloth_heavy', 27.8, .8, st=-1, b=.5), -8, 0), (C.clank(3, -4), -9, .3), (hit('bodyfall_dirt', 8.07, .3, st=-3), -7, .42), (C.jingle(1), -15, .5), (dec(take('flare', .28, .7, st=-6, b=.5), .25), -8, .75), (tone([146.8, 220, 293.7], 3.2, .9, 1.9, 750), -14, .6), (lp(nrm(ember(3.0, 30, 752)), 1800), -12, .7), (take('fire_rumble', 10.8, 3.0, a=.6, b=2.0), -10, .7), (ember(2.6, 70, 751), -11, .8))]
@key('oath_loop', -33, 16, .0, loops=True, note='loop at each lit Oathflame')
def _():
    L, X = 6.0, .8; d = L + X; t = np.arange(n(L)) / SR; h = sum(a * np.sin(2 * np.pi * f * t + p) for f, a, p in ((146.5, 1, 0), (147, .8, 1), (220, .5, 2), (293.5, .25, .5))) * (.7 + .3 * np.sin(2 * np.pi * t / L * 2))      # whole periods in L
    return [mix((loop(mix((take('fire_rumble', 10.8, d, a=.0005, b=.0005, gate=False), -3, 0), (take('fire_crackle', 2.0, d, a=.0005, b=.0005, gate=False), -4, 0), (grains(n(d), 9, 760, f=(900, 4200)) * .4, -8, 0)), L, X), 0, 0), (nrm(h), -15, 0))]
@key('fog_loop', -36, 14, .0, loops=True, note='loop at the fog gate: slow breathing mist')
def _():
    L, X = 7.0, 1.0; d = L + X; m = .55 + .45 * np.sin(2 * np.pi * np.arange(n(d)) / SR / L); t = np.arange(n(L)) / SR
    return [mix((loop(mix((breath(d, 771, atk=.0005, rel=.0005) * m, -4, 0), (nrm(D.sweep_bp(noise(n(d), 770, -3), 420 + 260 * m, 1.0) * m), -3, 0)), L, X), 0, 0), (nrm(sum(np.sin(2 * np.pi * f * t + f) for f in (73, 110, 110 + 1 / L, 164))), -17, 0))]
@key('fog_traverse', -20, 40, .0, note='~3 s, passing through')
def _(): return [wet(mix((breath(3.4, 783, (480, 900, 2600), atk=1.2, rel=1.5), 0, 0), (lp(take('ghostwind', 6.0, 2.6, st=-4, a=.8, b=1.3), 1400), -12, .1), (whoosh(2.6, 520, 1.8, 780, .5, -4), -3, .1), (nrm(D.sweep_bp(noise(n(2.8), 781, 0), np.geomspace(3800, 1400, n(2.8)), .6) * curve([(0, 0), (1.2, 1), (2.8, 0)], n(2.8))), -14, .1), (tone([73.4, 110, 155.6, 220], 3.2, 1.0, 1.8, 782), -11, 0), (thump(60, 30, 1.0, .26), -5, 1.3)), -10, D.NAVE)]
@key('gate_open', -19, 55, .0, note='iron shortcut gate, ~5 s')
def _(): return [nave(mix((hit('rl_metal_clank', 1.0, .4, st=-4), -8, 0), (take('castle_gate', 2.77, 4.2, st=-2, a=.05, b=1.2), 0, .25), (take('rl_big_squeak', 1.0, 2.4, st=-6, a=.2, b=.8), -13, .6), (take('chain_rattle', 14.1, 1.9, st=-4, b=.9), -12, .3), (hit('ram_gate', 2.23, .8, st=-4, dk=.2), -4, 4.4), (thump(70, 32, .7, .18), -4, 4.4)), -14)]
@key('gate_close', -17, 60, .0)
def _(): return [nave(mix((take('drawbridge', 2.23, 1.6, st=-3, a=.05, b=.5), -5, 0), (hit('ram_gate', 14.31, .9, st=-6, dk=.24), 0, 1.35), (hit('metal_stonefloor', .03, .8, st=-6, dk=.2), -5, 1.35), (thump(86, 38, .8, .19, click=.6, drive=6), 0, 1.35), (take('chain_rattle', 25.05, .8, st=-3, b=.5), -13, 1.5)), -13)]
@key('door_heavy', -20, 50, .02, note='cathedral / crypt door, 4 s')
def _(): return [nave(mix((hit('rl_wood_thump', 2.69, .3, st=-6), -6, 0), (take('creak_giant', t, 3.2, st=-3, a=.1, b=1.0), -1, .15), (take('drag_obj', u, 3.4, st=-6, a=.3, b=1.2), -6, .2), (hit('ram_gate', 10.96, .8, st=-5, dk=.2), -3, 3.5), (thump(72, 31, .7, .18), -3, 3.5)), -13) for t, u in ((11.9, 6.0), (23.9, 20.0))]
@key('lever', -21, 35, .02, note='pull, ratchet, lock')
def _(): return [mix((take('rl_metal_scrape', 4.01, .6, st=-4, a=.03, b=.3), -5, 0), *[(C.clank(k, 2), -9 + k, .12 + .11 * k) for k in range(4)], (hit('metal_foley', 12.82, .4, st=-5, dk=.1), 0, .66), (thump(120, 48, .25, .06, click=.5), 0, .66), (take('chain_rattle', 18.36, .6, st=-2, b=.4), -13, .7))]
@key('break_wood', -20, 35, .05, note='crates, coffin lids')
def _(): return [mix((hit('rl_wood_thump', [9.19, 12.08, 3.4][i], .3, st=-1), 0, 0), (crack(790 + i, .3, (260, 2400), 18, .06), -3, 0), (take('wood_clatter', [1.0, 3.5, 6.0][i], .9, b=.5), -6, .04), (thump(130, 55, .2, .05), -2, 0)) for i in range(3)]

# ---------------------------------------------------------------- hollow bones, vigilant, cantor
def bones(i, N, span, seed, fall=False, dens=1.0):
    r = D.rng(seed); W = [22.3, 23.8, 26.4, 28.9, 42.81, 49.29, 58.54, 9.05, 14.2]; ev = []
    for k in range(N):
        t = span * (k / N) ** (1.5 if fall else .8) + r.uniform(0, .03); s = r.uniform(-1, 6); g = -4 - r.uniform(0, 8) - (6 * k / N if fall else 6 * (1 - k / N))
        ev.append((hit('woodsticks', W[int(r.integers(len(W)))], .14, st=s, dk=.04) if k % 2 else crack(int(r.integers(1e6)), .1, (500 + 100 * s, 2800 + 200 * s), 6, .035), g, t))
    return mix(*ev)
@key('skeleton_rattle', -31, 20, .08)
def _(): return [bones(i, 7, .38, 800 + i) for i in range(4)]
@key('skeleton_rise', -22, 34, .04, note='bones find each other (assemble / rise from the ground, 1.6 s)')
def _(): return [mix((bones(i, 22, 1.25, 810 + i), 0, .1), (take('dirt_move', 4.2, 1.4, st=-2, a=.1, b=.7), -8, 0), (hp(take('rockdebris', 19.07, 1.3, b=.7), 600), -13, .05), (lp(take('ghostwind', 6 + i, 1.5, a=1.0, b=.1), 1800), -13, .1), (hit('sword_wood', 6.71, .2, st=0, dk=.05), -3, 1.42), (thump(120, 62, .18, .045), -4, 1.42), (hp(take('chain_rattle', 2.66, .5), 2500), -20, 1.45)) for i in range(2)]
@key('skeleton_die', -20, 34, .05, note='strings cut: collapse, skull rolls')
def _(): return [mix((crack(820 + i, .2, (260, 2200), 14, .06), -1, 0), (bones(i, 20, .85, 823 + i, True), 0, .05), (hit('bodyfall_dirt', [3.91, 8.07, 10.29][i], .3, st=1, dk=.07), -7, .12), (take('metal_foley', [5.15, 10.42, 15.31][i], .5, st=1, b=.3), -12, .2), (lp(take('wheeze', [3.77, 10.65, 13.82][i], .7, st=-4, b=.5), 2600), -13, .02), (ember(1.0, 60, 826 + i), -20, .2)) for i in range(3)]
@key('armour_fall', -18, 42, .02, note='Cursed Vigilant falls: knees, then the whole plate')
def _(): return [nave(mix((visor_breath(), -9, 0), (hit('bodyfall_stone', 2.4, .5, st=-5, dk=.12), -3, .35), (C.clank(0, -5), -5, .36), (thump(80, 38, .6, .15, click=.4, drive=6), 0, 1.0), (hit('bodyfall_stone', 17.8, 1.0, st=-4, dk=.22), 0, 1.0), (hit('metal_stonefloor', 3.93, .8, st=-5, dk=.2), -4, 1.0), (C.clank(4, -4), -6, 1.12), (take('chain_rattle', 25.05, .9, st=-2, b=.5), -12, 1.1), (hit('sword_big_hits', 23.4, .9, st=-4, dk=.3), -9, 1.35), (C.jingle(2), -14, 1.4)), -14)]
def visor_breath():
    import voice_fx as V; return V.visor(V.airy(vari(V.dry('vd1'), -6), .3), (330, 880, 1900), 4.5)
@key('halberd_impact', -16, 50, .04, note='halberd head into stone')
def _(): return [mix((hit('sword_big_hits', [5.05, 18.57, 46.55][i], .7, st=-4, dk=.18), -1, 0), (hit('stonefall', [2.65, 4.54, 6.67][i], .5, st=-3, dk=.12), 0, 0), (thump(115, 36, .4, .1, click=.8), 2, 0), (hit('shovels', [25.19, 47.93, 57.61][i], .3, st=-5), -4, 0), (hp(take('rockdebris', [5.92, 24.77, 18.41][i], .6, b=.4), 600), -13, .05), (blade(523, .9, 840 + i, .7, .6, 3), -15, 0)) for i in range(3)]
@key('necro_cast', -22, 40, .04, note='ash gathers at the staff, ~0.9 s then release')
def _(): return [nave(mix((suck(.8, 700, 850 + i), -4, 0), (take('ghostwind', 5 + 2 * i, 1.4, st=3, a=.7, b=.5), -7, 0), (nrm(ember(.9, 200, 853 + i, ((0, .1), (.85, 1), (1, 0)))), -13, 0), (whoosh(.5, 700, 1.6, 856 + i, .2, -3), -3, .8), (thump(105, 52, .3, .07), -3, .8), (tone([155.6, 233, 311, 440], 1.4, .8, .5, 857), -13, 0)), -12) for i in range(2)]
@key('necro_loop', -30, 24, .0, loops=True, note='loop on the homing ash bolt')
def _():
    L, X = 2.4, .5; d = L + X; t = np.arange(n(d)) / SR; m = .65 + .35 * np.sin(2 * np.pi * 5 / L * t * 2); u = t[:n(L)]
    return [mix((loop(mix((nrm(D.sweep_bp(noise(n(d), 860, -2), 700 + 260 * m, .9) * m), 0, 0), (grains(n(d), 70, 861, f=(900, 5000)) * .3, -9, 0)), L, X), 0, 0), (nrm(np.sin(2 * np.pi * 155 * u) + .7 * np.sin(2 * np.pi * (155 + 5 / L) * u) + .3 * np.sin(2 * np.pi * 465 * u)), -15, 0))]
@key('necro_impact', -19, 40, .05)
def _(): return [nave(mix((thump(120, 44, .35, .08, click=.4), 0, 0), (dec(take('flare', .27, .7, st=-1 + i, b=.4), .12), -2, 0), (whoosh(.6, 900, 1.7, 870 + i, .08, -2), -5, 0), (nrm(ember(.9, 340, 873 + i, ((0, 1), (.3, .5), (1, 0)))), -9, 0), (take('ghostwind', 7 + i, .7, st=5, b=.5), -12, 0)), -14) for i in range(3)]
@key('necro_vanish', -24, 34, .04, note='blink: ash out / ash in')
def _(): return [mix((whoosh(.55, 620, 1.8, 880 + i, [.7, .25][i], -3), 0, 0), (nrm(ember(.8, 320, 882 + i, ((0, .2), (.4, 1), (1, 0)))), -7, 0), (take('cloth_heavy', [15.35, 27.8][i], .5, st=2, b=.3), -9, 0), (take('ghostwind', 6 + i, .8, st=4, a=.1, b=.5), -10, 0)) for i in range(2)]

# ---------------------------------------------------------------- ambience one-shots (distance is baked in: play far away or 2D-ish)
def far(x, cut=2600, l=-3, ir=None): return wet(lp(x, cut), l, ir or D.HALL)
@key('bell_far', -33, 220, .02, note='the cathedral bell, far off; every 40-90 s')
def _(): return [far(bell(f, 7.5, 900 + i, 6.0), 1700, -2) for i, f in enumerate((73.4, 73.4 * .944))]
@key('crow', -35, 90, .06)
def _(): return [far(take('raven', t, d, st=-1.5, b=.15), 4200, -6, D.YARD) for t, d in ((7.5, .9), (15.09, .7), (37.31, 1.2), (3.8, .84))]
@key('wood_creak', -36, 40, .06, note='dead trees, gallows, chapel beams')
def _(): return [wet(take(k, t, d, st=-3, a=.05, b=d * .4), -14, D.YARD) for k, t, d in (('creak_ship', 21.84, 2.0), ('creak_ship', 48.59, 1.5), ('creak_door', 29.72, 1.8), ('treegroan', 3.0, 2.4))]
@key('chain_sway', -33, 34, .05, note='chained statues in the wind')
def _(): return [wet(take('chain_rattle', t, d, st=-3, a=.05, b=d * .5), -13, D.YARD) for t, d in ((5.0, .7), (18.33, .9), (24.98, 1.1))]
@key('wind_gust', -32, 80, .05, note='4-5 s gust with a moan inside')
def _():
    r = []
    for i in range(3):
        d = [4.6, 5.2, 4.2][i]; g = curve([(0, 0), (d * .42, 1), (d * .6, .7), (d, 0)], n(d)); r.append(mix((nrm(D.sweep_bp(noise(n(d), 910 + i, -4), 240 + 620 * g, 1.3) * g), 0, 0), (pad(take('wind_gusty', [4.6, 13.9, 4.2][i], 3.6, st=-2, a=1.2, b=1.8), n(d)), -7, .2), (pad(take('wind_ghost', [5.94, 11.0, 6.4][i], 2.6, st=-5, a=1.0, b=1.4), n(d)), -14, d * .2)))
    return r
@key('pebbles', -36, 26, .07, note='grit falling somewhere in the ruins')
def _(): return [wet(hp(take('rockdebris', t, d, b=d * .5), 300), -13, D.YARD) for t, d in ((2.12, 1.4), (19.07, 1.4), (.76, .9))]
