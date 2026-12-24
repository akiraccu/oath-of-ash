# World kit (game/env, game/tex)

143 pieces, 183 MB on disk. Everything is metric glTF, +Y up, **front faces +Z**, pivot at the base centre unless the table says otherwise. Regenerate with the scripts in `pipeline/env_*.py`; do not edit the GLBs by hand.

Test renders of assembled scenes: `docs/env_vig_nave.jpg`, `docs/env_vig_grave.jpg`, `docs/env_vig_front.jpg`, `docs/env_vig_bridge.jpg` (Godot 4.8, Forward+, test lighting). Texture overviews: `docs/env_textures.jpg` (left lit, right albedo), `docs/env_fx.jpg`. The exact placements are in `pipeline/env_vig.py` and are a good starting point for the level.

## Use in Godot

- `load("res://env/<piece>.glb").instantiate()`. The `.import` files are part of the kit: they bind every mesh to the shared materials in `res://env/mat/<material>.tres`, switch on automatic LODs and set VRAM compression for the textures. If a piece shows up with a plain grey or untextured material, its `.import` file got lost: run `python pipeline/env_godot.py` and reimport.
- **Collision** is in the files (`-convcolonly` / `-colonly` children, imported as `StaticBody3D`). Stairs carry a ramp hull so that the character does not judder on the treads. For "none" in the tables, use the primitive given there. Godot puts the bodies on physics layer 1 (world).
- **Moving parts** have their own node with the pivot on the axis, and their collision body is a child of that node:
  - `gate_iron_l` / `gate_iron_r`, `door_castle_l` / `door_castle_r`: rotate about Y. To swing both leaves away from the viewer at +Z use `l.rotation.y = +a`, `r.rotation.y = -a`, a up to 1.9 rad.
  - `lever_handle` and `winch_wheel`: rotate about X. `coffin_lid`: free. `portcullis`: move the whole piece up.
  - `banner_cloth`: moved by the shader, no code needed.
- **Markers** `fx_flame`, `fx_flame_0..n`, `fx_ember` are empty `Node3D`s at wicks and coal beds: put lights and particles there.
- **Grass** (`grass_a` to `grass_d`, 110 to 300 tris): take the mesh of the only `MeshInstance3D`, put it in a `MultiMesh`, no shadow casting. Set `pusher` (player position, radius in w) on `mat/grassblade.tres` to bend it around the player.
- **Statues** have no plinth: put `pedestal` (1.21 m) under them if wanted.

## Lighting notes from the tests

- Walls are 16 m and the towers up to 76 m high. With the default `directional_shadow_pancake_size` (20) the first shadow split loses these casters and the ground near the camera lights up along a straight line. Use 150, with `directional_shadow_blend_splits = true`.
- Twigs, railings and tracery need MSAA 2x or TAA. Trees, grass, fences, chains, banners and gates are imported without LODs because the automatic simplifier breaks thin shapes.
- Pieces are dark and matt by design (albedo .2 to .35). Judge them with a moon light of 1 to 1.5 and volumetric fog, not with an unlit preview.

## Materials (`res://env/mat/*.tres`)

| Shader | Used by | Parameters worth changing |
|---|---|---|
| `kit.gdshader` | all solid pieces | `ash` 0..1 (ash on up-facing parts, world space), `ash_color`, `wet` 0..1 (darker and glossy, for the arena rim), `wear` (bright chipped edges), `macro_strength` (large tone variation), `tint` |
| `ground.gdshader` (`ground.tres`) | terrain meshes | vertex colour r = ash, g = cobble path, b = wet mud, rest = soil; world-planar, needs no UVs; `puddles`, `blend_sharp`, `tile_m` |
| `banner.gdshader` (`banner.tres`, `banner_b.tres`) | `banner_cloth` | `wind`, `speed`; `banner_b` is the black and silver variant, set it as surface override |
| `foliage.gdshader` (`grassblade.tres`) | grass | `wind`, `wind_dir`, `pusher`, `tint` |
| `glass.gdshader` (`glass.tres`) | leaded glass | `glow`, `glow_color` (light behind the panes) |
| `ember.gdshader` (`ember.tres`) | coal beds, shrine core | `heat` 0..1 (0 = burnt out), `energy` |

