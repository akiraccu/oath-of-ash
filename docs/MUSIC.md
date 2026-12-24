# Music and ambience

Files: `game/audio/music/*.ogg` + `music.json`, `game/audio/amb/*.ogg` + `amb.json`. 44.1 kHz stereo Vorbis, already mastered. `Sfx.music(name, fade)` and `Sfx.ambience({bed: dB})` play them; `gain` = make-up in the game mix, `under` = dB the piece steps back under a voice (both set in `pipeline/music_score.py` from recordings of real play). `next` + `cues.handover` start the loop on the bar without anybody asking.

## Two motifs carry everything
- **The Oath** `D A | Bb A | E | F` - a rising fifth, a sigh, a fall, and an ember (E to F) that never resolves home. Solo cello in `title`, violin in `boss1`, all violins and trumpets in `boss2`.
- **The Seraph** `A D | C# D | G | F` - the Oath upside down: Valzein. Low brass. The two are written to sound together (`boss1` "together", `boss2` "everything").
- In `victory` and `ending` the E finally rises to **F#**. That is the only happy ending the score gives; do not play those two anywhere else.

## Cue sheet
| key | loop | bpm / meter | key | use |
|---|---|---|---|---|
| title | 122 s, from 9.0 | ~60, 3 | Dm | title screen, menus |
| opening | no, 78.5 s | free | Dm | opening cutscene, see cues |
| explore | 180 s, from 10.0 | free | Dm | field; sits under ambience |
| oathflame | 90 s, from 7.0 | 64, 3 | F / Dm | resting at an Oathflame, Oldren |
| boss_intro | no, 36 s | 60, then 120 | Dm | boss cutscene, hand over at **30.0** |
| boss1 | 150 s, from 9.0 | 120, 3/4 | Dm | phase 1 |
| phase2_intro | no, 19.5 s | free | Dm to C | phase change, hand over at **13.5** |
| boss2 | 150 s, from 9.0 | 160, 4/4 | Fm | phase 2 |
| victory | no, 27 s | free | Fm to D | boss dies; the light leaves him at 11.8 |
| ending | no, 76 s | ~60, 3 | D | epilogue e01-e03; full strings from 27, peak 42, last F# at about 65 |
| death | no, 7.6 s | - | Dm | YOU DIED |

**Loops.** Each loop file is a clean first pass followed by the first seconds of the steady state (with the previous pass still ringing). Play from 0, `loop = true`, `loop_offset = loop_start`; the file ends exactly at `loop_end`. Start at `loop_start` to enter without the opening silence.

**Opening** (start each voice file at the cue, seconds): n01 3.0, n02 9.5, n03 21.5, n04 36.5, n05 46.0, n06 54.0, n07 63.5. The sky falls at 33.1 (just after n03 ends). Final hit at **73.5**: cut to black / logo there, then only the tail. The same numbers are in `music.json` under `opening.cues`.

**Boss hand-overs.** One bar lasts 1.5 s in both phases. `boss_intro` hits at 22.1 (wings) and starts the pulse at 27.0; `boss1` begins on the downbeat at 30.0. `phase2_intro` bursts at 0.0, hits at 12.0; `boss2` begins at 13.5. The intro files keep ringing for 6 s after the hand-over, so start the loop on the second player and let the first one play out instead of fading it:
```gdscript
# when intro.get_playback_position() + AudioServer.get_time_since_last_mix() >= cues.handover
```
If the cutscene is skipped, `Sfx.music("boss1", 0.6)` works from cold. Leaving phase 1 mid-loop: start `phase2_intro` with a 0.1 s fade on the hit that triggers it; it masks the cut.

**Sections**, as playback position in the file (after the first pass, positions below 9 s come round again as position + 150): `boss1` breath 0, seraph 12, vow_violin 36, thirds 60, heart 84, together 102, coda 126. `boss2` fire 0, seraph 12, vow 36, sighs 60, eye 84, everything 102, embers 138.

**Levels** (integrated LUFS): title -19.5, opening -19, explore -22, oathflame -22, boss_intro -17, boss1 -16, phase2_intro -16.5, boss2 -15.5, victory -18.5, ending -19, death -18. True peak below -0.8 dBTP. Duck about 5 dB under Valzein's lines.

## Ambience beds (seamless, loop from 0)
| bed | length | LUFS | where, suggested dB |
|---|---|---|---|
| wind_night | 48 s | -27 | open ground, 0 |
| ravine_wind | 56 s | -26 | bridge, cliffs, -2 |
| cathedral_hum | 60 s | -29 | nave, 0 (low organ-like hum in D, in tune with the score) |
| water_drip | 44 s | -31 | crypt, cistern, -2 |
| ember_crackle | 36 s | -30 | near an Oathflame, 0 (or 3D from the flame) |

## Rebuild
`python pipeline/music_prep.py <pieces>` pre-renders the choir, `python pipeline/music_score.py <pieces>` plays, mixes, masters and rewrites `music.json`; add `-m` to remix stored stems after changing `TRIM`. `python pipeline/music_amb.py [beds]`. `python pipeline/music_check.py out.png files..` draws spectrum and loudness and checks the seams. Sample sources: `CREDITS_music.md`.
