class_name Player extends Combatant
## The Oathbound. Input -> buffered intents -> explicit states. Windows (combo / cancel / hit / i-frames / hyper armour) come from the clip event sheets,
## i.e. from the picture itself.
enum S { FREE, ATTACK, CHARGE, ROLL, BACKSTEP, PARRY, CRIT, HIT, DOWN, FALL, INTERACT, DEAD, SCRIPT }
var st := S.FREE; var weapon := "ls"; var W: Dictionary; var owned: Array = ["ls"]
var max_st := 100.0; var sp := 100.0; var _sp_wait := 0.0; var max_fp := 60.0; var fp := 60.0; var flasks := 4
var guarding := false; var _guard_t := 9.0; var sprinting := false; var _dodge_hold := -1.0; var drinking := -1.0; var swapping := -1.0; var _heal_left := 0.0
var _buf := ""; var _buf_t := 0.0; var combo := 0; var charge_t := 0.0; var _vel := Vector2.ZERO; var _speed := 0.0; var _face := Vector3.ZERO; var _last_dir := Vector3.FORWARD
var trace: WeaponTrace; var wnode: Node3D; var shield: Node3D; var trail: Node; var _wnodes := {}; var _yaw_rate := 0.0; var _recover := 0.0
var _crit_target: Combatant; var _crit_kind := ""; var interactable: Node3D; var stats_dirty := false; var _art_hits := 0; var burning: Node3D
const CLOTH := {"cape": {"k": 0.9, "d": 0.42, "g": 6.4, "wave": 1.0, "tip": 0.35}, "cloth": {"k": 1.2, "d": 0.5, "g": 5.0, "wave": 0.4, "tip": 0.5}}
var auto := {} ## test-bot overrides: {"move": Vector2, "press": {action: true}, "hold": {action: true}}

func _ready() -> void:
	team = 0; display_name = "Oathbound"; collision_layer = 2; collision_mask = 1 | 4; floor_snap_length = 0.45; floor_max_angle = deg_to_rad(52); body_radius = 0.34; hurt_radius = 1.15; grav = 26.0
	var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.34; c.height = 1.75; cs.shape = c; cs.position.y = 0.885; add_child(cs)
	rig = ActorRig.new(); add_child(rig); rig.setup(_char(), _libs()); rig.tune_cloth(CLOTH); rig.event.connect(_on_event); rig.pose_ready.connect(_on_pose); rig.finished.connect(_on_clip_done); _make_light()
	Game.player = self; owned = Game.progress.weapons; apply_stats(true); equip(Game.progress.equipped, true); add_to_group("player"); Events.player_spawned.emit(self)
	if "--hitboxes" in OS.get_cmdline_user_args(): HitDebug.show_all(true)
func _char() -> String: return "player"
func _libs() -> Array: return ["loco", "ls", "gskt"]
func apply_stats(full := false) -> void:
	var s: Dictionary = Game.progress.stats
	max_hp = 100.0 + 14.0 * int(s.vigor); max_st = 100.0 + 8.0 * int(s.endurance); max_fp = 60.0 + 10.0 * int(s.focus); max_poise = 24.0 + 2.0 * int(s.endurance)
	if full: hp = max_hp; sp = max_st; fp = max_fp; flasks = int(Game.progress.flasks_max); poise = max_poise
	Events.player_stats_changed.emit()
func damage_scale() -> float: return 1.0 + 0.09 * int(Game.progress.stats.strength)
func loco_speed() -> float: return _speed

# ---------- weapons ----------
func equip(id: String, instant := false) -> void:
	weapon = id; W = Arsenal.W[id]; Game.progress.equipped = id
	for n: Node3D in _wnodes.values(): n.visible = false
	if not _wnodes.has(id): _wnodes[id] = Arsenal.make(W.mesh); rig.attach(_wnodes[id], &"weapon_r"); _lit(_wnodes[id])
	wnode = _wnodes[id]; wnode.visible = true
	if shield == null: shield = Arsenal.make("kshield"); _lit(shield)
	var j := Arsenal.json(W.mesh); var on_arm: bool = W.shield != ""
	_carry(on_arm, instant)
	rig.heft = float(W.get("heft", 1.0)); rig.mods.offhand = W.two; rig.mods.blade_l = Vector3(j.get("hit", {}).get("b", [0, 0.95, 0])[0], j.get("hit", {}).get("b", [0, 0.95, 0])[1], 0).length(); rig.inert.reach = rig.mods.blade_l; rig.mods.offhand_y = float(j.get("offhand_y", -0.22))
	trace = WeaponTrace.new(self, wnode, j.get("hit", {"a": [0, 0.15, 0], "b": [0, 0.95, 0], "r": 0.05})); trace.on_result = _on_trace
	if is_instance_valid(trail): trail.queue_free()
	var tj: Dictionary = j.get("trail", {"base_y": 0.3, "tip_y": 0.95}); trail = Vfx.trail(wnode, Vector3(0, tj.base_y, 0), Vector3(0, tj.tip_y, 0), W.trail)
	rig.set_loco(Arsenal.loco(id), 0.0 if instant else 0.25); Events.weapon_changed.emit(StringName(id))
var shield_arm := Transform3D(Basis(), Vector3.ZERO); var shield_back := Transform3D(Basis.from_euler(Vector3(0, PI, 0.12)), Vector3(0, 0.05, -0.2))
func shield_xf(on_arm: bool) -> Transform3D:
	var hint: Dictionary = rig.info.get("shield_arm" if on_arm else "shield_back", {})
	if hint.is_empty(): return shield_arm if on_arm else shield_back
	var x := Transform3D(Basis(Quaternion(hint.q[0], hint.q[1], hint.q[2], hint.q[3])), Vector3(hint.p[0], hint.p[1], hint.p[2]))
	return x if on_arm else Transform3D(Basis(Vector3.RIGHT, BACK_TILT), Vector3(0, 0, BACK_IN)) * x # strapped tight: the lower edge lies against the back as well
const BACK_TILT := -0.2; const BACK_IN := 0.07
## The shield is never switched on and off: it is slung over the back or taken onto the forearm along a short path round the left shoulder.
var _sh_goal := Transform3D(); var _sh_from := Transform3D(); var _sh_t := 1.0; var _sh_arm := false
func _carry(on_arm: bool, instant := false) -> void:
	if shield.is_inside_tree() and on_arm == _sh_arm and not instant: return
	var was := global_transform.affine_inverse() * shield.global_transform if shield.is_inside_tree() else Transform3D()
	rig.attach(shield, &"shield_l" if on_arm else &"spine_03"); _sh_arm = on_arm; _sh_goal = shield_xf(on_arm); _sh_from = was; _sh_t = 1.0 if instant else 0.0; shield.transform = _sh_goal
