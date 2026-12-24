class_name Combatant extends CharacterBody3D
## Base of player, enemies and boss. Forward is +Z. Everything ticks in _process (render rate) for latency-free feel.
signal died
signal hit_received(info: HitInfo, result: int)
@export var team := 1                ## 0 = player side, 1 = enemies
var display_name := ""
var max_hp := 100.0; var hp := 100.0
var max_poise := 30.0; var poise := 30.0; var poise_reset := 3.0; var _poise_t := 0.0
var hyper := 0.0                     ## 0..1 fraction of poise damage ignored right now
var iframes := false; var invulnerable := false; var dead := false
var body_radius := 0.38; var hurt_radius := 1.2
var rig: ActorRig
var _segs: Array[PackedVector3Array] = []; var _segs_frame := -1
func _enter_tree() -> void: Combat.register(self)
func _exit_tree() -> void: Combat.unregister(self)
func forward() -> Vector3: return global_basis.z
func hurt_center() -> Vector3: return global_position + Vector3.UP * hurt_radius * 0.8
func lock_point() -> Vector3: return rig.bone_pos(&"spine_02") if rig and rig.ready_ok else hurt_center()
func hurt_segments() -> Array[PackedVector3Array]:
	var f := Engine.get_process_frames()
	if f != _segs_frame and rig and rig.ready_ok: _segs = rig.hurt_segments(); _segs_frame = f
	return _segs
func tick_poise(d: float) -> void:
	if poise < max_poise:
		_poise_t -= d
		if _poise_t <= 0.0: poise = max_poise
## Virtual: guards / parries / dodges are decided here before damage. Return a Result other than HIT to absorb.
func filter_hit(_info: HitInfo) -> int: return HitInfo.Result.HIT
## Virtual: react. `broke` = poise broken.
func on_hit(_info: HitInfo, _broke: bool) -> void: pass
func on_death(_info: HitInfo) -> void: pass
func receive_hit(info: HitInfo) -> int:
	if dead or invulnerable: return HitInfo.Result.IGNORED
	if iframes: hit_received.emit(info, HitInfo.Result.DODGED); return HitInfo.Result.DODGED
	var r := filter_hit(info)
	if r == HitInfo.Result.HIT:
		var before := poise; poise -= info.poise * (1.0 - hyper); _poise_t = poise_reset
		hp = maxf(0.0, hp - info.damage); var broke := poise <= 0.0 and before > 0.0
		if hp <= 0.0: dead = true
		hit_received.emit(info, r)
		if dead: on_death(info); died.emit()
		else:
			on_hit(info, broke)
			if broke: poise = max_poise
	else: hit_received.emit(info, r)
	return r
## Move by root motion (world metres this frame) + extra velocity (m/s). `d` is the actor's own (hit-stopped) delta; move_and_slide uses the frame delta.
var grav := 26.0; var air_time := 0.0; var float_mode := false
func move_actor(root_world: Vector3, extra: Vector3, d: float) -> void:
	var pd := get_process_delta_time()
	if pd <= 0.0: return
	var vy := velocity.y
	if float_mode: vy = 0.0
	elif is_on_floor(): vy = -2.0; air_time = 0.0
	else: vy -= grav * d; air_time += d
	velocity = (root_world + extra * d) / pd
	if float_mode: move_and_slide(); return
	velocity.y = vy * (d / pd) if root_world.y <= 0.0 else root_world.y / pd
	move_and_slide(); velocity.y = vy
func turn_to(dir: Vector3, deg_per_s: float, d: float) -> float:
	dir = dir.slide(Vector3.UP)
	if dir.length_squared() < 0.0001: return 0.0
	var want := atan2(dir.x, dir.z); var diff := wrapf(want - rotation.y, -PI, PI); rotation.y += clampf(diff, -deg_to_rad(deg_per_s) * d, deg_to_rad(deg_per_s) * d)
	return wrapf(want - rotation.y, -PI, PI)
