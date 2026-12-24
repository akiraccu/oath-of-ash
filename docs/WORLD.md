# The level

`res://world/world.tscn` (class `World`). One continuous path from the grave to the altar, about 260 m along -Z, 7 m down and back up, with a rampart loop that returns to the first Oathflame through a one-sided gate.
Player's right is +X when he faces -Z. The level advances toward -Z.

## Using it

```gdscript
var w: World = load("res://world/world.tscn").instantiate()
w.auto_area = false      # the director drives moods, ambience, music and titles himself
add_child(w)
if not w.ready_: await w.built      # w.progress runs 0..1 for the loading bar
```

| | |
|---|---|
| `spawn`, `checkpoints["flame1"/"flame2"]` | transforms, characters look along +Z |
| `mark[...]` | `grave title_a title_b flame1 oldren bridge vista ward ward_low flame2 steps fog arena_in arena altar` |
| `arena_center`, `arena_radius` | (0, 8, -132), 21 m |
| `set_mood(name, seconds)` | `title hill bridge ward steps nave arena1 arena2 ending` |
| `fire_ring(on)` | burning border of phase 2 |
| `area_at(pos)` | `hill flame1 bridge rampart ward steps nave arena` or `""` |
| `fog_gate` `gate` `flames[id]` `oldren` `water` `pickups["gs"/"kt"]` `enemies` `stain` | live objects |
| `flames[id].light_up(t)` | kindle from a cutscene |
| `water.splash(pos, strength)` | ring on the mirror water |
| `with_foes = false` before `add_child` | empty level (tests) |

Signals: `built`, `area(id)`, `kindled(id)`, `fog_entered` (he starts to walk, 2.4 s), `fog_passed` (he stands inside, the fog is closed: start the boss scene), `talked(line)`.

Game flags: `flame1 flame2 gate boss_dead oldren_1..5`. `Events.world_reset` closes the fog and puts the ring out; `Events.boss_defeated` dissolves the fog for good.

## The path

| area | z | floor | what happens |
|---|---|---|---|
| Hillside of Unmarked Graves | 156 .. 104 | 15 to 3 | open grave, two bones (one rises), movement and attack messages |
| first Oathflame | 104 .. 84 | 1 | Oldren, the locked gate on the east side |
| Bridge of Vows | 82 .. 19 | 0 | praying dead, the first full view of the cathedral |
| Sunken Ward | 15 .. -29 | -4 | patrol, claymore under the great tree (taking it raises an ambusher), cantor on a pulpit at the north wall |
| rampart (optional loop) | -48 .. 99 | 4 | side stair from the ward, bastion with the katana and two risers, viaduct back to the gate |
| Cathedral Steps | -29 .. -90 | 0 / 4 / 6 | vigil on the via sacra, second Oathflame |
| porch and fog gate | -95 .. -109 | 8 | the last congregation |
| Nave of Ilvareth | -111 .. -159 | 8 | arena |

The eclipse stands 18.5 degrees high at -Z: over the gable from the bridge, behind the rose window from the ward, behind the angel in the nave. Moving `ECLIPSE` in `mood.gd` breaks these alignments.

## Light

Colour script: ash blue and black for everything the eclipse lights, warm gold only where something burns, blood orange only for the burning phase, pale mauve dawn for the ending. The knight's red cape is the one saturated thing in a cold frame.

| file | job |
|---|---|
| `mood.gd` | one table of numbers per mood: `BASE` plus the differences in `T` (`title hill bridge rampart ward steps nave arena1 arena2 ending`), blended by `set_mood`. `sun_s` is the shine of the key light on metal and water, `foe_e` a weak light from the lens that touches only foes (layer 14) and makes them stand out at 15 m. Key light, fill, ambient, height fog, air, grade, bloom, rays, vignette, grain. No other file sets fog or grade |
| `sky.gdshader`, `far.gdshader` | black sun, corona, clouds lit from behind (`clouds.png`, made by `pipeline/world_sky.py`), stars; silhouettes on the horizon in the same colours |
| `air.gd` | `WorldAir`: ground fog volume (`ground_fog.gdshader`: creeping mist on graves and ward, thin air, mist in the ravine), screen-space light shafts (`rays.gdshader`), film layer (`film.gdshader`: vignette and grain) |
| `quality.gd` | `WorldQuality`: turns `Settings.v.quality` and `Settings.v.render_scale` into renderer switches, live |
| `window.gdshader` | leaded glass: candlelight seen from outside, moonlight from inside the nave |
| `grass.gdshader` | wind, pushed aside by the player, lies down in front of the lens |
| `mirror.gdshader`, `water.gd` | planar mirror of the nave floor. Renders only while the camera is near, 0.25 to 0.7 of the screen size. Has its own shadowless twin of the sun (light layers 11 and 12; render layer 10 is the water surface). While the ring of fire burns, its light on the slabs is computed here (`fire`), without light nodes |

Quality levels (Low, Medium, High, Ultra): inner picture 0.95 / 1.45 / 3.3 / 4.4 megapixels at most, brought up by FSR 2, so High costs about the same on 1440p and on an ultrawide display. `render_scale` (0.5 to 1.5) multiplies the inner size, never above the full picture. `blend` (soft change between shadow splits, about 1 ms) only on Ultra. Shadow-casting fires next to the lens 0 / 2 / 4 / 8 (faded in and out), SSAO from Medium, SSIL from High. SDFGI was tried and left out: 1.1 ms more, no visible gain.

