"""OATH OF ASH - voice post production: dry layers (voice_direct.py) -> game/audio/voice/<id>.ogg + voice.json."""
import os, sys, json, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_dsp as D
from sfx_dsp import db, n
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V = ROOT + '/game/audio/voice'; DRY = D.OUT + '/dry'
PHASE2 = {'b04', 'b05', 'b10', 'b11', 'b12', 'b13', 'b14', 'b15', 'b16'}; DYING = {'b30', 'b31'}; BARK = {'b10', 'b11', 'b12', 'b13', 'b14', 'b15'}
TARGET = {'b04': -17.5, 'b05': -16.5, 'b10': -17, 'b11': -17, 'b12': -17, 'b14': -17, 'b15': -17, 'b30': -19.5, 'b31': -19, 's06': -19, 'k01': -19, 'k02': -19}

GAIN = {'b03': 1.5, 'b05': 2.0, 'b10': 1.5, 'b11': 3.5, 'b12': 3.5, 'b13': 4.0, 'b14': 3.0, 'b15': 4.0}      # dB in the game, from recordings of real play: cries over the full orchestra, heard from 8-14 m

UNDER = {'n01': 0.0, 'n02': -2.5, 'n03': -6.5, 'n04': 0.0, 'n05': 0.0, 'n06': 0.0, 'n07': -6.0, 'b01': -3.5, 'e01': -5.0, 'e02': -9.0, 'e03': -6.0}      # dB the music steps back under this line, where the piece is much thinner or fuller than elsewhere

def breath(sec, size=1.0, seed=0, rasp=0.0):
    """Inhale: noise through vocal-tract resonances, slow open, quick stop."""
    L = n(sec); w = D.noise(L, seed, -2); y = sum(g * D.bp(w, f * .82 / size, f * 1.2 / size, 1) for f, g in ((560, .8), (1500, 1.0), (2700, .55), (4300, .22)))
    if rasp: y *= 1 + rasp * np.clip(D.lp(D.noise(L, seed + 1), 55) * 3, -.9, 1.5)
    return y / np.abs(y).max() * D.curve([(0, 0), (sec * .25, .35), (sec * .72, 1), (sec * .93, .5), (sec, 0)], L)

def add_breaths(x, spans, size, level, rasp, seed):
    ref = np.percentile(np.abs(x[np.abs(x) > .01]), 90); last = 0
    for i, (a, b, br) in enumerate(spans):
        room = a - last; last = b
        if br <= 0: continue
        s = min(.34 + .3 * br, max(.2, room - .08)); y = breath(s, size, seed + i, rasp) * ref * db(level) * (.55 + .45 * br); p = max(0, n(a - s - .03)); x[p:p + len(y)] += y[:len(x) - p]
    return x

def whisperise(x):
    """Remove the voicing (WORLD: keep the spectral envelope, excite with noise only) -> a true whisper that still articulates."""
    import pyworld as pw
    x = D.pad(x, len(x)).astype(np.float64); f0, t = pw.harvest(x, D.SR, f0_floor=40, f0_ceil=420, frame_period=5); sp = pw.cheaptrick(x, f0, t, D.SR)
    e = np.zeros_like(f0); y = pw.synthesize(e, sp, np.ones_like(sp), D.SR, 5.0); y = D.highshelf(D.peq(D.hp(y, 300), 2200, 4, .7), 4500, 5); return D.pad(y, len(x))
def pan(x, p): a = (p + 1) * np.pi / 4; return np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.4142

def narrator(x, i):
    x = D.hp(x, 65); x = D.lowshelf(x, 190, 3.2); x = D.peq(x, 330, -1.5, 1.2); x = D.peq(x, 3300, -1.8, 1.0); x = D.peq(x, 5600, 1.2, .9); x = D.highshelf(x, 9000, -2); x = D.deess(D.comp(x, -24, 2.4), 5000, -21, .6); x = D.sat(x, 5)
    d = pan(x, 0); air = D.conv(D.hp(x, 180), D.make_ir(**D.STONE)); hall = D.conv(D.lp(D.hp(x, 160), 5000), D.make_ir(**D.HALL)); return D.mix((d, 0, 0), (air, -21, 0), (hall, -13.5, 0))

