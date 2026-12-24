# VFX library

Autoload `Vfx` (`game/vfx/vfx.gd`). Everything is pooled, runs on the game clock (slows with `Engine.time_scale`, stops with pause) and follows the world floor through a ray cast.
Positions are world space. Weapon coordinates use the weapon frame: origin = grip, +Y = tip, +X = edge. Contact sheets: `docs/vfx_*.jpg`.

## Set-up
- `await Vfx.warmup(camera)` once behind the loading screen, with a current camera. Draws every material for 8 frames so nothing compiles in combat, tours the level (`World.tour`), reads every sound and voice line once, writes every subtitle, place title and boss name once almost invisibly (`warm_text.gd`: same fonts, sizes and halos as `ui/cine.gd` and `ui/notes.gd`; change them together).
- `Vfx.clear()` on scene change or a hard cut: wipes all running one-shots and screen effects.
- Colours assume HDR 2D off, tonemapped 3D, glow with threshold about 1.0. Tuned under AgX.
- Screen effects live on CanvasLayer 1. Put the HUD on layer 2 or higher if it must stay clean.
- `Vfx.auto_screen` (default true): low-health vignette and death grade follow `Events` by themselves. Set it to false to drive them by hand.
- `Vfx.after(seconds, callable)`: delay on the effect clock.

## Sword trails
`var t := Vfx.trail(weapon_node, base, tip, style)`, then `t.start()` when the hit window opens and `t.stop()` when it closes. `t.clear()` after a teleport. Free the node with the weapon.
Styles: `steel` thin silver, `great` wider and greyer, `katana` razor thin cold blue, `ember` (alias `oath`) real flame tongues, `boss` charcoal streaks with a thin broken molten seam and soot, `boss2` full fire, `spectral` violet-gold.
Patterns are laid out along the way the tip has travelled, so they do not stretch with speed. A style is one row in `STYLES` in `fx_trail.gd` (`molten` 1 = charcoal and seam, `flame` 1 = fire, neither = steel; `shed`, `lick`, `soot` = particles per second).
Sampled right before drawing, after the pose is final. Hit-stop on the rig freezes the ribbon too.

## Impacts
- `impact(info: HitInfo, result, surface)`: handles HIT, BLOCKED, PARRIED, GUARD_BROKEN, crits, and `fire` / `blast` / `spectral` damage. Surfaces: `flesh bone armour stone ghost wood`; anything else bleeds. Blood leaves wet stains on the floor for 22 s (14 pooled decals, `clear()` removes them); `ghost` bleeds dark violet wisps instead.
- `world_clash(pos, normal, dir, heavy)`: blade on stone. Sparks, dust, a gouge that glows for half a second.
- `sparks(pos, axis, n, speed, spread, color, energy, size)`, `embers(pos, amount, spread, color)`, `flash(pos, color, energy, radius, time)` (10 pooled lights, oldest is reused).

## Ground
- `shockwave(pos, radius, time, color)`: `time` up to 0.5 s is a quick pressure ring. Longer is the gameplay ring: linear from 0.8 m to `radius`, with a wall of fire whose crest sits on the damage radius.
- `crack(pos, radius, glow, life)`, `telegraph(pos, radius, time, color)` (glowing cracks that fill until impact), `dust(pos, amount, dir)`.
- `footstep(pos, surface, strength)`: `water`, `grass`, `dirt`, anything else is stone. `ripple(pos, radius, strength)`. Signal `rippled(pos, strength)` for a water shader.

## Magic one-shots
- `explosion(pos, scale)` (1 = 3 m across), `meteor(pos)` (big explosion and a 4 m crater), `eruption(pos, scale)` (thins out by itself far from and right next to the camera), `nova(pos, radius)`, `bolt_impact(pos, normal)`.
- `fissure(from, dir, length, delay, spacing, step)`: cracks race out, wait `delay`, then pillars march along. `fissure_line(from, dir, length, delay)` is only the ground part. Up to 10 lines at once.
- `ash_orbs(from, to_node, n, color)`, `heal(target)`, `level_up(target)`, `column(pos, radius, height, time, color, energy, wisps)` (`wisps` 0 fine streaks, 1 soft veils). Targets are an ActorRig or a node with a `rig` property.

## Nodes: add them to the tree, `stop()` fades out and frees, `queue_free()` cuts
| Call | Notes |
|---|---|
| `ignite(node, base, tip, style)` | burning blade, adds itself to `node`. Every style but `boss` also leaves an ember trail while lit, so do not add a second `trail` to that weapon |
| `fire(scale, light, smoke)` | `set_power(0..1, time)` |
| `smoke(scale, tint)`, `ember_field(size, rate, color)`, `haze(size, amount)` | ambience |
| `fog_wall(size)` | origin bottom centre, +Z is the walking direction. `touch(world_pos)` ripples and opens a hole, `open(t)`, `close(t)` |
| `ash_stain(color)`, `item_glow(color)` | `collect(to_node)` |
| `spectral_sword(length)` | +Z = point. Starts summoning. `aim(dir)`, `launch()`, then you move it, `shatter(normal)` ends it. Uses `weapons/specblade.glb` when present |
| `crescent(width)`, `feather(length)`, `ash_bolt(scale)` | +Z = travel, you move them. `feather.burn(0..1)`, `ash_bolt.hit(normal)` |
| `meteor_trail(node, scale, rock)` | child of the falling body. Brings its own burning boulder (about 1 m times `scale`); `rock` false, or a character as `node`, leaves it out |
| `fire_ring(radius, height)` | arena border, rises over 1.4 s |
| `ash_fall(amount, ember)` | one global volume round the camera, call again to change it |

