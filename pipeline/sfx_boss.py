"""Valzein: mass, fire, wings, spectral steel. Everything carries the nave's reverb a little, because the arena is a roofless cathedral."""
from sfx_kit import *
import sfx_dsp as D, sfx_combat as C
K = {}
def key(name, *a, **k):
    def w(f):
        r = C.key(name, *a, **k)(f); K[name] = C.K.pop(name); return r
    return w
def nave(x, l=-13): return wet(x, l, D.NAVE)
def dec(x, tau, hold=.03): return x * np.exp(-np.maximum(0, np.arange(len(x)) / SR - hold) / tau)
def spectral(f, dur, seed, atk=.05, rel=.3):
    """Ghost steel: glassy partials beating against each other, breath of air around them."""
    y = tone([f, f * 1.498, f * 2.76, f * 4.07, f * 5.4], dur, atk, rel, seed, [1, .5, .55, .3, .2], vib=.004); a = D.sweep_bp(noise(n(dur), seed, 0), np.full(n(dur), f * 3.2), .7) * curve([(0, 0), (atk, 1), (dur - rel, .7), (dur, 0)], n(dur))
    return nrm(mix((y, 0, 0), (nrm(a), -9, 0)))

@key('boss_step', -21, 70, .05, note='3.4 m of armour in 3 cm of water')
def _():
    return [nave(mix((thump(78, 36, .5, .12, click=.3), 1, 0), (hit('steps_heavy', [.54, 1.12, 1.72, 2.25][i], .3, st=-9), 0, 0), (hit('ram_gate', [2.23, 10.96, 14.31, 3.99][i], .5, st=-4, dk=.12), -4, 0), (take('steps_water', [8.39, 15.58, 19.0, 24.7][i], .5, st=-4, b=.3), -9, .02), (hit('metal_foley', [2.91, 8.07, 12.82, 15.31][i], .35, st=-9), -12, .01), (take('chain_rattle', [18.36, 24.0, 25.05, 11.41][i], .5, st=-4, b=.3), -18, .08)), -16) for i in range(4)]
@key('boss_whoosh', -19, 80, .05, note='2.6 m blade: low pressure wave, then the torn air')
def _():
    T = [3.96, 7.86, 13.81, 17.69]
    return [mix((take('sword_whoosh_big', T[i] - .05, .48, st=-9, b=.3), 0, .03), (take('whip_whoosh', [3.23, 7.62, 9.75, 11.76][i] - .02, .5, st=-8, b=.3), -4, .05), (whoosh(.8, 340, 1.5, 400 + i, .45, -5), -2, 0), (whoosh(.9, 85, .9, 410 + i, .46, -6), 0, 0), (whoosh(.5, 1700, 1.2, 420 + i, .5, -2), -13, .14), (blade(392, 1.0, 430 + i, .8, .6, 2) * curve([(0, 0), (.3, 1), (1, 0)], n(1.0)), -20, .1)) for i in range(4)]
@key('fire_whoosh', -21, 70, .06)
def _():
    F = [6.5, 11.6, 17.7, 25.1]; r = []
    for i in range(4):
        f = take('flamethrower', F[i], 1.15, st=-1 + i * .6, a=.05, b=.7); r.append(mix((f * curve([(0, .1), (.2, 1), (.5, .5), (1.15, .05)], len(f)), 0, 0), (whoosh(.85, 520, 1.6, 440 + i, .35, -5), -4, 0), (take('fw_whoosh', .35, .8, st=-4, a=.05, b=.5), -10, .02), (grains(n(1.1), 120, 450 + i, f=(900, 5200)) * curve([(0, .2), (.3, 1), (1.1, .1)], n(1.1)) * .3, -14, .08)))
    return r
@key('boss_dash', -17, 80, .03, note='he becomes ash and is somewhere else')
def _(): return [nave(mix((suck(.12, 500, 460 + i), -10, 0), (take('flare', .27, .8, st=-5, b=.5), -2, .1), (whoosh(.6, 260, 1.4, 463 + i, .22, -5), 0, .08), (thump(80, 30, .4, .1), -2, .1), (hp(take('sizzle', 10.4 + 1.6 * i, 1.2, b=.9), 1500), -14, .15), (take('goosewings', [4.7, 8.5][i], .3, st=-9), -9, .1)), -14) for i in range(2)]
@key('wing_flap', -21, 80, .05)
def _():
    T = [.32, 1.22, 2.5, 3.5]
    return [mix((take('giantwings', T[i], .62, st=-3, a=.02, b=.35), 0, 0), (whoosh(.7, 150, 1.4, 470 + i, .35, -6), -3, 0), (take('cloth_heavy', [27.8, 19.1, 15.35, 3.89][i], .5, st=-6, b=.3), -10, .05), (take('goosewings', [.6, 1.6, 2.7, 4.7][i], .4, st=-8, b=.25), -9, .04)) for i in range(4)]