Materials are shared. To change one instance only, duplicate the material and use `set_surface_override_material`. Vertex colour: rgb = baked AO times grime, a = edge wear (grass: a = bend weight).

## Texture sets (`res://tex/<name>_{d,n,orm}.jpg`, 2K, normals OpenGL, ORM = AO / roughness / metal)

Size of one repeat in metres: wall 2.4, block 2.2, rubble 2.5, stone 2, trim 2, slab 4, flag 2.4, cobble 2.4, cliff 4, mud 2, soil 3, ash 2, grass 2, iron 1, wood 2, plank 2, bark 1, roof 3, cloth 1, glass 1, coal 0.8.
Height maps `<name>_h.jpg` (1K): wall, block, rubble, flag, cobble, cliff, mud, soil, ash, grass, slab. `trim` is a 2 x 2 m sheet of horizontal bands (from the top: blind arcade .5, quatrefoils .25, leaves .25, dog-tooth .125, runes .125, roll .25, quoins .25, diaper .25 m). `cloth` is neutral grey, meant to be tinted. `glass_d` and `banner_d` are PNG with alpha.
Textures that belong to one prop are in `res://env/tex/`.

| Utility texture | Content |
|---|---|
| `fire_8x8.png` | looping flame, 64 frames, straight alpha, flame base near the lower edge of the cell; add or blend, 24 to 30 fps |
| `smoke_8x8.png` | dust burst, 64 frames, not looping, grey lit from the upper left, straight alpha |
| `embers_4x4.png`, `ashflakes_4x4.png` | 16 random sprites each |
| `p_soft.png`, `p_glow.png`, `p_spark.png`, `p_ring.png` | soft dot, star glow, stretched spark, shock ring |
| `slash.png` | sword trail: U = along the trail (bright end = blade), V = root to tip (bright edge) |
| `noise_rgba.png` | tiling, four independent noises | 
| `smoke_tile.jpg`, `caustic.jpg`, `streaks.jpg` | tiling cloud noise, water caustic, rain streaks |
| `ash_mask.jpg`, `macro.jpg` | tiling masks used by the shaders |
| `d_crack.png` + `_n.png` + `_e.jpg`, `d_blood.png` + `_n.jpg`, `d_ash.png`, `d_scorch.png` | decals; `d_crack_e` is a glow mask for ember cracks |

## Assembly recipes

- **Nave**: columns every 8 m at x = +-9, `cath_arcade` between them turned by 90 degrees, wall bays every 8 m at x = +-16 (front to the centre), `buttress_fly` outside at x = +-17.2 on the bay joints, front away from the church. For the 44 m arena move the walls to x = +-22 and drop the arcades.
- **West front** (tested): `front_center` (0, 0, 0), `front_tower_l` (-16.2, 0, -6.5), `front_tower_r` (16.2, 0, -6.5), `portal_main` (0, 0, 2.6), two `stair_8` (+-4, -2, 8.2), `stair_cheek` (+-8.6, -2, 8.6). Fog gate plane: 5.6 x 10 m at z = 2.6.
- **Bridge**: `bridge_span` every 12 m along X, `bridge_pier` on the joints, `balustrade` every 4 m at z = +-2.75, `post_lantern` at the heads (z = +-2.9), `bridge_ruin` for a torn end.
- **Ramparts**: `ramp_wall` every 8 m, walkway at y = 5; two flights (`stair_4` + `stair_2`, rise 2 + 3) add up to that height (not test-assembled). `gate_iron` hangs in `ramp_gate` without offset (tested, leaves opened to 1.2 rad).
- **Terrain**: any mesh with `mat/ground.tres` and vertex colours. Sink rocks and cliffs a little more on slopes.

