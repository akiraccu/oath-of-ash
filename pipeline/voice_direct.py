"""OATH OF ASH - performance direction for every spoken line (docs/SCRIPT.json) and its dry synthesis.
Needs a VOICEVOX 0.26 engine on 127.0.0.1:50021.   python voice_direct.py [id ...]
Every line is written by hand in accented kana (AquesTalk notation: ' = pitch fall, / = phrase, _ = devoiced), split into
breath groups; each group has its own style, tempo, pitch, range, decay and the silence that follows it.
Reading decisions: 灯 = ともしび everywhere (clearer to the ear than ひ = fire/sun), 熾天使 = してんし, 下 = もと (n02),
燻る = くすぶる, 貴様 = きさま, 還る = かえる, 堕とす = おとす."""
import sys, os, json, copy, urllib.request, urllib.parse, io, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfx_dsp as D
B = 'http://127.0.0.1:50021'

def G(k, sp=1.0, st=0.0, it=1.0, dec=0.0, vol=1.0, post=.35, fin=1.0, fall=0.0, sty=None, br=0.0, head=1.0, em=None, on=None, cv=None):
    """k kana | sp speed | st semitones | it intonation range x | dec semitone drift over the group | post silence after (s)
    fin last-mora length x | fall semitones the last mora sinks | sty style id | br audible breath before (0..1)
    head first-mora length x (weight on the attack) | em {mora: (semis, length x)} | on fade-in seconds (swallowed attack)
    cv explicit contour for shouts: semitones per mora around the style's mean, replaces the predicted accent"""
    return dict(k=k, sp=sp, st=st, it=it, dec=dec, vol=vol, post=post, fin=fin, fall=fall, sty=sty, br=br, head=head, em=em or {}, on=on, cv=cv)

HIMARI, SOURIN = 14, 53
R_N, R_HOT, R_SULK, R_SOFT, R_SAD, R_WHIS = 13, 81, 82, 84, 85, 86     # Aoyama Ryusei styles
MITAMA_W = 125
HOT = {'b04', 'b05', 'b10', 'b11', 'b12', 'b14', 'b15'}

# role: base style, resample ratio in semitones (pitch AND formants, artefact free: spoken faster, slowed down again)
ROLE = dict(narrator=dict(sty=HIMARI, vari=-2.4), oldren=dict(sty=SOURIN, vari=-1.9, it=.68), valzein=dict(sty=R_SOFT, vari=-3.6), cantor=dict(sty=R_SULK, vari=1.0))

