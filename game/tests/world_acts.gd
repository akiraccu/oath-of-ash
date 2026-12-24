extends Node3D
## Contact sheets of the things a player can do in the level. args: --act=kindle,oldren,read,claymore,katana,gate,fog,stain,rest (rest last)  --n=12 (frames per act) --w=480
var A := {"act": "kindle,claymore,gate,fog", "n": "12", "w": "480"}; var w: World; var p: Player; var c: SoulsCamera
const S := { ## player feet x y z, yaw he faces, camera yaw offset, pitch, seconds filmed
	"kindle": [-1.0, 1.0, 97.8, 240, 0.7, -0.12, 3.6], "rest": [-1.0, 1.0, 97.8, 240, 0.7, -0.12, 4.0], "oldren": [-5.4, 1.0, 95.9, 216, -0.5, -0.05, 14.5], "read": [2.5, 14.9, 151.0, 180, 0.2, -0.3, 1.5], "claymore": [-5.0, -3.8, -7.0, 195, 0.5, -0.2, 5.0], "katana": [26.2, 4.0, 20.4, 40, 0.5, -0.2, 3.0], "gate": [14.2, 1.0, 94.2, 270, 0.35, -0.1, 5.5], "fog": [0.3, 8.0, -106.8, 180, 0.0, -0.05, 4.4], "stain": [0, 0.0, 50.0, 180, 0.4, -0.15, 2.5]}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--"): var i := a.find("="); A[a.substr(2, (i if i > 0 else a.length()) - 2)] = a.substr(i + 1) if i > 0 else "1"
	w = (load("res://world/world.tscn") as PackedScene).instantiate(); w.auto_area = false; w.with_foes = not A.has("nofoes"); add_child(w)
	if not w.ready_: await w.built
	p = Player.new(); add_child(p); p.global_transform = w.spawn; c = SoulsCamera.new(); c.target = p; add_child(c); p.auto = {"world": true}; Game.state = Game.State.PLAYING; await Vfx.warmup(c.cam); Events.banner.connect(func(k: StringName) -> void: print("  banner ", k)); Events.message.connect(func(s: String) -> void: print("  message ", s.replace("\n", " / "))); w.fog_passed.connect(func() -> void: print("  fog passed ", p.global_position)); w.talked.connect(func(i: int) -> void: print("  oldren line ", i))
	var acts: PackedStringArray = String(A.act).split(","); var n := int(A.n); var W := int(A.w); var H := int(W * 9.0 / 16.0); DirAccess.make_dir_recursive_absolute("user://shots")
	for a: String in acts:
		var s: Array = S[a]; p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(s[3])), Vector3(s[0], s[1] + 0.05, s[2]))); p.invulnerable = true; c.snap(); c.yaw += s[4]; c.pitch = s[5]; w.set_mood(World.MOODS.get(String(w.area_at(p.global_position)), "hill"), 0.0)
		Game.resting = false; Game.state = Game.State.PLAYING; get_tree().paused = false
		if a == "stain": Game.progress.lost_ash = 120; Events.ash_dropped.emit(Vector3(0, 0.0, 47.2))
		for i in 40: await get_tree().process_frame
		var want: String = p.interactable.text if p.interactable else "-"; print(a, "  prompt: ", want)
		var cols := mini(6, n); var sheet := Image.create(W * cols, H * ceili(float(n) / cols), false, Image.FORMAT_RGB8); var frames := int(s[6] * 60.0); var k := 0
		for f in frames:
			p.auto = {"world": true, "press": {"interact": f == 0 and a != "stain" or a == "oldren" and f % 150 == 0}, "move": Vector2(0, -1) if a == "stain" else Vector2.ZERO}; await get_tree().process_frame
			if f >= k * (frames - 1) / maxi(1, n - 1) and k < n: await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(W, H, Image.INTERPOLATE_BILINEAR); im.convert(Image.FORMAT_RGB8); sheet.blit_rect(im, Rect2i(0, 0, W, H), Vector2i(k % cols * W, k / cols * H)); k += 1
		sheet.save_jpg("user://shots/act_%s.jpg" % a, 0.9); print("  after: pos ", p.global_position, " state ", p.st, " owned ", p.owned, " ash ", Game.progress.ash)
	get_tree().quit()
