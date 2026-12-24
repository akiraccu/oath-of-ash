extends Node3D
## Automated combat proof on the real Player: hits at the blade's contact frame, misses, one hit per swing, i-frames, block, guard break, parry edges, criticals, distances.
## Run at any step:  X="--headless --fixed-fps 30" gd.sh run 55 res://tests/pl_hits.tscn      Prints PASS/FAIL and numbers; exit code 1 on failure.
var p: Player; var T := 0.0; var bad := 0; var n_ok := 0; var foe: Combatant; var rows := {}
class Post extends Combatant: ## passive sparring partner with real bone capsules
	var log_: Array = []; var host: Node; var ch := "bones"
	func _ready() -> void:
		team = 1; collision_layer = 4; collision_mask = 1; var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.35; c.height = 1.7; cs.shape = c; cs.position.y = 0.9; add_child(cs); max_hp = 1e6; hp = 1e6; max_poise = 1e9; poise = 1e9; body_radius = 0.36
		rig = ActorRig.new(); add_child(rig); rig.setup(ch, ["ls", "bones"]); rig.set_loco({"idle": "idle", "walk_f": "walk", "jog_f": "run", "sprint": "run"}, 0.0)
	func _process(d: float) -> void: rig.tick(minf(d, 0.05)); velocity = Vector3.ZERO
	func on_hit(h: HitInfo, _b: bool) -> void:
		var pl: Player = host.p; var x := pl.wnode.global_transform; var a := x * pl.trace.a; var b := x * pl.trace.b; var gap := INF
		for s: PackedVector3Array in hurt_segments(): var c := Geometry3D.get_closest_points_between_segments(a, b, s[0], s[1]); gap = minf(gap, c[0].distance_to(c[1]) - s[2].x - pl.trace.r)
		var on_blade := Geometry3D.get_closest_point_to_segment(h.point, a, b).distance_to(h.point)
		log_.append({"clip": pl.rig.clip, "t": pl.rig.time, "gap": gap, "blade": on_blade, "dmg": h.damage, "p": h.point})
func ok(name_: String, cond: bool, info := "") -> void:
	if cond: n_ok += 1
	else: bad += 1
	print("%s  %-34s %s" % ["pass" if cond else "FAIL", name_, info])
func _ready() -> void:
	seed(3); var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl)
	p = Player.new(); add_child(p); Game.player = p; Game.state = Game.State.PLAYING; var c := SoulsCamera.new(); add_child(c); c.target = p; p.owned = ["ls", "gs", "kt"]; p.auto = {"world": true}
	await wait(0.2); print("step %.2f ms" % (get_process_delta_time() * 1000.0)); var only := ""
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--only="): only = a.substr(7)
	for f: String in ["swings", "misses", "latency", "iframes", "guard", "parry", "crits", "distances", "buffers", "stamina"]:
		if only == "" or only.contains(f): await call(f)
	print("RESULT %d passed, %d failed" % [n_ok, bad]); get_tree().quit(1 if bad else 0)
func wait(s: float) -> void:
	var t := 0.0
	while t < s - 0.002: await get_tree().process_frame; t += get_process_delta_time()
func act(a := {}) -> void: var q := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}}; q.merge(a, true); p.auto = q
func tap(k: String, extra := {}) -> void: # one-frame press
	var q := extra.duplicate(); q["press"] = {k: true}; q["release"] = {k: true}; act(q); await get_tree().process_frame; act(extra)
func fresh(w := "ls", dist := -1.0, ang := 0.0) -> void:
	Game.cam.set_lock(null); Engine.time_scale = 1.0
	if is_instance_valid(foe): foe.free()
	foe = null; act(); p.revive(Transform3D(Basis(), Vector3(0, 0.02, 0))); p.equip(w, true); p.knock = Vector3.ZERO; p.fp = p.max_fp
	if dist > 0.0: foe = Post.new(); foe.set("host", self); foe.position = Vector3(sin(ang), 0.01, cos(ang)) * dist; foe.rotation.y = PI + ang; add_child(foe)
	await wait(0.15); p._recover = 0.0; p.iframes = false
func free_() -> void: # until the player may act again
	var t := 0.0
	while p.st != Player.S.FREE and t < 5.0: await get_tree().process_frame; t += get_process_delta_time()
