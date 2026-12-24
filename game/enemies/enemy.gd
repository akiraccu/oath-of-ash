class_name Enemy extends Combatant
## Framework of every small foe (numbers in DB, behaviour per type in bones.gd / vigil.gd / cantor.gd). Fair by design: every blow has a readable tell, turning
## stops before the blade moves, at most two foes press at once and their blows are spaced so that one roll or two rolls can answer them, never one and a half.
##
##   Enemy.spawn("bones" | "vigil" | "cantor", transform, parent, opts)          transform: feet on the floor, +Z = facing, also the respawn point
##   opts: patrol: Array[Vector3] | asleep: bones lie in a heap and rise when the player is closer than wake_r | statue: stands dead with dark eyes until then
##         wake_r: float | variant: "bare" (no shield, no helmet, wilder) | leash: metres from home | persistent_dead: stays dead after a rest | ash: reward
##   Enemy.warm()  once behind the loading screen: cuts the skeleton into its physics pieces.       signal slain(enemy)
enum A { IDLE, PATROL, ALERT, CHASE, CIRCLE, ATTACK, HURT, PARRIED, VICTIM, RETURN, DEAD, SPECIAL, SLEEP, RISE }
enum M { HOLD, STRAFE, IN, OUT }
static var tokens: Array[Enemy] = []            ## who is attacking right now
static var mercy := -1.0                        ## Vfx.now until which nobody starts a new blow (the player has just been hit)
signal slain(e: Enemy)

## Attacks: c clip, r start distance, w weight, dmg/poise/st numbers (array = per hit window), arc = widest start angle, from = clip start, cd own cooldown,
## hold [time, min s, max s] = the tell is held for a random time, aim = metres the blade comes down to his left (he turns so that it lands on you), next {clip: chance} = chain at the cancel point, lunge [min, max] = root motion is scaled so that he stands `land` metres away when the blade arrives. haft [y0, y1, r]: the shaft bruises (half damage)
const DB := {
	"bones": {"name": "Hollow Bones", "char": "bones", "libs": ["loco", "ls", "bones"], "hp": 70.0, "poise": 22.0, "ash": 65, "weapon": "bonesword", "shield": "bshield", "surface": &"bone", "whoosh": "whoosh_light", "trail": &"steel", "radius": 0.34, "cost": 1, "rim": 7.0,
		"walk": 1.25, "strafe": 0.85, "back": 0.95, "run": 4.1, "turn": 260.0, "sight": 15.0, "guard": 0.62, "guard_st": 44.0, "circle": [2.0, 3.1], "cool": [0.55, 1.6], "voice": "skeleton_alert", "attack_voice": "skeleton_attack", "hurt_voice": "skeleton_rattle", "death_snd": "skeleton_die", "step": "step_bone", "hit_snd": "hit_bone",
		"clips": {"hit": "hit", "hit_b": "hit_b", "hit_l": "hit_l", "hit_r": "hit_r", "stagger": "stagger", "parried": "parried", "death": "death", "guard": "guard", "guard_hit": "guard_hit", "alert": "alert"},
		"attacks": [{"c": "a1", "r": [0.0, 1.8], "w": 2.6, "dmg": 23.0, "poise": 26.0, "st": 26.0, "parry": true, "next": {"a2": 0.35}}, {"c": "a2", "r": [0.0, 1.75], "w": 2.8, "dmg": [14.0, 15.0], "poise": 20.0, "st": 17.0, "parry": true}, {"c": "a3", "r": [2.3, 3.7], "w": 2.4, "dmg": 27.0, "poise": 34.0, "st": 32.0, "parry": true, "cd": 4.5, "heavy": true, "lunge": [0.55, 1.3], "land": 1.35, "eyes": 0.5}]},
	"vigil": {"name": "Cursed Vigilant", "char": "vigil", "libs": ["loco", "ls", "vigil"], "hp": 360.0, "poise": 108.0, "ash": 420, "weapon": "halberd", "shield": "", "surface": &"armour", "whoosh": "whoosh_halberd", "trail": &"great", "radius": 0.44, "offhand": true, "cost": 2, "rim": 7.5, "eye": 1.7, "plate": 0.045,
		"walk": 1.4, "strafe": 0.95, "back": 1.15, "run": 4.5, "turn": 210.0, "sight": 17.0, "haft": [0.15, 0.93, 0.035], "guard": 0.0, "circle": [2.4, 3.7], "cool": [0.5, 1.5], "voice": "vigil_alert", "attack_voice": "vigil_attack", "hurt_voice": "vigil_hurt", "death_snd": "armour_fall", "step": "step_heavy", "hit_snd": "hit_armour",
		"clips": {"hit": "hit", "stagger": "stagger", "parried": "parried", "death": "death", "alert": "taunt"},
		"attacks": [{"c": "a_sweep", "r": [1.1, 2.6], "w": 2.2, "dmg": 32.0, "poise": 45.0, "st": 40.0, "parry": true, "heavy": true, "arc": 150.0}, {"c": "a_thrust", "r": [1.7, 2.95], "w": 2.4, "dmg": 34.0, "poise": 40.0, "st": 34.0, "parry": true, "kind": &"thrust", "hold": [0.92, 0.0, 0.55], "aim": 0.28},
			{"c": "a_combo", "r": [1.3, 2.7], "w": 2.0, "dmg": [22.0, 22.0, 34.0], "poise": [28.0, 28.0, 45.0], "st": [24.0, 24.0, 36.0], "parry": true, "cd": 6.0, "hold": [1.98, 0.0, 0.6], "aim": [0.0, 0.0, 0.54]},
			{"c": "a_slam", "r": [1.4, 2.65], "w": 1.5, "dmg": 44.0, "poise": 70.0, "st": 58.0, "parry": false, "heavy": true, "launch": true, "cd": 7.0, "eyes": 0.35, "hold": [1.02, 0.0, 0.3], "aim": 0.56}, {"c": "a_butt", "r": [0.0, 1.35], "w": 3.0, "dmg": 12.0, "poise": 34.0, "st": 46.0, "parry": false, "kind": &"blunt", "push": 3.2, "next": {"a_thrust": 0.55}}]},
	"cantor": {"name": "Ash Cantor", "char": "cantor", "libs": ["loco", "ls", "cantor"], "hp": 70.0, "poise": 22.0, "ash": 140, "weapon": "staff", "shield": "", "surface": &"ghost", "whoosh": "whoosh_heavy", "trail": &"spectral", "radius": 0.36, "cost": 0, "rim": 5.0,
		"walk": 1.7, "strafe": 1.3, "back": 1.9, "run": 2.6, "turn": 200.0, "sight": 22.0, "haft": [-0.1, 0.45, 0.04], "guard": 0.0, "circle": [7.0, 12.0], "cool": [1.7, 3.2], "voice": "necro_voice", "attack_voice": "", "hurt_voice": "necro_hurt", "death_snd": "necro_death", "step": "", "hit_snd": "hit_flesh",
		"clips": {"hit": "hit", "stagger": "stagger", "parried": "parried", "death": "death"},
		"attacks": [{"c": "cast", "r": [3.0, 24.0], "w": 3.0, "dmg": 24.0, "poise": 30.0, "st": 28.0, "ranged": true}, {"c": "cast_rain", "r": [4.0, 24.0], "w": 1.8, "dmg": 27.0, "poise": 40.0, "st": 34.0, "ranged": true, "cd": 12.0, "eyes": 0.5}, {"c": "swipe", "r": [0.0, 2.3], "w": 3.0, "dmg": 18.0, "poise": 34.0, "st": 26.0, "parry": true, "heavy": true}]},
}
var kind := "bones"; var D: Dictionary; var ai := A.IDLE; var t := 0.0; var home: Transform3D; var patrol: Array[Vector3] = []; var target: Player; var ash := -1
var asleep := false; var statue := false; var wake_r := 5.5; var variant := ""; var leash := 30.0; var persistent_dead := false; var puppet := false ## puppet: no decisions, tests and cutscenes drive it (set_meta("go", [world direction, speed]) to walk it)
var surface := &"flesh" ## what he is made of, for impact effects of criticals (Vfx.impact)
var weapon_node: Node3D; var shield_node: Node3D; var trace: WeaponTrace; var foot_trace: WeaponTrace; var haft_trace: WeaponTrace; var trail: Node; var _blade_l := 0.0; var atk: Dictionary = {}; var knock := Vector3.ZERO; var guarding := false; var on_fire := 0.0
var _cd := 0.0; var _cds := {}; var _last := ""; var _vel := Vector2.ZERO; var _want := Vector2.ZERO; var _strafe := 1.0; var _mode := M.HOLD; var _mode_t := 0.0; var _turning := false; var _pi := 0; var _pause := 1.0
var _open_t := 0.0; var _grace := 0.0; var _guard_t := 0.0; var _guard_st := 0.0; var _crit_dead := false; var _crit_cut := false; var _hold := 0.0; var _held := false; var _voiced := false
var _sense := 0.0; var _aware := 0.0; var _los := false; var _unseen := 0.0; var _seen := Vector3.ZERO; var _lost := 0.0; var _stuck := 0.0; var _stuck_p := Vector3.ZERO; var _stuck_t := 0.0
var _steer_t := 0.0; var _steer_in := Vector3.ZERO; var _steer_out := Vector3.ZERO; var _side := 1.0; var _path := PackedVector3Array(); var _path_t := 0.0
var _jobs: Array = []; var _gone := false; var _asleep0 := false; var _statue0 := false; var _ticks := 0; var _step := Vector3.ZERO; var _burn_t := 0.0; var _gloat := false; var _surf := &"stone"
var _eyes: Array = []; var _eye := 1.0; var _eye_to := 1.0; var _eye_v := 4.0

