class_name Boss extends Combatant
## VALZEIN, THE ASHEN SERAPH. Two phases, two life bars.
## The AI strings authored moves (boss_moves.gd) into combos, branches on where you stand, reads greed (drinking, hugging, hiding behind him) and always pays back a
## survived combo with a real opening. When a blow lands is read from the clip's event sheet; WHERE it lands is steered: root motion is stretched towards you
## while he still winds up and frozen well before contact, so a good roll always beats it.
##
## For the director:  dormant(xf)  kneels in the arena, +Z of xf = towards the altar, his back to the entrance      await rise()  kneel -> on his feet, facing the entrance, sword pointed at you
##   start_fight()   AI on, boss bar          signal phase_break  first bar empty; with directed = true play cine(&"cin_ignite"), then call begin_phase2()
##   ignite()  burning look (also fired by the clip itself at its burst)      begin_phase2()  AI on, second bar      cine(clip, blend)  awaitable, any clip
enum A { DORMANT, CINE, THINK, MOVE, TURN, ATTACK, RECOVER, STAGGER, VICTIM, AIR, DEAD }
signal phase_break
signal moved(clip: StringName)              ## a move begins (tests, director)
signal strings(s: Array)                    ## he has chosen what to do next (tests)
static var HP1 := 1000.0; static var HP2 := 800.0; const GLOW := "res://char/boss_glow.png"; const EMBER := Color(1.0, 0.5, 0.2)
const EmberBlade := preload("res://weapons/ember_blade.gd")
var ai := A.DORMANT; var phase := 1; var t := 0.0; var target: Player; var directed := false; var arena_center := Vector3.ZERO; var arena_radius := 21.0; var home := Transform3D(); var auto_dissolve := true
var sword: Node3D; var trace: WeaponTrace; var trail: Node; var magic: BossMagic; var flames: Node; var rng := RandomNumberGenerator.new(); var hold_ai := false
var seq: Array = []; var cur := ""; var moves_made := 0; var burning := false
var _rest := 0.8; var _extra := 0.0; var _last: Array = []; var _cds := {}; var _queued: Array = []; var _hug := 0.0; var _read := 0.0; var _strafe := 1.0; var _vel := Vector2.ZERO; var _yv := 0.0; var _shuf := 0.0
var _open := false; var _pending := false; var _novas := 0; var _ground := 0.0; var _mercy := {}; var _hook: Player; var _spared := false; var _epoch := 0; var _blade: ShaderMaterial; var _power := 0.35; var _said := {}; var _talk := 8.0; var _groan := 0.0; var _loop: Node

func _ready() -> void:
	team = 1; display_name = "Valzein, the Ashen Seraph"; set_meta("display_name_jp", "灰翼の熾天使 ヴァルゼイン"); max_hp = HP1; hp = HP1; max_poise = 330.0; poise = max_poise; poise_reset = 9.0; body_radius = 0.95; hurt_radius = 2.6; collision_layer = 4; collision_mask = 1; floor_snap_length = 0.6; grav = 40.0; rng.randomize()
	var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.85; c.height = 3.7; cs.shape = c; cs.position.y = 1.87; add_child(cs)
	rig = ActorRig.new(); add_child(rig); rig.setup("boss", ["boss1", "boss2"]); rig.event.connect(_on_event); rig.pose_ready.connect(_on_pose)
	for q: Node in rig.springs.get_children(): if q is SpringBoneCollisionCapsule3D: q.radius += 0.075; q.height += 0.15 # the cape lies on his plates, not on the skin under them
	sword = Arsenal.make("requiem"); rig.attach(sword, &"weapon_r"); var j := Arsenal.json("requiem"); trace = WeaponTrace.new(self, sword, j.get("hit", {"a": [0, 0.5, 0], "b": [0, 2.4, 0], "r": 0.15})); trace.on_result = _on_trace; rig.mods.offhand = true; rig.mods.offhand_y = float(j.get("offhand_y", -0.27)); _blade = EmberBlade.apply(sword, 0.35)
	magic = BossMagic.new(); magic.boss = self; magic.top_level = true; add_child(magic); _more_lines(); _trail_style(&"boss"); _locos(); _turn_curves(); Vfx.glow(rig, GLOW, Color(1.0, 0.36, 0.08), 0.55, 0.0); _edge_light(); Game.boss = self; add_to_group("boss"); Events.world_reset.connect(reset)
func hurt_center() -> Vector3: return global_position + Vector3.UP * (1.9 + rig.position.y + (3.2 if ai == A.AIR else 0.0))
func _locos() -> void:
	var p2 := phase == 2; var d := {"idle": "b_idle" if p2 else "idle", "jog_f": "b_run" if p2 else "run", "sprint": "b_run" if p2 else "run"}
	for k: String in ["f", "b", "l", "r"]: d["walk_" + k] = "walk_" + k
	for k: String in ["b", "l", "r"]: d["jog_" + k] = "walk_" + k
	rig.set_loco(d, 0.35)
func _trail_style(s: StringName) -> void:
	if is_instance_valid(trail): trail.queue_free()
	var q := _edge(); trail = Vfx.trail(sword, q[0], q[1], s)
func _edge() -> Array: var j: Dictionary = Arsenal.json("requiem").get("trail", {"base_y": 0.62, "tip_y": 2.46}); return [Vector3(0, j.base_y, 0), Vector3(0, j.tip_y, 0)]
## The seraph draws up to twelve fissures at once; the shared pool holds four.
func _more_lines() -> void:
	var r: Variant = Vfx.get("_proj").get("line") if Vfx.get("_proj") is Dictionary else null
	if r == null or r.n.size() >= 14: return
	while r.n.size() < 14: var q: MeshInstance3D = Vfx.node3(r.n[0].mesh, r.n[0].material_override if r.n[0].material_override else r.n[0].get_surface_override_material(0)); q.visible = false; r.n.append(q); r.end.append(-1.0)

# ================================================================ stage directions
func dormant(xf: Transform3D) -> void:
	home = xf; global_transform = xf.orthonormalized(); velocity = Vector3.ZERO; _ground = global_position.y; ai = A.DORMANT; invulnerable = true; _show(); rig.inert.reset()
	if not rig.play(&"cin_kneel", 0.0): rig.stop(0.0)
## Kneel -> feet (10 s). Awaitable. Leaves him in his idle, facing the entrance.
func rise() -> void: await cine(&"cin_rise", 0.15)
## Any clip outside the AI, root motion included. Clips with `root_yaw` end facing away from the actor: the half turn is handed over to the node, the body stays where it is.
func cine(c: StringName, blend := 0.2) -> void:
	var e := _epoch; ai = A.CINE; invulnerable = true; rig.root_scale = 1.0; rig.play(c, blend)
	while is_inside_tree() and e == _epoch and rig.clip == c and not rig.done(): await get_tree().process_frame
	if e != _epoch or rig.clip != c: return
	if rig.m.has("root_yaw"): rotate_y(PI); rig.inert.pre_yaw -= PI
	rig.stop(0.4)
func start_fight() -> void:
	invulnerable = false; ai = A.RECOVER; t = 0.0; _rest = 1.0; velocity = Vector3.ZERO; _ground = global_position.y
	if rig.clip != &"": rig.stop(0.5)
	if not Sfx.music_name in ["boss_intro", "boss1"]: Sfx.music("boss1", 0.6)
	Events.boss_started.emit(self); Events.boss_hp_changed.emit(hp, max_hp, 0.0)
func reset() -> void: ## world_reset: from any state back to the altar
	if Game.flag("boss_dead"): return
	_epoch += 1; dead = false; _doom = null; _crackle = 0; phase = 1; max_hp = HP1; hp = HP1; max_poise = 330.0; poise = max_poise; seq = []; _queued = []; _cds.clear(); _last.clear(); _seen.clear(); _said.clear(); _mercy.clear(); _novas = 0; _hug = 0.0; _pending = false; _open = false; iframes = false; hyper = 0.0; collision_layer = 4; _vel = Vector2.ZERO; _yv = 0.0; _clean(); magic.clear(); _unlight(); rig.position.y = 0.0; _drift = Vector3.ZERO; Vfx.undissolve(rig); _locos(); rig.reset_blend(); dormant(home); Combat.register(self)
func _unlight() -> void:
	burning = false; _power = 0.35; if is_instance_valid(flames): flames.queue_free()
	if is_instance_valid(_loop): _loop.queue_free()
	_trail_style(&"boss"); _edge_light(); Vfx.glow(rig, GLOW, Color(1.0, 0.36, 0.08), 0.55, 0.1)
## Everything a half-finished move may have left behind.
func _clean() -> void: _back = 0.0; _echo = -1.0; trace.end(); _trail(false); rig.root_scale = 1.0; _van = -1.0; cur = ""; _show(); _solid(true)
func _show() -> void: rig.visible = true
func airborne() -> bool: return collision_layer == 0 and not dead ## off the ground or between two places: breaks, falls and deaths wait until he is back
## He is so tall that a downward cut would pass between his thighs: the cloth that hangs there, before and behind him, counts as his body.
var _lap_f := -1
func hurt_segments() -> Array[PackedVector3Array]:
	var o := super(); var f := Engine.get_process_frames()
	if f != _lap_f and not o.is_empty():
		_lap_f = f; var p := rig.bone_pos(&"pelvis"); var k := (rig.bone_pos(&"calf_l") + rig.bone_pos(&"calf_r")) * 0.5; var n := global_basis.orthonormalized().z * -0.34
		o.append(PackedVector3Array([p, k, Vector3(0.24, 0, 0)])); o.append(PackedVector3Array([p + n + Vector3.UP * 0.3, k + n, Vector3(0.24, 0, 0)])) # and the cape behind him
	return o
