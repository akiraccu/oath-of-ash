"""Foley, blades, impacts. Every function returns the list of round-robin variants of one key."""
from sfx_kit import *
import sfx_dsp as D
K = {}
def key(name, mix_l, dist=40, pv=.05, flat=False, loops=False, file_l=-16.0, red=5.0, note=''):
    """mix_l = loudness wanted in the game mix (LUFS momentary at the emitter; dialogue sits at -18)."""
    def w(f): K[name] = dict(fn=f, mix=mix_l, max_dist=dist, pitch_var=pv, is3d=not flat, loop=loops, file_l=file_l, red=red, note=note); return f
    return w
RT = [(2.56, .8), (5.33, .7), (11.52, .6), (14.26, .6), (17.11, .65), (20.3, .55), (26.9, .9), (33.88, .8)]      # sword_rings takes

# ---------------------------------------------------------------- feet
def jingle(i, g=0): t = [(2.46, .1), (4.65, .3), (5.77, .3), (6.3, .3), (7.25, .3), (11.01, .17), (16.11, .3)][i % 7]; return hp(take('rl_metal_jingle', *t, st=2 * (i % 3) - 1, b=.12), 900)
def clank(i, st=0): t = [1.4, 4.38, 11.51, 13.44, 15.09, 23.86, 29.0, 35.59, 38.6][i % 9]; return hit('helmet', t + .02, .3, st=st, dk=.07)
@key('step_stone', -30, 22, .06)
def _():
    T = [.12, .75, 13.78, 28.2, 30.98]; H = [.54, 1.12, 1.72, 2.25, 2.87]
    return [mix((hit('steps_heavy', H[i], .2, st=-2), -2, 0), (hp(hit('steps_stone', T[i], .2), 250), -1, .002), (thump(105, 58, .1, .022), -5, .001), (jingle(i), -15, .025 + .008 * i), (clank(i, 3), -21, .012), (hp(hit('steps_gravel', [5.9, 9.12, 10.44, 13.04, 13.92][i], .22), 1800), -19, .03)) for i in range(5)]
@key('step_dirt', -32, 20, .07)
def _():
    T = [10.83, 12.64, 15.59, 15.94, 16.75]
    return [mix((hit('steps_dirt', T[i], .2, st=-1), 0, 0), (lp(hit('bodyfall_dirt', [3.91, 8.07, 10.29, 1.63, 11.1][i], .16), 700), -5, .004), (thump(88, 50, .1, .024), -5, 0), (jingle(i + 2), -16, .03), (clank(i + 3, 2), -22, .01)) for i in range(5)]
@key('step_grass', -33, 18, .07)
def _():
    T = [(37.4, .29), (42.14, .33), (11.43, .35), (40.55, .33), (41.0, .3)]
    return [mix((hit('steps_leaves', *T[i], b=.12), -2, 0), (lp(hit('bodyfall_dirt', [8.07, 1.63, 11.1, 3.91, 10.29][i], .15), 500), -3, .006), (thump(80, 48, .09, .022), -5, .002), (jingle(i + 4), -17, .04)) for i in range(5)]
@key('step_water', -29, 24, .06, note='3 cm of water over stone (arena)')
def _():
    T = [(8.39, .45), (15.58, .5), (19.0, .42), (21.89, .32), (24.7, .5)]
    return [mix((hit('steps_water', *T[i], b=.2), 0, .008), (hp(take('run_water', [.6, 3.4, 8.1, 9.0, 4.6][i], .3, b=.2), 1200), -11, .03), (lp(hit('steps_stone', [.12, .75, 13.78, 28.2, 30.98][i], .16), 1500), -7, 0), (thump(92, 52, .1, .024), -7, 0), (jingle(i), -18, .03)) for i in range(5)]
@key('step_wood', -31, 20, .06)
def _():
    return [mix((hit('rl_wood_thump', [.52, 2.69, 3.4, 9.19, 12.08][i], .22, st=2), -2, 0), (hit('steps_heavy', [.54, 1.12, 1.72, 2.25, 2.87][i], .18), -3, 0), (hp(hit('creak_floor', [1.45, 3.54, 5.42, 7.28, 8.61][i], .25, st=1), 300), -17, .03), (jingle(i + 1), -17, .03)) for i in range(5)]
