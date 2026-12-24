class_name CineBoss extends RefCounted
## Everything the camera does around Valzein: the meeting (30 s, retry 2.4 s), the burning (16.6 s, retry 5 s), the last breath. All shots are laid out in a frame that stands on him.
var D: Director
func _init(d: Director) -> void: D = d
static func mark(n: String, def: Transform3D) -> Transform3D: var w := Game.world; var m: Variant = w.get("mark") if is_instance_valid(w) else null; return (m[n] as Transform3D).orthonormalized() if m is Dictionary and m.has(n) else def
static func flat(v: Vector3) -> Vector3: var q := v.slide(Vector3.UP); return q.normalized() if q.length() > 0.01 else Vector3.BACK
static func facing(o: Vector3, dir: Vector3) -> Transform3D: return Transform3D(Basis(Vector3.UP, atan2(dir.x, dir.z)), o)
## He kneels a little behind the middle, towards the altar, back to the gate.
static func home() -> Transform3D:
	var a := mark("arena", Transform3D()); var al := mark("altar", Transform3D(Basis(), a.origin - a.basis.z * 18.0)); var d := flat(al.origin - a.origin); return facing(a.origin + d * 3.0, d)
func _boss() -> Boss: return Game.boss as Boss
func _hold(p: Player, xf: Transform3D) -> void: ## the hero stands still, sword low, and is really there
	p.auto = {"world": true}; p.global_transform = xf.orthonormalized(); p.velocity = Vector3.ZERO; p.guarding = false; p.st = Player.S.FREE; p.rig.stop(0.0); p.rig.upper(&"", 0.0); p.rig.reset_blend(); p.invulnerable = true
func _free(p: Player) -> void: p.auto = {}; p.invulnerable = false; p.rig.mods.look_weight = 0.0; if p.st == Player.S.SCRIPT: p.st = Player.S.FREE; p.rig.stop(0.25)
func _angel(k: float) -> void: if is_instance_valid(Game.world) and Game.world.has_method("show_angel"): Game.world.show_angel(k) ## her wings behind his would make four
func _music_to(n: String) -> void: if Sfx.music_name != n: Sfx.handover(n)

