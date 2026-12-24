extends "res://tests/qa_boss.gd"
## Final checks on top of qa_boss:  --do=watch --batch=... [--hero=stand|chase|away|circle] [--shots]   is he in the picture before the blow, how long is he seen before a dash lands, how much of the hero is covered, how close do the bodies stand afterwards
func hero_move() -> void:
	var to := (b.global_position - p.global_position).slide(Vector3.UP); var u := to.normalized(); var m := Vector3.ZERO
	match String(args.get("hero", "stand")):
		"chase": m = u if to.length() > 1.6 else Vector3.ZERO
		"away": m = -u
		"circle": m = u.cross(Vector3.UP) + u * clampf((to.length() - 3.5) * 0.4, -0.5, 0.5)
	p.auto = {"world": true, "move": Vector2(m.x, m.z).limit_length(1.0)}
	if args.get("hero", "") == "guard": p.invulnerable = false; p.hp = p.max_hp; p.sp = 100.0; p.auto["hold"] = {"guard": true}
	if args.get("hero", "") == "crit": p.auto = {"world": true, "move": Vector2(u.x, u.z) if to.length() > 2.0 else Vector2.ZERO, "press": {"attack": true} if b.crit_open() and to.length() < 2.6 and p.st == Player.S.FREE else {}}
func scr(v: Vector3) -> Vector2: ## 0..1 inside
	return Vector2(-9, -9) if c.cam.is_position_behind(v) else c.cam.unproject_position(v) / get_viewport().get_visible_rect().size
func inside(q: Vector2) -> bool: return q.x > 0.0 and q.x < 1.0 and q.y > 0.0 and q.y < 1.0
func covered() -> float: ## share of the hero's bones that his limbs hide from the lens
	var o := c.cam.global_position; var n := 0; var k := 0
	for q: StringName in [&"Head", &"spine_03", &"spine_01", &"hand_r", &"hand_l", &"calf_l", &"calf_r", &"upperarm_l", &"upperarm_r"]:
		var v := p.rig.bone_pos(q); n += 1
		for s: PackedVector3Array in b.hurt_segments():
			var z := Geometry3D.get_closest_points_between_segments(o, v, s[0], s[1])
			if z[0].distance_to(z[1]) < s[2].x and z[0].distance_to(v) > 0.25: k += 1; break
	return float(k) / n
func do_watch() -> void:
	var W := int(args.w); var H := W * 9 / 16
	for j: Dictionary in jobs():
		phase_(j.ph); await place(j.d, at_()); go(j); var g := 0; var idle := 0; var t := 0.0; var shots: Array[Image] = []; var next := float(j.from); var frames_: Array = []; var seen := -1.0; var was := true; var gaps := 9.0; var gap_t := ""; var cov := 0; var covmax := 0.0; var hid := 0; var pmin := 9.0; var pmax := -9.0; var close := 0
		while g < 1500 and idle < 30:
			hero_move(); await get_tree().process_frame; g += 1; t += 1.0 / 60.0
			if not b.ai in [Boss.A.ATTACK, Boss.A.AIR] and b.rig.clip == &"": idle += 1
			var cur := b.cur; var vis: bool = b.rig.visible
			if vis and not was: seen = t
			was = vis; pmin = minf(pmin, c.pitch); pmax = maxf(pmax, c.pitch)
			var hs: Array = b.rig.m.get("hit", []); var tt := BossMoves.touch(cur, 0, hs[0]) if cur != "" and not hs.is_empty() else -1.0
			frames_.append([t, cur, b.rig.time, tt, scr(b.rig.bone_pos(&"Head") + Vector3.UP * 0.5), scr(b.trace.tip()), scr(b.rig.bone_pos(&"spine_02")), scr(p.global_position + Vector3.UP), scr(p.rig.bone_pos(&"Head"))])
			if cur.begins_with("b_dash") and tt > 0.0 and b.rig.time >= tt and b.rig.time - 1.0 / 60.0 < tt: print("   %s seen %.3f s before the touch, dist %.2f" % [cur, t - seen, b.dist()])
			if vis and not b.airborne():
				var L := b.dist(); if L < gaps: gaps = L; gap_t = "%s %.2f" % [b.rig.clip, b.rig.time]
				if L < 1.6: close += 1
				var cv := covered(); covmax = maxf(covmax, cv); if cv > 0.6: hid += 1
				cov += 1
			if args.has("shots") and t >= next and (float(j.to) <= 0.0 or t <= float(j.to)):
				await RenderingServer.frame_post_draw; var a1 := get_viewport().get_texture().get_image(); a1.resize(W, H, Image.INTERPOLATE_LANCZOS); a1.convert(Image.FORMAT_RGB8); shots.append(a1); next += float(j.step)
			if float(j.to) > 0.0 and t > float(j.to): break
		var out := {"head": 0, "tip": 0, "torso": 0, "n": 0}
		for q: Array in frames_:
			if q[1] == "b_dive" and q[2] < q[3] and q[2] > q[3] - 0.8 or q[1] == "b_nova" and q[2] < 3.0: out.n += 1; out.head += 0 if inside(q[4]) else 1; out.tip += 0 if inside(q[5]) else 1; out.torso += 0 if inside(q[6]) else 1
		print("== %s hero %s: before the blow outside the picture %s | closest %.2f m (%s), under 1.6 m %d frames, hero mostly covered %d of %d frames (max %.0f %%) | pitch %.2f..%.2f" % [j.name, args.get("hero", "stand"), out, gaps, gap_t, close, hid, cov, covmax * 100.0, pmin, pmax])
		if not shots.is_empty():
			var cols := int(args.cols); var sheet := Image.create(W * cols, H * ceili(float(shots.size()) / cols), false, Image.FORMAT_RGB8)
			for i in shots.size(): sheet.blit_rect(shots[i], Rect2i(0, 0, W, H), Vector2i(i % cols * W, i / cols * H))
			sheet.save_jpg("user://shots/fb_%s.jpg" % j.name, 0.88); print("saved fb_", j.name, " ", shots.size())

