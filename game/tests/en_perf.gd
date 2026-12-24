extends Node3D
## CPU cost of one rig per frame (ms), by character. Rigs only, no AI.
func _ready() -> void:
	for ch: Array in [["bones", ["ls", "bones"]], ["vigil", ["ls", "vigil"]], ["cantor", ["ls", "cantor"]], ["player", ["loco", "ls", "gskt"]]]:
		var t0 := Time.get_ticks_usec(); var r := ActorRig.new(); add_child(r); r.setup(ch[0], ch[1]); var t1 := Time.get_ticks_usec()
		if r.has(&"idle"): r.set_loco({"idle": "idle", "walk_f": "walk", "jog_f": "run"}, 0.0)
		else: r.set_loco(Arsenal.loco("ls"), 0.0)
		for i in 30: r.tick(1.0 / 60.0); await get_tree().process_frame
		var out := []
		for mode: String in ["full", "nospring", "noinert", "nomods"]:
			if mode == "nospring" and r.springs: r.springs.active = false
			if mode == "noinert": r.inert.active = false
			if mode == "nomods": r.mods.active = false
			var a := Time.get_ticks_usec()
			for i in 200: r.loco_vel = Vector2(0, 1.0); r.tick(1.0 / 60.0)
			out.append("%s %.2f" % [mode, (Time.get_ticks_usec() - a) / 200000.0])
		print("PERF ", ch[0], " bones=", r.skeleton.get_bone_count(), " setup=", (t1 - t0) / 1000, "ms  ", "  ".join(out)); r.queue_free(); await get_tree().process_frame
	get_tree().quit()