static func spawn(k: String, xf: Transform3D, parent: Node, opts := {}) -> Enemy:
	var p := "res://enemies/%s.gd" % k; var e: Enemy = (load(p) as GDScript).new() if ResourceLoader.exists(p) else Enemy.new()
	e.kind = k; e.home = xf.orthonormalized()
	for o: String in opts: e.set(o, opts[o])
	e.transform = e.home; parent.add_child(e); return e
static func warm() -> void: Shards.prepare("bones")

func _ready() -> void:
	D = DB[kind].duplicate(); team = 1; display_name = D.name; surface = D.surface; max_hp = D.hp; hp = max_hp; max_poise = D.poise; poise = max_poise; body_radius = D.radius; hurt_radius = 1.2; collision_layer = 4; collision_mask = 1 | 2 | 4; floor_snap_length = 0.5; floor_max_angle = deg_to_rad(50); process_priority = 10
	if ash < 0: ash = D.ash
	_asleep0 = asleep; _statue0 = statue; _guard_st = D.get("guard_st", 0.0)
	var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = body_radius; c.height = 1.8; cs.shape = c; cs.position.y = 0.92; add_child(cs)
	rig = ActorRig.new(); add_child(rig); rig.setup(D.char, D.libs); rig.event.connect(_on_event); rig.pose_ready.connect(_on_pose)
	_dress(); _fit_cloth(); _arm(); _find_eyes(); _make_rim(); rig.set_loco(loco_set(), 0.0); global_transform = home; add_to_group("enemies"); rig.idle_time = randf() * 3.0
	Events.world_reset.connect(reset); Events.enemy_alerted.connect(_on_alarm); _to_start()
func loco_set() -> Dictionary: return {"idle": "idle", "walk_f": "walk", "walk_b": "walk_b", "walk_l": "strafe_l", "walk_r": "strafe_r", "jog_f": "run", "sprint": "run"}
func _dress() -> void: pass ## virtual: variants
func _arm() -> void:
	weapon_node = Arsenal.make(D.weapon); rig.attach(weapon_node, &"weapon_r"); var j := Arsenal.json(D.weapon)
	if D.shield != "":
		shield_node = Arsenal.make(D.shield); rig.attach(shield_node, &"shield_l"); var h: Dictionary = rig.info.get("shield_arm", {})
		if not h.is_empty(): shield_node.transform = Transform3D(Basis(Quaternion(h.q[0], h.q[1], h.q[2], h.q[3]).normalized()), Vector3(h.p[0], h.p[1], h.p[2]))
	if D.get("offhand", false): rig.mods.offhand = true; rig.mods.offhand_y = float(j.get("offhand_y", -0.4))
	var hit: Dictionary = j.get("hit", {"a": [0, 0.45, 0], "b": [0, 0.8, 0], "r": 0.13}); trace = WeaponTrace.new(self, weapon_node, hit); trace.on_result = _on_trace; _blade_l = trace.b.length() if D.get("grounded", true) else 0.0; rig.inert.reach = _blade_l
	if D.has("haft"): haft_trace = WeaponTrace.new(self, weapon_node, {"a": [0, D.haft[0], 0], "b": [0, D.haft[1], 0], "r": D.haft[2]}); haft_trace.on_result = _on_trace; haft_trace.clash = false; haft_trace.done = trace.done
	var boot := Node3D.new(); rig.attach(boot, &"foot_r"); foot_trace = WeaponTrace.new(self, boot, {"a": [0, 0, 0], "b": [0, 0.17, 0], "r": 0.09}); foot_trace.on_result = _on_trace; foot_trace.clash = false
	var tj: Dictionary = j.get("trail", {"base_y": 0.3, "tip_y": 0.8}); trail = Vfx.trail(weapon_node, Vector3(0, tj.base_y, 0), Vector3(0, tj.tip_y, 0), D.trail)
## Own copies of every glowing material: eyes flare as a tell and go out in death.
## The cloth colliders follow the bare body; plate armour stands further out ("plate" in metres).
func _fit_cloth() -> void:
	if not D.has("plate") or rig.springs == null: return
	for c: Node in rig.springs.get_children(): if c is SpringBoneCollisionCapsule3D: c.radius += float(D.plate); c.height += 2.0 * float(D.plate)
func _find_eyes() -> void:
	var all: Array[MeshInstance3D] = []; all.append_array(rig.meshes)
	for q: Node in weapon_node.find_children("*", "MeshInstance3D", true, false): all.append(q)
	for q in all:
		for s in q.mesh.get_surface_count():
			var m := q.get_active_material(s) as BaseMaterial3D
			if m and m.emission_enabled: var c: BaseMaterial3D = m.duplicate(); q.set_surface_override_material(s, c); _eyes.append([c, m.emission_energy_multiplier * float(D.get("eye", 1.0))]); c.emission_energy_multiplier *= float(D.get("eye", 1.0))
## A soft moon-coloured edge from behind, on this foe's own meshes only: he reads against a dark ruin without lighting it. Heaps and dead-eyed statues get none.
const RIM := 1 << 14
var _rim: OmniLight3D
func _make_rim() -> void:
	_rim = OmniLight3D.new(); _rim.light_color = Color(0.62, 0.76, 1.0); _rim.omni_range = 4.5; _rim.omni_attenuation = 0.7; _rim.light_energy = 0.0; _rim.light_specular = 1.1; _rim.light_cull_mask = RIM; _rim.shadow_enabled = false; _rim.light_volumetric_fog_energy = 0.0; _rim.top_level = true; add_child(_rim)
	for r: Node in [rig, weapon_node, shield_node]:
		if r: for q: Node in r.find_children("*", "MeshInstance3D", true, false): (q as MeshInstance3D).layers |= RIM
func _tick_rim(d: float) -> void:
	var c := get_viewport().get_camera_3d()
	if c == null: return
	var v := global_position - c.global_position; var L := v.length(); var on := visible and rig.visible and not statue and ai != A.SLEEP and L < 22.0; _rim.light_energy = lerpf(_rim.light_energy, float(D.rim) * (0.7 if dead else 1.0) if on else 0.0, 1.0 - exp(-3.0 * d)); _rim.visible = _rim.light_energy > 0.02
	var f := v.slide(Vector3.UP).normalized(); _rim.global_position = global_position + f * 0.9 + f.cross(Vector3.UP) * 1.7 + Vector3.UP * 2.3
func eyes(k: float, time := 0.25) -> void: _eye_to = k; _eye_v = absf(k - _eye) / maxf(time, 0.01)
func _tick_eyes(d: float) -> void:
	if is_equal_approx(_eye, _eye_to): return
	_eye = move_toward(_eye, _eye_to, _eye_v * d)
	for e: Array in _eyes: (e[0] as BaseMaterial3D).emission_energy_multiplier = float(e[1]) * _eye