@key('step_bone', -34, 18, .08, note='skeleton foot: dry bone on stone, no body weight')
def _():
    return [mix((crack(40 + i, .1, (500, 2200), 6, .04), -3, 0), (hp(hit('steps_stone', [15.14, 28.89, 29.55, 17.48, .75][i], .14), 500), -4, .002), (hit('woodsticks', [42.81, 49.29, 58.54, 22.3, 23.8][i], .12, st=4), -9, .02), (hp(hit('chain_rattle', [2.66, 5.04, 11.41, 19.93, 47.4][i], .2), 2500), -23, .03)) for i in range(5)]
@key('step_heavy', -26, 30, .05, note='elite: full plate')
def _():
    return [mix((hit('steps_heavy', [.54, 1.12, 1.72, 2.25, 2.87][i], .24, st=-4), 0, 0), (thump(82, 42, .2, .045), -2, 0), (clank(i, -4), -8, .006), (hit('metal_foley', [.58, 2.91, 8.07, 12.82, 15.31][i], .25, st=-7), -17, .004), (hp(hit('chain_rattle', [18.36, 24.0, 25.05, 35.19, 50.16][i], .35, b=.2), 1800), -20, .05)) for i in range(5)]

# ---------------------------------------------------------------- cloth, armour, body
@key('foley', -34, 18, .07, note='cloth + plate shift (guard up, swap, turn)')
def _():
    return [mix((take('cloth_heavy', [3.89, 14.66, 15.35, 23.02][i], .34, b=.15), -2, 0), (clank(i + 4, -1), -10, .05), (take('leather', [3.0, .33, 5.42, 11.4][i], .3, b=.15), -8, .02), (jingle(i + 1), -13, .09)) for i in range(4)]
@key('cloth', -37, 14, .08, note='cape / robe only')
def _(): return [mix((take('cloth_heavy', t, .42, b=.2), 0, 0), (D.lp(take('cloth_rustle', u, .4, b=.2), 2500), -8, .03)) for t, u in ((15.35, 3.35), (27.9, 4.22), (35.09, 8.4))]
@key('roll', -27, 24, .05)
def _():
    B = [3.91, 8.07, 11.1]; r = []
    for i in range(3):
        r.append(mix((take('cloth_heavy', [15.35, 27.8, 19.1][i], .5, b=.25), -5, 0), (whoosh(.42, 420, 1.4, 60 + i, .4), -14, .02), (clank(i, -2), -9, .07), (lp(take('bodyfall_dirt', B[i], .42, st=-1), 1400), -1, .16), (thump(76, 44, .18, .04), -5, .165),
                     (clank(i + 3, -3), -8, .2), (jingle(i), -12, .25), (take('steps_gravel', [9.12, 10.44, 13.04][i], .45, b=.25), -13, .24), (clank(i + 6, 0), -13, .43), (take('leather', [.33, 3.0, 5.42][i], .4, b=.2), -10, .38)))
    return r
@key('land', -24, 30, .05)
def _():
    return [mix((hit('bodyfall_stone', [2.4, 7.88, 17.8][i], .4, st=-2, b=.25), -1, 0), (thump(92, 38, .24, .05), -1, 0), (clank(i + 5, -4), -5, .008), (clank(i + 1, -1), -11, .09), (jingle(i + 3), -13, .05), (hp(hit('rockdebris', [5.92, 24.77, 18.41][i], .4, b=.25), 900), -17, .04)) for i in range(3)]
@key('sheathe', -28, 18, .03, note='weapon swap: steel along leather, short ring')
def _(): return [mix((take('sword_sheath', t, d, st=-2, b=.2), 0, 0), (blade(1750, .7, 9 + i, .55, .55), -21, d * .72), (take('leather', 3.0 + i * 2.42, .3), -12, 0), (clank(i + 2, 0), -13, d * .8)) for i, (t, d) in enumerate(((6.73, .8), (13.54, .48), (22.67, .85)))]

