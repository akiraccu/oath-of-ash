"""The score of OATH OF ASH. Every piece is a function that fills a Band; run:  python pipeline/music_score.py title boss1 ...
Two motifs carry everything (D minor spelling):
  THE OATH     D A | Bb A | E | F      a vow (rising fifth), a sigh, a fall - and an ember that will not go out (E -> F, never home)
  THE SERAPH   A D | C# D | G | F      the same shape upside down: what the vow looks like from above, falling. They fit in counterpoint."""
import sys, os, json, time, re
import numpy as np
from music_band import *
from music_lib import *
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = ROOT+'/game/audio/music'; WIP = SCRATCH+'/out/music'

OATH_A = "D3:2 A3:1 | Bb3:2 A3:1 | E3:3 | F3:3"
OATH_A2 = "D3:2 A3:1 | C4:2 Bb3:1 | G3:3 | A3:3"
OATH_B = "=A3:2 E4:1 | F4:2 E4:1 | B3:3 | C4:3"
OATH_C = "Bb3:2 D4:1 | A3:2 F3:1 | E3:2 C#3:1 | D3:3"
OATH = ' | '.join((OATH_A, OATH_A2, OATH_B, OATH_C))
H_A, H_A2 = "Dm:3 Gm/D:3 Eh7/D:3 Dm:3", "Dm:3 F/C:3 Eb/Bb:3 A:3"
H_B, H_C = "Am:3 F/A:3 G/B:3 C:3", "Gm/Bb:3 Dm/A:3 A7:3 Dm:3"
LOW = dict(S=(57, 69), A=(53, 64), T=(48, 59), B=(38, 50))         # men and altos: the dark choir

def hum(b, m, t0, t1, d, g=0, inst='ped_q'):
    """organ pedal breath under everything"""
    sus(b.st('org'), inst, [N(t0, t1, m, 0, False)], b.cv(d), seed=b.k(), gain=g, soft=2.5, rel=1.5, rng_db=24, shelf=(300, 6), swell=0, drift=2, bow=1.2, scoop=0)
def swells(b, stem, inst, l, g=0, seat=None, soft=.4, **k):
    """independent hairpins: (beat0, beat1, pitch, peak[, position of peak 0..1])"""
    for q in l:
        a, e, m, p = q[:4]; x = q[4] if len(q) > 4 else .5; t0, t1 = float(b.T(a)), float(b.T(e)); f = lambda t, t0=t0, t1=t1, p=p, x=x: p*np.interp((t-t0)/(t1-t0), [0, x*.5, x, (1+x)/2, 1], [.12, .6, 1, .62, .08])
        sus(b.st(stem, seat), inst, [N(t0, t1, midi(m), 0, False)], f, seed=b.k(), gain=g, soft=(t1-t0)*soft, rel=(t1-t0)*.12, **{**dict(copies=2, det=7, spread=.6, late=.05, bow=.8, swell=0, rng_db=30, scoop=0), **k})

# ================================================================ TITLE
def title():
    T = Tempo(60, 120, [(0, 1.), (18, 1.), (64, 1.02), (80, 1.05), (88, .97), (100, .95), (120, .98)], total=122., sway=.045, per=12); b = Band(T, rt=7.2, dark=1.05, seed=11)
    # nave: men on an open fifth, organ breath, a bell somewhere far below the town
    b.choir('B', "D2:18", [(0, .30), (8, .46), (15, .40), (18, .30)], -3, 'u>o'); b.choir('T', "A2:9 A2:9", [(0, .16), (10, .42), (18, .34)], -4, 'u>o'); b.choir('T', "_:3 D3:15", [(3, .12), (11, .40), (18, .28)], -5, 'u')
    hum(b, 38, 0, T(120), [(0, .55), (60, .6), (84, .8), (110, .55), (120, .55)], -6); b.cb("D2:18", [(0, .22), (9, .36), (18, .26)], -4, soft=2.2)
    for bt, m, v in ((0, 'D3', .62), (9, 'D3', .40), (18, 'D3', .50), (42, 'A3', .42), (66, 'Bb3', .60), (90, 'D3', .55), (102, 'A3', .38), (108, 'D3', .55)): b.bell(bt, m, v, -5)
    swells(b, 'air', 'glass', [(5, 17, 'A5', .5), (30, 41, 'D6', .35), (100, 116, 'A5', .5)], -9, copies=1)
    # the Oath
    b.solo_vc(OATH, [(18, .46), (21, .60), (24, .66), (27, .48), (30, .56), (36, .60), (39, .72), (42, .54), (45, .62), (46, .84), (50, .66), (54, .74), (58, .66), (62, .52), (66, .3)], 3.5, start=18)
    # the dead answer with the same vow, upside down
    b.choir('T', "A3:2 D3:1 | C#3:2 D3:1 | G3:3 | F3:2.8", [(63, .3), (67, .62), (72, .56), (75, .66), (78, .4)], 0, 'u>o', start=66, onset=('d', '', 'n')); b.choir('B', "D2:3 A2:3 Bb2:3 A2:2.8", [(63, .2), (68, .5), (75, .56), (78, .4)], -2, 'u>o', start=66); b.choir('A', "F4:3 E4:3 D4:3 D4:1.5 C#4:1.3", [(66, .2), (70, .4), (75, .5), (78, .4)], -4, 'u>o', start=66)
    b.cb("D2:3 A1:3 Bb1:3 A1:3", [(66, .3), (74, .5), (78, .56)], -4, start=66); b.va("D4:3 C#4:3 D4:3 D4:1.5 C#4:1.5", [(66, .1), (72, .3), (78, .6)], -4, start=66, soft=.8); b.vc("A3:3 G3:3 G3:3 A3:3", [(66, .1), (72, .3), (78, .6)], -4, start=66, soft=.8)
    b.chorale(' '.join((H_A, H_A2, H_B, "Gm/Bb:3 Dm/A:3 A7:3")), [(18, .22), (28, .36), (36, .44), (42, .36), (46, .5), (54, .44), (60, .42), (63, .3)], -4.5, 18, 'u>o', ranges=LOW, gains=dict(S=-3), cast=dict(S='A'))
    b.pads(' '.join((H_A2, H_B, "Gm/Bb:3 Dm/A:3 A7:3")), [(30, .10), (38, .40), (42, .30), (47, .54), (54, .44), (59, .42), (63, .22)], -5, 30, ranges=dict(S=(62, 74), A=(57, 69), T=(50, 64), B=(41, 53)), soft=1.2, gains=dict(S=-3))
    b.cb("D2:12", [(18, .2), (30, .3)], -5, start=18, soft=1.5); b.cb("D2:3", [(63, .3), (66, .3)], -4, start=63)
    # the light it swore to: the motif an octave up, everything opens
    b.solo_vc("D4:2 A4:1 | Bb4:2 A4:1 | E4:3 | F4:3 | D4:2 A4:1 | C5:2 Bb4:1 | G4:3 | A4:3", [(78, .72), (82, .84), (87, .72), (90, .8), (94, 1.), (97, .86), (102, .5)], 3.5, start=78)
    h2 = "Bb:3 Gm:3 C:3 F:3 | Dm/F:3 F/A:3 Eb/G:3 A:3"
    b.pads(h2, [(78, .66), (84, .72), (90, .70), (94, .92), (98, .74), (102, .34)], -2, 78, ranges=dict(S=(65, 78), A=(60, 72), T=(53, 67), B=(43, 58)))
    b.chorale(h2, [(78, .50), (84, .66), (90, .62), (94, .90), (98, .70), (102, .30)], -2.5, 78, 'o>a')
    b.horns("_:12 A3:3 C4:3 Bb3:3 A3:3", [(90, .3), (94, .55), (102, .2)], -7, start=78, n=2, soft=.3)
    b.timp_roll(75, 79, 'Bb2', [(75, .05), (78, .5), (79, .1)], -7); b.cym(float(T(78)), 'swell', .42, -6)
    # home that is not home: two notes, then the bell
    b.chorale("Gm/Bb:3 Dm/A:3 | A7sus4:3 Dm:9", [(102, .36), (108, .34), (112, .34), (120, .2)], -4, 102, 'u>o', ranges=LOW, gains=dict(S=-3)); b.choir('B', "_:3 D2:6", [(108, .1), (115, .34), (120, .2)], -4, 'u', start=111)
    b.solo_vc("=E3:3 | F3:5", [(107, .46), (109, .6), (112, .5), (116, .16)], 2.5, start=108)
    b.cb("Bb1:3 A1:6 D2:9", [(102, .34), (110, .3), (120, .22)], -4, start=102, soft=.8)
    b.harp(stabs(T, "D2:3 A2:3 _:3 D3:3 A3:3", 108-3, vel=.42, dur=5), -4)
    return b, dict(target=-19.5, loop=True, bpm=60, bpb=3, eq=[(230, -1.5, .8), (3200, -1.2, .8)], thr=-21)