## Characters (any ActorRig, weapons included)
- `hit_flash(rig, color, time)`, `rim(rig, color, amount, time)` (`time` 0 holds until amount 0).
- `glow(rig, mask_path, color, amount, time)`: ember fissures, 0 to 5. A mesh called `x_part` first looks for `<mask>_part.png`; without a mask the fissures are procedural.
- `dissolve(rig, time, color)`, `assemble(rig, time, color)`, `undissolve(rig)` restores the original materials (call it on respawn).
- `afterimage(rig, color, time, drift)`.
- `prepare(rig)`: reads the surface points for the ash of `dissolve` back from the GPU once per mesh. Call it while loading for anyone who can die, or the first death may hitch.

## Screen
`screen(kind, amount, time)`. Pulses that fade out in `time`: `radial chroma hurt flash heal`. Levels that move to `amount` in `time` and stay: `desat dark haze lines`. `low_health(ratio)` breathes below about 35 percent. The rectangles are hidden when nothing is active.

## Cost
On a mid-range desktop graphics card, `tests/vfx_gallery.tscn -- --fx=perf`, over the same scene without VFX (about 4 ms). Three runs in a row, always-on set included in every row. Other programs share the GPU. The test therefore starts and ends with a control row that plays nothing: if a control reads far above the always-on row, throw the run away (one busy run showed +4 ms peak for nothing at all).
| | median ms | peak ms (rolling median of 9 frames) |
|---|---|---|
| always on: boss blade, glow, arena ring, ash fall | 0.5 to 0.8 |  |
| control, nothing playing | 0.5 to 0.8 | 0.7 to 1.4 |
| radial blur | 0.7 to 1.1 | 0.8 to 1.6 |
| shockwave 12 m | 1.1 to 1.4 | 1.2 to 1.8 |
| nova | 1.2 to 1.5 | 1.4 to 2.0 |
| explosion | 1.2 to 1.6 | 1.6 to 2.3 |
| meteor | 1.7 to 2.1 | 2.0 to 2.4 |
| fissure 11 m | 1.1 to 1.4 | 1.4 to 1.9 |
| fire swing | 1.0 to 1.2 | 1.1 to 1.5 |
| crit on armour | 0.8 to 1.3 | 1.3 to 1.7 |
| 8 spectral swords | 1.0 to 1.1 | 1.1 to 1.6 |
| fog gate 4 x 4.6 m | 0.9 to 1.1 | 1.5 to 1.7 |
| boss: slam | 1.5 to 2.1 | 2.1 to 2.5 |
| boss: nova + fire ring | 1.9 to 2.4 | 2.6 to 2.9 |
| boss: 5 fissures 15 m | 1.8 to 2.2 | 2.4 to 2.9 |

Each row was measured alone on top of the always-on set. Script time stays below 0.2 ms. Warm-up took 0.11 to 0.14 s; the worst frame after it was 3 ms in one run and 17 ms in another.

## Tests and sources
- `tests/vfx_gallery.tscn -- --fx=a,b [--night] [--tm=agx|aces|filmic]` plays the named effects and writes contact sheets to `user://shots`. `--night` is close to the light in the level. `warm` and `perf` print measurements.
- Tests called `g_*` use the player camera (fov 58, 3.7 m), `b_*` the boss fight framing with the boss in the picture: `g_ls g_ls2 g_gs g_kt g_art g_hit g_heavy g_bone g_crit g_parry g_block b_sweep b_slam b_flurry b_fissure b_wave`. Judge changes there first.
- `tests/vfx_shaders.gd` compiles every shader headless.
- `pipeline/vfx_tex.py` and `pipeline/vfx_fluid.py` make all textures. Set `VFX_WORK` to a folder for the simulation cache. After `bake fire`, run `vfx_fluid.py tongues` again.

## Traps
- `PROJECTION_MATRIX[1][1]` is negative in a vertex shader (the renderer flips Y). Use `abs()` when you compute the size of a pixel. Without it every spark was thinner than a pixel and broke up into dots.
- There is no MSAA on particles: keep streaks at least 2.7 px wide and lower their brightness instead.
- Orange above an energy of about 4 turns white under AgX. Use a deeper hue, not more energy.
- Sprites only fill part of their cell. Trim the quad and discard empty pixels before the depth fetch, that alone took about 1 ms off the five-fissure attack.