func eye_pos() -> Vector3:
	var o: Dictionary = rig.info.get("eye_bone_offsets", {})
	return rig.bone_xf(&"Head") * ((Vector3(o.l[0], o.l[1], o.l[2]) + Vector3(o.r[0], o.r[1], o.r[2])) * 0.5) if o else rig.bone_pos(&"Head")

# ---------- frame ----------
func _process(delta: float) -> void:
	var d := minf(delta, 0.05)
	if d <= 0.0 or rig == null or _gone: return
	target = Game.player if is_instance_valid(Game.player) else null
	var far := target == null or global_position.distance_to(target.global_position) > 60.0
	if far and _ticks > 4 and ai in [A.IDLE, A.PATROL, A.SLEEP]: return # sleeping foes cost nothing
	var ad := rig.stopped(d); _want = Vector2.ZERO; t += ad; _cd -= ad; _open_t -= ad; _grace -= ad; _guard_t += ad; tick_poise(ad); _tick_eyes(ad); _tick_jobs(ad)
	for k: String in _cds: _cds[k] -= ad
	if guarding == false and _guard_st < float(D.get("guard_st", 0.0)): _guard_st = minf(D.guard_st, _guard_st + 14.0 * ad)
	if on_fire > 0.0: _smoulder(ad)
	iframes = rig.win("iframes") and ai != A.VICTIM; hyper = _hyper(); _look_out(ad)
	var extra := Vector3.ZERO
	if puppet and ai in [A.IDLE, A.CHASE, A.CIRCLE, A.RETURN, A.PATROL]: var g: Array = get_meta("go", [Vector3.ZERO, 0.0]); extra = _go(g[0], g[1], ad)
	else:
		match ai:
			A.SLEEP: _asleep(ad)
			A.RISE: _rising(ad)
			A.IDLE, A.PATROL: extra = _calm(ad)
			A.ALERT: _alerted(ad)
			A.CHASE: extra = _chase(ad)
			A.CIRCLE: extra = _circle(ad)
			A.ATTACK: extra = _attacking(ad)
			A.HURT: if rig.done() or rig.past("cancel"): _recovered()
			A.PARRIED: if rig.done(): rig.stop(0.25); _to(A.CIRCLE); _cd = 0.5
			A.VICTIM: _victim(ad)
			A.RETURN: extra = _return(ad)
			A.SPECIAL: extra = special(ad)
	if dead and _gone: return
	if _open_t > 0.0 and ai in [A.PARRIED, A.HURT]: rig.root_scale = lerpf(1.0, 0.1, smoothstep(1.2, 1.6, dist())) # an open foe never reels out of the riposte he owes
	if not ai in [A.IDLE, A.PATROL, A.CHASE, A.CIRCLE, A.RETURN, A.SPECIAL]: _vel = _vel.lerp(Vector2.ZERO, 1.0 - exp(-9.0 * ad))
	_feet(ad)
	rig.mods.look_weight = 0.85 if ai in [A.CHASE, A.CIRCLE, A.ALERT] and _los else 0.0
	if target: rig.mods.look_at_point = target.lock_point()
	rig.mods.blade_l = 0.0 if ai in [A.DEAD, A.SLEEP, A.RISE] else _blade_l; rig.mods.blade_w = 0.0 if ai in [A.ATTACK, A.VICTIM, A.SPECIAL] else 1.0 # attacks swing as animated, but nothing goes through the floor
	if ai == A.SLEEP and _ticks > 6: return
	_ticks += 1; var mv := global_basis.orthonormalized() * rig.tick(d)
	if knock.length() > 0.02: extra += knock; knock *= exp(-7.0 * ad)
	_travel(mv, extra, ad); _cloth(d); _tick_rim(d)
	if global_position.y < home.origin.y - 30.0 and not dead: hp = 0.0; dead = true; died.emit(); _to(A.DEAD); _finish(); _vanish()
## Movement with the edge of the world in mind: attacks, staggers and steps never carry a foe over a ledge.
func _travel(mv: Vector3, extra: Vector3, d: float) -> void:
	var h := (mv + extra * d).slide(Vector3.UP); var L := h.length()
	if L > 0.0005 and is_on_floor() and not dead and not _floor_at(global_position + h / L * (body_radius * 0.7 + L), 1.15): mv = Vector3(0, mv.y, 0); extra = Vector3.ZERO; knock = Vector3.ZERO; _vel = Vector2.ZERO
	move_actor(mv, extra, d)
func _hyper() -> float: return 1.0 if _grace > 0.0 else 0.75 if rig.win("hyper") and ai == A.ATTACK else 0.0
func _cloth(d: float) -> void:
	var v := (global_position - _step) / maxf(d, 0.001); _step = global_position
	if v.length() < 30.0: rig.cloth_force(Vector3(sin(Vfx.now * 1.1 + home.origin.x) * 0.5 + 0.35, 0, sin(Vfx.now * 0.7 + home.origin.z) * 0.4) - v * 0.12)
func _tick_jobs(d: float) -> void: # own clock (stops with hit-stop and pause, wiped by a reset)
	for i in range(_jobs.size() - 1, -1, -1):
		if i >= _jobs.size(): continue
		_jobs[i][0] -= d
		if _jobs[i][0] <= 0.0: var c: Callable = _jobs[i][1]; _jobs.remove_at(i); c.call()
func later(s: float, c: Callable) -> void: _jobs.append([s, c])
func _smoulder(d: float) -> void:
	on_fire -= d; hp -= 4.0 * d; _burn_t -= d
	if _burn_t <= 0.0: _burn_t = 0.16; Vfx.embers(rig.bone_pos([&"spine_03", &"spine_01", &"upperarm_l", &"thigh_r"].pick_random()), 3, 0.25, Color(1.0, 0.5, 0.16))
	if hp > 0.0 or dead: return
	if ai == A.VICTIM: hp = 0.01
	else: hp = 0.0; dead = true; on_death(null); died.emit()
func _to(a: A) -> void:
	if ai == A.ATTACK and a != A.ATTACK: _end_attack()
	ai = a; t = 0.0; _stuck = 0.0
	if a == A.CIRCLE: _mode_t = 0.0
	elif a != A.CHASE: set_guard(false)

# ---------- feet: the rig solves cadence and stride from the true velocity; the hint starts and stops the legs before the body moves ----------
func _feet(_d: float) -> void:
	var free := rig.clip == &""; rig.loco_vel = _vel if free else Vector2.ZERO; rig.loco_hint = _want if free else Vector2.ZERO
	var m := rig.mods; var g := is_on_floor() and not ai in [A.DEAD, A.SLEEP, A.VICTIM, A.RISE]; m.foot_ik = g; m.plant = g; m.sway = 1.0 if free else 0.0
# ---------- senses ----------
func dist() -> float: return (target.global_position - global_position).slide(Vector3.UP).length() if target else INF
func angle_to_target() -> float: ## degrees off the nose
	if target == null: return 180.0
	var v := target.global_position - global_position; return absf(rad_to_deg(wrapf(atan2(v.x, v.z) - rotation.y, -PI, PI)))
func _live() -> bool: return target != null and not target.dead and Game.state == Game.State.PLAYING
func _ray(a: Vector3, b: Vector3, mask := 1) -> Dictionary: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, mask))
func _sees(p: Combatant) -> bool: return _ray(global_position + Vector3.UP * 1.6, p.global_position + Vector3.UP * 1.35).is_empty() or _ray(global_position + Vector3.UP * 1.6, p.global_position + Vector3.UP * 0.7).is_empty()
func can_see() -> bool:
	if not _live(): return false
	var v := target.global_position - global_position; var L := v.length()
	return L < float(D.sight) and absf(v.y) < 6.0 and (L < 0.85 or v.normalized().dot(global_basis.z) > 0.2) and _sees(target)
func _look_out(d: float) -> void:
	_sense -= d
	if _sense > 0.0: return
	_sense += 0.1
	if ai in [A.IDLE, A.PATROL, A.RETURN]:
		if not statue: _notice()
	elif ai in [A.CHASE, A.CIRCLE, A.ALERT, A.ATTACK]:
		_los = target != null and global_position.distance_to(target.global_position) < float(D.sight) * 1.7 and _sees(target); _unseen = 0.0 if _los else _unseen + 0.1
		if _los or _unseen < 1.2: _seen = target.global_position