func crown() -> Vector3: ## the highest thing of him that you must see: his head or the raised blade
	var a := rig.bone_pos(&"Head") + Vector3.UP * 0.5; var q := trace.tip() + Vector3.UP * 0.2; return a if a.y > q.y or not airborne() else q
func _solid(on: bool) -> void: collision_layer = 4 if on else 0

# ================================================================ frame
func _process(delta: float) -> void:
	var d := minf(delta, 0.05)
	if d <= 0.0 or rig == null: return
	target = Game.player if is_instance_valid(Game.player) else null
	if target == null: rig.tick(d); return
	if target != _hook: _hook = target; target.hit_received.connect(_on_player_hit)
	var ad := d * (0.03 if rig._stop > 0.0 else 1.0); t += ad; hyper = 1.0 if airborne() else (0.35 if rig.win("hyper") and ai == A.ATTACK else 0.0); iframes = rig.win("iframes") and ai == A.ATTACK
	if ai in [A.THINK, A.MOVE, A.TURN, A.RECOVER, A.ATTACK]: tick_poise(ad)
	for k: Variant in _cds.keys(): _cds[k] -= ad
	for k: Variant in _mercy.keys(): _mercy[k] -= d
	_talk -= d; _groan -= d; var extra := Vector3.ZERO; var L := dist(); _hug = _hug + ad if L < 2.7 and ai in [A.THINK, A.MOVE, A.ATTACK, A.RECOVER, A.TURN] else maxf(0.0, _hug - ad * 2.0)
	match ai:
		A.THINK: extra = _think(ad, L)
		A.MOVE: extra = _move(ad, L)
		A.TURN: _turning(ad)
		A.ATTACK:
			_attack(ad, L)
			if cur == "b_nova" and ai == A.ATTACK: extra = _nova_drift(L, ad)
		A.RECOVER: extra = _recover(ad, L)
		A.STAGGER: _staggered()
		A.VICTIM: _victim()
		A.AIR: extra = _air(ad, L)
	if _pending and not airborne() and ai in [A.THINK, A.MOVE, A.TURN, A.RECOVER, A.ATTACK]: _break_phase()
	if _doom and not airborne() and not dead: var h := _doom; _doom = null; hp = 0.0; dead = true; on_death(h); died.emit()
	if not ai in [A.THINK, A.MOVE, A.RECOVER]: _vel = _vel.lerp(Vector2.ZERO, 1.0 - exp(-6.0 * ad)); _shuf = 0.0
	if ai != A.AIR: rig.position.y = move_toward(rig.position.y, _lift, ad * (12.0 if rig.position.y > _lift + 0.2 or cur.begins_with("b_dash") else 4.0))
	rig.loco_vel = _vel + Vector2(0.0, 0.8 * _walk() * _shuf * clampf(1.0 - _vel.length() / 0.9, 0.0, 1.0)); _pose_flags()
	var root := rig.tick(d); var mv := global_basis.orthonormalized() * root
	if ai != A.DORMANT: move_actor(mv, extra, ad); _fence(); _shoulder(ad)
	_cloth(d); _spare_blade(); _glow_blade(d); _veil(d)
	if Sfx.music_name == "phase2_intro" and Sfx.music_pos() >= Sfx.cue("phase2_intro", "handover") and Sfx.cue("phase2_intro", "handover") > 0.0: Sfx.handover("boss2")
func _pose_flags() -> void:
	var c := String(rig.clip); var tw: Array = rig.m.get("two_hand", []); var windup: bool = ai == A.ATTACK and not rig.m.get("hit", []).is_empty() and rig.time < float(rig.m.hit[0][0]) - 0.1
	rig.mods.look_weight = 0.85 if ai in [A.THINK, A.MOVE, A.RECOVER, A.TURN] and not target.dead else (0.45 if windup else 0.0); rig.mods.look_at_point = target.lock_point(); rig.mods.foot_ik = false
	rig.mods.plant = not airborne() and ai in [A.THINK, A.MOVE, A.TURN, A.RECOVER, A.ATTACK, A.STAGGER] and _van < 0.0; rig.mods.plant_max = 0.2 # stretched or shortened root motion must not drag his feet over the floor
	var hold := smoothstep(0.75, 1.15, rig.time) * (1.0 - smoothstep(1.62, 1.76, rig.time)) if c == "a_slam" else 0.0; var creep := smoothstep(0.95, 1.6, rig.time)
	rig.mods.pull = Vector3(0.03, 0.05 + 0.05 * creep, -0.13 - 0.17 * creep) * hold + Vector3(0, 0.012, 0) * sin(rig.time * 9.0) * hold; rig.mods.lean.y = -0.075 * hold * (0.5 + 0.5 * creep)
	rig.mods.offhand = c.begins_with("a_") or c == "" and phase == 1 or tw.any(func(w: Array) -> bool: return rig.time >= float(w[0]) and rig.time <= float(w[1]))
func _fence() -> void: ## never leave the nave
	if arena_radius <= 0.0: return
	var o := (global_position - arena_center).slide(Vector3.UP); var lim := arena_radius - 4.6 # his wings reach 4.1 m and the first stone stands half a metre inside the radius (tests/qa_boss --do=span)
	if target: lim = clampf((target.global_position - arena_center).slide(Vector3.UP).length() - 2.9, lim, arena_radius - 1.4) # but nobody hides from him in a niche
	if o.length() > lim: var k := arena_center + o.normalized() * maxf(lim, o.length() - 0.12); global_position.x = k.x; global_position.z = k.z
## Two bodies do not share one place: whoever stands between his feet is shouldered out of them, softly, within a few steps.
func _shoulder(d: float) -> void:
	if airborne() or ai in [A.CINE, A.VICTIM, A.STAGGER, A.DEAD] or target == null or target.dead or target.st == Player.S.CRIT: return
	var v := target.global_position - global_position; var h := v.slide(Vector3.UP); var L := h.length(); var u := h / L if L > 0.05 else global_basis.z; var bold := target.st in [Player.S.ATTACK, Player.S.CHARGE, Player.S.ROLL]; var need := (1.3 if bold else 1.5) + (0.15 if bold else 0.3) * maxf(0.0, u.dot(global_basis.z)) # who strikes may step in
	if L < need and absf(v.y) < 2.0: target.move_and_collide(u * minf((need - L) * 13.0, 7.0) * d)
var _pp := Vector3.ZERO; var _gust := Vector3.ZERO
func _cloth(d: float) -> void:
	var v := (global_position - _pp) / maxf(d, 0.001); _pp = global_position; _gust *= exp(-3.5 * d); var q := Time.get_ticks_msec() * 0.001
	if v.length() < 40.0: rig.cloth_force(Vector3(sin(q * 1.1) * 0.6 + 0.4, 0, sin(q * 0.7) * 0.5) - v * 0.14 + _gust)
