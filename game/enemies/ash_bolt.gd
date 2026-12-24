class_name AshBolt extends Node3D
## The Cantor's homing knot of ash. Slow to turn: roll through it, sidestep late, or take it on a shield. Dies on walls, on a hit, or of old age.
var from: Combatant; var info: HitInfo; var target: Combatant; var vel := Vector3.ZERO; var top := 10.5; var turn := 78.0; var life := 3.6; var delay := 0.0
var _vis: Node3D; var _loop: Node; var _done := {}; var _t := 0.0; var _over := false; var near := INF ## closest approach, for tests
static func fire(by: Combatant, parent: Node, pos: Vector3, dir: Vector3, h: HitInfo, at: Combatant, wait := 0.0) -> AshBolt:
	var b := AshBolt.new(); b.from = by; b.info = h; b.target = at; b.vel = dir.normalized() * 5.0; b.delay = wait; b.top_level = true; parent.add_child(b); b.global_position = pos; b._aim(); return b
func _ready() -> void:
	process_priority = 12; _vis = Vfx.ash_bolt(1.0); add_child(_vis); _loop = Sfx.loop_on("necro_loop", self); Events.world_reset.connect(queue_free); add_to_group("bolts")
func _aim() -> void: if vel.length() > 0.1: look_at(global_position + vel, Vector3.UP if absf(vel.normalized().y) < 0.98 else Vector3.RIGHT, true)
func _process(d: float) -> void:
	d = minf(d, 0.05)
	if _over or d <= 0.0: return
	_t += d
	if not is_instance_valid(from) or from.dead: _end(Vector3.UP); return # his will goes out with him
	if is_instance_valid(target) and not target.dead:
		var to := target.global_position + Vector3.UP * 1.12 - global_position; near = minf(near, to.length())
		if to.normalized().dot(vel.normalized()) > 0.15 and _t < 2.2: # once it has gone past it never turns back
			var a := vel.angle_to(to)
			if a > 0.001: vel = vel.rotated(vel.cross(to).normalized(), minf(a, deg_to_rad(turn) * d))
	vel = vel.normalized() * minf(top, vel.length() + 11.0 * d); var a := global_position; var b := a + vel * d
	if Combat.bolt(from, a, b, 0.2, info, _done): global_position = b; _end(-vel.normalized()); return
	var w := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b + vel.normalized() * 0.12, 1))
	if w: global_position = w.position; _end(w.normal); return
	global_position = b; _aim()
	if _t > life: _end(Vector3.UP)
func _end(n: Vector3) -> void:
	_over = true; remove_from_group("bolts"); Sfx.play_at("necro_impact", global_position); Sfx.fade_out(_loop, 0.2); _vis.call("hit", n); get_tree().create_timer(0.8, false).timeout.connect(queue_free)