## Awareness fills with sight (faster up close) and noise; walking up from behind goes unheard.
func _notice() -> void:
	if not _live() or puppet or ai == A.RETURN and t < 1.5: _aware = maxf(0.0, _aware - 0.05); return
	var L := global_position.distance_to(target.global_position)
	if L > float(D.sight): _aware = maxf(0.0, _aware - 0.05); return
	var loud := 1.0
	if target.st in [Player.S.ATTACK, Player.S.ROLL, Player.S.CRIT]: loud = 6.5
	elif target.sprinting: loud = 7.0
	elif target.loco_speed() > 2.4: loud = 4.2
	if can_see(): _aware += 0.1 / lerpf(0.1, 0.8, L / float(D.sight))
	elif L < loud and absf(target.global_position.y - global_position.y) < 2.5: _aware += 0.1 / 0.4
	else: _aware = maxf(0.0, _aware - 0.05)
	if _aware >= 1.0: _wake()
func _on_alarm(o: Node3D) -> void:
	if o == self or dead or puppet or not ai in [A.IDLE, A.PATROL, A.RETURN] or statue: return
	if o.global_position.distance_to(global_position) < 9.0 and absf(o.global_position.y - global_position.y) < 4.0: later(randf_range(0.25, 0.8), _wake)
func _wake() -> void:
	if dead or puppet or not ai in [A.IDLE, A.PATROL, A.RETURN] or not _live(): return
	_aware = 0.0; _unseen = 0.0; _seen = target.global_position; _los = true; statue = false; eyes(1.0, 0.4); _shout(D.voice); _cd = randf_range(0.2, 0.7)
	var c := StringName(D.clips.get("alert", "")); var show_ := rig.has(c) and dist() > 4.2 and angle_to_target() < 75.0
	if show_: rig.play(c, 0.22); _to(A.ALERT)
	else: _to(A.CHASE)
	Events.enemy_alerted.emit(self)
func _shout(k: String, db := 0.0) -> void: if k != "": Sfx.play_at(k, global_position + Vector3.UP * 1.6, db)

# ---------- calm ----------
func _to_start() -> void:
	asleep = _asleep0 and rig.has(&"rise"); statue = _statue0; _aware = 0.0; _cd = randf_range(0.2, 0.9); _ticks = 0; _step = home.origin; _mode_t = 0.0; ai = A.PATROL if patrol.size() > 1 else A.IDLE; t = 0.0
	if asleep: ai = A.SLEEP; rig.play(&"rise", 0.0); rig.scrub = 0.0; collision_layer = 0; invulnerable = true; _eye = 1.0; eyes(0.0, 0.01)
	elif statue: _eye = 1.0; eyes(0.0, 0.01); rig.idle_time = 0.0
	else: eyes(1.0, 0.3)
func _asleep(_d: float) -> void:
	if _live() and not puppet and global_position.distance_to(target.global_position) < wake_r and (_ray(global_position + Vector3.UP * 0.5, target.global_position + Vector3.UP).is_empty()): rise()
func rise() -> void:
	if ai != A.SLEEP: return
	asleep = false; _to(A.RISE); rig.scrub = -1.0; rig.play(&"rise", 0.0); eyes(1.6, 0.7)
	Events.enemy_alerted.emit(self)
func _rising(d: float) -> void:
	if rig.time > 0.95 and invulnerable: invulnerable = false; collision_layer = 4
	if rig.time > 1.0: _face(150.0, d)
	if rig.past("cancel", 2.0): eyes(1.0, 0.5); rig.stop(0.26); _unseen = 0.0; _seen = target.global_position if target else global_position; _shout(D.voice); _cd = 0.15; _to(A.CHASE)
func _calm(d: float) -> Vector3:
	if statue:
		rig.idle_time = 0.0
		if _live() and dist() < wake_r and can_see(): Vfx.flash(eye_pos(), Color(1.0, 0.35, 0.1), 2.0, 3.0, 0.5); _wake()
		return _go(Vector3.ZERO, 0.0, d)
	if patrol.size() > 1:
		var v := (patrol[_pi] - global_position).slide(Vector3.UP)
		if v.length() < 0.6: _pi = (_pi + 1) % patrol.size(); _pause = randf_range(1.8, 4.5)
		_pause -= d
		if _pause <= 0.0: turn_to(v, 110.0, d); return _go(global_basis.z if v.normalized().dot(global_basis.z) > 0.6 else Vector3.ZERO, float(D.walk) * 0.72, d)
	return _go(Vector3.ZERO, 0.0, d)
func _alerted(d: float) -> void:
	if rig.time < 0.5: _face(200.0, d)
	if _live() and dist() < 2.4 and rig.time > 0.25: rig.stop(0.2); _cd = 0.0; _to(A.CHASE); return # no speeches at arm's length
	if rig.done() or rig.past("cancel") and (dist() < 3.4 or _cd < 0.0): rig.stop(0.24); _to(A.CHASE)

# ---------- walking ----------
func _face(speed: float, d: float) -> float: return turn_to(target.global_position - global_position, speed, d) if target else 0.0
## Squares up to a point. Standing still there is a dead zone (the head follows alone), so the feet never swivel.
func _square(to: Vector3, speed: float, d: float) -> void:
	if _vel.length() > 0.3: turn_to(to, speed, d); return
	var off := absf(rad_to_deg(wrapf(atan2(to.x, to.z) - rotation.y, -PI, PI)))
	if off > 24.0: _turning = true
	elif off < 5.0: _turning = false
	if _turning: turn_to(to, minf(speed, 170.0), d)
func _floor_at(p: Vector3, drop: float) -> bool: return not _ray(p + Vector3.UP * 0.9, p + Vector3.DOWN * drop).is_empty()
func _open_way(dir: Vector3, drop: float) -> bool:
	for y: float in [0.55, 1.3]:
		var h := _ray(global_position + Vector3.UP * y, global_position + Vector3.UP * y + dir * (body_radius + 0.75))
		if h and (h.normal as Vector3).y < 0.62: return false
	return _floor_at(global_position + dir * 0.85, drop) and _floor_at(global_position + dir * (body_radius + 0.1), drop)
## First free direction around the wanted one, preferring the side it is already passing on.
func _steer(dir: Vector3, drop: float) -> Vector3:
	for a: float in [0.0, 28.0, -28.0, 56.0, -56.0, 90.0, -90.0, 125.0]:
		var v := dir.rotated(Vector3.UP, deg_to_rad(a) * _side)
		if _open_way(v, drop):
			if absf(a) > 1.0 and a < 0.0: _side = -_side
			return v
	_strafe = -_strafe; return Vector3.ZERO
## World direction + speed -> smoothed velocity. Keeps clear of walls, ledges and companions.
func _go(dir: Vector3, speed: float, d: float, drop := 1.1) -> Vector3:
	var lv := Vector3.ZERO
	if dir.length() > 0.01 and speed > 0.01:
		dir = dir.normalized()
		for o: Combatant in Combat.actors:
			if o == self or o.team != team or o.dead: continue
			var v := (global_position - o.global_position).slide(Vector3.UP); var L := v.length()
			if L < 1.7 and L > 0.01: dir += v / L * (1.7 - L) * 1.1
		dir = dir.normalized(); _steer_t -= d
		if _steer_t <= 0.0 or dir.dot(_steer_in) < 0.85: _steer_t = 0.12; _steer_in = dir; _steer_out = _steer(dir, drop)
		lv = global_basis.orthonormalized().inverse() * (_steer_out * speed); _want = Vector2(lv.x, lv.z).normalized() if lv.length() > 0.05 else Vector2.ZERO
		_stuck_t -= d
		if _stuck_t <= 0.0: _stuck = _stuck + 0.5 if global_position.distance_to(_stuck_p) < speed * 0.12 else 0.0; _stuck_p = global_position; _stuck_t = 0.5
	_vel = _vel.lerp(Vector2(lv.x, lv.z), 1.0 - exp(-6.5 * d))
	if lv == Vector3.ZERO and _vel.length() < 0.05: _vel = Vector2.ZERO
	return global_basis.orthonormalized() * Vector3(_vel.x, 0, _vel.y)
