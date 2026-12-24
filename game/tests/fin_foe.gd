extends "res://tests/pl_film.gd"
## One foe, one blow, in the real level: contact sheet and numbers.
##   --jobs="bones:a_slam:guard;vigil:a_thrust:parry;bones:a_combo:none"  --step=0.05 --from=0.3 --to=2.0 --w=400 --cols=8 --lens=play|side --wpn=ls --noshots
var SV: Camera3D
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): var i := a.find("="); A[a.substr(2, (i if i > 0 else a.length()) - 2)] = a.substr(i + 1) if i > 0 else "1"
	Game.progress = Game.fresh(); W = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("with_foes", false); add_child(W)
	while not W.get("ready_"): await get_tree().process_frame
	for z: StringName in [&"steps", &"nave", &"ward", &"hill", &"rampart", &"bridge"]: W.get("_seen")[z] = true
	add_child((load("res://ui/ui.tscn") as PackedScene).instantiate()); Enemy.warm(); veil = ColorRect.new(); veil.modulate.a = 0.0; add_child(veil); DirAccess.make_dir_recursive_absolute("user://shots")
	p = Player.new(); add_child(p); Game.player = p; p.auto = {"move": Vector2.ZERO}; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; p.owned = ["ls", "gs", "kt"]; await fr(8); await Vfx.warmup(c.cam)
	if A.get("lens", "play") == "side": SV = Camera3D.new(); SV.fov = 40.0; add_child(SV)
	for j: String in String(A.get("jobs", "bones:a_slam:guard")).split(";"): await _job(j.split(":"))
	get_tree().quit()
func _job(q: PackedStringArray) -> void:
	var PL := {"via": [Vector3(0, 4.05, -52.0), "steps"], "ward": [Vector3(0, -3.9, 0), "ward"], "hill": [Vector3(-6.4, 9.75, 131.3), "hill"], "ramp": [Vector3(23.0, 4.1, 21.0), "rampart"], "low": [Vector3(-1.4, -3.9, -23.0), "ward"]}; var pl: Array = PL[A.get("at", "via")]
	var at: Vector3 = pl[0]; var dist := float(A.get("dist", "2.1")); await _open(A.get("wpn", "ls"), at, [[q[0], at + Vector3(0, 0, -dist), 0.0, {}]], pl[1])
	for z: StringName in [&"steps", &"nave", &"ward", &"hill", &"rampart", &"bridge"]: W.get("_seen")[z] = true
	var e := foes[0]; e.target = p; e.ai = Enemy.A.CIRCLE; c.set_lock(e); await fr(20); p.hp = p.max_hp; p.sp = 100.0; e._cd = 99.0
	e.global_position = Vector3(at.x, e.global_position.y, p.global_position.z - dist); e.rotation.y = 0.0; e._cd = 0.0; e._begin_attack(e.attack_named(q[1])); var t := 0.0; var from := float(A.get("from", "0.0")); var to := float(A.get("to", "2.4")); var step := float(A.get("step", "0.05")); var next := from; var shots: Array[Image] = []; var w := int(A.get("w", "400")); var h := w * 9 / 16; var depth := -9.0; var after := -9.0; var lines: Array[String] = []; var res := []; var now := [0.0]
	var cb := func(i: HitInfo, r: int) -> void: res.append([now[0], HitInfo.Result.keys()[r], i.point, p.shield.global_position]); 
	p.hit_received.connect(cb); var low := 9.0; var held := 0; var tips: Array = []
	while t < to:
		var eta := 9.0; for hw: Array in e.rig.m.get("hit", []): if float(hw[0]) > e.rig.time: eta = minf(eta, (float(hw[0]) - e.rig.time))
		var pr := {}; if q[2] == "parry" and eta < 0.13 and p.st == Player.S.FREE and e._hold <= 0.0: pr = {"parry": true}
		p.auto = {"world": true, "move": Vector2.ZERO, "press": pr, "hold": {"guard": true} if q[2] == "guard" else {}}
		await get_tree().process_frame; t += 1.0 / 60.0; now[0] = t
		if e.ai == Enemy.A.ATTACK and e._rb < 0.0 and e.rig.clip != &"": low = minf(low, e.rig.speed); held += 1 if e.rig.speed < 0.5 else 0
		var tip := e.trace.tip(); var s := p.shield.global_transform; var f := p.global_basis.z; tips.append(e.global_transform.affine_inverse() * tip)
		var behind := -(tip - s.origin).dot(f); var near := (tip - s.origin).slide(f).length() < 0.6
		if near and e.ai in [Enemy.A.ATTACK, Enemy.A.PARRIED] and not res.is_empty(): after = maxf(after, behind)
		if near and res.is_empty(): depth = maxf(depth, behind)
		if SV: var m := (p.global_position + e.global_position) * 0.5 + Vector3.UP * 1.15; SV.global_position = m + Vector3(3.9, 0.35, 0.5); SV.look_at(m); SV.current = true
		if not A.has("noshots") and t >= next: await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(w, h, Image.INTERPOLATE_LANCZOS); im.convert(Image.FORMAT_RGB8); shots.append(im); next += step; lines.append("%.2f %s %.2f x%.2f coil %.2f%s" % [t, e.rig.clip, e.rig.time, e.rig.speed, e._coil, " RB" if e._rb >= 0.0 else ""])
	p.hit_received.disconnect(cb)
	print("== %s: results %s | tip behind the shield plane: before %.2f after %.2f m | slowest %.2f, slow frames %d | dist %.2f" % [":".join(q), res.map(func(z: Array) -> String: return "%.2f %s spark-shield %.2f" % [z[0], z[1], (z[2] as Vector3).distance_to(z[3])]), depth, after, low, held, e.dist()])
	if A.has("lines"): for i in lines.size(): print("   ", i, "  ", lines[i])
	if shots.is_empty(): return
	var cols := int(A.get("cols", "8")); var sheet := Image.create(w * cols, h * ceili(float(shots.size()) / cols), false, Image.FORMAT_RGB8)
	for i in shots.size(): sheet.blit_rect(shots[i], Rect2i(0, 0, w, h), Vector2i(i % cols * w, i / cols * h))
	sheet.save_jpg("user://shots/ff_%s_%s%s.jpg" % ["_".join(q), A.get("lens", "play"), A.get("tag", "")], 0.88); print("saved ", "_".join(q), " ", shots.size())
