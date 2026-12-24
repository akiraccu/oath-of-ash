extends "res://tests/qa_combat_film.gd"
## Hitbox proof in the real level: a foe that stands still at every distance and angle, every swing judged by the SKINNED MESH (which the hit code never looks at).
## A swing must land exactly once when the blade passes through the foe and never when it does not.
##   --w=ls|gs|kt  --m=chain,heavy,art,run,roll  --at=via|stairs|up|hill  --foe=bones  --d=0.9,1.4,...  --a=-60,-30,0,30,60   (stairs, up and hill are done facing both ways)
const SPOT := {"via": [Vector3(0, 4.05, -58), [PI]], "stairs": [Vector3(0, -2.2, -35), [PI, 0.0, PI * 0.5]], "up": [Vector3(19.95, -2.0, 8.0), [0.0, PI]], "hill": [Vector3(0, 9.0, 130), [PI, 0.0, PI * 0.5]]}
var sw := {}; var out: Array = []; var foe: Enemy; var _was := false; var _hits := 0
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	var cl := CanvasLayer.new(); add_child(cl); veil = ColorRect.new(); cl.add_child(veil); Game.progress = Game.fresh()
	W = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("with_foes", false); add_child(W)
	while not W.get("ready_"): await get_tree().process_frame
	Enemy.warm(); p = Player.new(); add_child(p); Game.player = p; p.auto = {"move": Vector2.ZERO}; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; p.owned = ["ls", "gs", "kt"]; await fr(8); _all(p.rig)
	var w: String = A.get("w", "ls"); var spot: Array = SPOT[A.get("at", "via")]; var k: String = A.get("foe", "bones"); var base := _floor(spot[0])
	p.revive(Transform3D(Basis(Vector3.UP, PI), base)); p.equip(w, true); foe = Enemy.spawn(k, Transform3D(Basis(), base + Vector3(0, 0, -2)), self); foe.puppet = true; _all(foe.rig); await fr(20)
	for r: ActorRig in [p.rig, foe.rig]: r.skeleton.skeleton_updated.connect(func() -> void: _x0[r] = r.skeleton.global_transform)
	foe.hit_received.connect(func(h: HitInfo, r: int) -> void: if h.attacker == p and r != HitInfo.Result.DODGED: _hits += 1)
	var D: Array = Array(String(A.get("d", "0.9,1.4,1.8,2.1,2.4,2.8")).split(",")); var N: Array = Array(String(A.get("a", "-60,-30,0,30,60")).split(","))
	for yaw: float in spot[1]:
		for m: String in String(A.get("m", "chain,heavy,art")).split(","):
			for d: String in D: for a: String in N: await _trial(w, m, base, yaw, float(d), deg_to_rad(float(a)))
	_sum(w, k); get_tree().quit()
func _floor(q: Vector3) -> Vector3: var g := _ground(q, 3.0, 8.0); return g.position + Vector3.UP * 0.03 if g else q
func _trial(w: String, m: String, base: Vector3, yaw: float, d: float, a: float) -> void:
	var run := 2.6 if m == "run" else (4.2 if m == "roll" else 0.0); var f := Vector3(sin(yaw), 0, cos(yaw)); var hero := _floor(base - f * run * (0.0 if A.get("at", "via") != "via" else 1.0)); var at := _floor(hero + f * run + f.rotated(Vector3.UP, a) * d)
	p.revive(Transform3D(Basis(Vector3.UP, yaw), hero)); p.equip(w, true); p.sp = 200.0; p.fp = 60.0; p.auto = {"move": Vector2.ZERO}; _px.clear(); sw = {}; _was = false; _hits = 0
	foe.hp = 1e6; foe.max_poise = 1e9; foe.poise = 1e9; foe._to(Enemy.A.IDLE); foe.rig.stop(0.0); foe.knock = Vector3.ZERO; foe.velocity = Vector3.ZERO; foe.global_transform = Transform3D(Basis(Vector3.UP, yaw + PI), at); c.yaw = yaw; await fr(10)
	var t := 0.0; var n := 0; var first := true; var mv := Vector2(f.x, f.z); var idle := 0.0
	while t < 4.5 and idle < 0.25:
		var q := {"world": true, "move": Vector2.ZERO}
		match m:
			"chain": if n < 3 and (first or p.st == Player.S.ATTACK and p.rig.time > 0.3 and fmod(t, 0.2) < 0.05): q["press"] = {"attack": true}
			"heavy", "art": if first: q["press"] = {m: true}
			"run": q.move = mv if p.st != Player.S.ATTACK else Vector2.ZERO; q["hold"] = {"sprint": true} if n == 0 else {}; if t > 0.32 and n == 0 and fmod(t, 0.1) < 0.034: q["press"] = {"attack": true}
			"roll":
				if first: q.move = mv; q["press"] = {"dodge": true}
				elif p.st == Player.S.ROLL and t > 0.3 and n == 0: q["press"] = {"attack": true}
		p.auto = q; first = false; await get_tree().process_frame; var dt := get_process_delta_time(); t += dt; T += dt; if _watch(m, d, a, yaw): n += 1
		idle = idle + dt if p.st == Player.S.FREE and t > 0.4 and (m not in ["run", "roll"] or n > 0 or t > 2.0) else 0.0
	_px.clear()