@key('wing_burst', -14, 110, .03, note='all four wings open: feather storm, pressure wave')
def _():
    r = []
    for i in range(2):
        fe = mix(*[(take('goosewings', .4 + 3.4 * D.rng(480 + i * 9 + k).random(), .2, st=-5 + k % 5, b=.12), -10 - k * .8, .1 + .055 * k) for k in range(9)])
        r.append(nave(mix((suck(.14, 420, 480 + i), -10, 0), (take('giantwings', [.32, 1.22][i], .8, st=-5, a=.01, b=.5), 0, .11), (dec(take('expl_dull', .01, 1.0, st=-3, b=.6), .3), -1, .12), (thump(80, 36, .7, .17), 0, .12), (whoosh(1.2, 300, 1.8, 484 + i, .18, -4), -2, .1), (fe, -7, .1)), -12))
    return r
@key('boss_dive', -16, 130, .02, note='1.1 s of falling star: rising scream of air; boss_slam lands it')
def _():
    r = []
    for i in range(2):
        d = 1.35; x = D.sweep_bp(noise(n(d), 490 + i, -2), np.geomspace(330, 2100, n(d)), .8); y = D.sweep_bp(noise(n(d), 493 + i, -5), np.geomspace(90, 420, n(d)), 1.2); w = take('wind_ghost', 6.2 + i, d, st=2, a=.2, b=.05); g = curve([(0, .05), (.5, .3), (1.25, 1), (d, .0)], n(d))
        t = np.arange(n(d)) / SR; h = np.sin(2 * np.pi * np.cumsum(np.geomspace(740, 1480, n(d)) * (1 + .006 * np.sin(2 * np.pi * 7 * t))) / SR)
        r.append(nave(mix((nrm(x) * g, -2, 0), (nrm(y) * g, 0, 0), (pad(w, n(d)) * g, -8, 0), (hp(h, 200) * g ** 2, -24, 0), (take('flamethrower', 25.1, d - .1, a=.4, b=.1) * g[:len(take('flamethrower', 25.1, d - .1))], -6, 0)), -15))
    return r
@key('boss_slam', -13, 130, .03, note='greatsword or body meets the nave floor')
def _():
    r = []
    for i in range(3):
        r.append(nave(mix((dec(take('expl_dull', .01, 1.0, st=-4 - i, b=.5), .25), 0, 0), (thump(108, 37, .8, .19, click=.8, drive=8), 1, 0), (hp(hit('stonefall', [4.54, 2.65, .14][i], .5, st=1, dk=.09), 1300), -5, .001), (hp(noise(n(.02), 497 + i), 2500) * expcurve([(0, 1), (.02, .02)], n(.02)) * .4, -8, 0), (hit('stonefall', [.14, 6.67, 8.16][i], 1.0, st=-6, dk=.35), 0, .003), (hit('metal_stonefloor', [.03, 2.23, 3.93][i], .8, st=-7, dk=.2), -7, .001), (hit('sword_big_hits', [5.05, 31.93, 46.55][i], .7, st=-9, dk=.25), -9, 0), (take('rocksfall', [4.1, 11.9, 7.12][i], 1.4, st=-2, b=.8), -9, .12), (take('steps_water', 26.07, 1.0, st=-5, b=.6), -11, .05), (hp(take('rockdebris', [19.07, 2.12, 5.92][i], 1.3, b=.8), 500), -14, .3)), -12))
    return r