# ---------- offence ----------
func swings() -> void:
	for w: String in ["ls", "gs", "kt"]:
		await fresh(w, 1.9); var W: Dictionary = Arsenal.W[w]
		for i in W.light.size() * 9: # hold the button: the chain runs through
			if p._buf == "": await tap("attack")
			await wait(0.12); if p.rig.clip == StringName(W.light[-1]): break
		await free_(); check_log(w + " chain", W.light)
		for k: Array in [["heavy", W.rel], ["art", W.artc]]:
			await fresh(w, 1.8); await tap(k[0]); await wait(0.3); await free_(); check_log("%s %s" % [w, k[0]], [k[1]])
		await fresh(w, 4.3 if w != "gs" else 5.0); act({"move": Vector2(0, 1), "hold": {"sprint": true}}); await wait(0.35); await tap("attack", {"move": Vector2(0, 1)}); act(); await wait(0.3); await free_(); check_log(w + " sprint attack", [W.run])
		await fresh(w, 4.4 if w == "kt" else 4.8); await tap("dodge", {"move": Vector2(0, 1)}); await wait(0.45); await tap("attack"); await wait(0.4); await free_(); check_log(w + " roll attack", [W.roll])
func check_log(name_: String, clips: Array) -> void:
	var L: Array = (foe as Post).log_; var cnt := {}; var worst := 0.0; var inside := true; var txt := ""
	for h: Dictionary in L:
		cnt[h.clip] = int(cnt.get(h.clip, 0)) + 1; worst = maxf(worst, h.blade); var m: Dictionary = p.rig.meta(h.clip); var good := false
		for q: Array in m.hit: good = good or (h.t >= float(q[0]) - 0.002 and h.t <= float(q[1]) + 0.055)
		inside = inside and good; txt += " %s@%.3f" % [h.clip, h.t]
	var every := true
	for c: String in clips: every = every and int(cnt.get(StringName(c), 0)) == int(p.rig.meta(StringName(c)).hit.size())
	ok(name_ + ": once per swing", every, txt + "" if every else txt + "  wanted " + str(clips)); ok(name_ + ": inside the window", inside and not L.is_empty()); var sp := 0.0
	for h: Dictionary in L: sp = maxf(sp, h.gap)
	ok(name_ + ": blade touches at contact", sp < 0.33 and not L.is_empty(), "end-of-frame blade is %.2f m past the skin, mark %.2f m from the edge" % [maxf(sp, 0.0), worst]); rows[name_] = L.map(func(h: Dictionary) -> float: return snappedf(h.t, 0.001))
func misses() -> void:
	for w: String in ["ls", "gs", "kt"]:
		await fresh(w, 5.6); await tap("attack"); await wait(0.3); await free_(); ok(w + ": out of reach", (foe as Post).log_.is_empty())
		await fresh(w, 1.5, PI); await tap("attack"); await wait(0.3); await free_(); ok(w + ": first swing, foe behind", (foe as Post).log_.is_empty(), str((foe as Post).log_.size()))
		await fresh(w, 1.6); foe.iframes = true; await tap("attack"); await wait(0.3); await free_(); ok(w + ": foe with i-frames", (foe as Post).log_.is_empty())
func latency() -> void:
	for w: String in ["ls", "gs", "kt"]:
		for k: String in ["attack", "dodge", "guard"]:
			await fresh(w); await wait(0.4); var h0 := p.rig.bone_pos(&"hand_r") - p.global_position; var f0 := p.rig.bone_pos(&"pelvis") - p.global_position; var x := {"hold": {"guard": true}} if k == "guard" else {"press": {k: true}, "release": {k: true}, "move": Vector2(0, 1) if k == "dodge" else Vector2.ZERO}
			act(x); var n := 0; var mv := 0.0; var t := 0.0
			while n < 20 and mv < 0.012:
				await get_tree().process_frame; n += 1; t += get_process_delta_time()
				if n == 2 and k != "guard": act()
				mv = maxf((p.rig.bone_pos(&"hand_r") - p.global_position - h0).length(), (p.rig.bone_pos(&"pelvis") - p.global_position - f0).length())
			ok("%s %s: visible" % [w, k], t < 0.068, "12 mm of movement after %d frames, %.0f ms" % [n, t * 1000.0]); act()
# ---------- defence ----------
func strike(o := {}) -> int: # a blow on the player's chest from where the foe stands
	var d := (p.global_position - foe.global_position).slide(Vector3.UP).normalized(); var h := HitInfo.make(foe, {"damage": 20.0, "poise": 10.0, "stamina": 20.0, "dir": d, "point": p.global_position + Vector3(0, 1.2, 0) - d * 0.2, "normal": -d, "parryable": true}); for k: String in o: h.set(k, o[k])
	return p.receive_hit(h)