## With your back to the wall the lens has nowhere to go: whatever of him comes between it and you turns to haze instead of filling the picture.
const RIBS := [["1", "2"], ["2", "3a_tip"], ["2", "3b_tip"], ["2", "3c_tip"], ["3a_tip", "3b_tip"], ["3b_tip", "3c_tip"]]
var _haze := [0.0, 0.0, 0.0]; var _rim_h := 0.0
func _veil(d: float) -> void:
	var cam := Game.cam as SoulsCamera; var w := 0.0; var h := 0.0; var k := 0.0
	if cam and not cam.cine and ai != A.CINE and not dead and rig.visible:
		var eye := cam.cam.global_position; var hero := target.global_position + Vector3.UP * 1.3; var a := 99.0; var b := 99.0; var c := 99.0
		if eye.distance_to(hurt_center()) < 9.0:
			for s: String in ["l", "r"]:
				for r: Array in RIBS: var p := rig.bone_pos(StringName("wing_%s_%s" % [s, r[0]])); var q := rig.bone_pos(StringName("wing_%s_%s" % [s, r[1]])); a = minf(a, eye.distance_to(Geometry3D.get_closest_point_to_segment(eye, p, q))); var z := Geometry3D.get_closest_points_between_segments(eye, hero, p, q); b = minf(b, z[0].distance_to(z[1]))
			for g: PackedVector3Array in hurt_segments(): c = minf(c, eye.distance_to(Geometry3D.get_closest_point_to_segment(eye, g[0], g[1])) - g[2].x)
		w = maxf(clampf((1.5 - a) / 0.9, 0.0, 0.85), clampf((0.55 - b) / 0.35, 0.0, 0.7)); h = clampf((1.1 - c) / 0.7, 0.0, 0.85); k = h
		if eye.distance_to(hero) > 1.2: # and whatever of him stands between the lens and the knight
			var far := eye.distance_to(hero) - 0.25; var side := cam.cam.global_basis.x; var n := [0, 0, 0]; var back := rig.bone_pos(&"spine_03") - global_basis.z * 0.35; var hem := global_position - global_basis.z * 0.75 + Vector3.UP * 0.5
			for o: Vector3 in [Vector3.UP * 1.65, Vector3.UP * 1.25 + side * 0.22, Vector3.UP * 1.25 - side * 0.22, Vector3.UP * 0.85, Vector3.UP * 0.4]:
				var p := target.global_position + o; var hit := [false, false, false]
				for g: PackedVector3Array in hurt_segments(): var z := Geometry3D.get_closest_points_between_segments(eye, p, g[0], g[1]); if z[0].distance_to(z[1]) < g[2].x + 0.06 and eye.distance_to(z[0]) < far: hit[0] = true; break
				var y := Geometry3D.get_closest_points_between_segments(eye, p, back, hem); hit[2] = y[0].distance_to(y[1]) < 0.55 and eye.distance_to(y[0]) < far
				for s: String in ["l", "r"]:
					for r: Array in RIBS: var z := Geometry3D.get_closest_points_between_segments(eye, p, rig.bone_pos(StringName("wing_%s_%s" % [s, r[0]])), rig.bone_pos(StringName("wing_%s_%s" % [s, r[1]]))); if z[0].distance_to(z[1]) < 0.4 and eye.distance_to(z[0]) < far: hit[1] = true
				for i in 3: n[i] += int(hit[i])
			h = maxf(h, 0.6 * smoothstep(1.0, 4.0, n[0])); w = maxf(w, 0.7 * smoothstep(0.5, 3.0, n[1])); k = maxf(maxf(k, h), 0.7 * smoothstep(0.5, 3.0, n[2]))
	if absf(_haze[0] - _rim_h) > 0.08 or _haze[0] < 0.01 and _rim_h > 0.0: _rim_h = _haze[0] if _haze[0] >= 0.01 else 0.0; _edge_light() # no outline on a body that is half gone
	for i in 3:
		var t0: float = _haze[i]; _haze[i] = lerpf(t0, [h, w, k][i], 1.0 - exp(-12.0 * d))
		if absf(_haze[i] - t0) < 0.0005: continue
		for m in rig.meshes: if (1 if String(m.name).contains("wings") else (2 if String(m.name).contains("cloth") else 0)) == i: m.transparency = _haze[i] if _haze[i] > 0.01 else 0.0
func _glow_blade(d: float) -> void: ## the fissures of Requiem answer his intent
	if _blade == null: return
	var w := 1.7 if burning else 0.35
	if trace.active: w += 0.9
	elif ai == A.ATTACK or ai == A.AIR: w += 0.35
	_power = lerpf(_power, w, 1.0 - exp(-7.0 * d)); _blade.set_shader_parameter(&"power", _power)
func dist() -> float: return (target.global_position - global_position).slide(Vector3.UP).length() if target else 99.0
func angle_to_player() -> float: var v := target.global_position - global_position; return wrapf(atan2(v.x, v.z) - rotation.y, -PI, PI)
func to_player() -> Vector3: return (target.global_position - global_position).slide(Vector3.UP).normalized()
func _walk() -> float: return float(rig.loco._s[0]) if rig.loco.has("_s") else 2.0
func _run() -> float: return float(rig.loco._s[1]) if rig.loco.has("_s") else 6.0
## Heavy bodies start and stop turning: angular velocity has inertia.
func _face(dir: Vector3, rate: float, d: float) -> void:
	var vm := deg_to_rad(rate); var diff := wrapf(atan2(dir.x, dir.z) - rotation.y, -PI, PI) if dir.length_squared() > 0.001 else 0.0
	_yv = move_toward(_yv, clampf(diff * 9.0, -vm, vm), deg_to_rad(1000.0) * d); rotation.y += _yv * d
func _steer(dir: Vector3, speed: float, turn: float, d: float, look := Vector3.ZERO) -> Vector3:
	_face(look if look != Vector3.ZERO else target.global_position - global_position, turn, d); var B := global_basis.orthonormalized(); var lv := B.inverse() * (dir.normalized() * speed) if dir.length() > 0.01 else Vector3.ZERO
	_vel = _vel.lerp(Vector2(lv.x, lv.z), 1.0 - exp(-4.5 * d)); _shuf = lerpf(_shuf, clampf((absf(_yv) - 0.12) / 0.7, 0.0, 1.0), 1.0 - exp(-7.0 * d)); return B * Vector3(_vel.x, 0, _vel.y)

# ================================================================ mind
func _temper() -> float: return clampf((0.0 if phase == 1 else 0.55) + (1.0 - hp / max_hp) * 0.45, 0.0, 1.0) ## 0 solemn .. 1 unhinged
## Between combos: strolls, circles, stares. This is your turn, but not for long.
func _think(d: float, L: float) -> Vector3:
	if target.dead: return _mourn(d)
	_rest -= d; _read -= d; var busy := rig.clip != &""
	if busy and rig.done(): rig.stop(0.3); busy = false
	var greedy: bool = target.drinking >= 0.0 and target.drinking < 0.5
	if greedy and _read <= 0.0: _read = 3.5; if rng.randf() < lerpf(0.7, 0.95, _temper()): _rest = minf(_rest, 0.12)
	if _rest <= 0.0 and not hold_ai:
		if _pick(L, greedy): return Vector3.ZERO
		if not busy: ai = A.MOVE; t = 0.0
	if busy: _face(global_basis.z, 0.0, d); return Vector3.ZERO
	var a := angle_to_player()
	if absf(a) > 0.7 and L < 12.0 and _vel.length() < 1.6: _turn(a); return Vector3.ZERO
	if hold_ai: return _steer(Vector3.ZERO, 0.0, 90.0, d)
	var n := to_player(); return _steer(n.cross(Vector3.UP) * _strafe * 0.8 + n * clampf((L - 4.8) * 0.45, -0.7, 1.0), _walk() * 0.9, 120.0, d)
func _move(d: float, L: float) -> Vector3:
	if target.dead: ai = A.THINK; return Vector3.ZERO
	if t > 0.1 and _pick(L, false): return Vector3.ZERO
	if t > 2.6: _cds.clear()
	return _steer(to_player(), _run() if L > 8.0 or t > 1.3 else _walk(), 150.0, d)
func _recover(d: float, _L: float) -> Vector3:
	if rig.clip != &"" and rig.done(): rig.stop(0.3)
	_read -= d; var spoiled := false
	if target.drinking >= 0.0 and target.drinking < 0.5 and _read <= 0.0: _read = 3.5; spoiled = rng.randf() < lerpf(0.7, 0.95, _temper())
	if spoiled: _rest = minf(_rest, t) # drink while the blade is still in the ground and it is yours; drink while he merely stands there and he comes
	if t >= _rest and (rig.clip == &"" or rig.past("cancel")): ai = A.THINK; t = 0.0; _strafe = -_strafe if rng.randf() < 0.5 else _strafe; _rest = 0.0 if spoiled or rng.randf() < lerpf(0.5, 0.85, _temper()) else rng.randf_range(0.3, lerpf(1.1, 0.6, _temper()))
	if rig.clip != &"": _face(global_basis.z, 0.0, d); return Vector3.ZERO
	return _steer(Vector3.ZERO, 0.0, 80.0, d)
## You lie dead: a word, a long look, then he turns back to the altar.
func _mourn(d: float) -> Vector3:
	if rig.clip != &"":
		if rig.done(): rig.stop(0.3)
		return Vector3.ZERO
	if not _said.has("b20") and t > 1.0: _said["b20"] = true; Voice.say("b20", self)
	if t < 4.0: return _steer(Vector3.ZERO, 0.0, 50.0, d)
	var h := (home.origin - global_position).slide(Vector3.UP); return _steer(h if h.length() > 1.0 else Vector3.ZERO, _walk() * 0.8, 55.0, d, h if h.length() > 1.0 else home.basis.z)
func _pick(L: float, greedy: bool) -> bool:
	if target.dead or hold_ai or target.st == Player.S.DOWN and L > 3.0: return false
	var due := magic.eta(target)
	if due > 0.15 and due < 1.1: return false # something of his is already on its way to you
	var hpr := hp / max_hp; var a := absf(angle_to_player())
	if phase == 2 and (_novas == 0 and hpr < 0.6 or _novas == 1 and hpr < 0.25): _novas += 1; return _go(["b_nova"], 0.5)
	if greedy and L > 4.2: _say(["b16", "b13"]); return _go(([["a_thrust"], ["a_leap"]][0 if L < 8.5 else 1] if L < 14.0 else []) if phase == 1 else ["b_dash_1", "b_dash_3"], 0.2)
	if a > 1.15 and L < 2.7 and _hug > 1.3 and float(_cds.get("hug", 0.0)) <= 0.0: _hug = 0.0; _cds["hug"] = 3.4; return _go(_shed(), 0.2) # behind his legs the blade passes over you: stomp, wings, leap away. Before the turn, or he would only ever turn
	if a > 1.9 and L > 1.9 and L < 5.0 and rng.randf() < 0.45: return _go(["a_spin"] if phase == 1 or rng.randf() < 0.4 else ["b_spin2"], 0.2)
	if a > 1.15: _queued = []; _turn(angle_to_player()); return true
	if _hug > 2.2 and float(_cds.get("hug", 0.0)) <= 0.0: _hug = 0.0; _cds["hug"] = 7.0; return _go(_shed(), 0.2)
	var pool: Array = []; var sum := 0.0; var tight := _tight()
	for m: Array in (P1 if phase == 1 else P2):
		var key := str(m[0])
		if L < m[1][0] or L > m[1][1] or float(_cds.get(key, 0.0)) > 0.0 or hpr > m[5]: continue
		if tight and (m[0].has("a_wings") or m[0].has("b_ring")): continue
		var w: float = m[2] * (0.3 if _last.has(key) else 1.0) * (1.0 if _seen.has(key) else 1.8) * (0.3 if target.sp < 55.0 and m[0][0] in TIRING else 1.0); pool.append([m, w]); sum += w
	if pool.is_empty(): return false
	var x := rng.randf() * sum
	for e: Array in pool:
		x -= e[1]
		if x <= 0.0: var m: Array = e[0]; var key := str(m[0]); _cds[key] = m[3]; _seen[key] = true; _last.append(key); if _last.size() > 3: _last.pop_front()
		if x <= 0.0: return _go((e[0][0] as Array).duplicate(), e[0][4])
	return false