# ---------- the meeting ----------
const KEY_FROM := Vector3(-3.1, 1.2, -4.6)
const PRAY := [[&"spine_03", Vector3.RIGHT, -8.0], [&"upperarm_l", Vector3.RIGHT, 40.0], [&"upperarm_r", Vector3.RIGHT, 40.0], [&"hand_l", Vector3.RIGHT, -32.0], [&"hand_r", Vector3.RIGHT, -32.0], [&"neck_01", Vector3.RIGHT, -16.0], [&"Head", Vector3.RIGHT, -20.0]]
func intro(first: bool) -> Cine:
	var b := _boss(); var p := Game.player; var hx := home(); var I := facing(hx.origin, -hx.basis.z); b.directed = true; b.home = hx
	var w := func(v: Vector3) -> Vector3: return I * v
	var B := func(n: StringName, off := Vector3.ZERO) -> Vector3: return b.rig.bone_pos(n) + I.basis * off
	var W := func(off: Vector3) -> Vector3: return p.global_position + I.basis * off
	var c := Cine.new("boss_intro", 29.9 if first else 2.5); var turned := [false]
	var turn := func() -> void: # the clip ends facing away from the actor: hand the half turn over to the node, the body stays where it is
		if turned[0]: return
		turned[0] = true; b.rotate_y(PI); b.rig.inert.pre_yaw -= PI; b.rig.speed = 1.0
	var edge := func(on: bool) -> void: # his fighting edge light turns the folded wings, seen along their skin, into white paper: it waits until they open
		if on and b.has_method("_edge_light"): b.call("_edge_light")
		else: Vfx.rim(b.rig, Color(0.72, 0.75, 0.86), 0.0)
	var key: Array[Node] = [null, null]
	var plain := func() -> void: for q: Variant in key: if is_instance_valid(q): (q as Node).queue_free()
	var finish := func(sk: bool) -> void:
		_free(p); plain.call(); _angel(1.0); b.rig.speed = 1.0; edge.call(true)
		if sk:
			b.global_transform = facing(I.origin, I.basis.z); b.rig.stop(0.0); b.rig.reset_blend()
		else: turn.call()
		if sk and first: _hold(p, facing(_floor(I * Vector3(0, 0, 11.5)), -I.basis.z)); _free(p); Sfx.music("boss1", 0.4)
		elif first: _music_to("boss1")
		b.start_fight(); Game.cam.snap(); Game.cam.pitch = -0.10; if first: Game.set_flag("boss_met")
	c.done = finish
	if not first:
		c.skippable = false; c.letterbox = false
		c.shot(0.0, {"world": true, "hand": 0.3, "ease": 0.9, "k": [[W.call(Vector3(-1.5, 0.75, 1.6)), func() -> Vector3: return B.call(&"spine_03"), 44.0, -2.0], [W.call(Vector3(-1.2, 1.2, 2.4)), func() -> Vector3: return B.call(&"spine_03"), 48.0], [func() -> Vector3: return (D.gameplay_view()[0] as Transform3D).origin, func() -> Vector3: var x: Transform3D = D.gameplay_view()[0]; return x.origin - x.basis.z * 8.0, 58.0]]})
		c.at(0.0, func() -> void: b.dormant(hx); b.ai = Boss.A.CINE; b.rig.play(&"cin_rise", 0.0, 1.0, 5.6); b.rig.reset_blend(); p.auto = {"world": true}; Sfx.music("boss1", 0.35)); c.at(0.73, func() -> void: _wings(b, 0.55)); return c
	c.music = "boss_intro"; var clip0 := 15.77 # wings_open (6.33) falls on 22.1
	# 1. heels in black water, he is a small shape at the far end
	c.shot(0.0, {"world": true, "hand": 0.30, "focus": [[0.0, 2.6], [2.2, 2.6], [4.2, 18.0]], "blur": 0.06, "ease": 0.3, "k": [[func() -> Vector3: return W.call(Vector3(0.62, 0.24, 2.3)), func() -> Vector3: return W.call(Vector3(-0.10, 0.95, -4.0)), 36.0, 1.5], [func() -> Vector3: return W.call(Vector3(0.80, 0.34, 2.9)), func() -> Vector3: return W.call(Vector3(-0.15, 1.35, -5.0)), 36.0]]})
	# 2. "does someone still pray?": the face comes up over the hilt
	c.shot(5.6, {"world": true, "hand": 0.12, "focus": func() -> Vector3: return B.call(&"Head"), "blur": 0.07, "k": [[w.call(Vector3(-4.7, 0.95, -2.7)), w.call(Vector3(0.0, 1.80, -0.1)), 34.0, 1.0], [w.call(Vector3(-3.55, 1.25, -3.75)), func() -> Vector3: return B.call(&"Head", Vector3(0, -0.06, 0)), 27.0]]})
	# 3. "I yield this light to no one": past his face to the small knight
	c.shot(10.4, {"world": true, "exposure": 0.62, "hand": 0.14, "focus": [[12.6, func() -> Vector3: return B.call(&"Head")], [14.2, func() -> Vector3: return p.rig.bone_pos(&"spine_03")]], "blur": 0.05, "k": [[w.call(Vector3(2.7, 2.35, -5.2)), w.call(Vector3(0.2, 1.75, 4.0)), 32.0, -1.0], [w.call(Vector3(2.2, 2.2, -5.0)), w.call(Vector3(-0.1, 1.60, 6.0)), 31.0]]})
	# 4. he gets up; the lens is on the floor
	c.shot(16.4, {"world": true, "hand": 0.18, "focus": func() -> Vector3: return B.call(&"spine_03"), "blur": 0.05, "k": [[w.call(Vector3(0.80, 0.24, 9.4)), w.call(Vector3(0.05, 2.45, 0.0)), 33.0, 0.8], [w.call(Vector3(0.30, 0.30, 8.0)), w.call(Vector3(0.20, 2.95, 0.0)), 38.0]]})
	# 5. the wings, on the hit
	c.shot(21.35, {"world": true, "hand": 0.22, "ease": 0.5, "k": [[w.call(Vector3(1.05, 0.55, 14.3)), w.call(Vector3(0.1, 2.75, 0.0)), 37.0], [w.call(Vector3(1.45, 0.80, 15.9)), w.call(Vector3(0.1, 2.85, 0.0)), 37.0]]})
	# 6. the point of the sword
	c.shot(24.55, {"world": true, "hand": 0.20, "focus": [[24.5, func() -> Vector3: return b.sword.global_transform * Vector3(0, 2.3, 0)], [25.6, func() -> Vector3: return b.sword.global_transform * Vector3(0, 2.3, 0)], [26.5, func() -> Vector3: return B.call(&"Head")]], "blur": 0.09, "k": [[w.call(Vector3(2.75, 1.22, 6.1)), w.call(Vector3(0.35, 2.55, 0.6)), 38.0, -1.0], [w.call(Vector3(2.50, 1.30, 5.3)), w.call(Vector3(0.30, 2.55, 0.8)), 37.0]]})
	# 7. behind the knight, and the fight is on
	c.shot(27.2, {"world": true, "hand": 0.25, "ease": 0.95, "k": [[func() -> Vector3: return W.call(Vector3(1.15, 1.42, 2.35)), func() -> Vector3: return B.call(&"spine_03", Vector3(0, -0.3, 0)), 46.0], [func() -> Vector3: return W.call(Vector3(1.05, 1.55, 3.0)), func() -> Vector3: return B.call(&"spine_03", Vector3(0, -0.5, 0)), 50.0], [func() -> Vector3: return (D.gameplay_view()[0] as Transform3D).origin, func() -> Vector3: var x: Transform3D = D.gameplay_view()[0]; return x.origin - x.basis.z * 11.0, 58.0]]})
	c.at(0.0, func() -> void:
		b.dormant(hx); edge.call(false); b.rig.reset_blend(); var from := I * Vector3(0.0, 0.0, minf(20.0, maxf(15.0, p.global_position.distance_to(I.origin)))); _hold(p, facing(_floor(from), -I.basis.z)); var v := -I.basis.z * 0.42; p.auto = {"world": true, "move": Vector2(v.x, v.z)}; Vfx.ash_fall(0.4, 0.25); Sfx.ambience({"cathedral_hum": -3.0, "water_drip": -4.0}, 1.0))
	c.at(5.6, func() -> void: _hold(p, facing(_floor(I * Vector3(0, 0, 11.5)), -I.basis.z)))
	c.say(5.3, "b01", b); c.say(10.45, "b02", b); c.say(25.05, "b03", b)
	c.at(clip0, func() -> void: b.ai = Boss.A.CINE; b.rig.play(&"cin_rise", 0.35)); c.sfx(clip0 + 7.55, "sword_drag", func() -> Vector3: return b.global_position, -4.0)
	c.at(21.9, func() -> void: edge.call(true)); c.at(22.1, func() -> void: _wings(b, 1.0)); c.at(22.3, func() -> void: D.name_card("VALZEIN", "The Ashen Seraph", "灰翼の熾天使 ヴァルゼイン", 3.1))
	c.at(clip0 + 9.3, func() -> void: b.rig.speed = 0.28); c.at(27.45, func() -> void: turn.call(); b.rig.stop(0.5))
	c.at(5.6, func() -> void: # the first word lifts his face out of the dark: hands and hilt sink below the chin, a narrow warm light finds the skull
		key[0] = CineSets.spot(Game.world, I * KEY_FROM, I * Vector3(0.0, 2.3, -0.3), Color(1.0, 0.70, 0.42), 0.0, 9.0, 11.0, true); key[1] = CinePose.on(b.rig, PRAY))
	c.at(clip0 + 0.6, plain); c.at(6.8, func() -> void: Vfx.glow(b.rig, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), 1.25, 1.4)); c.at(16.4, func() -> void: _angel(0.0); Vfx.glow(b.rig, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), 0.55, 0.0)); c.at(24.55, func() -> void: _angel(1.0))
	c.tick = func(T: float, _d: float) -> void:
		p.rig.mods.look_at_point = b.rig.bone_pos(&"Head"); p.rig.mods.look_weight = 0.8
		if is_instance_valid(key[1]): (key[1] as CinePose).k = smoothstep(5.9, 8.3, T) * (1.0 - smoothstep(13.4, clip0 + 0.4, T))
		if is_instance_valid(key[0]): (key[0] as SpotLight3D).light_energy = 5.0 * smoothstep(6.2, 8.2, T) * (1.0 - smoothstep(15.0, 16.2, T))
		if T > clip0 + 0.4 and T < 21.0 and Engine.get_process_frames() % 9 == 0: Vfx.embers(b.global_position + Vector3(randf_range(-1.6, 1.6), randf_range(0.2, 2.4), randf_range(-1, 1)), 2, 0.5, Color(1.0, 0.5, 0.16))
	return c
