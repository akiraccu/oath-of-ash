# Sounds

122 keys, 324 Ogg Vorbis files at 48 kHz in `game/audio/sfx/`. Table: `game/audio/sfx/sfx.json`, read by `core/sfx.gd`.

- `Sfx.play(key)` for 2D, `Sfx.play_at(key, pos)` for 3D, `Sfx.loop_on(key, node)` for loops. Variants rotate at random without repeats.
- **dB** is already applied by `Sfx` from the json: call with 0 and add only what the moment needs. It places the sound at **Mix**, the loudest 400 ms in LUFS heard at **Ref m** from the camera (5 m player and enemies, 8 m boss); dialogue sits at -18.
- All 3D sounds are mono. 2D sounds are stereo or mono. Boss, bell and magic sounds carry their own nave reverb, so they go to the bus `Hall` (`bus` in the json); every dry 3D sound goes to `World`, which carries the reverb of the place (`ROOMS` in `core/sfx.gd`), 2D sounds go to `UI`. All three run into `SFX`.
- `duck` = the music steps back by so many dB for so many seconds; `from` = start inside the file (whooshes peak inside the hit window); `voc` = voiced seconds of a cry: a mouth utters one thing at a time.
- Loops have no gap at the seam: `loop_on` switches looping on. `len` in the json is the length of each file in seconds.
- Rebuild: `python pipeline/sfx_build.py [group or key ...]`, then `python pipeline/sfx_build.py json`. The voice group needs the dry takes from `python pipeline/voice_fx.py synth` (VOICEVOX engine on port 50021).

## Player, foley, blades, impacts