@key('boss_nova', -11, 160, .02, note='light collapses inward, then everything leaves him at once')
def _():
    x = mix((suck(.5, 700, 500), -5, 0), (spectral(293.7, .55, 501, .45, .04) * np.linspace(0, 1, n(.55)) ** 2, -14, 0), (dec(take('expl_reverb', .3, 3.0, st=-3, b=1.8), .8), 0, .5), (thump(118, 35, 1.4, .33, click=1, drive=8), 1, .5), (dec(take('flamethrower', 17.6, 2.4, st=-3, b=1.4), .7), -3, .5), (hit('boulders', 20.0, 1.5, st=-3, dk=.5), -9, .55), (hp(take('sizzle', 10.4, 2.6, b=1.8), 1400), -15, .7), (blade(146.8, 3.0, 502, 2.6, .7, 1.2), -13, .5))
    return [wet(x, -9, D.NAVE)]
@key('boss_burst', -10, 180, .0, note='phase change: the seal inside him breaks')
def _():
    x = mix((suck(.35, 500, 510), -7, 0), (dec(take('expl_napalm', .39, 2.4, st=-4, b=1.4), .8), 0, .35), (dec(take('expl_sharp', .04, 2.0, st=-5, b=1.2), .5), -2, .35), (thump(120, 34, 1.8, .42, click=1, drive=9), 1, .35), (hp(hit('stonefall', .14, .9, st=-1, dk=.2), 900), -5, .352), (dec(take('volcano', .5, 4.0, st=-2, b=2.4), 1.4), -5, .4), (take('girders', 30.03, 1.4, st=-9, b=.8), -13, .4), (hp(take('fire_rumble', 21.7, 4.5, a=.4, b=2.6), 60), -8, .6), (hp(take('sizzle', 10.4, 4.0, a=.5, b=2.4), 1400), -16, .9), (tone([73.4, 77.8, 110, 116.5, 146.8], 4.5, .3, 3.0, 511), -14, .4))
    return [wet(x, -8, D.HALL)]
@key('boss_hit', -15, 60, .04, note='he strikes YOU')
def _():
    return [nave(mix((thump(125, 42, .4, .085, click=1, drive=7), 1, 0), (hit('facepunch', .03, .3, st=-6 - i), -2, 0), (hit('sword_big_hits', [18.57, 27.46, 41.46][i], .5, st=-7, dk=.13), -4, 0), (hit('punches', [6.51, 16.43, 25.25][i], .3, st=-7), -1, .002), (hit('sword_plunge', [67.93, 90.09, 72.45][i], .3, st=-5, dk=.07), -7, .006), (C.clank(i, -3), -8, .01), (dec(take('flamethrower', [11.6, 17.7, 25.1][i], .6, b=.4), .15), -11, .01)), -17) for i in range(3)]
@key('boss_stagger', -14, 90, .02, note='stance broken: iron knees, a bell nobody rang')
def _():
    return [nave(mix((thump(105, 38, .8, .18, click=.8, drive=7), 1, 0), (hit('metal_stonefloor', [.03, 2.23][i], .8, st=-8, dk=.25), 0, 0), (hit('ram_gate', [2.23, 14.31][i], .8, st=-6, dk=.2), -2, 0), (hit('girders', [6.68, 30.03][i], 1.0, st=-7, dk=.4), -8, .06), (blade(220, 2.4, 520 + i, 2.0, .75, 1.6), -11, 0), (take('chain_rattle', [25.05, 14.1][i], .9, st=-4, b=.5), -14, .15), (hit('bodyfall_stone', [2.4, 17.8][i], .9, st=-6, dk=.2), -4, .42)), -12) for i in range(2)]
@key('sword_drag', -21, 80, .05, note='Requiem scraping along the nave floor')
def _():
    T = [5.7, 15.8, .6]; r = []
    for i in range(3):
        d = 1.15; g = curve([(0, 0), (.15, 1), (.8, .7), (d, 0)], n(d)); s = pad(take('metal_scrape', T[i], d, st=-7, a=.08, b=.4), n(d)); o = pad(take('drag_obj', [4, 14, 27][i], d, st=-4, a=.08, b=.4), n(d)); k = rough(D.sweep_bp(noise(n(d), 530 + i, -1), np.linspace(1500, 2300, n(d)), .7), 70, 1, i)
        r.append(mix((s * g, 0, 0), (o * g, -4, 0), (nrm(k) * g, -11, 0), (grains(n(d), 160, 533 + i, f=(3500, 9000)) * g * .3, -15, 0), (rough(sub(58, 44, d, .1, 1), 28, .8, i) * g, -9, 0)))
    return r