func _wings(b: Boss, k: float) -> void:
	var o := b.global_position; Sfx.play_at("wing_burst", o, 2.0); D.bump(0.5 * k); Game.cam._trauma = maxf(Game.cam._trauma, 0.25 * k); Vfx.shockwave(o, 7.0, 0.7, Color(1.0, 0.62, 0.30)); Vfx.dust(o, 1.6 * k, Vector3.ZERO); Vfx.embers(o + Vector3.UP * 2.4, int(80 * k), 2.4, Color(1.0, 0.46, 0.13)); Vfx.ripple(o, 9.0, 1.0); Game.rumble(0.4, 0.8 * k, 0.45)
## The wings take fire: flames along every finger bone, only for as long as the scene needs them; the glowing cracks stay.
var _wf: Array[Node3D] = []
func _burn_wings(b: Boss) -> void:
	if not D.busy or D._skip: return
	for q: String in ["wing_l_2", "wing_l_3a", "wing_l_3b", "wing_l_3c", "wing_r_2", "wing_r_3a", "wing_r_3b", "wing_r_3c"]:
		var i := b.rig.bone(StringName(q)); if i < 0: continue
		var kids := b.rig.skeleton.get_bone_children(i); if kids.is_empty(): continue
		var h := Node3D.new(); b.rig.attach(h, StringName(q)); var f := Vfx.ignite(h, Vector3.ZERO, b.rig.skeleton.get_bone_rest(kids[0]).origin, &"boss"); f.set("life_out", 2.6); var l: Variant = f.get("l"); if l is Light3D: (l as Light3D).visible = q.ends_with("3b")
		_wf.append(h)
