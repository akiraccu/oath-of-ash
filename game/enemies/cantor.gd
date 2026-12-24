extends Enemy
## Ash Cantor: changes the rhythm. Floats out of reach, sends a homing knot of ash, calls eruptions under your feet, and is somewhere else when you get close.
## Weak once caught: he needs a breath after every blink.
const VIOLET := Color(0.72, 0.5, 1.0); const EMBER := Color(1.0, 0.5, 0.18)
var _press := 0.0; var _blink_cd := 0.0; var _phase := 0; var _to_pos := Vector3.ZERO; var _from_pos := Vector3.ZERO; var _marks: Array = []; var _lamp: OmniLight3D; var _lamp_to := 1.1; var _muzzle: Node3D; var _staff: Shards; var _murmur := 4.0; var _homing := false; var _burnt := false; var _gy := 0.0
func _ready() -> void:
	float_mode = true; super()
	_muzzle = Node3D.new(); weapon_node.add_child(_muzzle); _muzzle.position = Vector3(0.06, 0.67, 0.03); _lamp = OmniLight3D.new(); _lamp.light_color = EMBER; _lamp.omni_range = 6.0; _lamp.light_energy = 1.1; _lamp.shadow_enabled = false; _muzzle.add_child(_lamp); _gy = home.origin.y
func loco_set() -> Dictionary: return {"idle": "idle", "walk_f": "move", "jog_f": "move", "sprint": "move"}
func _process(d: float) -> void:
	super(d)
	if _gone: return
	d = minf(d, 0.05); _blink_cd -= d; _murmur -= d; _lamp.light_energy = lerpf(_lamp.light_energy, _lamp_to * (0.85 + 0.15 * sin(Vfx.now * 9.0)), 1.0 - exp(-7.0 * d)); _tick_marks(d)
	if _murmur <= 0.0 and not dead: _murmur = randf_range(7.0, 13.0); if ai in [A.IDLE, A.PATROL, A.CIRCLE] and dist() < 26.0: _shout("necro_voice", -5.0)
## Drifts: forward he leans into the flight clip, sideways and back the whole body tilts.
func _feet(d: float) -> void:
	var f := maxf(0.0, _vel.y); rig.loco_vel = Vector2(0, f) if f > 0.25 else Vector2.ZERO; rig.loco_hint = Vector2(0, 1) if _want.y > 0.5 else Vector2.ZERO
	var w := Vector2(clampf(-_vel.x * 0.09, -0.16, 0.16), clampf(minf(_vel.y, 0.0) * 0.09, -0.16, 0.0)); rig.mods.lean = rig.mods.lean.lerp(w, 1.0 - exp(-4.0 * d))
func _travel(mv: Vector3, extra: Vector3, d: float) -> void: # hovers over the ground, never leaves the ledge he guards
	var h := (mv + extra * d).slide(Vector3.UP); var L := h.length()
	if L > 0.0005 and not _floor_at(global_position + h / L * (body_radius * 0.7 + L), 1.3): mv = Vector3(0, mv.y, 0); extra = Vector3.ZERO; knock = Vector3.ZERO; _vel = Vector2.ZERO
	var r := _ray(global_position + Vector3.UP * 0.9, global_position + Vector3.DOWN * 3.0); if r: _gy = (r.position as Vector3).y
	extra.y = clampf((_gy - global_position.y) * 7.0, -4.0, 4.0); move_actor(mv, extra, d)
func can_reach() -> bool: return absf(target.global_position.y - global_position.y) < 9.0
## His sermon belongs to this yard: whoever has left it, or stands on the steps, hears no more of him.
const PARISH := 18.0
func _too_far() -> bool: return target.global_position.distance_to(home.origin) > maxf(PARISH, leash + 3.0) or (target.global_position.y > home.origin.y + 1.6 and target.global_position.z < home.origin.z - 8.0)
func _hush() -> void: ## what is still in the air falls to ash
	_marks = _marks.filter(func(m: Dictionary) -> bool: return m.pos != null)
	for q: Node in get_tree().get_nodes_in_group("bolts"): if q.get("from") == self and q.has_method("_end"): q.call("_end", Vector3.UP)