## On his back the shield hangs from one strap: when he rolls or lies down it swings away from the floor instead of cutting into it.
const RIM := [Vector3(0, -0.5, 0.03), Vector3(0, 0.36, 0.03), Vector3(0.25, 0.05, 0.03), Vector3(-0.25, 0.05, 0.03), Vector3(0.2, 0.33, 0.03), Vector3(-0.2, 0.33, 0.03)]
var _sw := Quaternion.IDENTITY; var _sw_up := 0.0
func _sling(d: float) -> void:
	var B := (shield.get_parent() as Node3D).global_transform * _sh_goal; var o := B.origin; var fl := global_position.y + 0.03; var q := Quaternion.IDENTITY; var up := 0.0
	for i in 5:
		var low := INF; var r := Vector3.ZERO
		for u: Vector3 in RIM: var v := q * (B * u - o); if v.y < low: low = v.y; r = v
		up = fl - (o.y + low)
		if up <= 0.0: break
		var h := Vector2(r.x, r.z).length(); var ax := r.cross(Vector3.UP)
		if h < 0.03 or ax.length() < 0.01: break
		q = Quaternion(ax.normalized(), minf(up / maxf(h, 0.12), 0.35)) * q
	var a := q.get_angle(); if a > 1.15: q = Quaternion.IDENTITY.slerp(q, 1.15 / a)
	_sw = _sw.slerp(q, 1.0 - exp(-55.0 * d)); _sw_up = lerpf(_sw_up, clampf(up, 0.0, 0.22), 1.0 - exp(-55.0 * d))
	if _sw.get_angle() < 0.004 and _sw_up < 0.002: shield.transform = _sh_goal; return
	shield.global_transform = Transform3D(Basis(_sw) * B.basis, o + Vector3.UP * _sw_up)
func _carry_step(d: float) -> void:
	if not shield.is_inside_tree(): return
	if _sh_t >= 1.0:
		if not _sh_arm: _sling(d)
		return
	_sw = Quaternion.IDENTITY; _sw_up = 0.0
	_sh_t = minf(1.0, _sh_t + d / 0.26); var w := smoothstep(0.0, 1.0, _sh_t); var to := (shield.get_parent() as Node3D).global_transform * _sh_goal
	if _sh_t >= 1.0: shield.transform = _sh_goal; return
	var x := (global_transform * _sh_from).interpolate_with(to, w); x.origin += (global_basis.x * 0.2 + Vector3.UP * 0.05) * sin(PI * w); shield.global_transform = x
func give_weapon(id: String) -> void:
	if not owned.has(id): owned.append(id)
	Events.weapon_acquired.emit(StringName(id))
func _swap(id: String) -> void:
	if id == weapon or not owned.has(id) or swapping >= 0.0 or drinking >= 0.0: return
	swapping = 0.0; _swap_to = id; rig.upper(&"swap", 0.14); Sfx.play_at("foley", global_position)
var _swap_to := ""

# ---------- input ----------
func pressed(a: String) -> bool: return auto.get("press", {}).get(a, false) if auto else (Game.can_control() and Input.is_action_just_pressed(a))
func held(a: String) -> bool: return auto.get("hold", {}).get(a, false) if auto else (Game.can_control() and Input.is_action_pressed(a))
func released(a: String) -> bool: return Game.can_control() and Input.is_action_just_released(a) if not auto else auto.get("release", {}).get(a, false)
var _dodge_done := false
func _buffer(a: String, t := 0.38) -> void: _buf = a; _buf_t = t
func _wish() -> Vector3:
	var v: Vector2 = auto.get("move", Vector2.ZERO) if auto else (Input.get_vector("move_l", "move_r", "move_f", "move_b", 0.2) if Game.can_control() else Vector2.ZERO)
	if v.length() < 0.05: return Vector3.ZERO
	var y := Game.cam.move_yaw() if Game.cam and not auto.has("world") else 0.0
	return Basis(Vector3.UP, y) * Vector3(v.x, 0, v.y) if not auto.has("world") else Vector3(v.x, 0, v.y)
func _gather(d: float) -> void:
	if pressed("dodge"):
		_dodge_dir = _wish(); _dodge_hold = 0.0; _dodge_done = not Settings.using_pad or st != S.FREE or _speed < 1.0 # nothing to disambiguate: act on the press
		if _dodge_done: _buffer("dodge")
	if _dodge_hold >= 0.0:
		_dodge_hold += d
		if released("dodge") or not held("dodge"):
			if _dodge_hold < 0.22 and not _dodge_done: _buffer("dodge")
			_dodge_hold = -1.0
	for a: String in ["attack", "heavy", "art", "parry", "heal", "interact"]:
		if pressed(a): _buffer(a, _queue(a))
	if pressed("weapon_next"): _cycle(1)
	if pressed("weapon_prev"): _cycle(-1)
	for i in 3:
		if pressed("weapon_%d" % (i + 1)): _swap(["ls", "gs", "kt"][i])
	if _buf_t > 0.0:
		_buf_t -= d
		if _buf_t <= 0.0: _buf = ""
## How long a press is remembered. A second blow asked for while the first one is under way waits for the chain window, however slow the weapon is.
func _queue(a: String) -> float:
	if a in ["interact", "parry"]: return 0.3
	if st == S.ATTACK and a in ["attack", "heavy"] and not (rig.m.get("hit", []) as Array).is_empty() and rig.time > float(rig.m.hit[0][0]) * 0.45:
		return maxf(0.38, float((rig.m.get("combo", [rig.m.get("cancel", rig.length)]) as Array)[0]) - rig.time + 0.14)
	return 0.38
func _cycle(n: int) -> void:
	var o: Array = ["ls", "gs", "kt"].filter(func(x: String) -> bool: return owned.has(x))
	if o.size() > 1: _swap(o[posmod(o.find(weapon) + n, o.size())])
func _take(a: String) -> bool:
	if _buf == a: _buf = ""; _buf_t = 0.0; return true
	return false

func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.physical_keycode == KEY_F3: HitDebug.show_all(not HitDebug.on)
# ---------- frame ----------
func _process(delta: float) -> void:
	var d := minf(delta, 0.05)
	if d <= 0.0 or rig == null or get_tree().paused: return
	_gather(d)
	var ad := rig.stopped(d) # actor time (hit-stop)
	var wish := _wish(); var lock: Combatant = Game.cam.lock if Game.cam and is_instance_valid(Game.cam.lock) else null
	if _guard_ret > 0.0:
		_guard_ret -= ad
		if _guard_ret <= 0.0 and rig.up_clip == StringName(W.guard_hit): _refresh_upper(0.14)
	_recover = maxf(0.0, _recover - ad); _guard_t += ad; tick_poise(ad); _regen(ad); _items(ad)
	var extra := Vector3.ZERO
	match st:
		S.FREE: extra = _free(ad, wish, lock)
		S.ATTACK: _attack(ad, wish, lock)
		S.CHARGE: _charge(ad, wish, lock)
		S.ROLL, S.BACKSTEP: _roll(ad, wish)
		S.PARRY: _parry(ad, lock)
		S.CRIT: _crit(ad)
		S.HIT, S.DOWN: _hurt_state(ad, wish)
		S.FALL: _fall(ad)
	if st != S.FREE: _om = 0.0; _vel = _vel.lerp(Vector2.ZERO, 1.0 - exp(-10.0 * ad)); _speed = lerpf(_speed, 0.0, 1.0 - exp(-8.0 * ad)); sprinting = false
	rig.loco_vel = _vel if st == S.FREE else Vector2.ZERO
	var lw := global_basis.inverse() * wish; rig.loco_hint = Vector2.ZERO if st != S.FREE or wish.length() < 0.05 else (Vector2(lw.x, lw.z).limit_length(1.0) if lock and not sprinting else Vector2(0, 1))
	_life(ad, wish, lock)
	var root := rig.tick(d); iframes = rig.win("iframes") or _recover > 0.0 and st != S.HIT; hyper = 0.92 if rig.win("hyper") and st in [S.ATTACK, S.CHARGE] else 0.0 # windows of the pose that is about to be seen
	var mv := global_basis.orthonormalized() * root
	if knock.length() > 0.02: extra += knock; knock *= exp(-7.0 * ad)
	if _step_v > 0.0: extra += global_basis.z * _step_v; _step_v = 0.0
	if _meet >= 0.0: _meet += d; rig.mods.meet_w = smoothstep(0.0, 0.05, _meet) * (1.0 - smoothstep(0.16, 0.38, _meet)); if _meet > 0.4: _meet = -1.0; rig.mods.meet_w = 0.0
	move_actor(mv, extra, ad)
	if st == S.FREE and air_time > 0.28: st = S.FALL; rig.play(&"fall", 0.2); _fall_y = global_position.y
	_cloth(d); _tick_light(d)
