extends Node3D
## Wall probe without animation: a body with the player's capsule, slopes, snap and gravity runs (6.6 m/s) from a dense set of points along every route into 16 directions, bounces along the
## walls and must a) never fall out of the level, b) never end in a place it cannot leave. Many slides per physics frame, so the whole level takes seconds. args: --step=2.5 --dirs=16 --skip=0 (points left out) --routes=0,1 | --at=x,y,z | --holes=1
const DT := 1.0 / 60.0
var b := CharacterBody3D.new(); var w: World; var vy := 0.0; var bad := 0; var runs := 0; var slides := 0; var worst := {}; var A := {"step": "2.5", "dirs": "16"}; var fall0 := 0.0; var maxfall := 0.0; var reach := {}
const ROUTES := [[[3, 153, 15], [2.2, 149, 14.7], [-3.5, 140, 12.3], [-7.5, 131, 10], [-4, 122, 7.6], [3.5, 115, 5.2], [4, 108, 3.1], [1, 101, 1.1], [0, 94, 1], [0, 87, .5], [0, 78, 0], [0, 13, 0], [0, 4, -4], [0, -28.6, -4], [0, -37, 0], [0, -41, 0], [0, -49, 4], [0, -69.8, 4], [0, -74, 6], [0, -85.6, 6], [0, -90, 8], [0, -107.5, 8]],
	[[0, 1, -4], [15.6, 6, -4], [15.6, -14, -4], [10, -26, -4], [-12, -26, -4], [-14, -14, -4], [-12, 10, -4], [-18.9, 12, -4], [-18.8, -26, -4]], [[16, 13.7, -4], [19.95, 13.7, -4], [19.95, 12.1, -4], [19.95, 4, 0], [19.95, 1, 0], [19.95, -7, 4], [19.95, -9, 4], [24, -9, 4], [24, 12, 4], [24, 25, 4], [24, 88, 4], [24, 90, 4], [24, 96, 1], [16, 94.4, 1]],
	[[24, -9, 4], [24, -44, 4], [20, -50, 4], [-20, -52, 4], [-20, -68, 4], [22, -68, 4]], [[20, -78, 6], [-20, -78, 6], [-20, -90, 6], [22, -90, 6]], [[-4, -39, 0], [-18, -38, 0], [-18, -32, 0]], [[6, -39, 0], [19, -38, 0], [18, -32, 0]], [[0, -111.5, 8], [0, -132, 8], [18, -132, 8], [0, -150, 8], [-18, -132, 8], [-12, -118, 8]], [[27, 13, 4], [27, 23, 4], [20, 22, 4]], [[-10, 96, 1], [6, 97, 1], [8, 86, 1], [-9, 86, 1]], [[14, 150, 14], [14, 120, 4], [8, 106, 2], [-10, 110, 4], [-14, 128, 10], [-12, 150, 15]]]
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--") and "=" in a: A[a.substr(2, a.find("=") - 2)] = a.substr(a.find("=") + 1)
	w = (load("res://world/world.tscn") as PackedScene).instantiate(); w.auto_area = false; w.with_foes = false; add_child(w)
	if not w.ready_: await w.built
	var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.34; c.height = 1.75; cs.shape = c; cs.position.y = 0.885; b.add_child(cs); b.collision_layer = 0; b.collision_mask = 5; b.floor_snap_length = 0.45; b.floor_max_angle = deg_to_rad(52); add_child(b); Engine.max_physics_steps_per_frame = 1; await get_tree().physics_frame; await get_tree().physics_frame
	if A.has("at"): # names what stands around one spot: --at=x,y,z
		var f: PackedFloat64Array = String(A.at).split_floats(","); var q := PhysicsShapeQueryParameters3D.new(); var sp := SphereShape3D.new(); sp.radius = 0.9; q.shape = sp; q.transform.origin = Vector3(f[0], f[1] + 1.0, f[2]); q.collision_mask = 0xffff
		for h: Dictionary in get_world_3d().direct_space_state.intersect_shape(q, 32):
			var co: CollisionObject3D = h.collider; var ow := co.shape_find_owner(h.shape); var sh := co.shape_owner_get_shape(ow, 0); var xf := co.global_transform * co.shape_owner_get_transform(ow); print("  ", co.name, " layer ", co.collision_layer, " ", sh.get_class(), " at ", xf.origin, " box ", xf * sh.get_debug_mesh().get_aabb())
		get_tree().quit(); return
	if A.has("holes"): # places inside the level where nothing carries a player: --holes=1
		var sp0 := get_world_3d().direct_space_state; var hit := {}
		for iz in range(-324, 332):
			for ix in range(-52, 60):
				var x := ix * 0.5 + 0.13; var z := iz * 0.5 + 0.19 # off the grid of the terrain: a ray through a vertex may miss
				if [-2.0, 5.0, 12.0].all(func(y: float) -> bool: return w.area_at(Vector3(x, y, z)) == &""): continue
				if sp0.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x, 70, z), Vector3(x, -14, z), 1)).is_empty(): var k := "%d %d" % [floori(x / 4.0) * 4, floori(z / 4.0) * 4]; hit[k] = int(hit.get(k, 0)) + 1
		print("no ground (4 m cells, x z, samples of 64): ", hit); get_tree().quit(); return
	var t0 := Time.get_ticks_msec(); var pts: Array[Vector3] = []; print("built ", w.stats)
	for ri in ROUTES.size():
		var r: Array = ROUTES[ri]
		if A.has("routes") and not str(ri) in String(A.routes).split(","): continue
		for i in r.size() - 1:
			var a := Vector3(r[i][0], r[i][2], r[i][1]); var z := Vector3(r[i + 1][0], r[i + 1][2], r[i + 1][1]); var n := maxi(1, int(a.distance_to(z) / float(A.step)))
			for k in n: pts.append(a.lerp(z, float(k) / n))
	pts = pts.slice(int(A.get("skip", "0")))
	for p in pts:
		var g := _ground(p)
		if g == Vector3.INF: print("  no ground near ", p); bad += 1; continue
		b.global_position = g; vy = 0.0
		if b.test_move(b.global_transform, Vector3.UP * 0.02): b.global_position += Vector3.UP * 0.1
		for k in int(A.dirs): _probe(g, TAU * (k + 0.3) / int(A.dirs))
		if slides > 9000: slides = 0; await get_tree().physics_frame
		if Time.get_ticks_msec() - t0 > int(A.get("ms", "70000")): print("time is up at ", p); break
	print("points %d, runs %d, problems %d, deepest single fall %.1f m, %d ms" % [pts.size(), runs, bad, maxfall, Time.get_ticks_msec() - t0])
	for q: String in worst: print("  ", q, "  x", worst[q])
	get_tree().quit()