func _quench(b: Boss) -> void:
	for h in _wf: if is_instance_valid(h): for f in h.get_children(): f.call("stop") # they die down while the fight already runs
	var old := _wf.duplicate(); _wf.clear(); b.get_tree().create_timer(4.0, false).timeout.connect(func() -> void: for h: Variant in old: if is_instance_valid(h): (h as Node).queue_free())
## Where his great scenes play: as near as possible to the spot where he stands, but turned so that the eclipse and the angel are behind him and no lens ends up in a wall. The scenes open on a cut, nobody sees the turn.
static func _stage(at: Vector3, a: Vector3, R: float) -> Transform3D: return facing(_floor(a + (at - a).slide(Vector3.UP).limit_length(maxf(2.0, R - 14.0))), flat(-home().basis.z))
static func _floor(p: Vector3) -> Vector3: var y := Vfx.floor_y(p + Vector3.UP * 1.5, 5.0); return Vector3(p.x, y if y > Vfx.NOFLOOR else p.y, p.z)

# ---------- the burning ----------
func phase2(first: bool) -> Cine:
	var b := _boss(); var p := Game.player; var a := mark("arena", Transform3D()).origin; var R: float = Game.world.get("arena_radius") if Game.world and Game.world.get("arena_radius") != null else 21.0
	var J := _stage(b.global_position, a, R)
	var w := func(v: Vector3) -> Vector3: return J * v
	var B := func(n: StringName, o := Vector3.ZERO) -> Vector3: return b.rig.bone_pos(n) + J.basis * o
	var W := func(o: Vector3) -> Vector3: return p.global_position + J.basis * o
	var L := 16.7 if first else 5.3; var c := Cine.new("phase2", L); var lit := [false]; var ign := 7.72 if first else 1.9; var burst := ign + 4.28 if first else 3.2; var from := 0.0 if first else 2.98 # clip start so that wings_open lands on `burst`
	c.music = "phase2_intro"; c.music_from = 0.0 if first else 12.0 - burst; c.letterbox = true
	var light := func() -> void:
		if lit[0]: return
		lit[0] = true; b.ignite(); _burn_wings(b); var w0 := Game.world
		if w0 and w0.has_method("fire_ring"): w0.fire_ring(true)
		if w0 and w0.has_method("set_mood"): w0.set_mood("arena2", 1.6)
		Vfx.ash_fall(0.8, 0.85)
	var coal := CineSets.omni(b, Vector3(0.45, 0.8, 2.5), Color(1.0, 0.46, 0.16), 0.0, 6.0, false, 0.2)
	c.done = func(sk: bool) -> void:
		light.call(); _quench(b); _free(p); if is_instance_valid(coal): coal.queue_free()
		if sk: b.global_transform = J; b.rig.stop(0.0); b.rig.reset_blend(); _hold(p, facing(_floor(J * Vector3(0, 0, 7.5)), -J.basis.z)); _free(p); Sfx.music("boss2", 0.3)
		else: _music_to("boss2")
		b.begin_phase2(); b._rest = 1.6; Game.cam.snap(); Game.cam.pitch = -0.10; Game.set_flag("boss_burned") # a breath before the first blow: the view has just come back
	c.at(0.0, func() -> void: b.global_transform = J; _hold(p, facing(_floor(J * Vector3(0.0, 0, 7.5)), -J.basis.z)); Sfx.play_at("boss_stagger", J.origin); if first: Game.slowmo(0.35, 0.8))
	c.shot(0.0, {"world": true, "hand": 0.35, "focus": func() -> Vector3: return B.call(&"spine_03"), "blur": 0.05, "k": [[w.call(Vector3(2.3, 0.45, 4.2)), func() -> Vector3: return B.call(&"spine_03", Vector3(0, 0.0, 0)), 42.0, -3.0], [w.call(Vector3(1.9, 0.50, 3.9)), func() -> Vector3: return B.call(&"spine_03", Vector3(0, -0.1, 0)), 38.0, 1.0]]})
	if first:
		c.shot(3.25, {"world": true, "hand": 0.16, "focus": func() -> Vector3: return B.call(&"Head"), "blur": 0.10, "k": [[w.call(Vector3(0.42, 0.44, 4.7)), func() -> Vector3: return B.call(&"Head", Vector3(0.18, 0.02, -0.2)), 36.0, 2.0], [w.call(Vector3(0.26, 0.46, 3.7)), func() -> Vector3: return B.call(&"Head", Vector3(0.14, 0.0, -0.2)), 36.0, 0.0]]})
		c.shot(7.72, {"world": true, "exposure": 0.55, "hand": 0.22, "focus": func() -> Vector3: return B.call(&"spine_03"), "blur": 0.04, "k": [[w.call(Vector3(-3.3, 0.35, -4.4)), w.call(Vector3(0.1, 1.7, 1.5)), 40.0, -2.0], [w.call(Vector3(-2.4, 0.38, -4.9)), w.call(Vector3(0.1, 1.9, 1.5)), 42.0]]})
	if first: c.at(3.9, func() -> void: Vfx.glow(b.rig, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), 2.4, 3.6))
	c.at(ign, func() -> void: b.rig.play(&"cin_ignite", 0.25 if first else 0.18, 1.0, from))
	c.shot(burst - (1.05 if first else 0.75), {"world": true, "hand": 0.30, "ease": 0.5, "k": [[w.call(Vector3(1.9, 0.42, 6.6)), w.call(Vector3(-0.1, 2.4, 0.0)), 48.0, 1.0], [w.call(Vector3(1.5, 0.70, 11.6)), w.call(Vector3(-0.1, 2.9, 0.0)), 52.0]]})
	c.at(burst, func() -> void: light.call(); var o := b.global_position; Vfx.nova(o, 6.5); Vfx.shockwave(o, 12.0, 0.9, Color(1.0, 0.42, 0.10)); Vfx.flash(o + Vector3.UP * 2.5, Color(1.0, 0.5, 0.18), 9.0, 24.0, 0.9); D.bump(0.9); Vfx.embers(o + Vector3.UP * 2.5, 120, 3.0, Color(1.0, 0.42, 0.10)); Sfx.play_at("wing_burst", o, 3.0); Vfx.screen(&"radial", 0.6, 0.6); Game.rumble(1.0, 1.0, 0.7))
	var last := 14.2 if first else burst + 0.75
	c.shot(last, {"world": true, "hand": 0.30, "ease": 0.95, "k": [[func() -> Vector3: return W.call(Vector3(1.55, 0.80, 0.9)), func() -> Vector3: return B.call(&"spine_03"), 44.0], [func() -> Vector3: return W.call(Vector3(1.15, 1.45, 2.4)), func() -> Vector3: return B.call(&"spine_03", Vector3(0, -0.4, 0)), 50.0], [func() -> Vector3: return (D.gameplay_view()[0] as Transform3D).origin, func() -> Vector3: var x: Transform3D = D.gameplay_view()[0]; return x.origin - x.basis.z * 7.5, 58.0]]})
	if first: c.say(3.4, "b04", b); c.at(13.5, func() -> void: _music_to("boss2"))
	else: c.at(burst + 1.5, func() -> void: _music_to("boss2"))
	c.say(13.9 if first else 2.9, "b05", b)
	c.tick = func(T: float, _d: float) -> void:
		p.rig.mods.look_at_point = b.rig.bone_pos(&"Head"); p.rig.mods.look_weight = 0.8
		if is_instance_valid(coal): coal.light_energy = 2.2 * smoothstep(3.4, 7.0, T) * (1.0 - smoothstep(burst - 0.6, burst, T)) * (0.8 + 0.2 * sin(T * 9.0) * sin(T * 5.3)) if first else 0.0
	return c

