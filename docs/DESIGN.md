# OATH OF ASH / 灰の誓い - design bible & technical contract
Dark-fantasy souls-like. Godot 4.8 Forward+, GDScript (statically typed), Windows. An original world: it borrows the mood and
mechanics of the genre, never the names, logos, text or assets of another game. `game/` = Godot project (res://), `pipeline/` = asset scripts, `docs/` = notes.

## Space conventions
- glTF/Godot space, metres, +Y up. **Characters face +Z**, their left is +X. In game code an actor's forward is `global_basis.z`.
- One humanoid skeleton (pipeline/gltf_kit.py, UAL2 bone names) for everybody. Bone global orientation is canonical, so clips are interchangeable.
  Node layout of every character/anim GLB: `Armature/Skeleton3D/<meshes>`. Track paths `Armature/Skeleton3D:bone`.
  Differences in body size are handled by `Skeleton3D.motion_scale` = pelvis rest height / 0.917.
- Root motion = `root` bone translation (+Z forward of the actor; root bone local axes: X=x, Y=-z, Z=y). `pelvis` = body motion.
- WEAPON FRAME: origin = centre of main-hand grip, +Y to the tip, +X primary cutting edge, +Z flat. Sockets: bones weapon_r, weapon_l, shield_l (kit.add_sockets).
  A two-handed weapon's off-hand grip is a point on the weapon's -Y axis (below the main hand), stored in weapons.json as `offhand_y`.
- Heights: player 1.82 m; skeletons 1.75; elite knight 2.05; necromancer 1.95; boss 3.7 m to the skull (horns ~4.2).

## Cast
- **Player - the Oathbound (誓いの騎士)**: mint `armored-skeleton-knight` (undead knight, glowing blue eyes, tattered red cape) minus fused sword/shield.
- **Boss - VALZEIN, THE ASHEN SERAPH (灰翼の熾天使 ヴァルゼイン)**: mint `armored-demon-lord` + huge ember-cracked greatsword "Requiem". Phase 2: armour cracks ignite, wings burn,
  halo of spectral swords, blade aflame.
- **NPC - Oldren, the Last Sentinel (最後の番人 オルドレン)**: mint `black-armored-knight`, stands with hands on his sword beside the first Oathflame. Static pose + breathing.
- Enemies: **Hollow Bones** (skeleton-warrior: sword + round shield; also shieldless variant), **Cursed Vigilant** (medieval-knight-armor + a helmet, dark steel, halberd; elite),
  **Ash Cantor** (hooded-necromancer: staff, ranged ash bolts, floats).

## World (one continuous level, ~250 m of path, night, eclipse, falling ash)
1. *Hillside of Unmarked Graves*: player rises from an open grave. Tombstones, dead trees, fog, glowing ground messages teach controls. 2 Hollow Bones.
2. *Oathflame I*: a sword wreathed in embers in a ring of stones, Oldren beside it, gothic angel statue. Rest, level up, refill, respawn enemies.
3. *Bridge of Vows*: long stone bridge over a mist ravine; first full view of the CATHEDRAL OF ILVARETH against the eclipse (vista + area title).
4. *Sunken Ward*: ruined courtyard/cloister. 3 Hollow Bones + 1 Ash Cantor on a ledge. Claymore on a corpse. Side stair up to ramparts -> katana guarded; iron gate shortcut back to Oathflame I.
5. *Cathedral Steps*: braziers, chained-queen gothic statues, Cursed Vigilant elite. Oathflame II just before the fog gate.
6. *Fog gate -> boss arena*: the roofless nave of the cathedral, ~44 m across, 3 cm of black water mirroring the eclipse and embers, broken columns at the rim (none in the middle).

## Combat spec (60 Hz physics)
Player: HP 100 base, Stamina 100, Focus 60, 4 Ember Flasks (heal 45 over 0.9 s). Stamina regen 42/s after 0.5 s; none while attacking/rolling, 40% while guarding.
Roll: 22 stamina, i-frames 0.05-0.42 s, 4.2 m. Backstep: 14, i-frames 0.03-0.25. Sprint 11/s. Input buffer 0.35 s. Poise with hyper-armour windows on greatsword heavies.
Attacks: light, heavy (hold = charge), running, rolling, weapon art (Focus). Guard (shield 85% / 2H 45% reduction, drains stamina, guard break). Parry (ls) 0.08-0.26 s -> riposte. Backstab.
Weapons: `ls` Oathkeeper Longsword + kite shield; `gs` Gravewarden Claymore; `kt` Yugiri (夕霧) katana. Tap to cycle (found in the world).
Currency "Ash" (灰), dropped at death in a recoverable ember stain; spend at Oathflames on Vigor / Endurance / Strength / Focus.
Hit feedback: hit-stop 0.05-0.12 s, camera trauma, sparks/blood-ash, rumble. Damage only from swept weapon capsules between ticks, one hit per target per swing.
Lock-on: middle mouse / R3; target switch with mouse flick / right stick. Camera: collision, soft follow, framing for a 4 m boss.

## Audio lines: docs/SCRIPT.json (ids are used by code). Speech is Japanese, subtitles EN (+ JP optional).