| Key | Files | Length s | dB | Mix | 2D/3D | Ref m | Max m | Loop | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `step_stone` | `step_stone_1..5.ogg` | 0.30-0.37 | -0.0 | -26.5 | 3D | 5 | 22 |  |  |
| `step_dirt` | `step_dirt_1..5.ogg` | 0.29-0.35 | -4.2 | -28.5 | 3D | 5 | 20 |  |  |
| `step_grass` | `step_grass_1..5.ogg` | 0.30-0.36 | -5.5 | -29.5 | 3D | 5 | 18 |  |  |
| `step_water` | `step_water_1..5.ogg` | 0.35-0.48 | -2.8 | -25.5 | 3D | 5 | 24 |  | 3 cm of water over stone (arena) |
| `step_wood` | `step_wood_1..5.ogg` | 0.26-0.35 | -3.6 | -27.5 | 3D | 5 | 20 |  |  |
| `step_bone` | `step_bone_1..5.ogg` | 0.23 | -4.4 | -30.5 | 3D | 5 | 18 |  | skeleton foot: dry bone on stone, no body weight |
| `step_heavy` | `step_heavy_1..5.ogg` | 0.29-0.40 | -0.9 | -22.5 | 3D | 5 | 30 |  | elite: full plate |
| `foley` | `foley_1..4.ogg` | 0.35-0.41 | -9.4 | -31.0 | 3D | 5 | 18 |  | cloth + plate shift (guard up, swap, turn) |
| `cloth` | `cloth_1..3.ogg` | 0.44 | -8.4 | -34.0 | 3D | 5 | 14 |  | cape / robe only |
| `roll` | `roll_1..3.ogg` | 0.79 | -4.0 | -24.0 | 3D | 5 | 24 |  |  |
| `land` | `land_1..3.ogg` | 0.43-0.44 | -0.7 | -21.0 | 3D | 5 | 30 |  |  |
| `sheathe` | `sheathe_1..3.ogg` | 0.68-0.99 | -4.2 | -25.0 | 3D | 5 | 18 |  | weapon swap: steel along leather, short ring |
| `whoosh_light` | `whoosh_light_1..5.ogg` | 0.36-0.38 | -1.5 | -22.0 | 3D | 5 | 26 |  |  |
| `whoosh_katana` | `whoosh_katana_1..5.ogg` | 0.25-0.26 | -2.8 | -23.0 | 3D | 5 | 26 |  | thin, fast, a hint of steel singing |
| `whoosh_heavy` | `whoosh_heavy_1..5.ogg` | 0.58-0.60 | -0.6 | -19.0 | 3D | 5 | 32 |  | claymore / halberd: slow mass of air |
| `whoosh_halberd` | `whoosh_halberd_1..3.ogg` | 0.55 | -0.6 | -19.0 | 3D | 5 | 32 |  |  |
| `iai` | `iai_1..2.ogg` | 0.88-0.91 | +1.7 | -16.0 | 3D | 5 | 36 |  | katana draw cut: breath of silence, then one clean line |
| `charge_ready` | `charge_ready.ogg` | 0.74 | -0.0 | -22.0 | 3D | 5 | 22 |  | heavy attack fully charged |
| `hit_flesh` | `hit_flesh_1..5.ogg` | 0.29-0.30 | +2.0 | -17.0 | 3D | 5 | 36 |  | blade into dried flesh and leather |
| `hit_bone` | `hit_bone_1..5.ogg` | 0.32-0.36 | +3.6 | -17.0 | 3D | 5 | 36 |  |  |
| `hit_armour` | `hit_armour_1..5.ogg` | 0.31-0.36 | +2.2 | -16.0 | 3D | 5 | 42 |  |  |
| `hit_stone` | `hit_stone_1..4.ogg` | 0.45-0.50 | -2.3 | -20.0 | 3D | 5 | 38 |  | blade glances off the world: sparks and grit |
| `block_shield` | `block_shield_1..4.ogg` | 0.35-0.38 | +2.5 | -16.0 | 3D | 5 | 40 |  | kite shield: wood core, steel rim |
| `block_metal` | `block_metal_1..4.ogg` | 0.65-0.69 | +0.3 | -16.0 | 3D | 5 | 40 |  | blade on blade guard |
| `block_wood` | `block_wood_1..4.ogg` | 0.22-0.26 | +3.0 | -18.0 | 3D | 5 | 36 |  | skeleton shield |
| `guard_break` | `guard_break_1..2.ogg` | 0.96-0.98 | -0.0 | -13.0 | 3D | 5 | 48 |  |  |
| `parry` | `parry_1..3.ogg` | 1.56-1.64 | -0.9 | -11.0 | 3D | 5 | 60 |  | ICONIC: bright bell of steel, 2 s shimmer |
| `deflect` | `deflect_1..3.ogg` | 0.67-0.68 | -1.2 | -14.0 | 3D | 5 | 46 |  | perfect katana guard: smaller sister of the parry |
| `riposte` | `riposte_1..2.ogg` | 0.61 | -0.3 | -13.0 | 3D | 5 | 45 |  | blade driven through the chest: impact, crunch, sucking pull |
| `critical` | `critical.ogg` | 1.91 | +0.0 | -12.0 | 2D | - | - |  | 2D sweetener under a critical hit / backstab: the world holds its breath |
| `fire_impact` | `fire_impact_1..3.ogg` | 0.83-0.85 | -0.5 | -17.0 | 3D | 5 | 40 |  | player struck by fire |
| `slam_player` | `slam_player_1..3.ogg` | 0.91-0.95 | -1.7 | -15.0 | 3D | 5 | 50 |  | claymore / halberd bites the ground |
| `art_start` | `art_start.ogg` | 1.07 | -2.8 | -20.0 | 3D | 5 | 36 |  | weapon art: focus gathers in the steel |
| `blade_ignite` | `blade_ignite_1..2.ogg` | 1.67-1.74 | -3.8 | -14.0 | 3D | 5 | 60 |  | oil-black steel catches fire |
| `death_fall` | `death_fall_1..2.ogg` | 1.01-1.02 | -4.4 | -23.0 | 3D | 5 | 32 |  | armoured body hits the ground |
| `mail` | `mail_1..5.ogg` | 0.29-0.39 | -6.3 | -27.5 | 3D | 5 | 20 |  | the knight in a hurry: mail, buckles and plates over the footstep |