## --do=gap --wpn=kt : how close does the blade of a roll attack come to him
func do_gap() -> void:
	b.rig.springs.active = false; phase_(1); var wp: String = args.get("wpn", "kt"); if wp != "ls": p.give_weapon(wp)
	p.equip(wp, true)
	for L: float in [1.4, 1.7, 2.0, 2.3, 2.6]:
		await place(L); var t := b.to_player()
		if args.has("behind"): b.set_process(false); p.global_position = b.global_position + (p.global_position - b.global_position).slide(Vector3.UP).rotated(Vector3.UP, PI * 0.95); await fr(3); p.auto = {"world": true, "move": Vector2.ZERO, "press": {"attack": true}}; await fr(1); p.auto.press = {}; await _gaps(L); continue
		p.global_position += t * 4.2; await fr(2); p.auto = {"world": true, "move": Vector2(-t.x, -t.z), "press": {"dodge": true}}; await fr(1); p.auto = {"world": true, "move": Vector2.ZERO, "press": {}}; await fr(20)
		p.auto = {"world": true, "move": Vector2.ZERO, "press": {"attack": true}}; await fr(1); p.auto.press = {}; await _gaps(L)
func _gaps(L: float) -> void:
		var wp := p.weapon; var o := ""
		for i in 60:
			await get_tree().process_frame
			if not p.trace.active: continue
			var x := p.trace.node.global_transform; var g := 9.0; var at := Vector3.ZERO
			for q: PackedVector3Array in b.hurt_segments(): var z := Geometry3D.get_closest_points_between_segments(x * p.trace.a, x * p.trace.b, q[0], q[1]); var e := z[0].distance_to(z[1]) - q[2].x - p.trace.r; if e < g: g = e; at = b.global_transform.affine_inverse() * z[1]
			o += "  %.2f: gap %.2f d %.2f tip %.2f of %s" % [p.rig.time, g, b.dist(), (p.global_transform.affine_inverse() * p.trace.tip()).z, at.snappedf(0.1)]
		print(wp, " ", L, " ", p.rig.clip, o)

func do_back() -> void:
	phase_(1); await place(2.0); b.set_process(false); await fr(3); var I := b.global_transform.affine_inverse()
	for q: PackedVector3Array in b.hurt_segments(): print("  seg %s - %s r %.2f" % [(I * q[0]).snappedf(0.01), (I * q[1]).snappedf(0.01), q[2].x])
	for n: String in ["pelvis", "spine_01", "spine_02", "spine_03", "Head"]: print("  ", n, " ", (I * b.rig.bone_pos(StringName(n))).snappedf(0.01))
	for i in b.rig.skeleton.get_bone_count(): var n := b.rig.skeleton.get_bone_name(i); if "wing" in n.to_lower() or "cape" in n.to_lower(): print("  ", n, " ", (I * b.rig.bone_pos(StringName(n))).snappedf(0.01))