# ---------------------------------------------------------------- air
@key('whoosh_light', -25, 26, .07)
def _():
    T = [('sword_whoosh1', 5.51), ('sword_whoosh3', 7.07), ('sword_whoosh1', 16.31), ('sword_whoosh3', 10.71), ('sword_whoosh1', 13.83)]
    return [mix((take(k, t - .03, .34, st=-1.5, b=.15), 0, 0), (whoosh(.32, 1250, 1.3, 70 + i, .42), -4, 0), (whoosh(.34, 330, 1.2, 80 + i, .46, -5), -8, 0), (blade(2100 + 90 * i, .35, 3 + i, .3, .6) * curve([(0, 0), (.13, 1), (.35, 0)], n(.35)), -27, 0)) for i, (k, t) in enumerate(T)]
@key('whoosh_katana', -26, 26, .07, note='thin, fast, a hint of steel singing')
def _():
    T = [2.47, 4.67, 14.46, 17.24, 19.98]
    return [mix((take('sword_whoosh2', T[i] - .02, .24, st=2.5, b=.1), 0, 0), (whoosh(.22, 3100, 1.0, 90 + i, .4, -1), -5, .005), (whoosh(.24, 700, 1.2, 95 + i, .45), -9, 0), (blade(3300 + 140 * i, .4, 13 + i, .35, .7, 7) * curve([(0, 0), (.1, 1), (.4, 0)], n(.4)), -21, .01)) for i in range(5)]
@key('whoosh_heavy', -22, 32, .06, note='claymore / halberd: slow mass of air')
def _():
    T = [5.92, 9.94, 11.89, 15.65, 17.69]
    return [mix((take('sword_whoosh_big', T[i] - .04, .42, st=-5, b=.2), -1, 0), (take('whip_whoosh', [3.23, 5.45, 7.62, 9.75, 11.76][i] - .02, .42, st=-3, b=.25), -5, .02), (whoosh(.56, 480, 1.4, 100 + i, .46, -4), -3, 0), (whoosh(.6, 125, 1.0, 110 + i, .48, -6), -4, 0)) for i in range(5)]
@key('whoosh_halberd', -22, 32, .06)
def _(): return [mix((take('whip_whoosh', t - .02, .45, st=-1, b=.25), -1, 0), (whoosh(.5, 640, 1.3, 120 + i, .45), -4, 0), (whoosh(.55, 170, 1.1, 125 + i, .48, -6), -7, 0), (hp(take('chain_rattle', [24.0, 25.05, 11.41][i], .3, b=.2), 2000), -25, .12)) for i, t in enumerate((3.23, 7.62, 9.75))]
@key('iai', -19, 36, .02, flat=False, note='katana draw cut: breath of silence, then one clean line')
def _(): return [mix((take('sword_sheath', 13.54, .3, st=5, b=.08), -11, 0), (take('sword_whoosh2', [14.46, 17.24][i] - .02, .24, st=1, b=.1), 0, .16), (whoosh(.3, 3600, 1.1, 130 + i, .3, 0), -4, .15), (whoosh(.5, 260, 1.3, 133 + i, .3, -6), -3, .14), (thump(120, 48, .22, .05), -7, .2), (blade(2860, 1.5, 17 + i, 1.3, .85, 5), -13, .2)) for i in range(2)]
@key('charge_ready', -25, 22, .02, note='heavy attack fully charged')
def _(): return [mix((suck(.26, 700, 3), -12, 0), (blade(1470, .9, 21, .8, .6, 4), -9, .25), (thump(96, 55, .2, .05), -6, .25), (hp(take('match', .64, .4), 1500), -14, .2))]

# ---------------------------------------------------------------- impacts
def body(i, g=0): return hit('punches', [6.51, 8.05, 16.43, 20.07, 25.25, 26.54][i % 6], .24, st=-3, dk=.055)
@key('hit_flesh', -17, 36, .05, note='blade into dried flesh and leather')
def _():
    P = [67.93, 90.09, 38.68, 72.45, 99.98]
    return [mix((hit('facepunch', .03, .3, st=-4 - .5 * i), -4, 0), (body(i), -1, .001), (hit('sword_plunge', P[i], .22, st=-3, dk=.05), -6, .006), (thump(135, 46, .2, .045, click=.6), 0, 0), (lp(hit('rl_sandbags', [7.72, 9.3, 10.61, 6.39, 12.18][i], .3, dk=.08), 900), -6, .004), (whoosh(.16, 1800, 1.4, 140 + i, .25), -14, 0), (hp(take('leather', [3.0, 6.96, .33, 5.42, 11.21][i], .2), 1200), -13, .03)) for i in range(5)]