func _taste(a: Dictionary, L: float) -> float:
	if _too_far(): return 0.0
	match String(a.c):
		"swipe": return 0.0 if absf(target.global_position.y - global_position.y) > 1.2 else 1.4
		"cast": return 3.0 if target.drinking >= 0.0 else (0.6 if L < 4.5 else 1.0)
		"cast_rain": return 0.0 if _others_rain() else (1.6 if target.guarding else 1.0)
	return 1.0
func _others_rain() -> bool:
	for e in tokens: if e != self and is_instance_valid(e) and e.kind == "cantor" and e.atk.get("c", "") == "cast_rain": return true
	return false
func _watch(L: float, d: float) -> void:
	_press = _press + d if L < 3.4 else maxf(0.0, _press - d * 0.5)
	if _press > 0.5 and _blink_cd <= 0.0: _blink()
func _chase(d: float) -> Vector3: _watch(dist(), d); return Vector3.ZERO if ai != A.CHASE else super(d)
func _recovered() -> void:
	if _blink_cd <= 0.0 and dist() < 5.0: _blink()
	else: super()
func _begin_attack(a: Dictionary, blend := 0.2) -> void: super(a, blend); _press = 0.0
func _end_attack() -> void: # strike him in the middle of the rite and the ground stays shut where it has not begun to glow
	_marks = _marks.filter(func(m: Dictionary) -> bool: return m.pos != null); super(); _lamp_to = 1.1; _lamp.light_color = EMBER

# ---------- magic ----------
func fx(f: Dictionary) -> void:
	match String(f.id):
		"gather":
			_lamp.light_color = VIOLET; _lamp_to = 3.6; eyes(2.2, 0.7); Sfx.play_at("necro_cast", _muzzle.global_position, 3.0)
			for i in 5: later(i * 0.12, func() -> void: if ai == A.ATTACK: Vfx.ash_orbs(_muzzle.global_position + Vector3(randfn(0, 0.7), randf_range(-0.9, 0.4), randfn(0, 0.7)), _muzzle, 3, VIOLET))
		"bolt": if ai == A.ATTACK and atk.c == "cast": _loose()
		"rain_call":
			if ai == A.ATTACK: _lamp.light_color = EMBER; _lamp_to = 5.0; Sfx.play_at("necro_voice", global_position + Vector3.UP * 2.0, 4.0, 0.85); Vfx.column(global_position, 0.55, 6.0, 1.0, EMBER, 1.6); Vfx.embers(_muzzle.global_position, 26, 0.6, EMBER); _call_rain()
		"rain_fall": Game.shake(0.12, global_position)
		"ash_out": _ash_burst(global_position + Vector3.UP * 1.1); Sfx.play_at("necro_vanish", global_position + Vector3.UP)
		"ash_in": _ash_burst(global_position + Vector3.UP * 1.1); Sfx.play_at("necro_vanish", global_position + Vector3.UP, 0.0, 1.12)
		"ash_rise": Vfx.embers(rig.bone_pos(&"spine_02"), 30, 0.8, EMBER)
		"let_go": if ai == A.DEAD: _drop_staff()
		"body_fall":
			if ai == A.DEAD: Sfx.play_at("cloth", global_position, 4.0); Vfx.dust(rig.bone_pos(&"spine_02"), 0.8, Vector3.ZERO)
			else: super.fx(f)
		"staff_fall", "ash_dissolve", "toes_drag": pass
		_: super.fx(f)
func _loose() -> void:
	var m := _muzzle.global_position; var to := (target.global_position + Vector3.UP * 1.1 - m) if target else global_basis.z; var n := 3 if hp < max_hp * 0.5 or dist() > 13.0 and randf() < 0.35 else 1; eyes(1.0, 0.5); _lamp_to = 1.1
	Vfx.flash(m, VIOLET, 3.0, 5.0, 0.25); Vfx.embers(m, 14, 0.3, VIOLET)
	for i in n: later(i * 0.2, func() -> void: if not dead: AshBolt.fire(self, get_parent(), _muzzle.global_position, to.normalized().rotated(Vector3.UP, [0.0, 0.38, -0.38][i]) + Vector3.UP * 0.12, _spell("cast", &"spectral"), target); Sfx.play_at("sword_launch", _muzzle.global_position, -3.0, 1.35))
