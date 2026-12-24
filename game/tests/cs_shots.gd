extends Node
## Contact sheets of the cutscenes, taken through the real flow.  -- --scene=title|opening|intro|intro2|phase2|phase2b|victory|ending --from=0 --to=20 --every=1 --cols=4 --w=640 [--real] --out=name
## Lens grid: --at=24.9 --rel=intro|boss|player|<mark> [--bone=boss:Head|player:hand_r] --cams="x,y,z, lx,ly,lz, fov[,roll];..." freezes the scene at that second and shoots every candidate (offsets in the frame of `rel`, from the bone when given).
var A := {"scene": "opening", "from": "0", "to": "20", "every": "1.0", "cols": "4", "w": "640", "out": "cs", "at": "", "rel": "boss", "bone": "", "cams": "", "expo": "1.0"}; var boot: Boot; var imgs: Array[Image] = []; var next := 0.0; var run := false; var times: Array = []; var ms := 0
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.contains("="): A[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	boot = (load("res://core/boot.tscn") as PackedScene).instantiate()
	if not "--real" in OS.get_cmdline_user_args() or not ResourceLoader.exists(Boot.WORLD): boot.world_path = "res://tests/cs_world.tscn"
	process_priority = 200; add_child(boot); await boot.at_title; print("title reached after ", Time.get_ticks_msec(), " ms"); await play_(); await _finish()
func play_() -> void:
	next = float(A.from); var D := boot.director; var p := Game.player; run = true
	if A.scene == "title": await get_tree().create_timer(float(A.to)).timeout; return
	if float(A.from) > 1.0 and A.scene in ["opening", "ending"]: D.speed = 8.0
	if A.scene == "opening": boot._on_new(); await boot.in_game; return
	boot.score._shown = {"arena": true, "hill": true}; boot._on_continue(); await boot.in_game; var a := CineBoss.mark("arena", Transform3D()); p.revive(CineBoss.facing(a.origin + Vector3(0, 0, 16), Vector3(0, 0, -1))); 	if A.scene == "intro2": Game.progress.flags["boss_met"] = true
	if A.scene in ["intro", "intro2"]: boot._meet(); await _until_play(); return
	Game.progress.flags["boss_met"] = true; Game.progress.flags["boss_dead"] = A.scene == "ending"; run = false; D.speed = 1.0; var b := Game.boss as Boss
	if A.scene == "ending":
		boot._seat_boss(); Game.world.set_mood("arena1", 0.0); await get_tree().create_timer(0.6).timeout; if float(A.from) > 1.0: D.speed = 8.0
		run = true; boot._on_altar(p); while not boot.ui.credits: await get_tree().process_frame
		return
	boot._meet(); await _until_play(); await get_tree().create_timer(0.8).timeout
	if A.scene == "phase2b": Game.progress.flags["boss_burned"] = true
	run = true
	if A.scene.begins_with("phase2"): b._break_phase(); await _until_play(); return
	b.ignite(); b.begin_phase2(); Game.world.set_mood("arena2", 0.0); Game.world.fire_ring(true); await get_tree().create_timer(1.2).timeout; b.dead = true; b.hp = 0.0; b.on_death(null); await get_tree().create_timer(0.3).timeout
	while not is_instance_valid(boot.altar): await get_tree().process_frame
func _until_play() -> void:
	await get_tree().process_frame
	while boot.busy: await get_tree().process_frame
	await get_tree().create_timer(0.5).timeout
func _process(_d: float) -> void:
	if not run or DisplayServer.get_name() == "headless": return
	var D := boot.director; var T := D.T if D.busy else (D._tt if D.title_on and A.scene == "title" else -1.0)
	if D.busy and T >= float(A.from) - 1.2 and D.speed > 1.0: D.speed = 1.0
	if T < 0.0: return
	if A.at != "": if D.busy and T >= float(A.at): run = false; await _grid(D); await _finish()
	if A.at != "": return
	if T >= next and T <= float(A.to): next += float(A.every); times.append(snappedf(T, 0.01)); await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(int(A.w), int(A.w) * 9 / 16, Image.INTERPOLATE_LANCZOS); imgs.append(im)
	if T > float(A.to) and A.scene != "title": run = false; await _finish()
var _done := false
func _finish() -> void:
	if _done: return
	_done = true; var W := int(A.w); var H := W * 9 / 16; var c := int(A.cols)
	if imgs:
		var sh := Image.create(W * c, H * ceili(float(imgs.size()) / c), false, Image.FORMAT_RGB8)
		for i in imgs.size(): imgs[i].convert(Image.FORMAT_RGB8); sh.blit_rect(imgs[i], Rect2i(0, 0, W, H), Vector2i(i % c * W, i / c * H))
		DirAccess.make_dir_recursive_absolute("user://shots"); sh.save_jpg("user://shots/%s.jpg" % A.out, 0.9)
	print("cs_shots ", A.scene, " frames at ", times, " state=", Game.state, " cine=", Game.cam.cine if is_instance_valid(Game.cam) else null); get_tree().quit()

func _frame() -> Transform3D:
	var h := CineBoss.home()
	match String(A.rel):
		"intro": return CineBoss.facing(h.origin, -h.basis.z)
		"boss": return Game.boss.global_transform.orthonormalized()
		"player": return Game.player.global_transform.orthonormalized()
		"spawn": return boot.world_xf() if boot.has_method("world_xf") else Game.world.spawn
	return CineBoss.mark(String(A.rel), Transform3D())
func _grid(D: Director) -> void:
	D.frozen = true; get_tree().paused = true; var f := _frame(); var o := f.origin; var c := D.camera(); D.attr.dof_blur_far_enabled = false; D.attr.dof_blur_near_enabled = false; D.attr.exposure_multiplier *= float(A.expo)
	if A.bone != "": var r: ActorRig = (Game.boss if String(A.bone).begins_with("boss") else Game.player).rig; o = r.bone_pos(StringName(String(A.bone).get_slice(":", 1)))
	for b: String in ["Head", "spine_03", "hand_r"]: print(b, " boss ", (f.affine_inverse() * Game.boss.rig.bone_pos(StringName(b))).snappedf(0.01) if is_instance_valid(Game.boss) else "-", "  player ", (f.affine_inverse() * Game.player.rig.bone_pos(StringName(b))).snappedf(0.01))
	if is_instance_valid(Game.boss): print("sword tip ", (f.affine_inverse() * (Game.boss.sword.global_transform * Vector3(0, 2.4, 0))).snappedf(0.01), "  hilt ", (f.affine_inverse() * Game.boss.sword.global_position).snappedf(0.01))
	for q: String in String(A.cams).split(";", false):
		var v := q.split_floats(","); c.global_position = o + f.basis * Vector3(v[0], v[1], v[2]); c.look_at(o + f.basis * Vector3(v[3], v[4], v[5])); c.fov = v[6]; if v.size() > 7: c.rotate_object_local(Vector3.BACK, deg_to_rad(v[7]))
		for i in 3: await get_tree().process_frame
		await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(int(A.w), int(A.w) * 9 / 16, Image.INTERPOLATE_LANCZOS); imgs.append(im)
