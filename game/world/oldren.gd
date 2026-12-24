class_name Oldren extends Interactable
## The old blind watcher beside the first Oathflame. Five lines, one per press; he turns to whoever speaks to him. Progress in the flag "oldren_<n>".
## While they talk the lens leaves the knight's back and stands beside his shoulder (class Lens); walking away, a blow or a foe gives it back at once.
var world: World; var rig: Node3D; var ap: AnimationPlayer; var line := 0; var _busy := false; const N := 5; const CLOSE := 3 ## the line that is worth a closer look
var lens: Lens; var key: OmniLight3D; var _turn := 0.0; var _tok := 0; var _since := 0.0; var _still: Tween
func _ready() -> void:
	text = "Speak"; radius = 2.4; rig = (load("res://char/oldren.glb") as PackedScene).instantiate(); rig.position.y = 0.02; add_child(rig); ap = rig.find_child("AnimationPlayer", true, false)
	for a in ap.get_animation_list(): ap.get_animation(a).loop_mode = Animation.LOOP_LINEAR if a in ["idle", "look", "talk"] else Animation.LOOP_NONE
	ap.play("idle"); ap.animation_finished.connect(func(_a: StringName) -> void: ap.play("idle", 0.6)); while line < N and Game.flag("oldren_%d" % (line + 1)): line += 1
	var b := StaticBody3D.new(); b.collision_layer = 4; b.collision_mask = 0; var c := CapsuleShape3D.new(); c.radius = 0.38; c.height = 1.9; var o := b.create_shape_owner(b); b.shape_owner_set_transform(o, Transform3D(Basis(), Vector3(0, 0.95, 0))); b.shape_owner_add_shape(o, c); add_child(b)
	key = OmniLight3D.new(); key.light_color = Color(1.0, 0.82, 0.60); key.omni_range = 3.4; key.omni_attenuation = 1.1; key.light_specular = 0.7; key.light_volumetric_fog_energy = 0.0; key.light_energy = REST; key.position = Vector3(0.85, 1.35, 1.25); key.distance_fade_enabled = true; key.distance_fade_begin = 40.0; key.distance_fade_length = 10.0; add_child(key) # what his candles throw on him, before any flame is kindled
	lens = Lens.new(); lens.o = self; add_child(lens)
const REST := 0.60
func _process(d: float) -> void:
	super(d)
	var p := Game.player; var want := 0.0
	if lens.on and is_instance_valid(p): want = wrapf(atan2(p.global_position.x - global_position.x, p.global_position.z - global_position.z) - rotation.y, -PI, PI)
	if absf(_turn - want) > 0.001: _turn = want + (_turn - want) * exp(-3.2 * d); rig.rotation.y = _turn
	key.light_energy = lerpf(REST, 1.6, lens.k)
func interact(p: Player) -> void:
	super(p)
	if _busy and Time.get_ticks_msec() * 0.001 - _since < 0.7: return # he stays the nearest thing to use while he speaks: a second press must not sit the player down at the flame
	_tok += 1; var tok := _tok; _busy = true; text = ""; _since = Time.get_ticks_msec() * 0.001; var i := mini(line + 1, N); line = i; Game.set_flag("oldren_%d" % i); ap.play("talk", 0.5); lens.open(p, i == CLOSE); _stand(p)
	var d := Voice.say("s%02d" % i, self); world.talked.emit(i); await get_tree().create_timer(d, false).timeout
	if tok != _tok: return # the next press came first
	ap.play("bow" if i == N else "look", 0.6); await get_tree().create_timer(0.4, false).timeout
	if tok != _tok: return
	_busy = false; text = "Speak"
	if i == N: await get_tree().create_timer(1.6, false).timeout; if tok == _tok: lens.close()
## He takes the distance of a talk: 1.6 m, eye to eye.
func _stand(p: Player) -> void:
	var v := (p.global_position - global_position).slide(Vector3.UP); if v.length() < 0.05: v = global_basis.z
	var L := v.length(); var to := clampf(L, 1.55, 2.0); var m := v.normalized() * (to - L); var yaw := atan2(-v.x, -v.z); if p.test_move(p.global_transform.translated(Vector3.UP * 0.08), m): m = Vector3.ZERO
	if _still: _still.kill()
	_still = create_tween().set_parallel().set_trans(Tween.TRANS_SINE); _still.tween_property(p, "rotation:y", p.rotation.y + wrapf(yaw - p.rotation.y, -PI, PI), 0.35)
	if m.length() > 0.02: _still.tween_property(p, "global_position", p.global_position + m, 0.45)

