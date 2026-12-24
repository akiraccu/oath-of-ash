# Code contract (read together with DESIGN.md, ANIMKIT.md "Files & events", ENVKIT.md, SOUNDS.md, MUSIC.md)
Godot 4.8, statically typed GDScript.

## Running things  (bash pipeline/gd.sh ...)
- `import [proj]` imports new assets (locked, one at a time) | `check [proj]` parses every script | `run <secs> <scene> [proj] [-- user args]` renders OFF-SCREEN at a fixed 60 Hz step
  as fast as it can, with a real watchdog. Env: RES=1280x720, N=lines, Q=max frames. User args via OS.get_cmdline_user_args(); `--test` is always passed (Game.test_mode: no saving, no mouse capture).
- A scene whose script fails to parse never quits: run `check` first. Tests save images to `user://shots/` (= %APPDATA%/Godot/app_userdata/Oath of Ash/shots/, use your own file prefix).
- `--headless` renders nothing. Real rendering needs `run`. tests/t_core.gd shows a scripted-input contact sheet (Player.auto drives the player: {"move":Vector2,"press":{action:true},"hold":{..},"world":true}).

## Core 
- `core/events.gd` **Events**: the signal bus. Read it first; UI/VFX/audio/cutscenes communicate only through it.
- `core/game.gd` **Game**: state (BOOT TITLE CUTSCENE PLAYING MENU DEAD VICTORY; MENU pauses the tree), refs player/cam/boss/world, progress (saved), hitstop(a,b,t), slowmo(scale,real_s), shake(trauma, origin), rumble, add_ash, flag/set_flag, level_cost, death->respawn flow, rest()/stop_rest().
- `core/settings.gd` **Settings**: options dict `v`, setv(k,val), input map (see _build_input for the action list), using_pad, signal changed.
- `core/sfx.gd` **Sfx**: play(key), play_at(key,pos,db,pitch), loop_on(key,node), fade_out(p), music(name,fade), handover(name), duck(dB,_,hold), room(area), muffle(hz,hz), ambience({bed:db}). Levels live in the tables (sfx.json, music.json `gain`/`under`, amb.json `gain`, voice.json `gain`/`under`). Buses made here: World (dry, reverb of the place), Hall (own nave), UI, all into SFX. An intro with `next` hands over to its loop on the bar by itself. `audio/foley.gd`: warning sound of every boss move, armour over steps. `core/voice.gd` **Voice**: say(id, from_node) -> seconds, dur(id), stop(); emits Events.subtitle.
- `core/combat/`: **Combatant** (CharacterBody3D base; forward = global_basis.z; override filter_hit / on_hit / on_death; receive_hit; move_actor(root_world, extra_velocity, d); turn_to(dir, deg_per_s, d); hurt_segments from bone capsules), **HitInfo** (+ HitInfo.make(attacker, {..})), **Combat** (sweep, blast(from, center, radius, height, info, inner), bolt), **WeaponTrace** (begin(info)/end()/step() on rig.pose_ready).
  Hits are analytic: blade capsule swept between frames vs bone capsules, one hit per target per swing, no trigger boxes.
- `core/anim/actor_rig.gd` **ActorRig**: setup(char, [libs]) (later libs override same clip names), set_loco({idle, walk_f/b/l/r, jog_f/b/l/r, sprint}), loco_vel (x=left, y=forward m/s; feet are phase-matched to speed), play(clip, blend, speed, from) (inertialized: ANY clip can interrupt ANY clip),
  stop(blend), upper(clip) upper-body layer, replay_upper, tick(delta)->root motion in actor space (call exactly once per frame), clip/time/length/m (meta), win("combo"|"iframes"|"hyper"), past("cancel"), track_speed(), scrub (>=0 pins time), hitstop(t), root_scale, bone_pos(name)/bone_xf(name) (final pose), attach(node, socket), mods.flinch(axis,strength)/look_at_point/look_weight/foot_ik/offhand,
  cloth_force(v), signals event(kind,data): swoosh, step(foot), fx({t,id,..}), hit_on({i,src}), hit_off(i); finished(clip); pose_ready.