## Next waypoint towards p: straight when the way is open, else along the navigation mesh if the level has one.
func _toward(p: Vector3, d: float) -> Vector3:
	_path_t -= d; var map := get_world_3d().navigation_map; var flat := (p - global_position).slide(Vector3.UP)
	if _path_t <= 0.0:
		_path_t = 0.5; _path.clear()
		if NavigationServer3D.map_get_iteration_id(map) > 0 and NavigationServer3D.map_get_regions(map).size() > 0 and (absf(p.y - global_position.y) > 0.7 or not _ray(global_position + Vector3.UP * 0.6, p + Vector3.UP * 0.6).is_empty()): _path = NavigationServer3D.map_get_path(map, global_position, p, true)
	while _path.size() > 0 and (_path[0] - global_position).slide(Vector3.UP).length() < 0.55: _path.remove_at(0)
	return (_path[0] - global_position).slide(Vector3.UP).normalized() if _path.size() > 0 else (flat.normalized() if flat.length() > 0.05 else Vector3.ZERO)

# ---------- hostile ----------
func _give_up(d: float) -> bool:
	if target == null or target.dead or Game.state != Game.State.PLAYING:
		_lost += d
		if target and target.dead and not _gloat and _lost > 1.4: _gloat = true; var c := StringName(D.clips.get("alert", "")); if rig.has(c) and randf() < 0.75: rig.play(c, 0.25); _to(A.ALERT); return true
	elif global_position.distance_to(home.origin) > leash or _too_far() or _unseen > 7.0 or _stuck > 8.0: _lost += d * 1.5
	else: _lost = maxf(0.0, _lost - d); _gloat = false
	if _lost > 2.6: _lost = 0.0; _to(A.RETURN); return true
	return false
func _too_far() -> bool: return false ## virtual: the hero has left what this one guards
func _chase(d: float) -> Vector3:
	if _give_up(d): return Vector3.ZERO
	var goal := _seen if _unseen > 1.0 else target.global_position; var v := (goal - global_position).slide(Vector3.UP); var L := v.length(); var c: Array = D.circle
	if _los and _try_attack(dist()): return Vector3.ZERO
	if _los and (L < float(c[0]) + 0.25 or L < float(c[1]) and (_cd > 0.0 or not _free_token())): _to(A.CIRCLE); return Vector3.ZERO
	if guarding: set_guard(false)
	var dir := _toward(goal, d) if L > 0.5 else Vector3.ZERO
	if _stuck > 1.4: dir = dir.rotated(Vector3.UP, 1.5 * _side)
	_square(dir if L > 5.0 and dir != Vector3.ZERO else v, 340.0, d)
	return _go(dir, float(D.run) if L > float(c[1]) + 0.6 else float(D.walk), d, 1.3)
func _circle(d: float) -> Vector3:
	if _give_up(d): return Vector3.ZERO
	var v := (target.global_position - global_position).slide(Vector3.UP); var L := v.length(); var n := v / maxf(L, 0.01); var c: Array = D.circle
	_square(v, D.turn, d); _watch(L, d)
	if ai != A.CIRCLE or _try_attack(L): return Vector3.ZERO
	if L > float(c[1]) + 1.5 or not _los and _unseen > 0.6: _to(A.CHASE); return Vector3.ZERO
	_mode_t -= d
	if _mode_t <= 0.0: _pick_mode(L, n)
	if _mode == M.OUT and L > float(c[1]) - 0.2 or _mode == M.IN and L < float(c[0]) * 0.8: _mode = M.STRAFE
	var side := n.cross(Vector3.UP) * _strafe; var sp: float = D.strafe
	match _mode:
		M.STRAFE: return _go(side + n * clampf((L - (float(c[0]) + float(c[1])) * 0.5) * 0.5, -0.45, 0.45), sp, d, 0.6)
		M.IN: return _go(n + side * 0.25, float(D.walk), d, 0.8)
		M.OUT: return _go(-n + side * 0.35, float(D.back), d, 0.5)
	return _go(Vector3.ZERO, 0.0, d)
## A new intention every second or two: stand and stare, sidestep away from companions, close in, give ground.
func _pick_mode(L: float, n: Vector3) -> void:
	var c: Array = D.circle; _mode_t = randf_range(0.8, 2.2); set_guard(randf() < float(D.guard))
	var near := 0.0
	for o: Combatant in Combat.actors: # fan out around the player instead of queueing
		if o == self or o.team != team or o.dead or not o is Enemy or o.global_position.distance_to(target.global_position) > 7.0: continue
		var a := wrapf(atan2(o.global_position.x - target.global_position.x, o.global_position.z - target.global_position.z) - atan2(-n.x, -n.z), -PI, PI)
		if absf(a) < 1.7 and (near == 0.0 or absf(a) < absf(near)): near = a if absf(a) > 0.01 else 0.01
	if near != 0.0: _strafe = signf(near)
	elif randf() < 0.55: _strafe = -_strafe
	if L < float(c[0]) * 0.72: _mode = M.OUT
	elif L > float(c[1]): _mode = M.IN
	elif _cd < 0.3 and _free_token(): _mode = M.IN; _mode_t = 1.2
	else:
		var x := randf()
		if near != 0.0 and absf(near) < 1.0: _mode = M.STRAFE
		else: _mode = M.HOLD if x < 0.34 else (M.OUT if x < 0.5 and L < float(c[1]) - 0.6 else M.STRAFE)
func _watch(_L: float, _d: float) -> void: pass ## virtual: read the player while circling (raise the shield, punish a flask ...)
func _return(d: float) -> Vector3:
	var v := (home.origin - global_position).slide(Vector3.UP)
	if v.length() < 0.5 or _stuck > 6.0:
		if absf(wrapf(home.basis.get_euler().y - rotation.y, -PI, PI)) > 0.1 and t < 60.0: _turning = true; turn_to(home.basis.z, 140.0, d); return _go(Vector3.ZERO, 0.0, d)
		if _stuck > 6.0: global_transform = home
		hp = max_hp; on_fire = 0.0; _to(A.PATROL if patrol.size() > 1 else A.IDLE); return Vector3.ZERO
	var dir := _toward(home.origin, d); _square(dir, 200.0, d); return _go(dir, float(D.run) * 0.72 if v.length() > 9.0 else float(D.walk) * 1.15, d, 1.3) # a long way back is jogged
func special(_d: float) -> Vector3: return Vector3.ZERO

# ---------- choosing a blow ----------
func _busy_foes() -> int:
	for i in range(tokens.size() - 1, -1, -1):
		var e: Variant = tokens[i]
		if not is_instance_valid(e) or (e as Enemy).dead or (e as Enemy).ai != A.ATTACK: tokens.remove_at(i)
	var n := 0
	for e in tokens: n += int(e.D.cost)
	return n
func _free_token() -> bool: return _busy_foes() + int(D.cost) <= 2
func _blows(a: Dictionary) -> Array: # seconds from now until each hit window of attack a
	var out := []; var h: Array = rig.meta(StringName(a.c)).get("hit", [])
	for w: Array in h: out.append(float(w[0]) - float(a.get("from", 0.0)))
	return out
## Two blows arrive together (one roll clears both) or far enough apart for a second roll.
func _in_rhythm(a: Dictionary) -> bool:
	for e in tokens:
		if e == self: continue
		for w: Array in e.rig.m.get("hit", []):
			var x := float(w[0]) - e.rig.time
			if x < -0.1: continue
			for y: float in _blows(a): if absf(x - y) > 0.22 and absf(x - y) < 0.7: return false
	return true
func can_reach() -> bool: return absf(target.global_position.y - global_position.y) < 1.3
func _try_attack(L: float) -> bool:
	if _cd > 0.0 or puppet or not _live() or Vfx.now < mercy or target.st in [Player.S.CRIT, Player.S.DOWN, Player.S.SCRIPT] or not can_reach() or not _los: return false
	if not _free_token(): return false
	var off := angle_to_target(); var pool: Array = []; var sum := 0.0
	for a: Dictionary in D.attacks:
		if L < float(a.r[0]) or L > float(a.r[1]) or off > float(a.get("arc", 50.0)) or float(_cds.get(a.c, 0.0)) > 0.0 or not rig.has(StringName(a.c)): continue
		var w := float(a.w) * _taste(a, L) * (0.45 if a.c == _last else 1.0)
		if w > 0.01 and _in_rhythm(a): pool.append([a, w]); sum += w
	if pool.is_empty(): return false
	var x := randf() * sum
	for q: Array in pool:
		x -= float(q[1])
		if x <= 0.0: _begin_attack(q[0]); return true
	return false
