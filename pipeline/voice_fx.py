"""Non-verbal voices: efforts, pain, growls, death. `python voice_fx.py synth` renders the dry human layer (VOICEVOX engine needed);
the registry K below processes it (sfx_build.py). Rule: short, breathy, half swallowed by the helmet - never a cartoon shout."""
import sys, os, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_dsp as D
from sfx_kit import *
from sfx_combat import key as _key, clank, jingle
FX = D.OUT + '/fxdry'; KURO, KTSUN, KSAD, HOT, SULK, RSAD = 11, 40, 41, 81, 82, 85
#            id          kana            style  semis speed contour (semitones)     varispeed
SYN = {
 'pa1': ("フ'ッ", KTSUN, 0, 1.25, [1, 0]), 'pa2': ("ハ'ッ", KTSUN, 0, 1.2, [2, 0]), 'pa3': ("フ'ンッ", KTSUN, -1, 1.2, [1, -2, -2]), 'pa4': ("ハ'アッ", KTSUN, 1, 1.15, [3, 0, 0]), 'pa5': ("ク'アッ", KTSUN, 0, 1.2, [0, 2.5, 0]),
 'ph1': ("グ'ッ", KTSUN, 0, 1.1, [2, 0]), 'ph2': ("ウ'アッ", KTSUN, 1, 1.05, [2, 5, 0]), 'ph3': ("ガ'ハッ", KTSUN, 0, 1.0, [4, 0, 0]), 'ph4': ("ク'ウッ", KTSUN, 0, 1.0, [3, 0, 0]), 'ph5': ("ア'グッ", KTSUN, 1, 1.05, [5, 0, 0]),
 'pd1': ("グ'アア", KSAD, -1, .72, [4, 1.5, -5]), 'pd2': ("ウ'アア", KSAD, -2, .66, [2, 0, -6]),
 'be1': ("フ'ンッ", HOT, 1, .95, [3, 0, 0]), 'be2': ("ハ'アッ", HOT, 2, .85, [5, 1, 0]), 'be3': ("オ'オッ", HOT, 1, .8, [4, 0, 0]), 'be4': ("ヌ'ウンッ", HOT, 0, .85, [2, 1, -2, -2]), 'be5': ("ガ'アッ", HOT, 2, .85, [6, 2, 0]),
 'bh1': ("グ'ウッ", HOT, 1, .8, [3, -1, 0]), 'bh2': ("ガ'アアッ", HOT, 2, .75, [6, 3, -2, 0]), 'bh3': ("ヌ'ウッ", HOT, 0, .8, [2, -2, 0]),
 'br1': ("ウオ'オオオオ", HOT, 3, .50, [0, 5, 8, 9, 7, 0]), 'br2': ("ガア'アアアア", HOT, 3, .48, [2, 7, 9, 9, 6, -2]), 'bd1': ("ア'アアアアア", RSAD, 2, .42, [5, 6, 4, 1, -3, -9]),
 'va1': ("ヌ'ンッ", SULK, 0, .95, [2, 0, 0]), 'va2': ("オ'オッ", SULK, 1, .85, [4, 1, 0]), 'va3': ("フ'ンッ", SULK, 1, .95, [3, 0, 0]), 'vl1': ("オ'オオオ", SULK, 0, .6, [0, 2, 1, -4]), 'vd1': ("グ'オオオ", SULK, 0, .55, [4, 1, -3, -8]),
 'cw1': ("ハ'アア", 125, 0, .7, [2, 0, -4]), 'cw2': ("イ'ノレ/イ'ノレ/ハイニ'", 86, 0, 1.0, None), 'cw3': ("ネム'レ/ネム'レ", 86, 0, .8, None), 'cd1': ("ア'アアア", 125, 2, .55, [4, 1, -4, -9]),
}
def synth():
    import voice_direct as V; os.makedirs(FX, exist_ok=True)
    for k, (kana, sty, st_, sp, cv) in SYN.items():
        w, tm = V.group(V.G(kana, sp=sp, st=st_, cv=cv, sty=sty, fin=1.0), sty, 1.0, seed=sum(map(ord, k))); a, b = D.n(tm[0][1] - .015), D.n(tm[-1][2] + .06); y = D.fade(w[max(0, a):b], .002, .03); sf.write(f'{FX}/{k}.wav', y.astype(np.float32), D.SR, subtype='FLOAT'); print(k, kana, f'{len(y)/D.SR:.2f}s', round(float(np.abs(y).max()), 2), flush=True)