const P1 := BossMoves.P1; const P2 := BossMoves.P2; const TIRING := ["b_flurry", "b_dash_1"] ## strings that ask for three rolls and more: rarely chosen against an exhausted hero
## You have been standing on his feet for too long: he makes room. Never the same way twice in a row.
var _shed_i := -1
func _shed() -> Array:
	var o: Array = [["a_stomp"], ["a_back", "a_thrust"], ["a_stomp", "a_upper"], ["a_back"]] if phase == 1 else [["a_stomp", "b_spin2"], ["a_back", "b_dash_3"], ["a_wings"], ["a_stomp", "a_upper"]]
	_shed_i = (_shed_i + 1 + rng.randi() % (o.size() - 1)) % o.size(); if o[_shed_i].has("a_wings") and _tight(): return ["a_stomp", "a_upper"]
	return o[_shed_i]
func _tight() -> bool: return arena_radius > 0.0 and (global_position - arena_center).slide(Vector3.UP).length() > arena_radius - 5.5 ## so close to the columns that spread wings would go through them
func _go(s: Array, extra: float) -> bool:
	if s.is_empty(): return false
	strings.emit(s.duplicate()); seq = s; _extra = extra; _next_move(); return true
## Tests and cutscenes: run exactly this and then wait.
func force(s: Array, extra := 0.0) -> void:
	_clean(); hold_ai = true; invulnerable = false; seq = s; _extra = extra
	if s.is_empty(): ai = A.THINK; rig.stop(0.2)
	else: _next_move()
## "?" = he looks where you are now. Sometimes he simply stops: do not panic-roll.
func _resolve(c: String) -> String:
	if c != "?": return c
	var L := dist(); var a := absf(angle_to_player())
	if a > 1.9 and L < 5.5: return "a_spin" if phase == 1 else "b_spin2"
	if L > 5.8: return "a_thrust" if L < 9.5 and float(_cds.get("br_t", 0.0)) <= 0.0 else ""
	if L < 2.2 and rng.randf() < 0.25: return "a_stomp"
	var o: Array = ["a_slam", "a_slam", "a_upper", ""] if phase == 1 else ["a_slam", "a_upper", "a_spin", ""]; var r: String = o[rng.randi() % o.size()]; return r if r != String(rig.clip) else ""
func _pace() -> float: return 1.0 + (0.05 if phase == 1 else 0.12) * (1.0 - hp / max_hp) + (0.0 if phase == 1 else 0.1)
func _next_move() -> void:
	var from := String(rig.clip); _clean(); var c := _resolve(seq.pop_front()) if not seq.is_empty() else ""
	if c == "": _finish_combo(); return
	if c == "AIR": _take_off(); return
	if not rig.has(StringName(c)): _next_move(); return
	if c == "a_thrust": _cds["br_t"] = 6.0
	cur = c; ai = A.ATTACK; t = 0.0; var dash := c.begins_with("b_dash"); rig.play(StringName(c), float(BossMoves.BLEND.get(from + ">" + c, 0.12 if dash else (0.24 if from != "" else 0.26))), float(BossMoves.M.get(c, {}).get("pace", _pace())) * (float(BossMoves.M.get(c, {}).get("open", 1.0)) if from == "" else 1.0) if c.begins_with("a_") else 1.0, float(BossMoves.LINK.get(from + ">" + c, 0.0))); _chain = _chain_at(); _pulse = 0; moves_made += 1; moved.emit(StringName(c)); _voice(c)
var _chain := 9.0; var _pulse := 0
## The next blow starts where the animator linked it, else at the first combo frame.
func _chain_at() -> float:
	var co: Variant = rig.m.get("combo"); var c := float(co[0]) + 0.02 if co else float(rig.m.get("cancel", rig.length))
	if not seq.is_empty() and rig.has(StringName(seq[0])):
		var af: Variant = rig.meta(StringName(seq[0])).get("after")
		if af is Array and af[0] == cur: c = float(af[1])
	return minf(c, rig.length - 0.02)
func _finish_combo() -> void: ai = A.RECOVER; t = 0.0; seq = []; _clean(); _rest = lerpf(0.32, 0.08, _temper()) + _extra * 0.7 + rng.randf_range(0.0, 0.25)
func sequence_length(s: Array) -> float:
	var sum := 0.0
	for i in s.size(): var m := rig.meta(StringName(s[i])); sum += float(m.get("len", 0.0)) if i == s.size() - 1 or not m.get("combo") else float(m.combo[0])
	return sum if s != ["AIR"] else 7.6

# ================================================================ blows
func _attack(d: float, L: float) -> void:
	if _van >= 0.0: _vanished(d); return
	if not rig.visible:
		if rig.time >= _shown(): _step_out()
		else: _kindle(d)
	if _back > 0.0: _rebound(d)
	var hs: Array = rig.m.get("hit", []); var T := rig.time; var i := 0
	while i < hs.size() and T > float(hs[i][1]): i += 1
	if i < hs.size(): _aim(i, BossMoves.touch(cur, i, hs[i]), 0.3, L, d)
	else: _face(to_player(), rig.track_speed(0.0), d)
	if i >= hs.size() or T > BossMoves.touch(cur, i, hs[i]): _follow_through(L, d)
	var air: Variant = rig.m.get("air"); _solid(not (iframes or air is Array and T > float(air[0]) and T < float(air[1])))
	if not seq.is_empty():
		if T >= _chain: _next_move()
	elif rig.done() or i >= hs.size() and T >= float(rig.m.get("cancel", rig.length)): _finish_combo()
## Turn and stretch towards where the blade has to land. Frozen `commit` seconds before contact.
func _aim(i: int, contact: float, commit: float, _L: float, d: float) -> void:
	var mv: Dictionary = BossMoves.M[cur]; var T := rig.time; var goal := target.global_position + target.velocity.slide(Vector3.UP).limit_length(6.0) * float(mv.lead); var v := (goal - global_position).slide(Vector3.UP); var off := deg_to_rad(float(mv.aim[mini(i, mv.aim.size() - 1)])) if not mv.aim.is_empty() else 0.0
	_face(v.rotated(Vector3.UP, off), rig.track_speed(0.0), d); var rem := (rig._root_at(contact) - rig._root_at(T)).z
	if rem > 0.12 and T < contact - commit * rig.speed: rig.root_scale = lerpf(rig.root_scale, clampf((v.length() - float(mv.gap)) / rem, mv.rs[0], mv.rs[1]), 1.0 - exp(-14.0 * d))
## Past the blow the body still carries on: stop at arm's length instead of walking through you.
func _follow_through(L: float, d: float) -> void:
	var hs: Array = rig.m.get("hit", [])
	if hs.is_empty() or absf(angle_to_player()) > 1.2: return
	var end := float(hs[-1][1]) + 0.6; var rem := (rig._root_at(minf(end, rig.length)) - rig._root_at(rig.time)).z
	if rem > 0.05: rig.root_scale = minf(rig.root_scale, lerpf(rig.root_scale, clampf((L - (2.3 if seq.is_empty() else 2.6)) / rem, 0.0, 1.0), 1.0 - exp(-22.0 * d)))
## Seconds until his next blow lands (INF = nothing pending). Spectral swords wait for the gaps.
func next_blow() -> float:
	if ai != A.ATTACK and ai != A.AIR: return INF
	var hs: Array = rig.m.get("hit", [])
	for i in hs.size():
		var c := BossMoves.touch(cur, i, hs[i])
		if c > rig.time: return (c - rig.time) / maxf(rig.speed, 0.1) + maxf(_van, 0.0)
	if not seq.is_empty() and rig.has(StringName(seq[0])): var h: Array = rig.meta(StringName(seq[0])).get("hit", []); return maxf(0.0, _chain - rig.time) + (BossMoves.touch(seq[0], 0, h[0]) if not h.is_empty() else 1.0)
	return INF
## Fire that his clip is about to raise around him: nothing else may arrive in the same breath.
const FIRE_FX := ["slam", "ground", "impact", "burst", "pulse", "plunge", "rip"]
func _fire_near(flight: float) -> bool:
	if not ai in [A.ATTACK, A.AIR]: return false
	for f: Dictionary in rig.m.get("fx", []):
		if String(f.id) in FIRE_FX: var u := (float(f.t) - rig.time) / maxf(rig.speed, 0.1); if flight > u - 0.45 and flight < u + (1.5 if phase == 2 else 0.6): return true
	return false