`World.FIRELIGHT` is the colour of every brazier, torch and Oathflame light, deliberately yellower than the flame picture: with a redder light, stone between fire and the blue ambient turns mauve. Fires and candles are placed by the generator (`fires`, `candles`).

Rules that keep fights readable: no fog between lens and enemy denser than `creep` 0.06, ambient high enough that the floor never falls to black, foes keep their rim light (layer 14). Shaders never call `pow` (see `pipeline/shader_lint.py`).

Pictures: `docs/light_<area>.jpg` at 1920x1080 on High, `docs/light_marks.jpg` (cutscene marks), `docs/light_quality.jpg` (the four levels).

Measured at 3440x1440 on the development card (ward / flame 1 / nave, GPU ms): Low 4.1 / 4.8 / 4.1, Medium 5.6 / 5.6 / 5.1, High 9.8 / 9.3 / 8.2, Ultra 18.8 / 16.0 / 13.8. High with render scale 0.7: 7.3 / 6.9 / 6.0, with 1.3: 12.9 / 12.1 / 10.5.

`World.tour(camera)` shows every area and mood for a few frames under the loading screen (called by `Vfx.warmup`), so no pipeline is built while playing. A new area or material must be visible from one of the views in `World.TOUR`.

`tests/qa_look.tscn` takes pictures and numbers from the real game along the whole way: `--route=main|loop`, `--at=`, `--foe=kind,dist`, `--swing=attack`, `--perf`, `--run`, `--boss=12v`; the head of the script lists all options.

## Generator

```
KIT=<kit.json> python pipeline/world_build.py [--map map.png]      # about 20 s, fixed seeds
```

`world_build.py` (terrain, masonry, export) runs `world_areas.py` (the placement, area by area) with `world_lib.py` (noise, block geometry). Output: `game/world/layout.json` and `game/world/world.bin`. Part 7 of `world_areas.py` holds late additions: append there, the random numbers of everything before stay the same. `sunk()` sets a cliff so deep that its foot never shows. Never edit those two by hand, and never run a text tool over `game/world/*`: `world.bin` is binary.
`WORLD_OUT=<folder>` writes somewhere else (to try things in a private project). The generator prints `ON PATH` for any solid piece that comes too close to the walking line.
**Export presets must include `*.json, *.bin`**, otherwise the exported game has no level.

## Collision

| value | used for |
|---|---|
| 1 | ground, walls, large props; meta `surface` = `stone dirt water wood` |
| 4 | small props and invisible walls: stop bodies, not the camera, not sight, not the boss |
| 8 | additionally on the shortcut gate: stops the camera |

Stairs carry smooth ramps. Single boulders (`BOULDERS`) are convex, so that nobody gets caught in the hollow on top of one. The arena has an invisible ring at 21.4 m. Overhanging props listed in `PLUMB` (`world.gd`) get shapes that reach the floor, so that no head can wedge beneath them.

## Camera

Layer 4 props, loose swords and tree trunks do not stop the camera. While one of them stands between the lens and the knight, `World._process` turns it to glass (its shadow stays); cut-out banners switch to shadow only. This works during play, never in cutscenes.

## Sound

`auto_area = true` (tests, film) sets the beds of `World.AMB`. In the game the director's `Score` listens to `area` instead. The keys in `AMB` are files in `audio/amb`, not entries of `sfx.json`.

## Tests

All need the assets of the level and run in the real engine.

| scene | arguments |
|---|---|
| `world_walk.tscn` | `--part=main` / `loop`, `--fast` (sprint), `--roll` (a roll every 1.25 s, half of them sideways), `--foes`: the real player and camera walk the level; reports stuck points and frames with the camera inside a wall |
| `world_probe.tscn` | `--step=2 --dirs=16 --routes=0,3,4 --ms=95000`: a capsule sprints into the walls everywhere; reports `OUT`, `TRAPPED`, `AIR`. `--at=x,y,z` names the colliders at a spot. `--holes=1` lists places without ground |
| `world_acts.tscn` | `--act=kindle,oldren,read,claymore,katana,gate,fog,stain,rest`: contact sheets of every interaction |
| `world_view.tscn` | `--views=name:x,y,z,yaw,pitch[,fov];...`, `--marks`, `--hero`, `--mood=`, `--ring`, `--kindle`: stills with draw calls and GPU time |
| `world_perf.tscn` | frame cost at the marks |
| `li_view.tscn` | `--shots=hill0,ward1,...` (list in the script), `--marks=grave,arena`, `--mood=`, `--q=0..3`, `--perf`, `--env=property:value;...`: stills from the player camera with GPU time |
| `li_film.tscn` | `--part=01234567`: the way through the light as a film; `--time --part=w67` prints frame and GPU times of the ward with four foes and of both boss phases instead |
| `world_film.tscn` | `--part=0123456789`: the journey as a film, record with `X="--write-movie out.avi"` |

Pictures: `docs/world_<area>.jpg` from behind the player (hill path flame1 bridge ward tree rampart katana gate stair steps flame2 porch arena arena_phase2 altar), `docs/world_marks.jpg` is a sheet from the marks. Views from the marks cost 3.7 to 8.1 ms of GPU time at 1600x900 on the build machine.

Last results (all on the final geometry): wall probe 8544 runs from 535 points in 16 directions, no trap, no fall out of the level; the real player walks grave to arena (444 m, sprinting, 82 rolls) and walks the rampart loop (245 m) without getting stuck and with no frame of the camera inside a wall. Sprinting and rolling through the loop is also free of stuck points, but the lens stood in the wall of the gate passage for 18 of 3780 frames: `core/camera.gd` never comes closer than 0.4 m, with 0.24 m it was 0.
