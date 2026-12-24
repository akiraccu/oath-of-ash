extends Node3D
## Camera proof without rendering: steadiness at any (also irregular) frame time, collision, lock-on framing.  X="--headless" gd.sh run 55 res://tests/pl_cam.tscn
var p: Player; var c: SoulsCamera; var bad := 0; var rng := RandomNumberGenerator.new()
func ok(n: String, cond: bool, i := "") -> void:
	if not cond: bad += 1
	print("%s  %-36s %s" % ["pass" if cond else "FAIL", n, i])
func box(pos: Vector3, size: Vector3) -> StaticBody3D: var b := StaticBody3D.new(); var s := CollisionShape3D.new(); var q := BoxShape3D.new(); q.size = size; s.shape = q; b.add_child(s); b.position = pos; add_child(b); return b
func step(d: float) -> void: p._process(d); c._process(d); await get_tree().process_frame
func reset() -> void: c.set_lock(null); p.revive(Transform3D(Basis(), Vector3(0, 0.02, 0))); p.auto = {"world": true, "move": Vector2.ZERO}; c.snap(); c._piv = p.global_position + Vector3.UP * 1.58; c._d = c.dist
## Share of the foe's body (points on his hurt capsules, facing the lens) that the hero's body does not cover. The cape and the shield count as body.
func seen(f: Combatant) -> float:
	var e := c.cam.global_position; var wall: Array = []; var n := 0; var free := 0
	for s: PackedVector3Array in p.rig.hurt_segments(): wall.append([s[0], s[1], s[2].x + 0.04])
	var sh := p.rig.bone_pos(&"spine_03"); wall.append([sh, p.global_position + (sh - p.global_position).slide(Vector3.UP) - p.global_basis.z * 0.12 + Vector3.UP * 0.5, 0.26]) # cape
	if p.shield and p.W.shield != "": var x := p.shield.global_transform; wall.append([x * Vector3(0, -0.25, 0), x * Vector3(0, 0.25, 0), 0.24])
	for s: PackedVector3Array in f.rig.hurt_segments():
		var ax := (s[1] - s[0]).normalized() if s[0].distance_to(s[1]) > 0.001 else Vector3.UP
		for i in 5:
			var m: Vector3 = s[0].lerp(s[1], i / 4.0); var side := ax.cross((m - e).normalized()).normalized()
			for k: float in [-0.8, 0.0, 0.8]:
				var q := m + side * k * s[2].x; var hid := false; n += 1
				for w: Array in wall: var g := Geometry3D.get_closest_points_between_segments(e, q, w[0], w[1]); if g[0].distance_to(g[1]) < float(w[2]): hid = true; break
				if not hid: free += 1
	return float(free) / maxi(n, 1)