func _gate(flight: float) -> bool:
	if not ai in [A.THINK, A.MOVE, A.RECOVER, A.ATTACK, A.TURN] or target.dead or target.st == Player.S.DOWN: return false
	if target.sp < 22.0: return false # a remembered blade never falls on somebody who has no breath left to roll
	return absf(next_blow() - flight) > 0.55 and not _fire_near(flight) and (magic.eta(target) > flight + 0.5)

# ---------- he is ash: vanishes, and arrives with the blade already moving
var _van := -1.0; var _van_side := 1.0
func _vanish() -> void:
	_solid(false); var from := hurt_center()
	Vfx.afterimage(rig, Color(1.0, 0.34, 0.08), 0.15, Vector3(0.2, 0.5, 0.2)); Vfx.embers(from, 16, 1.0, EMBER); Vfx.dust(global_position, 1.2, Vector3.ZERO); Sfx.play_at("boss_dash", global_position, -5.0); _van = lerpf(0.28, 0.2, 1.0 - hp / max_hp); _van_side = -_van_side if cur != "b_dash_1" else (1.0 if rng.randf() < 0.5 else -1.0); rig.speed = 0.0; _arrive(); _fig_t = 0.0; _figure(); rig.visible = false
func _shown() -> float: ## clip second at which he stands there again: never less than a third of a second before the blade arrives
	var at := 0.0
	for f: Dictionary in rig.m.get("fx", []): if String(f.id) == "appear": at = float(f.t)
	return minf(at, BossMoves.touch(cur, 0, rig.m.hit[0]) - 0.34)
## Ash runs together where he will stand: a figure of embers, kindled anew every tenth of a second, holds the place until he fills it.
var _fig_t := 0.0
func _figure() -> void:
	var was := global_position; var seen := rig.visible; rig.visible = true; global_position = Vector3(_spot.x, was.y, _spot.z); Vfx.afterimage(rig, Color(1.0, 0.56, 0.2), 0.34, Vector3(0.05, 0.12, 0.05)); global_position = was; rig.visible = seen; Vfx.flash(_spot, Color(1.0, 0.42, 0.12), 4.0, 6.5, 0.3)
## Chooses the side he comes from: always inside your view, always inside the nave.
func _arrive() -> void:
	var c := BossMoves.touch(cur, 0, rig.m.hit[0]); var rem := (rig._root_at(c) - rig._root_at(rig.time)).z; var g: float = BossMoves.M[cur].gap; var ang := deg_to_rad({"b_dash_1": 42.0, "b_dash_2": 50.0}.get(cur, 14.0)); var back := -to_player(); var p := target.global_position; var best := Vector3.ZERO; var bs := -1.0
	for s: float in [_van_side, -_van_side]:
		for k: float in [1.0, 0.75, 0.5, 0.3]:
			var q := p + back.rotated(Vector3.UP, ang * s) * (g + rem * k)
			if _clear(p, q) and (q - arena_center).slide(Vector3.UP).length() < arena_radius - 4.4 and k + (0.05 if s == _van_side else 0.0) > bs: bs = k + (0.05 if s == _van_side else 0.0); best = q; rig.root_scale = k
	if bs < 0.0: best = p + (arena_center - p).slide(Vector3.UP).normalized() * (g + rem * 0.4); rig.root_scale = 0.4
	global_position = Vector3(best.x, global_position.y, best.z); var v := to_player().rotated(Vector3.UP, deg_to_rad(float(BossMoves.M[cur].aim[0]))); rotation.y = atan2(v.x, v.z); _yv = 0.0; _pp = global_position
	var show_at := rig._root_at(_shown()).z - rig._root_at(rig.time).z; _spot = global_position + to_player() * show_at * rig.root_scale + Vector3.UP * 2.0
var _spot := Vector3.ZERO
func _clear(a: Vector3, b: Vector3) -> bool: ## no pillar between the place he appears and you
	var side := (b - a).cross(Vector3.UP).normalized() * 0.8; var sp := get_world_3d().direct_space_state
	for s: float in [-1.0, 0.0, 1.0]:
		if sp.intersect_ray(PhysicsRayQueryParameters3D.create(a + Vector3.UP * 1.5, b + side * s + Vector3.UP * 1.5, 1)): return false
	return true
func _vanished(d: float) -> void:
	_van -= d; _kindle(d); var a := rng.randf() * TAU; var q := Vector3(cos(a), rng.randf_range(-0.7, 0.8), sin(a)); Vfx.embers(_spot + q * 1.5, 3, 0.35, EMBER); Vfx.embers(_spot + q * 0.4, 4, 0.4, EMBER)
	if _van <= 0.0:
		_van = -1.0; rig.speed = 1.0; _arrive(); rig.reset_blend()
func _kindle(d: float) -> void:
	_fig_t += d; if _fig_t >= 0.1: _fig_t -= 0.1; _figure()

func _step_out() -> void: _show(); Vfx.embers(hurt_center(), 40, 1.2, EMBER); Vfx.dust(_floor(global_position), 1.0, Vector3.ZERO); Vfx.flash(hurt_center(), Color(1.0, 0.45, 0.15), 5.0, 8.0, 0.25)
# ---------- a shield is not air: the blade springs back a hand's breadth and only then goes on
var _back := 0.0; var _back_v := 1.0; var _echo := -1.0
func _repel(h: HitInfo) -> void:
	if ai != A.ATTACK or _back > 0.0 or rig.speed <= 0.0: return
	_back = 0.26; _back_v = rig.speed; _echo = rig.time; var v := global_basis.inverse() * h.dir; rig.mods.kick_arm(-v * 4.5); rig.mods.flinch(Vector3(-v.z, 0, v.x).normalized(), 1.6)
func _rebound(d: float) -> void:
	_back -= d; rig.speed = _back_v * lerpf(1.0, -0.55, smoothstep(0.0, 0.2, _back))
	if _back <= 0.0: rig.speed = _back_v
# ---------- flight: the clips lift the body, the actor stays on the floor below it
var _fly: Array = []
func _take_off() -> void:
	cur = "b_takeoff"; ai = A.AIR; t = 0.0; seq = []; _fly = ["b_feather", "b_dive"] if rng.randf() < 0.65 or hp / max_hp < 0.5 else ["b_hover", "b_dive"]; _solid(false); rig.play(&"b_takeoff", 0.24, 1.15); moved.emit(&"b_takeoff"); Sfx.play_at("boss_growl", rig.bone_pos(&"Head"))
func _air(d: float, L: float) -> Vector3:
	var T := rig.time; var extra := Vector3.ZERO; var n := to_player()
	if cur == "b_dive":
		var c := BossMoves.touch(cur, 0, rig.m.hit[0]) + 0.01
		if T < c: _aim(0, c, 0.5, L, d)
		else: _face(global_basis.z, 0.0, d)
		if T > c - 0.26 and T < c and not trace.active: trace.begin(_info("b_dive")); _trail(true)
		if T < c - 0.85: _omen = 0
		elif _omen < 2: # the ground under his shadow begins to glow when he folds his wings, and answers once more where he has committed himself
			var g := _floor(global_position + global_basis.z * ((rig._root_at(c) - rig._root_at(T)).z * rig.root_scale + 1.9))
			if _omen == 0: _omen = 1; _mark = g; Vfx.telegraph(g, 3.3, 0.85); Vfx.column(g, 2.9, 1.5, 0.95, Color(1.0, 0.42, 0.12), 0.75, 0.35)
			elif T > c - 0.5: _omen = 2; _burn_dive(); if g.distance_to(_mark) > 0.7: Vfx.telegraph(g, 3.3, 0.5); Vfx.column(g, 2.9, 1.5, 0.6, Color(1.0, 0.42, 0.12), 0.9, 0.35)
		rig.position.y = move_toward(rig.position.y, 1.6 if T < 0.9 else 0.0, d * (2.5 if T < 0.9 else 6.0))
		if rig.done() or T >= float(rig.m.get("cancel", 2.5)): cur = ""; rig.position.y = 0.0; _extra = 0.35; _finish_combo()
		return Vector3.ZERO
	_face(n, 170.0, d); rig.position.y = move_toward(rig.position.y, 1.6 if T > 0.6 or cur != "b_takeoff" else 0.0, d * 1.6)
	if cur != "b_takeoff" or T > 0.55: extra = _beat_back(n, L, 1.5)
	_drift = _drift.lerp(extra, 1.0 - exp(-3.2 * d))
	if rig.done() or cur == "b_hover" and t > 0.9 or cur == "b_feather" and T > minf(rig.length - 0.02, float(rig.m.get("cancel", 2.2)) + 0.25): _next_air()
	return _drift
## In the air his wings carry him off until the whole of him stands in your view: nobody can hide under his feet. With the wall at his back he slides along it.
func _beat_back(n: Vector3, L: float, side: float) -> Vector3:
	var away := clampf((L - 8.5) * 1.6, -9.0, 3.4); var rim := clampf(((global_position - arena_center).slide(Vector3.UP).length() - arena_radius + 5.0) / 3.0, 0.0, 1.0) if arena_radius > 0.0 else 0.0
	return n * away + n.cross(Vector3.UP) * _strafe * (side + 6.5 * rim * clampf(-away / 6.0, 0.0, 1.0))
