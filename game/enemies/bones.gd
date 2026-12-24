extends Enemy
## Hollow Bones: quick, hunched, hides behind a rotten shield. Alone a nuisance, in pairs a trap. variant "bare": no shield, no helmet, no patience.
var _shards: Shards; var _worn: Array = []; var _nerve := 0.0
func _dress() -> void:
	var r := RandomNumberGenerator.new(); r.seed = hash(home.origin.snapped(Vector3.ONE * 0.1)); var bare := variant == "bare"
	if bare: D.shield = ""; D.guard = 0.0; D.cool = [0.25, 0.9]; D.circle = [2.0, 3.2]; D.run = 4.6; D.hp = 58.0; max_hp = 58.0; hp = 58.0
	for q in rig.meshes: # no two alike: helmet, cowl and rags differ per grave
		var n := String(q.name)
		if n == "helm" and (bare or r.randf() < 0.18) or n == "cowl" and r.randf() < 0.3 or n == "rags" and r.randf() < 0.15: q.visible = false; _worn.append(n)
	D.walk *= r.randf_range(0.93, 1.08); D.run *= r.randf_range(0.94, 1.06); rig.speed = 1.0
func _taste(a: Dictionary, L: float) -> float:
	var k := 1.0
	match String(a.c):
		"a2": k = 1.6 if target.drinking >= 0.0 or L < 1.5 else 1.0
		"a1": k = 0.55 if L < 1.2 else 1.0
		"a3": k = 1.8 if target.drinking >= 0.0 else (0.5 if target.guarding else 1.0)
	return k
## Up goes the shield when a blade comes: only sometimes, and only from the front.
func _watch(L: float, d: float) -> void:
	_nerve -= d
	if target.drinking >= 0.0 and target.drinking < 0.5 and _cd > 0.15 and L < 4.6 and randf() < d * 6.0: _cd = 0.1
	if shield_node and not guarding and _nerve <= 0.0 and target.st in [Player.S.ATTACK, Player.S.CHARGE] and L < 3.4 and angle_to_target() < 50.0:
		_nerve = 1.4
		if randf() < 0.45: set_guard(true); _mode = M.HOLD; _mode_t = 0.9
func _recovered() -> void:
	super(); if dead: return
	if randf() < 0.4: _cd = 0.0 # lashes out as soon as it finds its feet
	elif randf() < 0.6: set_guard(true); _mode = M.OUT; _mode_t = 0.8

# ---------- death: the strings are cut ----------
var _blow := Vector3.ZERO; var _force := 1.0
func _perish(h: HitInfo) -> void:
	_blow = h.dir.slide(Vector3.UP).normalized() if h else Vector3.ZERO; _force = 1.0 if h == null else (4.2 if h.heavy else 2.0); eyes(0.0, 1.4)
	if h and h.heavy: _shatter()
	else: rig.play(&"death", 0.08); later(0.4, _shatter)
func _blade_out(from_behind: bool) -> void:
	if not _crit_dead: super(from_behind); return
	_blow = global_basis.z * (1.0 if from_behind else -1.0); _force = 3.6; _to(A.DEAD); eyes(0.0, 1.2); collision_layer = 0; collision_mask = 1; _shatter(); _finish()
func _shatter() -> void:
	if is_instance_valid(_shards): return
	var props: Array = [weapon_node]; if shield_node: props.append(shield_node)
	_shards = Shards.burst("bones", rig, get_parent(), _blow, _force, velocity.slide(Vector3.UP).limit_length(3.0) * 0.6, props, _worn); Sfx.play_at("skeleton_die", global_position + Vector3.UP); _shards.life = 6.5
	var c := rig.bone_pos(&"spine_02"); Vfx.dust(global_position, 0.9, _blow); Vfx.embers(c, 14, 0.5, Color(1.0, 0.5, 0.18)); visible = false
	later(0.42, func() -> void: Sfx.play_at("skeleton_rattle", global_position, 2.0, 0.9)); later(9.5, _vanish)
func fx(f: Dictionary) -> void:
	var p := global_position + Vector3.UP * 0.4
	match String(f.id):
		"strings_cut": if ai == A.DEAD: _shatter()
		"bones_clatter": if not is_instance_valid(_shards): Sfx.play_at("skeleton_rattle", p)
		"bones_rattle", "head_snap": Sfx.play_at("skeleton_rattle", p, -2.0)
		"assemble": Sfx.play_at("skeleton_rise", p); Vfx.dust(global_position, 0.8, Vector3.ZERO); Vfx.embers(p, 18, 0.6, Color(1.0, 0.5, 0.18))
		"shield_rap": Sfx.play_at("block_wood", rig.bone_pos(&"hand_l"), -7.0)
		"body_fall": Sfx.play_at("skeleton_die", p, -4.0); Vfx.dust(global_position, 0.8, Vector3.ZERO)
		_: super(f)
func reset() -> void:
	if persistent_dead and dead: return
	if is_instance_valid(_shards): _shards.queue_free()
	_shards = null; super()
func _exit_tree() -> void:
	if is_instance_valid(_shards): _shards.queue_free()
	super()