## A soft light over the lens' shoulder that touches only his own meshes: he reads against a black ruin, the ruin stays black. Off in cutscenes and menus.
const LIT := 1 << 13
var _key: OmniLight3D
func _lit(n: Node) -> void:
	for q: Node in n.find_children("*", "MeshInstance3D", true, false): (q as MeshInstance3D).layers |= LIT
func _make_light() -> void:
	_key = OmniLight3D.new(); _key.light_color = Color(0.86, 0.9, 1.0); _key.omni_range = 5.0; _key.omni_attenuation = 0.6; _key.light_energy = 0.0; _key.light_cull_mask = LIT; _key.shadow_enabled = false; _key.light_volumetric_fog_energy = 0.0; _key.light_specular = 0.35; _key.top_level = true; add_child(_key); _lit(rig)
func _tick_light(d: float) -> void:
	var c := Game.cam; var on := c != null and not c.cine and Game.state in [Game.State.PLAYING, Game.State.DEAD]; _key.light_energy = lerpf(_key.light_energy, 0.55 if on else 0.0, 1.0 - exp(-4.0 * d)); _key.visible = _key.light_energy > 0.01
	if c: var v := (c.cam.global_position - global_position).slide(Vector3.UP).normalized(); _key.global_position = global_position + v * 1.9 + v.cross(Vector3.UP) * 1.2 + Vector3.UP * 2.7
## Everything a body does on its own: weight, breath, eyes, feet.
var _wv := Vector3.ZERO; var _acc := Vector3.ZERO; var _lean := Vector2.ZERO; var _leanv := Vector2.ZERO; var _tired := 0.0
func _life(d: float, _wish_: Vector3, lock: Combatant) -> void:
	if d <= 0.0: return
	var m := rig.mods; var grounded := is_on_floor() or air_time < 0.08; var acting := st in [S.FREE, S.ATTACK, S.CHARGE, S.PARRY, S.HIT]
	m.foot_ik = grounded and acting; m.plant = grounded and acting; m.plant_max = 0.17 if st == S.FREE else 0.13
	m.sway = 1.0 if st == S.FREE else 0.0
	m.tumble = st == S.ROLL; m.blade_w = move_toward(m.blade_w, 0.0, d * 10.0) if st in [S.CRIT, S.SCRIPT] or st in [S.ATTACK, S.CHARGE] and rig.time > 0.16 else (1.0 if m.blade_w <= 0.0 else move_toward(m.blade_w, 1.0, d * 10.0))
	if st != S.CRIT: m.thrust_w = maxf(0.0, m.thrust_w - d * 6.0)
	# lean: the torso answers acceleration through a slightly underdamped spring, so starts dip forward and stops settle
	var v := global_basis.orthonormalized() * Vector3(_vel.x, 0, _vel.y); var a := (v - _wv) / d; _wv = v; _acc = _acc.lerp(a, 1.0 - exp(-14.0 * d)); var la := global_basis.inverse() * _acc
	var want := Vector2(clampf(-la.x * 0.0085 - _yaw_rate * 0.016 * _speed / 4.0, -0.17, 0.17), clampf(la.z * 0.0095, -0.12, 0.16)) if st == S.FREE else Vector2.ZERO
	var n := maxi(1, ceili(d / 0.0084)); var h := d / n
	for i in n: _leanv += ((want - _lean) * 190.0 - _leanv * 17.0) * h; _lean += _leanv * h
	m.lean = _lean
	var ex := clampf(1.15 - sp / max_st * 1.5, 0.0, 1.0); _tired = lerpf(_tired, ex, 1.0 - exp(-(1.8 if ex > _tired else 0.45) * d)); m.breath = _tired if st == S.FREE else _tired * 0.3
	# eyes
	if lock: m.look_at_point = lock.lock_point(); m.look_weight = 0.75 if st == S.FREE and not sprinting else 0.0
	elif st == S.FREE and not sprinting and Game.cam and not Game.cam.cine and drinking < 0.0:
		if is_instance_valid(interactable): m.look_at_point = interactable.global_position + Vector3.UP * 0.6; m.look_weight = 0.55
		else: var f := -Game.cam.cam.global_basis.z; m.look_at_point = global_position + Vector3.UP * 1.6 + f * 9.0; m.look_weight = 0.42 if f.dot(global_basis.z) > 0.1 else 0.0
	else: m.look_weight = 0.0
var knock := Vector3.ZERO; var _fall_y := 0.0; var _pp := Vector3.ZERO
var _wt := 0.0
func _cloth(d: float) -> void:
	var v := (global_position - _pp) / maxf(d, 0.001); _pp = global_position; _wt += d; var t := _wt
	if v.length() < 30.0: rig.air(Vector3(0.22 + 0.2 * sin(t * 0.7), 0, 0.2 * sin(t * 0.43 + 1.0)) - v * 0.17)
func _regen(d: float) -> void:
	_sp_wait -= d; var busy := st in [S.ATTACK, S.ROLL, S.BACKSTEP, S.PARRY, S.CHARGE] or sprinting
	if not busy and _sp_wait <= 0.0 and sp < max_st: sp = minf(max_st, sp + 44.0 * d * (0.4 if guarding else 1.0))
	if fp < max_fp: fp = minf(max_fp, fp + 0.6 * d)
	if _heal_left > 0.0: var h := minf(_heal_left, 52.0 * d); _heal_left -= h; hp = minf(max_hp, hp + h)
func spend(n: float) -> void: sp = maxf(-25.0, sp - n); _sp_wait = 0.55 if sp > 0.0 else 1.1
func _items(d: float) -> void:
	if drinking >= 0.0:
		var pt := drinking; drinking += d
		var t_sip := _mark(&"drink", "flask", 0.3); var t_heal := _mark(&"drink", "heal", 0.98) # the picture decides: the flask is at the visor
		if pt < t_sip and drinking >= t_sip: Sfx.play_at("flask_drink", global_position)
		if pt < t_heal and drinking >= t_heal: _heal_left = 48.0 + 0.1 * max_hp; Vfx.heal(self)
		if drinking >= 1.62: _end_drink()
	if swapping >= 0.0:
		var pt := swapping; swapping += d
		if pt < 0.4 and swapping >= 0.4: equip(_swap_to); Sfx.play_at("sheathe", global_position)
		if swapping >= 0.78: swapping = -1.0; _refresh_upper(0.2)