func _ready() -> void:
	rng.seed = 5; box(Vector3(0, -0.5, 0), Vector3(400, 1, 400)); p = Player.new(); add_child(p); Game.player = p; Game.state = Game.State.PLAYING; c = SoulsCamera.new(); add_child(c); c.target = p; p.set_process(false); c.set_process(false); await get_tree().process_frame; await get_tree().process_frame
	for q: Array in [["30 fps", 1 / 30.0, 0.0], ["60 fps", 1 / 60.0, 0.0], ["144 fps", 1 / 144.0, 0.0], ["165 fps", 1 / 165.0, 0.0], ["60 fps, 40 % jitter", 1 / 60.0, 0.4], ["144 fps, 60 % jitter", 1 / 144.0, 0.6]]:
		reset(); p.auto = {"world": true, "move": Vector2(0, 1), "hold": {"sprint": true}}; var t := 0.0; var lo := Vector3.INF; var hi := -Vector3.INF
		while t < 3.2:
			var d: float = q[1] * (1.0 + rng.randf_range(-q[2], q[2])); t += d; p.sp = 100.0; await step(d)
			if t > 2.6: var o := c.cam.global_position - p.global_position; lo = lo.min(o); hi = hi.max(o)
		ok("steady while sprinting, " + q[0], (hi - lo).length() < 0.006, "camera to player varies by %.2f mm" % ((hi - lo).length() * 1000.0))
	# old follower for comparison: the same irregular steps through lerp(1 - exp(-k d))
	var x := 0.0; var g := 0.0; var a := INF; var b := -INF
	for i in 400:
		var d := (1.0 + rng.randf_range(-0.4, 0.4)) / 60.0; g += 6.6 * d; x = lerpf(x, g, 1.0 - exp(-15.0 * d))
		if i > 200: a = minf(a, g - x); b = maxf(b, g - x)
	print("      (a plain lerp follower would shiver by %.1f mm)" % ((b - a) * 1000.0))
	# collision: room with a pillar, camera swung all the way round at every step
	reset(); var walls := [box(Vector3(0, 2, -2.2), Vector3(8, 4, 0.4)), box(Vector3(2.4, 2, 0), Vector3(0.4, 4, 8)), box(Vector3(-1.6, 2, 1.8), Vector3(0.7, 4, 0.7))]; await get_tree().physics_frame; await get_tree().physics_frame; var inside := 0; var near := 9.0; var sp := get_world_3d().direct_space_state; var n := 0
	for px: float in [0.0, 1.6, -0.8]:
		p.global_position = Vector3(px, 0.02, -1.4 if px > 1.0 else 0.0); c._piv = p.global_position + Vector3.UP * 1.58; c._head = c._piv
		for i in 240:
			c.yaw = TAU * i / 240.0; c.pitch = -0.2 + 0.25 * sin(i * 0.11); c._process(1 / 60.0); n += 1; var q := PhysicsPointQueryParameters3D.new(); q.position = c.cam.global_position; q.collision_mask = 1; if not sp.intersect_point(q).is_empty(): inside += 1
			near = minf(near, c._d)
	ok("never inside a wall", inside == 0, "%d views, closest %.2f m" % [n, near])
	for w: Node in walls: w.free()
	# lock-on: feet and head of both on screen for man-sized and giant foes, near and far
	for q: Array in [["bones", 1.2], ["bones", 1.6], ["bones", 2.5], ["bones", 4.0], ["bones", 7.0], ["boss", 1.8], ["boss", 3.5], ["boss", 9.0]]:
		reset(); var f := Combatant.new(); f.team = 1; f.hurt_radius = 2.0 if q[0] == "boss" else 1.2; f.rig = ActorRig.new(); f.add_child(f.rig); f.rig.setup(q[0], ["boss1"] if q[0] == "boss" else ["bones"]); f.rig.set_loco({"idle": "idle"}, 0.0); add_child(f); f.global_position = Vector3(0, 0, q[1]); f.rotation.y = PI; f.rig.tick(0.016); await get_tree().process_frame; await get_tree().process_frame; c.set_lock(f)
		for i in 150: f.rig.tick(1 / 60.0); await step(1 / 60.0)
		var X := c.cam.global_transform.affine_inverse(); var tan_ := tan(deg_to_rad(c.cam.fov * 0.5)); var Y := func(w: Vector3) -> float: var v := X * w; return -v.y / -v.z / tan_ if v.z < 0.0 else 9.0
		var hy: float = Y.call(f.rig.bone_pos(&"Head") + Vector3.UP * 0.15 * f.rig.body_scale); var fy: float = Y.call(p.global_position); var ph: float = Y.call(p.rig.bone_pos(&"Head") + Vector3.UP * 0.15); var sx: float = (X * f.lock_point()).x / -(X * f.lock_point()).z / tan_ / 1.778; var px: float = (X * p.lock_point()).x / -(X * p.lock_point()).z / tan_ / 1.778; var vis := seen(f); ok("frame %s at %.1f m" % [q[0], q[1]], hy > -0.97 and fy < 1.02 and vis > (0.5 if q[1] < 1.5 else 0.6), "foe %2.0f %% visible  foe's head %+.2f x %+.2f, hero's head %+.2f x %+.2f, feet %+.2f (-1 top/left, +1 bottom/right)" % [vis * 100.0, hy, sx, ph, px, fy]); f.free()
	print("RESULT ", "ok" if bad == 0 else "%d failed" % bad); get_tree().quit(1 if bad else 0)