## Valzein

| Key | Files | Length s | dB | Mix | 2D/3D | Ref m | Max m | Loop | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `boss_step` | `boss_step_1..4.ogg` | 1.54-1.70 | -4.3 | -20.0 | 3D | 8 | 70 |  | 3.4 m of armour in 3 cm of water |
| `boss_whoosh` | `boss_whoosh_1..4.ogg` | 0.81-0.85 | -5.0 | -19.0 | 3D | 8 | 80 |  | 2.6 m blade: low pressure wave, then the torn air |
| `fire_whoosh` | `fire_whoosh_1..4.ogg` | 1.04-1.12 | -5.7 | -21.0 | 3D | 8 | 70 |  |  |
| `boss_dash` | `boss_dash_1..2.ogg` | 2.29-2.36 | -3.0 | -17.0 | 3D | 8 | 80 |  | he becomes ash and is somewhere else |
| `wing_flap` | `wing_flap_1..4.ogg` | 0.72-0.77 | -6.0 | -20.0 | 3D | 8 | 80 |  |  |
| `wing_burst` | `wing_burst_1..2.ogg` | 2.55-2.68 | -5.0 | -14.0 | 3D | 8 | 110 |  | all four wings open: feather storm, pressure wave |
| `boss_dive` | `boss_dive_1..2.ogg` | 3.33-3.34 | -4.6 | -14.0 | 3D | 8 | 130 |  | 1.1 s of falling star: rising scream of air; boss_slam lands it |
| `boss_slam` | `boss_slam_1..3.ogg` | 2.43-2.69 | -6.1 | -13.0 | 3D | 8 | 130 |  | greatsword or body meets the nave floor |
| `boss_nova` | `boss_nova.ogg` | 3.53 | -7.9 | -11.0 | 3D | 8 | 160 |  | light collapses inward, then everything leaves him at once |
| `boss_burst` | `boss_burst.ogg` | 5.65 | -7.9 | -10.0 | 3D | 8 | 180 |  | phase change: the seal inside him breaks |
| `boss_hit` | `boss_hit_1..3.ogg` | 1.61-1.73 | +1.7 | -15.0 | 3D | 8 | 60 |  | he strikes YOU |
| `boss_stagger` | `boss_stagger_1..2.ogg` | 2.18-2.31 | -2.7 | -14.0 | 3D | 8 | 90 |  | stance broken: iron knees, a bell nobody rang |
| `sword_drag` | `sword_drag_1..3.ogg` | 1.14 | -7.0 | -21.0 | 3D | 8 | 80 |  | Requiem scraping along the nave floor |
| `sword_summon` | `sword_summon_1..3.ogg` | 2.60-2.64 | -6.0 | -20.0 | 3D | 8 | 80 |  | a remembered blade condenses out of light |
| `sword_launch` | `sword_launch_1..3.ogg` | 2.23-2.25 | -4.0 | -18.0 | 3D | 8 | 80 |  |  |
| `sword_impact` | `sword_impact_1..3.ogg` | 1.88-1.98 | -2.7 | -17.0 | 3D | 8 | 80 |  | spectral blade stands quivering in the stone |
| `sword_hum` | `sword_hum.ogg` | 4.00 | -6.0 | -32.0 | 3D | 8 | 26 | yes | loop for a hovering spectral blade |
| `fissure_erupt` | `fissure_erupt_1..4.ogg` | 0.68-0.72 | -3.4 | -18.0 | 3D | 8 | 80 |  | fires every 45 ms along the crack: short, dense, varied |
| `boss_fire_loop` | `boss_fire_loop.ogg` | 5.00 | -10.2 | -30.0 | 3D | 8 | 45 | yes | loop: the burning Requiem in phase 2 (parent it to the sword) |
| `tell_sweep` | `tell_sweep_1..2.ogg` | 0.66-0.70 | -4.1 | -17.0 | 3D | 8 | 90 |  | the edge drawn back: scrape into a low steel ring (right sweep; left sweep a third higher) |
| `tell_over` | `tell_over_1..2.ogg` | 0.95 | -4.1 | -16.0 | 3D | 8 | 100 |  | the greatsword goes up: iron groans, chains lift, air is drawn in |
| `tell_thrust` | `tell_thrust_1..2.ogg` | 0.77-0.81 | -4.1 | -17.0 | 3D | 8 | 90 |  | a thin whine that climbs along the blade and stops on the point |
| `tell_spin` | `tell_spin_1..2.ogg` | 0.73-0.74 | -4.1 | -17.0 | 3D | 8 | 90 |  | three gusts, each sooner than the last, chain flying |
| `tell_leap` | `tell_leap_1..2.ogg` | 0.83 | -0.4 | -14.0 | 3D | 8 | 90 |  | he sinks into his knees: water, leather, wings pressed to the back, a deep breath |
| `tell_wings` | `tell_wings_1..2.ogg` | 0.70 | -1.0 | -14.0 | 3D | 8 | 90 |  | every feather stands up: a rattle that thickens |
| `tell_quick` | `tell_quick_1..2.ogg` | 0.34 | -2.4 | -17.0 | 3D | 8 | 80 |  | a flick: he is gone backwards before it has rung out |
| `tell_stomp` | `tell_stomp_1..2.ogg` | 0.42 | -2.8 | -17.0 | 3D | 8 | 80 |  | the greave lifts: a plate clacks open, chain drops |
| `tell_flurry` | `tell_flurry_1..2.ogg` | 0.67-0.68 | -2.1 | -14.0 | 3D | 8 | 100 |  | steel rings three times, climbing: more than one blow is coming |
| `tell_appear` | `tell_appear_1..2.ogg` | 0.39-0.40 | -3.1 | -16.0 | 3D | 8 | 90 |  | ash runs together where he will stand |
| `tell_fissure` | `tell_fissure_1..2.ogg` | 0.85 | -5.0 | -16.0 | 3D | 8 | 110 |  | fire is sucked down the blade: a catch, then a roar that climbs |
| `tell_nova` | `tell_nova.ogg` | 1.12 | -4.6 | -14.0 | 3D | 8 | 130 |  | light is drawn out of the hall: glass that climbs for a second and stops dead |