def oldren(x, i):
    x = D.hp(x, 95); m = n(.0019); c = x.copy()
    for k in range(1, 7): c[m * k:] += x[:-m * k] * (.42 ** k) * (1 if k % 2 else -1)          # helmet cavity
    y = .62 * x + .38 * c; y = D.peq(y, 410, 3.4, 2.2); y = D.peq(y, 1180, 3.2, 2.6); y = D.peq(y, 2350, 2.2, 3.0); y = D.peq(y, 760, -2.2, 1.5); y = D.lp(y, 7200, 2); y = D.comp(y, -23, 2.6); y = D.sat(y, 7, .05)
    ring = D.bp(y, 380, 460, 2) + .8 * D.bp(y, 1080, 1300, 2); d = pan(y, 0); w = D.conv(D.hp(y, 200), D.make_ir(**D.YARD)); return D.mix((d, 0, 0), (pan(ring, 0), -13, .004), (w, -12.5, 0), (D.conv(D.hp(y, 250), D.make_ir(**D.HALL)), -25, 0))

def valzein(x, dbl, whi, i):
    hot = i in PHASE2; dying = i in DYING; L = len(x); dbl = D.pad(dbl, L); whi = D.pad(whi, L)
    if dying or i == 'b20': x = D.wow(x, 10, 1.0, 5, trem=16 if dying else 0); dbl = D.wow(dbl, 14, 1.3, 6, trem=14 if dying else 0)
    else: x = D.wow(x, 9 if not hot else 16, 1.6, 5); dbl = D.wow(dbl, 14, 1.8, 6)
    sub = D.pad(D.rubber(D.lp(x, 1800), -12, 1, 'shifted'), L); sub = D.lp(D.hp(sub, 32), 700); sub *= np.sqrt((x ** 2).mean() / ((sub ** 2).mean() + 1e-12))
    x = D.hp(x, 48); x = D.lowshelf(x, 130, 2.5); x = D.peq(x, 420, -1.5, 1.0); x = D.peq(x, 2600, 2.4, .8); x = D.highshelf(x, 6500, 2.5)
    whi = D.hp(whi, 700); whi *= np.sqrt((x ** 2).mean() / ((whi ** 2).mean() + 1e-12))
    if hot:
        rough = 1 + .85 * np.clip(D.lp(D.noise(L, 21), 62, 2) * 6, -1, 1); g = D.sat(D.hp(x, 180) * rough, 20, .12); g = D.lp(D.peq(g, 2300, 4, .8), 6200); g *= np.sqrt((x ** 2).mean() / ((g ** 2).mean() + 1e-12))
        core = D.mix((x, 0, 0), (g, -7.5 if i != 'b16' else -11, 0)); core = D.sat(D.comp(core, -25, 3), 13, .08); lay = [(pan(core, 0), 0, 0), (pan(dbl, -.55), -10, .012), (pan(dbl, .55), -11, .021), (pan(sub, 0), -9.5, 0), (pan(whi, -.7), -19, 0), (pan(whi, .7), -19, .016)]
        ir, wet = (D.NAVE, -11.5)
    else:
        core = D.sat(D.comp(x, -23, 2.4), 6, .04); lay = [(pan(core, 0), 0, 0), (pan(dbl, -.6), -9.5, .013), (pan(dbl, .6), -10.5, .023), (pan(sub, 0), -11.5 if not dying else -14, 0), (pan(whi, -.75), -15 if not dying else -12, 0), (pan(whi, .75), -15 if not dying else -12, .018)]
        ir, wet = (D.HALL, -9.0 if not dying else -6.5)
    d = D.deess(D.mix(*lay)); send = D.lp(D.hp(d, 140), 7000); w = D.conv(send, D.make_ir(**ir)); lay = [(d, 0, 0), (w, wet, 0)]
    if i not in BARK and not hot:           # reversed hall swelling into the first word: he is already in the room
        k = n(.8); rv = D.conv(send[:k][::-1], D.make_ir(rt=(.9, .8, .4), dur=.7, pre=0, early=0., n_early=2, seed=31, attack=.004))[::-1]; off = len(rv) - k; y = np.zeros((off + len(d), 2)); y[:len(rv)] = rv; lay = [(q, g, off / D.SR) for q, g, _ in lay] + [(y, -15, 0)]
        return D.mix(*lay), off / D.SR
    return D.mix(*lay)