- `core/interactable.gd` **Interactable**: text, radius, enabled, interact(player) override. `player/player.gd` **Player**: states S, revive(xf), script_clip(name, blend, hold) awaitable, give_weapon(id), equip, apply_stats(full), auto (bot input). Script a cutscene body with st = S.SCRIPT.
- `core/camera.gd` **SoulsCamera**: set `cine = true` and drive `cam` (Camera3D) from a cutscene, then `cine=false; snap()`. set_lock, punch, fov_kick.
- Enemies/boss must implement for criticals: `crit_open()->bool`, `backstab_open()->bool`, `begin_crit(player, kind)->float` (turn to match, play riposted/backstabbed, return the gap in metres), `crit_damage(HitInfo)`, `on_parried(player)`, `on_deflected(player)`.
- Collision layers: 1 world, 2 player, 3 enemy, 4 camera_block, 5 trigger, 6 debris. World colliders carry meta `surface` = stone|dirt|water|grass|wood. Stairs get ramp colliders.

## VFX facade (vfx/vfx.gd) - signatures are fixed, extend freely
impact(info,result,surface) | world_clash | trail(node,base,tip,style)->obj.start()/stop() | shockwave | dust | footstep | crack | embers | flash | hit_flash(rig,color,t) | dissolve(rig,t,color) | ignite(node,base,tip,style)->Node3D | screen(kind,amount,t)

## World (world/world.tscn, `class_name World`)
Provides Game.world with: `spawn: Transform3D`, `checkpoints: {id: Transform3D}` ("flame1","flame2"), `mark: {name: Transform3D}` for cutscenes (grave, flame1, oldren, bridge, vista, ward, steps, flame2, fog, arena (centre, floor level), altar, title_a, title_b), `arena_radius`, `set_mood(name, t)` (title, hill, bridge, ward, steps, arena1, arena2, ending: tween fog/lights/sky/grade), `fog_gate`, `fire_ring(on)`.
Transforms: +Z = facing direction.


## Handy test tools
- `gd.sh run 40 res://tests/t_look.tscn [proj] -- --char=player --libs=loco,ls --clips=ls_l1,roll --n=8 --weapon=longsword --shield=kshield --view=back|front|side|side_l|q --out=name [--offhand] [--dark]` = in-engine film strip (one row per clip) -> user://shots/name.jpg.
- `tests/t_pop.tscn` measures blend pops (joint velocity jump per frame at every transition; good: < ~12 m/s, clip-internal motion is ~9). `tests/t_core.tscn` = scripted input contact sheet.
- `pipeline/lite.sh <name> [extra asset paths]` = light private project (SCRATCH/lite/<name>), 4 s to sync, fast to import. Use it for everything that does not need the whole world.
- GDScript trap: in `if a: x; b` everything up to the end of the line belongs to the if.

## Traps found on real footage (do not reintroduce)
- Shaders: never `pow(x, y)`; use `apow(x, y)` (abs base). pow of a negative base, also a varying that MSAA pushes to -0.001, is NaN on D3D12 and the glow turns it into a white blob. `gd.sh check` lints and repairs this.
- Clip libraries must be imported with the animation optimizer OFF (otherwise the pelvis track breaks and the character lies on the floor). `gd.sh import` enforces it (pipeline/fiximport.py). Never copy `.import` files from a private project into game/anim.
- Clips may carry `root_yaw` (cin_rise: 180): the actor starts rotated by that yaw and the clip turns it; the code must apply/undo it on play and on finish.
- `tests/t_reel.tscn -- --part=hero|boss|play [--seed=n]` is the preview film; record with `X="--write-movie out.avi"`, dry-run the fight with `X="--headless"`. `tests/t_reach.tscn -- --set=ls` proves one hit per swing by distance.