## Time of the fx mark `id` in a clip's event sheet.
func _mark(c: StringName, id: String, def: float) -> float:
	for f: Dictionary in rig.meta(c).get("fx", []):
		if f.id == id: return float(f.t)
	return def
var _flask: Node3D
func _end_drink() -> void:
	drinking = -1.0; _refresh_upper(0.2)
	if _flask: _flask.visible = false
	_carry(W.shield != "")
func _refresh_upper(blend := 0.15) -> void:
	if st == S.FREE and swapping < 0.0 and drinking < 0.0: rig.upper(StringName(W.guard) if guarding else &"", blend)
	elif st != S.FREE: rig.upper(&"", blend)
func _interrupt_items() -> void:
	if drinking >= 0.0: _end_drink()
	if swapping >= 0.0:
		if swapping < 0.4: equip(_swap_to)
		swapping = -1.0
	guarding = false; rig.upper(&"", 0.12)

# ---------- states ----------
## Turning on the spot or while running: angular speed builds up and brakes instead of starting at full rate (the whole body, cape and blade hang on it).
var _om := 0.0
func _steer(dir: Vector3, deg_per_s: float, d: float) -> void:
	dir.y = 0.0
	if dir.length_squared() < 0.0001: return
	var want := atan2(dir.x, dir.z); var n := maxi(1, ceili(d * 119.0)); var h := d / n; var mx := deg_to_rad(deg_per_s)
	for i in n:
		var e := wrapf(want - rotation.y, -PI, PI); _om = move_toward(_om, clampf(e * 20.0, -mx, mx), 150.0 * h); var a := _om * h
		if absf(e) < 0.004 and absf(_om) < 0.6: a = e; _om = 0.0
		rotation.y += a
func _free(d: float, wish: Vector3, lock: Combatant) -> Vector3:
	var amt := minf(1.0, wish.length()); var want_guard := held("guard") and drinking < 0.0 and swapping < 0.0
	if want_guard != guarding: guarding = want_guard; _guard_t = 0.0 if guarding else _guard_t; _refresh_upper(0.12 * rig.heft); if guarding: Sfx.play_at("foley", global_position, -6.0)
	var S0: Array = rig.loco.get("_s", [1.6, 4.2, 6.6]); sprinting = amt > 0.5 and (held("sprint") or _dodge_hold > 0.24) and sp > 0.0 and drinking < 0.0
	if sprinting and sp <= 1.0: _dodge_hold = -1.0
	var target_speed: float = 0.0 if amt < 0.05 else (S0[0] if held("walk") or amt < 0.55 or drinking >= 0.0 else S0[1])
	if guarding: target_speed = minf(target_speed, lerpf(S0[0], S0[1], 0.42)); sprinting = false
	if sprinting: target_speed = S0[2]; sp -= 11.0 * d; _sp_wait = 0.4
	rig.loco_goal = target_speed
	var strafe := lock != null and not sprinting
	if amt > 0.05: _last_dir = wish.normalized()
	var r0 := rotation.y; var v0 := _vel
	if amt <= 0.05 and not strafe: _om = 0.0
	var hop := _buf == "dodge" and sp > 0.0 # the dodge turns him itself
	if strafe:
		if not hop: _steer(lock.global_position - global_position, 620.0, d)
		var ld := global_basis.inverse() * wish; var dir := Vector2(ld.x, ld.z).normalized() if amt > 0.05 else Vector2.ZERO
		if dir != Vector2.ZERO: target_speed = minf(target_speed, rig.natural_speed("walk" if target_speed <= S0[0] else "jog", dir) * 1.06) # nobody backpedals as fast as he runs
		_vel = _vel.lerp(dir * target_speed, 1.0 - exp(-(10.0 if amt > 0.05 else 12.0) * d)); _speed = _vel.length()
	else:
		var diff := 0.0
		if amt > 0.05:
			var ang := absf(wrapf(atan2(wish.x, wish.z) - rotation.y, -PI, PI)); diff = ang; if not hop: _steer(wish, lerpf(420.0, 900.0, clampf(ang / 1.6, 0.0, 1.0)), d)
		var ts := target_speed * (1.0 if diff < 1.2 else 0.45); var s0 := _speed; _speed = move_toward(_speed, ts, (15.0 if ts > _speed else 19.0) * d); _vel = Vector2(_vel.x * exp(-14.0 * d), SoulsCamera.follow(_vel.y, s0, _speed, 14.0, d))
	_yaw_rate = lerpf(_yaw_rate, wrapf(rotation.y - r0, -PI, PI) / maxf(d, 0.001), 1.0 - exp(-8.0 * d))
	var step := (v0 + _vel) * 0.5 # trapezoid: the same path at any frame rate
	_actions(wish, lock)
	return global_basis.orthonormalized() * Vector3(step.x, 0, step.y)
## Consume the buffered intent. Called whenever the current state allows acting.
func _actions(wish: Vector3, lock: Combatant) -> bool:
	if _buf == "": return false
	if _buf == "dodge":
		if sp > 0.0: _take("dodge"); _start_dodge(wish); return true
		_take("dodge"); return false
	if drinking >= 0.0 and drinking < 1.15 or swapping >= 0.0: return false
	if _buf == "interact" and is_instance_valid(interactable) and st == S.FREE: _take("interact"); interactable.call("interact", self); return true
	if _buf == "heal": _take("heal"); _drink(); return true
	if sp <= 0.0:
		if _buf in ["attack", "heavy", "art", "parry"]: _take(_buf); Sfx.play("ui_deny", -10.0)
		return false
	if _take("attack"):
		if _try_crit(): return true
		var c: String = W.light[0]
		if st == S.ROLL or st == S.BACKSTEP: c = W.roll
		elif sprinting or _speed > rig.loco._s[1] * 1.12: c = W.run
		_strike(c, wish, lock); return true
	if _take("heavy"): _start_charge(wish, lock); return true
	if _buf == "parry":
		_take("parry")
		if weapon == "ls" and rig.has(&"ls_parry"): _leave(); st = S.PARRY; rig.play(&"ls_parry", 0.08); spend(8.0); Sfx.play_at("whoosh_light", global_position, -3.0); return true
	if _take("art"):
		if fp >= W.art_cost: fp -= W.art_cost; _art_hits = 0; _strike(W.artc, wish, lock); return true
		Sfx.play("ui_deny", -8.0)
	return false
func _leave() -> void: _interrupt_items(); trace.end(); _trail(false)
func _trail(on: bool) -> void:
	if is_instance_valid(trail): trail.call("start" if on else "stop")
func _to_free(blend := 0.24) -> void: st = S.FREE; combo = 0; trace.end(); _trail(false); rig.stop(blend); rig.root_scale = 1.0; _face = Vector3.ZERO; _drop_burn()
func _drop_burn() -> void:
	if is_instance_valid(burning): burning.queue_free()
	burning = null