## Interface, world, small enemies, ambience one-shots

| Key | Files | Length s | dB | Mix | 2D/3D | Ref m | Max m | Loop | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `menu_move` | `menu_move_1..3.ogg` | 0.13-0.15 | -8.9 | -29.0 | 2D | - | - |  |  |
| `menu_confirm` | `menu_confirm.ogg` | 0.58 | -8.0 | -24.0 | 2D | - | - |  |  |
| `menu_back` | `menu_back.ogg` | 0.28 | -12.0 | -27.0 | 2D | - | - |  |  |
| `ui_deny` | `ui_deny.ogg` | 0.20 | -15.0 | -28.0 | 2D | - | - |  | no stamina / empty flask: dull, short |
| `item_get` | `item_get.ogg` | 3.54 | -7.0 | -23.0 | 2D | - | - |  | item card opens |
| `banner` | `banner.ogg` | 5.29 | -3.8 | -20.0 | 2D | - | - |  | area / oathflame lit / great victory banner: one deep bell with choir-like bloom |
| `level_up` | `level_up.ogg` | 4.42 | -5.0 | -21.0 | 2D | - | - |  | ash turns to strength |
| `title_start` | `title_start.ogg` | 5.65 | -1.0 | -17.0 | 2D | - | - |  | PRESS ANY BUTTON: sword set down in a cathedral |
| `death_sting` | `death_sting.ogg` | 6.60 | +0.0 | -16.0 | 2D | - | - |  | YOU DIED: 6 s; low bell, breath leaving, minor second in the dark |
| `flask_drink` | `flask_drink_1..2.ogg` | 2.34 | -1.0 | -22.0 | 3D | 5 | 18 |  | cork, two swallows, warmth |
| `ash_gain` | `ash_gain_1..3.ogg` | 1.19-1.23 | -9.0 | -25.0 | 2D | - | - |  | ash drawn in: soft granular inhale, faint glint |
| `ash_retrieve` | `ash_retrieve.ogg` | 3.74 | -6.0 | -22.0 | 2D | - | - |  | own ashes recovered |
| `oath_ignite` | `oath_ignite.ogg` | 3.78 | -4.0 | -18.0 | 3D | 5 | 50 |  | first lighting of an Oathflame |
| `oath_rest` | `oath_rest.ogg` | 3.75 | -3.9 | -23.0 | 3D | 5 | 30 |  | kneeling at the flame |
| `oath_loop` | `oath_loop.ogg` | 6.00 | -7.3 | -31.0 | 3D | 5 | 16 | yes | loop at each lit Oathflame |
| `fog_loop` | `fog_loop.ogg` | 7.00 | -9.7 | -34.0 | 3D | 5 | 14 | yes | loop at the fog gate: slow breathing mist |
| `fog_traverse` | `fog_traverse.ogg` | 4.54 | -3.8 | -20.0 | 3D | 5 | 40 |  | ~3 s, passing through |
| `gate_open` | `gate_open.ogg` | 6.51 | -5.9 | -19.0 | 3D | 5 | 55 |  | iron shortcut gate, ~5 s |
| `gate_close` | `gate_close.ogg` | 3.41 | -4.8 | -17.0 | 3D | 5 | 60 |  |  |
| `door_heavy` | `door_heavy_1..2.ogg` | 5.50-5.62 | -6.0 | -20.0 | 3D | 5 | 50 |  | cathedral / crypt door, 4 s |
| `lever` | `lever.ogg` | 1.24 | -2.5 | -21.0 | 3D | 5 | 35 |  | pull, ratchet, lock |
| `break_wood` | `break_wood_1..3.ogg` | 0.92-0.95 | -0.7 | -20.0 | 3D | 5 | 35 |  | crates, coffin lids |
| `skeleton_rattle` | `skeleton_rattle_1..4.ogg` | 0.42-0.45 | -9.9 | -31.0 | 3D | 5 | 20 |  |  |
| `skeleton_rise` | `skeleton_rise_1..2.ogg` | 1.94 | -3.0 | -22.0 | 3D | 5 | 34 |  | bones find each other (assemble / rise from the ground, 1.6 s) |
| `skeleton_die` | `skeleton_die_1..3.ogg` | 1.01-1.04 | -2.0 | -20.0 | 3D | 5 | 34 |  | strings cut: collapse, skull rolls |
| `armour_fall` | `armour_fall.ogg` | 3.14 | -2.3 | -18.0 | 3D | 5 | 42 |  | Cursed Vigilant falls: knees, then the whole plate |
| `halberd_impact` | `halberd_impact_1..3.ogg` | 0.55-0.60 | -1.6 | -16.0 | 3D | 5 | 50 |  | halberd head into stone |
| `necro_cast` | `necro_cast_1..2.ogg` | 2.98-3.00 | -3.8 | -20.0 | 3D | 5 | 40 |  | ash gathers at the staff, ~0.9 s then release |
| `necro_loop` | `necro_loop.ogg` | 2.40 | -6.5 | -28.0 | 3D | 5 | 24 | yes | loop on the homing ash bolt |
| `necro_impact` | `necro_impact_1..3.ogg` | 1.97 | -2.8 | -19.0 | 3D | 5 | 40 |  |  |
| `necro_vanish` | `necro_vanish_1..2.ogg` | 0.80 | -6.2 | -24.0 | 3D | 5 | 34 |  | blink: ash out / ash in |
| `bell_far` | `bell_far_1..2.ogg` | 4.29-4.44 | -3.8 | -29.5 | 3D | 66 | 220 |  | the cathedral bell, far off; every 40-90 s |
| `crow` | `crow_1..4.ogg` | 0.74-1.32 | -5.8 | -31.5 | 3D | 27 | 90 |  |  |
| `wood_creak` | `wood_creak_1..4.ogg` | 1.83-2.89 | -6.8 | -32.5 | 3D | 12 | 40 |  | dead trees, gallows, chapel beams |
| `chain_sway` | `chain_sway_1..3.ogg` | 0.74-1.22 | -3.8 | -29.5 | 3D | 10 | 34 |  | chained statues in the wind |
| `wind_gust` | `wind_gust_1..3.ogg` | 4.22-5.21 | -2.8 | -28.5 | 3D | 24 | 80 |  | 4-5 s gust with a moan inside |
| `pebbles` | `pebbles_1..3.ogg` | 1.00-1.46 | -7.1 | -32.5 | 3D | 8 | 26 |  | grit falling somewhere in the ruins |

