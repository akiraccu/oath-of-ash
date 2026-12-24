# FLOW: from black to black

Main scene `core/boot.tscn` (`class_name Boot`). It owns the UI, the `Director` (cutscenes), the `Score` (sound direction) and one `stage` node. Everything that belongs to one journey lives under `stage` (world, knight, camera, seraph) or `director.sets` (film sets). Going back to the title frees both and builds them again; nothing is reset by hand.

```
black > loading (threaded) > TITLE > New Game  > OPENING 78 s > play
                               |   > Continue  > play at the checkpoint
play > fog gate > BOSS INTRO 29.9 s (retry 2.5 s) > fight > phase_break > PHASE 2 16.7 s (retry 5.3 s) > fight
     > last hit > VICTORY 25 s > play, the light waits at the altar > ENDING 76 s > CREDITS > TITLE
play > pause menu > quit to title (saves first)
play > death > core/game.gd respawns, Boot puts mood and beds back
```

## Who does what

| file | job |
|---|---|
| `core/boot.gd` | loading, building and tearing down a journey, title, New Game / Continue, fog gate, phase break, altar, credits |
| `cutscene/cine.gd` | `Cine`: a scene as data. Shots, cues, lines, fades. No nodes. |
| `cutscene/director.gd` | `Director`: plays a `Cine` on the game camera, skip, live crossfade, title cranes, name card |
| `cutscene/sets.gd` | `CineSets`: film sets from the world kit at y = 900 (statue, nave, field, chapel), sky with sun and moon, `Body` (a rig that acts) |
| `cutscene/opening.gd` | `CineOpening`: ten shots, then the real grave |
| `cutscene/boss_scenes.gd` | `CineBoss`: `intro(first)`, `phase2(first)`, `death()` |
| `cutscene/ending.gd` | `CineEnding`: the light flies into the black disc, morning, the flower |
| `cutscene/score.gd` | `Score`: area beds, explore with silences, oathflame proximity, distant sounds, ducking, low-pass |
| `cutscene/*.gdshader` | eclipse sky, the Primal Light, candle flame, flower |

## Writing a scene

```gdscript
var c := Cine.new("name", 12.0)
c.music = "boss_intro"; c.music_at = 0.0           # the director follows the track: a hitch cannot shift picture against music
c.shot(0.0, {"world": true, "hand": 0.2, "ease": 0.8, "blur": 0.06,
    "focus": func() -> Vector3: return rig.bone_pos(&"Head"),       # number, point, callable or [[time, any of these], ...] for a focus pull
    "k": [[pos, look_at, fov, roll], [pos2, look_at2, fov2, roll2]]})  # pos / look_at: Vector3 or callable; a fifth number = absolute time of the key
c.shot(5.0, {"sets": [S], "env": sky.env, "xfade": 1.2, "k": [...]})   # cut, or live crossfade (both pictures keep moving)
c.say(1.0, "b01", boss); c.sfx(2.0, "wing_burst", pos, 2.0); c.at(3.0, callable); c.fade(11.0, 1.0, 0.8)
c.done = func(skipped: bool) -> void: ...          # must build the COMPLETE end state from any moment
var skipped: bool = await director.play(c)
```

* Keys with absolute times form one continuous move (Hermite, tangents from the neighbours); without times they are spread evenly.
* `tick(T, delta)` runs every frame, `begin` once when a shot starts.
* World shots follow the exposure of the lighting department (`WorldMood.attr`), film sets are graded for exposure 1.0. `"exposure": 0.55` on a shot stops the lens down, needed wherever the camera looks away from the eclipse at sunlit stone.
* `CineBoss._stage()` turns the stage: phase 2 and his death always play with the eclipse and the angel behind him and at least 14 m from the walls, wherever the fight ended. Both scenes open on a cut, so the turn is never seen.
* `director.hold(true / false)` freezes picture, voice, music and actors in the middle of a scene; `Boot.focus()` uses it when the window loses the focus.
* Only the timeline knows `director.speed`; clips of actors run on their own clock. Fast-forward the opening and the ending if you like, never a scene with Valzein.
* The last key of a scene that ends without a cut is `director.gameplay_view()`.
* Skip: fade to black, voices and effects stop, `done(true)`, fade in. Whatever `done` does, the state leaves CUTSCENE and the camera goes back to `Game.cam`.

## Marks the scenes use (`World.mark`, +Z = facing)

`title_a`, `title_b` (cranes of 44 s, melting into each other), `grave` (floor of the pit), `spawn` (one step out of it), `vista`, `oldren`, `arena` (+ `World.arena_radius`), `fog`, `altar`. Moods asked for: `title hill arena1 arena2 ending` plus whatever `World.MOODS` says per area. `World.auto_area` is switched off, `World.area` drives beds, mood and area titles.

## Flags

`boss_met` (intro seen, retry is short), `boss_burned` (phase 2 seen), `boss_dead`, `light_returned`, `finished`.

## Sound

* Music, ambience and scene step back while words are spoken, by the speech times in voice.json (`Voice.room_for`, `Sfx._process`): words stand 6-9 dB above the rest. Subtitles end with the last word, not with the reverb (`Cine.SPOKEN`).
* Low-pass: pause 750 Hz, death 420 Hz, below a quarter of health sliding with the health; SFX are only dulled near death.
* Explore plays about 3.5 minutes, then 45 to 80 seconds of nothing but wind. Nave and arena have no exploration music at all.
* `cutscene/elite.ogg` (loop points in `elite.json`) plays while a Vigil hunts the knight. A track called `elite` in the music table would win over it.
* Lines spoken in play (`Voice.say` without a tail) also end with the last word: the file's `speech` times in `voice.json` decide.
* The word Valzein says over the dead is stopped when the knight wakes at the flame.

## Tests

```
pipeline/gd.sh run 110 res://tests/cs_shots.tscn -- --real --scene=opening --from=0 --to=78 --every=2 --out=name   # contact sheet, user://shots
   scenes: title opening intro intro2 phase2 phase2b victory ending
   lens grid: --at=24.9 --rel=intro|boss|player|<mark> [--bone=boss:Head] --cams="x,y,z, lx,ly,lz, fov[,roll]; ..."  freezes the scene at that second and shoots every candidate camera
pipeline/gd.sh run 110 res://tests/cs_chain.tscn -- --part=arena|end|menu   # the journey with real key presses, the real mist and prompts; list of checks and a contact sheet
   arena: title, New Game, opening, mist, intro, death, retry, both phase 2 versions   end: last blow, altar, ending, credits, title   menu: Continue, pause, focus loss
X="--headless" pipeline/gd.sh run 300 res://tests/cs_flow.tscn -- --part=skip --n=20 [--real] [--fight]
   parts: skip (opening cut at random moments), boss (intro and phase 2), death (victory, altar, ending, credits, title), leak (title > play > title, object counts), score (what plays where), objs (what each piece of a journey leaves behind)
X="--write-movie film.avi" RES=1920x1080 pipeline/gd.sh run 590 res://tests/cs_film.tscn -- --parts=TABCDE   # prints the frames where each take begins and ends
```

The effects of `Vfx.trail` free themselves while a frame is drawn, so `leak` counts leftover trails when it runs headless; with rendering the node count stays the same after every round.

Pictures of every scene: `docs/cs_title.jpg cs_opening.jpg cs_intro.jpg cs_phase2.jpg cs_retry.jpg cs_victory.jpg cs_ending.jpg cs_credits.jpg`.