@key('sword_summon', -20, 80, .04, note='a remembered blade condenses out of light')
def _(): return [nave(mix((suck(.5, 1500, 540 + i), -10, 0), (spectral([587, 659, 523][i], 1.2, 541 + i, .45, .6), -4, 0), (take('sword_rings', [2.56, 11.52, 20.3][i], .8, st=5, rev=True, a=.4, b=.02), -9, 0), (blade([1175, 1319, 1047][i], 1.4, 545 + i, 1.1, .85, 7), -8, .5), (take('ghostwind', 5.0 + i * 2, 1.1, st=4, a=.4, b=.5), -10, 0)), -12) for i in range(3)]
@key('sword_launch', -18, 80, .05)
def _(): return [nave(mix((take('arrows_by', [.35, 1.5, 2.6][i], .6, st=-3, b=.35), -4, 0), (whoosh(.5, 1500, 1.3, 550 + i, .2, -1), 0, 0), (whoosh(.55, 300, 1.4, 553 + i, .2, -5), -3, 0), (spectral([880, 988, 784][i], .6, 556 + i, .01, .5), -13, 0), (thump(150, 60, .16, .035), -6, 0)), -15) for i in range(3)]
@key('sword_impact', -17, 80, .05, note='spectral blade stands quivering in the stone')
def _(): return [nave(mix((hit('sword_big_hits', [.72, 23.4, 46.55][i], .6, st=1, dk=.12), -1, 0), (thump(140, 45, .3, .07, click=.8), 1, 0), (hit('stonefall', [2.65, 4.54, 8.16][i], .5, st=1, dk=.1), -3, 0), (blade([784, 880, 698][i], 1.3, 560 + i, .9, .85, 11), -8, 0), (grains(n(.7), 260 * np.exp(-np.arange(n(.7)) / n(.18)), 563 + i, f=(2500, 9000)) * .3, -12, .01), (take('steps_water', [8.39, 15.58, 19.0][i], .45, b=.3), -13, .02)), -14) for i in range(3)]
@key('sword_hum', -32, 26, .02, loops=True, note='loop for a hovering spectral blade')
def _():
    L, X = 4.0, .8; d = L + X; t = np.arange(n(d)) / SR; y = sum(a * np.sin(2 * np.pi * round(f * L) / L * t + p) for f, a, p in ((220, .4, 0), (221.25, .13, 1), (587.25, .5, 2), (588.5, .2, .4), (880.5, .2, 3), (1174.75, .16, 1.4), (1622, .1, 2.2)))
    return [mix((nrm(y)[:n(L)], 0, 0), (loop(nrm(D.sweep_bp(noise(n(d), 570, -1), np.full(n(d), 1500.), 1.0)), L, X), -13, 0))]      # tones hold whole periods in L: only the noise is cross-faded
@key('fissure_erupt', -18, 80, .07, note='fires every 45 ms along the crack: short, dense, varied')
def _():
    return [mix((dec(take('expl_dull', .01, .6, st=[-1, 1, -3, 2][i], b=.4), .1), 0, 0), (thump(105 + 8 * i, 34, .4, .09, click=.5), 1, 0), (hit('stonefall', [.14, 2.65, 4.54, 6.67][i], .5, st=-2, dk=.12), -2, 0), (dec(take('flamethrower', [.62, 6.5, 11.6, 17.7][i], .8, b=.5), .22), -2, .01), (hp(take('rockdebris', [5.92, .76, 24.77, 18.41][i], .6, b=.4), 700), -13, .08), (grains(n(.7), 160, 580 + i, f=(900, 5200)) * curve([(0, 1), (.7, 0)], n(.7)) * .3, -13, .05)) for i in range(4)]
@key('boss_fire_loop', -30, 45, .0, loops=True, note='loop: the burning Requiem in phase 2 (parent it to the sword)')
def _():
    L, X = 5.0, .8; a = take('fire_rumble', 21.7, L + X, a=.0005, b=.0005, gate=False); b = take('gasjet', 4.0, L + X, a=.0005, b=.0005)
    return [loop(mix((peq(a, 180, 3), 0, 0), (lp(b, 5000), -8, 0), (rough(nrm(lp(noise(n(L + X), 590, -5), 500)), 7, .8, 3), -6, 0), (grains(n(L + X), 26, 591, f=(1200, 5500)) * .3, -10, 0)), L, X)]