func _strike(c: String, wish: Vector3, lock: Combatant, blend := 0.12) -> void:
	var from := (0.067 if weapon == "gs" else 0.034) if st == S.FREE else 0.0; _leave(); st = S.ATTACK; rig.play(StringName(c), blend, 1.0, from); # out of a standing start the first two (still) frames are skipped: the press answers at once
	spend(float(W.mv.get(c, [1, 20, 18])[2])); _drop_burn()
	var aim := _assist(wish, lock); _face = aim; rig.root_scale = 1.0
	if W.artc == c: Sfx.play_at("art_start", global_position)
	if c == "ls_art": burning = Vfx.ignite(wnode, Vector3(0, 0.12, 0), Vector3(0, 0.9, 0), &"oath")
func _assist(wish: Vector3, lock: Combatant) -> Vector3:
	if lock: return lock.global_position - global_position
	var base := wish if wish.length() > 0.1 else global_basis.z; var best := base; var bs := 0.62
	for t: Combatant in Combat.actors:
		if t.team == team or t.dead: continue
		var v := (t.global_position - global_position).slide(Vector3.UP); var L := v.length()
		if L < 4.2 + t.body_radius:
			var a := base.normalized().dot(v / maxf(L, 0.01))
			if a > bs: bs = a; best = v
	return best
func _attack(d: float, wish: Vector3, lock: Combatant) -> void:
	var first_hit: float = rig.m.hit[0][0] if rig.m.get("hit", []).size() > 0 else 0.3
	if rig.time < first_hit * 0.92:
		if lock: _face = lock.global_position - global_position
		turn_to(_face, 760.0, d)
	elif lock: turn_to(lock.global_position - global_position, rig.track_speed(40.0), d)
	var tg := lock if lock else _nearest(3.0) # do not slide through or past the target
	if tg: var gap := (tg.global_position - global_position).slide(Vector3.UP).length() - tg.body_radius - body_radius; rig.root_scale = clampf((gap - (0.05 if weapon == "kt" else 0.25)) / 0.7, 0.05, 1.0)
	if tg and rig.time < first_hit: # he takes the step that is missing: half a one from a stand, a long one out of a roll
		var miss := (tg.global_position - global_position).slide(Vector3.UP).length() - tg.body_radius * 0.8 - float({"ls": 0.95, "gs": 1.25, "kt": 0.75}.get(weapon, 0.95)) - (rig._root_at(first_hit) - rig._root_at(rig.time)).z * rig.root_scale
		if miss > 0.0 and miss < (1.9 if String(rig.clip) == W.roll else 0.55): _step_v = minf(miss / maxf(first_hit - rig.time, 0.05), 6.0 if String(rig.clip) == W.roll else 2.2)
	if tg and rig.clip == &"kt_roll" and tg.rig and tg.rig.ready_ok: # the rising point finds the body and does not slide past its hip
		rig.mods.thrust_at = tg.rig.bone_pos(&"spine_01"); rig.mods.thrust_w = maxf(rig.mods.thrust_w, 0.8 * smoothstep(0.08, 0.2, rig.time) * (1.0 - smoothstep(0.36, 0.5, rig.time)))
	var L: Array = W.light; var ci := L.find(String(rig.clip)); var canc := float(rig.m.get("cancel", rig.length * 0.75))
	if (_buf == "attack" or _buf == "heavy") and rig.time >= float(rig.m.get("combo", [canc, 9])[0]) and sp > 0.0:
		if _take("heavy"): _start_charge(wish, lock); return
		if _try_crit(): _take("attack"); return
		_take("attack"); _strike(L[(ci + 1) % L.size()] if ci >= 0 else L[1 % L.size()], wish, lock, 0.14); return
	if _buf == "dodge" and sp > 0.0 and rig.time >= canc * 0.86: _take("dodge"); _start_dodge(wish); return
	if rig.time >= canc:
		if _actions(wish, lock): return
		if wish.length() > 0.2 or held("guard"): _to_free(0.26); return
	if rig.done(): _to_free(0.2)
func _nearest(r: float) -> Combatant:
	var b: Combatant = null; var bd := r
	for t: Combatant in Combat.actors:
		if t.team != team and not t.dead:
			var L := global_position.distance_to(t.global_position)
			if L < bd: bd = L; b = t
	return b
func _start_charge(wish: Vector3, lock: Combatant) -> void:
	var b := 0.13 if st == S.FREE else (0.3 if weapon == "gs" else 0.18); _leave() # out of a follow-through the long blade needs time to come round
	st = S.CHARGE; charge_t = 0.0; _face = _assist(wish, lock); rig.play(StringName(W.charge), b, 1.0, 0.034 if b < 0.15 else 0.0)
func _charge(d: float, wish: Vector3, lock: Combatant) -> void:
	charge_t += d
	if lock: _face = lock.global_position - global_position
	elif wish.length() > 0.2: _face = wish
	turn_to(_face, 420.0, d)
	if rig.clip == StringName(W.charge) and rig.done() and held("heavy") and charge_t < 1.6: rig.play(StringName(W.hold), 0.05)
	if charge_t > 0.55 and charge_t - d <= 0.55 and held("heavy"): Sfx.play_at("charge_ready", global_position); Vfx.embers(wnode.global_transform * Vector3(0, 0.6, 0), 14, 0.2, Color(1, 0.6, 0.25))
	if _buf == "dodge" and sp > 0.0: _take("dodge"); _start_dodge(wish); return
	if (not held("heavy") or charge_t >= 1.6) and rig.clip != StringName(W.charge) or (rig.clip == StringName(W.charge) and rig.done() and not held("heavy")):
		charge_pow = clampf((charge_t - 0.45) / 0.8, 0.0, 1.0); _strike(W.rel, wish, lock, 0.06)
var charge_pow := 0.0; var _step_v := 0.0
var _dodge_dir := Vector3.ZERO ## the direction held when the button went down: a roll queued during a swing goes there even if the stick is back by then
func _start_dodge(wish: Vector3) -> void:
	if wish.length() <= 0.1: wish = _dodge_dir
	_leave(); _drop_burn(); rig.root_scale = 1.0
	if wish.length() > 0.1:
		st = S.ROLL; _face = wish; var ang := wrapf(atan2(wish.x, wish.z) - rotation.y, -PI, PI); rotation.y += ang; _spin_keep(ang); rig.play(&"roll", 0.19 if weapon == "gs" else 0.14); spend(22.0); Sfx.play_at("roll", global_position); Sfx.play_at("cloth", global_position); if randf() < 0.6: _grunt("player_roll")
	else: st = S.BACKSTEP; rig.play(&"backstep", 0.09); spend(14.0); Sfx.play_at("foley", global_position)
## The actor snaps to the roll direction; the body keeps its old facing and the inertializer unwinds it.
func _spin_keep(ang: float) -> void:
	rig.inert.pre_yaw += -ang; var a := Vector3(_lean.y, 0, _lean.x).rotated(Vector3.UP, -ang); var b := Vector3(_leanv.y, 0, _leanv.x).rotated(Vector3.UP, -ang); _lean = Vector2(a.z, a.x); _leanv = Vector2(b.z, b.x)
func _face_yaw(y: float) -> void: var a := wrapf(y - rotation.y, -PI, PI); rotation.y += a; _spin_keep(a)
func _roll(d: float, wish: Vector3) -> void:
	if st == S.ROLL and rig.time < 0.18 and wish.length() > 0.2: turn_to(wish, 260.0, d)
	var c := float(rig.m.get("cancel", rig.length * 0.8))
	if rig.time >= c * 0.88 and _buf in ["attack", "heavy", "dodge", "art", "parry"]:
		if _actions(wish, Game.cam.lock if Game.cam else null): return
	if rig.time >= c and (wish.length() > 0.2 or held("guard") or _buf != ""):
		if st == S.ROLL and wish.length() > 0.2: _speed = rig.loco._s[1] * 0.9; _vel = Vector2(0, _speed)
		_to_free(0.2); return
	if rig.done(): _to_free(0.22)