L = {
 # ---- NARRATOR : unhurried, low, every image gets its own breath -------------------------------------------------------
 'n01': [G("カ'ツテ", .80, -.6, .9, post=.62, fin=1.35), G("テ'ンニワ", .78, -.2, 1.0, post=1.15, fin=1.45, fall=-.6),
         G("トモシビガ'/ア'ッタ", .80, -1.0, .95, dec=-1.0, vol=.94, post=0, fin=1.35, fall=-1.0)],
 'n02': [G("シテ'ンシ/ヴァルゼ'インガ/マモ'リシ", .88, -.2, 1.05, post=.38, fin=1.25), G("ゲ'ンショノ/トモシビ'", .80, -.4, 1.05, post=.95, fin=1.35, fall=-.5),
         G("_ヒトワ'", .84, -.6, .9, post=.22, fin=1.2), G("ソノ'/ヌクモリノ'/モト'ニ/ウマレ'", .88, -.4, 1.0, post=.55, fin=1.25), G("ソノ'/モト'ニ", .82, -1.0, .9, post=.30, fin=1.2),
         G("シンダ'", .80, -1.0, 1.05, dec=-.8, vol=1.06, post=0, fin=1.4, fall=-1.0, head=1.1)],
 'n03': [G("ダ'ガ", .80, -.4, 1.0, post=.55, fin=1.3), G("ナ'ガキ/コドクワ'", .84, -.3, 1.05, post=.28, fin=1.2), G("テ'ンシオ/ムシバ'ンダ", .84, -.8, 1.05, dec=-.8, post=.95, fin=1.3, fall=-.8),
         G("ヴァルゼ'インワ", .84, .0, 1.05, post=.25, fin=1.15), G("トモシビオ'/クライ'", .80, .2, 1.1, post=1.20, fin=1.5), G("ソ'ラワ", .76, -.4, 1.0, post=.55, fin=1.3),
         G("モエオ'チタ", .74, -1.4, .95, dec=-1.2, vol=.92, post=0, fin=1.4, fall=-1.2)],
 'n04': [G("ノコサ'レタノワ", .84, -.4, 1.0, post=.60, fin=1.2), G("ハイ'", .72, -1.8, .7, post=1.25, fin=1.5, fall=-1.0), G("ソシテ'", .84, -.6, .9, post=.40, fin=1.2),
         G("ネムル'/コト'オ/ユルサレ'ヌ", .84, -.2, 1.05, post=.26, fin=1.2), G("シ'シャタチ", .78, -1.0, 1.0, dec=-1.0, vol=.92, post=0, fin=1.35, fall=-1.0)],
 'n05': [G("カネワ'", .82, -.2, 1.0, post=.32, fin=1.25), G("モ'オ/ナラヌ'", .80, -.8, .95, dec=-.6, post=.95, fin=1.35, fall=-.8), G("イノリ'オ/_キク'/モノ'モ", .84, -.3, 1.05, post=.45, fin=1.25),
         G("モ'オ/イナイ'", .76, -1.5, .85, dec=-1.0, vol=.9, post=0, fin=1.4, fall=-1.0)],
 'n06': [G("ソレデ'モ", .78, -.3, 1.0, post=1.10, fin=1.45), G("ハイノ'/ソコデ'", .84, -.6, .95, post=.42, fin=1.2), G("_ヒト'ツノ/_チカイガ'", .82, .4, 1.1, post=.45, fin=1.25),
         G("マ'ダ", .76, .6, 1.1, post=.26, fin=1.25), G("_クスブ'ッテ/イル'", .78, -.6, 1.05, dec=-.8, post=0, fin=1.35, fall=-.8)],
 'n07': [G("オキ'ヨ", .76, 1.0, 1.15, vol=1.05, post=.62, fin=1.4, head=1.3), G("チカイノ'/キ'シヨ", .84, .3, 1.1, post=1.35, fin=1.4, fall=-.4), G("テ'ンオ", .74, -.2, 1.1, post=.50, fin=1.35),
         G("オト'スノダ", .72, -1.0, 1.15, dec=-1.2, vol=1.05, post=0, fin=1.35, fall=-1.4)],
 # ---- OLDREN : rusty, dry, kind underneath ----------------------------------------------------------------------------
 's01': [G("ホ'オ", .72, -1.5, .75, dec=-1.6, vol=.85, post=.75, fin=1.5, fall=-1.2, br=.6), G("マ'ダ", .82, -.8, .9, post=.18, fin=1.15), G("ハイニ'/カエラ'ヌ/モノ'ガ", .88, -.8, .85, post=.42, fin=1.25),
         G("イタ'カ", .78, -1.6, .8, dec=-1.0, vol=.92, post=0, fin=1.4, fall=-.8)],
 's02': [G("アノ'/ダイセ'エドオオ/ミ'ロ", .88, -.6, .9, dec=-.8, post=.85, fin=1.25), G("ヤ'ツワ", .84, -.6, .9, post=.22, fin=1.2), G("イ'マモ/アソコデ'", .86, -.8, .85, post=.40, fin=1.2),
         G("クラッタ'/トモシビオ'/ダイテ'", .84, -.4, .95, post=.50, fin=1.3), G("ナイテ'/イル'", .74, -2.0, .75, dec=-1.0, vol=.88, post=0, fin=1.4, fall=-1.0)],
 's03': [G("ワスレル'ナ", .84, -.2, .95, vol=1.05, post=.42, fin=1.15), G("_チカイノ'/キ'シ", .82, -.9, .85, post=.85, fin=1.25), G("ヤ'ツノ/ツバサガ'/ヒロガッタ'ラ", .90, -.2, 1.0, post=.95, fin=1.4),
         G("シリゾ'クナ", .84, .2, 1.05, vol=1.12, post=.60, fin=1.1), G("マ'エエ", .86, .6, 1.1, vol=1.12, post=.16, fin=1.1), G("コロガレ'", .84, -.4, 1.0, dec=-1.2, vol=1.08, post=0, fin=1.1, fall=-.8)],
 's04': [G("イ'キテ/モド'レトワ", .86, -.6, .85, post=.18, fin=1.1), G("イワン'", .80, -1.6, .8, dec=-.8, post=1.00, fin=1.25), G("ダ'ガ", .76, -.8, .9, post=1.15, fin=1.4), G("トモシビオ'", .78, -.5, .95, post=.45, fin=1.35, br=.5),
         G("タノ'ム", .72, -1.4, .95, dec=-1.0, vol=.95, post=0, fin=1.3, fall=-1.0)],
 's05': [G("イケ'", .80, -.2, .9, vol=1.05, post=.85, fin=1.15), G("シ'シャニ", .84, -.8, .85, post=.32, fin=1.2), G("ナガバ'ナシワ", .86, -.7, .9, post=.14, fin=1.1), G("ニアワ'ン", .80, -1.1, .95, dec=-1.0, vol=1.0, head=1.25, post=0, fin=1.3, fall=-.8)],
 's06': [G("アタタカ'イナ", .70, -1.0, .8, dec=-1.2, vol=.82, post=1.15, fin=1.5, fall=-.8, br=.9, on=.05), G("ア'ア", .62, -1.4, .7, dec=-1.5, vol=.72, post=.95, fin=1.6, fall=-1.0, br=.6, on=.08),
         G("コレガ'", .74, -.8, .85, vol=.82, post=.55, fin=1.4), G("ア'サカ", .64, -1.6, .9, dec=-1.6, vol=.74, post=0, fin=1.7, fall=-1.2)],
 # ---- VALZEIN phase 1 : grieving, enormous, almost gentle ----------------------------------------------------------------
 'b01': [G("マ'ダ", .70, -.6, .9, post=.75, fin=1.4, sty=R_SAD, br=.8), G("イノ'ル/モノ'ガ", .76, -.4, 1.0, post=.35, fin=1.3, sty=R_SAD), G("イル'ノカ", .70, -1.2, .95, dec=-1.0, post=0, fin=1.4, fall=-.8, sty=R_SAD)],
 'b02': [G("コノ'/トモシビワ'", .76, -.2, 1.05, post=.45, fin=1.3, sty=R_N), G("ダ'レニモ", .74, .3, 1.15, vol=1.05, post=.25, fin=1.15, sty=R_N), G("ワタサヌ'", .72, -.8, 1.0, dec=-1.0, vol=1.08, post=1.30, fin=1.25, fall=-1.0, sty=R_N),
         G("ワタシワ'", .74, -.4, .95, vol=.92, post=.45, fin=1.3, sty=R_SAD, br=.6), G("モ'オ", .72, -.2, 1.0, vol=.92, post=.28, fin=1.3, sty=R_SAD), G("_ヒト'リニワ", .72, -.2, 1.05, vol=.92, post=.32, fin=1.25, sty=R_SAD),
         G("モドラ'ヌ", .68, -1.0, 1.0, dec=-1.2, vol=.88, post=0, fin=1.45, fall=-1.0, sty=R_SAD)],
 'b03': [G("ヒザマズ'ケ", .72, .4, 1.25, vol=1.1, post=.65, fin=1.3, head=1.35, sty=R_N, em={0: (.8, 1.0)}), G("ハイノ'/コヨ'", .68, -1.0, 1.0, dec=-1.4, post=0, fin=1.45, fall=-1.0, sty=R_N)],
 # ---- phase 2 : burning alive ---------------------------------------------------------------------------------------------
 'b04': [G("アア'ア", .66, .6, 1.0, vol=.92, post=.70, fin=1.7, sty=R_SAD, br=1.0, on=.05, cv=[-1.0, 1.8, -2.2]),
         G("アツ'イイ", .76, 1.5, vol=1.05, post=.85, fin=1.5, sty=R_HOT, br=.8, cv=[0, 5.5, 4.5, -1.5]), G("マ'ダ", .78, 1.6, 1.2, post=.28, fin=1.2, sty=R_HOT),
         G("モエテ'/イル'ノカ", .84, 2.2, 1.2, vol=1.08, post=.60, fin=1.35, head=1.15, sty=R_HOT, br=.6, em={5: (2.6, 1.0)}),
         G("ワタシワア'", .74, 1.5, vol=1.2, post=0, fin=2.3, sty=R_HOT, cv=[.5, 3, 4, 6.2, 7.5])],
 'b05': [G("ナ'ラバ", .88, 1.6, 1.25, vol=1.0, post=.24, fin=1.2, head=1.2, sty=R_HOT, br=.9, em={2: (1.2, 1.0)}), G("トモニ'", .88, 2.4, 1.2, vol=1.08, post=.03, fin=1.05, sty=R_HOT),
         G("オチヨ'オオ", .84, 1.5, vol=1.2, post=.62, fin=1.4, sty=R_HOT, cv=[1, 4, 7, 6, 1.0], em={2: (0, 1.25), 3: (0, 1.2)}),
         G("テ'ンモオ", .94, 1.5, vol=1.12, post=.34, fin=1.15, head=1.15, sty=R_HOT, cv=[5, 3.5, 5, 1.5]), G("ハイモオ'", .94, 1.5, vol=1.17, post=.34, fin=1.15, sty=R_HOT, cv=[3, 5, 6.2, 2.5]),
         G("キ'サマモオ", .80, 1.5, vol=1.3, post=0, fin=2.0, head=1.2, sty=R_HOT, br=.5, cv=[6, 8, 7, 8, 1.5], em={1: (0, 1.2), 3: (0, 1.3)})],
 'b10': [G("チレエ'", .86, 2.0, vol=1.25, post=0, fin=1.6, head=1.3, sty=R_HOT, cv=[5, 8, 0], em={1: (0, 1.45)})],
 'b11': [G("ニガサ'ヌウ", .88, 1.5, vol=1.2, post=0, fin=1.4, head=1.5, sty=R_HOT, cv=[3.5, 5.5, 7.5, 5.5, -1], em={2: (0, 1.3), 3: (0, 1.15)})],
 'b12': [G("オチ'ロオ", .88, 1.5, vol=1.25, post=0, fin=1.6, sty=R_HOT, cv=[2, 8, 6.5, -1], em={1: (0, 1.3), 2: (0, 1.2)})],
 'b13': [G("オソイ'", .74, -.8, .85, dec=-1.4, vol=1.0, post=0, fin=1.3, fall=-1.0, sty=R_SULK)],
 'b14': [G("ハイト'", .94, 1.5, vol=1.12, post=.02, fin=1.0, head=1.2, sty=R_HOT, cv=[1.5, 4, 4]), G("ナ'レエ", .82, 1.5, vol=1.28, post=0, fin=1.7, head=1.25, sty=R_HOT, cv=[8, 7, -.5], em={1: (0, 1.3)})],
 'b15': [G("オワリダア'", .90, 1.5, vol=1.22, post=0, fin=1.6, head=1.3, sty=R_HOT, cv=[1, 5, 5.5, 7.5, 0], em={3: (0, 1.4)})],
 'b16': [G("イエ'ルナ", .78, .2, 1.15, vol=1.08, post=.60, fin=1.2, sty=R_SULK), G("クルシミガ'", .78, -.4, 1.05, post=.32, fin=1.25, sty=R_SULK), G("ナガビ'ク/ダケダ'", .76, -.9, 1.1, dec=-1.0, post=0, fin=1.35, fall=-.8, sty=R_SULK)],
 'b20': [G("ネムレ'", .66, -.8, .9, dec=-1.0, post=1.30, fin=1.5, fall=-1.0, sty=R_SOFT), G("ウラヤマシ'イ", .70, -.4, 1.05, vol=.95, post=.22, fin=1.25, sty=R_SAD, br=.6), G("コト'ダ", .64, -1.6, .85, dec=-1.2, vol=.86, post=0, fin=1.5, fall=-1.0, sty=R_SAD)],
 'b30': [G("トモシビガ'", .66, -.4, 1.05, vol=.86, post=1.15, fin=1.7, fall=-.4, sty=R_SAD, br=1.0, on=.02, head=1.2), G("カ'エッテ", .62, -.2, 1.0, vol=.80, post=.35, fin=1.3, sty=R_SAD), G("イク'", .54, -1.6, .8, dec=-1.4, vol=.68, post=0, fin=2.2, fall=-1.4, sty=R_SAD)],
 'b31': [G("チカイノ'/キ'シヨ", .72, -.6, 1.0, vol=.88, post=1.10, fin=1.5, fall=-.6, sty=R_SAD, br=.8, head=1.15), G("ソ'ラワ", .62, -.2, 1.0, vol=.84, post=.95, fin=1.6, sty=R_SAD, br=.5), G("マ'ダ", .64, .2, 1.0, vol=.82, post=.45, fin=1.35, sty=R_SAD),
         G("ソコニ'/ア'ルカ", .60, .4, 1.0, vol=.76, post=0, fin=2.0, fall=2.2, sty=R_SAD)],
 # ---- EPILOGUE : same narrator, lighter ------------------------------------------------------------------------------------
 'e01': [G("トモシビワ'", .78, -.2, 1.0, post=.60, fin=1.35), G("テ'ンエト", .80, .2, 1.05, post=.32, fin=1.2), G("カ'エッタ", .74, -.8, 1.0, dec=-1.0, post=0, fin=1.45, fall=-.8)],
 'e02': [G("ナモナ'キ/キ'シノ", .82, -.4, 1.0, post=.20, fin=1.2), G("_チカイオ'", .80, -.2, 1.0, post=.55, fin=1.3), G("シル'/モノ'ワ", .80, -.6, .95, post=.35, fin=1.25), G("イナイ'", .72, -1.6, .8, dec=-1.0, vol=.9, post=0, fin=1.45, fall=-1.0)],
 'e03': [G("ダ'ガ", .80, .0, 1.05, post=.35, fin=1.25), G("ソノ'/ア'サ", .78, .2, 1.05, post=.65, fin=1.35), G("ハイノ'/_シタカラ'", .80, -.2, 1.0, post=1.10, fin=1.4), G("_ヒト'ツノ/ハナ'ガ", .76, .8, 1.15, post=.65, fin=1.4),
         G("サイタ'", .68, -.6, .95, dec=-.6, vol=.92, post=0, fin=1.55, fall=-.6)],
 # ---- CANTOR ----------------------------------------------------------------------------------------------------------------
 'k01': [G("ネムレヌ'/ノナラ'", .84, 0, 1.1, post=.75, fin=1.35), G("コ'イイ", .70, -.6, 1.1, dec=-1.0, vol=1.05, post=0, fin=1.5, fall=-1.5)],
 'k02': [G("ハイニ'", .84, 0, 1.05, vol=1.1, post=.65, fin=1.5, head=1.2), G("カ'エレエ", .76, -.4, 1.2, dec=-1.0, vol=1.05, post=0, fin=1.5, fall=-1.5)],
}