def dry(k): return nrm(trim(sf.read(f'{FX}/{k}.wav')[0], -40))
from sfx_dsp import trim
def snap(x, thr=.34, pre=.008):
    """Pain and effort start ON the hit: skip the slow glide into the vowel."""
    e = np.convolve(np.abs(x), np.ones(240) / 240, 'same'); i = max(0, int(np.argmax(e > thr * e.max())) - n(pre)); return D.fade(x[i:].copy(), .004, .01)
def airy(x, amt=.5):
    from voice_post import whisperise
    w = whisperise(x); return nrm(x * (1 - amt) + w * amt * np.sqrt((x ** 2).mean() / ((w ** 2).mean() + 1e-9)) * 1.4)
def visor(x, f=(430, 1150, 2300), g=4.0):
    m = n(.0021); y = x.copy()
    for k in range(1, 6): y[m * k:] += x[:-m * k] * (.4 ** k) * (1 if k % 2 else -1)
    for q in f: y = peq(y, q, g, 2.4)
    return lp(y, 6500)
def short(x, hold, tau): return x * np.exp(-np.maximum(0, np.arange(len(x)) / SR - hold) / tau)      # swing efforts must be over when the blade lands
def daemon(x, dn=-4, oct_db=-7, hotter=True):
    x = vari(x, dn); L = len(x); sb = pad(D.rubber(lp(x, 1600), -12), L); r = D.sat(hp(rough(x, 55, .9, 4), 160), 20, .1); return nrm(D.sat(mix((x, 0, 0), (nrm(sb) * np.abs(x).max(), oct_db, 0), (nrm(lp(r, 5500)) * np.abs(x).max(), -7 if hotter else -13, 0)), 9))
K = {}
def key(name, *a, **k):
    def w(f):
        import sfx_combat as C
        r = _key(name, *a, **k)(f); K[name] = C.K.pop(name); return r
    return w

@key('player_attack', -29, 18, .05, note='effort breath behind the visor; code plays it on ~45% of swings')
def _(): return [visor(snap(airy(vari(dry(f'pa{i}'), -2.5), .55))) for i in (1, 2, 3, 4, 5)]
@key('player_roll', -34, 14, .06, note='short exhale, optional')
def _(): return [visor(airy(vari(dry(f'pa{i}')[:n(.22)], -3), .85)) for i in (1, 2, 5)]
@key('player_hurt', -24, 22, .05)
def _():
    G_ = [(14.04, .32), (5.8, .5), (1.53, .5), (6.15, .4), (4.2, .24)]
    return [visor(mix((snap(airy(vari(dry(f'ph{i + 1}'), -2.5), .35), .45), 0, 0), (snap(take('mangrunts', *G_[i], st=-1, b=.12)), -6, .0))) for i in range(5)]
@key('player_death', -21, 26, .02, note='last breath leaving the armour')
def _():
    r = []
    for i in range(2):
        v = airy(vari(dry(f'pd{i + 1}'), -3), .4); v = v * np.linspace(1, .35, len(v)); r.append(wet(visor(mix((v, 0, 0), (hp(take('wheeze', [3.77, 10.65][i], 1.2, st=-2, b=.8), 200), -10, len(v) / SR * .7))), -15, D.STONE))
    return r