func _ground(p: Vector3) -> Vector3:
	var s := get_world_3d().direct_space_state; var r := s.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 2.4, p + Vector3.DOWN * 3.0, 1))
	if r.is_empty(): r = s.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3.UP * 14.0, p + Vector3.DOWN * 8.0, 1)) # hill slopes: the listed height is only a guess
	return r.position + Vector3.UP * 0.03 if r else Vector3.INF
func _step(v: Vector3) -> void:
	slides += 1; b.velocity = v * (DT / get_physics_process_delta_time())
	if b.is_on_floor(): vy = -2.0; if fall0 - b.global_position.y > maxfall: maxfall = fall0 - b.global_position.y
	else: vy -= 26.0 * DT
	if b.is_on_floor() or vy > -2.5: fall0 = b.global_position.y
	b.velocity.y = vy; b.move_and_slide()
func _note(s: String) -> void: bad += 1; worst[s] = int(worst.get(s, 0)) + 1
func _probe(g: Vector3, a: float) -> void:
	runs += 1; b.global_position = g; vy = -2.0; b.velocity = Vector3.ZERO; fall0 = g.y; var ang := a; var last := g
	for i in 210: # 3.5 s at sprint speed, turning by 50 degrees whenever something stops him: feels along the walls
		_step(Vector3(sin(ang), 0, cos(ang)) * 6.6)
		if i % 20 == 19:
			if b.global_position.distance_to(last) < 0.5: ang += 0.9
			last = b.global_position
	var e := b.global_position
	if e.y < g.y - 16.0 or e.y < -8.0: _note("OUT near (%.0f %.0f %.0f), from (%.0f %.0f)" % [e.x, e.y if e.y > -40 else -99.0, e.z, g.x, g.z]); return
	var free := 0
	for m in 8:
		b.global_position = e; vy = -2.0; var d := TAU * m / 8.0
		for i in 14: _step(Vector3(sin(d), 0, cos(d)) * 4.1)
		if b.global_position.distance_to(e) > 0.5: free += 1
	if free < 2: _note("TRAPPED (%.1f %.1f %.1f) free %d" % [e.x, e.y, e.z, free])
	if not b.is_on_floor() and vy < -6.0: _note("AIR (%.0f %.0f %.0f)" % [e.x, e.y, e.z])