func _taste(_a: Dictionary, _L: float) -> float: return 1.0 ## virtual: how much an attack suits this moment
func attack_named(c: String) -> Dictionary:
	for a: Dictionary in D.attacks: if a.c == c: return a
	return {}
func _begin_attack(a: Dictionary, blend := 0.18) -> void:
	_to(A.ATTACK); set_guard(false); atk = a; _last = a.c; _held = false; _hold = 0.0; _voiced = false; _cds[a.c] = float(a.get("cd", 0.0)); if not tokens.has(self): tokens.append(self)
	rig.play(StringName(a.c), blend, 1.0, float(a.get("from", 0.0))); rig.root_scale = 1.0
	if a.has("eyes"): eyes(2.6, float(a.eyes))
func _first_hit() -> float: var h: Array = rig.m.get("hit", []); return float(h[0][0]) if h.size() > 0 else 0.0
func _attacking(d: float) -> Vector3:
	var h0 := _first_hit(); var gap := dist() - (target.body_radius if target else 0.3) - body_radius
	if _rb >= 0.0: _rebound(d); return Vector3.ZERO
	if atk.has("hold"): _draw_back(d)
	if not _voiced and h0 > 0.0 and rig.time > h0 - 0.32: _voiced = true; if randf() < 0.75: _shout(D.attack_voice)
	if target and not target.dead: _take_aim(rig.track_speed(0.0), d)
	var k := clampf((gap - 0.12) / 0.5, 0.0, 1.0)
	if atk.has("lunge") and rig.time < h0: k = minf(k, clampf((dist() - float(atk.get("land", 1.15))) / maxf(0.2, _root_left(h0)), atk.lunge[0], atk.lunge[1])) if gap > 0.2 else 0.0
	rig.root_scale = k
	if rig.past("cancel") and _chain(): return Vector3.ZERO
	if rig.done() or rig.past("cancel") and (dist() > float(D.circle[1]) or _cd <= 0.0 and _mode_t < 0.0): _after_attack()
	return Vector3.ZERO
## A blow that is held back is never a statue: the clip creeps on through its last tenth, the weapon is drawn further and further, the weight sinks onto the rear foot.
## A tenth of a second before it comes the arm dips once more: that is the moment to watch for.
const CREEP := 0.13; var _hold_all := 0.0; var _coil := 0.0; var _dip := 0.0
const COIL := {"a_thrust": Vector3(-0.03, -0.02, -0.34), "a_slam": Vector3(0.02, 0.10, -0.30), "a_combo": Vector3(0.0, 0.06, -0.32)}
func _draw_back(d: float) -> void:
	if not _held and rig.time >= float(atk.hold[0]) - CREEP + 0.02:
		_held = true; var w := randf_range(atk.hold[1], atk.hold[2]); if w > 0.06: _hold = w + CREEP; _hold_all = _hold
	if _hold > 0.0:
		_hold -= d; var k := 1.0 - _hold / _hold_all; rig.speed = maxf(0.25, CREEP / _hold_all); _coil = move_toward(_coil, 0.55 + 0.45 * k, d * 4.5)
		if _hold <= 0.0: rig.speed = 1.0; _dip = 0.1; rig.mods.kick_dip(0.8)
	elif _dip > 0.0: _dip -= d; _coil = move_toward(_coil, 1.25, d * 6.0)
	elif _coil > 0.0: _coil = move_toward(_coil, 0.0, d * 11.0)
	var c: Vector3 = COIL.get(String(atk.c), Vector3(0, 0, -0.3)); rig.mods.pull = c * _coil + Vector3(0, 0.008, 0.004) * sin(_hold * 14.0) * _coil; rig.mods.body_off = Vector3(0, -0.02, -0.07) * _coil
## Iron and oak answer: a blocked blade stops where it met the shield, springs back the way it came and the arm needs a moment. A long string may go on from the other side.
var _rb := -1.0; var _rb_len := 0.17; var _rb_rest := 0.6; var _rb_next := false; var _rb_from := 0.0
func _bounce(h: HitInfo) -> void:
	if ai != A.ATTACK or _rb >= 0.0 or rig.clip == &"": return
	_blades_off(); _trail_on(false); _rb_next = false; _rb_from = rig.time; _hold = 0.0
	for q: Array in rig.m.get("hit", []):
		if float(q[0]) <= rig.time: _rb_from = float(q[1]) + 0.02
		else: _rb_next = true
	_rb = 0.0; _rb_len = 0.2 if h.heavy else 0.16; _rb_rest = clampf((float(rig.m.get("cancel", rig.length)) - rig.time) * 0.8, 0.45, 0.95); knock -= global_basis.z * (1.7 if kind == "vigil" else 2.3); _recoil_arm(h, 5.0)
func _recoil_arm(h: HitInfo, k: float) -> void: var v := global_basis.orthonormalized().inverse() * h.dir; rig.mods.kick_arm((-v + Vector3(0, 0.15, -0.35)) * k); rig.mods.flinch(Vector3(-v.z, 0, v.x).normalized(), 3.0)
func _rebound(d: float) -> void:
	_rb += d; rig.root_scale = 0.0
	if rig.clip == &"":
		if _rb >= _rb_len + _rb_rest: _rb = -1.0; _after_attack()
		return
	rig.speed = -1.2 * (1.0 - smoothstep(0.45, 1.0, _rb / _rb_len))
	if _rb < _rb_len: return
	rig.speed = 1.0
	if _rb_next and randf() < 0.6 and target and not target.dead and dist() < 3.0 and _live(): _rb = -1.0; rig.root_scale = 1.0; rig.play(StringName(atk.c), 0.26, 1.0, _rb_from); return
	rig.stop(0.34)
func _take_aim(speed: float, d: float) -> void:
	if speed <= 0.0: return
	var i := 0; var h: Array = rig.m.get("hit", [])
	while i < h.size() - 1 and rig.time > float(h[i][1]): i += 1
	var v := (target.global_position - global_position).slide(Vector3.UP); turn_to(v.rotated(Vector3.UP, -asin(clampf(_num("aim", i) / maxf(v.length(), 1.2), -0.6, 0.6))), speed, d)
func _root_left(until: float) -> float: return absf(rig._root_at(until).z - rig._root_at(rig.time).z)
func _chain() -> bool:
	if not atk.has("next") or puppet or not _live(): return false
	var n: Dictionary = atk.next; atk = atk.duplicate(); atk.erase("next")
	for c: String in n:
		var a := attack_named(c)
		if randf() < float(n[c]) and dist() >= float(a.r[0]) * 0.8 and dist() <= float(a.r[1]) and angle_to_target() < 70.0 and Vfx.now >= mercy and target.st != Player.S.DOWN: a = a.duplicate(); a.erase("next"); _begin_attack(a, 0.24); return true
	return false
func _after_attack() -> void:
	rig.stop(0.28); _cd = randf_range(D.cool[0], D.cool[1]); _to(A.CIRCLE if dist() < float(D.circle[1]) + 1.0 else A.CHASE)
func _end_attack() -> void:
	_blades_off(); tokens.erase(self); _hold = 0.0; _rb = -1.0; _coil = 0.0; _dip = 0.0; rig.mods.pull = Vector3.ZERO; rig.mods.body_off = Vector3.ZERO; rig.speed = 1.0; rig.root_scale = 1.0
	if is_instance_valid(trail): trail.call("stop")
	if atk.has("eyes") and not dead: eyes(1.0, 0.4)

# ---------- offence ----------
func _on_pose() -> void:
	if trace == null: return
	trace.step(); foot_trace.step()
	if haft_trace: haft_trace.step() # after the blade: same swing, same list of victims