def cantor(x, dbl, whi, i):
    L = len(x); x = D.wow(whisperise(x), 10, 1.5, 3); whi = D.pad(D.hp(whi, 900), L); x += whi * np.sqrt((x ** 2).mean() / ((whi ** 2).mean() + 1e-12)) * .35; dbl = whisperise(dbl); dbl = D.pad(dbl, L); dbl *= np.sqrt((x ** 2).mean() / ((dbl ** 2).mean() + 1e-12)); low = D.pad(D.vari(D.rubber(x, 0, 1.0 / D.st(-5), 'preserved'), -5), L)
    x = D.peq(D.hp(x, 150), 3600, 2.5, .8); x = D.comp(x, -24, 3); d = D.mix((pan(x, -.25), 0, 0), (pan(D.hp(dbl, 300), .6), -5, .017), (pan(D.hp(dbl, 300), -.8), -9, .031), (pan(D.lp(low, 2600), 0), -9, .006)); d = D.sat(d, 4)
    return D.mix((d, 0, 0), (D.conv(D.hp(d, 250), D.make_ir(**D.STONE)), -11, 0), (D.conv(D.hp(d, 400), D.make_ir(**D.HALL)), -17, 0))

def run(l):
    i, who = l['id'], l['s']; rd = lambda k: sf.read(f'{DRY}/{i}_{k}.wav')[0]; J = json.load(open(f'{DRY}/{i}.json', encoding='utf8')); x = rd('main'); sp = J['groups']; off = 0.0; seed = sum(map(ord, i))
    x = np.r_[x, np.zeros(n(.05))]
    if who == 'narrator': y = narrator(add_breaths(D.wow(x, 8, 1.2, seed), sp, 1.05, -24, 0, seed), i)
    elif who == 'oldren': y = oldren(add_breaths(D.wow(x, 10, 1.4, seed, trem=9 if i == 's06' else 0), sp, 1.15, -13, .5, seed), i)
    elif who == 'valzein': y = valzein(add_breaths(x, sp, 1.45, -13 if i in PHASE2 else -16, .8, seed), rd('double'), whisperise(rd('main')), i)
    else: y = cantor(x, rd('double'), rd('whisper'), i)
    if isinstance(y, tuple): y, off = y
    first = sp[0][0]; br = sp[0][2]; start = max(0, first - ((.34 + .3 * br + .05) if br else .04)) if i not in BARK else first - .025; start += off; start = max(0, start - (off if off else 0))
    y = y[n(start):]; s0 = first + off - start; s1 = sp[-1][1] + off - start
    y = D.hp(y, 28); e = np.abs(y).max(1); e = np.sqrt(D.sg.lfilter([.0008], [1, -.9992], e ** 2)); k = np.where(e > e.max() * db(-46))[0][-1]; y = y[:min(len(y), k + n(.12))]; tl = min(n(.9 if i not in BARK else .5), len(y) - n(s1))
    y = D.fade(y, .004, tl / D.SR); t = TARGET.get(i, -18.0)
    for _ in range(3): y = y * db(t - D.lufs(y)); y = D.limit(y, -1.5)
    D.save_ogg(f'{V}/{i}.ogg', y, 6)
    return dict(file=f'{i}.ogg', dur=round(len(y) / D.SR, 3), speech=[round(s0, 3), round(s1, 3)], speaker=who, jp=l['jp'], en=l['en']), D.lufs(y), 20 * np.log10(np.abs(y).max())

if __name__ == '__main__':
    J = json.load(open(ROOT + '/docs/SCRIPT.json', encoding='utf8')); want = sys.argv[1:]; os.makedirs(V, exist_ok=True); P = V + '/voice.json'; out = json.load(open(P, encoding='utf8')) if os.path.exists(P) else {}
    for l in J['lines']:
        if want and l['id'] not in want: continue
        out[l['id']], lu, pk = run(l); print(l['id'], out[l['id']]['dur'], out[l['id']]['speech'], f'{lu:.1f} LUFS peak {pk:.1f}', flush=True)
    for k in out: out[k].pop('gain', None); out[k].update({'gain': GAIN[k]} if k in GAIN else {}); out[k].pop('under', None); out[k].update({'under': UNDER[k]} if k in UNDER else {})
    json.dump(out, open(P, 'w', encoding='utf8'), ensure_ascii=False, indent=1)