func _parry(d: float, lock: Combatant) -> void:
	if lock and rig.time < 0.12: turn_to(lock.global_position - global_position, 600.0, d)
	if rig.time >= float(rig.m.get("cancel", 0.5)) and _buf != "" and _actions(_wish(), lock): return
	if rig.done(): _to_free(0.2)
func _fall(d: float) -> void:
	velocity.x *= 0.99; velocity.z *= 0.99
	if air_time > 0.2: knock = global_basis.z * 1.6
	if is_on_floor():
		var h := _fall_y - global_position.y; Sfx.play_at("land", global_position); Vfx.dust(global_position, 0.6, Vector3.ZERO); st = S.HIT if h > 2.2 else S.FREE
		if h > 2.2: rig.play(&"land", 0.08)
		else: _to_free(0.18); rig.mods.kick_dip(clampf(1.2 + h, 1.2, 3.0))
		if h > 5.5: hp -= (h - 5.5) * 16.0; if hp <= 0.0: _die(null)
	elif global_position.y < -60.0 or air_time > 4.5: hp = 0.0; _die(null)

# ---------- items ----------
func _drink() -> void:
	if drinking >= 0.0 or st != S.FREE: return
	if flasks <= 0: Sfx.play("ui_deny", -8.0); return
	flasks -= 1; drinking = 0.0; guarding = false; rig.replay_upper(&"drink", 0.16)
	if _flask == null: _flask = Arsenal.make("flask"); _lit(_flask); rig.attach(_flask, &"weapon_l")
	_flask.visible = true
	_carry(false)

# ---------- offence ----------
func _on_event(kind: StringName, data: Variant) -> void:
	match kind:
		&"swoosh": Sfx.play_at(W.whoosh, wnode.global_transform * Vector3(0, 0.7, 0)); _trail(true); if randf() < 0.45 or String(rig.clip).contains("_h_") or String(rig.clip).contains("art"): _grunt("player_attack")
		&"hit_on":
			_trail(true)
			if st != S.CRIT: _begin_hit() # a critical is one placed thrust, not a swing
		&"hit_off": trace.end(); _trail(false)
		&"step": _step(1.0 if sprinting else 0.6, int(data))
		&"fx": _fx(String(data.id), data)
func _grunt(k: String) -> void: Sfx.play_at(k, global_position + Vector3.UP * 1.6)
func _step(k: float, foot := 0) -> void:
	var s := surface(); Sfx.play_at("step_" + s, global_position, linear_to_db(k) * 0.5, 1.0); Vfx.footstep(rig.bone_pos(&"ball_l" if foot == 0 else &"ball_r"), StringName(s), k)
	if Settings.using_pad and sprinting: Game.rumble(0.05, 0.0, 0.05)
func surface() -> String:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.5, global_position + Vector3.DOWN * 0.5, 1); var r := get_world_3d().direct_space_state.intersect_ray(q)
	return String((r.collider as Node).get_meta("surface", "stone")) if r else "stone"
func _begin_hit() -> void:
	var c := String(rig.clip); var mv: Array = W.mv.get(c, [1.0, 20, 18]); var h := HitInfo.new(); h.attacker = self; h.damage = W.dmg * float(mv[0]) * damage_scale(); h.poise = float(mv[1]); h.kind = &"slash"
	if c == W.rel: h.damage *= 1.0 + 0.6 * charge_pow; h.poise *= 1.0 + 0.5 * charge_pow; h.heavy = true
	if weapon == "gs" or c == W.artc: h.heavy = true
	if c == W.artc and weapon == "ls": h.kind = &"fire"
	if weapon == "kt": h.burn = 0.25
	h.knockback = 1.2 if h.heavy else 0.5; h.stamina = h.poise; trace.begin(h)
func _fx(id: String, f: Dictionary) -> void:
	var tip := trace.tip()
	match id:
		"slam", "ground", "bite", "impact":
			var g := Vector3(tip.x, global_position.y, tip.z); Vfx.crack(g, 1.1, 0.8, 6.0); Vfx.dust(g, 1.4, global_basis.z); Vfx.shockwave(g, 2.6, 0.35, Color(1, 0.75, 0.5)); Game.shake(0.42, g); Sfx.play_at("slam_player", g); Game.rumble(0.3, 0.9, 0.2)
			if String(rig.clip) == W.artc: var h := HitInfo.make(self, {"damage": W.dmg * 0.9 * damage_scale(), "poise": 60.0, "kind": &"blast", "heavy": true, "knockback": 2.0}); Combat.blast(self, g, 2.7, 1.6, h, 0.0, trace.done) # whoever the blade itself has cut is not hit twice
		"ignite": if rig.clip == &"ls_art": Sfx.play_at("blade_ignite", global_position); Vfx.flash(tip, Color(1, 0.5, 0.15), 6.0, 5.0, 0.3)
		"stomp": Sfx.play_at("step_heavy", global_position); Vfx.dust(rig.bone_pos(&"ball_l"), 0.5, global_basis.z); Game.shake(0.12)
		"dust": Vfx.dust(global_position, 0.45, -global_basis.z if rig.clip == &"roll" else global_basis.z)
		"dust_big": Vfx.dust(rig.bone_pos(&"pelvis").slide(Vector3.UP) + Vector3.UP * global_position.y, 1.2, Vector3.ZERO); Sfx.play_at("death_fall", global_position); Game.shake(0.2)
		"twist": Sfx.play_at("hit_bone" if _crit_surface() == &"bone" else "hit_flesh", tip, -8.0); Game.rumble(0.3, 0.5, 0.12)
		"kick": Sfx.play_at("hit_armour", global_position + global_basis.z * 0.8 + Vector3.UP, -6.0); Vfx.dust(global_position, 0.4, global_basis.z); Game.shake(0.18); Game.rumble(0.2, 0.7, 0.1)
		"tear_out": Sfx.play_at("riposte", tip, -6.0); if is_instance_valid(_crit_target): Vfx.impact(HitInfo.make(self, {"kind": &"thrust", "point": _crit_target.lock_point(), "normal": -global_basis.z, "dir": -global_basis.z}), HitInfo.Result.HIT, _crit_surface())
		"flick", "chiburi": Sfx.play_at("whoosh_katana", tip, -6.0)
		"rip": Sfx.play_at("slam_player", tip, -4.0, 1.12); Vfx.dust(Vector3(tip.x, global_position.y, tip.z), 0.7, -global_basis.z)
		"still": Sfx.play_at("cloth", global_position); Sfx.play_at("sheathe", global_position, -8.0, 1.1)
		"clench", "knees": Sfx.play_at("foley", global_position)
		"body_fall": Sfx.play_at("death_fall", global_position)
		"iai", "dash": Sfx.play_at("iai", global_position); Vfx.screen(&"radial", 0.5, 0.25)
		"step": _step(float(f.get("k", 0.8)))