## Cathedral

Contact sheet: `docs/env_cathedral.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `cath_win` | 8 x 16 x 2.5 | base centre | 8 x | 5712 | 5 convex | nave wall bay, traceried window with broken leaded glass |
| `cath_win_b` | 8.04 x 16.8 x 2.18 | base centre | 8 x | 5244 | 5 convex | wall bay, tracery smashed, broken top |
| `cath_wall` | 8 x 16 x 2.5 | base centre | 8 x | 4878 | 2 convex | blind wall bay |
| `cath_ruin_a` | 8.01 x 15.93 x 2.18 | base centre | 8 x | 4750 | 4 convex | bay broken open down to the sill |
| `cath_ruin_b` | 8.01 x 12.2 x 2.18 | base centre | 8 x | 3624 | 4 convex | end of a wall: stepped break, high side at -X |
| `cath_arcade` | 8 x 7 x 2.3 | ground level, y 9 | 8 x | 1952 | 2 convex | arch between two columns, sits at y 9-16 (origin on the floor) |
| `cath_arcade_b` | 2.49 x 7.67 x 1.64 | ground level, y 9 | 8 x | 850 | 1 convex | broken arcade, stump on the -X column |
| `vault_bay` | 7.87 x 6.6 x 7.87 | ground level, y 5.98 | 8 x 8 | 2124 | none (overhead) | rib vault cell, springs at y 6; lift it as needed |
| `col_whole` | 2.53 x 12.01 x 2.53 | base centre | 8 | 3560 | 3 convex | clustered column, 12 m, capital carries cath_arcade |
| `col_broken_a` | 2.44 x 7.05 x 2.44 | base centre | 8 | 2000 | 3 convex | column broken at 7 m |
| `col_broken_b` | 2.98 x 2.93 x 3.02 | ground level, y -0.22 | 8 | 1500 | 3 convex | stump, 2.9 m |
| `col_base` | 2.44 x 2.16 x 2.44 | base centre | - | 1280 | 2 convex | bare base |
| `col_capital` | 2.54 x 2.61 x 2.69 | ground level, y -0.12 | - | 1440 | 1 convex | fallen capital |
| `col_drums` | 6.12 x 2.02 x 2.88 | ground level, y -0.16 | - | 1596 | 3 convex | row of fallen drums, good cover / dodge obstacle |
| `col_respond` | 1.76 x 11.54 x 1.76 | base centre | 8 | 2360 | 2 convex | half column against a wall (wall plane z = 0) |
| `buttress` | 2.21 x 14.63 x 2.37 | base centre | 8 | 833 | 4 convex | stepped buttress, wall plane z = 0, projects to +Z |
| `buttress_fly` | 2.04 x 19.03 x 9.04 | base centre | 8 | 1992 | 5 convex | pier with flying arch; the arch reaches the wall 9 m behind, front +Z looks away from the church |
| `portal_main` | 16.24 x 18.99 x 4.37 | base centre | - | 10448 | 6 convex | portal for the fog gate: opening 5.6 m wide, 10.05 m high, 4.4 m deep |
| `rose_ring` | 9.09 x 9.08 x 1.2 | base centre | - | 3924 | 1 convex | free rose window ring, 9 m, stands on its rim |
| `front_center` | 16.92 x 40.26 x 2.94 | base centre | - | 8014 | 3 convex | west wall with rose; door matches portal_main. Its back (-Z) is the inner nave face |
| `front_tower_l` | 16.34 x 76.49 x 16.34 | base centre | - | 23064 | 3 convex | whole tower with spire, 76 m |
| `front_tower_r` | 16.34 x 40.3 x 16.34 | base centre | - | 9526 | 3 convex | broken tower, 40 m |

## Sunken Ward, ramparts, bridge, stairs

Contact sheet: `docs/env_ward.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `ward_wall` | 4 x 4.84 x 1.02 | base centre | 4 x | 652 | 1 convex | cloister / courtyard wall |
| `ward_win` | 4 x 5.64 x 1.04 | base centre | 4 x | 1690 | 4 convex | wall with open window, sill y 1.3 |
| `ward_door` | 4 x 5.68 x 1.02 | base centre | 4 x | 984 | 3 convex | walk-through arch |
| `ward_ruin_a` | 4 x 4.9 x 1.02 | base centre | 4 x | 944 | 1 convex | stepped wall end, high side -X |
| `ward_ruin_b` | 4.27 x 2.35 x 2.81 | ground level, y -0.18 | 4 x | 886 | 1 convex | low broken wall with fallen stones |
| `ward_ruin_c` | 4.01 x 5 x 1.02 | base centre | 4 x | 974 | 3 convex | window bay broken open |
| `ward_pier` | 1.31 x 5.71 x 1.33 | base centre | - | 196 | 1 convex | corner pier |
| `ward_cloister` | 4.04 x 4.74 x 0.81 | base centre | 4 x | 2366 | 5 convex | two-arch cloister bay |
| `ward_cloister_b` | 4.03 x 4.72 x 1.84 | ground level, y -0.13 | 4 x | 1422 | 2 convex | destroyed cloister bay |
| `ramp_wall` | 8.02 x 6.97 x 3.73 | base centre | 8 x | 2732 | 2 convex | rampart: outer face +Z, walkway at y 5 behind the merlons |
| `ramp_wall_b` | 8.02 x 6.38 x 3.71 | base centre | 8 x | 2556 | 2 convex | rampart, merlons broken |
| `ramp_gate` | 8.01 x 7.03 x 4.22 | ground level, y -0.06 | 8 x | 3204 | 4 convex | rampart with passage; gate_iron fits the opening |
| `ramp_tower` | 9.79 x 15.14 x 9.8 | base centre | - | 4592 | 13 convex | round tower 9.8 m, 15 m high; closed, walkable platform at y 13, no door or inner stair |
| `bridge_span` | 12 x 8.33 x 6.52 | deck level | 12 x | 3048 | 3 convex | bridge deck y 0, runs along X, 6 m wide |
| `bridge_pier` | 3.5 x 26 x 10 | deck level | 12 x | 412 | 3 convex | pier 26 m deep, top at y 0; place between spans (x = 6 + 12 n) |
| `bridge_ruin` | 3.83 x 8.35 x 6.52 | deck level | 12 x | 1004 | 2 convex | torn-off span stub, solid at -X |
| `balustrade` | 4 x 1.17 x 0.54 | base centre | 4 x | 998 | 1 convex | parapet, 1.18 m |
| `balustrade_b` | 4 x 1.29 x 1.05 | ground level, y -0.12 | 4 x | 770 | 2 convex | broken parapet |
| `post_lantern` | 1.02 x 3.52 x 1 | base centre | - | 778 | 2 convex | lantern pillar for bridge heads; put a light at y 2.2 |
| `stair_2` | 2 x 3.01 x 4.53 | base centre | 2 x | 680 | 1 convex | rise 3.0, run 4.5, 2 m wide; climbs towards -Z |
| `stair_4` | 4 x 2.01 x 4.03 | base centre | 4 x | 452 | 1 convex | rise 2.0, run 4.0; climbs towards -Z |
| `stair_8` | 8 x 2.01 x 4.04 | base centre | 8 x | 845 | 1 convex | rise 2.0, run 4.0, monumental |
| `stair_cheek` | 1.05 x 3.57 x 5.66 | base centre | - | 384 | 3 convex | cheek wall for a 2 m rise |
| `stair_ruin` | 4.34 x 2.06 x 4.04 | ground level, y -0.06 | 4 x | 798 | 1 convex | stair with a missing corner |

