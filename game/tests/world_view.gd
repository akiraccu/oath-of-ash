extends Node3D
## Views of the level. args: --views=name:x,y,z,yaw,pitch[,fov];...  or --marks=a,b  (player eye) | --w= --h= --out=folder | --perf | --mood=name | --ring (fire around the arena) | --hero (views give the feet of the player, the game camera looks over his shoulder) | --nofoes
var A := {"w": "1600", "h": "900", "out": "world"}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if not a.begins_with("--"): continue
		var i := a.find("=")
		if i > 0: A[a.substr(2, i - 2)] = a.substr(i + 1)
		else: A[a.substr(2)] = "1"
	var t0 := Time.get_ticks_msec(); var w: World = (load("res://world/world.tscn") as PackedScene).instantiate(); w.auto_area = false; w.with_foes = not A.has("nofoes"); add_child(w); var cam := Camera3D.new(); add_child(cam); cam.near = 0.06; cam.far = 1500.0; cam.make_current(); cam.position = Vector3(0, 3, 77)
	if not w.ready_: await w.built
	print("built in ", Time.get_ticks_msec() - t0, " ms (files ", w.stats.load_ms, ")  nodes ", get_tree().get_node_count()); await Vfx.warmup(cam)
	var vp := get_viewport(); get_window().size = Vector2i(int(A.w), int(A.h)); vp.msaa_3d = Viewport.MSAA_2X; vp.use_taa = A.has("taa"); vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA if A.has("smaa") else Viewport.SCREEN_SPACE_AA_DISABLED
	if A.has("kindle"): for f: Oathflame in w.flames.values(): f.light_up(0.1)
	if A.has("mood"): w.set_mood(A.mood, 0.0)
	if A.has("ring"): w.fire_ring(true)
	var V: Array = []
	for m: String in String(A.get("marks", "")).split(",", false): var x: Transform3D = w.mark[m]; V.append([m, x.origin + Vector3.UP * 1.65 - x.basis.z * 2.6 + Vector3.UP * 0.25, rad_to_deg(x.basis.get_euler().y) + 180.0, -4.0, 58.0])
	for s: String in String(A.get("views", "")).split(";", false): var k := s.split(":"); var q := k[1].split(","); V.append([k[0], Vector3(float(q[0]), float(q[1]), float(q[2])), float(q[3]), float(q[4]), float(q[5]) if q.size() > 5 else 58.0])
	var p: Player; var sc: SoulsCamera
	if A.has("hero"): p = Player.new(); add_child(p); p.global_transform = w.spawn; sc = SoulsCamera.new(); sc.target = p; add_child(sc); p.auto = {"world": true}; p.invulnerable = true; Game.state = Game.State.PLAYING
	DirAccess.make_dir_recursive_absolute("user://shots/" + String(A.out)); RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)
	for v: Array in V:
		cam.position = v[1]; cam.rotation = Vector3(deg_to_rad(v[3]), deg_to_rad(v[2]), 0); cam.fov = v[4]
		if p: p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(v[2]) + PI), v[1])); p.invulnerable = true; sc.snap(); sc.pitch = deg_to_rad(v[3]); sc.cam.make_current()
		if not A.has("mood"): var a := w.area_at(v[1] - Vector3.UP * (1.0 if p == null else 0.0)); if a != &"": w.set_mood(World.MOODS[a], 0.0)
		for i in int(A.get("n", "45")): await get_tree().process_frame
		await RenderingServer.frame_post_draw; vp.get_texture().get_image().save_jpg("user://shots/%s/%s.jpg" % [A.out, v[0]], 0.92)
		print("%-10s draws %d  prims %.2f M  gpu %.2f ms  cpu %.2f ms" % [v[0], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid()), RenderingServer.viewport_get_measured_render_time_cpu(vp.get_viewport_rid())])
	get_tree().quit()
