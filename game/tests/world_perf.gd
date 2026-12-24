extends Node3D
## Frame cost at fixed places with the player standing there. args: --strip=foes,fires,look,solid,water (remove parts to find what costs)
func _ready() -> void:
	var strip := ""; for a: String in OS.get_cmdline_user_args(): if a.begins_with("--strip="): strip = a.substr(8)
	var w: World = (load("res://world/world.tscn") as PackedScene).instantiate(); w.auto_area = false; add_child(w)
	if not w.ready_: await w.built
	var p := Player.new(); add_child(p); p.global_transform = w.spawn; var c := SoulsCamera.new(); c.target = p; add_child(c); p.auto = {"world": true}; Game.state = Game.State.PLAYING; await Vfx.warmup(c.cam)
	if "foes" in strip: for e in w.enemies: e.queue_free()
	if "look" in strip: w._look.queue_free()
	if "solid" in strip: w._solid.queue_free()
	if "water" in strip: w.water.queue_free()
	var vp := get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(vp, true)
	for m: String in ["grave", "flame1", "bridge", "ward", "ward_low", "steps", "flame2", "fog", "arena"]:
		p.revive(w.mark[m]); c.snap(); w.set_mood(World.MOODS.get(String(w.area_at(p.global_position)), "hill"), 0.0)
		for i in 60: await get_tree().process_frame
		var t0 := Time.get_ticks_usec(); var pr := 0.0; var ph := 0.0; var g := 0.0; var n := 90
		for i in n: await get_tree().process_frame; pr += Performance.get_monitor(Performance.TIME_PROCESS); ph += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS); g += RenderingServer.viewport_get_measured_render_time_gpu(vp)
		print("%-9s frame %.2f ms  process %.2f  physics %.2f  gpu %.2f  render cpu %.2f  draws %d" % [m, (Time.get_ticks_usec() - t0) / 1000.0 / n, pr * 1000.0 / n, ph * 1000.0 / n, g / n, RenderingServer.viewport_get_measured_render_time_cpu(vp), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	get_tree().quit()