# ---------------------------------------------------------------- what he is about to do: one sound of its own for every move, dry, with a hard onset and most of its edge at 2-7 kHz, where the score leaves room
def edge(x, f=1800, g=5): return peq(hp(x, 90), f * 2, g, .7)
@key('tell_sweep', -17, 90, .015, note='the edge drawn back: scrape into a low steel ring (right sweep; left sweep a third higher)')
def _():
    return [mix((blade(1180 + 25 * i, 1.0, 600 + i, .8, .9, 5) * curve([(0, .5), (.05, 1), (1.0, .5)], n(1.0)), 0, .05), (hp(take('metal_scrape', [5.7, 15.8][i], .42, st=5, a=.004, b=.2), 1800), -3, 0), (whoosh(.5, 700, 1.3, 604 + i, .4, -3), -9, .02), (take('cloth_heavy', [27.8, 19.1][i], .45, st=-5, b=.2), -9, 0)) for i in range(2)]
@key('tell_over', -16, 100, .015, note='the greatsword goes up: iron groans, chains lift, air is drawn in')
def _():
    r = []
    for i in range(2):
        d = .95; g = take('girders', [30.03, 6.68][i], d, st=-2, a=.01, b=.25)[:n(d)]; r.append(mix((edge(g), 0, 0), (suck(.9, 1400, 610 + i), -4, 0), (take('chain_rattle', [18.36, 24.0][i], .55, st=-1, b=.25), -6, .02), (hit('metal_foley', [2.91, 8.07][i], .3, st=-5), -4, 0), (thump(70, 44, .4, .1), -6, 0)))
    return r
@key('tell_thrust', -17, 90, .015, note='a thin whine that climbs along the blade and stops on the point')
def _():
    r = []
    for i in range(2):
        d = .56; t = np.arange(n(d)) / SR; f = np.geomspace(1500, 4300, n(d)); y = np.sin(2 * np.pi * np.cumsum(f) / SR) + .5 * np.sin(2 * np.pi * np.cumsum(f * 1.503) / SR); s = D.sweep_bp(noise(n(d), 620 + i, 0), f, .5); g = curve([(0, 0), (.02, .5), (.5, 1), (d, 0)], n(d))
        r.append(mix((nrm(s) * g, 0, 0), (nrm(rough(y, 60, .5, i)) * g, -9, 0), (hp(take('metal_scrape', [.6, 5.7][i], .5, st=8, a=.004, b=.1), 2500), -5, 0), (blade(3950, .5, 623 + i, .35, .7), -7, .52)))
    return r
@key('tell_spin', -17, 90, .015, note='three gusts, each sooner than the last, chain flying')
def _():
    return [mix(*[(whoosh(.24 - .03 * k, 1100 * 1.22 ** k, 1.3, 630 + 5 * i + k, .4, -2), -3 + 1.5 * k, [0, .24, .42][k]) for k in range(3)], *[(hp(take('chain_rattle', [18.36, 25.05, 11.41][k], .2, st=2 + k, b=.1), 1200), -4, [.02, .26, .44][k]) for k in range(3)], (blade(1560, .7, 634 + i, .5, .8, 9), -9, .42)) for i in range(2)]
@key('tell_leap', -17, 90, .02, note='he sinks into his knees: water, leather, wings pressed to the back, a deep breath')
def _():
    return [mix((hit('steps_water', [15.58, 24.7][i], .5, st=-3, b=.25), 0, 0), (hit('metal_foley', [12.82, 15.31][i], .3, st=-6), -2, 0), (take('leather', [3.0, 5.42][i], .5, st=-6, b=.2), -4, .04), (take('goosewings', [1.6, 4.7][i], .45, st=-5, b=.2), -4, .1), (breath(.75, 640 + i, (560, 1500, 2700), 3.0, .55, .1), -3, .08)) for i in range(2)]
@key('tell_wings', -17, 90, .02, note='every feather stands up: a rattle that thickens')
def _():
    r = []
    for i in range(2):
        T = [0, .1, .19, .27, .34, .4, .455, .505, .55, .59]; fe = [(hp(take('goosewings', .5 + 3.9 * D.rng(650 + 11 * i + k).random(), .13, st=1 + k * .5, a=.002, b=.07), 500), -7 + .7 * k, t) for k, t in enumerate(T)]
        r.append(mix(*fe, (grains(n(.68), 340, 655 + i, f=(2200, 7800)) * np.linspace(.25, 1, n(.68)) * .5, -5, 0), (suck(.7, 1100, 657 + i), -7, 0)))
    return r
