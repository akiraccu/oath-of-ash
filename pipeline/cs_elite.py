"""One more cue for the score, in its own language: a Vigil has seen the knight. 60 s loop at 96, three in a bar, D minor with its flat second leaning on it.
The Seraph motif is only hinted at in the low brass; nothing here may be bigger than the boss.   python pipeline/cs_elite.py   ->  game/cutscene/elite.ogg + elite.json"""
import json, os, sys
from music_score import *
import music_score as SC

def elite():
    T = Tempo(96, 96, [(0, 1.), (44, 1.), (48, .985), (52, 1.), (90, 1.01), (96, 1.)], total=60.); b = Band(T, rt=5.4, dark=1.05, low=.85, seed=131)
    v = lin((0, .40), (24, .50), (48, .58), (72, .64), (88, .60), (96, .42))
    # the engine: cellos and basses, dry, close to the string
    h = "Dm:12 Gm/D:3 Dm:6 A7/C#:3 " + "Dm:9 Eb:3 Dm:6 A7/C#:6 " + "Gm/Bb:6 Dm/A:6 Eb:6 A7:6 " + "Dm:12 Eb:6 Dm:6"
    b.spic(cells(T, h, 0, 38, 'abac', v), 0); b.spic(cells(T, h, 0, 26, 'papb', v, lo=24), -2, 'cb', copies=1); b.spic(cells(T, "Gm/Bb:6 Dm/A:6 Eb:6 A7:6 Dm:12", 48, 50, 'bcbc', lin((48, .30), (60, .46), (72, .56), (84, .3))), -4, 'vas', 'va')
    # the heart behind the armour
    b.drums(0, bars(['O.....', '..d...', 'O..d..', '....d.'], 8), lin((0, .46), (24, .55)), -2); b.drums(24, bars(['O..d..', '..d..d', 'O..d..', 'o..dd.'], 8), lin((24, .55), (48, .66)), -2); b.drums(48, bars(['O..d.d', 'o.d..d', 'O..d.d', 'o.dd.d'], 8), lin((48, .62), (71, .80)), -1.5); b.drums(72, bars(['O..d..', 'o..d..', 'O.....', '..d...'], 8), lin((72, .72), (95, .42)), -2)
    b.timp(stabs(T, "D2:3 _:6 D2:2.5 D2:.5 | D2:3 _:3 D2:3 A2:3 | D2:3 _:3 Eb2:3 D2:3 | D2:6 A2:3 A2:1.5 A2:1.5 | Bb2:3 _:3 A2:3 _:3 | Eb2:3 _:3 A2:3 A2:1 A2:1 A2:1 | D2:6 _:3 D2:3 | Eb2:6 D2:6", 0, vel=.46, dur=2.5), -3)
    # something leans over the note
    b.trem('vas', "D4:9 Eb4:3 D4:12 | D4:9 Eb4:3 D4:6 C#4:6 | D4:12 Eb4:6 C#4:6 | D4:12 Eb4:6 D4:6", [(0, .10), (10, .34), (14, .14), (33, .36), (40, .24), (60, .42), (71, .56), (76, .20), (88, .32), (96, .10)], -6)
    b.trem('vns', "A5:6 Bb5:6 | G5:6 A5:6", [(48, .05), (58, .30), (66, .34), (71.5, .52)], -8, start=48, soft=.9)
    b.cb("D2:24 | D2:9 Eb2:3 D2:6 C#2:6 | Bb1:6 A1:6 Eb2:6 A1:6 | D2:12 Eb2:6 D2:6", [(0, .30), (36, .42), (60, .5), (71, .62), (76, .36), (96, .30)], -4)
    b.bones("A2:2 D2:1 | C#3:2 D3:1 | _:6 | A2:2 D2:1 | G3:3 | F3:3 | E3:3", [(24, .32), (29, .46), (36, .36), (42, .54), (47.5, .4)], -4, start=24, soft=.5); b.horns("D4:2 Bb3:1 | F3:3 | C4:2 A3:1 | F3:3 | G3:2 Bb3:1 | Eb4:3 | E4:3 | C#4:3", [(48, .38), (54, .5), (60, .46), (71.5, .74)], -4, start=48, soft=.4)
    b.choir('B', "D3:12 Eb3:6 D3:6", [(72, .30), (80, .42), (86, .46), (95, .10)], -5, 'u>o', start=72); b.choir('T', "A3:12 Bb3:6 A3:6", [(72, .22), (80, .38), (86, .42), (95, .08)], -6, 'u>o', start=72)
    b.solo_vc("A3:3 D3:3 | C#4:2 D4:1 | G3:3", [(73, .3), (78, .55), (82, .5), (84, .2)], 1, start=72, soft=.3); b.cym(float(T(72)), 'swell', .5, -8); b.gong(float(T(72)), .32, -9); b.bell(72, 'D3', .4, -8); b.bell(24, 'D3', .3, -10)
    return b, dict(target=-19.5, loop=True, pre=7.5, bpm=96, bpb=3, eq=[(210, -2., .8), (420, -1, .9), (3300, -1.5, .8)], thr=-22, ratio=1.8, drive=-6)

if __name__ == '__main__':
    SC.OUT = ROOT + '/game/cutscene'; SC.TRIM['elite'] = dict(tai=dict(gain=-1.5, eq=SC.DRM), ost=dict(gain=1.5, eq=[(2200, 3, 'hs')]), hn=dict(eq=SC.BRZ), tb=dict(eq=SC.BRZ), prc=4, svc=1.5, _air=1.)
    SC.WRAP[0] = 60*SR; b, o = elite(); finish('elite', b, o); j = json.load(open(f'{WIP}/elite.json')); json.dump(j, open(ROOT+'/game/cutscene/elite.json', 'w'), indent=1); print(j)
