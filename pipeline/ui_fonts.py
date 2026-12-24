"""Builds game/ui/fonts from the google/fonts downloads (SCRATCH/dl/ui_fonts): static instances, overlaps removed (needed for MSDF), subsets.
Japanese: kana, punctuation, JIS level 1 kanji and every character found in docs/SCRIPT.json and game/**/*.gd|json, so later text changes do not produce boxes."""
import sys, os, re, glob
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools import subset
S = sys.argv[1]; H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); OUT = f'{H}/game/ui/fonts'; os.makedirs(OUT, exist_ok=True)
LAT = set(range(0x20, 0x7f)) | set(range(0xa0, 0x180)) | {0x2010, 0x2011, 0x2012, 0x2013, 0x2014, 0x2018, 0x2019, 0x201a, 0x201c, 0x201d, 0x201e, 0x2020, 0x2022, 0x2026, 0x2032, 0x2039, 0x203a, 0x2212, 0x00d7, 0x2192, 0x2190}
used = set()
for f in glob.glob(f'{H}/docs/SCRIPT.json') + glob.glob(f'{H}/game/**/*.gd', recursive=True) + glob.glob(f'{H}/game/**/*.json', recursive=True):
    if os.path.getsize(f) < 3e6: used |= {ord(c) for c in open(f, encoding='utf-8', errors='ignore').read() if ord(c) > 0x2e7f}
jis = {ord(bytes([a, b]).decode('euc_jp')) for a in range(0xb0, 0xd0) for b in range(0xa1, 0xff) if not (a == 0xcf and b > 0xd3)}
extra = {ord(c) for c in '灰誓熾翼燻羨跪堕殻餞贖冥魂禱祷燼煤蝕聖骸墓守剣盾鎧釁妖霧炎焔喰還死遺棺榾梢鴉'}
kana = set(range(0x3000, 0x3100)) | set(range(0xff01, 0xff5f)) | {0x30fb, 0x2015, 0x2025, 0x2026, 0x2500, 0x25c6, 0x25c7}
JP = LAT | kana | jis | extra | used
def sub(font, uni, feats, out):
    o = subset.Options(); o.layout_features = feats; o.name_IDs = [0, 1, 2, 3, 4, 5, 6, 13, 14]; o.hinting = False; o.notdef_outline = True; o.drop_tables += ['DSIG', 'STAT', 'MATH', 'meta']
    s = subset.Subsetter(o); s.populate(unicodes=uni); s.subset(font); font.save(f'{OUT}/{out}'); print(out, os.path.getsize(f'{OUT}/{out}'), len(font.getGlyphOrder()))
def inst(src, w):
    f = instancer.instantiateVariableFont(TTFont(f'{S}/dl/ui_fonts/{src}'), {'wght': w}); return f
L = ['kern', 'liga', 'mark', 'mkmk', 'ccmp', 'locl', 'lnum', 'onum', 'smcp', 'c2sc', 'calt', 'case']
for src, w, out in (('cinzel_vf.ttf', 500, 'cz.ttf'), ('cinzel_vf.ttf', 700, 'cz_b.ttf'), ('ebg_vf.ttf', 480, 'gar.ttf'), ('ebgi_vf.ttf', 460, 'gar_i.ttf')):
    f = inst(src, w); sub(f, LAT, L, out); f = TTFont(f'{OUT}/{out}'); removeOverlaps(f); f.save(f'{OUT}/{out}')
have = TTFont(f'{S}/dl/ui_fonts/ship_m.ttf').getBestCmap(); print('missing in Shippori:', ''.join(chr(c) for c in sorted((used | extra) - set(have))))
sub(TTFont(f'{S}/dl/ui_fonts/ship_m.ttf'), JP, ['kern', 'palt', 'ccmp', 'locl'], 'jp.ttf')
titles = {ord(c) for c in '灰の誓い死熾天使陥落篝火誓炎燈灯奪還奪回残火点回収勝利誓約長剣墓守大妖刀夕霧翼ヴァルゼイン無名丘橋下街区大聖堂階段身廊・ー'} | kana | {c for c in used if c < 0x3400 or c > 0x4dff}
sub(TTFont(f'{S}/dl/ui_fonts/ship_b.ttf'), LAT | titles, ['kern', 'palt', 'ccmp'], 'jp_b.ttf')