func _nova_drift(L: float, d: float) -> Vector3: ## away before the first ring, still as a statue while they leave him
	var go := rig.time > 0.62 and rig.time < 1.8; _drift = _drift.lerp(_beat_back(to_player(), L, 0.0) if go else Vector3.ZERO, 1.0 - exp((-3.2 if go else -9.0) * d)); return _drift
var _omen := 0; var _mark := Vector3.ZERO; var _coal: Node3D
func _burn_dive() -> void: ## the fire of the fall runs along the blade that points at you, not out of his chest
	if not is_instance_valid(_coal): var q := _edge(); _coal = Node3D.new(); _coal.position = (q[0] as Vector3).lerp(q[1], 0.72); sword.add_child(_coal)
	_comet = Vfx.meteor_trail(_coal, 0.95, false)
var _drift := Vector3.ZERO; var _comet: Node
func _next_air() -> void:
	t = 0.0; cur = _fly.pop_front() if not _fly.is_empty() else "b_dive"; rig.play(StringName(cur), 0.28); rig.root_scale = 0.0; moved.emit(StringName(cur)); _omen = 0
	if cur == "b_dive": Sfx.play_at("boss_dive", rig.bone_pos(&"spine_03")); _say(["b15", "b12"], 0.8); _drift = Vector3.ZERO

# ================================================================ senses, sound and light of the clips
func _info(c: String) -> HitInfo: return BossMoves.info(self, c, phase == 2)
func _haz(id: String) -> HitInfo: return BossMoves.hazard(self, id)
func _floor(p: Vector3) -> Vector3: return Vector3(p.x, _ground, p.z)
func _trail(on: bool) -> void:
	if is_instance_valid(trail): trail.call("start" if on else "stop")
func _on_pose() -> void:
	trace.step(); _lift = 0.0
	if ai in [A.THINK, A.MOVE, A.TURN, A.ATTACK, A.RECOVER]: _lift = clampf(_ground - minf(rig.bone_pos(&"ball_l").y, rig.bone_pos(&"ball_r").y) + rig.position.y, 0.0, 0.16)
var _lift := 0.0 ## how far a blend between two stances would push his feet through the floor
func _on_event(k: StringName, data: Variant) -> void:
	if _echo >= 0.0: # what has happened before the shield does not happen again after it
		if rig.time <= _echo + 0.0005 and k != &"hit_off": return
		if _back <= 0.0: _echo = -1.0
	match k:
		&"swoosh":
			Sfx.play_at("boss_whoosh", sword.global_transform * Vector3(0, 1.5, 0)); _trail(true)
			if burning: Sfx.play_at("fire_whoosh", global_position + Vector3.UP * 2, -4.0)
			if ai == A.ATTACK and rng.randf() < 0.45: Sfx.play_at("boss_effort", rig.bone_pos(&"Head"))
		&"hit_on":
			var c := cur if cur != "" else String(rig.clip)
			if not ai in [A.ATTACK, A.AIR] or not BossMoves.M.has(c): return
			match String(data.src):
				"weapon": if not (c == "b_dive" and trace.active): trace.begin(_info(c)); _trail(true)
				"foot_r", "foot_l": magic.slam(_floor(rig.bone_pos(StringName(data.src))), 2.4, _info(c))
		&"hit_off": trace.end(); _trail(false)
		&"step": if ai != A.DORMANT: var run := _vel.length() > 3.0 or ai == A.ATTACK; Sfx.play_at("boss_step", global_position, -2.0 if run else -6.0); Game.shake(0.14 if run else 0.07, global_position); Vfx.footstep(rig.bone_pos(&"ball_l" if int(data) == 0 else &"ball_r"), &"water", 1.1)
		&"fx": _fx(String(data.id), data)
var _unknown := {}
## Every fx id in boss1.json and boss2.json.
func _fx(id: String, f: Dictionary) -> void:
	var g := _floor(trace.tip()); var fwd := global_basis.z; var here := _floor(global_position); var fight := ai in [A.ATTACK, A.AIR]
	match id:
		"slam", "ground":
			if not fight: magic.slam(g, 2.9, _info("a_slam")); return
			magic.slam(g, 2.7 if id == "slam" else 2.4, _info(cur), cur in ["a_leap", "b_dash_3"])
			if phase == 2: magic.wave(g, 8.5 if cur != "b_flurry" else 11.0, 13.0, _haz("wave"), Color(1.0, 0.5, 0.18), 1.2, 3.4, 0.5) # half a second of glowing ground, then fire: a second beat with its own answer. In his lee you are safe
		"impact": # the dive
			_solid(true); if is_instance_valid(_comet): _comet.call("stop")
			g = _floor(global_position + fwd * 1.9); Vfx.meteor(g); magic.slam(g, 3.3, _info("b_dive"), true); magic.wave(g, 15.0, 13.0, _haz("wave"), Color(1.0, 0.5, 0.18), 1.2, 3.4, 0.55); Game.shake(1.0, g); _say(["b12"], 0.4)
		"stomp": Vfx.sparks(_floor(rig.bone_pos(&"ball_r")), Vector3.UP, 20, 6.0, 0.8)
		"burst":
			magic.wave(here, 11.0, 10.5, _info("a_wings")); Sfx.play_at("wing_burst", global_position); Vfx.nova(global_position + Vector3.UP * 1.8, 3.4); Vfx.dust(here, 3.0, Vector3.ZERO); Game.shake(0.8, here); Vfx.screen(&"radial", 0.7, 0.35); _puff(fwd * 6.0)
			if phase == 2: magic.wave(here, 13.0, 10.5, _haz("wave"), Color(1.0, 0.5, 0.18), 0.0, 0.0, 0.85) # the ground under him glows, then the second ring follows the first
		"crescent": var o := global_position + Vector3.UP * 0.85 + fwd * 1.2; magic.crescent(o, target.global_position - o, 16.0, 4.6, _haz("crescent"))
		"feather": _feathers()
		"glow": Sfx.play_at("sword_summon", global_position); Vfx.rim(rig, Color(0.72, 0.5, 1.0), 1.2, 1.2); get_tree().create_timer(1.25, false).timeout.connect(_edge_light); Vfx.flash(rig.bone_pos(&"hand_l"), Color(0.75, 0.55, 1.0), 4.0, 6.0, 0.5)
		"ring": _halo()
		"plunge": magic.slam(g, 2.4, _info("b_fissure"), true)
		"fissure": _fissures(g, 0.0); magic.after(1.05, func() -> void: if cur == "b_fissure": _fissures(g, PI / 6.0); Vfx.telegraph(g, 2.8, 0.75))
		"rip":
			if cur == "b_fissure": Vfx.explosion(g, 1.1); magic.burst(g, 2.8, _haz("rip")); Game.shake(0.7, g); Sfx.play_at("boss_slam", g, -2.0, 1.15)
			else: Vfx.sparks(g, Vector3.UP, 26, 8.0, 0.6); Sfx.play_at("sword_drag", g)
		"pulse": _pulse += 1; magic.wave(here, 21.0, 11.5, _info("b_nova"), Color(1.0, 0.5, 0.18), 2.7); Vfx.nova(rig.bone_pos(&"spine_02"), 4.6); Sfx.play_at("boss_nova" if _pulse == 1 else "wing_burst", global_position, 0.0, 1.0 + 0.06 * _pulse); Game.shake(0.8, here); Vfx.screen(&"radial", 0.7, 0.4)
		"scrape": Sfx.play_at("sword_drag", g); Vfx.sparks(g + Vector3.UP * 0.05, (Vector3.UP - fwd * 0.4), 16, 6.0, 0.5); Vfx.embers(g, 14, 0.4, EMBER)
		"flap": Sfx.play_at("wing_flap", rig.bone_pos(&"spine_03")); Vfx.dust(here, 1.5, Vector3.ZERO); Vfx.ripple(here, 5.0, 0.35); _puff(-fwd * 4.0 + Vector3.DOWN * 3.0)
		"vanish": if ai == A.ATTACK: _vanish()
		"appear": if ai == A.ATTACK and not rig.visible: _step_out()
		"fold": Sfx.play_at("boss_effort", rig.bone_pos(&"Head"), 2.0)
		"roar": Sfx.play_at("boss_roar2" if burning or String(rig.clip) == "cin_ignite" else "boss_roar", rig.bone_pos(&"Head")); Game.shake(0.7); Vfx.screen(&"radial", 0.8, 0.8)
		"wings_open":
			_puff(fwd * 5.0)
			if not directed: Sfx.play_at("wing_burst", global_position); Vfx.dust(here, 2.4, Vector3.ZERO); Vfx.embers(rig.bone_pos(&"spine_03"), 70, 2.2, EMBER); Game.shake(0.7, here)
			if String(rig.clip) == "cin_ignite": ignite()
		"impale", "blow": Vfx.embers(rig.bone_pos(&"spine_03"), 50, 0.8, EMBER); Vfx.sparks(rig.bone_pos(&"spine_03"), fwd, 24, 7.0, 0.7); Sfx.play_at("boss_hurt", rig.bone_pos(&"Head"))
		"rip_out": Vfx.embers(rig.bone_pos(&"spine_03"), 40, 0.6, EMBER); Vfx.sparks(rig.bone_pos(&"spine_03"), fwd, 30, 8.0, 0.8); Sfx.play_at("hit_armour", rig.bone_pos(&"spine_03"))
		"pang", "curl": Sfx.play_at("boss_growl", rig.bone_pos(&"Head")); Vfx.embers(rig.bone_pos(&"spine_03"), 24, 0.6, EMBER); Vfx.flash(rig.bone_pos(&"spine_03"), Color(1.0, 0.4, 0.1), 4.0, 6.0, 0.4); Game.shake(0.25, here)
		"knee": Vfx.dust(here, 1.6, Vector3.ZERO); Vfx.ripple(here, 4.0, 0.4); Game.shake(0.4, here); _snd(f, "boss_step")
		"plant", "sword_free": Vfx.sparks(g, Vector3.UP, 18, 6.0, 0.6); _snd(f, "sword_drag")
		"sword_hits": Vfx.sparks(g, Vector3.UP, 30, 7.0, 0.7); Vfx.ripple(g, 3.0, 0.8); Game.shake(0.3, g); _snd(f, "sword_impact")
		"let_go": Vfx.embers(rig.bone_pos(&"hand_l"), 60, 0.8, Color(1.0, 0.75, 0.4))
		"still": if auto_dissolve and dead and not directed: Vfx.dissolve(rig, 4.5, Color(1.0, 0.5, 0.2)); if is_instance_valid(flames): flames.call("stop")
		"head_lifts", "knee_leaves", "grab", "point", "sword_drop", "reach", "dust", "dust_big": _snd(f, "")
		_:
			if not _unknown.has(id): _unknown[id] = true; print("boss: unknown fx id '", id, "' in ", rig.clip)
			_snd(f, "")