@key('boss_effort', -19, 60, .04, note='Valzein grunt on a swing')
def _(): return [wet(mix((short(snap(daemon(dry(f'be{i}'), -4)), .3, .16), 0, 0), (take('lion_growl', [.45, 3.71, 5.9, 7.6, 8.9][i - 1], .55, st=-3, b=.35), -10, .02)), -13, D.NAVE) for i in range(1, 6)]
@key('boss_hurt', -18, 60, .04)
def _(): return [wet(mix((snap(daemon(dry(f'bh{i}'), -4)), 0, 0), (take('lion1', [9.33, 12.28, 16.14][i - 1], .7, st=-4, b=.4), -8, .01)), -13, D.NAVE) for i in (1, 2, 3)]
@key('boss_growl', -22, 60, .05, note='low chest growl before a heavy attack')
def _():
    S_ = [('panther_slow', 24.3), ('panther_slow', 7.3), ('bigcat_slow', 9.6), ('panther_slow', 17.1)]; r = []
    for i, (k, t) in enumerate(S_):
        x = take(k, t, 1.7, a=.12, b=.8); y = take('lion_growl', [5.8, 7.4, 3.71, 9.2][i], 1.3, st=-6, a=.1, b=.7); r.append(wet(D.sat(mix((rough(x, 38, .7, i), 0, 0), (y, -6, .05), (hp(rough(noise(n(1.5), i, -4), 32, 1.2, i) * curve([(0, 0), (.4, 1), (1.5, 0)], n(1.5)), 300) * .2, -12, 0)), 8), -14, D.NAVE))
    return r
def roar(i, hot):
    A = [('lion1', 17.68, 2.3), ('lion1', 9.33, 2.6), ('lion1', 13.55, 2.4)][i]; B = [17.4, 24.8, 30.9][i]; dn = -5 if hot else -7
    lion = take(*A, st=dn, a=.03, b=1.0); ele = take('elephant_slow', B, 3.4, st=1 if hot else -1, a=.05, b=1.4); pan_ = take('panther_slow', 24.4, 3.4, a=.05, b=1.2); bear = take('bear_roar', 3.1, 2.6, st=-5, a=.04, b=1.2); vox = daemon(dry(['br1', 'br2', 'br2'][i]), [-6, -8, -4][i], -4); L = n(3.4); vox = vox * curve([(0, 0), (.12, 1), (len(vox) / SR * .55, .8), (len(vox) / SR, 0)], len(vox)) ** 1.5
    e = curve([(0, .0), (.07, 1), (.9, .95), (1.7, .7), (3.4, 0)], L); f = lambda x: pad(x, L) * e
    b = mix((f(rough(lion, 50, .6, i)), 1 if i else -1, 0), (f(ele), -1 if i else 1, 0), (f(rough(pan_, 30, .8, i + 3)), -3, 0), (f(bear), -7, .04), (pad(vox, L), -8, .02), (f(lp(take('flamethrower', 25.2, 2.8, b=1.2), 5000)), -12, .1))
    b = D.sat(peq(peq(b, 320, 3, .8), 2300, 4, .9), 13, .06); s = rough(sub(64, 33, 2.4, .05, 1.0), 24, .5, 7); br = take('lion_growl', 1.1, .5, st=-4, a=.2, b=.05) * np.linspace(0, 1, len(take('lion_growl', 1.1, .5, st=-4))) ** 1.5
    return wet(mix((nrm(br), -13, 0), (nrm(b), 0, .5), (s, -5, .5)), -9, D.NAVE)
@key('boss_roar', -10, 160, .02, note='the roar; ~0.5 s of drawn breath before it breaks')
def _(): return [roar(0, False), roar(1, False)]
@key('boss_roar2', -9, 160, .02, note='phase 2: higher, torn, burning')
def _(): return [roar(2, True), roar(1, True)]
@key('vigil_attack', -23, 30, .05)
def _(): return [visor(D.sat(mix((short(snap(airy(vari(dry(f'va{i}'), -5), .35)), .14, .1), 0, 0), (take('mangrunts', [1.53, 5.8, 14.04][i - 1], .4, st=-6, b=.2), -4, 0)), 6), (330, 880, 1900), 4.5) for i in (1, 2, 3)]
@key('vigil_alert', -20, 45, .04, note='chains shift, a cold growl inside a helm')
def _(): return [wet(mix((visor(D.sat(rough(vari(dry('vl1'), -6 - i), 34, .6, i), 8), (330, 880, 1900), 4.5), 0, .18), (take('panther_slow', [.8, 33.4][i], 1.3, a=.2, b=.7), -8, .15), (clank(i, -4), -9, 0), (take('chain_rattle', [18.36, 25.05][i], .6, st=-2, b=.3), -14, .02), (take('rl_metal_scrape', [4.01, 1.89][i], .6, st=-5, b=.3), -14, .5)), -14, D.STONE) for i in range(2)]
@key('vigil_hurt', -22, 32, .05)
def _(): return [visor(D.sat(mix((short(snap(vari(dry(f'va{i}'), -5)), .2, .13), 0, 0), (take('mangrunts', [5.8, 1.53][i - 1], .45, st=-5, b=.2), -3, 0)), 7), (330, 880, 1900), 4.5) for i in (1, 2)]
def bonebreath(i, d, up=False):
    x = take('gator_hiss', [.9, 2.2, 3.6, 12.9][i % 4], d, st=-2 + i, a=.03, b=d * .5); w = take('wheeze', [.32, 3.77, 6.92, 13.82][i % 4], d, st=-3, a=.05, b=d * .5); t = np.arange(len(x)) / SR; am = .55 + .45 * sg.square(2 * np.pi * (19 + 3 * i) * t, .35); x = hp(lp(x * lp(am, 160), 5200), 650, 4)
    y = mix((x, -3, 0), (hp(w, 650, 4), -3, 0)); return y * (np.linspace(.2, 1, len(y)) if up else 1)
