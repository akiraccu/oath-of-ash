extends Enemy
## Cursed Vigilant: a duel. Measures distance, holds his thrust until you flinch, varies the last blow of the combo, kicks turtles and punishes flasks.
## A broken stance drops him on one knee: open for a riposte.
var _flask := false; var _shut := 0.0; var _near := 0.0; var _greed := 0; var _pole: Shards
func _taste(a: Dictionary, L: float) -> float:
	var k := 1.0; var turtle := _shut > 0.9
	match String(a.c):
		"a_sweep": k = 1.7 if angle_to_target() > 55.0 else (1.3 if target.st in [Player.S.ROLL, Player.S.BACKSTEP] else 1.0)
		"a_thrust": k = 4.0 if target.drinking >= 0.0 else (1.5 if L > 3.0 else 0.8)
		"a_combo": k = 0.6 if turtle else (1.5 if hp < max_hp * 0.55 else 1.0)
		"a_slam": k = 2.4 if turtle else 0.9
		"a_butt": k = 3.0 if turtle else 1.0
	return k
func _process(d: float) -> void:
	if target: _shut = _shut + d if target.guarding else maxf(0.0, _shut - d * 2.0)
	super(d)
func _watch(L: float, d: float) -> void:
	_near = _near + d if L < 1.7 else maxf(0.0, _near - d)
	if _near > 0.55: _cd = minf(_cd, 0.0) # hugging a halberdier is a plan; he knows it
	var sip := target.drinking >= 0.0
	if sip and not _flask and L < 5.4: _cd = 0.0; if L > 4.2: _mode = M.IN; _mode_t = 1.0
	_flask = sip
func _chase(d: float) -> Vector3:
	if target and target.drinking >= 0.0 and _cd > 0.0 and dist() < 6.0: _cd = 0.0
	return super(d)
func _begin_attack(a: Dictionary, blend := 0.18) -> void:
	if a.c == "a_thrust" and target and target.drinking >= 0.0: a = a.duplicate(); a["from"] = 0.42; a["hold"] = [0.92, 0.0, 0.0]; blend = 0.24 # no games: straight at the flask
	super(a, blend); _near = 0.0; _greed = 0
func _pick_mode(L: float, n: Vector3) -> void:
	super(L, n); if _mode == M.HOLD: _mode_t *= 0.7
func _break(h: HitInfo) -> void:
	_reel(&"stagger", h, true); _open_t = 1.25; _cd = 0.4; Sfx.play_at("guard_break", h.point, -4.0, 0.8); Vfx.flash(h.point, Color(1.0, 0.7, 0.4), 3.0, 4.0, 0.2); eyes(0.25, 0.1); later(1.1, func() -> void: if not dead: eyes(1.0, 0.4))
func on_hit(h: HitInfo, broke: bool) -> void:
	super(h, broke)
	if broke or dead: _greed = 0; return
	_greed += 1
	if ai in [A.CIRCLE, A.CHASE]:
		if h.heavy: _reel(&"hit", h, false) # a heavy blow is felt, a light one is not
		else: _cd = minf(_cd, 0.12) # a light one is answered
	elif ai == A.ATTACK and _greed >= 3 and _spent() and dist() < 1.5 and angle_to_target() < 60.0: _begin_attack(attack_named("a_butt"), 0.2) # two cuts are yours, the third costs you a boot
func _spent() -> bool: var w: Array = rig.m.get("hit", []); return w.size() > 0 and rig.time > float(w[-1][1]) + 0.3 ## the blow is over, he only recovers

# ---------- death: on his feet, then to his knees, leaning on the pole ----------
func _perish(_h: HitInfo) -> void:
	rig.play(&"death", 0.12); _shout("vigil_hurt", 2.0); later(0.9, func() -> void: Sfx.play_at("armour_fall", global_position)); later(2.0, func() -> void: eyes(0.0, 1.0)); later(3.7, _go_to_ash)
func _die_down() -> void: rig.scrub = -1.0; _to(A.DEAD); collision_layer = 0; collision_mask = 1; Sfx.play_at("armour_fall", global_position, -4.0); eyes(0.0, 1.0); later(0.9, _go_to_ash); _finish()
func _go_to_ash() -> void: # nothing holds the pole any more: it topples out of the ash
	_pole = Shards.new(); _pole.top_level = true; get_parent().add_child(_pole); _pole.global_transform = Transform3D(); _pole.life = 7.0
	_pole.drop(weapon_node, (global_basis.x * 0.6 + global_basis.z).normalized(), 0.35, Vector3.ZERO, Vector3.INF, "block_metal")
	Vfx.dissolve(rig, 2.6, Color(1.0, 0.42, 0.13)); later(2.8, _vanish)
func fx(f: Dictionary) -> void:
	match String(f.id):
		"last_breath": Sfx.play_at("player_death", global_position + Vector3.UP * 1.4, -2.0, 0.8)
		"body_fall": super(f); Sfx.play_at("armour_fall", global_position, -8.0, 1.1)
		_: super(f)
func reset() -> void:
	if persistent_dead and dead: return
	if is_instance_valid(_pole): _pole.queue_free()
	_pole = null; _shut = 0.0; _near = 0.0; _greed = 0; _flask = false; super()
func _exit_tree() -> void:
	if is_instance_valid(_pole): _pole.queue_free()
	super()