func _snd(f: Dictionary, def: String) -> void: var k := String(f.get("sfx", def)); if k != "": Sfx.play_at(k, global_position)
func _puff(f: Vector3) -> void: _gust = f
## Two volleys of seven: one for where you are, the rest fan out to where you would run.
func _feathers() -> void:
	var p := target.global_position + target.velocity.slide(Vector3.UP).limit_length(5.0) * 0.35; var side := to_player().cross(Vector3.UP); var h := _haz("feather"); Sfx.play_at("sword_launch", global_position + Vector3.UP * 4.0, 2.0); Sfx.play_at("wing_burst", global_position, -6.0, 1.3)
	for i in 9: var k := float(i - 4); var s := rig.bone_pos(&"spine_03") + side * k * -0.85 + Vector3.UP * (1.3 - absf(k) * 0.2); magic.feather(s, 0.12 + absf(k) * 0.05, 27.0, h, _floor(p) + side * k * -1.55 + Vector3.UP * (0.9 if i == 4 else 0.0) + to_player() * (absf(k) * 0.25), i != 4)
## The halo: five (later seven) remembered blades hang behind his shoulders and fall on you one at a time, in the gaps of his own attacks.
func _halo() -> void:
	var n := 5 if hp / max_hp > 0.5 else 7; var h := _haz("sword"); Sfx.play_at("sword_summon", global_position)
	for i in n: # a crown above his shoulders, never a wheel through the floor; they fall out of order
		var a := lerpf(-0.28, PI + 0.28, float(i * 2 % n) / (n - 1)); magic.sword(rig.bone_pos(&"spine_03") + Vector3.UP * 1.2, 1.5 + i * 1.45, 27.0, h, func(tt: float) -> Vector3: var q := a + sin(tt * 0.9 + a) * 0.09; return _hub() + (global_basis.x * cos(q) + Vector3.UP * sin(q)) * (3.1 + 0.12 * sin(tt * 1.7 + a * 3.0)) * minf(1.0, tt * 2.5), _gate, _hub, 0.1, 1.35)
## A breath of light along his outline: he is black, and so are the walls behind him.
var _rim_k := 0.0 ## Vfx sends the rim only when its strength changes, so a new colour needs a hair of difference
func _edge_light() -> void: _rim_k = 0.002 - _rim_k; Vfx.rim(rig, Color(1.0, 0.86, 0.7) if burning else Color(0.72, 0.75, 0.86), (0.36 if burning else 0.2) * (1.0 - _rim_h) + _rim_k)
func _hub() -> Vector3: return rig.bone_pos(&"spine_03") + Vector3.UP * 0.8 - global_basis.z * 1.1
func _fissures(g: Vector3, turn: float) -> void:
	var a := (target.global_position - g).slide(Vector3.UP).normalized(); var done := {}
	for i in 6: magic.fissure(g, a.rotated(Vector3.UP, turn + i * TAU / 6.0), 8, _info("b_fissure"), 0.8, done)
	Sfx.play_at("fissure_erupt", g, 0.0, 0.7)

# ---------- voice
func _voice(c: String) -> void:
	if c in ["a_slam", "a_leap", "b_fissure", "b_flurry"] and rng.randf() < 0.6: Sfx.play_at("boss_growl", rig.bone_pos(&"Head"), -3.0)
	if c == "b_nova": Sfx.play_at("boss_roar2", rig.bone_pos(&"Head"), -4.0)
	if rng.randf() < 0.35: _say({"a_thrust": ["b11"], "a_leap": ["b11", "b12"], "a_slam": ["b12"], "a_wings": ["b10"], "a_spin": ["b10"], "b_dash_1": ["b11"], "b_flurry": ["b14"], "b_nova": ["b14"], "b_fissure": ["b14"], "b_spin2": ["b10"]}.get(c, []))
func _say(ids: Array, chance := 1.0) -> void:
	if _talk > 0.0 or Voice.speaking() or target.dead or rng.randf() > chance: return
	var o := ids.filter(func(i: String) -> bool: return Voice.lines.has(i) and int(_said.get(i, 0)) < 2)
	if o.is_empty(): return
	var i: String = o[rng.randi() % o.size()]; _said[i] = int(_said.get(i, 0)) + 1; _talk = rng.randf_range(14.0, 24.0); Voice.say(i, self)

# ================================================================ dealing damage
## Nobody is hit twice by one catastrophe: after a knock-down nothing of his touches you until you are getting up.
func mercy(c: Combatant) -> bool: return float(_mercy.get(c, 0.0)) > 0.0
func _on_player_hit(h: HitInfo, res: int) -> void:
	if h.attacker != self: return
	if res == HitInfo.Result.HIT:
		_mercy[target] = 1.25 if h.launch else 0.4
		if rng.randf() < 0.25: _say(["b13"])
	elif res in [HitInfo.Result.BLOCKED, HitInfo.Result.GUARD_BROKEN]: _mercy[target] = 0.15
func _spare_blade() -> void:
	if mercy(target):
		if trace.active and not trace.done.has(target): trace.done[target] = true; _spared = true
	elif _spared: _spared = false; trace.done.erase(target)
func _on_trace(p: Combatant, res: int, h: HitInfo) -> void:
	if res == HitInfo.Result.HIT: Game.hitstop(self, p, 0.11 if h.heavy else 0.07); Game.shake(0.45); Sfx.play_at("boss_hit", h.point)
	elif res in [HitInfo.Result.BLOCKED, HitInfo.Result.GUARD_BROKEN]:
		Game.hitstop(self, p, 0.07); Vfx.embers(h.point, 20, 0.3, EMBER); if res == HitInfo.Result.BLOCKED: _repel(h)
	elif res == HitInfo.Result.DODGED: trace.done[p] = true # rolled through: this swing is spent, also when the blade comes round again (spin)

# ================================================================ taking damage
func receive_hit(info: HitInfo) -> int:
	if ai in [A.CINE, A.DORMANT, A.DEAD] or dead: return HitInfo.Result.IGNORED
	if phase == 1 and hp - info.damage <= 0.0: # the first life bar is gone, whatever he was doing
		if iframes or invulnerable: return super(info)
		if _pending: return HitInfo.Result.IGNORED
		info.damage = maxf(0.0, hp - 1.0); var r := super(info); hp = 0.0; Events.boss_hp_changed.emit(0.0, max_hp, info.damage)
		if ai == A.VICTIM or airborne(): _pending = true
		else: _break_phase()
		return r
	if info.damage >= hp and airborne(): _doom = info.copy(); info.damage = maxf(0.0, hp - 1.0) # nobody dies between two places: he comes down first
	return super(info)
func on_hit(h: HitInfo, broke: bool) -> void:
	Sfx.play_at("hit_armour", h.point); Vfx.impact(h, HitInfo.Result.HIT, &"armour"); Vfx.hit_flash(rig, Color(1.0, 0.6, 0.35), 0.08); var ld := global_basis.inverse() * h.dir; rig.mods.flinch(Vector3(ld.z, 0, -ld.x).normalized(), 6.0 if h.heavy else 3.7); Events.boss_hp_changed.emit(hp, max_hp, h.damage); _wounds()
	if _groan <= 0.0 and (h.heavy or rng.randf() < 0.2): _groan = 7.0; Sfx.play_at("boss_hurt", rig.bone_pos(&"Head"), -3.0)
	if broke and not ai in [A.STAGGER, A.VICTIM, A.AIR]: _stagger()
