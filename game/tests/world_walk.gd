extends Node3D
## Walks the level with the real player and the real camera. args: --part=main|loop  --fast (sprint)  --roll (rolls all the way)  --foes (keep enemies)
## main: grave to arena through the fog gate | loop: ward, side stair, rampart, bastion, viaduct, yard, shortcut gate  (walls: world_probe.gd)
var A := {"part": "main", "from": "0", "to": "999"}; var w: World; var p: Player; var c: SoulsCamera; var bad := 0; var dist := 0.0; var clip := 0; var frames := 0; var cam_near := 0; var _last := Vector3.ZERO; var rolls := 0; var rolled := 0
const TAIL: Array = [Vector2(0, 78), Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22), Vector2(0, 13), Vector2(0, 2), Vector2(0.4, -8), Vector2(0, -18.5), Vector2(0, -27), Vector2(0, -38.5), Vector2(0, -51), Vector2(1.5, -60), Vector2(0, -69), Vector2(0, -77), Vector2(-9, -78.4), Vector2(-3, -82), Vector2(0, -85), Vector2(0, -92), Vector2(0, -106.6)]
const LOOP: Array = [Vector2(0, 0.5), Vector2(9, 1.5), Vector2(15.6, 8), Vector2(16, 13.7), Vector2(19.95, 13.7), Vector2(19.95, 2.5), Vector2(19.95, -9), Vector2(23.8, -9.4), Vector2(24, 8), Vector2(24, 14), Vector2(26.4, 19.8), Vector2(24, 25.2), Vector2(24, 28), Vector2(24, 60), Vector2(24, 88), Vector2(24.2, 96), Vector2(18, 94.4), Vector2(14.3, 94.2)]
const SOUTH: Array = [Vector2(24, -12), Vector2(24, -30), Vector2(24, -45), Vector2(20, -52), Vector2(8, -58)]
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--"): var i := a.find("="); A[a.substr(2, (i if i > 0 else a.length()) - 2)] = a.substr(i + 1) if i > 0 else "1"
	w = (load("res://world/world.tscn") as PackedScene).instantiate(); w.auto_area = false; w.with_foes = A.has("foes"); add_child(w)
	if not w.ready_: await w.built
	p = Player.new(); add_child(p); p.global_transform = w.spawn; c = SoulsCamera.new(); c.target = p; add_child(c); p.auto = {"world": true}; Game.state = Game.State.PLAYING; c.snap(); await _f(20); _last = p.global_position; print("built ", w.stats)
	match A.part:
		"main": await _main()
		"loop": await _loop()
	print("process %.2f ms, physics %.2f ms, last frames" % [Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0])
	print("%s: %d problems, %.0f m walked, %d frames, camera inside solid %d, camera closer than 0.9 m %d, rolls asked %d, frames rolling %d" % [A.part, bad, dist, frames, clip, cam_near, rolls, rolled]); get_tree().quit()
func _f(n: int) -> void: for i in n: await get_tree().physics_frame; _watch()
func _watch() -> void:
	frames += 1; if p.st == Player.S.ROLL: rolled += 1
	var g := p.global_position; dist += minf(1.0, Vector2(g.x - _last.x, g.z - _last.z).length()); _last = g
	var q := PhysicsPointQueryParameters3D.new(); q.position = c.cam.global_position; q.collision_mask = 1 | 8
	if not get_world_3d().direct_space_state.intersect_point(q, 1).is_empty(): clip += 1; if clip % 60 == 1: print("  camera in solid at ", c.cam.global_position, " player ", g)
	if c.cam.global_position.distance_to(g + Vector3.UP * 1.55) < 0.9: cam_near += 1
func hill() -> Array: # the drawn path, read back from the cobbles of the generator
	return [Vector2(3, 153), Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-7.5, 131), Vector2(-4, 122), Vector2(3.5, 115), Vector2(4, 108), Vector2(1, 101), Vector2(0, 94), Vector2(0, 87)]
## Steers to a point; false when no progress for 2 s.
func go(t: Vector2, sprint := false, tol := 0.7, limit := 900) -> bool:
	var still := 0; var best := INF
	for i in limit:
		var v := t - Vector2(p.global_position.x, p.global_position.z); var L := v.length()
		if L < tol: p.auto = {"world": true}; return true
		if L < best - 0.05: best = L; still = 0
		else: still += 1
		if still > 120: break
		var tap := A.has("roll") and i % 75 == 40 # a roll every 1.25 s, thrown sideways every other time: into walls, off ledges, down stairs
		if tap: rolls += 1
		var dir := v.normalized(); if tap and rolls % 2: dir = dir.rotated(1.1 if rolls % 4 == 1 else -1.1)
		p.auto = {"world": true, "move": dir, "hold": {"dodge": sprint and not tap and i % 75 not in [39, 40, 41, 42]}, "press": {"dodge": tap or (sprint and (i == 0 or i % 75 == 44))}, "release": {"dodge": A.has("roll") and i % 75 == 41}}
		c.yaw = lerp_angle(c.yaw, atan2(-v.x, -v.y), 0.06); await _f(1)
	p.auto = {"world": true}; bad += 1; print("  STUCK at %s on the way to %s, state %d floor %s" % [p.global_position, t, p.st, p.is_on_floor()]); p.global_position = Vector3(t.x, _y(t), t.y); await _f(10); return false
func _y(t: Vector2) -> float: # floor below, from just above the head of the last known height
	var r := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(t.x, p.global_position.y + 3.2, t.y), Vector3(t.x, -30, t.y), 1)); return r.position.y + 0.05 if r else p.global_position.y
func _main() -> void:
	var fast := A.has("fast")
	for t: Vector2 in hill() + TAIL: await go(t, fast and t.y > -80); print("  ", t, "  y ", snappedf(p.global_position.y, 0.01), "  ", p.surface())
	p.auto = {"world": true}; await _f(60); print("gate prompt: ", p.interactable == w.fog_gate); var ok := [false]; w.fog_passed.connect(func() -> void: ok[0] = true); p.auto = {"world": true, "press": {"interact": true}}; await _f(2); p.auto = {"world": true}
	for i in 400: await _f(1); if ok[0]: break
	print("fog passed: ", ok[0], "  at ", p.global_position); if not ok[0]: bad += 1
	for a in 12: await go(Vector2(sin(a * 0.55), cos(a * 0.55)) * 18.0 + Vector2(0, -132), fast, 1.2)
	await go(Vector2(0, -132)); print("arena centre reached: ", p.global_position, " ", p.surface())
func _loop() -> void:
	p.global_transform = Transform3D(Basis(Vector3.UP, PI), Vector3(0, -3.9, 4)); c.snap(); await _f(10)
	for t: Vector2 in LOOP: await go(t, A.has("fast")); print("  ", t, "  y ", snappedf(p.global_position.y, 0.01))
	await _f(10); print("gate prompt: ", p.interactable == w.gate); p.auto = {"world": true, "press": {"interact": true}}; await _f(2); p.auto = {"world": true}; await _f(300)
	await go(Vector2(8, 94.6)); await go(Vector2(0, 95)); print("back at the flame, gate open: ", w.gate.open)
	p.global_position = Vector3(24, 4.05, -9); await _f(5); for t: Vector2 in SOUTH: await go(t, A.has("fast")); print("  ", t, "  y ", snappedf(p.global_position.y, 0.01))