@key('hit_bone', -17, 36, .06)
def _():
    W = [42.81, 49.29, 58.54, 22.3, 66.8]
    return [mix((crack(150 + i, .16, (420, 2900), 14, .055), 0, 0), (crack(160 + i, .12, (1800, 6000), 8, .02), -8, .001), (hit('sword_wood', [5.6, 6.71, 8.12, 21.19, 34.56][i], .2, st=2, dk=.045), -2, .002), (hit('sword_hits', [3.43, 15.3, 27.99, 6.21, 30.96][i], .28), -10, 0), (thump(150, 58, .16, .036, click=.5), -2, 0), (hit('woodsticks', W[i], .3, st=2), -6, .035), (hit('woodsticks', W[(i + 2) % 5], .3, st=5), -12, .09)) for i in range(5)]
@key('hit_armour', -16, 42, .05)
def _():
    H = [3.43, 15.3, 22.41, 27.99, 30.96]; F = [.58, 2.91, 8.07, 12.82, 15.31]
    return [mix((hit('sword_hits', H[i], .34, b=.2), -2, 0), (hit('metal_foley', F[i], .34, st=-3, b=.2), -3, .001), (plate(310 + 25 * i, .5, 170 + i, .32), -8, 0), (thump(160, 56, .2, .042, click=.6), 0, 0), (hit('shovels', [3.8, 25.19, 31.61, 47.93, 57.61][i], .22, st=-2), -6, .002), (blade(1850 + 120 * i, .6, 175 + i, .5, .7), -17, .001), (grains(n(.3), 260 * np.exp(-np.arange(n(.3)) / n(.08)), 180 + i, f=(3000, 9000)) * .25, -18, .01)) for i in range(5)]
@key('hit_stone', -20, 38, .06, note='blade glances off the world: sparks and grit')
def _():
    return [mix((hit('sword_big_hits', [.72, 5.05, 18.57, 23.4][i], .5, st=1, b=.3), -3, 0), (hit('stonefall', [.14, 2.65, 4.54, 8.16][i], .2, st=4, b=.12), -2, 0), (thump(170, 75, .12, .026), -5, 0), (hp(hit('rockdebris', [5.92, 24.77, 18.41, 22.7][i], .5, b=.3), 700), -14, .03), (grains(n(.4), 380 * np.exp(-np.arange(n(.4)) / n(.09)), 190 + i, f=(3500, 10000)) * .25, -14, .004)) for i in range(4)]
@key('block_shield', -16, 40, .05, note='kite shield: wood core, steel rim')
def _():
    return [mix((hit('sword_wood', [11.69, 9.21, 22.26, 27.98][i], .34, st=-3, b=.2), 0, 0), (hit('metal_foley', [2.91, 5.15, 10.42, 15.31][i], .36, st=-6, b=.2), -3, .001), (thump(125, 48, .24, .055, click=.5), 1, 0), (plate(205 + 18 * i, .7, 200 + i, .45, 22), -7, 0), (hit('sword_hits', [.67, 17.55, 19.86, 25.26][i], .3), -7, 0), (clank(i + 2, -3), -13, .05)) for i in range(4)]
@key('block_metal', -16, 40, .05, note='blade on blade guard')
def _():
    return [mix((hit('sword_big_hits', [14.25, 27.46, 31.93, 46.55][i], .7, st=-2, b=.35), 0, 0), (hit('shovels', [1.4, 26.39, 41.03, 63.27][i], .3, st=-3), -4, 0), (blade(980 + 70 * i, .9, 210 + i, .7, .8, 4), -10, 0), (thump(130, 52, .2, .045, click=.6), -1, 0), (take('sword_slides', [2.14, 17.0, 34.61, 18.86][i], .5, st=-2, b=.3), -11, .05)) for i in range(4)]