## One swing = trace.active from begin to end. `full` includes the partial frames at both ends (a hit must have contact there), `core` leaves them out (contact there must be a hit).
func _watch(m: String, d: float, a: float, yaw: float) -> bool:
	var tr := p.trace; var on := tr.active; var fin := false
	if on or _was:
		if on and not _was: sw = {"m": m, "clip": p.rig.clip, "d": d, "a": rad_to_deg(a), "yaw": yaw, "full": INF, "core": INF, "n": 0}
		var near := foe.hurt_center().distance_to((tr.node.global_transform * tr.a + tr.node.global_transform * tr.b) * 0.5) < 3.2
		var g := _gap(tr, foe.rig, 10, true) if near and _px.has(tr) else INF; sw.full = minf(sw.full, g)
		if on and _was and g < sw.core: sw.core = g; sw["part"] = _part(tr) if g < 0.03 else ""
	sw["n"] = int(sw.get("n", 0)) + _hits; _hits = 0
	if _was and not on: out.append(sw); fin = true
	_was = on; _px[tr] = tr.node.global_transform.orthonormalized(); return fin
func _part(tr: WeaponTrace) -> String: # which bone the grazed skin hangs on
	var V := _skin(foe.rig, true); var x1 := tr.node.global_transform.orthonormalized(); var x0: Transform3D = _px[tr]; var m := INF; var bi := 0
	for i in 11:
		var x := x0.interpolate_with(x1, i / 10.0); var a := x * tr.a; var b := x * tr.b; var ab := b - a; var l2 := ab.length_squared()
		for j in V.size():
			var t := clampf((V[j] - a).dot(ab) / l2, 0.0, 1.0); var q := (a + ab * t).distance_squared_to(V[j])
			if q < m: m = q; bi = j
	return foe.rig.skeleton.get_bone_name(_verts[foe.rig][bi][0][0])
func _sum(w: String, k: String) -> void:
	var hit := 0; var miss := 0; var dbl: Array = []; var ghost: Array = []; var lost: Array = []; var hmax := 0.0; var mmin := INF; var per := {}
	for s: Dictionary in out:
		var c0: String = s.clip; if not per.has(c0): per[c0] = [0, 0, 0.0, INF]
		if s.n > 1: dbl.append(s)
		if s.n > 0:
			hit += 1; per[c0][0] += 1; hmax = maxf(hmax, s.full); per[c0][2] = maxf(per[c0][2], s.full)
			if s.full > 0.12: ghost.append(s)
		else:
			miss += 1; per[c0][1] += 1; mmin = minf(mmin, s.core); per[c0][3] = minf(per[c0][3], s.core)
			if s.core < 0.03: lost.append(s)
	print("GRID %s vs %s at %s: %d swings, %d hit, %d miss | twice %d, hit without contact (> 0.12 m) %d, contact (< 0.03 m) without hit %d | widest hit %.3f m, closest miss %.3f m from the skin" % [w, k, A.get("at", "via"), out.size(), hit, miss, dbl.size(), ghost.size(), lost.size(), hmax, mmin])
	for c0: String in per: print("  GRID %-14s hit %3d (skin within %.3f m)  miss %3d (closest %.3f m)" % [c0, per[c0][0], per[c0][2], per[c0][1], per[c0][3]])
	for z: Array in [["TWICE", dbl], ["GHOST", ghost], ["LOST", lost]]: for s: Dictionary in (z[1] as Array).slice(0, 12): print("  GRID ", z[0], " ", s)
