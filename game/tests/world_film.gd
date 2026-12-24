extends Node3D
## The journey from the grave to the burning nave, played by a bot in the finished level with the real camera, prompts, titles and sound.
##   --part=0123456789 (hill flame bridge ward claymore rampart gate steps fog ring)   Record: X="--write-movie out.avi" RES=1920x1080 gd.sh run ...
var p: Player; var c: SoulsCamera; var w: World; var A := {}; var veil: ColorRect; var ui: Node; var T := 0.0
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	var cl := CanvasLayer.new(); cl.layer = 99; add_child(cl); veil = ColorRect.new(); veil.color = Color.BLACK; veil.set_anchors_preset(Control.PRESET_FULL_RECT); cl.add_child(veil); seed(11); Game.progress = Game.fresh(); Game.progress.ash = 240
	w = (load("res://world/world.tscn") as PackedScene).instantiate(); add_child(w)
	while not w.ready_: await get_tree().process_frame
	ui = (load("res://ui/ui.tscn") as PackedScene).instantiate(); add_child(ui)
	p = Player.new(); add_child(p); p.auto = {"world": true}; p.global_transform = w.spawn; c = SoulsCamera.new(); c.target = p; add_child(c); await fr(8); Game.state = Game.State.PLAYING; Sfx.music("explore", 0.5)
	print("FILM START frame ", Engine.get_process_frames()); var parts: String = A.get("part", "0123456789")
	if "0" in parts: await _open(Vector3(2.7, 14.95, 151.5), 184, -0.03); await go([Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-7.5, 131)], 4.1); await _close()
	if "1" in parts: await _open(Vector3(-1.4, 1.0, 97.9), 232, -0.10, 28); await tap("interact", 3.0); await _close()
	if "2" in parts: await _open(Vector3(0.2, 0, 70), 180, -0.05); await go([Vector2(0, 60), Vector2(-0.3, 30)], 3.9, true); await _close()
	if "3" in parts: await _open(Vector3(0, 0, 13.6), 180, -0.10); await go([Vector2(0, 4), Vector2(-1.5, -3), Vector2(-4.4, -6.6)], 3.9); await _close()
	if "4" in parts: await _open(Vector3(-5.0, -3.8, -7.0), 200, -0.16, 30); await tap("interact", 1.6); await look(-70, 2.0); await _close()
	if "5" in parts: await _open(Vector3(24, 4, 47), 180, -0.06); await go([Vector2(23.8, 30), Vector2(24, 14)], 2.2, true); await _close()
	if "6" in parts: await _open(Vector3(14.4, 1.0, 94.2), 270, -0.08, 16); await tap("interact", 3.7); await _close()
	if "7" in parts: await _open(Vector3(0, 4, -48.6), 180, -0.02); await go([Vector2(0, -60)], 3.7); await _close()
	if "8" in parts: await _open(Vector3(0.0, 8.0, -106.2), 180, -0.04); Sfx.music("", 3.0); await go([Vector2(0.0, -108.6)], 0.42); await tap("interact", 3.6); print("INSIDE ", w.fog_gate.inside, " z=", p.global_position.z); await go([Vector2(0, -133)], 4.6)
	if "9" in parts:
		if not "8" in parts: await _open(Vector3(0, 8, -128), 180, 0.0)
		p.auto = {"world": true}; Sfx.music("phase2_intro", 0.2); w.set_mood("arena2", 2.2); w.fire_ring(true); Game.shake(0.6, w.arena_center); await look(0, 3.8); await _close()
	await fr(8); print("FILM END frame ", Engine.get_process_frames(), "  t=%.1f" % T); get_tree().quit()
func _open(at: Vector3, yaw: float, pitch: float, side := 0.0) -> void:
	var n: Variant = ui.get("notes"); if n: n.area = {}; n.bk = &""; n.items = [] # a cut leaves the titles of the last place behind
	Vfx.clear(); c.set_lock(null); p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at + Vector3.UP * 0.04)); p.auto = {"world": true}; w.set_mood(World.MOODS.get(String(w.area_at(at + Vector3.UP * 0.5)), "hill"), 0.0); await fr(3); c.snap(); c.yaw += deg_to_rad(side); c.pitch = pitch; print("PART at ", at, " frame ", Engine.get_process_frames(), " t=%.1f" % T); await fr(9); create_tween().tween_property(veil, "color:a", 0.0, 0.3)
func _close() -> void: await create_tween().tween_property(veil, "color:a", 1.0, 0.25).finished; p.auto = {"world": true}
func go(pts: Array, secs: float, sprint := false) -> void:
	var t := 0.0; var k := 0; var v := Vector2.ZERO; var first := true
	while t < secs:
		var to: Vector2 = pts[k] - Vector2(p.global_position.x, p.global_position.z)
		if to.length() < 1.2 and k < pts.size() - 1: k += 1; continue
		v = v.lerp(to.normalized() if to.length() > 0.5 else Vector2.ZERO, 0.12)
		p.auto = {"world": true, "move": v if v.length() < 0.98 else v.normalized(), "hold": {"dodge": sprint}, "press": {"dodge": sprint and first}}; first = false
		if v.length() > 0.2: c.yaw = lerp_angle(c.yaw, atan2(-v.x, -v.y), 0.025)
		await get_tree().process_frame; t += get_process_delta_time(); T += get_process_delta_time()
	if pts.size() and p.auto.has("move"): p.auto = {"world": true, "move": v}
func tap(b: String, secs: float) -> void:
	await fr(26); p.auto = {"world": true, "press": {b: true}}; await fr(1); p.auto = {"world": true}; await look(0, secs)
func look(deg: float, secs: float) -> void: # the right stick: a slow turn that eases in and out
	var t := 0.0; var y := c.yaw
	while t < secs: await get_tree().process_frame; t += get_process_delta_time(); T += get_process_delta_time(); if deg != 0.0: c.yaw = y + deg_to_rad(deg) * smoothstep(0.0, secs * 0.6, t)