## Over the shoulder. The souls camera keeps running underneath, this one only lays its own view over it, so there is nothing to give back.
class Lens extends Node:
	var o: Oldren; var on := false; var k := 0.0; var _k := 0.0; var close_up := false; var _s := 1.0; var _hp := 0.0; var _x := Transform3D(); var _t := 0.0; var _eye := Vector3.INF; var _fresh := true
	func _ready() -> void: process_priority = 54 # after the souls camera (50), before the director (55)
	func open(p: Player, near: bool) -> void:
		if not on: _hp = p.hp; _fresh = true
		if near != close_up or not on: _t = 0.0
		on = Game.cam.lock == null; close_up = near
	func close() -> void:
		on = false
		if o._still: o._still.kill()
	func _pose(p: Player) -> Array: ## [eye, look, fov] of the shot now running
		var a := o.global_position; var v := (p.global_position - a).slide(Vector3.UP); if v.length() < 0.2: v = o.global_basis.z
		var f := v.normalized(); var r := Vector3.UP.cross(f); var L := v.length(); var push := 1.0 - exp(-_t * 0.10) # a slow creep towards him
		if _fresh: # the side of his shoulder with the clearer view, else the one away from the fire
			_fresh = false; _s = 1.0; var best := INF
			for s: float in [-1.0, 1.0]:
				var e := a + f * (L + 1.25) + r * s * 0.85 + Vector3.UP * 1.72; var q := PhysicsRayQueryParameters3D.create(p.global_position + Vector3.UP * 1.6, e, 1); var c := (4.0 if p.get_world_3d().direct_space_state.intersect_ray(q) else 0.0) + (0.0 if s < 0.0 else 1.0)
				if c < best: best = c; _s = s
		if close_up: return [a + f * lerpf(1.30, 1.15, push) + r * _s * 0.52 + Vector3.UP * 1.66, a + r * _s * -0.05 + Vector3.UP * 1.66, 34.0]
		return [a + f * (L + lerpf(1.25, 1.05, push)) + r * _s * 0.86 + Vector3.UP * 1.74, a - r * _s * 0.26 + Vector3.UP * 1.50, 35.0]
	func _process(d: float) -> void:
		var p := Game.player; var g := Game.cam
		if not is_instance_valid(p) or not is_instance_valid(g) or g.cine or Game.state == Game.State.CUTSCENE: on = false; _k = 0.0; k = 0.0; return
		if on:
			var far := (p.global_position - o.global_position).slide(Vector3.UP).length() > 2.9; var foe := false
			for c: Combatant in Combat.actors: if c.team != p.team and not c.dead and c.global_position.distance_squared_to(p.global_position) < 36.0 and c.visible: foe = true
			if far or foe or p.st != Player.S.FREE or p.hp < _hp or g.lock != null or p.guarding or _wants(p): close()
		_k = move_toward(_k, 1.0 if on else 0.0, d / 0.6); k = _k * _k * (3.0 - 2.0 * _k); _t += d
		if k <= 0.0: return
		var e := _pose(p); var x := Transform3D(Basis.looking_at(((e[1] as Vector3) - (e[0] as Vector3)).normalized()), e[0]); var c := g.cam
		if on and k >= 1.0: g.yaw = lerp_angle(g.yaw, atan2(p.global_position.x - o.global_position.x, p.global_position.z - o.global_position.z), 1.0 - exp(-4.0 * d)) # when the lens goes home it finds the knight's back
		c.global_transform = c.global_transform.interpolate_with(x, k); c.fov = lerpf(c.fov, float(e[2]), k)
	func _wants(p: Player) -> bool: return (p.auto.get("move", Vector2.ZERO) as Vector2).length() > 0.3 if p.auto else Input.get_vector("move_l", "move_r", "move_f", "move_b", 0.3).length() > 0.3
