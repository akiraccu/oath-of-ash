extends Node
## Scripted minute of the real game (boot.tscn, Continue): --at=x,y,z,yaw  --do="walk:2;roll;run:1.5;wait:1;attack;lock;yaw:0.6:1;use" (name:seconds)  --every=0.2 --cols= --w= --out=   [--weapon=gs] [--boss] [--noui] [--god]
## Without --every nothing is saved: for --write-movie.
var A := {"at": "0,8.02,-130,180", "do": "walk:2;roll;wait:1", "every": "0", "cols": "4", "w": "640", "out": "fin_play", "q": "2"}; var boot: Boot; var p: Player; var c: SoulsCamera; var imgs: Array[Image] = []; var nx := 0.0; var clock := 0.0; var on := false; var snd := {}
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings.v.quality = int(A.q); process_priority = 200; if A.has("film"): AudioServer.set_bus_mute(0, true)
	boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); add_child(boot); await boot.at_title
	boot.score._shown = {"arena": true, "hill": true, "bridge": true, "ward": true, "steps": true}; boot._on_continue(); await boot.in_game; p = Game.player; c = Game.cam; var w: World = Game.world
	for f: Oathflame in w.flames.values(): f.light_up(0.1)
	if A.has("empty"): Game.progress.flags["boss_met"] = true; Game.progress.flags["boss_dead"] = true; if is_instance_valid(Game.boss): Game.boss.visible = false; Game.boss.process_mode = Node.PROCESS_MODE_DISABLED
	if A.has("noui"): for l: Node in boot.ui.find_children("*", "CanvasLayer", true, false): (l as CanvasLayer).visible = false
	if not A.has("foes"): for e: Enemy in w.enemies: e.process_mode = Node.PROCESS_MODE_DISABLED; e.global_position.y -= 60.0
	var v := String(A.at).split(","); p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(float(v[3]))), Vector3(float(v[0]), float(v[1]) + 0.03, float(v[2])))); p.invulnerable = A.has("god")
	if A.has("weapon"): p.give_weapon(String(A.weapon)); p.equip(String(A.weapon), true); boot.ui.notes.items = []
	w.set_mood(World.MOODS.get(String(w.area_at(p.global_position)), "hill"), 0.0); if A.has("snd"): Sfx.played.connect(func(k: String, _a: Variant = 0, _b: Variant = 0, _c: Variant = 0, _d: Variant = 0) -> void: if on: snd[k] = int(snd.get(k, 0)) + 1)
	c.snap(); if A.has("pitch"): c.pitch = float(A.pitch)
	p.auto = {"world": true}; await fr(70 if A.has("film") else 50); on = true; AudioServer.set_bus_mute(0, false); print("fin_play ON ", Engine.get_frames_drawn())
	for s: String in String(A.do).split(";", false): await _step(s.split(":"))
	print("fin_play OFF ", Engine.get_frames_drawn()); on = false; p.auto = {"world": true}
	if imgs:
		var W := int(A.w); var H := W * 9 / 16; var k := int(A.cols); var sh := Image.create(W * k, H * ceili(float(imgs.size()) / k), false, Image.FORMAT_RGB8)
		for i in imgs.size(): sh.blit_rect(imgs[i], Rect2i(0, 0, W, H), Vector2i(i % k * W, i / k * H))
		DirAccess.make_dir_recursive_absolute("user://shots"); sh.save_jpg("user://shots/%s.jpg" % A.out, 0.9)
	print("fin_play ", imgs.size(), " pictures, he stands at ", p.global_position, "  ", snd); get_tree().quit()
func _step(q: PackedStringArray) -> void:
	var t := float(q[1]) if q.size() > 1 else 0.6; var u := 0.0; var first := true
	while u < t:
		var d := get_process_delta_time(); u += d; var a := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}}
		match q[0]:
			"walk": a.move = Vector2(0, -0.5)
			"run": a.move = Vector2(0, -1)
			"sprint": a.move = Vector2(0, -1); a.hold = {"dodge": true}
			"left": a.move = Vector2(-1, 0)
			"right": a.move = Vector2(1, 0)
			"back": a.move = Vector2(0, 1)
			"roll": a.move = Vector2(0, -1) if first else Vector2.ZERO; a.press = {"dodge": first}
			"yaw": c.yaw += float(q[2]) * d
			"pitch": c.pitch += float(q[2]) * d
			"to": # to:seconds at most:x:z[:gait]  walks there, the lens turns with him
				var g := Vector2(float(q[2]) - p.global_position.x, float(q[3]) - p.global_position.z)
				if g.length() < 0.45: break
				var dy := wrapf(atan2(g.x, g.y) + PI - c.yaw, -PI, PI); c.yaw += clampf(dy, -2.2 * d, 2.2 * d); a.move = g.normalized() * (float(q[4]) if q.size() > 4 else 1.0)
				if q.size() > 5: a.hold = {"dodge": true}
			"lock": if first: c.toggle_lock()
			"altar": if first: boot._on_altar(p)
			_: a.press = {({"use": "interact"} as Dictionary).get(q[0], q[0]): first}
		if c.lock == null and (a.move as Vector2).length() > 0.0: a.move = a.move
		p.auto = a; first = false; await get_tree().process_frame
func _process(d: float) -> void:
	if not on or float(A.every) <= 0.0: return
	clock += d
	if clock < nx: return
	nx += float(A.every); await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8); im.resize(int(A.w), int(A.w) * 9 / 16, Image.INTERPOLATE_LANCZOS); imgs.append(im)
