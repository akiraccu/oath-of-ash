extends "res://tests/qa_combat_film.gd"
## The open lines of HANDOFF_anim, one by one: when the flask heals, which fx marks fire (and are handled), how far the left hand is off the hilt in kt_art, how long the long clips hold him, and which foot steps.
const D := {"ls": [["art"]], "gs": [["art"], ["attack", "attack"], ["heavy"], ["attack", "heavy"]], "kt": [["art"], ["attack", "attack", "attack"], ["heavy"]]}
var fx := {}; var ok := {}; var ev: Array = []
func _ready() -> void:
	var b := StaticBody3D.new(); var cs := CollisionShape3D.new(); var sh := BoxShape3D.new(); sh.size = Vector3(80, 1, 80); cs.shape = sh; b.add_child(cs); add_child(b); b.position.y = -0.5
	Game.progress = Game.fresh(); p = Player.new(); add_child(p); Game.player = p; p.auto = {"move": Vector2.ZERO}; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; p.owned = ["ls", "gs", "kt"]; await fr(8); _all(p.rig)
	p.rig.event.connect(func(k: StringName, d: Variant) -> void:
		if k == &"fx": var q := "%s:%s" % [p.rig.clip, d.id]; fx[q] = p.rig.time
		if k == &"step": _foot("hero", p.rig, int(d)))
	p.hp = 20.0; p.auto = {"press": {"heal": true}}; var t := 0.0; var up := -1.0
	while t < 2.2: await fr(1); p.auto = {"move": Vector2.ZERO}; t += get_process_delta_time(); if p.hp > 20.5 and up < 0.0: up = t
	print("MISC drink: hp rises %.3f s after the press (clip mark %s), hp %.0f" % [up, p.rig.meta(&"drink").get("fx"), p.hp])
	for w: String in D:
		p.equip(w, true)
		for seq: Array in D[w]:
			p.revive(Transform3D(Basis(), Vector3(0, 0.03, 0))); p.sp = 200.0; p.fp = 60.0; await fr(20); var i := 0; t = 0.0; var gap := 0.0; var free := 0.0; var worst := 0.0; var P0 := Vector3.ZERO; var V0 := Vector3.ZERO; var n := 0; var line: Array = []; var last := ""
			while t < 4.5:
				p.auto = {"press": {seq[i]: true}, "move": Vector2.ZERO} if i < seq.size() and (i == 0 or p.rig.past("cancel") or p.rig.time > 0.35 and p.st == Player.S.ATTACK and String(p.rig.clip) != last) else {"move": Vector2.ZERO}
				if p.auto.has("press"): i += 1; last = String(p.rig.clip)
				await fr(1); var dt := get_process_delta_time(); t += dt; var m := p.rig.mods
				if p.rig.clip != &"" and (line.is_empty() or line[-1] != String(p.rig.clip)): line.append(String(p.rig.clip))
				if m.offhand and m._oh_w > 0.9: var S := p.rig.skeleton; var F := m.final_xf; gap = maxf(gap, (F[S.find_bone("weapon_r")] * Vector3(0, m.offhand_y, 0)).distance_to((F[S.find_bone("hand_l")] * S.get_bone_rest(S.find_bone("weapon_l"))).origin))
				if m.offhand and p.rig.inert.raw_gap > 0.3: worst = maxf(worst, m._oh_w)
				if p.st == Player.S.FREE and t > 0.3: break
			print("MISC %s %-22s clips %s, free after %.2f s; left hand off the hilt while gripping at most %.3f m; grip weight while the clip lets go at most %.2f" % [w, "+".join(seq), line, t, gap, worst])
	print("MISC fx fired: ", fx)
	for k: String in ["bones", "vigil"]:
		var e := Enemy.spawn(k, Transform3D(Basis(), Vector3(6, 0.03, 0)), self); e.puppet = true; _all(e.rig); await fr(20); e.rig.event.connect(func(q: StringName, d: Variant) -> void: if q == &"step": _foot(k, e.rig, int(d)))
		e._to(Enemy.A.CHASE); for mv: Vector3 in [Vector3(0, 0, 1), Vector3(1, 0, 0), Vector3(0, 0, -1)]: e.set_meta("go", [mv, 1.3]); await fr(180)
		e.queue_free(); await fr(2)
	for w: String in ["ls", "gs", "kt"]:
		p.equip(w, true); p.revive(Transform3D(Basis(), Vector3(0, 0.03, 0)))
		for mv: Vector2 in [Vector2(0, 1), Vector2(1, 0), Vector2(0, -1), Vector2(0, 0.4)]: p.auto = {"world": true, "move": mv}; await fr(120)
	print("MISC step events that name the lower foot: ", ok); get_tree().quit()
var _was_at := {}
func _foot(k: String, r: ActorRig, f: int) -> void: # a landing foot is the one in front along the way he goes; on the spot it is the lower one
	if r.mods.final_xf.size() < 5: return
	var L := r.bone_pos(&"ball_l"); var R := r.bone_pos(&"ball_r"); var o := r.global_position; var mv: Vector3 = o - _was_at.get(k, o); _was_at[k] = o; mv.y = 0.0
	if mv.length() < 0.15 or mv.length() > 3.0: return
	var ahead := (L - R).dot(mv.normalized()); var n := "%s %s" % [k, r.clip if r.clip != &"" else &"gait"]
	if not ok.has(n): ok[n] = [0, 0]
	ok[n][1] += 1; if (f == 0) == (ahead > 0.0): ok[n][0] += 1