func _spell(c: String, k: StringName) -> HitInfo:
	var a := attack_named(c); return HitInfo.make(self, {"damage": a.dmg, "poise": a.poise, "stamina": a.st, "kind": k, "knockback": 1.1})
## First under your feet, the next ones where you are running to. The ground glows for a full second before it opens.
const MARK_R := 1.3
func _call_rain() -> void: _burnt = false; var n := 7 if hp < max_hp * 0.5 else 5; for i in n: _marks.append({"wait": 0.21 * i, "i": i, "pos": null, "t": 0.0})
func _tick_marks(d: float) -> void:
	for k in range(_marks.size() - 1, -1, -1):
		var m: Dictionary = _marks[k]
		if dead: _marks.remove_at(k); continue
		if m.pos == null:
			m.wait -= d
			if m.wait > 0.0: continue
			if target == null or target.dead: _marks.remove_at(k); continue
			var a := randf() * TAU; var o := Vector3(cos(a), 0, sin(a)) * (0.0 if m.i == 0 else randf_range(0.2, 1.5)); var p := target.global_position + target.velocity.slide(Vector3.UP).limit_length(5.0) * (0.0 if m.i == 0 else 0.55) + o; var y := Vfx.floor_y(p + Vector3.UP * 0.8, 5.0)
			if y < -9000.0: _marks.remove_at(k); continue
			m.pos = Vector3(p.x, y, p.z); m.t = 0.98; Vfx.telegraph(m.pos, MARK_R, 0.98); continue
		m.t -= d
		if m.t > 0.0: continue
		_marks.remove_at(k); Vfx.eruption(m.pos, 1.15); Vfx.crack(m.pos, MARK_R, 0.7, 5.0); Sfx.play_at("fissure_erupt", m.pos); Sfx.play_at("necro_impact", m.pos, -6.0); Game.shake(0.22, m.pos)
		if Vfx.now < mercy or _burnt: continue # one flame of a rite burns him, the others only frighten
		var had := target.hp if target else 0.0
		for v: Combatant in Combat.blast(self, m.pos, MARK_R - 0.2, 2.0, _spell("cast_rain", &"blast")): if v == target and v.hp < had: _burnt = true; mercy = Vfx.now + 0.8; Game.hitstop(self, v, 0.05)

# ---------- blink ----------
func _ash_burst(p: Vector3) -> void: Vfx.dust(global_position, 0.8, Vector3.ZERO); Vfx.embers(p, 26, 0.9, VIOLET); Vfx.embers(p, 12, 0.7, EMBER); Vfx.flash(p, VIOLET, 2.0, 4.0, 0.22)
func _blink() -> void:
	var p := _landing()
	if p == Vector3.INF: _blink_cd = 1.0; return
	_to_pos = p; _from_pos = global_position; _press = 0.0; _blink_cd = randf_range(5.5, 7.5); _homing = false; _to(A.SPECIAL); _phase = 0; rig.root_scale = 1.0; rig.play(&"blink_out", 0.1)
## Nobody left to preach to: he steps back to his pulpit the way he left it.
func _return(d: float) -> Vector3:
	if t < 0.6: if t - d <= 0.0: _hush()
	if t < 0.6: return _go(Vector3.ZERO, 0.0, d)
	if (home.origin - global_position).length() < 1.2: return super(d)
	_to_pos = home.origin; _from_pos = global_position; _blink_cd = 3.0; _homing = true; _to(A.SPECIAL); _phase = 0; rig.root_scale = 1.0; rig.play(&"blink_out", 0.1); return Vector3.ZERO
func _landing() -> Vector3:
	var best := Vector3.INF; var bs := -INF; var c := target.global_position if target else global_position
	for i in 16:
		var a := TAU * i / 16.0 + randf() * 0.3; var R := randf_range(6.5, 9.5); var p := c + Vector3(sin(a), 0, cos(a)) * R; var y := Vfx.floor_y(p + Vector3.UP * 1.2, 3.5)
		if y < -9000.0 or absf(y - c.y) > 2.6 and absf(y - global_position.y) > 0.6: continue
		p.y = y
		if p.distance_to(home.origin) > leash * 0.7 or not _ray(p + Vector3.UP * 1.5, c + Vector3.UP * 1.3).is_empty(): continue
		var ok := true
		for q: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.FORWARD, Vector3.BACK]: if not _ray(p + Vector3.UP * 0.9, p + Vector3.UP * 0.9 + q * 0.8).is_empty() or not _floor_at(p + q * 0.8, 0.9): ok = false; break
		if not ok: continue
		var s := randf() * 2.0 + minf(p.distance_to(global_position), 9.0) * 0.25 - absf(y - global_position.y) * 0.5
		if s > bs: bs = s; best = p
	return best