func _on_trace(t: Combatant, res: int, h: HitInfo) -> void:
	var stop: float = W.stop
	match res:
		HitInfo.Result.HIT:
			if h.heavy: stop *= 1.45
			Game.hitstop(self, t, stop); Game.shake(0.16 if not h.heavy else 0.32); Game.cam.punch(h.dir, 2.2 if not h.heavy else 4.5); Game.rumble(0.25, 0.5 if h.heavy else 0.25, 0.1); Events.enemy_damaged.emit(t, h.damage, h.crit); fp = minf(max_fp, fp + 1.5)
		HitInfo.Result.BLOCKED: Game.hitstop(self, t, 0.07); Game.shake(0.2); Game.cam.punch(-h.dir, 2.0)
		HitInfo.Result.IGNORED: pass
func _on_pose() -> void:
	_carry_step(rig.real_d)
	if trace: trace.step()
func _on_clip_done(_c: StringName) -> void: pass

# ---------- criticals ----------
func _try_crit() -> bool:
	for t: Combatant in Combat.actors:
		if t.team == team or t.dead or not t.has_method("crit_open"): continue
		var v := (t.global_position - global_position).slide(Vector3.UP); var L := v.length(); var reach := 1.7 + t.body_radius
		if L > reach or v.normalized().dot(global_basis.z) < 0.35 and (Game.cam == null or Game.cam.lock != t): continue
		var kind := ""; var front := t.global_basis.z.dot(-v.normalized())
		if t.call("crit_open") and front > 0.2: kind = "riposte"
		elif front < -0.55 and t.call("backstab_open"): kind = "backstab"
		if kind != "": _begin_crit(t, kind); return true
	return false
func _begin_crit(t: Combatant, kind: String) -> void:
	_leave(); st = S.CRIT; _crit_target = t; _crit_kind = kind; var dir := (t.global_position - global_position).slide(Vector3.UP).normalized(); _face_yaw(atan2(dir.x, dir.z)); invulnerable = true
	var gap: float = t.call("begin_crit", self, kind); _crit_pos = t.global_position - dir * gap; rig.play(StringName(kind), 0.12); rig.root_scale = 0.0 if not t.hurt_radius > 1.6 else 1.0; _crit_hits = 0; Sfx.play_at("whoosh_light", global_position); Game.cam.fov_kick = -7.0
var _crit_pos := Vector3.ZERO; var _crit_hits := 0
func _crit(d: float) -> void:
	var to := (_crit_pos - global_position).slide(Vector3.UP); global_position += to * (1.0 - exp(-16.0 * d))
	if is_instance_valid(_crit_target) and _crit_target.rig: # the blade goes through the ribs, not past them
		var out := 1.2 if _crit_kind == "riposte" else 1.1; rig.mods.thrust_at = _crit_target.rig.bone_pos(&"spine_02").lerp(_crit_target.rig.bone_pos(&"spine_03"), 0.7) if _crit_target.hurt_radius < 1.6 else _crit_target.lock_point(); rig.mods.thrust_w = smoothstep(0.16, 0.33, rig.time) * (1.0 - smoothstep(out - 0.06, out + 0.16, rig.time))
	var hits: Array = rig.m.get("hit", [[0.55, 0.6]]); var ht: float = hits[0][0]
	if _crit_hits == 0 and rig.time >= ht:
		_crit_hits = 1; var h := HitInfo.make(self, {"damage": W.dmg * (3.1 if _crit_kind == "riposte" else 2.7) * damage_scale(), "poise": 0.0, "crit": true, "heavy": true, "kind": &"thrust", "point": _crit_target.lock_point(), "normal": -global_basis.z, "dir": global_basis.z})
		_crit_target.call("crit_damage", h); Sfx.play_at("riposte", global_position); Sfx.play("critical"); Vfx.impact(h, HitInfo.Result.HIT, _crit_surface()); Game.hitstop(self, _crit_target, 0.14); Game.shake(0.5); Game.rumble(0.6, 1.0, 0.25); Events.enemy_damaged.emit(_crit_target, h.damage, true); fp = minf(max_fp, fp + 12.0)
	if rig.time >= float(rig.m.get("cancel", rig.length)) or rig.done(): invulnerable = false; _to_free(0.25); _recover = 0.25

# ---------- defence ----------
## What he holds up is hit first: the shield, or the blade held across him. So a blow ends there and not in his chest.
func hurt_segments() -> Array[PackedVector3Array]:
	var o := super(); var up := guarding and st == S.FREE and _guard_t > 0.1 or st == S.PARRY and rig.win("parry")
	if not up or o.is_empty(): return o
	o = o.duplicate()
	if W.shield != "" and _sh_arm and shield.is_inside_tree(): var x := shield.global_transform; o.append(PackedVector3Array([x * Vector3(0, -0.24, 0), x * Vector3(0, 0.2, 0), Vector3(0.17, 0, 0)]))
	elif trace: var x := wnode.global_transform; o.append(PackedVector3Array([x * Vector3(0, 0.1, 0), x * (trace.b * 0.8), Vector3(0.05, 0, 0)]))
	return o
## The shield arm follows the blade that comes at it for a third of a second.
var _meet := -1.0
func _meet_blade(h: HitInfo) -> void:
	if W.shield == "" or not _sh_arm or not shield.is_inside_tree() or h.kind in [&"fire", &"blast", &"spectral"]: return
	var tr: Variant = h.attacker.get("trace") if is_instance_valid(h.attacker) else null; var c := shield.global_position; var p := h.point
	if tr is WeaponTrace: var x: Transform3D = (tr as WeaponTrace).node.global_transform; p = Geometry3D.get_closest_point_to_segment(c, x * (tr as WeaponTrace).a, x * (tr as WeaponTrace).b)
	if p.distance_to(c) > 0.9: return
	h.point = p; rig.mods.meet_from = _sh_goal.origin; rig.mods.meet_at = p + (p - c).normalized() * -0.05; _meet = 0.0
func filter_hit(h: HitInfo) -> int:
	if st == S.CRIT: return HitInfo.Result.IGNORED
	var facing := global_basis.z.dot(-h.dir.slide(Vector3.UP).normalized())
	if h.attacker and is_instance_valid(h.attacker): facing = maxf(facing, global_basis.z.dot((h.attacker.global_position - global_position).slide(Vector3.UP).normalized()))
	if st == S.PARRY and rig.win("parry") and facing > 0.2 and h.parryable: _parried(h); return HitInfo.Result.PARRIED
	if guarding and st == S.FREE and facing > 0.15 and h.blockable:
		if weapon == "kt" and _guard_t < 0.2 and h.parryable: _deflect(h); return HitInfo.Result.PARRIED
		sp -= h.stamina * float(W.block_st); _sp_wait = 0.6; hp = maxf(1.0 if hp > 1.0 else 0.0, hp - h.damage * (1.0 - float(W.block))); Events.player_stats_changed.emit()
		if sp <= 0.0: sp = 0.0; _guard_break(h); return HitInfo.Result.GUARD_BROKEN
		rig.replay_upper(StringName(W.guard_hit), 0.05); _guard_ret = 0.32; _meet_blade(h); knock += h.dir.slide(Vector3.UP).normalized() * (1.3 + 0.7 * h.knockback); Sfx.play_at("block_shield" if weapon == "ls" else "block_metal", h.point); Vfx.impact(h, HitInfo.Result.BLOCKED, &"armour"); Game.shake(0.28 if h.heavy else 0.16); Game.rumble(0.3, 0.4, 0.12)
		rig.mods.kick_dip(1.1 if h.heavy else 0.7)
		return HitInfo.Result.BLOCKED
	return HitInfo.Result.HIT