## Floors

Contact sheet: `docs/env_floors.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `floor_a` | 4 x 0.2 x 4 | walking surface | 4 x 4 | 512 | 1 convex | flagstones, top y 0 |
| `floor_b` | 4.01 x 0.25 x 4 | walking surface | 4 x 4 | 452 | 1 convex | broken, stones missing, mud bed showing |
| `floor_c` | 4 x 0.4 x 4 | walking surface | 4 x 4 | 362 | 1 convex | flagstones, some sunk or tilted |
| `floor_edge` | 4 x 0.4 x 4.28 | walking surface | 4 x 4 | 880 | 1 convex | +Z edge ragged |
| `floor_ward` | 4 x 0.05 x 4 | walking surface | 4 x 4 | 288 | 1 convex | thin cobble sheet, may be scaled |
| `floor_nave` | 8 x 0.02 x 8 | walking surface | 8 x 8 | 512 | 1 convex | thin slab sheet for the arena, may be rotated by 90 degrees |

## Graves, swords, shrine, remains

Contact sheet: `docs/env_graves.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `tomb_a` | 0.78 x 1.15 x 0.23 | base centre | - | 2499 | 1 convex | cracked round headstone |
| `tomb_b` | 1.03 x 1.74 x 0.47 | ground level, y -0.36 | - | 244 | 1 convex | pointed headstone on a base |
| `tomb_c` | 1.66 x 1.82 x 1.03 | ground level, y -0.38 | - | 418 | 1 convex | shouldered headstone with mound |
| `tomb_d` | 1.26 x 1.28 x 0.87 | ground level, y -0.38 | - | 400 | 1 convex | small leaning headstone |
| `tomb_e` | 1.06 x 1.47 x 1.04 | ground level, y -0.35 | - | 528 | 2 convex | snapped headstone |
| `tomb_ledger` | 2.18 x 0.24 x 3.19 | base centre | - | 242 | 1 convex | sunken ledger slab |
| `cross_a` | 0.85 x 1.95 x 0.74 | base centre | - | 3500 | 2 convex | flared stone cross on steps |
| `cross_b` | 1.68 x 2.49 x 1.58 | ground level, y -0.18 | - | 534 | 2 convex | ringed cross |
| `cross_wood` | 0.88 x 1.52 x 1.54 | ground level, y -0.2 | - | 840 | 1 convex | lashed wooden cross with mound |
| `sarcophagus` | 1.63 x 1.21 x 2.6 | base centre | - | 294 | 1 convex | chest tomb, lid askew |
| `coffin` | 0.71 x 0.53 x 2.06 | base centre | - | 424 | 1 convex | closed coffin; `coffin_lid` is a separate node; nodes `coffin_lid` (0, 0.4, 0) |
| `grave_open` | 4.38 x 2.53 x 5.25 | ground level, y -1.25 | - | 1738 | 7 convex | opening scene. Cut a hole of 1.9 x 3.1 m in the terrain; the skirt covers up to 0.75 m of ragged border. Coffin floor at y -1.23 |
| `fence_iron` | 3.1 x 1.8 x 0.33 | ground level, y -0.1 | 3 x | 752 | 1 convex | graveyard railing |
| `sword_stuck_a` | 0.46 x 1.25 x 0.41 | ground level, y -0.14 | - | 398 | none | sword in the ground |
| `sword_stuck_b` | 0.96 x 1.05 x 0.55 | ground level, y -0.14 | - | 468 | none | sword and snapped blade |
| `sword_field` | 2.62 x 2.72 x 2.27 | ground level, y -0.14 | - | 2312 | 1 convex | memorial of nine blades and two spears |
| `oathflame` | 3.05 x 2.06 x 3.02 | ground level, y -0.12 | - | 9040 | 9 convex | rest point. Markers `fx_flame`, `fx_ember`; heat = shader parameter `heat` of the ember material; nodes `fx_flame` (0, 0.24, 0), `fx_ember` (0, 0.8, 0) |
| `corpse_sit` | 0.63 x 0.98 x 0.47 | base centre | - | 9000 | none (capsule r .3, h .9) | sitting skeleton, loot spot |
| `corpse_lie` | 0.51 x 0.29 x 1.72 | base centre | - | 9000 | none | lying skeleton, head at -Z |
| `skull` | 0.15 x 0.23 x 0.22 | base centre | - | 1500 | none | loose skull |
| `raven` | 0.16 x 0.34 x 0.42 | base centre | - | 2500 | none | perched raven |

