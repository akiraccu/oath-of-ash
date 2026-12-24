extends "res://tests/en_stage.gd"
## Film strips of foes against the real player -> user://shots/<out>.jpg   --kind=bones --do=a1,a2:roll,death,rise,parry,riposte,backstab,shatter,hit_l,blink  --n=8 --out=name
## An attack may carry ":roll", ":block" or ":parry" (what the player does). One row each.
const W := 480; const H := 300
var e: Enemy; var view: Camera3D; var rows: Array = []; var side := 1.0
func _ready() -> void:
	stage(); cam.cine = true; view = Camera3D.new(); view.fov = 40; add_child(view); view.current = true; get_window().size = Vector2i(W, H); get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var cl := CanvasLayer.new(); add_child(cl); var lab := Label.new(); cl.add_child(lab); lab.position = Vector2(8, 4); lab.add_theme_font_size_override("font_size", 16)
	var n := int(A.get("n", "8")); side = float(A.get("side", "1")); var k: String = A.get("kind", "bones")
	for job: String in String(A.get("do", "a1")).split(","):
		var what := job.get_slice(":", 0); var how := job.get_slice(":", 1) if ":" in job else ""
		if e: e.queue_free(); await frame()
		get_tree().call_group("bolts", "queue_free")
		var o := {"puppet": true}; if what == "rise": o["asleep"] = true
		e = Enemy.spawn(k, Transform3D(Basis(), Vector3(0, 0.02, 0)), self, o); var a := e.attack_named(what); var L := 1.6
		if not a.is_empty(): L = lerpf(maxf(0.8, a.r[0]), minf(a.r[1], 6.5), 0.55)
		if A.has("dist"): L = float(A.dist)
		if what in ["rise", "blink"]: L = 3.2
		put_player(Vector3(0, 0.02, L), PI); act(); for i in 14: await frame()
		var dur := 1.6; var t0 := 0.0
		if not a.is_empty():
			var b := a.duplicate(true); b.erase("next"); b["hold"] = [9.0, 0.0, 0.0]; e._begin_attack(b); var h: Array = e.rig.m.get("hit", []); dur = float(e.rig.m.get("cancel", e.rig.length)); if h.size() > 0: t0 = maxf(0.0, float(h[0][0]) - 0.62); dur = float(h[-1][1]) + 0.35
			if what == "cast": dur = 2.3
			if what == "cast_rain": t0 = 0.7; dur = 3.4
		else:
			match what:
				"death": await _hit(9999.0, false); dur = 3.0 if k != "bones" else 1.6; if k == "vigil": dur = 7.5
				"shatter": await _hit(9999.0, true); dur = 1.3
				"stagger": await _hit(5.0, true, 500.0); dur = 1.5
				"hit_f", "hit_l", "hit_r", "hit_b": e.rotation.y = {"hit_f": 0.0, "hit_l": -PI / 2, "hit_r": PI / 2, "hit_b": PI}[what]; await frame(); await _hit(5.0, false, 500.0); dur = 0.6
				"rise": e.rise(); dur = 2.4
				"riposte", "riposte_kill": e.hp = 1.0 if "kill" in what else e.max_hp; put_player(Vector3(0, 0.02, 1.35), PI); await frame(); e.on_parried(p); for i in 24: await frame()
				"backstab", "backstab_kill": e.hp = 1.0 if "kill" in what else e.max_hp; put_player(Vector3(0, 0.02, -1.35), 0.0); for i in 4: await frame()
				"blink": e.call("_blink"); dur = 1.8
				"alert": e.rig.play(StringName(e.D.clips.alert), 0.2); e._to(Enemy.A.ALERT); dur = 1.5
				"guardwalk", "guardside": e._to(Enemy.A.CIRCLE); e.set_guard(true); e.set_meta("go", [Vector3(0, 0, 1) if what == "guardwalk" else Vector3(1, 0, 0), 1.25 if what == "guardwalk" else 0.85]); dur = 2.2; put_player(Vector3(0, 0.02, 5.0), PI)
				"walk", "side", "back", "run": e._to(Enemy.A.CIRCLE); e.set_meta("go", {"walk": [Vector3(0, 0, 1), 1.3], "side": [Vector3(1, 0, 0), 0.9], "back": [Vector3(0, 0, -1), 0.95], "run": [Vector3(0, 0, 1), 4.2]}[what]); dur = 1.6; put_player(Vector3(0, 0.02, 9.0), PI)
				"circle": e.puppet = false; e._to(Enemy.A.CIRCLE); e._cd = 9.0; dur = 3.0
			if "riposte" in what or "backstab" in what: act("attack"); await frame(); act(); dur = 2.6
		var row: Array = []; var tt := 0.0; var i := 0; var used := false; var used2 := false
		while i < n and tt < 14.0:
			var want := lerpf(t0, dur, float(i) / (n - 1)); var hits: Array = e.rig.m.get("hit", []); act()
			if how != "" and hits.size() > 0 and e.ai == Enemy.A.ATTACK:
				for q in hits.size():
					var x := float(hits[q][0]) - e.rig.time
					if x < (0.17 if how == "roll" else 0.13) and x > 0.0 and not (used if q == 0 else used2):
						used = used or q == 0; used2 = used2 or q > 0
						act({"roll": "dodge", "parry": "parry"}.get(how, ""), Vector2(side * 0.8, 0.35) if how == "roll" else Vector2.ZERO)
			if how == "roll" and not used: for q: Node in get_tree().get_nodes_in_group("bolts"): var b := q as AshBolt; if (b.global_position.distance_to(p.global_position + Vector3.UP) - 0.45) / maxf(b.vel.length(), 1.0) < 0.17: used = true; act("dodge", Vector2(side * 0.8, 0.35))
			if how == "block": act("", Vector2.ZERO, "guard")
			_aim(); lab.text = "%s %.2f" % [job, tt]
			if tt >= want - 0.001: await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); row.append(im); i += 1
			await frame(); tt += 1.0 / 60.0
		rows.append(row)
	var sheet := Image.create(W * n, H * rows.size(), false, Image.FORMAT_RGB8)
	for r in rows.size():
		for c in rows[r].size():
			var im: Image = rows[r][c]; im.convert(Image.FORMAT_RGB8)
			if im.get_size() != Vector2i(W, H): im.resize(W, H)
			sheet.blit_rect(im, Rect2i(0, 0, W, H), Vector2i(c * W, r * H))
	DirAccess.make_dir_recursive_absolute("user://shots"); sheet.save_jpg("user://shots/%s.jpg" % A.get("out", "en"), 0.88); print("strip ", ProjectSettings.globalize_path("user://shots"), " ", A.get("out", "en"), " ", sheet.get_size()); get_tree().quit()
func _hit(dmg: float, heavy: bool, poise_ := 60.0) -> void:
	var h := HitInfo.make(p, {"damage": dmg, "poise": poise_, "heavy": heavy, "knockback": 1.0, "dir": (e.global_position - p.global_position).slide(Vector3.UP).normalized(), "point": e.global_position + Vector3.UP * 1.2, "normal": -(e.global_position - p.global_position).normalized()}); e.receive_hit(h); await frame()
func _aim() -> void:
	var solo := A.has("solo"); var m := e.global_position if solo else (e.global_position + p.global_position) * 0.5; var L := 1.0 if solo else maxf(e.dist(), 1.6); var D := (2.9 + L * 0.75) * float(A.get("zoom", "1")); var yaw := deg_to_rad(float(A.get("yaw", "78"))); view.position = m + Vector3(sin(yaw) * D, 1.45, cos(yaw) * D); view.look_at(m + Vector3.UP * 0.98)