# ================================================================ OPENING - scored to n01..n07, one beat = one second
CUES = dict(n01=3.0, n02=9.5, n03=21.5, n04=36.5, n05=46.0, n06=54.0, n07=63.5, hit=73.5)            # seconds: start each voice file here
SPOT = [(0, 0), (3, 3.), (9.5, 9.5), (22.5, 21.5), (34.4, 33.1), (37, 36.2), (46.5, 45.6), (56, 53.6), (67, 63.5), (77.5, 73.5), (82, 78)]      # sketch time -> film time
def opening():
    T = Tempo(60, 82); T.s = np.interp(T.b, *zip(*SPOT)); T.s[T.b > 82] = 78+T.b[T.b > 82]-82; T.end = 78.; b = Band(T, rt=7.5, dark=1.05, seed=21); sec = lambda l: [(float(T(q[0])), *q[1:]) for q in l]
    b.bell(.6, 'D3', .5, -5); hum(b, 38, 1, float(T(62)), [(1, .3), (8, .55), (22, .6), (36, .35), (62, .3)], -5)
    b.choir('B', "D2:10.5", [(2.5, .08), (7, .36), (11, .30), (13, .1)], -4, 'u', start=2.5); b.choir('T', "A2:8.5 Bb2:3.5 G2:2.6 A2:3.6", [(4.5, .06), (9, .32), (22, .24)], -5, 'u', start=4.5)
    swells(b, 'air', 'glass', [(4, 12, 'A5', .5), (12, 22, 'D6', .42)], -8, copies=1); b.harp(sec([(5.0, 38, .4, 6), (5.9, 45, .34, 6)]), -4)
    # n02: the light, and its warmth
    b.solo_vc("D3:2.2 A3:1.2 | Bb3:2.2 A3:1.3 | E3:2.6 F3:3.4", [(9.5, .40), (12, .56), (14, .62), (17, .46), (20, .5), (22.4, .24)], 2.5, start=9.6)
    b.pads("Dm:3.4 Bb:3.5 C:2.6 F:3.6", [(9.6, .06), (13, .30), (16, .36), (20, .40), (22.7, .16)], -4, 9.6, soft=1.5, ranges=dict(S=(62, 74), A=(57, 69), T=(50, 64), B=(41, 55)))
    b.chorale("Dm:3.4 Bb:3.5 C:2.6 F:3.6", [(10, .05), (15, .34), (20, .40), (22.7, .15)], -5, 9.6, 'u', parts='SA', ranges=dict(S=(65, 77), A=(57, 70)))
    # n03: he devours it. The seraph motif, climbing, until the sky comes down at 34
    b.bones("A2:2 D3:.8 | C#3:2 D3:.8 | G3:2.4 F3:1.7 | Eb3:1.7", [(23, .15), (26, .34), (29, .5), (32, .8), (34.3, .55)], -2, start=23)
    b.horns("_:2.8 _:2.8 G3:2.4 Bb3:1.7 | Eb4:1.7", [(28, .2), (32, .75), (34.3, .6)], -3, start=23)
    b.pads("Dm:2.8 C#o7:2.8 Gm/Bb:2.4 Bb:1.7 Eb:1.7", [(22.8, .10), (26, .3), (29, .46), (32.5, .88), (34.2, .7)], -1.5, 23, ranges=dict(S=(65, 80), A=(60, 73), T=(53, 65), B=(43, 57)))
    b.chorale("Dm:2.8 C#o7:2.8 Gm/Bb:2.4 Bb:1.7 Eb:1.7", [(23, .10), (28, .42), (32.4, .95), (34.2, .75)], -.5, 23, 'o>a')
    b.trem('vns', "D5:2.8 E5:2.8 G5:2.4 Bb5:1.7 G5:1.7", [(23, .1), (30, .4), (33, .8), (34.4, .5)], -5, start=23)
    b.timp_roll(29.5, 34.3, 'Bb2', [(29.5, .05), (33.6, .85), (34.3, .5)], -3); b.cym(float(T(34.35)), 'swell', .75, -3)
    b.taiko(sec([(34.4, 'O', .95), (34.42, 'D', .8), (36.4, 'O', .5)]), -1); b.timp(sec([(34.4, 38, .9)]), -2); b.gong(float(T(34.4)), .5, -6); b.bell(34.4, 'D3', .7, -5)
    b.chorale("D5:3.6", [(34.4, .6), (38, .1)], -3, 34.4, 'a>o', parts='TB', ranges=LOW); b.cb("D2:9", [(34.4, .66), (38, .3), (43.4, .1)], -2, start=34.4)
    # n04: ash. one violin, too high, too alone
    b.solo_vn("A5:2.2 D5:1.3 | C#5:2.3 D5:1.4", [(38.4, .2), (40.5, .36), (43, .34), (46, .14)], 0, start=38.4, soft=.25)
    b.trem('vas', "D4:9.5", [(37, .02), (41, .2), (46, .04)], -7, start=37, soft=1.2); swells(b, 'va', 'vas', [(38, 46.5, 'A3', .28)], -5)
    # n05: no more bells: one stroke, choked
    b.bell(46.7, 'A3', .5, -5); swells(b, 'chl', 'cb_v', [(46, 56.5, 'D2', .4)], -4, seat='cb', copies=1); b.choir('B', "D2:4 Eb2:4", [(47, .08), (51, .36), (55.5, .06)], -4, 'u', start=47.4); b.choir('T', "A2:8", [(47, .05), (51, .30), (55.5, .05)], -5, 'u', start=47.4)
    # n06: it still smoulders
    b.solo_vc("E3:3 F3:3.6 | D3:1.6 A3:1", [(56, .22), (58.5, .46), (60, .52), (62.4, .36), (65.2, .42)], 2.5, start=56.4, soft=.3)
    b.taiko([(float(T(56.4+i*2.05))+j, 'O', (.26+.03*i)*(1 if j == 0 else .75)) for i in range(6) for j in (0, .34)], -4)
    # n07: rise
    b.solo_vc("Bb3:2.2 A3:1.4 | E4:2.6 F4:2.4 E4:1.7", [(66, .5), (69, .72), (74, .95), (77, .9)], 2, start=67)
    h = "Gm/Bb:2.2 Dm/A:1.4 C/G:2.6 Bb:2.4 A:1.8"; d = [(66.8, .14), (70, .36), (73, .62), (76.6, 1.), (77.4, .95)]
    b.pads(h, d, -1, 67, ranges=dict(S=(65, 81), A=(60, 74), T=(53, 65), B=(43, 57)), top=[74, 74, 79, 77, 81], soft=.6); b.chorale(h, d, 0, 67, 'o>a', top=[70, 69, 72, 74, 76], onset=None)
    b.bones("G2:2.2 A2:1.4 G2:2.6 Bb2:2.4 A2:1.7", d, -2.5, start=67); b.horns("D4:2.2 D4:1.4 E4:2.6 F4:2.4 E4:1.7", d, -2.5, start=67); b.trumpets("_:3.6 G4:2.6 Bb4:2.4 C#5:1.7", d, -4, start=67)
    b.trem('vns', "G5:2.2 A5:1.4 C6:2.6 D6:2.4 E6:1.7", d, -6, start=67); b.timp_roll(70, 77.4, 'A2', [(70, .04), (74, .35), (77.3, .95)], -1.5); b.cym(float(T(77.45)), 'swell', .85, -2)
    b.taiko(sec([(73.0, 'D', .4), (74.2, 'D', .5), (75.2, 'D', .6), (76, 'D', .7), (76.6, 'D', .75), (77.1, 'D', .8)]), -2)
    # the hit. then nothing
    H = CUES['hit']; b.taiko([(H, 'O', 1.), (H, 'D', 1.)], 2); b.timp([(H, 38, 1.)], 1); b.brass_hit([(H, m, .95, .32) for m in (38, 50, 57, 62, 69, 74)]+[(H, 26, .9, .4)], 1, 'hn tb tp tu')
    b.choir_hits([(77.5, .42, 'D5')], .95, 1.5, 'a', ('d',)); b.spic([(H, m, 1.) for m in (38, 50, 62)], 1); b.bell(77.5, 'D3', .8, -3)
    return b, dict(target=-19, length=78.5, fade=2.2, bpm=60, bpb=1, eq=[(230, -1.5, .8), (3200, -1, .8)], thr=-21, info=dict(cues=CUES))

# ================================================================ EXPLORE - almost weather
def explore():
    T = Tempo(60, 180); b = Band(T, rt=8., dark=1.25, pre=.045, seed=31)
    # bowed ground: D ... Bb ... G / Eb ... A ... D ; two basses out of phase, cellos leaning on it
    for a, e, m, p in ((0, 26, 'D2', .5), (20, 50, 'D2', .56), (46, 70, 'Bb1', .54), (64, 90, 'Bb1', .5), (86, 110, 'G1', .56), (104, 130, 'Eb2', .5), (126, 150, 'A1', .56), (146, 178, 'D2', .52)): swells(b, 'cb', 'cb', [(a, e, m, p)], -1, copies=1, layers=[0, 1, 3])
    hum(b, 38, 0, 48, [(0, .4), (24, .5), (48, .1)], -7); hum(b, 34, 48, 88, [(48, .1), (66, .5), (88, .1)], -7); hum(b, 43, 88, 126, [(88, .1), (108, .42), (126, .1)], -9); hum(b, 38, 150, 180, [(150, .1), (168, .45), (180, .4)], -7)
    swells(b, 'vc', 'vcs', [(6, 24, 'A2', .42), (18, 38, 'F3', .34), (34, 48, 'E3', .40), (50, 68, 'F3', .42), (62, 82, 'D3', .36), (78, 92, 'C#3', .34), (90, 108, 'D3', .42), (104, 124, 'G2', .42), (126, 142, 'E3', .40), (138, 152, 'F3', .40), (152, 172, 'A2', .42)], -4)
    swells(b, 'va', 'vas', [(12, 26, 'D4', .30), (28, 44, 'Eb4', .26), (54, 72, 'A3', .32), (70, 86, 'G3', .30), (92, 106, 'Bb3', .34), (108, 122, 'Bb3', .32), (128, 141, 'C#4', .26), (140, 156, 'A3', .32), (158, 176, 'E4', .24)], -5)
    # glass and bowed metal: the eclipse
    swells(b, 'air', 'glass', [(14, 30, 'A5', .42), (40, 54, 'Eb6', .30), (72, 90, 'D6', .38), (98, 114, 'Bb5', .36), (130, 146, 'E6', .28), (156, 174, 'A5', .40)], -10, copies=1)
    swells(b, 'air', 'vibb', [(22, 34, 'E5', .32), (58, 70, 'C5', .34), (112, 126, 'G4', .36), (144, 158, 'F5', .26)], -9, copies=1)
    # the town's dead choir, twice, from very far
    f = dict(layers=(1., .8)); st = b.st('chl', send=-3.5, gain=-3); b.st('chw', send=-3, gain=-3)
    b.choir('B', "D2:7 Eb2:7", [(30, .03), (37, .36), (44, .05)], -5, 'u', start=30, **f); b.choir('T', "A2:7 Bb2:7", [(30, .03), (37, .34), (44, .05)], -6, 'u', start=30, **f)
    b.choir('A', "D4:9 C#4:7", [(94, .02), (102, .34), (110, .03)], -6, 'u', start=94, **f); b.choir('T', "Bb3:9 A3:7", [(94, .02), (102, .32), (110, .03)], -7, 'u', start=94, **f); b.choir('B', "G2:16", [(94, .02), (102, .34), (110, .03)], -6, 'u', start=94, **f)
    # single notes: the Oath coming apart. it is never finished
    b.harp([(8.2, 50, .44, 7), (10.9, 57, .36, 7), (15.3, 58, .33, 8), (43.1, 38, .40, 8), (52.4, 46, .42, 8), (55.8, 53, .32, 7), (60.9, 57, .30, 7), (92.6, 43, .42, 8), (95.2, 50, .34, 8), (118.4, 51, .40, 8), (121.2, 58, .30, 8), (124.6, 57, .28, 8), (153.5, 50, .42, 8), (156.4, 57, .34, 8), (160.9, 58, .33, 8), (163.2, 57, .28, 8)], -1)
    b.piano([(26.5, 26, .42, 9), (26.52, 38, .36, 9), (32.8, 76, .20, 8), (35.2, 77, .17, 8), (66.7, 34, .40, 9), (75.6, 74, .20, 8), (78.3, 73, .18, 9), (100.4, 31, .40, 9), (110.8, 82, .15, 8), (113.1, 81, .15, 8), (132.7, 33, .42, 9), (136.9, 76, .20, 8), (139.4, 77, .18, 9), (168.3, 76, .20, 8), (171.6, 77, .16, 8)], -1)
    b.solo_vc("E3:4.5 F3:6", [(80, .06), (84, .40), (87, .34), (91, .04)], -3, start=80.4, soft=1.2)
    b.solo_vn("A5:3 D5:2.4 C#5:5", [(142, .03), (145, .24), (149, .20), (152.5, .02)], -4, start=142, soft=1.)
    b.bell(47.5, 'D3', .34, -7); b.bell(127.5, 'A3', .30, -8); b.bell(174, 'D3', .26, -8)
    for t, v in ((36, .34), (88, .3), (134, .34)): b.cym(t, 'swell', v, -10)
    hits(b.st('prc'), 'gong', [(63.5, None, .3), (150.5, None, .26)], seed=b.k(), gain=-9, trans=-7, shelf=(500, 16), filt='gong_(p|mp|mf|2_mp)')
    hits(b.st('air'), 'cym1', [(19, None, .3), (105, None, .3)], seed=b.k(), gain=-14, filt='scrape|bow', trans=-5, shelf=(1500, 12)); hits(b.st('air'), 'cym2', [(70, None, .3), (158, None, .28)], seed=b.k(), gain=-14, filt='scrape|bow', trans=-7, shelf=(1500, 12))
    return b, dict(target=-23, loop=True, pre=10., bpm=60, bpb=1, eq=[(200, -1.5, .7), (2800, -1, .8)], thr=-26, air=-2.5)

# ================================================================ OATHFLAME - the only warm place left
def oathflame():
    T = Tempo(64, 96, [(0, .98), (12, 1.), (34, 1.02), (47, .96), (48, 1.), (72, 1.02), (84, .97), (96, .96)], total=90., sway=.07, per=12); b = Band(T, rt=4.8, dark=1.1, low=.9, seed=41)
    H = "Bb:3 F/A:3 Gm7:3 C7sus4:3 | Dm:3 Bb:3 C:3 F:3 | Bb:3 F/A:3 Gm7:3 A7:3 | Dm:3 Bb:3 G/B:3 C:3 | Gm7:3 F/A:3 C7sus4:3 F:3 | Bb:3 Am7:3 Gm7:3 Dm:3 | Eb:3 Bb/D:3 C7sus4:3 C:3 | Bb:3 F/A:3 Gm7:3 C7sus4:3"
    nm, sp = prog(H); r = rng('oathflame'); ev = []
    pat = [(0, 0, .52), (.5, 2, .34), (1, 3, .38), (1.5, 4, .42), (2, 3, .32), (2.5, 2, .28)]
    for i, (c, (bt, d)) in enumerate(zip(nm, sp)):                       # harp: broken chords that keep forgetting a note
        _, tones, bs = chord(c); lo = [m for m in range(38, 50) if m % 12 == bs][0]; up = [m for m in range(lo+5, 80) if m % 12 in tones]; v = [lo, up[0], up[1], up[2], up[3], up[4]]
        thin = 12 <= i < 16 or i >= 28
        for o, k, w in pat:
            if k == 0 or r.random() > (.45 if thin else .16): ev.append((float(T(bt+o)), v[k]+(12 if r.random() < .08 and k > 2 else 0), w*(1+.12*np.sin(i/2.)), float(T(bt+3.6)-T(bt+o))))
    b.harp(ev, 1.5, rel=.5)
    mel = lambda who, tx, st, d, g, **k: getattr(b, who)(tx, d, g, start=st, **k)
    mel('solo_vc', "D4:2 A4:1 | Bb4:2 A4:1 | E4:3 | F4:3 | =D4:2 A4:1 | C5:2 Bb4:1 | G4:3 | A4:2.7", 12, [(12, .34), (15, .5), (18, .56), (21, .40), (24, .40), (28, .62), (30, .58), (33, .48), (36, .22)], .5, vib=(5.2, 15, .45))
    mel('solo_vn', "A4:2 E5:1 | F5:2 E5:1 | B4:3 | C5:3 | =Bb4:2 D5:1 | A4:2 F4:1 | G4:2 A4:1 | F4:2.8", 36, [(36, .26), (40, .48), (42, .46), (45, .40), (48, .42), (51, .52), (55, .42), (60, .16)], .5, soft=.15)
    mel('solo_vc', "_:3 E3:3 | F3:3 _:3 | G3:3 | F3:2 D3:1 | F3:3 | E3:2.8", 60, [(60, .3), (66, .46), (72, .38), (78, .40), (81, .2)], .5, soft=.12)
    mel('solo_vn', "D5:3 | C5:3 | Bb4:3 | A4:3 | G4:2 Bb4:1 | D5:2 C5:1 | F5:3 | E5:3", 60, [(60, .14), (66, .34), (72, .34), (77, .46), (81, .42), (84, .14)], -1.5, soft=.15)
    d = [(0, .16), (12, .22), (28, .38), (36, .24), (48, .36), (60, .24), (75, .42), (84, .24), (96, .16)]
    b.pads(H, d, -5, soft=1.2, ranges=dict(S=(62, 76), A=(57, 70), T=(50, 64), B=(41, 55)), gains=dict(S=-4, C=-5), top=None)
    b.choir('A', "_:36 A4:3 Bb4:3 G4:3 G4:3 G4:3 F4:3 F4:3 F4:3", [(36, .05), (42, .28), (54, .26), (60, .05)], -7, 'u'); b.choir('S', "_:60 D5:3 C5:3 Bb4:3 A4:3 G4:3 F4:3 F4:3 E4:3", [(60, .04), (68, .26), (78, .3), (84, .04)], -8, 'u')
    b.piano([(float(T(x)), midi(m), v, 5) for x, m, v in ((0, 'F5', .26), (3, 'C5', .24), (6, 'D5', .26), (7.5, 'F5', .20), (9, 'G5', .22), (57, 'C5', .22), (58.5, 'F5', .22), (84, 'F5', .26), (87, 'E5', .22), (88, 'C5', .2), (90, 'D5', .24), (93, 'C5', .2))], -.5)
    return b, dict(target=-22, loop=True, pre=7., bpm=64, bpb=3, eq=[(260, -1.5, .8), (3000, -1, .8)], thr=-24)