@key('block_wood', -18, 36, .06, note='skeleton shield')
def _():
    return [mix((hit('sword_wood', [5.6, 6.71, 10.56, 21.19][i], .26, dk=.05), 0, 0), (hit('rl_wood_thump', [.52, 2.69, 3.4, 9.19][i], .15, st=1), -4, 0), (thump(140, 60, .16, .035, click=.4), -2, 0), (crack(220 + i, .14, (300, 1700), 7, .05), -9, .004), (hit('sword_hits', [3.43, 6.21, 15.3, 27.99][i], .22), -13, 0)) for i in range(4)]
@key('guard_break', -13, 48, .02)
def _():
    return [mix((suck(.09, 1200, 5 + i), -14, 0), (hit('metal_stonefloor', [.03, 2.23][i], .8, st=-5, b=.4), -3, .085), (hit('sword_big_hits', [31.93, 41.46][i], .7, st=-5, b=.3), -2, .083), (thump(118, 42, .45, .1, click=.8, drive=7), 1, .083), (take('girders', [6.68, 30.03][i], .7, st=-4, b=.4), -8, .13), (plate(150, 1.0, 230 + i, .8, 30), -6, .083), (hit('ram_gate', [2.23, 14.31][i], .6, b=.3), -4, .083)) for i in range(2)]
def _parry(i, big):
    r = [2.56, 17.11, 26.9][i]; f = [1174.7, 1318.5, 1108.7][i]           # D6-ish, each a different blade
    ring = mix((blade(f, 2.4, 240 + i, 2.1, .93, 5), 0, 0), (blade(f * 2.51, 1.8, 250 + i, 1.3, .8, 9), -6, 0), (modal([f * .5, f * 1.5, f * 3.02], [1.4, 1.6, 1.0], [.35, .4, .4], n(2.2), 260 + i, 3), -7, 0))
    x = mix((hit('sword_rings', r, .8, st=1, dk=.22), 0, .002), (hit('sword_big_hits', [23.4, 27.46, 41.46][i], .6, st=2, b=.3), -3, .004), (ring, -1 if big else -8, .003), (hp(noise(n(.012), 9 + i), 5000) * .3, -4, .003), (thump(190, 62, .26, .05, click=1), 0 if big else -5, .004),
            (grains(n(.7), 520 * np.exp(-np.arange(n(.7)) / n(.16)), 270 + i, f=(4500, 12000)) * .25, -13, .01), (hit('anvil', [8.77, 10.48, 16.43][i], .5, st=3, b=.3), -12, .004))
    return x
@key('parry', -11, 60, .015, note='ICONIC: bright bell of steel, 2 s shimmer')
def _(): return [wet(wet(_parry(i, True), -16, D.STONE), -19, D.NAVE, 900) for i in range(3)]
@key('deflect', -14, 46, .03, note='perfect katana guard: smaller sister of the parry')
def _(): return [sat(_parry(i, False)[:n(1.0)] * np.exp(-np.arange(n(1.0)) / n(.28)), 3) for i in range(3)]
@key('riposte', -13, 45, .02, note='blade driven through the chest: impact, crunch, sucking pull')
def _():
    return [mix((hit('sword_stab', [18.16, 21.87][i], .6, st=-4, b=.3), -3, 0), (hit('facepunch', .03, .3, st=-7), 0, .004), (thump(128, 44, .4, .08, click=.8, drive=7), 0, 0), (crack(280 + i, .3, (300, 2200), 16, .07), -4, .012), (hit('sword_plunge', [90.09, 76.24][i], .4, st=-5, b=.2), -3, .02), (hit('bodyfall_dirt', [3.91, 8.07][i], .4, st=-5, b=.2), -5, .01), (take('dirt_move', 4.5 + i * .6, .4, st=-5, b=.25), -13, .07), (lp(take('sword_scrape', [18.91, 9.71][i], .4, st=-4, b=.2), 3500), -14, .1)) for i in range(2)]
