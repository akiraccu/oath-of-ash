extends Node3D
## Lighting stills from the real player camera along the critical path, with foes on stage, and the cost of each frame.
##   --shots=hill0,ward1 or --shots=all | --marks=grave,arena (cutscene marks, no knight) | --mood= (force one) | --q=0..3 | --w= --h= | --out=prefix | --n=frames before the picture
##   --free (no knight, no foe) | --set=key:value;... (change numbers of the mood on the fly) | --perf (60 frames of GPU time, no picture)
## name: x, y, z, yaw, pitch, mood, foe, distance
const SHOTS := {
	"hill0": [3.0, 15.1, 152.6, 180, -4, "hill"], "hill1": [-4.6, 11.0, 137.0, 196, -6, "hill", "bones", 4.2], "hill2": [2.2, 5.0, 119.0, 180, -5, "hill", "bones", 5.0], "hillback": [2.0, 5.0, 116.0, 5, -2, "hill", "bones", 4.0],
	"flame1": [1.4, 1.0, 99.6, 236, -7, "hill"], "oldren": [-4.4, 1.0, 92.0, 312, -5, "hill"], "gate1": [5.0, 1.0, 93.0, 92, -4, "hill"],
	"bridge0": [0.0, 0.0, 76.0, 180, -3, "bridge"], "bridge1": [0.0, 0.0, 44.0, 180, -4, "bridge", "bones", 5.0], "bridgeback": [0.0, 0.0, 36.0, 4, -5, "bridge", "bones", 4.0],
	"ramp": [24.0, 4.0, 47.0, 180, -4, "bridge"], "katana": [23.4, 4.0, 27.6, 150, -6, "bridge", "bones", 4.4],
	"ward0": [0.0, 0.0, 12.4, 180, -7, "ward"], "ward1": [0.4, -3.9, -2.6, 180, -4, "ward", "bones", 4.2], "ward2": [-1.0, -3.9, -4.0, 232, -5, "ward", "bones", 5.0], "ward3": [3.0, -3.9, -24.0, 8, -4, "ward", "bones", 4.5], "ward4": [-1.2, -3.9, -16.0, 196, -3, "ward", "cantor", 8.0], "stair": [0.0, -3.9, -34.0, 180, 6, "ward"],
	"steps0": [0.0, 4.0, -48.4, 180, -3, "steps"], "steps1": [0.0, 4.0, -56.0, 180, -5, "steps", "vigil", 5.0], "steps2": [2.6, 4.0, -60.0, 180, -4, "steps", "vigil", 4.0], "stepsback": [0.0, 4.0, -66.0, 6, -5, "steps", "vigil", 4.6], "stepside": [-3.0, 4.0, -58.0, 250, -5, "steps", "vigil", 4.4], "flame2": [-7.4, 6.0, -76.6, 222, -6, "steps"],
	"porch": [0.0, 8.0, -100.0, 180, -3, "nave"], "arena0": [0.0, 8.0, -113.4, 180, -3, "arena1"], "arena1": [0.0, 8.0, -126.0, 180, -2, "arena1", "boss", 8.0], "arenaL": [-6.0, 8.0, -130.0, 100, -3, "arena1", "boss", 7.0], "arenaB": [2.0, 8.0, -142.0, 10, -3, "arena1", "boss", 7.0],
	"fire0": [0.0, 8.0, -118.0, 180, -3, "arena2"], "fire1": [0.0, 8.0, -126.0, 180, -2, "arena2", "boss", 8.0], "fireL": [-6.0, 8.0, -130.0, 100, -3, "arena2", "boss", 7.0], "fireB": [2.0, 8.0, -142.0, 10, -3, "arena2", "boss", 7.0], "end": [0.0, 8.0, -140.0, 180, 0, "ending"], "endhill": [-3.0, 1.0, 96.0, 180, -2, "ending"],
}
var A := {"w": "1600", "h": "900", "out": "li", "n": "50"}; var boss: Boss; var foe: Enemy
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings.v.quality = int(A.get("q", "2")); if A.has("scale"): Settings.v.render_scale = float(A.scale)
	get_window().size = Vector2i(int(A.w), int(A.h))
	var w: World = (load("res://world/world.tscn") as PackedScene).instantiate(); w.auto_area = false; w.with_foes = A.has("foes"); add_child(w)
	if not w.ready_: await w.built
	RenderingServer.viewport_set_measure_render_time(w.water.vp.get_viewport_rid(), true)
	var p := Player.new(); add_child(p); p.global_transform = w.spawn; p.auto = {"world": true}; var sc := SoulsCamera.new(); sc.target = p; add_child(sc); Game.state = Game.State.PLAYING; sc.snap(); await fr(2); await Vfx.warmup(sc.cam)
	for f: Oathflame in w.flames.values(): if not A.has("cold"): f.light_up(0.1)
	var vp := get_viewport(); DirAccess.make_dir_recursive_absolute("user://shots/li"); RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)
	var list: Array = SHOTS.keys() if A.get("shots", "") == "all" else Array(String(A.get("shots", "")).split(",", false))
	for m: String in String(A.get("marks", "")).split(",", false): list.append("@" + m)
	for n: String in list:
		var free := A.has("free") or n.begins_with("@"); var s: Array = SHOTS.get(n, []); if is_instance_valid(foe): foe.queue_free(); foe = null
		if boss: boss.visible = false; boss.process_mode = Node.PROCESS_MODE_DISABLED
		if n.begins_with("@"):
			var x: Transform3D = w.mark[n.substr(1)]; s = [x.origin.x, x.origin.y, x.origin.z, rad_to_deg(x.basis.get_euler().y), -3.0, World.MOODS.get(String(w.area_at(x.origin + Vector3.UP * 0.5)), "hill")]
			if n.begins_with("@title"): s[5] = "title"
		var mood: String = A.get("mood", s[5]); w.set_mood(mood, 0.0); w.fire_ring(mood == "arena2")
		if A.has("set"):
			var c := w.mood.cur
			for q: String in String(A.set).split(";", false): var k := q.get_slice(":", 0); var v := q.get_slice(":", 1); c[k] = Color(float(v.get_slice(",", 0)), float(v.get_slice(",", 1)), float(v.get_slice(",", 2))) if v.contains(",") else float(v)
			w.mood.apply(c)
		for q: String in String(A.get("env", "")).split(";", false): w.mood.env.set(q.get_slice(":", 0), str_to_var(q.get_slice(":", 1))) # any property of the environment, for trials
		var at := Vector3(s[0], s[1], s[2]); var q := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 2.0, at + Vector3.DOWN * 4.0, 1); var hit := get_world_3d().direct_space_state.intersect_ray(q); if hit: at = hit.position
		var yaw := deg_to_rad(s[3]); var f := Vector3(sin(yaw), 0, cos(yaw)); Game.player = p; p.visible = not free; p.revive(Transform3D(Basis(Vector3.UP, yaw), at + Vector3.UP * 0.03)); p.invulnerable = true; p.auto = {"world": true}
		sc.cine = false; sc.set_lock(null); sc.snap(); sc.pitch = deg_to_rad(s[4])
		if s.size() > 6 and not free:
			var g := at + f * float(s[7]) + f.cross(Vector3.UP) * 0.9; var h := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(g + Vector3.UP * 2.5, g + Vector3.DOWN * 4.0, 1)); if h: g = h.position
			var gx := Transform3D(Basis(Vector3.UP, yaw + PI), g)
			if s[6] == "boss":
				if boss == null: boss = Boss.new(); add_child(boss); boss.arena_center = w.arena_center; boss.arena_radius = w.arena_radius; boss.dormant(gx); await fr(4)
				boss.visible = true; boss.process_mode = Node.PROCESS_MODE_INHERIT; boss.global_transform = gx
				if mood == "arena2" and boss.phase != 2: boss.start_fight(); boss.ignite(); boss.begin_phase2()
				elif boss.ai != Boss.A.THINK: boss.start_fight()
				boss.hold_ai = true
			else: foe = Enemy.spawn(s[6], gx, self, {})
		if free: sc.cine = true; sc.cam.global_transform = Transform3D(Basis.from_euler(Vector3(deg_to_rad(s[4]), yaw + PI, 0)), at + Vector3.UP * 1.9 - f * 2.0); sc.cam.fov = 45.0
		var N := int(A.n)
		for i in N:
			if boss and boss.visible: boss.hold_ai = true
			await get_tree().process_frame
		var gpu := 0.0; var g2 := 0.0; var M := 60 if A.has("perf") else 8
		for i in M: await get_tree().process_frame; var x := RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid()); gpu += x; g2 += RenderingServer.viewport_get_measured_render_time_gpu(w.water.vp.get_viewport_rid()) if w.water and w.water.on else 0.0
		if not A.has("perf"): await RenderingServer.frame_post_draw; vp.get_texture().get_image().save_jpg("user://shots/li/%s_%s.jpg" % [A.out, n.trim_prefix("@")], 0.93)
		print("%-10s %-7s gpu %.2f ms  mirror %.2f  cpu %.2f  draws %d  prims %.2f M" % [n, mood, gpu / M, g2 / M, RenderingServer.viewport_get_measured_render_time_cpu(vp.get_viewport_rid()), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6])
	get_tree().quit()