## Non-verbal voices

| Key | Files | Length s | dB | Mix | 2D/3D | Ref m | Max m | Loop | Notes |
|---|---|---|---|---|---|---|---|---|---|
| `player_attack` | `player_attack_1..5.ogg` | 0.16-0.35 | -5.1 | -27.5 | 3D | 5 | 18 |  | effort breath behind the visor; code plays it on ~45% of swings |
| `player_roll` | `player_roll_1..3.ogg` | 0.23-0.26 | -9.4 | -32.5 | 3D | 5 | 14 |  | short exhale, optional |
| `player_hurt` | `player_hurt_1..5.ogg` | 0.23-0.51 | -2.0 | -24.0 | 3D | 5 | 22 |  |  |
| `player_death` | `player_death_1..2.ogg` | 1.82-2.02 | -1.2 | -21.0 | 3D | 5 | 26 |  | last breath leaving the armour |
| `boss_effort` | `boss_effort_1..5.ogg` | 2.48-2.74 | -0.7 | -17.5 | 3D | 8 | 60 |  | Valzein grunt on a swing |
| `boss_hurt` | `boss_hurt_1..3.ogg` | 3.22-3.58 | -1.2 | -18.0 | 3D | 8 | 60 |  |  |
| `boss_growl` | `boss_growl_1..4.ogg` | 3.38-3.59 | -3.7 | -20.5 | 3D | 8 | 60 |  | low chest growl before a heavy attack |
| `boss_roar` | `boss_roar_1..2.ogg` | 5.36-5.46 | -7.4 | -10.0 | 3D | 8 | 160 |  | the roar; ~0.5 s of drawn breath before it breaks |
| `boss_roar2` | `boss_roar2_1..2.ogg` | 5.19-5.42 | -6.5 | -9.0 | 3D | 8 | 160 |  | phase 2: higher, torn, burning |
| `vigil_attack` | `vigil_attack_1..3.ogg` | 0.59-0.68 | -3.9 | -23.0 | 3D | 5 | 30 |  |  |
| `vigil_alert` | `vigil_alert_1..2.ogg` | 1.97-2.08 | -5.0 | -20.0 | 3D | 5 | 45 |  | chains shift, a cold growl inside a helm |
| `vigil_hurt` | `vigil_hurt_1..2.ogg` | 0.62-0.72 | -3.6 | -22.0 | 3D | 5 | 32 |  |  |
| `skeleton_alert` | `skeleton_alert_1..3.ogg` | 0.88-0.90 | -4.4 | -23.0 | 3D | 5 | 32 |  | jaw rattle + dry inhale: it has noticed you |
| `skeleton_attack` | `skeleton_attack_1..3.ogg` | 0.45-0.48 | -8.0 | -28.0 | 3D | 5 | 24 |  |  |
| `necro_voice` | `necro_voice_1..2.ogg` | 3.21 | -7.9 | -27.0 | 3D | 5 | 30 |  | prayer whispered backwards; idle / cast layer |
| `necro_hurt` | `necro_hurt_1..3.ogg` | 1.10-1.23 | -4.9 | -24.0 | 3D | 5 | 30 |  |  |
| `necro_death` | `necro_death.ogg` | 3.76 | -3.8 | -20.0 | 3D | 5 | 40 |  | the borrowed voice unwinds into ash |
| `boss_death` | `boss_death.ogg` | 6.75 | -5.8 | -14.0 | 3D | 8 | 120 |  | 6 s: the last cry falls, the light leaves, embers scatter |