@key('tell_quick', -17, 80, .02, note='a flick: he is gone backwards before it has rung out')
def _(): return [mix((hp(hit('sword_big_hits', [.72, 23.4][i], .16, st=6, dk=.04), 1500), 0, 0), (blade(2480, .4, 660 + i, .22, .9), -5, 0), (take('goosewings', [.6, 2.7][i], .22, st=3, b=.1), -3, .01), (whoosh(.3, 1500, 1.2, 662 + i, .35), -6, .02)) for i in range(2)]
@key('tell_stomp', -17, 80, .02, note='the greave lifts: a plate clacks open, chain drops')
def _(): return [mix((hit('metal_foley', [8.07, 2.91][i], .2, st=-1, dk=.06), 0, 0), (hit('helmet', [13.44, 23.86][i] + .02, .25, st=-5, dk=.08), -1, .07), (hp(hit('chain_rattle', [24.0, 35.19][i], .3, st=-2), 900), -4, .12), (take('leather', [.33, 11.4][i], .3, st=-5, b=.12), -7, 0)) for i in range(2)]
@key('tell_flurry', -16, 100, .012, note='steel rings three times, climbing: more than one blow is coming')
def _(): return [mix(*[(blade([988, 1319, 1760][k], .8, 670 + 4 * i + k, .5, .9, 6), -2 + k, [0, .13, .25][k]) for k in range(3)], *[(hp(hit('sword_big_hits', [18.57, 27.46, 41.46][k], .12, st=3 + 2 * k, dk=.03), 1500), -4, [0, .13, .25][k]) for k in range(3)], (take('fire_rumble', 2.0, .6, st=0, a=.05, b=.3), -8, 0)) for i in range(2)]
@key('tell_appear', -16, 90, .02, note='ash runs together where he will stand')
def _(): return [mix((suck(.17, 2600, 680 + i), 0, 0), (hp(take('sword_rings', [2.56, 11.52][i], .16, st=7, rev=True, a=.02, b=.004), 1200), -4, .01), (grains(n(.2), 700, 682 + i, f=(2500, 9000)) * np.linspace(.1, 1, n(.2)) * .5, -5, 0), (thump(150, 70, .14, .03), -3, .165), (hp(hit('flare', .27, .25, st=2), 900), -5, .165)) for i in range(2)]
@key('tell_fissure', -16, 110, .015, note='fire is sucked down the blade: a catch, then a roar that climbs')
def _():
    r = []
    for i in range(2):
        d = .85; f = pad(take('flamethrower', [6.5, 17.7][i], d, st=2, a=.01, b=.1), n(d)); g = curve([(0, .55), (.06, .7), (.8, 1), (d, .2)], n(d)); s = D.sweep_bp(noise(n(d), 690 + i, -1), np.geomspace(700, 3600, n(d)), .9)
        r.append(mix((hp(take('match', .64, .3, st=-3), 700), -2, 0), (peq(f, 3000, 6, .7) * g, 0, 0), (nrm(s) * g, -4, 0), (rough(sub(48, 74, d, .05, 1), 32, .7, i) * g, -7, 0)))
    return r
@key('tell_nova', -16, 130, .0, note='light is drawn out of the hall: glass that climbs for a second and stops dead')
def _():
    d = 1.12; t = np.arange(n(d)) / SR; f = np.geomspace(420, 1650, n(d)); y = sum(a * np.sin(2 * np.pi * np.cumsum(f * q * (1 + .004 * np.sin(2 * np.pi * (5 + q) * t))) / SR) for q, a in ((1, .6), (1.5, .5), (2.76, .5), (4.07, .3))); g = curve([(0, .12), (.05, .3), (1.05, 1), (d, 0)], n(d))
    return [mix((nrm(y) * g, 0, 0), (nrm(D.sweep_bp(noise(n(d), 700, 0), f * 3, .7)) * g, -2, 0), (suck(d, 1200, 701), -5, 0), (sub(40, 66, d, .1, 1) * g, -8, 0))]