func _wounds() -> void: ## the cracks in his armour open as he weakens
	var s := int((1.0 - hp / max_hp) * 5.0)
	if s != _crackle and phase == 1: _crackle = s; Vfx.glow(rig, GLOW, Color(1.0, 0.36, 0.08), 0.55 + 0.16 * s, 0.8)
var _crackle := 0; var _doom: HitInfo; var _seen := {}
func _stagger() -> void: seq = []; _clean(); ai = A.STAGGER; t = 0.0; _open = true; rig.play(&"stagger_in", 0.12, 1.25); Sfx.play_at("boss_stagger", global_position); Game.shake(0.6, global_position); Game.slowmo(0.35, 0.3); Vfx.screen(&"radial", 0.5, 0.4)
func _staggered() -> void:
	if rig.clip == &"stagger_in" and rig.done(): rig.play(&"stagger_loop", 0.15)
	if _open and t > 5.0: _open = false; rig.play(&"stagger_out", 0.2)
	elif not _open and (rig.clip != &"stagger_out" or rig.done()): poise = max_poise; _extra = 0.0; _finish_combo(); _rest = 0.25
func crit_open() -> bool: return ai == A.STAGGER and _open and rig.clip != &"stagger_in" or ai == A.STAGGER and _open and rig.time > 0.9
func backstab_open() -> bool: return false
func begin_crit(p: Player, _k: String) -> float:
	_clean(); ai = A.VICTIM; t = 0.0; _open = false; var v := p.global_position - global_position; rotation.y = atan2(v.x, v.z); _yv = 0.0; rig.play(&"riposted", 0.12); return CRIT_GAP
const CRIT_GAP := 1.75
func crit_damage(h: HitInfo) -> void:
	if ai != A.VICTIM or dead: return
	h.damage *= 1.6
	if phase == 1 and hp - h.damage <= 0.0: h.damage = hp; hp = 0.0; _pending = true
	else: hp = maxf(0.0, hp - h.damage)
	Events.boss_hp_changed.emit(hp, max_hp, h.damage); _wounds()
	if hp <= 0.0 and phase == 2: dead = true; magic.clear(); var e := _epoch; get_tree().create_timer(1.1).timeout.connect(func() -> void: if e == _epoch: on_death(h); died.emit())
func _victim() -> void:
	if dead or rig.clip == &"riposted" and rig.time < (1.42 if _pending else float(rig.m.get("cancel", rig.length))) and t < 6.0: return # the last thrust of a life bar: he goes down as the blade leaves him
	poise = max_poise
	if _pending: _break_phase()
	else: _extra = 0.0; _finish_combo(); _rest = 0.3
func on_parried(_p: Combatant) -> void:
	if ai != A.ATTACK: return
	poise -= 110.0; _poise_t = poise_reset; magic.haz = magic.haz.filter(func(h: BossMagic.Haz) -> bool: return not h is BossMagic.Later)
	if poise <= 0.0: poise = max_poise; _stagger()
	else: seq = []; _clean(); rig.play(&"hit_flinch", 0.07); ai = A.RECOVER; t = 0.0; _rest = 1.25; Game.shake(0.3); Vfx.sparks(trace.tip(), Vector3.UP, 20, 8.0, 0.8)
func on_deflected(_p: Combatant) -> void:
	poise -= 34.0; _poise_t = poise_reset
	if poise <= 0.0 and not ai in [A.STAGGER, A.VICTIM, A.AIR]: poise = max_poise; _stagger()

# ================================================================ phases
func _break_phase() -> void:
	_pending = false; seq = []; _queued = []; _clean(); magic.clear(); _epoch += 1; var e := _epoch; ai = A.CINE; invulnerable = true; hp = 0.0; rig.play(&"cin_fall", 0.09); _shock(); Events.boss_phase_changed.emit(2); await get_tree().create_timer(0.5, false, false, true).timeout
	if e != _epoch: return
	phase_break.emit()
	if directed: return
	Sfx.music("phase2_intro", 0.1)
	while e == _epoch and rig.clip == &"cin_fall" and not rig.done(): await get_tree().process_frame
	if e != _epoch: return
	await cine(&"cin_ignite", 0.2)
	if e == _epoch: begin_phase2()
## The blow that ends a life bar must be seen on him: he is thrown back, every crack flares, the world holds its breath.
func _shock() -> void:
	var v := global_basis.inverse() * -to_player() if target else Vector3.BACK; rig.mods.flinch(Vector3(v.z, 0, -v.x).normalized(), 9.0); rig.mods.kick_arm(Vector3(-1.2, 1.4, -3.0)); Vfx.hit_flash(rig, Color(1.0, 0.75, 0.45), 0.16); Vfx.embers(rig.bone_pos(&"spine_03"), 80, 1.0, EMBER); Vfx.flash(rig.bone_pos(&"spine_03"), Color(1.0, 0.5, 0.2), 9.0, 12.0, 0.6); Vfx.screen(&"radial", 0.8, 0.5); Game.slowmo(0.25, 0.25); Game.shake(0.8)
	Vfx.glow(rig, GLOW, Color(1.0, 0.45, 0.12), 4.5, 0.12); await get_tree().create_timer(0.35, false).timeout
	if is_inside_tree(): Vfx.glow(rig, GLOW, Color(1.0, 0.36, 0.08), 3.2 if burning else 1.3, 0.8)
## Armour splits, wings and Requiem burn. Safe to call twice.
func ignite() -> void:
	if burning: return
	burning = true; _edge_light(); Vfx.glow(rig, GLOW, Color(1.0, 0.33, 0.06), 3.2, 1.2); if is_instance_valid(flames): flames.queue_free()
	var q := _edge(); flames = Vfx.ignite(sword, q[0], q[1], &"boss"); _trail_style(&"boss2"); Sfx.play_at("blade_ignite", global_position); Sfx.play_at("boss_burst", global_position); _loop = Sfx.loop_on("boss_fire_loop", sword)
	if not directed: Vfx.nova(global_position + Vector3.UP * 2.0, 5.0); Vfx.shockwave(_floor(global_position), 12.0, 0.5, Color(1.0, 0.5, 0.2)) # the director brings his own

func begin_phase2() -> void:
	ignite(); _epoch += 1; phase = 2; dead = false; max_hp = HP2; hp = HP2; max_poise = 360.0; poise = max_poise; _cds.clear(); _last.clear(); _seen.clear(); _said.clear(); _novas = 0; _hug = 0.0; invulnerable = false; _clean(); _locos(); ai = A.RECOVER; t = 0.0; _rest = 0.7; _extra = 0.0; seq = []; _talk = 6.0
	if rig.clip != &"": rig.stop(0.4)
	if not Sfx.music_name in ["phase2_intro", "boss2"]: Sfx.music("boss2", 0.6)
	Events.boss_hp_changed.emit(hp, max_hp, 0.0)
func on_death(_h: HitInfo) -> void:
	if ai == A.DEAD: return
	_epoch += 1; dead = true; seq = []; _clean(); magic.clear(); ai = A.DEAD; collision_layer = 0; hp = 0.0; rig.position.y = 0.0; rig.play(&"death", 0.09); _shock(); Sfx.play_at("boss_death", global_position); Voice.stop(); Sfx.music("", 0.18); if is_instance_valid(_loop): Sfx.fade_out(_loop, 5.0)
	Game.set_flag("boss_dead"); Events.boss_hp_changed.emit(0.0, max_hp, 0.0); Events.boss_defeated.emit(self)

# ================================================================ standing still
var _turn_f := 0.0; var _curve := {}
func _turn_curves() -> void: ## how far each turn clip has come round, from its own root rotation
	for c: StringName in [&"turn_l", &"turn_r"]:
		if not rig.has(c): continue
		var an := rig.tree.get_animation(rig._path(c)); var k := an.find_track(^"Armature/Skeleton3D:root", Animation.TYPE_ROTATION_3D); var out := PackedFloat32Array(); var n := int(an.length * 60.0) + 1
		if k < 0: continue
		var q0 := an.rotation_track_interpolate(k, 0.0); var full := maxf(0.01, q0.angle_to(an.rotation_track_interpolate(k, an.length)))
		for i in n: out.append(q0.angle_to(an.rotation_track_interpolate(k, i / 60.0)) / full)
		_curve[c] = out
func _turn(a: float) -> void:
	var c := &"turn_l" if a > 0.0 else &"turn_r"
	if not _curve.has(c): return
	ai = A.TURN; t = 0.0; _turn_f = 0.0; _yv = 0.0; _clean(); rig.play(c, 0.22, lerpf(1.15, 1.5, _temper()))
func _turning(d: float) -> void:
	var k: PackedFloat32Array = _curve.get(rig.clip, PackedFloat32Array())
	if k.is_empty() or rig.done() or rig.past("cancel"):
		ai = A.THINK; t = 0.0; _rest = minf(_rest, 0.1); rig.stop(0.25); return
	var f := k[clampi(int(rig.time * 60.0), 0, k.size() - 1)]; var step := angle_to_player() * clampf((f - _turn_f) / maxf(1.0 - _turn_f, 0.02), 0.0, 1.0); rotation.y += clampf(step, -4.6 * d, 4.6 * d); _turn_f = f