func iframes() -> void:
	for k: Array in [["roll", Vector2(0, 1), 0.05, 0.42], ["backstep", Vector2.ZERO, 0.03, 0.25]]:
		await fresh("ls", 1.6); foe.collision_layer = 0; await tap("dodge", {"move": k[1]}); act(); var a := -1.0; var b := -1.0; var holes := 0
		while p.rig.clip == StringName(k[0]):
			if p.iframes:
				if a < 0.0: a = p.rig.time
				elif p.rig.time - b > 0.045: holes += 1
				b = p.rig.time
			await get_tree().process_frame
		var s := get_process_delta_time() + 0.002; ok("%s i-frames" % k[0], absf(a - k[2]) <= s and absf(b - k[3]) <= s and holes == 0, "%.3f .. %.3f" % [a, b])
	for q: Array in [[0.12, HitInfo.Result.DODGED], [0.36, HitInfo.Result.DODGED], [0.55, HitInfo.Result.HIT]]: # a real blade swept through the rolling body
		await fresh("ls", 1.6); foe.collision_layer = 0; await tap("dodge", {"move": Vector2(1, 0)}); act()
		while p.rig.time < q[0]: await get_tree().process_frame
		var res := [-1]; var c := p.hurt_center(); Combat.sweep(foe, c + Vector3(-1, 0.3, -1), c + Vector3(-1, -0.3, 1), c + Vector3(1, 0.3, -1), c + Vector3(1, -0.3, 1), 0.05, {}, func(t: Combatant, pt: Vector3, n: Vector3) -> void: var h := HitInfo.make(foe, {"damage": 20.0, "point": pt, "normal": n, "dir": Vector3.RIGHT}); res[0] = t.receive_hit(h))
		ok("blade through the roll at %.2f" % q[0], res[0] == q[1], "result %d" % res[0])
func guard() -> void:
	for w: String in ["ls", "gs", "kt"]:
		await fresh(w, 1.6); act({"hold": {"guard": true}}); await wait(0.4); var hp0 := p.hp; var s0 := p.sp; var r := strike(); ok(w + " block", r == HitInfo.Result.BLOCKED, "hp -%.1f of 20, stamina -%.1f" % [hp0 - p.hp, s0 - p.sp])
		await wait(0.5); ok(w + " guard comes back", p.rig.up_clip == StringName(p.W.guard), String(p.rig.up_clip)); r = strike({"dir": p.global_basis.z, "attacker": null}); ok(w + " hit from behind goes through", r == HitInfo.Result.HIT)
	await fresh("ls", 1.6); act({"hold": {"guard": true}}); await wait(0.3); p.sp = 10.0; var r2 := strike({"stamina": 60.0}); ok("guard break", r2 == HitInfo.Result.GUARD_BROKEN and p.rig.clip == &"guard_break" and p.st == Player.S.HIT); act(); var t := 0.0
	while p.st != Player.S.FREE and t < 3.0: await get_tree().process_frame; t += get_process_delta_time()
	ok("guard break: helpless time", t > 0.9 and t < 1.6, "%.2f s" % t); await fresh("ls", 1.6); act({"hold": {"guard": true}}); await wait(0.3); r2 = strike({"blockable": false}); ok("unblockable", r2 == HitInfo.Result.HIT)
func parry() -> void:
	for q: Array in [[0.02, false], [0.1, true], [0.17, true], [0.24, true], [0.32, false]]:
		await fresh("ls", 1.5); await tap("parry")
		while p.rig.time < q[0] - 0.0001: await get_tree().process_frame
		var at := p.rig.time; var r := strike(); var want: bool = at >= 0.08 and at <= 0.26; ok("parry at %.3f" % at, (r == HitInfo.Result.PARRIED) == want, "parried" if r == HitInfo.Result.PARRIED else "hit"); Engine.time_scale = 1.0
	await fresh("ls", 1.5); await tap("parry"); await wait(0.15); ok("parry: unparryable blow", strike({"parryable": false}) == HitInfo.Result.HIT)
	await fresh("kt", 1.5); act({"hold": {"guard": true}}); await wait(0.1); ok("katana deflect inside 0.2 s", strike() == HitInfo.Result.PARRIED); await wait(0.5); ok("katana late guard only blocks", strike() == HitInfo.Result.BLOCKED); Engine.time_scale = 1.0