func special(d: float) -> Vector3:
	match _phase:
		0:
			if rig.time > 0.36 and rig.visible: rig.visible = false; invulnerable = true; collision_layer = 0
			if rig.done(): _phase = 1; t = 0.0
		1:
			var k := clampf(t / 0.42, 0.0, 1.0); var p := _from_pos.lerp(_to_pos, k * k * (3.0 - 2.0 * k)) + Vector3.UP * (1.1 + 0.5 * sin(k * PI)); Vfx.embers(p, 4, 0.35, VIOLET if randf() < 0.6 else EMBER) # a thread of ash shows where he goes
			if k >= 1.0:
				global_position = _to_pos; _gy = _to_pos.y; _step = _to_pos; reset_physics_interpolation(); rotation.y = home.basis.get_euler().y if _homing else (atan2(target.global_position.x - _to_pos.x, target.global_position.z - _to_pos.z) if target else rotation.y)
				rig.visible = true; invulnerable = false; collision_layer = 4; rig.play(&"blink_in", 0.0); rig.reset_blend(); _phase = 2
		2:
			if not _homing: _face(200.0, d)
			if rig.past("cancel") and _homing: _homing = false; hp = max_hp; on_fire = 0.0; rig.stop(0.28); _to(A.PATROL if patrol.size() > 1 else A.IDLE)
			elif rig.past("cancel"): rig.stop(0.28); _cd = randf_range(0.15, 0.5); _to(A.CIRCLE); _mode = M.HOLD; _mode_t = 0.6
	return Vector3.ZERO
func _break(h: HitInfo) -> void: _reel(StringName(D.clips.stagger) if h.heavy else &"hit", h, h.heavy)
func on_hit(h: HitInfo, broke: bool) -> void:
	super(h, broke); _press += 0.5
	if broke and ai == A.SPECIAL and _phase == 2: _break(h)

# ---------- death: the borrowed body burns ----------
func _perish(_h: HitInfo) -> void:
	rig.visible = true; rig.play(&"death", 0.12); Sfx.play_at("necro_death", global_position + Vector3.UP); _marks.clear(); _lamp_to = 3.0; later(0.75, _burn_up)
func _burn_up() -> void: _drop_staff(); Vfx.dissolve(rig, 1.9, Color(1.0, 0.45, 0.15)); Vfx.column(global_position, 0.45, 3.2, 1.6, EMBER, 1.2); _lamp_to = 0.0; later(2.1, _vanish)
func _drop_staff() -> void:
	if is_instance_valid(_staff): return
	_lamp_to = 0.0; _staff = Shards.new(); _staff.top_level = true; get_parent().add_child(_staff); _staff.global_transform = Transform3D(); _staff.life = 6.0; _staff.drop(weapon_node, -global_basis.z, 0.5, Vector3.ZERO, Vector3.INF, "block_wood"); eyes(0.0, 2.5)
func _blade_out(from_behind: bool) -> void:
	if not _crit_dead: super(from_behind); return
	_to(A.DEAD); collision_layer = 0; collision_mask = 1; Sfx.play_at("necro_death", global_position + Vector3.UP); _burn_up(); _finish() # clip goes on: he falls as ash
func reset() -> void:
	if persistent_dead and dead: return
	_marks.clear(); if is_instance_valid(_staff): _staff.queue_free()
	_staff = null; _press = 0.0; _blink_cd = 0.0; _phase = 0; _homing = false; _lamp_to = 1.1; _lamp.light_color = EMBER; rig.mods.lean = Vector2.ZERO; _gy = home.origin.y; super()
func _exit_tree() -> void:
	if is_instance_valid(_staff): _staff.queue_free()
	super()