# ---------- the last breath ----------
const KEYS := [[0.0, 0.30], [2.2, 2.62], [3.4, 3.42], [6.0, 4.5], [11.4, 6.1], [12.2, 6.62], [15.0, 8.15], [20.0, 8.9]] ## [scene time, clip time]: the authored 9 s stretched over his two lines
static func _warp(t: float) -> float:
	for i in KEYS.size() - 1: if t < KEYS[i + 1][0]: return lerpf(KEYS[i][1], KEYS[i + 1][1], (t - KEYS[i][0]) / (KEYS[i + 1][0] - KEYS[i][0]))
	return KEYS[-1][1]
func death() -> Cine:
	var b := _boss(); var p := Game.player; var J := _stage(b.global_position, mark("arena", Transform3D()).origin, float(Game.world.get("arena_radius")) if Game.world and Game.world.get("arena_radius") != null else 21.0)
	var w := func(v: Vector3) -> Vector3: return J * v
	var B := func(n: StringName, o := Vector3.ZERO) -> Vector3: return b.rig.bone_pos(n) + J.basis * o
	var K := func(v: Vector3) -> Vector3: return p.global_transform * v
	var c := Cine.new("victory", 25.0); c.music = "victory"; c.music_at = 0.0; c.state_after = Game.State.PLAYING; var gone := [false]; var out := [false]
	var soul := CineSets.omni(b, Vector3(0.9, 1.0, 3.0), Color(1.0, 0.74, 0.44), 0.0, 7.0, false, 0.2)
	var shaft: Array[Node3D] = [null] # his light goes home
	var vanish := func(t: float) -> void:
		if gone[0]: return
		gone[0] = true; Vfx.undissolve(b.rig)
		for q: Node in [b.sword] + b.sword.find_children("*", "MeshInstance3D", true, false): if q is MeshInstance3D and (q as MeshInstance3D).mesh: for i in (q as MeshInstance3D).mesh.get_surface_count(): (q as MeshInstance3D).set_surface_override_material(i, null) # the ash shader only reads standard materials
		if t > 0.0: Vfx.dissolve(b.rig, t, Color(1.0, 0.62, 0.30))
		else: b.visible = false
		if is_instance_valid(b.flames): b.flames.queue_free()
	c.done = func(sk: bool) -> void:
		_free(p); _angel(1.0); vanish.call(0.0); if is_instance_valid(soul): soul.queue_free()
		if is_instance_valid(shaft[0]): shaft[0].queue_free()
		b.visible = false; b.rig.speed = 1.0; Game.cam.snap()
		if Game.world.has_method("set_mood"): Game.world.set_mood("arena1", 3.0)
		if sk: Sfx.music("", 1.5); Events.banner.emit(&"victory")
	c.at(0.0, func() -> void:
		b.global_transform = J; var side := J * Vector3(-2.1, 0, 4.4); _hold(p, facing(_floor(side), flat(J.origin - side)))
		if Game.world.has_method("fire_ring"): Game.world.fire_ring(false)
		if Game.world.has_method("set_mood"): Game.world.set_mood("arena1", 5.5)) # the burning sky goes out with him: by the time he lifts his face the night is back
	c.shot(0.0, {"world": true, "hand": 0.22, "focus": func() -> Vector3: return B.call(&"spine_03"), "blur": 0.05, "k": [[w.call(Vector3(3.4, 0.55, 4.4)), func() -> Vector3: return B.call(&"spine_03", Vector3(0, 0.1, 0)), 40.0, 2.0], [w.call(Vector3(2.6, 0.80, 4.6)), func() -> Vector3: return B.call(&"spine_03", Vector3(0, 0.2, 0)), 38.0]]})
	c.shot(3.4, {"world": true, "hand": 0.12, "focus": func() -> Vector3: return B.call(&"Head"), "blur": 0.10, "k": [[w.call(Vector3(1.75, 0.75, 3.9)), func() -> Vector3: return B.call(&"Head", Vector3(-0.20, -0.16, 0)), 35.0, 1.5], [w.call(Vector3(1.25, 0.85, 3.7)), func() -> Vector3: return B.call(&"Head", Vector3(-0.16, -0.10, 0)), 33.0]]})
	c.shot(9.6, {"world": true, "hand": 0.16, "k": [[w.call(Vector3(-0.7, 0.40, 7.2)), w.call(Vector3(-0.35, 2.0, 0)), 44.0, -1.0], [w.call(Vector3(-0.4, 0.55, 8.4)), w.call(Vector3(-0.45, 2.7, 0)), 47.0]]})
	c.shot(14.6, {"world": true, "exposure": 0.72, "hand": 0.14, "focus": func() -> Vector3: return p.rig.bone_pos(&"Head"), "blur": 0.07, "k": [[K.bind(Vector3(-1.42, 1.70, 1.72)), K.bind(Vector3(0.02, 1.52, 0.05)), 35.0], [K.bind(Vector3(-1.08, 1.78, 1.36)), K.bind(Vector3(0.02, 1.57, 0.05)), 33.0]]}) # eye level, on the side the shot before saw him from: he looks to the right, at the seraph and past him at the sky
	c.at(9.6, func() -> void: _angel(0.0)); c.at(14.75, func() -> void: p.script_clip(&"awe", 0.5)) # he looks for the sky
	c.shot(19.6, {"world": true, "hand": 0.16, "ease": 0.9, "k": [[w.call(Vector3(-0.8, 1.1, 8.6)), w.call(Vector3(0.0, 1.5, 0.0)), 44.0], [w.call(Vector3(-0.6, 3.4, 11.5)), w.call(Vector3(0.0, 1.9, 0.0)), 46.0]]})
	c.say(3.5, "b30", b); c.say(12.5, "b31", b)
	c.at(11.8, func() -> void:
		var o := b.rig.bone_pos(&"spine_03"); shaft[0] = CineSets.quad(Game.world, "shaft", Vector2(5.2, 26.0), {"power": 0.0, "disc": WorldMood.ECLIPSE}); ((shaft[0] as MeshInstance3D).mesh as QuadMesh).center_offset = Vector3(0, 13.0, 0); shaft[0].top_level = true; shaft[0].global_position = J.origin; Vfx.embers(o, 90, 1.2, Color(1.0, 0.76, 0.42)); Vfx.flash(o, Color(1.0, 0.78, 0.48), 5.0, 18.0, 3.0); Vfx.glow(b.rig, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), 0.0, 2.5); Sfx.play("oath_ignite", -4.0, 0.8); if is_instance_valid(b.flames): b.flames.stop())
	c.at(19.2, func() -> void: vanish.call(4.2); Vfx.ash_fall(0.7, 0.1)); c.at(22.4, func() -> void: Events.banner.emit(&"victory"))
	c.tick = func(T: float, d: float) -> void: # his clip follows the scene, not its own clock; the boss' own fade-out timer is undone when it fires early
		if b.rig.clip == &"death" and d > 0.0: b.rig.speed = clampf((_warp(T + d) - b.rig.time) / d, 0.0, 2.5)
		if is_instance_valid(shaft[0]): ((shaft[0] as MeshInstance3D).material_override as ShaderMaterial).set_shader_parameter("power", 0.85 * smoothstep(11.8, 13.6, T) * (1.0 - smoothstep(17.5, 23.0, T)))
		if T > 21.4: _angel(smoothstep(21.4, 24.2, T)) # she comes back out of the smoke
		if is_instance_valid(soul): soul.light_energy = 2.6 * smoothstep(11.6, 14.0, T) * (1.0 - smoothstep(18.5, 21.0, T))
		if not gone[0] and T > 5.0 and T < 19.0 and not out[0] and _dissolving(b.rig): out[0] = true; Vfx.undissolve(b.rig)
	return c
static func _dissolving(r: ActorRig) -> bool: return Vfx._dis.has(r.get_instance_id())