@key('skeleton_alert', -23, 32, .06, note='jaw rattle + dry inhale: it has noticed you')
def _(): return [mix((bonebreath(i, .7, True), -3, .06), (take('woodsticks', [9.05, 14.2, 26.4][i], .6, st=4, b=.3), -5, 0), *[(crack(400 + 9 * i + k, .07, (900, 3200), 5, .02), -8 - k * .7, .1 + k * .062) for k in range(8)]) for i in range(3)]
@key('skeleton_attack', -28, 24, .07)
def _(): return [mix((bonebreath(i, .4), 0, 0), (take('woodsticks', [42.81, 49.29, 58.54][i], .25, st=3), -9, .05)) for i in range(3)]
@key('necro_voice', -27, 30, .04, note='prayer whispered backwards; idle / cast layer')
def _():
    r = []
    for i, k in enumerate(('cw2', 'cw3')): x = airy(dry(k), 1.0); r.append(wet(mix((x[::-1], 0, 0), (vari(x, -4)[::-1], -5, .08), (hp(x, 900), -12, .35)), -8, D.NAVE))
    return r
@key('necro_hurt', -24, 30, .05)
def _(): return [wet(mix((airy(vari(dry('cw1'), s), .9), 0, 0), (take('gator_hiss', t, .4, st=2, b=.25), -10, 0)), -13, D.STONE) for s, t in ((0, 1.4), (-2, 3.1), (2, 13.4))]
@key('necro_death', -20, 40, .03, note='the borrowed voice unwinds into ash')
def _(): return [wet(mix((airy(dry('cd1'), .8), 0, 0), (vari(airy(dry('cd1'), 1), -7), -5, .05), (hp(take('sizzle', 11.0, 1.9, a=.6, b=1.0), 1200), -14, .4), (lp(take('ghostwind', 6, 2.4, a=.4, b=1.6), 1500), -9, .1), (take('woodsticks', 62.0, .6, b=.3), -16, .9)), -9, D.NAVE)]
@key('boss_death', -14, 120, .0, note='6 s: the last cry falls, the light leaves, embers scatter')
def _():
    v = daemon(dry('bd1'), -4, -8, False); v = v * np.linspace(1, .25, len(v)); L = 6.2
    em = grains(n(L), 90 * curve([(0, 0), (1, .4), (2.6, 1), (L, .05)], n(L)), 77, f=(700, 5200)) * .3; warm = tone([73.4, 110, 146.8, 185, 220, 293.7], L, 2.6, 2.6, 78)
    return [wet(mix((nrm(v), 0, 0), (take('panther_slow', 39.1, 3.0, a=.3, b=1.6), -7, .1), (sub(52, 30, 3.2, .1, 1.3), -8, 0), (hp(take('sizzle', 10.4, 4.6, a=1.2, b=2.4), 1400), -15, .9), (em, -8, .4), (breath(5.6, 79, (480, 860, 2500), atk=2.0, rel=2.8), -9, .4), (warm, -13, 0)), -8, D.HALL)]
if __name__ == '__main__' and 'synth' in sys.argv: synth()