# ================================================================ BOSS - Valzein. bar = 1.5 s in both phases: 3/4 at 120, then 4/4 at 160
MIN = {'a': [0, 0, 3, 0, 1, 0], 'b': [0, 0, 7, 0, 6, 3], 'c': [0, 3, 7, 0, 8, 7], 'p': [0, 0, 0, 0, 1, 0]}
MAJ = {'a': [0, 0, 4, 0, 2, 0], 'b': [0, 0, 7, 0, 5, 4], 'c': [0, 4, 7, 0, 9, 7], 'p': [0, 0, 0, 0, -1, 0]}
DOM = {'a': [0, 0, 4, 0, 1, 0], 'b': [0, 0, 7, 0, 4, 1], 'c': [0, 4, 7, 0, 10, 7], 'p': [0, 0, 0, 0, 1, 0]}
MIN4 = {'a': [0, 0, 0, 3, 0, 0, 1, 0], 'b': [0, 0, 7, 0, 6, 0, 3, 1], 'c': [0, 3, 7, 0, 8, 7, 3, 0]}
MAJ4 = {'a': [0, 0, 0, 4, 0, 0, 2, 0], 'b': [0, 0, 7, 0, 5, 0, 4, 2], 'c': [0, 4, 7, 0, 9, 7, 4, 0]}
DOM4 = {'a': [0, 0, 0, 4, 0, 0, 1, 0], 'b': [0, 0, 7, 0, 4, 0, 1, 4], 'c': [0, 4, 7, 0, 10, 7, 4, 1]}
DIM = {'a': [0, 0, 3, 0, 6, 3], 'b': [0, 0, 6, 0, 3, 9], 'c': [0, 3, 6, 0, 9, 6], 'p': [0, 0, 0, 0, 1, 0]}; DIM4 = {'a': [0, 0, 0, 3, 0, 0, 6, 3], 'b': [0, 0, 6, 0, 9, 0, 6, 3], 'c': [0, 3, 6, 0, 9, 6, 3, 0]}
def cells(T, names, start, base, cyc='aabc', vel=.6, four=False, lo=None, hemi=True, r=None, dur=.12):
    """ostinato writer: chord names 'X:beats' -> one cell per bar, accents 3+3 against 2+2+2 (or 3+3+2 in four)"""
    nm, sp = prog(names, start); ev = []; r = r or rng('cells', start, base); per = 4 if four else 3; i = 0
    for c, (b0, d) in zip(nm, sp):
        q = re.match(r'^[A-G][#b]?([^/]*)', c)[1]; root = chord(c)[0]; tb = (MIN4, MAJ4, DOM4) if four else (MIN, MAJ, DOM); t = (DIM4 if four else DIM) if q[:1] in ('h', 'o') else tb[0] if q[:1] == 'm' else tb[2] if '7' in q or c[0] == 'A' and c[1:2] != 'b' or (four and c[0] == 'C' and c[1:2] != 'b' and q == '') else tb[1]
        m = root+12*((base-root)//12+(1 if (base-root) % 12 else 0)); m = m-12 if m-12 >= (lo or 24) and m-base > 7 else m
        for k in range(int(round(d*2))):
            j = k % (2*per); bar = i//(2*per); cell = t[cyc[bar % len(cyc)]] if not isinstance(t[cyc[bar % len(cyc)]], int) else t; b = b0+k*.5; v = vel(b) if callable(vel) else vel
            ac = ((0, 3, 6) if four else ((0, 3) if bar % 2 == 0 or not hemi else (0, 2, 4))); w = v+(.17 if j == 0 else .11 if j in ac else -.09-.03*(k % 2)); ev.append((float(T(b)), m+cell[j], w, dur)); i += 1
    return ev
def lin(*p): return lambda b: float(np.interp(b, [q[0] for q in p], [q[1] for q in p]))
def bars(p, n): return [p[i % len(p)] for i in range(n)]

def boss1():
    T = Tempo(120, 300, [(0, 1.), (66, 1.), (72, .985), (75, 1.), (112, 1.0), (117, .985), (120, 1.), (162, 1.01), (168, .97), (172, .985), (196, 1.), (203, .97), (206, 1.), (250, 1.01), (300, 1.)], total=150.); b = Band(T, rt=5.8, dark=1., low=.8, seed=51); B = lambda n: n*3
    S1, S2 = "Dm:3 A7/C#:3 Gm/D:3 Dm:3", "Bb:6 Eb:3 A:3"
    # A0 0-7: the thing under the cathedral starts to breathe
    v0 = lin((0, .42), (24, .58)); b.spic(cells(T, "Dm:24", 0, 38, 'abab', v0), 0); b.spic(cells(T, "Dm:24", 0, 26, 'papb', v0, lo=24), -1.5, 'cb', copies=1); b.cb("D2:24", [(0, .34), (24, .5)], -5)
    b.drums(0, bars(['O..d..', 'o..d.d', 'O..d..', 'o.dd.D'], 8), lin((0, .55), (24, .78)), -1); b.timp(stabs(T, "D2:3 _:3 D2:3 _:1.5 D2:.5 A2:1 D2:3 _:3 D2:1.5 A2:.5 D2:1 D2:.5 D2:.5 A2:.5 A2:.5 D2:1", 0, vel=.55, dur=2.5), -2)
    b.trem('vas', "D4:12 Eb4:3 D4:9", [(0, .08), (12, .3), (18, .42), (24, .5)], -6); b.choir('B', "D3:12 Eb3:3 D3:9", [(0, .16), (14, .5), (24, .4)], -4, 'u>o'); b.choir('T', "A3:12 Bb3:3 A3:9", [(0, .12), (14, .46), (24, .4)], -5, 'u>o'); b.cym(float(T(24)), 'swell', .7, -5)
    # A 8-23: the Seraph motif, low brass; the choir answers in fists
    hA = S1+' '+S2+' '+"Dm:3 A7/C#:3 Gm/D:3 Dm/F:3 Bb:3 Gm:3 Eb:3 A:3"; v = lin((24, .64), (48, .7), (72, .82))
    b.spic(cells(T, hA, 24, 38, 'abac', v), 0); b.spic(cells(T, hA, 24, 26, 'papa', v, lo=24), -1.5, 'cb', copies=1); b.spic(cells(T, "Dm:3 A7/C#:3 Gm/D:3 Dm/F:3 Bb:3 Gm:3 Eb:3 A:3", 48, 50, 'bcbc', v), -3, 'vas', 'va')
    b.bones("A3:2 D3:1 | C#3:2 D3:1 | G3:3 | F3:3 | F3:2 Bb2:1 | D3:3 | Bb2:2 G2:1 | A2:3", [(24, .74), (33, .84), (36, .7), (47, .8)], -1, start=24); b.horns("A3:2 D3:1 | C#3:2 D3:1 | G3:3 | F3:3 | D4:2 Bb3:1 | F3:3 | G3:2 Bb3:1 | A3:3", [(24, .7), (33, .84), (36, .66), (47, .8)], -.5, start=24); b.tuba("D2:6 Bb1:3 D2:3 Bb1:6 Eb2:3 A1:3", [(24, .6), (48, .7)], -4, start=24)
    st = []; 
    for i, c in enumerate(['Bb', 'Bb', 'Eb', 'A']): st += [(36+3*i, .95, c), (37.5+3*i, .32, c), (38+3*i, .7, c)]
    b.choir_hits(st, [(36, .78), (47, .92)], 1.5, tops=[77]*3+[77]*3+[79]*3+[81]*3, ranges=dict(RANGES, S=(62, 81)))
    b.horns("A4:2 D4:1 | C#4:2 D4:1 | G4:3 | F4:3 | F4:2 D4:1 | Bb3:2 D4:1 | Eb4:2 G4:1 | A4:2 E4:1", [(48, .78), (58, .9), (60, .8), (71, .98)], 0, start=48); b.trumpets("_:12 | F4:2 Bb4:1 | D5:2 C5:1 | Bb4:3 | A4:2 C#5:1", [(60, .7), (66, .85), (71, .95)], -3, start=48); b.bones("D3:3 C#3:3 D3:3 F3:3 Bb2:3 G2:3 Eb3:3 A2:3", [(48, .7), (72, .9)], -2, start=48)
    b.chorale("Dm:3 A7/C#:3 Gm/D:3 Dm/F:3 Bb:3 Gm:3 Eb:3 A:3", [(48, .55), (58, .74), (60, .66), (71, .95)], 0, 48, 'o>a', onset=('s', '', 'r', 'n'), acc=1.5); b.tuba("D2:3 C#2:3 D2:3 F2:3 Bb1:3 G1:3 Eb2:3 A1:3", [(48, .65), (72, .85)], -4, start=48)
    b.drums(24, bars(['O.D..c', 'D.co.D', 'O.D.cd', 'DcOd.D'], 12), lin((24, .74), (60, .85))); b.drums(60, ['O.DcOc', 'D.cODc', 'OcDcOD', 'ODODOD'], .9)
    b.timp(stabs(T, "D2:1.5 D2:1.5 | A2:1.5 D2:1.5 | D2:2 D2:1 | D2:1.5 A2:.5 D2:1 | Bb2:1.5 Bb2:.5 Bb2:1 | Bb2:3 | D#2:2 D#2:1 | A2:1.5 A2:.5 A2:.5 A2:.5 | D2:1.5 D2:1.5 | A2:1.5 D2:1.5 | D2:2 D2:1 | F2:1.5 F2:1.5 | Bb2:3 | G2:3 | D#2:3 | A2:1 A2:.5 A2:.5 A2:.5 A2:.5", 24, vel=.72, dur=2.2), 0); b.cym(float(T(48)), 'hit', .7, -7); b.cym(float(T(72)), 'swell', .85, -5)
    # B 24-39: one violin remembers the vow
    hB = ' '.join((H_A, H_A2, H_B, H_C)); v = lin((72, .5), (96, .5), (120, .66)); b.pizz(cells(T, hB, 72, 38, 'aaba', v, dur=.3), 0); b.spic(cells(T, hB, 72, 38, 'papb', lambda x: v(x)-.1), -3); b.cb(tied(T, [38, 38, 38, 38, 38, 36, 34, 33, 33, 33, 35, 36, 34, 33, 33, 38], [(72+3*i, 3) for i in range(16)]), [(72, .5), (96, .5), (118, .66)], -3)
    b.solo_vn("D4:2 A4:1 | Bb4:2 A4:1 | E4:3 | F4:3 | =D5:2 A5:1 | C6:2 Bb5:1 | G5:3 | A5:3 | =A5:2 E5:1 | F5:2 E5:1 | B4:3 | C5:3 | Bb4:2 D5:1 | A5:2 F5:1 | E5:2 C#5:1 | D5:3", [(72, .66), (76, .84), (80, .72), (84, .8), (88, .98), (94, .82), (96, .9), (100, .96), (106, .74), (108, .8), (112, 1.), (120, .8)], 5, start=72)
    b.chorale(hB, [(72, .30), (80, .42), (88, .58), (96, .46), (104, .56), (112, .72), (120, .6)], -4, 72, 'u>o', ranges=dict(S=(60, 72), A=(55, 67), T=(48, 62), B=(38, 53))); b.trem('vas', "F4:3 G4:3 G4:3 F4:3 F4:3 F4:3 Eb4:3 E4:3 E4:3 F4:3 D4:3 E4:3 D4:3 F4:3 E4:3 F4:3", [(72, .2), (88, .4), (120, .5)], -7, start=72)
    b.horns("_:24 A3:3 C4:3 B3:3 C4:3 Bb3:3 A3:3 G3:3 F3:3", [(96, .36), (106, .5), (112, .66), (120, .5)], -4, start=72, n=2); b.drums(72, bars(['O...f.', '..f.O.'], 12), .5, -3); b.drums(108, ['O.f.O.', 'O.fdOd', 'O.DdOd', 'OdDDOD'], lin((108, .6), (120, .85)), -1); b.timp_roll(114, 120, 'A2', [(114, .1), (120, .8)], -4); b.cym(float(T(120)), 'swell', .9, -4)
    # C 40-55: the sky comes down in minor thirds (one diminished chord, four doors)
    hC = "Dm:3 C#o7:3 Fm:3 Eo7:3 Abm:3 Go7:3 Bm:3 A#o7:3 Bb:6 Gm:6 Eb:6 A:6"; v = lin((120, .8), (168, .9)); b.spic(cells(T, hC, 120, 38, 'abcb', v), 1); b.spic(cells(T, hC, 120, 26, 'aapa', v, lo=24), -.5, 'cb', copies=1); b.spic(cells(T, hC, 120, 57, 'cbcb', v), -1.5, 'vas', 'va'); b.trem('vns', "F5:3 G5:3 Ab5:3 Bb5:3 B5:3 C#6:3 D6:3 E6:3 D6:6 D6:3 Bb5:3 Bb5:3 G5:3 C#6:3 E6:3", [(120, .6), (142, .85), (166, .95)], -3.5, start=120)
    b.chorale("Dm:3 C#o7:3 Fm:3 Eo7:3 Abm:3 Go7:3 Bm:3 A#o7:3 Bb:3 Bb:3 Gm:3 Gm:3 Eb:3 Eb:3 A:3 A:3", [(120, .8), (132, .84), (143, .98), (146, .86), (167, 1.)], 2, 120, 'a', top=[69, 70, 72, 73, 75, 76, 78, 79, 77, 74, 79, 74, 79, 75, 76, 81], ranges=dict(RANGES, S=(65, 81)), onset=('d', 'r', 's', 'n', 'v'), retie=False, acc=2.)
    b.horns("A3:2 D3:1 C#3:2 E3:1 | C4:2 F3:1 E3:2 G3:1 | Eb4:2 Ab3:1 G3:2 Bb3:1 | F#4:2 B3:1 A#3:2 C#4:1 | Bb3:2 F4:1 Gb4:2 F4:1 | G3:2 D4:1 Eb4:2 D4:1 | Eb3:2 Bb3:1 C4:2 Bb3:1 | A3:2 E4:1 F4:2 E4:1", [(120, .85), (143, 1.), (146, .88), (168, 1.)], 1, start=120, n=4); b.bones("D3:3 E3:3 | F3:3 G3:3 | Ab3:3 Bb3:3 | B3:3 C#4:3 | Bb2:2 F3:1 Bb3:3 | G2:2 D3:1 G3:3 | Eb3:2 Bb2:1 Eb3:3 | A2:2 E3:1 A3:3", [(120, .82), (143, .96), (168, .96)], 0, start=120, n=3)
    b.trumpets("A4:3 Bb4:3 C5:3 Db5:3 Eb5:3 E5:3 F#5:3 G5:3 | F5:3 D5:3 G5:3 D5:3 G5:3 Eb5:3 E5:3 A5:3", [(120, .74), (143, .94), (147, .8), (167, 1.)], -2.5, start=120); b.tuba("D2:3 C#2:3 F2:3 E2:3 Ab1:3 G1:3 B1:3 Bb1:9 G1:6 Eb2:6 A1:6", [(120, .8), (168, .9)], -2.5, start=120)
    b.drums(120, bars(['O.DcOc', 'DcOd.D', 'OcD.Oc', 'DdOcDD'], 14), .92, .5); b.drums(162, ['ODODOD', 'DDODDD'], .98, 1); b.timp(stabs(T, "D2:1.5 D2:.5 D2:1 D2:1.5 A2:1.5 | F2:1.5 F2:.5 F2:1 F2:3 | G#2:1.5 G#2:.5 G#2:1 G#2:3 | B2:1.5 B2:.5 B2:1 B2:3 | Bb2:1.5 Bb2:.5 Bb2:1 Bb2:3 | G2:1.5 G2:.5 G2:1 G2:3 | D#2:1.5 D#2:.5 D#2:1 D#2:3 | A2:1 A2:1 A2:1 A2:.5 A2:.5 A2:.5 A2:.5 A2:.5 A2:.5", 120, vel=.86, dur=2.2), 1.5)
    for q in (120, 144): b.cym(float(T(q)), 'hit', .85, -5)
    # D 56-67: he folds his wings. heartbeats, a chant, a cello
    b.timp([(float(T(168+3*i+j)), 38, (.40+.022*i)*(1 if j == 0 else .8), 2.4) for i in range(8) for j in (0, .5)], 0); b.drums(168, bars(['O.....', '......'], 8), .55, -2); b.cb("D2:12 D2:12 Bb1:6 A1:6", [(168, .7), (174, .42), (192, .5), (204, .85)], -2, start=168); b.gong(float(T(168)), .5, -7)
    b.choir('B', "D3:6 Eb3:3 D3:9 C#3:3 D3:3 | Bb2:6 A2:6", [(168, .22), (174, .46), (182, .34), (192, .5), (204, .9)], -1, 'u>a', start=168); b.choir('T', "A3:6 Bb3:3 A3:9 G3:3 A3:3 | D4:6 C#4:6", [(168, .2), (174, .44), (182, .32), (192, .5), (204, .9)], -2, 'u>a', start=168)
    b.solo_vc("A3:2 D3:1 | C#3:2 D3:1 | G3:3 | F3:3 | D3:2 A3:1 | Bb3:2 A3:1 | E3:3 | F3:3", [(171, .6), (176, .72), (180, .6), (186, .84), (190, .7), (195, .6)], 4.5, start=171)
    b.trem('vns', "A5:12 Bb5:6 A5:6", [(180, .05), (192, .32), (204, .85)], -5, start=180); b.va("D4:6 C#4:6", [(192, .3), (204, .85)], -2, start=192); b.bones("Bb2:6 A2:6", [(192, .2), (204, .95)], -2, start=192, soft=.5); b.horns("F3:6 E3:4 A3:2", [(192, .2), (204, .95)], -2, start=192, soft=.5)
    b.drums(192, ['O..d..', 'O.d.d.', 'O.dDdD', 'ODDODD'], lin((192, .55), (204, .95)), 0); b.spic(cells(T, "Bb:6 A7:6", 192, 38, 'papa', lin((192, .4), (204, .88))), 0); b.timp_roll(195, 204, 'A2', [(195, .05), (200, .4), (204, 1.)], -1); b.cym(float(T(204)), 'swell', 1., -2)
    # E 68-83: the vow and the fall together, everybody
    hE = "Dm:3 C#o7:2 Dm/F:1 Eh7/G:3 Dm/F:3 | Dm:3 F/C:3 Eb/Bb:3 A:3 | Am:3 F/A:3 G/B:3 C:3 | Gm/Bb:3 Dm/A:3 A7:3 Dm:3"; d = [(204, .9), (208, .98), (213, .86), (216, .9), (224, 1.), (228, .92), (232, 1.), (239, .9), (246, 1.), (252, .88)]
    top1 = "D5:2 A5:1 | Bb5:2 A5:1 | E5:3 | F5:3 | =D5:2 A5:1 | C6:2 Bb5:1 | G5:3 | A5:3 | =A5:2 E6:1 | F6:2 E6:1 | B5:3 | C6:3 | Bb5:2 D6:1 | A5:2 F5:1 | E5:2 C#5:1 | D5:3"
    b.vn1(top1, d, 3.5, start=204, copies=4, xf=.09); b.vn2(top1, d, 3, start=204, tr=-12, copies=3, xf=.09); b.horns("A3:2 D3:1 | C#3:2 D3:1 | G3:3 | F3:3 | =D4:2 A4:1 | C5:2 Bb4:1 | G4:3 | A4:3 | A3:3 A3:3 B3:3 C4:3 | D4:3 | A3:3 | G3:3 | F3:3", d, 1.5, start=204, n=4); b.trumpets("_:12 | D4:2 A4:1 | C5:2 Bb4:1 | G4:3 | A4:3 | =A4:2 E5:1 | F5:2 E5:1 | B4:3 | C5:3 | Bb4:2 D5:1 | A4:2 F4:1 | E4:2 C#4:1 | D4:3", d, -1, start=204)
    b.chorale(hE, d, 1, 204, 'a', ranges=dict(RANGES, S=(65, 79)), onset=('d', 'n', 'r', 'v', 's'), retie=False, acc=1.); b.bones("A2:2 D3:1 | C#3:2 D3:1 | G3:3 | F3:3 | D3:3 | C3:3 | Bb2:3 | A2:3 | A2:3 | A2:3 | B2:3 | C3:3 | Bb2:3 | A2:3 | A2:3 | D3:3", d, 0, start=204, n=3); b.tuba("D2:3 C#2:2 F2:1 G1:3 F2:3 D2:3 C2:3 Bb1:3 A1:3 A1:6 B1:3 C2:3 Bb1:3 A1:6 D2:3", d, -2.5, start=204)
    v = .84; b.spic(cells(T, hE.replace('C#o7:2 Dm/F:1', 'C#o7:3'), 204, 38, 'acac', v), .5); b.spic(cells(T, hE.replace('C#o7:2 Dm/F:1', 'C#o7:3'), 204, 26, 'apap', v, lo=24), -.5, 'cb', copies=1); b.spic(cells(T, hE.replace('C#o7:2 Dm/F:1', 'C#o7:3'), 204, 52, 'cbcb', v-.04), -2.5, 'vas', 'va')
    b.drums(204, bars(['O.DcOc', 'D.cOdD', 'O.DcOc', 'DcODdD'], 15), .9, .5); b.drums(249, ['ODDODD'], .95, 1); b.timp(stabs(T, "D2:3 | D2:1.5 D2:1.5 | G2:3 | F2:1.5 F2:.5 F2:1 | D2:3 | C3:3 | Bb2:3 | A2:1.5 A2:.5 A2:.5 A2:.5 | A2:3 | A2:1.5 A2:1.5 | B2:3 | C3:1.5 C3:.5 C3:1 | Bb2:3 | A2:3 | A2:1 A2:1 A2:.5 A2:.5 | D2:3", 204, vel=.86, dur=2.4), 1.5)
    for q in (204, 228): b.cym(float(T(q)), 'hit', .9, -4)
    b.bell(204, 'D3', .7, -4, stem='bel'); b.bell(228, 'A3', .6, -5)
    # F 84-99: he will not be moved
    hF = "Dm:3 A7/C#:3 Gm/D:3 Dm/F:3 Bb:3 Bb:3 Gm:3 A:3 Dm:3 Dm:3 Eb:3 Eb:3"; v = lin((252, .84), (276, .84), (288, .74), (300, .44)); b.spic(cells(T, hF+" Gm:3 A:3 Dm:6", 252, 38, 'abac', v), .5); b.spic(cells(T, hF+" Gm:3 A:3 Dm:6", 252, 26, 'apap', v, lo=24), -1, 'cb', copies=1); b.spic(cells(T, hF, 252, 50, 'bcbc', v), -2.5, 'vas', 'va')
    b.bones("A3:2 D3:1 | C#3:2 D3:1 | G3:3 | F3:3 | Bb2:3 D3:3 G2:3 A2:3", [(252, .9), (264, .84), (276, .94)], 0, start=252, n=3); b.horns("A4:2 D4:1 | C#4:2 D4:1 | G4:3 | F4:3 | D4:2 F4:1 | Bb3:3 | Bb3:2 D4:1 | C#4:3 | D4:6 | Eb4:3 G4:3 | D4:3 C#4:3 D4:3", [(252, .9), (264, .8), (276, .9), (286, .95), (296, .4)], .5, start=252, n=4); b.tuba("D2:3 C#2:3 D2:3 F2:3 Bb1:6 G1:3 A1:3 D2:6 Eb2:6 G1:3 A1:3", [(252, .85), (294, .8)], -3, start=252)
    st = []
    for i, c in enumerate(['Bb', 'Bb', 'Gm', 'A']): st += [(264+3*i, .95, c), (265.5+3*i, .32, c), (266+3*i, .7, c)]
    b.choir_hits(st, [(264, .86), (276, .98)], 1.5, tops=[74]*3+[77]*3+[79]*3+[76]*3, ranges=dict(RANGES, S=(62, 81))); b.chorale("Dm:6 Eb:3 Eb:3 Gm:3 A:3 Dm:3", [(276, .9), (284, 1.), (290, .7), (297, .2)], 1, 276, 'o>a', top=[74, 75, 79, 74, 73, 69], acc=1.5); b.trumpets("A4:6 Bb4:3 G5:3 D5:3 C#5:3 D5:2", [(276, .8), (286, .96), (296, .3)], -3, start=276)
    b.drums(252, bars(['O.D..c', 'D.co.D', 'O.D.cd', 'DcOd.D'], 8), .88); b.drums(276, ['O.D.Oc', 'D.O.dd', 'O.DdOd', 'DdODDD', 'O.D..d', 'O.d.o.', 'O..d..', 'o..d..'], lin((276, .92), (287, .92), (300, .55))); b.timp(stabs(T, "D2:1.5 D2:1.5 | A2:1.5 D2:1.5 | D2:3 | F2:3 | Bb2:3 | Bb2:3 | G2:3 | A2:1.5 A2:.5 A2:1 | D2:1.5 D2:.5 D2:1 | D2:3 | D#2:1.5 D#2:.5 D#2:1 | D#2:3 | G2:3 | A2:3 | D2:3 | D2:2.5 D2:.5", 252, vel=lin((252, .85), (285, .85), (300, .5)), dur=2.4), 1)
    for q in (252, 276): b.cym(float(T(q)), 'hit', .8, -6)
    return b, dict(target=-16, loop=True, pre=9., bpm=120, bpb=3, eq=[(210, -2., .8), (420, -1, .9), (3300, -1.5, .8)], thr=-19, ratio=1.9, drive=-4, info=dict(sections=dict(breath=0, seraph=12., vow_violin=36., thirds=60., heart=84., together=102., coda=126.)))

def boss2():
    """F minor, 4/4 at 160: the bar keeps the length it had in phase one, but now it carries four beats"""
    T = Tempo(160, 400, [(0, 1.), (96, 1.), (222, 1.01), (228, .985), (232, 1.), (268, 1.), (272, .98), (274, 1.), (360, 1.01), (367, .99), (400, 1.)], total=150.); b = Band(T, rt=6.2, dark=.95, low=.72, seed=61); F4 = dict(four=True)
    def engine(h, st, v, up=True, cyc='abac', g=0):
        b.spic(cells(T, h, st, 41, cyc, v, dur=.09, **F4), g+.5); b.spic(cells(T, h, st, 29, 'aaba', v, lo=27, dur=.12, **F4), g-.5, 'cb', copies=1)
        if up: b.spic(cells(T, h, st, 57, 'cbcb', v, dur=.08, **F4), g-2, 'vas', 'va')
    P1 = ['O.dcD.dc', 'O.DcdOD.', 'O.dcD.dc', 'OdDcODdD']; P2 = ['O.DcOcDc', 'OcDdOcDD', 'O.DcOcDc', 'ODdDODDD']
    # A 0-7: the wings catch fire
    hA = "Fm:8 Db:8 Bbm:8 C:8"; engine(hA, 0, .84); d = [(0, .95), (30, .98), (32, .95)]
    b.choir_hits([(b0, u, c) for i, c in enumerate(['Fm', 'Db', 'Bbm', 'C']) for b0, u in ((8*i, 2.2), (8*i+3, .8), (8*i+4, 1.6), (8*i+6.5, .4), (8*i+7, .7))], [(0, .96), (32, 1.)], 2, tops=[72]*5+[77]*5+[77]*5+[79, 79, 79, 79, 76], ranges=dict(RANGES, S=(65, 80)))
    b.brass_hit([(float(T(8*i+o)), m, .9, u*.375) for i, c in enumerate(((41, 48, 53, 60, 65, 72), (37, 49, 56, 61, 65, 73), (46, 53, 58, 61, 65, 70), (36, 48, 55, 60, 64, 72))) for o, u in ((0, 1.2), (3, .4), (4, .8), (6.5, .3), (7, .5)) for m in c], 0); b.tuba("F1:8 Db2:8 Bb1:8 C2:8", d, -3)
    b.trem('vns', "Ab5:4 C6:4 Ab5:4 Db6:4 Bb5:4 F6:4 E6:4 G6:4", [(0, .8), (32, .95)], -4); b.drums(0, bars(P2, 8), .95, 1); b.timp(stabs(T, "F2:1.5 F2:.5 F2:1 C3:1 | F2:1.5 F2:.5 C3:1 C3:.5 C3:.5 | C#3:1.5 C#3:.5 C#3:2 | C#3:1.5 C#3:.5 C#3:1 C#3:1 | Bb2:1.5 Bb2:.5 Bb2:1 F2:1 | Bb2:1.5 Bb2:.5 Bb2:2 | C3:1.5 C3:.5 C3:2 | C3:1 C3:.5 C3:.5 C3:.5 C3:.5 C3:.5 C3:.5", 0, vel=.86, dur=1.6), 1)
    for q, m in ((0, 'F3'), (8, 'C#4'), (16, 'Bb3'), (24, 'C4')): b.bell(q, m, .85, -2.5); b.cym(float(T(q)), 'hit', .85, -5)
    # B 8-23: the Seraph motif at full height
    hB1 = "Fm:4 Eo7:3 Fm/C:1 Gh7/Bb:4 Fm/Ab:4"; hB = hB1+" Db:4 Gb/Bb:4 C7sus4:4 C:4 | "+hB1+" Db:4 Eb:4 Fm:4 C/E:4"; eng = hB.replace('Eo7:3 Fm/C:1', 'Eo7:4').replace(' | ', ' '); d = [(32, .86), (44, .94), (48, .82), (63, .98), (64, .9), (80, .92), (95, 1.)]
    engine(eng, 32, lin((32, .78), (96, .86)), cyc='aaba'); b.bones("C4:3 F3:1 | E3:3 F3:1 | Bb3:4 | Ab3:4 | Ab3:2 F3:2 | Gb3:4 | F3:4 | E3:4 | =C4:3 F3:1 | E3:3 F3:1 | Bb3:4 | Ab3:4 | Ab3:2 F3:2 | G3:4 | Ab3:4 | G3:4", d, 1, start=32, n=3)
    b.horns("C4:3 F3:1 | E3:3 F3:1 | Bb3:4 | Ab3:4 | Db4:2 Ab3:2 | Bb3:4 | C4:4 | C4:4 | =C5:3 F4:1 | E4:3 F4:1 | Bb4:4 | Ab4:4 | F4:2 Ab4:2 | Bb4:4 | C5:4 | C5:4", d, 1.5, start=32, n=4); b.tuba("F1:4 E1:4 Bb1:4 Ab1:4 Db2:4 Bb1:4 C2:8 F1:4 E1:4 Bb1:4 Ab1:4 Db2:4 Eb2:4 F1:4 E1:4", d, -2, start=32)
    b.chorale(hB, d, 1, 32, 'a', ranges=dict(RANGES, S=(65, 80)), onset=('r', 'k', 's', 'n', 'd'), retie=False, acc=1.5); b.trumpets("_:32 | C5:3 F4:1 | E4:3 F4:1 | Bb4:4 | Ab4:4 | F5:2 Ab4:2 | Eb5:3 Bb4:1 | C5:2 F5:2 | G5:4", d, -1.5, start=32)
    b.vn1("Ab5:4 G5:4 Db6:4 C6:4 F5:4 Gb5:4 F5:2 G5:2 E5:4 | C6:3 Ab5:1 | Bb5:3 Ab5:1 | Db6:4 | C6:4 | Db6:2 F6:2 | Eb6:4 | Ab6:4 | G6:4", d, .5, start=32, xf=.09); b.vn2("F5:4 E5:4 Bb5:4 Ab5:4 Ab4:4 Bb4:4 Bb4:4 G4:4 | Ab5:3 F5:1 | G5:3 F5:1 | Bb5:4 | Ab5:4 | F5:2 Ab5:2 | Bb5:4 | C6:4 | C6:4", d, 0, start=32, xf=.09)
    b.drums(32, bars(P1, 8), .88); b.drums(64, bars(P2, 7), .93, .5); b.drums(92, ['OdDDODDD'], .97, 1); b.timp(stabs(T, ("F2:1.5 F2:.5 F2:2 | E2:3 C3:1 | Bb2:3 Bb2:1 | G#2:1.5 G#2:.5 G#2:2 | C#3:3 C#3:1 | F#2:3 F#2:1 | C3:1.5 C3:.5 C3:2 | C3:1.5 C3:.5 C3:1 C3:.5 C3:.5 | "*2).rstrip(' |'), 32, vel=.84, dur=1.6), .5)
    for q, m in ((32, 'F3'), (48, 'C#4'), (64, 'F3'), (80, 'C#4'), (88, 'F3')): b.bell(q, m, .75, -4)
    for q in (32, 64): b.cym(float(T(q)), 'hit', .8, -6)
    b.cym(float(T(96)), 'swell', .95, -4)
    # C 24-39: the vow against him
    hC = "Fm:4 Bbm/F:4 Gh7/F:4 Fm:4 | Fm:4 Ab/Eb:4 Gb/Db:4 C:4 | Cm:4 Ab/C:4 Bb/D:4 Eb:4 | Bbm/Db:4 Fm/C:4 C7:4 Fm:4"; d = [(96, .9), (102, 1.), (110, .88), (118, 1.), (127, .9), (132, 1.), (143, .92), (148, 1.), (160, .88)]; engine(hC.replace(' | ', ' '), 96, .8, cyc='aaca')
    ob = "F4:3 C5:1 | Db5:3 C5:1 | G4:4 | Ab4:4 | =F5:3 C6:1 | Eb6:3 Db6:1 | Bb5:4 | C6:4 | =C6:3 G5:1 | Ab5:3 G5:1 | D5:4 | Eb5:4 | Db5:3 F5:1 | C6:3 Ab5:1 | G5:3 E5:1 | F5:4"
    b.vn1(ob, d, 4, start=96, copies=4, xf=.08); b.vn2(ob, d, 2.5, start=96, tr=-12, copies=3, xf=.08); b.trumpets("F4:3 C5:1 | Db5:3 C5:1 | G4:4 | Ab4:4 | =F4:3 C5:1 | Eb5:3 Db5:1 | Bb4:4 | C5:4 | =C5:3 G4:1 | Ab4:3 G4:1 | D5:4 | Eb5:4 | Db5:3 F5:1 | C5:3 Ab4:1 | G4:3 E4:1 | F4:4", d, -1.5, start=96)
    b.chorale(hC, d, .5, 96, 'o>a', ranges=dict(RANGES, S=(63, 77)), onset=('n', 'v', '', 'r'), acc=.8); b.horns("Ab3:4 Bb3:4 Bb3:4 C4:4 | Ab3:4 C4:4 Db4:4 C4:4 | Eb4:4 Eb4:4 F4:4 G4:4 | F4:4 F4:4 E4:4 F4:4", d, -1, start=96); b.bones("F3:4 F3:4 F3:4 F3:4 | C3:4 Eb3:4 Db3:4 C3:4 | C3:4 C3:4 D3:4 Eb3:4 | Db3:4 C3:4 C3:4 F3:4", d, -1, start=96); b.tuba("F1:16 F1:4 Eb2:4 Db2:4 C2:4 C2:8 D2:4 Eb2:4 Db2:4 C2:8 F1:4", d, -3, start=96)
    b.drums(96, bars(P1, 15), .86); b.drums(156, ['O.DdODDD'], .95, .5); b.timp(stabs(T, "F2:4 | F2:3 F2:1 | F2:4 | F2:1.5 C3:.5 F2:2 | F2:4 | D#2:3 D#2:1 | C#3:4 | C3:1.5 C3:.5 C3:1 C3:1 | C3:4 | C3:3 C3:1 | D2:4 | D#2:2 D#2:1 D#2:1 | C#3:4 | C3:4 | C3:1.5 C3:.5 C3:2 | F2:2 F2:.5 F2:.5 F2:.5 F2:.5", 96, vel=.82, dur=1.8), .5)
    for q, m in ((96, 'F3'), (112, 'F3'), (128, 'C4'), (144, 'C#4')): b.bell(q, m, .7, -4.5); b.cym(float(T(q)), 'hit', .75, -7)
    # D 40-55: fifth to flat sixth, fifth to flat sixth - the sigh of the vow, hauled upwards by the hair
    hD = "Fm:4 Db:4 Abm:4 E:4 Bm:4 G:4 Dm:4 Bb:4 | Fm/Ab:4 Bbm:4 Cm:4 Db:4 Gb:8 C7sus4:4 C7:4"; d = [(160, .84), (190, 1.), (192, .86), (222, 1.), (224, 1.)]; engine(hD.replace(' | ', ' ').replace('Fm/Ab', 'Fm'), 160, lin((160, .82), (224, .92)), cyc='cbcb')
    b.chorale("Fm:2 Fm:2 Db:2 Db:2 Abm:2 Abm:2 E:2 E:2 Bm:2 Bm:2 G:2 G:2 Dm:2 Dm:2 Bb:2 Bb:2 | Fm/Ab:4 Bbm:4 Cm:4 Db:4 Gb:4 Gb:4 C7sus4:4 C7:4", d, 2, 160, 'a', top=[72, 72, 73, 73, 75, 75, 76, 76, 78, 78, 79, 79, 81, 81, 82, 82, 72, 73, 75, 77, 78, 82, 77, 79], ranges=dict(RANGES, S=(65, 82), A=(57, 74), T=(48, 69)), onset=('d', 's', 'r', 'k', 'v', 'n'), retie=False, acc=2.5)
    b.trumpets("C5:3 C5:1 | Db5:4 | Eb5:3 Eb5:1 | E5:4 | F#4:3 F#4:1 | G4:4 | A4:3 A4:1 | Bb4:4 | C5:4 Db5:4 Eb5:4 F5:4 | Gb5:8 | F5:4 E5:4", d, -.5, start=160); b.horns("Ab3:3 F3:1 | Ab3:4 | B3:3 Ab3:1 | B3:4 | D4:3 B3:1 | D4:4 | F4:3 D4:1 | F4:4 | F3:4 F3:4 G3:4 Ab3:4 | Bb3:4 Db4:4 | C4:4 Bb3:4", d, .5, start=160, n=4); b.bones("F3:4 Db3:4 Ab3:4 E3:4 B2:4 G3:4 D3:4 Bb3:4 | Ab2:4 Bb2:4 C3:4 Db3:4 | Gb2:8 | C3:8", d, .5, start=160, n=3); b.tuba("F1:4 Db2:4 Ab1:4 E1:4 B1:4 G1:4 D2:4 Bb1:4 Ab1:4 Bb1:4 C2:4 Db2:4 Gb1:8 C2:8", d, -2, start=160)
    b.trem('vns', "Ab5:4 Ab5:4 B5:4 B5:4 D6:4 D6:4 F6:4 F6:4 | C6:4 Db6:4 Eb6:4 F6:4 Gb6:4 Bb6:4 Bb6:4 Bb6:4", d, -3, start=160); b.drums(160, bars(P2, 15), .94, 1); b.drums(220, ['ODDDODDD'], 1., 1.5); b.timp_roll(208, 224, 'C3', [(208, .2), (223.6, .95)], -3); b.timp(stabs(T, "F2:4 C#3:4 G#2:4 E2:4 B2:4 G2:4 D3:4 Bb2:4 G#2:4 Bb2:4 C3:4 C#3:4 F#2:4 F#2:4", 160, vel=.9, dur=2.2), 1)
    for q, m in ((160, 'F3'), (168, 'G#3'), (176, 'B3'), (184, 'D4'), (208, 'F#3')): b.bell(q, m, .8, -3); b.cym(float(T(q)), 'hit', .8, -6)
    b.cym(float(T(224)), 'swell', 1., -3)
    # E 56-67: the eye of it. choir alone in the ruin, a violin over the water
    hE = "Fm:8 Bbm/F:8 Gh7/F:8 Fm/Ab:8 Gb/Bb:8 C7:8"; d = [(224, .62), (232, .5), (252, .62), (258, .62), (264, .78), (272, 1.)]
    b.chorale(hE, d, 1.5, 224, 'o>a', ranges=dict(S=(63, 74), A=(56, 69), T=(48, 62), B=(36, 50))); b.solo_vn("=F5:6 C6:2 | Db6:6 C6:2 | G5:8 | Ab5:7 | =Bb5:5 Db6:3 | C6:4 Bb5:2 E6:2", [(224, .7), (230, .95), (238, .92), (244, .74), (252, .82), (262, 1.), (272, 1.)], 5.5, start=225)
    b.pads(hE, [(224, .3), (240, .4), (256, .5), (272, .95)], -2, 224, ranges=dict(S=(65, 77), A=(60, 72), T=(53, 65), B=(41, 53)), soft=.5); b.timp([(float(T(224+4*i+o)), 41 if i < 8 else 36, (.5+.02*i)*(1 if o == 0 else .8), 2) for i in range(10) for o in (0, .75)], 0); b.drums(224, bars(['O.......', '....d...'], 8), .7, -1)
    b.drums(256, ['O...d...', 'O.d.d.d.', 'O.d.DdDd', 'ODDDODDD'], lin((256, .6), (272, 1.)), .5); b.timp_roll(260, 272, 'C3', [(260, .05), (271.6, 1.)], -1); b.cym(float(T(272)), 'swell', 1., -1); b.bones("Db3:8 C3:8", [(256, .15), (271, .95)], -1, start=256, soft=.4); b.horns("Gb3:8 Bb3:8", [(256, .15), (271, .95)], -1, start=256, soft=.4)
    for q, m in ((224, 'F3'), (240, 'C4'), (256, 'F#3')): b.bell(q, m, .78, -2)
    b.gong(float(T(224)), .6, -6)
    # F 68-91: both motifs, both of them, everything that can sound
    h1 = "Fm:4 Eo7:3 Fm/C:1 Gh7/Bb:4 Fm/Ab:4"; h2 = "Fm:4 Ab/Eb:4 Gb/Db:4 C:4"; h3 = "Cm:4 Ab/C:4 Bb/D:4 Eb:4 | Db:4 Eb:4 Fm:4 C/E:4"; h4 = h1+" Bbm/Db:4 Fm/C:4 C7:4 Fm:4"; hF = ' '.join((h1, h2, h3, h4)); d = [(272, .95), (278, 1.), (286, .94), (296, 1.), (304, .93), (320, .98), (335, 1.), (340, 1.), (360, .98), (368, .94)]
    engine(hF.replace(' | ', ' ').replace('Eo7:3 Fm/C:1', 'Eo7:4'), 272, .88, cyc='abac', g=.5)
    of = "F5:3 C6:1 | Db6:3 C6:1 | G5:4 | Ab5:4 | =F5:3 C6:1 | Eb6:3 Db6:1 | Bb5:4 | C6:4 | =C6:3 G5:1 | Ab5:3 G5:1 | D6:4 | Eb6:4 | F6:3 Ab6:1 | G6:3 Eb6:1 | C6:3 F6:1 | G6:4 | =F5:3 C6:1 | Db6:3 C6:1 | G5:4 | Ab5:4 | Db6:3 F6:1 | C6:3 Ab5:1 | G5:3 E5:1 | F5:4"
    b.vn1(of, d, 4.5, start=272, copies=4, xf=.08); b.vn2(of, d, 3.5, start=272, tr=-12, copies=3, xf=.08); b.trumpets(of.replace('F6', 'F5').replace('Ab6', 'Ab5').replace('G6', 'G5').replace('Eb6:3', 'Eb5:3').replace('Eb6', 'Eb5').replace('Db6', 'Db5').replace('C6', 'C5').replace('D6', 'D5').replace('Bb5', 'Bb4').replace('F5:3 C5', 'F4:3 C5').replace('G5:4 | Ab5:4 |', 'G4:4 | Ab4:4 |').replace('G5:3 E5:1 | F5:4', 'G4:3 E4:1 | F4:4'), d, 0, start=272, n=3)
    low = "C4:3 F3:1 | E3:3 F3:1 | Bb3:4 | Ab3:4 | F3:4 | Eb3:4 | Db3:4 | E3:4 | Eb3:4 | Eb3:4 | F3:4 | G3:4 | Ab3:4 | Bb3:4 | C4:4 | C4:4 | =C4:3 F3:1 | E3:3 F3:1 | Bb3:4 | Ab3:4 | F3:4 | Ab3:4 | G3:4 | F3:4"
    b.bones(low, d, 1.5, start=272, n=4); b.horns(low, d, 1.5, start=272, n=4); b.tuba("F1:4 E1:4 Bb1:4 Ab1:4 F1:4 Eb2:4 Db2:4 C2:4 C2:8 D2:4 Eb2:4 Db2:4 Eb2:4 F1:4 E1:4 F1:4 E1:4 Bb1:4 Ab1:4 Db2:4 C2:8 F1:4", d, -1.5, start=272)
    b.chorale(hF, d, 2, 272, 'a', ranges=dict(RANGES, S=(67, 82)), onset=('d', 's', 'r', 'n', 'v', 'k'), retie=False, acc=1.5); b.drums(272, bars(P2, 23), .95, 1); b.drums(364, ['ODDDODDD'], 1., 1.5); b.timp(stabs(T, "F2:1.5 F2:.5 F2:2 | E2:3 C3:1 | Bb2:4 | G#2:3 G#2:1 | F2:4 | D#2:4 | C#3:4 | C3:2 C3:1 C3:.5 C3:.5 | C3:4 | C3:4 | D3:4 | D#3:2 D#3:1 D#3:1 | C#3:4 | D#3:4 | F2:4 | E2:2 E2:.5 E2:.5 E2:.5 E2:.5 | F2:1.5 F2:.5 F2:2 | E2:3 C3:1 | Bb2:4 | G#2:3 G#2:1 | C#3:4 | C3:4 | C3:2 C3:1 C3:1 | F2:4", 272, vel=.9, dur=2.), 1.5)
    for i, m in enumerate(('F3', 'C4', 'Bb3', 'G#3', 'F3', 'D#4', 'C#4', 'C4', 'C4', 'G#3', 'D4', 'D#4', 'C#4', 'D#4', 'F3', 'E3', 'F3', 'C4', 'Bb3', 'G#3', 'C#4', 'C4', 'E3', 'F3')):
        if i % 2 == 0 or i in (13, 15): b.bell(272+4*i, m, .74, -4)
    for q in (272, 288, 304, 336): b.cym(float(T(q)), 'hit', .95, -4)
    # G 92-99: fire on the water, and round again
    engine("Fm:8 Gb/F:4 Fm:4 Fm:8 C:8", 368, lin((368, .84), (392, .72), (400, .84)), cyc='abab'); b.choir_hits([(368, 2.2, 'Fm'), (371, .8, 'Fm'), (372, 1.4, 'Eo7/F'), (376, 2.2, 'Gb'), (379, .8, 'Gb'), (380, 2.4, 'Fm')], [(368, .96), (384, .8)], 1.5, tops=[72, 72, 73, 73, 73, 72]); b.chorale("Fm:4 Db/F:4 C7sus4:4 C:4", [(384, .3), (392, .5), (400, .95)], 0, 384, 'u>a')
    b.bones("C4:3 F3:1 | E3:3 F3:1 | Gb3:4 | F3:4 | F3:8 | C3:8", [(368, .92), (384, .6), (392, .6), (400, .95)], 0, start=368, n=3); b.horns("C4:3 F3:1 | E3:3 F3:1 | Db4:4 | C4:4 | Ab3:4 F3:4 | F3:4 E3:4", [(368, .92), (384, .5), (392, .6), (400, .95)], 0, start=368); b.tuba("F1:24 C2:8", [(368, .85), (384, .6), (400, .9)], -3, start=368)
    b.drums(368, bars(P1, 4), .9); b.drums(384, ['O.dcD.dc', 'O.d.D.dd', 'O.DdO.Dd', 'ODDDODDD'], lin((384, .74), (400, 1.)), .5); b.timp_roll(392, 400, 'C3', [(392, .1), (399.7, .95)], -2); b.cym(float(T(400)), 'swell', 1., -3); b.cym(float(T(368)), 'hit', .9, -5); b.bell(368, 'F3', .8, -3); b.bell(384, 'F3', .7, -4)
    b.timp(stabs(T, "F2:1.5 F2:.5 F2:2 | F2:3 C3:1 | F2:4 | F2:1.5 F2:.5 F2:2 | F2:4 | F2:3 F2:1", 368, vel=.84, dur=2.), 1)
    return b, dict(target=-15.5, loop=True, pre=9., bpm=160, bpb=4, eq=[(200, -2., .8), (420, -1.5, .9), (3300, -1.5, .8)], thr=-19, ratio=2., drive=-3, info=dict(sections=dict(fire=0, seraph=12., vow=36., sighs=60., eye=84., everything=102., embers=138.)))

# ================================================================ cues
def boss_intro():
    """30.0 s = 20 bars of the phase-one pulse; boss1 may start exactly at 30.0"""
    T = Tempo(60, 30); b = Band(T, rt=7., dark=1.05, seed=71)
    hum(b, 38, 0, 15, [(0, .3), (10, .5), (15, .3)], -5); b.choir('B', "D2:11.5", [(0, .10), (6, .36), (12, .4)], -2, 'u>o', start=.5); b.choir('T', "A2:9 Bb2:2.5", [(0, .08), (6, .34), (12, .4)], -3, 'u>o', start=.5); b.bell(.4, 'D3', .5, -5)
    # someone is weeping at the far end of the nave
    b.solo_vn("A4:2.4 D4:1.5 | C#4:2.5 D4:1.5 | G4:3 | F4:3.2", [(2, .3), (4.4, .62), (8, .5), (11, .72), (14, .5), (16, .3)], 3, start=2.0, soft=.2); b.trem('vas', "A3:6 Bb3:2 A3:4", [(4, .03), (10, .3), (19, .5)], -6, start=4, soft=1.)
    b.vc("D3:4 Eb3:2.5 E3:2 F3:1.6", [(12, .1), (18, .5), (22, .95)], -1, start=12, soft=.8); b.cb("D2:4 Eb2:2.5 E2:2 F2:1.6", [(12, .1), (18, .5), (22, .95)], -1, start=12, soft=.8); b.chorale("Dm:4 Ebo7:2.5 Eo7:2 Bb/F:1.6", [(12, .1), (18, .5), (22, 1.)], 0, 12, 'u>a', top=[69, 72, 76, 77])
    b.bones("D3:4 Eb3:2.5 E3:2 F3:1.6", [(13, .05), (18, .4), (22, .95)], -2, start=12, soft=.8); b.timp_roll(16, 22, 'Bb2', [(16, .03), (21.8, .95)], -2); b.cym(22.05, 'swell', .95, -2); b.trem('vns', "A5:4 C6:2.5 Db6:2 D6:1.6", [(12, .05), (18, .4), (22, .9)], -4, start=12, soft=.8)
    # wings
    b.taiko([(22.1, 'O', 1.), (22.1, 'D', .95)], 1.5); b.timp([(22.1, 38, 1.)], 1); b.gong(22.1, .7, -4); b.bell(22.1, 'D3', .8, -3); b.chorale("Eb/D:2.4 Dm:2.3", [(22, 1.), (24.6, .9), (26.8, .3)], 2, 22.1, 'a', top=[79, 77], onset=('d', ''), acc=2.)
    b.bones("Bb3:2.4 A3:2.2", [(22, 1.), (26.8, .4)], .5, start=22.1, n=3); b.horns("G4:2.4 F4:2.2", [(22, 1.), (26.8, .4)], .5, start=22.1, n=4); b.tuba("D2:4.6", [(22, .95), (26.8, .4)], -2, start=22.1); b.trumpets("Eb5:2.4 D5:2.2", [(22, .95), (26.8, .3)], -2, start=22.1); b.cb("D2:7.9", [(22, .9), (26, .5), (30, .8)], -1, start=22.1); b.vn1("G5:2.4 F5:2.2", [(22, 1.), (26.8, .3)], 1, start=22.1)
    U = Tempo(120, 6); e = lambda s_, v: [(27+q[0], q[1], q[2]) for q in v]; b.taiko([(27+i*.25, k, v) for i, k, v in ((0, 'O', .8), (3, 'D', .6), (6, 'O', .85), (8, 'D', .7), (9, 'D', .78), (10, 'D', .86), (11, 'D', .94))], 0); b.spic([(27+i*.25, m, .5+.035*i, .12) for i in range(12) for m in (38+[0, 0, 3, 0, 1, 0][i % 6],)], 0); b.spic([(27+i*.25, m, .5+.035*i, .12) for i in range(12) for m in (26+[0, 0, 0, 0, 1, 0][i % 6],)], -1, 'cb', copies=1); b.timp_roll(28, 30, 'A2', [(28, .05), (29.95, .9)], -3); b.cym(30., 'swell', .9, -4)
    return b, dict(target=-17, length=36., fade=5., bpm=120, bpb=3, eq=[(230, -1.5, .8), (3300, -1, .8)], thr=-20, info=dict(cues=dict(wings=22.1, pulse=27.0, handover=30.0), next='boss1'))

def phase2_intro():
    """13.5 s = 9 bars; boss2 may start exactly at 13.5"""
    T = Tempo(60, 13.5); b = Band(T, rt=6.5, dark=1., low=.8, seed=81)
    b.taiko([(0, 'O', 1.), (.01, 'D', .95)], 1.5); b.timp([(.0, 38, 1.)], 1); b.gong(0, .6, -5); b.bell(0, 'D3', .8, -3); b.choir_hits([(0, 1.3, 'Dm')], 1., 2, tops=[77]); b.brass_hit([(0, m, 1., .8) for m in (38, 45, 50, 57, 62, 65, 69, 74)]+[(0, 26, .95, .8)], 1, 'hn tb tp tu')
    b.cb("D2:6.1 Db2:3.4 C2:2.5", [(0, .8), (3, .35), (8, .7), (12, 1.)], -1, start=0); b.solo_vn("A4:1.3 D4:.8 C#4:1", [(.8, .3), (2, .7), (3.6, .6), (5, .2)], 3, start=1., soft=.15)
    # it burns: everything climbs towards C, the door of F minor
    up = [(4., .06), (8, .42), (11, .82), (12, 1.)]; b.chorale("Dm:2 Bbm/Db:2 Gh7/Db:1.4 C7b9:2.5", up, 1.5, 4.1, 'u>a', top=[69, 70, 73, 76], ranges=dict(RANGES, S=(65, 79)), xf=.4, retie=False)
    b.trem('vns', "A4:1 D5:1 Db5:1 F5:1 G5:.7 Bb5:.7 C6:.9 Db6:.8 E6:.8", up, -1.5, start=4.1); b.trem('vas', "F4:2 F4:1 Bb4:1 Bb4:.7 Db5:.7 E5:1.2 G5:1.3", up, -2, start=4.1); b.trem('vcs', "D3:2 Db3:2 Db3:1.4 C3:2.5", up, -2, start=4.1)
    b.bones("D3:2 Db3:2 Db3:1.4 C3:2.5", up, -1, start=4.1, soft=.6, n=3); b.horns("F3:2 F3:2 G3:1.4 Bb3:1.2 Db4:1.3", up, -1, start=4.1, soft=.6, n=4); b.trumpets("_:4 Db4:1.4 E4:1.2 G4:1.3", up, -2, start=4.1); b.tuba("D2:2 Db2:2 Db2:1.4 C2:2.5", up, -3, start=4.1)
    b.timp_roll(5, 12., 'C3', [(5, .04), (9, .4), (11.9, 1.)], 0); b.cym(12.02, 'swell', 1., -1)
    for t, m, v in ((5.2, 'C4', .4), (7.6, 'C#4', .5), (9.4, 'C4', .6), (10.7, 'C#4', .7), (11.5, 'C4', .8)): b.bell((t,), m, v, -4)
    b.taiko([(6, 'O', .4), (7.5, 'O', .5), (8.6, 'D', .5), (9.4, 'O', .6), (10.1, 'D', .6), (10.6, 'D', .66), (11., 'D', .74), (11.3, 'D', .8), (11.6, 'D', .86), (11.8, 'D', .92)], 0)
    # a breath with no floor under it, then the new pulse
    b.taiko([(12.01, 'O', 1.), (12.01, 'D', 1.)]+[(12+i*.1875, 'D' if i < 7 else 'O', .7+.04*i) for i in range(4, 8)], 1.5); b.timp([(12.01, 36, 1.), (12.75, 36, .8), (13.125, 36, .9), (13.3125, 36, .95)], 1); b.brass_hit([(12.01, m, 1., .3) for m in (36, 48, 55, 60, 64, 70, 73)], 1, 'hn tb tp')
    return b, dict(target=-16.5, length=19.5, fade=5., bpm=160, bpb=4, eq=[(210, -2, .8), (3300, -1.5, .8)], thr=-19, info=dict(cues=dict(burst=0., hit=12.0, handover=13.5), next='boss2'))

def victory():
    """the light goes home. The E that never resolved finally rises to F sharp"""
    T = Tempo(60, 24); b = Band(T, rt=7.2, dark=1.05, seed=91)
    h = "Fm:4 Db:4 A7sus4:1.6 A7:2.2 D:4 Gm/D:3.2 D:4.5"; d = [(0, .84), (3, .6), (6, .42), (10, .46), (12, .66), (15, .52), (17, .5), (20, .4), (23.5, .08)]
    b.taiko([(0, 'O', .8)], -1); b.bell(0, 'F3', .7, -4); b.gong(0, .4, -8); b.pads(h, d, 0, 0, top=[72, 77, 74, 73, 74, 74, 74], ranges=dict(S=(66, 81), A=(61, 74), T=(53, 67), B=(43, 57)), soft=.25); b.chorale(h, d, 0, 0, 'u>a', top=[72, 73, 69, 69, 69, 70, 69], att=.3)
    b.solo_vc("Ab3:2 F3:1.8 | E3:3.8 | F#3:4 | G3:1.6 Bb3:1.6 | A3:4.4", [(4, .4), (7, .62), (10, .7), (12.4, .86), (15, .6), (17.6, .72), (20, .5), (23.6, .1)], 4, start=4.2, soft=.15); b.horns("_:11.8 A3:4 Bb3:3.2 A3:4", [(11, .2), (13, .46), (20, .3), (23.4, .06)], -4, start=0, n=2, soft=.4)
    b.harp([(11.8, 38, .5, 6), (12.2, 45, .42, 6), (12.6, 50, .42, 6), (13.0, 54, .44, 6), (13.4, 57, .42, 6), (13.9, 62, .44, 6), (19.0, 38, .42, 6), (19.5, 57, .36, 6), (20.1, 62, .36, 6), (20.8, 66, .34, 6)], 0); b.bell((19.,), 'D3', .5, -5); b.cym(11.9, 'swell', .5, -8); b.timp([(0, 41, .7), (11.8, 38, .45), (19., 38, .32)], -2)
    return b, dict(target=-18.5, length=27., fade=4., bpm=60, bpb=4, eq=[(230, -1.5, .8), (3200, -1, .8)], thr=-20, info=dict(cues=dict(light_home=11.8)))

def ending():
    """the Oath in the major. one cello, then everyone who was forbidden to sleep"""
    T = Tempo(60, 72, [(0, .98), (15, 1.), (27, 1.03), (42, 1.0), (47, .92), (51, .96), (72, .94)], sway=.07, per=12); b = Band(T, rt=6.2, dark=1.05, seed=101)
    b.harp(stabs(T, "D3:1 A3:1 E4:1", 0, vel=.42, dur=5), 0)
    b.solo_vc("D3:2 A3:1 | B3:2 A3:1 | E3:3 | F#3:3 | =D3:2 A3:1 | D4:2 B3:1 | G3:3 | A3:2.8", [(3, .42), (6, .6), (9, .64), (12, .46), (15, .5), (18, .74), (21, .56), (27, .36)], 4, start=3, soft=.12)
    b.pads("D:3 G/B:3 Em7/G:3 A:3", [(15, .06), (19, .36), (23, .40), (27, .42)], -3, 15, soft=1.2, ranges=dict(S=(62, 76), A=(57, 69), T=(50, 64), B=(42, 55)))
    m1 = "A4:2 E5:1 | F#5:2 E5:1 | B4:3 | C#5:3 | =B4:2 D5:1 | A5:2 F#5:1 | E5:2 C#5:1 | D5:3"; d = [(27, .44), (31, .68), (36, .60), (39, .72), (42.5, 1.), (46, .82), (50, .66), (54, .5)]
    b.vn1(m1, d, 3.5, start=27, copies=3); b.vn2(m1, d, 0, start=27, tr=-12); h = "A/C#:3 D:3 G/B:3 A:3 | G:3 D/F#:3 A7sus4:2 A7:1 Bm:3"; b.pads(h, d, -1.5, 27, ranges=dict(S=(62, 74), A=(57, 69), T=(50, 64), B=(42, 55)), gains=dict(S=-3, A=-1)); b.chorale(h, d, -2, 27, 'u>a', ranges=dict(RANGES, S=(62, 76)))
    b.horns("E3:3 F#3:3 G3:3 E3:3 | G3:3 A3:3 E3:3 F#3:3", [(33, .2), (42, .66), (51, .36)], -4, start=27, n=2, soft=.4); b.harp(stabs(T, "C#3:1 A3:1 E4:1 | D3:1 A3:1 F#4:1 | B2:1 G3:1 D4:1 | A2:1 E3:1 C#4:1 | G2:.5 D3:.5 B3:.5 D4:.5 G4:1 | F#2:.5 D3:.5 A3:.5 D4:.5 F#4:1 | A2:1 E3:1 G3:1 | B2:1 F#3:1 D4:1", 27, vel=.44, dur=3.5), 0); b.timp_roll(39, 42.2, 'A2', [(39, .03), (42, .42)], -6); b.cym(float(T(42)), 'swell', .4, -8)
    # one last cloud, and then the flower
    b.pads("G:3 Gm:3 D:9", [(51, .5), (54, .44), (57, .44), (61, .36), (66, .06)], -2, 51, top=[71, 70, 69], ranges=dict(S=(62, 76), A=(57, 69), T=(50, 64), B=(42, 55))); b.chorale("G:3 Gm:3 D:9", [(51, .4), (56, .36), (60, .34), (66, .05)], -3, 51, 'u', ranges=dict(RANGES, S=(62, 74)))
    b.solo_vc("B3:3 | Bb3:3 | A3:2.8 | =E3:2.6 F#3:5", [(51, .5), (54, .66), (57, .5), (60, .4), (62.6, .5), (67.6, .08)], 4, start=51); b.harp(stabs(T, "D3:1 A3:1 D4:1 | F#4:2 A4:1 | E5:2.4 F#5:3", 57, vel=.40, dur=6), 0); b.bell(57, 'D3', .4, -7); b.piano([(float(T(62.4)), 76, .26, 6), (float(T(64.8)), 78, .24, 7)], -2)
    return b, dict(target=-19, length=76., fade=4., bpm=60, bpb=3, eq=[(230, -1.5, .8), (3200, -1, .8)], thr=-21)

def death():
    T = Tempo(60, 6); b = Band(T, rt=6., dark=1.3, seed=111)
    b.taiko([(0, 'O', .95)], 1); hits(b.st('tai'), 'bd2', [(0, None, .8)], seed=5, gain=-1, trans=-7, filt='hit_f', shelf=(400, 16)); b.gong(.02, .5, -6, tr=-9); b.bell((.03,), 'D3', .5, -4)
    b.cb("Bb1:1.6 A1:1.4 Ab1:2.6", [(0, .8), (2, .6), (5.4, .1)], 0); b.chorale("Bbm:1.6 A:1.4 Dm:2.6", [(0, .6), (1.5, .66), (3, .56), (5.6, .06)], 0, .05, 'a>u', ranges=LOW, cast=dict(S='A')); b.solo_vc("F3:.9 E3:.9 C#3:1.1 D3:2.4", [(0, .8), (1.5, .74), (3, .6), (5.4, .1)], 4, start=.15)
    b.bones("Bb2:1.6 A2:1.4 D2:2.4", [(0, .5), (2, .4), (5, .05)], -4, start=.05)
    return b, dict(target=-18, length=7.6, fade=2.4, bpm=60, bpb=4, eq=[(230, -1, .8)], thr=-20)

# ================================================================ driver
# the console. per piece: stem -> dB, or dict(gain, eq, auto=[(s, dB)..]); keys with _ override the piece's own mix options
CHL, CHW = [(620, -3., .9), (1650, 4., 1.2), (2800, 3., .8)], [(720, -2.5, .9), (3100, 3.5, .8)]
CHQ = [(560, -1.5, .9), (1650, 3., 1.2), (2650, -4.5, .8)]                 # men, pianissimo: the ring of the voice stays closed
BRZ = [(1600, 3.5, 'hs')]
DRM = [(300, -2, .8), (2600, 8., 'hs')]
TRIM = dict(
 boss1=dict(chl=dict(gain=-2, eq=CHL, auto=[(0, 3), (11, 0), (36, 0), (38, -1), (59, 0), (150, 0)]), chw=dict(gain=-1, eq=CHW), tai=dict(gain=-.5, eq=DRM), tim=dict(eq=[(1200, 4, 'hs')]), ost=dict(gain=1.5, eq=[(2200, 4, 'hs')]), hn=dict(eq=BRZ), tb=dict(eq=BRZ), tu=dict(eq=BRZ), prc=10, svn=dict(gain=1.5), svc=dict(gain=2), vn1=1, vn2=1,
   _ride=[(0, 5.5), (10, 4.5), (13, 2), (34, 0), (36, 0), (39, 3.5), (57, 2.5), (60, 0), (84, 0), (87, 3.5), (97, 3), (102, 0), (138, 0), (147, 4.5), (150, 5.5)], _air=2., _eq=[(210, -1, .8), (680, -2.8, .75), (2400, 2., 'hs')]),
 boss2=dict(chl=dict(gain=-2.5, eq=CHL, auto=[(0, 0), (11.5, 0), (12.5, -7), (23, -7), (24.5, 0), (35.5, 0), (36.5, -9), (47, -8), (48.5, 0), (150, 0)]), chw=dict(gain=-1.5, eq=CHW, auto=[(0, 0), (11.5, 0), (12.5, -7), (23, -7), (24.5, 0), (35.5, 0), (36.5, -9), (47, -8), (48.5, 0), (150, 0)]),
   tai=dict(gain=-1, eq=DRM, auto=[(0, 0), (35.8, 0), (36.2, -3), (47, -3), (48.2, 0), (59.8, 0), (60.2, -2), (72, -1), (83, 0), (150, 0)]), tim=dict(eq=[(1200, 4, 'hs')]), ost=dict(gain=1.5, eq=[(2200, 4, 'hs')]), hn=dict(eq=BRZ), tb=dict(eq=BRZ), tu=dict(eq=BRZ), tp=dict(auto=[(0, 0), (35.5, 0), (36.5, -5), (47, -5), (48.5, 0), (150, 0)]), prc=11, svn=1.5, vn1=1, vn2=1, bel=1.5,
   _ride=[(0, .5), (11, 0), (12.5, -1.5), (24, -.5), (35.5, 0), (37, -2), (47, -1.5), (49, -.5), (59.5, -.5), (61, -2.5), (83, .5), (85, 1), (100, .5), (102.5, 1.2), (137, 1), (139, .5), (150, .5)], _air=2., _eq=[(200, -1, .8), (680, -2.8, .75), (2400, 1.5, 'hs')]),
 boss_intro=dict(chl=dict(gain=-1.5, eq=CHL), chw=dict(eq=CHW), tai=dict(gain=-2, eq=DRM), hn=dict(eq=BRZ), tb=dict(eq=BRZ), ost=dict(gain=2, eq=[(2200, 4, 'hs')]), prc=6, svn=1.5, _air=2., _eq=[(220, -1, .8), (680, -2.5, .75), (2400, 1.5, 'hs')]),
 phase2_intro=dict(chl=dict(gain=-2, eq=CHL), chw=dict(gain=-1, eq=CHW), tai=dict(gain=-3, eq=DRM), hn=dict(gain=-1.5, eq=BRZ), tb=dict(gain=-2, eq=BRZ), tim=-1.5, prc=5, svn=1.5, _air=2., _target=-16.5, _ride=[(0, -3), (1.2, -1.5), (3, 0), (11.6, 0), (11.98, -1.5), (13.5, -1), (19, -1)], _eq=[(220, -1, .8), (680, -2.5, .75), (2400, 1.5, 'hs')]),
 title=dict(chl=dict(gain=-.5, eq=CHQ), chw=dict(eq=CHW), hrp=4, svc=.5, prc=14, _air=1.5), opening=dict(chl=dict(gain=-.5, eq=CHQ), chw=dict(eq=CHW), tai=dict(gain=-2, eq=DRM), tim=-1, prc=5, hrp=5, svc=1, svn=4, bel=2, _air=2., _eq=[(230, -1, .8), (650, -2, .75), (2400, 1.5, 'hs')]),
 oathflame=dict(hrp=dict(gain=-11), svc=dict(gain=1), svn=dict(gain=5), vn1=3, vn2=3, va=3, vc=3, cb=3, chw=4, pno=2, _air=1.), explore=dict(cb=-4, org=-2, vc=2, va=5, air=4, chl=dict(gain=3, eq=CHQ), chw=5, hrp=-3, svc=5, svn=5, bel=3, prc=2, _air=1., _target=-22),
 victory=dict(chl=dict(gain=-2, eq=CHQ), chw=dict(gain=-.5, eq=CHW), svc=1.5, hrp=1, _air=1.), ending=dict(chl=dict(gain=-2, eq=CHQ), chw=dict(eq=CHW), svc=2.5, hrp=1, pno=8, prc=14, _air=1.5), death=dict(chl=dict(eq=CHL), tai=dict(eq=DRM), svc=1))
def keep(name, b, o):
    """store the played stems so a mix can be redone without the players"""
    d = f'{WIP}/stems/{name}'; os.makedirs(d, exist_ok=True); [os.remove(d+'/'+f) for f in os.listdir(d)]; m = {}
    for k, x in b.x.stems.items(): p = float(np.abs(x).max())+1e-9; m[k] = p; np.save(f'{d}/{k}.npy', (x/p*32767).astype('i2'))
    json.dump(dict(peak=m, set=b.x.set, rv=b.x.rv, n=b.x.n, L=b.x.L, o=o), open(d+'/set.json', 'w'))
def recall(name):
    d = f'{WIP}/stems/{name}'; j = json.load(open(d+'/set.json')); x = Mix(1); x.n, x.L, x.rv, x.set = j['n'], j['L'], tuple(j['rv']), j['set']; x.stems = {k: np.load(f'{d}/{k}.npy').astype('f4')*(p/32767) for k, p in j['peak'].items()}
    class B: pass
    b = B(); b.x = x; b.report = lambda: None; return b, j['o']
def finish(name, b, o):
    t0 = time.time(); o = {**o, **{k[1:]: v for k, v in TRIM.get(name, {}).items() if k[0] == '_'}}
    if 'rv' in o: b.x.rv = tuple(o['rv'])
    for k, v in TRIM.get(name, {}).items():
        if k in b.x.set: v = v if isinstance(v, dict) else dict(gain=v); b.x.set[k] = {**b.x.set[k], **v, 'gain': b.x.set[k]['gain']+v.get('gain', 0)}
    y = b.x.render(wet=o.get('wet', 0)); b.report(); L = b.x.L; y = ride(y, o['ride']) if o.get('ride') else y; info = dict(file=name+'.ogg', bpm=o['bpm'], beats_per_bar=o['bpb'], loop=bool(o.get('loop')))
    if o.get('loop'):
        T = o.get('pre', 9.); z = unroll(y, L, T); info.update(loop_start=T, loop_end=round(T+L/SR, 6)); ref = slice(int(T*SR), None)
    else:
        n = int(o['length']*SR); z = y[:n].copy() if len(y) >= n else np.pad(y, ((0, n-len(y)), (0, 0))); f = int(o.get('fade', 2.)*SR); z[-f:] *= np.cos(np.linspace(0, np.pi/2, f))[:, None]**2; info.update(loop_start=0., loop_end=o['length']); ref = None
    z = master(z, o['target'], o.get('eq', ()), o.get('thr', -20), o.get('ratio', 1.7), o.get('drive', 0), o.get('air', -1.5), ref=ref); info['lufs'] = round(float(lufs(z[ref] if ref else z)), 1); info.update(o.get('info', {}))
    if o.get('fade') and not o.get('loop'): z[-32:] *= np.linspace(1, 0, 32)[:, None]
    write_ogg(f'{OUT}/{name}.ogg', z); import soundfile as sf; sf.write(f'{WIP}/{name}.wav', z, SR); json.dump(info, open(f'{WIP}/{name}.json', 'w')); print(name, info, 'mix+master %.0fs' % (time.time()-t0), flush=True)
    return z
GAIN = dict(title=3.0, opening=1.0, explore=3.0, oathflame=2.5, boss_intro=1.5, boss1=1.5, phase2_intro=1.0, boss2=1.0, victory=2.0, ending=2.5, death=0.0)      # dB in the game mix, from recordings of real play (pipeline/qa_sound.py); core/sfx.gd adds it
UNDER = dict(title=-6, opening=-2.5, explore=-6, oathflame=-6.5, boss_intro=-7, boss1=-8, phase2_intro=-6.5, boss2=-12, victory=-8.5, ending=-8.5, death=0)      # dB it steps back under a voice, so that words stand 6-9 dB above it
def collect():
    order = ['title', 'opening', 'explore', 'oathflame', 'boss_intro', 'boss1', 'phase2_intro', 'boss2', 'victory', 'ending', 'death']; j = {}
    for n in order:
        p = f'{WIP}/{n}.json'
        if os.path.exists(p): j[n] = json.load(open(p)); j[n]['gain'] = GAIN.get(n, 0.0); j[n]['under'] = UNDER.get(n, -6)
    json.dump(j, open(OUT+'/music.json', 'w'), indent=1)
if __name__ == '__main__':
    for n in [a for a in sys.argv[1:] if a[0] != '-']:              # -m: remix the stored stems only
        t0 = time.time()
        if '-m' in sys.argv: b, o = recall(n)
        else: WRAP[0] = {'title': 122, 'explore': 180, 'oathflame': 90, 'boss1': 150, 'boss2': 150}.get(n, 0)*SR; b, o = globals()[n](); keep(n, b, o)
        print(n, 'played in %.0fs' % (time.time()-t0), flush=True); finish(n, b, o)
    collect()