def post(p, body=None):
    r = urllib.request.Request(B + p, data=json.dumps(body).encode() if body is not None else b'', headers={'Content-Type': 'application/json'})
    return urllib.request.urlopen(r, timeout=180).read()

# voiced / nasal consonants drown first in a lowered, reverberant voice: hold them a little longer
VC = dict(b=1.28, d=1.28, g=1.5, r=1.38, z=1.18, j=1.15, n=1.2, m=1.2, by=1.25, gy=1.2, ry=1.3, ch=.72, ts=.85, k=1.1, t=1.1)      # affricates the other way: a long 'ch' is heard as 'sh'
_ap = {}
def phrases(kana, sty):
    if (kana, sty) not in _ap: _ap[kana, sty] = json.loads(post(f'/accent_phrases?text={urllib.parse.quote(kana)}&speaker={sty}&is_kana=true'))
    return copy.deepcopy(_ap[kana, sty])

def group(g, base, ratio, dst=0.0, sty=None, seed=0, rit=1.0):
    """Dry audio of one breath group (after varispeed), plus [(mora, start, end)]."""
    s = sty or g['sty'] or base; ap = phrases(g['k'], g['sty'] or base); M = [m for a in ap for m in a['moras']]; r = np.random.default_rng(seed + 7)
    p = np.array([m['pitch'] for m in M]); v = p > 0; mu = p[v].mean() if v.any() else 0; N = len(M); x = np.linspace(0, 1, N) if N > 1 else np.array([1.0]); semi = np.log(2) / 12
    q = mu + (p - mu) * g['it'] * rit + semi * (g['st'] + dst + g['dec'] * (x - .3) + r.normal(0, .12, N)); q[-1] += semi * g['fall']
    if N > 1: q[-2] += semi * g['fall'] * .35
    if g['cv']: assert len(g['cv']) == N, (g['k'], N); q = mu + semi * (np.array(g['cv']) + g['st'] + dst + r.normal(0, .15, N))
    for i, m in enumerate(M):
        k = 1 / g['sp']; k = k * g['fin'] if i == N - 1 else k * (1 + (g['fin'] - 1) * .25) if i == N - 2 else k; k *= g['head'] if i == 0 else 1
        if i in g['em']: q[i] += semi * g['em'][i][0]; k *= g['em'][i][1]
        k *= ratio * r.uniform(.96, 1.05); m['vowel_length'] *= k
        if m['consonant_length'] is not None: m['consonant_length'] *= ratio * (1.12 if (g['sty'] == R_HOT) else 1.0) * (1 + (k / ratio - 1) * .45) * (VC.get(m['consonant'], 1.0)) * (1.14 if i == 0 and m['consonant'] not in ('ch', 'ts') else 1.0)
        m['pitch'] = float(q[i]) if v[i] else 0.0
    qy = dict(accent_phrases=ap, speedScale=1, pitchScale=0, intonationScale=1, volumeScale=1, prePhonemeLength=.12, postPhonemeLength=.16, pauseLength=None, pauseLengthScale=1, outputSamplingRate=48000, outputStereo=False)
    w, sr = sf.read(io.BytesIO(post(f'/synthesis?speaker={s}', qy))); w = np.asarray(w, float); t = .12; tm = []
    for m in M: d = (m['consonant_length'] or 0) + m['vowel_length']; tm.append([m['text'], t / ratio, (t + d) / ratio]); t += d
    return w, tm

