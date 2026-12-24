extends "res://tests/pl_film.gd"
## The play camera on a walk through named places: distance lens to hero every frame, the worst jumps, and a contact sheet.  --walks=side,side2  --shots
const WALK := {
	"steps": [Vector3(-3.0, -3.9, -18), Vector3(-4.0, -3.9, -26), Vector3(0, -3.9, -28), Vector3(0, 0.0, -38), Vector3(0, 4.0, -47), Vector3(6, 4.0, -56), Vector3(8, 4.0, -70), Vector3(0, 6.0, -84), Vector3(-9, 6, -78)],
	"hill": [Vector3(-3.5, 12.6, 141), Vector3(-6.0, 11.0, 135), Vector3(-6.6, 9.6, 131.2)],
	"hill2": [Vector3(-3.0, 7.3, 121.5), Vector3(1.0, 5.5, 117), Vector3(3.6, 4.6, 113.6)],
	"side": [Vector3(12.5, -3.95, 14.5), Vector3(17.0, -3.95, 14.3), Vector3(20.0, -3.95, 13.6), Vector3(20.0, -3.95, 11.0), Vector3(20.0, -1.0, 5.0), Vector3(20.0, 0.0, 1.0)],
	"side2": [Vector3(13.0, -3.95, 6.0), Vector3(14.0, -3.95, 12.0), Vector3(17.5, -3.95, 13.8), Vector3(20.0, -3.95, 12.6), Vector3(20.0, -1.0, 5.0)]}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): var i := a.find("="); A[a.substr(2, (i if i > 0 else a.length()) - 2)] = a.substr(i + 1) if i > 0 else "1"
	Game.progress = Game.fresh(); W = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("with_foes", A.has("foes")); add_child(W)
	while not W.get("ready_"): await get_tree().process_frame
	p = Player.new(); add_child(p); Game.player = p; p.auto = {"move": Vector2.ZERO}; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; await fr(8); W.call("set_mood", A.get("mood", "ward"), 0.0); veil = ColorRect.new(); add_child(veil); veil.modulate.a = 0.0; await Vfx.warmup(c.cam)
	for n: String in String(A.get("walks", "side")).split(","): await _walk(n)
	get_tree().quit()
func _walk(n: String) -> void:
	var L: Array = WALK[n]; var f: Vector3 = L[1] - L[0]; p.revive(Transform3D(Basis(Vector3.UP, atan2(f.x, f.z)), L[0])); c.snap(); await fr(20); var i := 1; var t := 0.0; var shots: Array[Image] = []; var last := c.cam.global_position; var ld := 4.0; var low := 9.0; var jump := 0.0; var jt := 0.0; var lt := 0.0; var next := 0.0; var stop := 0.0
	while t < float(A.get("secs", "14")) and (i < L.size() or stop < 0.6):
		var m := Vector2.ZERO
		if i < L.size():
			var v := ((L[i] as Vector3) - p.global_position).slide(Vector3.UP); if v.length() < 0.5: i += 1
			else: var u := v.normalized(); m = Vector2(u.x, u.z); c.yaw += wrapf(atan2(-u.x, -u.z) - c.yaw, -PI, PI) * (1.0 - exp(-2.2 / 60.0))
		else: stop += 1.0 / 60.0
		p.auto = {"world": true, "move": m}; await get_tree().process_frame; t += 1.0 / 60.0
		if A.has("cantor"):
			for e: Enemy in W.get("enemies"): if e.kind == "cantor":
				var sg := "%s %s" % [Enemy.A.keys()[e.ai], e.rig.clip if e.ai == Enemy.A.ATTACK else ""]
				if sg != str(e.get_meta("sg", "")): e.set_meta("sg", sg); print("%.2f  cantor %s  at %s  hero %s  distance %.1f  bolts %d" % [t, sg, e.global_position.snappedf(0.1), p.global_position.snappedf(0.1), e.dist(), get_tree().get_nodes_in_group("bolts").size()])
			p.hp = p.max_hp; p.invulnerable = true
		if A.has("log") and int(t * 60.0) % 20 == 0: print("%.2f i%d pos %s vel %s pitch %.2f st %d joy %s" % [t, i, p.global_position, p.velocity, c.pitch, p.st, Input.get_connected_joypads()])
		var d := c.cam.global_position.distance_to(p.global_position + Vector3.UP * 1.5); var j := absf(d - ld); if j > jump: jump = j; jt = t
		if d < low: low = d; lt = t
		ld = d; last = c.cam.global_position
		if A.has("shots") and t >= next: next += 0.3; await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(480, 270, Image.INTERPOLATE_LANCZOS); im.convert(Image.FORMAT_RGB8); shots.append(im)
	print("== walk %s: %.1f s, corner %d of %d, lens to head at least %.2f m (at %.1f s), biggest change in one frame %.2f m (at %.1f s)" % [n, t, i, L.size(), low, lt, jump, jt])
	if shots.is_empty(): return
	var sheet := Image.create(480 * 6, 270 * ceili(shots.size() / 6.0), false, Image.FORMAT_RGB8); for k in shots.size(): sheet.blit_rect(shots[k], Rect2i(0, 0, 480, 270), Vector2i(k % 6 * 480, k / 6 * 270))
	sheet.save_jpg("user://shots/fw_%s.jpg" % n, 0.9)