## Suggested keys for animation events and moments

| Moment | Key |
|---|---|
| bones: `strings_cut`, `bones_clatter`, `bones_rattle`, `assemble`, `head_snap`, `shield_rap` | `skeleton_die`, `skeleton_rattle`, `skeleton_rattle`, `skeleton_rise`, `skeleton_rattle`, `block_wood` (-6 dB) |
| bones attack / hurt | `skeleton_attack` / `skeleton_rattle` |
| cantor: `gather`, `bolt`, `rain_call`, `rain_fall` | `necro_cast` (its release sits 0.8 s after the start), `necro_loop` on the bolt then `necro_impact`, `necro_voice`, `necro_impact` |
| cantor: `ash_out` / `ash_in`, `ash_dissolve`, `staff_fall`, `body_fall`, hurt | `necro_vanish`, `necro_death`, `break_wood` (-8 dB), `cloth`, `necro_hurt` |
| vigil: `ground_slam`, `blade_scrape`, `butt_strike`, `kneel`, `last_breath`, `fist_chest` | `halberd_impact`, `sword_drag` (-8 dB, pitch 1.3), `halberd_impact` (-6 dB), `foley`, `player_death` (pitch .8), `block_metal` (-8 dB) |
| vigil attack / hurt / alert | `vigil_attack` / `vigil_hurt` / `vigil_alert` |
| player / shared: `body_fall`, `knees`, `kick`, `tear_out`, `twist`, `chiburi`, `rip`, `ignite` | `death_fall`, `foley`, `hit_armour` (-6 dB), `riposte` (-6 dB), `hit_flesh` (-8 dB), `whoosh_katana` (-6 dB), `slam_player` (-4 dB), `blade_ignite` (-6 dB) |
| critical hit, backstab, visceral | `riposte` at the wound + `critical` (2D) on the same frame |
| player dies | `player_death` at the body, `death_fall` at impact, `death_sting` (2D) when YOU DIED fades in |
| boss swing effort / hurt / stance break | `boss_effort` (skip it on about half the swings), `boss_hurt`, `boss_stagger` |
| boss phase 2 | `boss_burst` + `blade_ignite`, then loop `boss_fire_loop` on Requiem; `boss_roar2` replaces `boss_roar` |
| boss blinks (`boss_dash`), dives (`boss_dive`, impact 1.25 s later at pitch 1) and lands | `boss_slam` |
| spectral blades | `sword_summon`, loop `sword_hum` while hovering, `sword_launch`, `sword_impact` |
| Oathflame | `oath_ignite` once, loop `oath_loop`, `oath_rest`, `level_up` |
| fog gate | loop `fog_loop`, `fog_traverse` |
| shortcut gate | `lever`, then `gate_open` (slams home 4.4 s in); `gate_close` slams at 1.35 s; `door_heavy` closes at 3.5 s |
| title | `title_start` on PRESS ANY BUTTON |
| own ash recovered | `ash_retrieve` |
| world, random every 25-90 s, 15-60 m away | `bell_far`, `crow`, `wood_creak`, `chain_sway`, `wind_gust`, `pebbles` |