func crits() -> void:
	for w: String in ["ls", "gs", "kt"]:
		for k: String in ["riposte", "backstab"]:
			await fresh(w); var e := Enemy.spawn("bones", Transform3D(Basis(Vector3.UP, PI if k == "riposte" else 0.0), Vector3(0.25, 0.02, 1.7)), self); e.hp = 9999.0; e.max_hp = 9999.0; await wait(0.1)
			if k == "riposte": e.on_parried(p); await wait(0.35)
			var h0 := e.hp; await tap("attack"); var good := p.st == Player.S.CRIT; var cl := p.rig.clip; await wait(0.36); var v := (e.global_position - p.global_position).slide(Vector3.UP); var side := absf(p.global_basis.x.dot(v)); var face := e.global_basis.z.dot(-v.normalized()) * (1.0 if k == "riposte" else -1.0); var sync := absf(e.rig.time - p.rig.time); var tip := 9.0
			for s: PackedVector3Array in e.hurt_segments(): var x := p.wnode.global_transform; var c := Geometry3D.get_closest_points_between_segments(x * p.trace.a, x * p.trace.b, s[0], s[1]); tip = minf(tip, c[0].distance_to(c[1]) - s[2].x - p.trace.r)
			if "--where" in OS.get_cmdline_user_args(): # where the blade runs and where the chest is, in the player's frame
				while p.rig.time < 0.42: await get_tree().process_frame
				var I := p.global_transform.affine_inverse(); var x := p.wnode.global_transform; print("   t %.2f  blade %s -> %s   chest %s  belly %s" % [p.rig.time, (I * (x * p.trace.a)).snapped(Vector3.ONE * 0.01), (I * (x * p.trace.b)).snapped(Vector3.ONE * 0.01), (I * e.rig.bone_pos(&"spine_03")).snapped(Vector3.ONE * 0.01), (I * e.rig.bone_pos(&"spine_01")).snapped(Vector3.ONE * 0.01)])
			ok("%s %s" % [w, k], good and cl == StringName(k) and h0 > e.hp and side < 0.05 and face > 0.99, "gap %.3f (want %.2f) side %.3f facing %.3f clip offset %.3f s blade in body %.2f m dmg %.0f" % [v.length(), float(p.rig.meta(StringName(k)).get("dist", 0)), side, face, sync, -tip, h0 - e.hp]); await free_(); ok("%s %s: control back" % [w, k], not p.invulnerable); e.free()
# ---------- feel ----------
func travel(s: float) -> float: var a := p.global_position; await wait(s - 0.0001); return a.distance_to(p.global_position)
func distances() -> void:
	var o := {}
	await fresh(); act({"move": Vector2(0, 1)}); await wait(1.0); o["jog 1 s"] = p.global_position.length(); await fresh(); act({"move": Vector2(0, 1), "hold": {"sprint": true}}); await wait(1.0); o["sprint 1 s"] = p.global_position.length()
	await fresh(); await tap("dodge", {"move": Vector2(0, 1)}); act(); await free_(); o["roll"] = p.global_position.length(); await fresh(); await tap("dodge"); await free_(); o["backstep"] = p.global_position.length()
	for w: String in ["ls", "gs", "kt"]: await fresh(w); await tap("attack"); await free_(); o[w + " attack 1"] = p.global_position.length()
	for k: String in o: print("  dist %-12s %.3f m" % [k, o[k]])
	ok("roll covers 4.2 m", absf(o["roll"] - 4.2) < 0.12, "%.3f" % o["roll"]); ok("backstep 2.2 m", absf(o["backstep"] - 2.2) < 0.1, "%.3f" % o["backstep"])
func buffers() -> void:
	await fresh(); await tap("attack"); await wait(0.25); await tap("attack"); await wait(0.45); ok("attack buffered 0.25 s early", p.rig.clip == &"ls_l2", String(p.rig.clip)); await free_()
	await fresh(); await tap("attack"); await wait(0.55); await tap("dodge", {"move": Vector2(0, 1)}); await wait(0.16); ok("roll out of the recovery", p.st == Player.S.ROLL, "clip %s" % p.rig.clip); await free_()
	await fresh(); await tap("dodge", {"move": Vector2(0, 1)}); await wait(0.4); await tap("attack"); await wait(0.3); ok("attack buffered in the roll", p.rig.clip == &"ls_roll", String(p.rig.clip)); await free_()
	await fresh(); await tap("attack"); await wait(0.05); await tap("attack"); await wait(0.75); ok("a click at the very start is forgotten", p.rig.clip == &"ls_l1", String(p.rig.clip)); await free_()
func stamina() -> void:
	await fresh(); var n := 0; var t := 0.0; var lc := &""
	while p.sp > 0.0 and n < 20:
		if p._buf == "": await tap("attack")
		if p.rig.clip != lc and p.rig.clip != &"": n += 1; lc = p.rig.clip
		await wait(0.03); t += 0.03
	print("  longsword: %d swings empty %.0f stamina" % [n, p.max_st]); await free_(); t = 0.0; act()
	while p.sp < p.max_st and t < 8.0: await get_tree().process_frame; t += get_process_delta_time()
	ok("stamina returns", t > 1.5 and t < 4.5, "full after %.2f s" % t); await fresh(); p.sp = 5.0; await tap("dodge", {"move": Vector2(0, 1)}); ok("last sliver still buys a roll", p.st == Player.S.ROLL, "stamina %.0f" % p.sp); await free_(); p.sp = -5.0; p._sp_wait = 9.0; await tap("attack"); await wait(0.1); ok("no attack without stamina", p.st == Player.S.FREE)