def render(lid, role, dst=0.0, sty=None, seed=0):
    """-> dry mono line, mora timings, group spans. `sty` overrides every style (used for the whisper shadow layer)."""
    R = dict(ROLE[role]); R['vari'] += .7 if lid in HOT else 0; ratio = D.st(R['vari']); out = np.zeros(D.n(30)); T = []; spans = []; cur = .25
    for i, g in enumerate(L[lid]):
        w, tm = group(g, R['sty'], ratio, dst, sty, seed * 31 + i, R.get('it', 1.0)); w = D.vari(w, R['vari']) * g['vol']; lead = tm[0][1]
        if g['on']: k = D.n(g['on']); j = D.n(lead); w[:j + k] *= np.r_[np.zeros(j), np.linspace(0, 1, k) ** 1.5]
        t0 = cur - lead; a = max(0, D.n(t0)); w = D.fade(w, .01, .04); out[a:a + len(w)] += w
        spans.append([cur, t0 + tm[-1][2], g['br']]); T += [[m, t0 + p, t0 + q] for m, p, q in tm]; cur = t0 + tm[-1][2] + g['post']
    return out[:D.n(cur + .22)], T, spans

if __name__ == '__main__':
    J = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../docs/SCRIPT.json'), encoding='utf8')); want = sys.argv[1:]; O = D.OUT + '/dry'; os.makedirs(O, exist_ok=True)
    assert set(L) == {l['id'] for l in J['lines']}, 'script / direction mismatch'
    for l in J['lines']:
        if want and l['id'] not in want: continue
        y, T, S = render(l['id'], l['s']); lay = {'main': y}
        if l['s'] == 'valzein': lay['double'] = render(l['id'], l['s'], dst=-.22, seed=3)[0]; lay['whisper'] = render(l['id'], l['s'], sty=R_WHIS)[0]
        if l['s'] == 'cantor': lay['double'] = render(l['id'], l['s'], dst=.3, sty=MITAMA_W, seed=5)[0]; lay['whisper'] = render(l['id'], l['s'], sty=R_WHIS)[0]
        for k, w in lay.items(): sf.write(f'{O}/{l["id"]}_{k}.wav', w.astype(np.float32), D.SR, subtype='FLOAT')
        json.dump(dict(moras=T, groups=S), open(f'{O}/{l["id"]}.json', 'w', encoding='utf8'), ensure_ascii=False); print(l['id'], l['s'], f'{len(y)/D.SR:.2f}s', 'peak', round(float(np.abs(y).max()), 3), flush=True)