## Statues and altar

Contact sheet: `docs/env_statues.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `st_queen` | 3.06 x 3.6 x 3.24 | base centre | - | 15000 | 2 convex | chained queen, Cathedral Steps |
| `st_angel` | 4.08 x 3.7 x 1.38 | base centre | - | 13999 | 2 convex | mourning angel at Oathflame I |
| `st_mourner` | 1.06 x 2.7 x 1.47 | base centre | - | 9000 | 2 convex | draped woman |
| `st_gargoyle` | 1.38 x 1.75 x 1.48 | base centre | - | 10999 | 1 convex | crouching gargoyle, on piers and buttresses |
| `st_gargoyle_b` | 1.58 x 1.9 x 1.97 | base centre | - | 9000 | 1 convex | prowling gargoyle |
| `st_cherub` | 0.67 x 1 x 0.66 | base centre | - | 4999 | 1 convex | kneeling child angel for graves |
| `st_reaper` | 2.79 x 3.2 x 1.77 | base centre | - | 11000 | 2 convex | hooded reaper |
| `pedestal` | 1.71 x 1.21 x 1.72 | base centre | - | 296 | 1 convex | plinth 1.2 m for every statue |
| `altar` | 2.93 x 1.08 x 1.43 | base centre | - | 242 | 1 convex | high altar |

## Trees, grass, rocks, cliffs

Contact sheet: `docs/env_nature.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `tree_hanged` | 10 x 10.39 x 9.61 | ground level, y -0.27 | - | 15936 | 1 convex | broad hero tree, 10 m |
| `tree_gnarl_a` | 7.85 x 9.34 x 9.2 | ground level, y -0.24 | - | 12160 | 1 convex | tall bare tree |
| `tree_gnarl_b` | 6.96 x 6.69 x 5.87 | ground level, y -0.24 | - | 12518 | 1 convex | leaning tree |
| `tree_gnarl_c` | 4.97 x 4.96 x 3.49 | ground level, y -0.2 | - | 4402 | 1 convex | young tree, 4.4k tris |
| `tree_dead_a` | 8.36 x 7.5 x 8.64 | base centre | - | 13999 | 1 convex | thick antler-like tree |
| `log_a` | 5.21 x 1.35 x 1.35 | ground level, y -0.16 | - | 6000 | 3 convex | fallen trunk |
| `stump_a` | 1.7 x 0.68 x 1.9 | base centre | - | 3498 | 1 convex | stump |
| `roots_a` | 4.2 x 1.54 x 2.74 | ground level, y -0.09 | - | 9000 | none (box 3.6 x 1.2 x 2.2 if it should block) | root plate in a bank |
| `roots_b` | 2.6 x 0.21 x 1.24 | base centre | - | 5000 | none | flat roots |
| `branches` | 1.6 x 0.52 x 1.96 | base centre | - | 1999 | none | three loose branches |
| `brambles` | 1.58 x 0.87 x 2.86 | base centre | - | 1056 | none (box 1.4 x .6 x 2.4 if it should block) | thorn runners |
| `grass_a` | 0.64 x 0.42 x 0.56 | base centre | - | 230 | none | dead grass, MultiMesh |
| `grass_b` | 1.04 x 0.6 x 0.91 | base centre | - | 170 | none | dead grass, wide |
| `grass_c` | 0.52 x 0.24 x 0.52 | base centre | - | 300 | none | dead grass, low |
| `grass_d` | 0.84 x 1.01 x 0.64 | base centre | - | 110 | none | reeds, 1 m |
| `rock_a` | 2.62 x 2.04 x 3.74 | ground level, y -0.36 | - | 3500 | 1 trimesh | craggy boulder |
| `rock_b` | 3.39 x 1.17 x 1.66 | ground level, y -0.2 | - | 4499 | 1 trimesh | split rock group |
| `rock_c` | 1.99 x 0.78 x 1.09 | ground level, y -0.07 | - | 2200 | 1 trimesh | flat boulder |
| `rock_d` | 2.4 x 1.46 x 3.05 | ground level, y -0.18 | - | 2600 | 1 trimesh | block |
| `rock_set_a` | 2.24 x 1.48 x 3.36 | ground level, y -0.18 | - | 898 | 1 convex | boulder |
| `rock_set_b` | 2.65 x 1.25 x 3.27 | ground level, y -0.14 | - | 900 | 1 convex | boulder |
| `rock_set_c` | 2.11 x 1.09 x 2.07 | ground level, y -0.13 | - | 900 | 1 convex | boulder |
| `rock_set_d` | 2.14 x 1.76 x 1.96 | ground level, y -0.21 | - | 899 | 1 convex | boulder |
| `rock_set_e` | 1.81 x 1.21 x 3 | ground level, y -0.15 | - | 900 | 1 convex | boulder |
| `rock_set_f` | 2.12 x 1.25 x 2.76 | ground level, y -0.15 | - | 900 | 1 convex | boulder |
| `cliff_a` | 21.98 x 7.82 x 7.18 | ground level, y -0.32 | - | 8999 | 1 trimesh | rock shelf, 22 m |
| `cliff_b` | 10 x 7.2 x 7.72 | ground level, y -0.22 | - | 5999 | 1 trimesh | cliff face, 10 m |
| `cliff_c` | 8 x 7.31 x 6.28 | ground level, y -0.22 | - | 6000 | 1 trimesh | cliff face, 8 m |
| `cliff_d` | 19.41 x 19.99 x 9.97 | ground level, y -0.39 | - | 9000 | 1 trimesh | ravine wall, 20 m |
| `gravel` | 3 x 1.13 x 3.03 | base centre | - | 5000 | none (cylinder r 1.3, h .8) | gravel heap |