func _on_event(k: StringName, data: Variant) -> void:
	match k:
		&"swoosh": if ai == A.ATTACK: Sfx.play_at(D.whoosh, weapon_node.global_transform * Vector3(0, 0.7, 0)); _trail_on(true)
		&"hit_on": if ai == A.ATTACK and not atk.is_empty() and not atk.get("ranged", false): _hit_begin(int(data.i), String(data.src))
		&"hit_off": _blades_off(); _trail_on(false)
		&"step": _step_down(int(data))
		&"fx": fx(data)
func _trail_on(on: bool) -> void: if is_instance_valid(trail): trail.call("start" if on else "stop")
func _step_down(foot := 0) -> void:
	if D.step == "" or ai in [A.DEAD, A.VICTIM]: return
	Sfx.play_at(D.step, global_position, -5.0 if _vel.length() < 2.0 else -1.5)
	if Vfx.cam_dist(global_position) < 16.0:
		var r := _ray(global_position + Vector3.UP * 0.4, global_position + Vector3.DOWN * 0.4); _surf = StringName((r.collider as Node).get_meta("surface", "stone")) if r else &"stone"
		Vfx.footstep(rig.bone_pos(&"ball_l" if foot == 0 else &"ball_r"), _surf, 0.45 if kind == "bones" else 0.8)
func _num(k: String, i: int) -> float: var x: Variant = atk.get(k, 0.0); return float(x[mini(i, x.size() - 1)]) if x is Array else float(x)
func hit_info(i := 0) -> HitInfo:
	var hv: bool = atk.get("heavy", false)
	return HitInfo.make(self, {"damage": _num("dmg", i), "poise": _num("poise", i), "stamina": _num("st", i), "parryable": atk.get("parry", false), "heavy": hv, "launch": atk.get("launch", false), "kind": atk.get("kind", &"slash"), "knockback": float(atk.get("push", 1.6 if hv else 0.7))})
func _hit_begin(i: int, src: String) -> void:
	var h := hit_info(i)
	if src.begins_with("foot"): foot_trace.begin(h); return
	trace.begin(h); _trail_on(true)
	if haft_trace: var w := h.copy(); w.damage *= 0.5; w.poise *= 0.6; w.stamina *= 0.6; w.heavy = false; w.launch = false; w.kind = &"blunt"; haft_trace.begin(w)
func _blades_off() -> void:
	trace.end(); foot_trace.end()
	if haft_trace: haft_trace.end()
func fx(f: Dictionary) -> void:
	var p := global_position; var tip := trace.tip()
	match String(f.id):
		"slam", "ground", "impact": var g := Vector3(tip.x, p.y, tip.z); Vfx.crack(g, 1.1, 0.5, 6.0); Vfx.dust(g, 1.4, global_basis.z); Vfx.shockwave(g, 2.2, 0.28, Color(0.9, 0.75, 0.6)); Game.shake(0.42, g); Sfx.play_at("halberd_impact", g)
		"spark_ground": Vfx.sparks(Vector3(tip.x, p.y + 0.04, tip.z), (global_basis.z + Vector3.UP * 0.7).normalized(), 9, 5.0, 0.4); Sfx.play_at("hit_stone", tip, -9.0, 1.2)
		"blade_scrape": Vfx.sparks(Vector3(tip.x, p.y + 0.04, tip.z), Vector3.UP, 8, 3.5, 0.6); Sfx.play_at("sword_drag", tip, -8.0, 1.3)
		"land_dust": Vfx.dust(p + global_basis.z * 0.3, 0.7, global_basis.z); Sfx.play_at("step_bone", p, 2.0, 0.8); Sfx.play_at("skeleton_rattle", p, -2.0)
		"butt_strike": var b := weapon_node.global_transform * Vector3(0, -0.85, 0); b.y = p.y; Vfx.dust(b, 0.5, Vector3.ZERO); Sfx.play_at("halberd_impact", b, -6.0); Game.shake(0.1, b)
		"kneel", "knees": Sfx.play_at("foley", p); Sfx.play_at("land", p, -4.0, 0.85); Vfx.dust(p + global_basis.z * 0.2, 0.7, Vector3.ZERO); Game.shake(0.12, p)
		"fist_chest": Sfx.play_at("block_metal", p + Vector3.UP * 1.4, -9.0, 0.8)
		"body_fall": Sfx.play_at("death_fall", p); Vfx.dust(rig.bone_pos(&"spine_02"), 1.0, Vector3.ZERO); Game.shake(0.14, p)
func _on_trace(p: Combatant, res: int, h: HitInfo) -> void:
	match res:
		HitInfo.Result.HIT:
			Game.hitstop(self, p, 0.1 if h.heavy else 0.06); mercy = Vfx.now + (0.75 if h.heavy else 0.45)
			if h.kind == &"blunt": Sfx.play_at("hit_armour", h.point, -3.0, 0.8)
		HitInfo.Result.BLOCKED, HitInfo.Result.GUARD_BROKEN:
			Game.hitstop(self, p, 0.08 if h.heavy else 0.055); if res == HitInfo.Result.BLOCKED: _bounce(h)
		HitInfo.Result.PARRIED: _recoil_arm(h, 6.5)

# ---------- defence ----------
func set_guard(on: bool) -> void:
	on = on and shield_node != null and rig.has(StringName(D.clips.get("guard", ""))) and _guard_st > 8.0 and not dead
	if on == guarding: return
	guarding = on; _guard_t = 0.0; rig.upper(StringName(D.clips.guard) if on else &"", 0.18)
func _shielded(h: HitInfo) -> bool: return guarding and _guard_t > 0.1 and ai in [A.CIRCLE, A.CHASE] and h.blockable and h.kind != &"fire" and global_basis.z.dot(-h.dir.slide(Vector3.UP).normalized() if h.attacker == null else (h.attacker.global_position - global_position).slide(Vector3.UP).normalized()) > 0.25
func filter_hit(h: HitInfo) -> int:
	if ai in [A.SLEEP, A.VICTIM]: return HitInfo.Result.IGNORED
	if not _shielded(h): return HitInfo.Result.HIT
	_guard_st -= h.stamina if not h.heavy else 100.0
	if _guard_st <= 0.0: # shield knocked aside: wide open
		_guard_st = 0.0; set_guard(false); Sfx.play_at("guard_break", h.point); Vfx.impact(h, HitInfo.Result.GUARD_BROKEN, &"wood"); knock += h.dir.slide(Vector3.UP).normalized() * 2.4; _open_t = 1.0; _reel(StringName(D.clips.stagger), h, false); return HitInfo.Result.BLOCKED
	if rig.has(StringName(D.clips.get("guard_hit", ""))): rig.replay_upper(StringName(D.clips.guard_hit), 0.05); later(0.34, func() -> void: if guarding: rig.upper(StringName(D.clips.guard), 0.15))
	knock += h.dir.slide(Vector3.UP).normalized() * 2.2; Sfx.play_at("block_wood" if kind == "bones" else "block_metal", h.point); Vfx.impact(h, HitInfo.Result.BLOCKED, &"wood"); _cd = minf(_cd, 0.3); _mode = M.HOLD; _mode_t = 0.5
	return HitInfo.Result.BLOCKED
func on_hit(h: HitInfo, broke: bool) -> void:
	Sfx.play_at(D.hit_snd, h.point); Vfx.impact(h, HitInfo.Result.HIT, D.surface); Vfx.hit_flash(rig, Color(1.0, 0.75, 0.55), 0.1); if randf() < 0.7 or broke: _shout(D.hurt_voice)
	var ld := global_basis.inverse() * h.dir; rig.mods.flinch(Vector3(ld.z, 0, -ld.x).normalized(), 8.0 if h.heavy else 5.5); knock += h.dir.slide(Vector3.UP).normalized() * h.knockback * 2.4
	if h.burn > 0.0: on_fire = 3.0
	if ai in [A.IDLE, A.PATROL, A.RETURN]: statue = false; eyes(1.0, 0.2); _aware = 0.0; _unseen = 0.0; _seen = target.global_position if target else global_position; _los = true; _to(A.CHASE); Events.enemy_alerted.emit(self)
	if not ai in [A.VICTIM, A.PARRIED, A.SPECIAL, A.RISE] and broke: _break(h)
	elif ai == A.RISE and broke: rig.scrub = -1.0; eyes(1.0, 0.2); _reel(StringName(D.clips.stagger), h, true)