@key('critical', -12, 0, .0, flat=True, note='2D sweetener under a critical hit / backstab: the world holds its breath')
def _():
    return [mix((wide(suck(.16, 800, 11), seed=1), -10, 0), (wide(take('expl_dull', .01, 1.0, st=-5, b=.5), seed=2), -2, .155), (thump(102, 38, .9, .2, click=.6, drive=7), 1, .155), (wide(blade(587, 1.8, 290, 1.5, .5, 2), seed=3), -20, .16), (D.room(hit('facepunch', .03, .3, st=-9), -8, **D.NAVE), -5, .155))]
def burst(t, d): x = take('flamethrower', t, d, st=-2, b=d * .6); return x * expcurve([(0, 1), (len(x) / SR, .05)], len(x))
@key('fire_impact', -17, 40, .05, note='player struck by fire')
def _():
    return [mix((burst([.62, 11.55, 25.1][i], .8), -2, 0), (thump(115, 42, .3, .07, click=.4), 0, 0), (body(i), -5, 0), (hp(take('sizzle', [10.4, 12.2, 13.6][i], .8, b=.6), 1500), -13, .05), (grains(n(.7), 140, 300 + i, f=(900, 5000)) * curve([(0, 1), (.7, 0)], n(.7)) * .3, -12, .05)) for i in range(3)]
@key('slam_player', -15, 50, .04, note='claymore / halberd bites the ground')
def _():
    return [mix((hit('sword_big_hits', [5.05, 14.25, 46.55][i], .6, st=-6, b=.3), -5, 0), (hit('stonefall', [2.65, 4.54, 8.16][i], .6, st=-4, b=.35), 0, 0), (thump(112, 42, .42, .1, click=.7, drive=7), 1, 0), (hit('rl_metal_thump', .69, .6, st=-5, b=.3), -7, 0), (hit('rocksfall', [7.12, 4.3, 12.4][i], .9, b=.5), -10, .05), (hp(hit('rockdebris', [5.92, .76, 19.07][i], .8, b=.4), 600), -13, .08)) for i in range(3)]
@key('art_start', -20, 36, .02, note='weapon art: focus gathers in the steel')
def _(): return [mix((suck(.45, 620, 13), -6, 0), (tone([146.8, 220, 293.7, 440], 1.1, .4, .6, 5), -12, 0), (blade(1174, 1.2, 310, 1.0, .7, 4), -14, .42), (thump(88, 44, .3, .07), -4, .44), (take('flare', .28, .7, st=1, b=.4), -9, .3))]
@key('blade_ignite', -14, 60, .02, note='oil-black steel catches fire')
def _():
    r = []
    for i in range(2):
        f = take('flamethrower', [6.5, 17.7][i], 1.6, st=-1, b=.9); r.append(mix((take('match', [.64, 7.34][i], .4, st=-3), -10, 0), (take('flare', .25, .9, st=-3, b=.4), 0, .16), (f * expcurve([(0, .4), (.12, 1), (1.6, .03)], len(f)), -2, .2), (thump(85, 32, .6, .15), 0, .19), (blade(784, 1.8, 320 + i, 1.5, .8, 3), -14, .18), (take('fire_crackle', .53 + i, 1.5, b=.8), -15, .4)))
    return r
@key('death_fall', -23, 32, .04, note='armoured body hits the ground')
def _(): return [mix((take('bodyfall_stone', [2.4, 17.8][i], .9, st=-2, b=.4), 0, 0), (clank(i, -4), -4, .01), (take('metal_stonefloor', [.03, 3.93][i], .6, st=-3, b=.3), -14, .02), (thump(80, 36, .3, .07), -2, 0), (clank(i + 4, -1), -9, .22), (jingle(i), -11, .3), (clank(i + 7, 1), -16, .5)) for i in range(2)]
@key('mail', -31, 20, .07, note='the knight in a hurry: mail, buckles and plates over the footstep')
def _():
    return [mix((jingle(i, 1), 0, .015), (jingle(i + 3), -4, .07), (clank(i, 1), -5, 0), (take('leather', [3.0, .33, 5.42, 11.4, 3.0][i], .22, st=i % 3, b=.1), -8, .02), (lp(take('cloth_heavy', [3.89, 14.66, 15.35, 23.02, 27.8][i], .24, b=.12), 3000), -9, 0)) for i in range(5)]