## Doors, gates, fire, cloth, furniture, rubble

Contact sheet: `docs/env_props.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `door_castle` | 2.92 x 4.3 x 0.43 | base centre | - | 8998 | 2 convex | arched oak double door. Leaves `door_castle_l`, `door_castle_r`; nodes `door_castle_r` (1.311, 0, 0.114), `door_castle_l` (-1.443, 0, 0.032) |
| `gate_iron` | 2.95 x 2.93 x 0.1 | base centre | - | 8997 | 2 convex | shortcut gate. Leaves `gate_iron_l`, `gate_iron_r`; nodes `gate_iron_r` (1.455, 0, 0.013), `gate_iron_l` (-1.455, 0, 0) |
| `portcullis` | 2.95 x 3.65 x 0.12 | ground level, y -0.05 | - | 2056 | 1 convex | raise the node by 3.4 m |
| `lever` | 0.75 x 1.4 x 0.96 | base centre | - | 552 | 1 convex | `lever_handle` turns about X, +35 to -35 degrees; nodes `lever_handle` (0, 0.46, 0) |
| `winch` | 1.43 x 1.57 x 1.24 | base centre | - | 4964 | 1 convex | `winch_wheel` turns about X; nodes `winch_wheel` (0, 1, 0) |
| `brazier` | 0.9 x 1.46 x 0.96 | base centre | - | 2350 | 1 convex | iron fire basket; nodes `fx_flame` (0, 1.24, 0) |
| `brazier_stone` | 2.06 x 1.98 x 2.06 | base centre | - | 2274 | 2 convex | large fire bowl; nodes `fx_flame` (0, 1.8, 0) |
| `torch_wall` | 0.36 x 0.87 x 0.59 | wall plate | - | 1020 | none | wall plane z = 0, basket towards +Z; nodes `fx_flame` (0, 0.32, 0.42) |
| `candles` | 0.57 x 0.32 x 0.54 | base centre | - | 1386 | none | guttered candles; nodes `fx_flame_0` (0.003, 0.33, 0), `fx_flame_4` (-0.087, 0.12, 0.1) |
| `candle_stand` | 0.57 x 1.5 x 0.51 | base centre | - | 1343 | 1 convex | pricket stand, 7 candles; nodes `fx_flame_0` (0.24, 1.459, 0), `fx_flame_6` (0, 1.501, 0) |
| `candelabra` | 1.04 x 1.54 x 1.05 | base centre | - | 7998 | 1 convex | five-arm candelabra |
| `candle_a` | 0.2 x 0.3 x 0.2 | base centre | - | 1798 | none | single candle |
| `lantern` | 0.21 x 0.42 x 0.21 | base centre | - | 2500 | none | hand lantern |
| `chandelier` | 2.6 x 2.58 x 2.58 | top centre | - | 9000 | none | origin at the top ring, hangs to y -2.58 |
| `banner_long` | 2.22 x 5.17 x 0.16 | top centre | - | 2234 | none | origin at the pole; `banner_cloth` is a separate node; nodes `banner_cloth` (0, 0, 0) |
| `banner_stand` | 1.1 x 4.28 x 0.62 | ground level, y -0.3 | - | 410 | 1 convex | banner on a pole; `banner_cloth` separate; nodes `banner_cloth` (0, 3.2, 0) |
| `chain_v` | 0.12 x 2.07 x 0.1 | top centre | 2 y | 1024 | none | hanging chain, origin at the top; stack every 2 m |
| `chain_sag` | 4.07 x 0.84 x 0.1 | chain ends | 4 x | 2304 | none | sagging chain, ends at y 0 |
| `pew` | 2.17 x 1.06 x 0.61 | base centre | - | 204 | 2 convex | church bench |
| `pew_b` | 2.48 x 0.51 x 1.44 | base centre | - | 388 | 1 convex | overturned bench |
| `cart` | 1.85 x 1.42 x 3.3 | base centre | - | 7000 | 1 convex | cart |
| `well` | 2.56 x 3.4 x 2.36 | base centre | - | 7999 | 2 convex | roofed well |
| `pillory` | 1.58 x 1.9 x 1.19 | base centre | - | 4000 | 1 convex | pillory |
| `jar` | 0.66 x 0.75 x 0.66 | base centre | - | 1499 | 1 convex | jar |
| `rubble_a` | 4.7 x 1.93 x 3.64 | ground level, y -0.34 | - | 2134 | 1 convex | rubble heap |
| `rubble_b` | 4.37 x 1.56 x 2.58 | ground level, y -0.36 | - | 2104 | 1 convex | rubble slope against a wall (wall at z -1.1) |
| `rubble_c` | 3.09 x 0.48 x 2.2 | ground level, y -0.18 | - | 968 | none | scattered stones |
| `stones_s` | 2.35 x 0.3 x 0.38 | ground level, y -0.08 | - | 176 | none | four single stones `stone_a` to `stone_d` for MultiMesh |

## Skyline

Contact sheet: `docs/env_skyline.jpg` (blue figure = 1.82 m).

| Piece | Size x y z (m) | Origin / lowest y | Snap (m) | Tris | Collision | Use |
|---|---|---|---|---|---|---|
| `sky_cath` | 86.95 x 120 x 90.02 | base centre | - | 12000 | none | twin-spired cathedral, far vista |
| `sky_castle` | 76.49 x 150.06 x 147.22 | base centre | - | 10000 | none | castle on its rock |
| `sky_spires` | 77.32 x 95.01 x 79.59 | base centre | - | 11000 | none | cathedral, far |