var _guard_ret := 0.0
func _parried(h: HitInfo) -> void:
	_meet_blade(h)
	Sfx.play_at("parry", h.point); Vfx.impact(h, HitInfo.Result.PARRIED, &"armour"); Vfx.flash(h.point, Color(1, 0.85, 0.6), 9.0, 7.0, 0.18); Game.hitstop(self, h.attacker, 0.12); Game.slowmo(0.35, 0.22); Game.shake(0.35); Game.cam.fov_kick = -4.0; Game.rumble(0.8, 0.8, 0.18); fp = minf(max_fp, fp + 8.0)
	if h.attacker and h.attacker.has_method("on_parried"): h.attacker.call_deferred("on_parried", self)
func _deflect(h: HitInfo) -> void:
	Sfx.play_at("deflect", h.point); Vfx.impact(h, HitInfo.Result.PARRIED, &"armour"); Game.hitstop(self, h.attacker, 0.07); Game.shake(0.22); knock += h.dir.slide(Vector3.UP).normalized() * 1.6; rig.replay_upper(StringName(W.guard_hit), 0.04); fp = minf(max_fp, fp + 4.0); sp = minf(max_st, sp + 8.0)
	_guard_ret = 0.26
	if h.attacker and h.attacker.has_method("on_deflected"): h.attacker.call_deferred("on_deflected", self)
func _guard_break(h: HitInfo) -> void: _leave(); st = S.HIT; rig.play(&"guard_break", 0.07); Sfx.play_at("guard_break", h.point); Vfx.impact(h, HitInfo.Result.GUARD_BROKEN, &"armour"); Game.shake(0.5); _sp_wait = 1.4
func on_hit(h: HitInfo, broke: bool) -> void:
	Events.player_damaged.emit(h.damage); Events.player_stats_changed.emit(); Sfx.play_at("hit_flesh" if h.kind != &"fire" else "fire_impact", h.point); _grunt("player_hurt"); Vfx.impact(h, HitInfo.Result.HIT, &"flesh"); Vfx.hit_flash(rig, Color(1, 0.35, 0.2), 0.14)
	Vfx.screen(&"hurt", clampf(h.damage / max_hp * 1.6, 0.25, 1.0), 0.5); Game.shake(0.55 if h.heavy else 0.32); Game.cam.punch(h.dir, 5.0 if h.heavy else 2.5); Game.rumble(0.6, 1.0 if h.heavy else 0.5, 0.2)
	var ld := global_basis.inverse() * h.dir; rig.mods.flinch(Vector3(ld.z, 0, -ld.x).normalized(), 7.0 if h.heavy else 4.5)
	if not broke and not h.launch or hyper > 0.5 and not h.launch: return
	_leave(); _drop_burn(); rig.root_scale = 1.0; _face = Vector3.ZERO
	if h.launch: st = S.DOWN; _face_yaw(atan2(-h.dir.x, -h.dir.z)); rig.play(&"knockdown", 0.1); knock = h.dir.slide(Vector3.UP).normalized() * h.knockback * 1.5; Sfx.play_at("land", global_position)
	else:
		st = S.HIT; knock = h.dir.slide(Vector3.UP).normalized() * h.knockback * 2.2
		var turn := wrapf(atan2(-h.dir.x, -h.dir.z) - rotation.y, -PI, PI) if h.dir.length() > 0.1 else 0.0
		if h.heavy and absf(turn) < 1.9: _face_yaw(rotation.y + turn); rig.play(&"stagger", 0.09)
		elif h.heavy: rig.play(&"hit_b", 0.09); rig.root_scale = 1.7; rig.speed = 0.72 # struck from behind he is thrown forward, not spun round
		else: var a := atan2(-ld.x, -ld.z); rig.play(&"hit_f" if absf(a) < 0.8 else (&"hit_b" if absf(a) > 2.35 else (&"hit_l" if a > 0 else &"hit_r")), 0.07)
func _hurt_state(_d: float, wish: Vector3) -> void:
	if st == S.DOWN:
		if rig.clip == &"knockdown" and rig.done(): rig.play(&"getup", 0.18); invulnerable = true
		elif rig.clip == &"getup" and (rig.time >= float(rig.m.get("cancel", rig.length * 0.85)) and _buf != "" or rig.done()): invulnerable = false; _recover = 0.35; if not _actions(wish, null): _to_free(0.22)
		return
	var c := float(rig.m.get("cancel", rig.length * (0.72 if rig.clip != &"guard_break" else 0.95)))
	if rig.time >= c and (_buf == "dodge" and sp > 0.0): _take("dodge"); _start_dodge(wish); return
	if rig.done() or rig.time >= c and wish.length() > 0.2: _recover = 0.2; _to_free(0.22)
func on_death(h: HitInfo) -> void:
	if h: Sfx.play_at("hit_flesh", h.point); Vfx.impact(h, HitInfo.Result.HIT, &"flesh")
	_die(h)
func _die(h: HitInfo) -> void:
	if st == S.DEAD: return
	dead = true; hp = 0.0; _leave(); _drop_burn(); st = S.DEAD; knock = h.dir.slide(Vector3.UP).normalized() * 1.5 if h else Vector3.ZERO
	var back: bool = h != null and global_basis.z.dot(h.dir) < 0.0; rig.play(&"death_b" if back else &"death_f", 0.12); _grunt("player_death"); Vfx.screen(&"hurt", 1.0, 1.2); Game.slowmo(0.35, 0.6); Events.player_stats_changed.emit(); Events.player_died.emit()
## Back to life at a transform (respawn, cutscene end).
func revive(x: Transform3D) -> void:
	dead = false; invulnerable = false; st = S.FREE; global_transform = x.orthonormalized(); velocity = Vector3.ZERO; knock = Vector3.ZERO; _vel = Vector2.ZERO; _speed = 0.0; _buf = ""; drinking = -1.0; swapping = -1.0; _heal_left = 0.0; air_time = 0.0; guarding = false
	rig.clip = &""; rig.m = {}; rig.speed = 1.0; rig.root_scale = 1.0; rig.upper(&"", 0.0); rig.reset_blend(); trace.end(); apply_stats(true); _pp = global_position
## Scripted clip for cutscenes / interactions; awaitable. Control returns to FREE unless hold.
func script_clip(c: StringName, blend := 0.2, hold := false) -> void:
	_leave(); st = S.SCRIPT; rig.root_scale = 1.0; _vel = Vector2.ZERO
	if not rig.play(c, blend): await get_tree().create_timer(0.6).timeout
	else:
		while is_inside_tree() and rig.clip == c and not rig.done(): await get_tree().process_frame
	if not hold and st == S.SCRIPT: _to_free(0.25)
## What the victim of a critical is made of: bones splinter, they do not bleed.
func _crit_surface() -> StringName:
	var v: Variant = _crit_target.get("surface") if is_instance_valid(_crit_target) else null
	return v if v is StringName else &"flesh"