func _break(h: HitInfo) -> void: ## virtual: poise gone
	_reel(StringName(D.clips.stagger) if h.heavy else _side_clip(h), h, h.heavy)
func _side_clip(h: HitInfo) -> StringName:
	var ld := global_basis.inverse() * h.dir; var a := atan2(-ld.x, -ld.z); var k := "hit" if absf(a) < 0.85 else ("hit_b" if absf(a) > 2.3 else ("hit_l" if a > 0.0 else "hit_r"))
	return StringName(D.clips.get(k, D.clips.hit))
## Reel from a blow. `square`: the body is spun round to meet it (inertialized, the feet follow), unless it came from behind.
func _reel(c: StringName, h: HitInfo, square: bool) -> void:
	_to(A.HURT); rig.root_scale = 1.0
	if square and h:
		var want := atan2(-h.dir.x, -h.dir.z); var a := wrapf(want - rotation.y, -PI, PI)
		if absf(a) < 1.9: _turn_keep(a)
		elif rig.has(StringName(D.clips.get("hit_b", ""))): c = StringName(D.clips.hit_b); rig.root_scale = 2.2
	rig.play(c, 0.07 if h and not h.heavy else 0.09)
func _turn_keep(a: float) -> void: rotation.y += a; rig.inert.pre_yaw += -a
func _recovered() -> void: rig.stop(0.22); _cd = randf_range(0.1, 0.6); _open_t = 0.0; _to(A.CIRCLE if dist() < float(D.circle[1]) + 0.5 else A.CHASE)

# ---------- death ----------
func on_death(h: HitInfo) -> void:
	if h: Sfx.play_at(D.hit_snd, h.point); Vfx.impact(h, HitInfo.Result.HIT, D.surface); knock += h.dir.slide(Vector3.UP).normalized() * (3.5 if h.heavy else 2.0)
	if ai == A.VICTIM: _crit_dead = true
	else: _die_now(h)
func _die_now(h: HitInfo) -> void:
	dead = true; _to(A.DEAD); rig.upper(&"", 0.1); rig.scrub = -1.0; rig.speed = 1.0; rig.root_scale = 1.0; collision_layer = 0; collision_mask = 1; invulnerable = false; rig.mods.look_weight = 0.0
	_perish(h); _finish()
## Virtual: the way this one goes. Must end in _vanish().
func _perish(_h: HitInfo) -> void:
	rig.play(StringName(D.clips.death), 0.1); Sfx.play_at(D.death_snd, global_position); later(rig.length + 0.4, _burn_away.bind(1.9))
func _burn_away(time: float, color := Color(1.0, 0.45, 0.15)) -> void: Vfx.dissolve(rig, time, color); later(time + 0.1, _vanish)
func _vanish() -> void: _gone = true; visible = false; _jobs.clear()
func _finish() -> void:
	Events.enemy_died.emit(self); slain.emit(self); var a := ash
	if target and not target.dead: Vfx.ash_orbs(rig.bone_pos(&"spine_03"), target, 10)
	get_tree().create_timer(0.9, false).timeout.connect(func() -> void: Game.add_ash(a); Sfx.play("ash_gain", -4.0)) # owed even if the body is reset or freed meanwhile

# ---------- criticals: victim clips are pinned to the player's clip time, frame for frame ----------
func crit_open() -> bool: return _open_t > 0.0 and ai in [A.PARRIED, A.HURT] and not dead
func backstab_open() -> bool: return not dead and not invulnerable and _grace <= 0.0 and ai in [A.IDLE, A.PATROL, A.ALERT, A.CIRCLE, A.CHASE, A.RETURN, A.HURT]
func on_parried(_p: Combatant) -> void:
	if dead or ai == A.VICTIM: return
	_to(A.PARRIED); set_guard(false); rig.play(StringName(D.clips.get("parried", "parried")), 0.07); rig.root_scale = 1.0; _open_t = float(rig.m.get("cancel", 1.45)) - 0.05; poise = max_poise
func on_deflected(p: Combatant) -> void:
	poise -= 26.0; _poise_t = poise_reset
	if poise <= 0.0 and not dead: poise = max_poise; on_parried(p)
func begin_crit(p: Player, k: String) -> float:
	_to(A.VICTIM); set_guard(false); _crit_dead = false; _crit_cut = false; statue = false; eyes(1.0, 0.2); rig.scrub = -1.0; rig.speed = 1.0; rig.root_scale = 1.0; velocity = Vector3.ZERO; knock = Vector3.ZERO; _vel = Vector2.ZERO
	var v := (p.global_position - global_position).slide(Vector3.UP).normalized(); _turn_keep(wrapf(atan2(v.x, v.z) + (PI if k == "backstab" else 0.0) - rotation.y, -PI, PI))
	rig.play(&"riposted" if k == "riposte" else &"backstabbed", 0.12); _partner = p; return 0.95 if k == "riposte" else 0.8
var _partner: Player
func crit_damage(h: HitInfo) -> void:
	hp = maxf(0.0, hp - h.damage); hit_received.emit(h, HitInfo.Result.HIT); _shout(D.hurt_voice); Vfx.hit_flash(rig, Color(1.0, 0.7, 0.5), 0.16)
	if hp <= 0.0 and not dead: _crit_dead = true; dead = true; died.emit()
func _victim(d: float) -> void:
	var c := rig.clip; var crit := c in [&"riposted", &"backstabbed"]
	if crit and t > d * 1.5: rig.scrub = minf(_partner.rig.time, rig.length) if is_instance_valid(_partner) and _partner.st == Player.S.CRIT and _partner.rig.clip == (&"riposte" if c == &"riposted" else &"backstab") else -1.0
	if crit and not _crit_cut and rig.time >= (1.22 if c == &"riposted" else 1.16): _crit_cut = true; _blade_out(c == &"backstabbed")
	if not rig.done() or ai != A.VICTIM: return
	if _crit_dead: _die_down()
	else: rig.scrub = -1.0; rig.stop(0.25); _to(A.CIRCLE); _cd = 0.6
## Virtual: the blade leaves the body (kick / tear out). Default: the living drop to a knee, can be struck there but not run through again; the dead fall.
func _blade_out(from_behind: bool) -> void:
	if _crit_dead: return
	_to(A.HURT); _open_t = 0.0; _grace = 1.9; poise = max_poise; rig.scrub = -1.0; rig.play(StringName(D.clips.stagger), 0.3, 0.85, 0.4 if from_behind else 0.12); rig.root_scale = 0.0 if from_behind else 1.0
func _die_down() -> void: rig.scrub = -1.0; _to(A.DEAD); collision_layer = 0; collision_mask = 1; Sfx.play_at(D.death_snd, global_position); later(0.5, _burn_away.bind(1.9)); _finish()

## World reset (rest / player death): back to full strength at home, whatever was going on.
func reset() -> void:
	if persistent_dead and dead: return
	_blades_off(); _trail_on(false); if is_instance_valid(trail): trail.call("clear")
	tokens.erase(self); mercy = -1.0; _jobs.clear(); _gone = false; dead = false; invulnerable = false; hp = max_hp; poise = max_poise; _guard_st = D.get("guard_st", 0.0); on_fire = 0.0; atk = {}; _cds.clear(); _last = ""; _lost = 0.0; _unseen = 0.0; _stuck = 0.0; _gloat = false; _los = false; _hold = 0.0; _open_t = 0.0; _grace = 0.0; _path.clear(); _partner = null
	visible = true; rig.visible = true; weapon_node.visible = true; if shield_node: shield_node.visible = true
	collision_layer = 4; collision_mask = 1 | 2 | 4; _vel = Vector2.ZERO; knock = Vector3.ZERO; velocity = Vector3.ZERO; air_time = 0.0; Vfx.undissolve(rig)
	rig.clip = &""; rig.m = {}; rig._open.clear(); rig.scrub = -1.0; rig.speed = 1.0; rig.root_scale = 1.0; rig._stop = 0.0; rig.loco_vel = Vector2.ZERO; guarding = false; rig.upper(&"", 0.0); global_transform = home; rig.reset_blend(); _to_start()
func _exit_tree() -> void: tokens.erase(self); super()
