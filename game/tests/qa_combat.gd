extends Node3D
## Every transition the player can produce, measured: joint and blade-tip velocity jumps (m/s from one frame to the next, relative to his root), foot slide, blade through
## floor or own body, off hand off the hilt.   X="--headless" gd.sh run 100 res://tests/qa_combat.tscn -- --w=ls|gs|kt --set=ABCDEF [--top=30] [--thr=9] [--only=text] [--trace]
## "own" = what the clip does by itself at that moment (played alone); "excess" = what the transition adds. --cape: cloth over the head / through the legs in fast turns.
const PTS := [&"hand_r", &"hand_l", &"foot_l", &"foot_r", &"Head", &"spine_03", &"pelvis"]
const DIRS := {"f": Vector2(0, 1), "fl": Vector2(1, 1), "l": Vector2(1, 0), "bl": Vector2(1, -1), "b": Vector2(0, -1), "br": Vector2(-1, -1), "r": Vector2(-1, 0), "fr": Vector2(-1, 1)}
var p: Player; var A := {"w": "ls", "set": "ABCDEF", "top": "30", "thr": "9"}; var foe: Combatant; var rows: Array = []; var ref := {}; var cur := {}; var _P := {}; var _V := {}; var _on := false; var _clip := &""; var _since := 0.0; var _refc := &""; var frame := 0
class Dummy extends Combatant:
	func _ready() -> void: team = 1; collision_layer = 0; max_hp = 1e6; hp = 1e6; body_radius = 0.36; invulnerable = false
	func lock_point() -> Vector3: return global_position + Vector3.UP * 1.2
	func hurt_segments() -> Array[PackedVector3Array]: return []
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	seed(5); var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl)
	p = Player.new(); add_child(p); Game.player = p; Game.state = Game.State.PLAYING; var c := SoulsCamera.new(); add_child(c); c.target = p; p.owned = ["ls", "gs", "kt"]; p.auto = {"world": true}
	if not A.has("cape"): p.rig.springs.active = false
	p.rig.pose_ready.connect(_measure); await fr(5)
	for w: String in String(A.w).split(","):
		p.equip(w, true); await fr(3)
		if A.has("cape"): await _cape(w); continue
		if A.has("poses"): _poses(w); continue
		await _refs(w)
		for s: String in String(A.set): await call("_set_" + s, w)
	_report(); get_tree().quit()
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func act(a := {}) -> void: var q := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}}; q.merge(a, true); p.auto = q

# ---------- measuring ----------
func _pts() -> Dictionary:
	var o := {}; var r := p.global_position
	for b: StringName in PTS: o[b] = p.rig.bone_pos(b) - r
	o[&"TIP"] = p.wnode.global_transform * p.trace.b - r; return o
func _measure() -> void:
	var d := get_process_delta_time()
	if d <= 0.0: return
	if p.wnode != _wn: _wn = p.wnode; _P.erase(&"TIP"); _V.erase(&"TIP") # another weapon in the hand is not a movement
	frame += 1; var now := _pts(); var v := {}; var J := {}
	for b: StringName in now: if _P.has(b): v[b] = (now[b] - _P[b]) / d; if _V.has(b): J[b] = ((v[b] - _V[b]) as Vector3).length() * d * 60.0 # per 1/60 s whatever the step
	_P = now; _V = v; var c := p.rig.clip
	if _refc != &"": ref.get_or_add(_refc, []).append([p.rig.time, J]); return
	if c != _clip: _clip = c; _since = 0.0
	_since += d
	if not _on: if A.has("trace"): _pre = "      before: world %s  time %.3f clip %s bo %s u-lag %.2f vel %s" % [p.wnode.global_basis.y.snapped(Vector3.ONE * 0.01), p.rig.time, c, p.rig.mods._bo.snapped(Vector3.ONE * 0.01), p.rig.mods._bo.angle_to(p.rig.mods._bt), v.get(&"TIP", 0)]
	if not _on: return
	if _pre: print(_pre); _pre = ""
	var key := StringName("%s%s" % [p.rig.clip if p.rig.clip else (&"loco" if p.rig.moving else &"idle"), "+" + p.rig.up_clip if p.rig.up_clip else ""])
	for b: StringName in J:
		var j: float = J[b]; var own := _own(c, p.rig.time, b) if c != &"" else 0.0; var ex := j - own
		if ex > cur.ex: cur.ex = ex; cur.j = j; cur.own = own; cur.b = b; cur.at = "%s %.2f" % [key, p.rig.time if c else p.rig.phase]
		if b == &"TIP" and ex > cur.tip: cur.tip = ex
	if A.has("trace"): print("   %3d %-22s t%.3f  " % [frame, key, p.rig.time], " ".join(J.keys().map(func(b: StringName) -> String: return "%s %.1f" % [b, J[b]])), "  st ", p.st, " sp ", snappedf(p._speed, 0.1), " T ", snappedf(p.rig.inert._T, 0.01), "  blade dir ", (p.global_basis.inverse() * p.wnode.global_basis.y).snapped(Vector3.ONE * 0.01), " grip y ", snappedf(p.wnode.global_position.y - p.global_position.y, 0.01), " lag ", snappedf(p.rig.mods._bo.angle_to(p.rig.mods._bt), 0.01), " world ", p.wnode.global_basis.y.snapped(Vector3.ONE * 0.01), " vel ", (v.get(&"TIP", Vector3.ZERO) as Vector3).snapped(Vector3.ONE * 0.1), " ys ", snappedf(p.rig.inert.yaw_step, 0.01), " bw ", snappedf(p.rig.mods.blade_w, 0.01))
	# blade against the floor and against himself
	var x := p.wnode.global_transform; var a := x * p.trace.a; var e := x * p.trace.b; var fy := p.global_position.y; cur.low = minf(cur.low, minf(a.y, e.y) - fy)
	for h: Array in p.rig._hurt:
		var n := p.rig.skeleton.get_bone_name(h[0])
		if n.ends_with("_r") and (n.begins_with("hand") or n.begins_with("lowerarm") or n.begins_with("upperarm")) or n == "hand_l" or n == "lowerarm_l" and p.W.two: continue
		var g: Transform3D = p.rig.skeleton.global_transform * p.rig.mods.final_xf[h[0]]; var q := Geometry3D.get_closest_points_between_segments(a.lerp(e, 0.12), e, g * h[1], g * h[2]); var pen := float(h[3]) - q[0].distance_to(q[1])
		if pen > cur.pen: cur.pen = pen; cur.penb = "%s@%s %.2f" % [n, key, p.rig.time]
	if p.W.two and p.rig.mods._oh_w > 0.9:
		var g2 := (p.wnode.global_transform * Vector3(0, p.rig.mods.offhand_y, 0)).distance_to(p.rig.bone_xf(&"weapon_l").origin)
		if g2 > cur.gap: cur.gap = g2; cur.gapb = "%s %.2f" % [key, p.rig.time]
	var sh := INF
	if p.shield.is_inside_tree(): for u: Vector3 in [Vector3(0, -0.5, 0.03), Vector3(0, 0.36, 0.03), Vector3(0.25, 0, 0.03), Vector3(-0.25, 0, 0.03)]: sh = minf(sh, (p.shield.global_transform * u).y - fy)
	if sh < cur.shl: cur.shl = sh; cur.shb = "%s %.2f" % [key, p.rig.time]
	for k in 2: # a foot that stands (low on both frames) should not travel over the floor
		var bn: StringName = [&"ball_l", &"ball_r"][k]; var y := p.rig.bone_pos(bn); var lim := p.rig.mods._rest_ball + 0.014
		if _Bf.has(bn) and y.y - fy < lim and (_Bf[bn] as Vector3).y - fy < lim: var sl := (y - (_Bf[bn] as Vector3)).slide(Vector3.UP).length(); cur.slide += sl; if sl > cur.slm: cur.slm = sl; cur.slb = "%s@%s %.2f" % [bn, key, p.rig.time if c else p.rig.phase]
		_Bf[bn] = y
var _wn: Node3D; var _Bf := {}; var _pre := ""
func _own(c: StringName, t: float, b: StringName) -> float: # the clip's own jump within three frames of this moment
	var m := 0.0
	for r: Array in ref.get(c, []): if absf(float(r[0]) - t) < 0.052: m = maxf(m, float((r[1] as Dictionary).get(b, 0.0)))
	return m
func _refs(w: String) -> void: # every clip alone, without blending or ground
	var W: Dictionary = Arsenal.W[w]; var cl: Array = W.light + [W.run, W.roll, W.charge, W.hold, W.rel, W.artc, "roll", "backstep", "hit_f", "hit_b", "hit_l", "hit_r", "stagger", "knockdown", "getup", "guard_break", "death_f", "death_b", "land"]
	if w == "ls": cl.append("ls_parry")
	for c: String in cl:
		p.revive(Transform3D(Basis(), Vector3(0, 0.01, 0))); p.st = Player.S.SCRIPT; act(); p.rig.play(StringName(c), 0.0); p.rig.inert.reset(); _P = {}; _V = {}; _refc = StringName(c)
		var n := 0; while p.rig.clip == StringName(c) and not p.rig.done() and n < 400: await fr(1); n += 1
		_refc = &""
	p.st = Player.S.FREE

# ---------- a case: get there, do something, watch ----------
func reset(w: String) -> void:
	_on = false; Game.cam.set_lock(null); p.guarding = false; p.revive(Transform3D(Basis(), Vector3(0, 0.01, 0))); if p.weapon != w: p.equip(w, true)
	p.knock = Vector3.ZERO; p.sp = 100.0; p.fp = 60.0; p.max_hp = 1e6; p.hp = 1e6; p._recover = 0.0; p.poise = p.max_poise; act(); Engine.time_scale = 1.0
	if foe == null: foe = Dummy.new(); add_child(foe)
	foe.global_position = Vector3(0, 0, 60); foe.team = 0
func lock() -> void: foe.team = 1; foe.global_position = p.global_position + p.global_basis.z * 5.0; Game.cam.lock = foe
func start(name_: String) -> void: cur = {"n": name_, "ex": -9.0, "j": 0.0, "own": 0.0, "b": "", "at": "", "tip": 0.0, "low": 9.0, "pen": -9.0, "penb": "", "gap": 0.0, "gapb": "", "shl": 9.0, "shb": "", "slide": 0.0, "slm": 0.0, "slb": ""}; _Bf = {}; _on = true
func stop() -> void: _on = false; rows.append(cur)
func want(n: String) -> bool: return not A.has("only") or n.contains(String(A.only))
var _mv := Vector2.ZERO; var _hd := {}
func hold(mv: Vector2, hd := {}) -> void: _mv = mv; _hd = hd; act({"move": mv, "hold": hd})
func press(k: String, mv := _mv) -> void: act({"move": mv, "hold": _hd, "press": {k: true}, "release": {k: true}}); await fr(1); act({"move": _mv, "hold": _hd})
## Brings him into state `s`: idle | jog:f | walk:l | sprint | lock:br | glock:r (guard) | guard | @clip:time | charge:t | roll:t | backstep:t | parry:t | hurt kinds hit_f.. | drink:t | swap:t | drun:t (drinking while jogging)
func reach(s: String) -> void:
	var k := s.get_slice(":", 0); var v := s.get_slice(":", 1) if s.contains(":") else ""; hold(Vector2.ZERO)
	match k:
		"idle": await fr(14)
		"jog", "walk", "sprint": hold(DIRS[v].normalized() * (0.5 if k == "walk" else 1.0), {"sprint": true} if k == "sprint" else {}); await fr(38 + randi() % 10)
		"lock", "glock": lock(); hold(DIRS[v].normalized() if v != "" else Vector2.ZERO, {"guard": true} if k == "glock" else {}); await fr(38 + randi() % 10)
		"guard": hold(Vector2.ZERO, {"guard": true}); await fr(24)
		"charge": hold(Vector2.ZERO, {"heavy": true}); await press("heavy"); await till(float(v), func() -> float: return p.charge_t)
		"roll": await press("dodge", Vector2(0, 1)); await till(float(v), func() -> float: return p.rig.time)
		"backstep": await press("dodge"); await till(float(v), func() -> float: return p.rig.time)
		"parry": await press("parry"); await till(float(v), func() -> float: return p.rig.time)
		"drink": await fr(8); await press("heal"); await till(float(v), func() -> float: return p.drinking)
		"drun": hold(Vector2(0, 1)); await fr(30); await press("heal"); await till(float(v), func() -> float: return p.drinking)
		"swap": await fr(8); await press("weapon_next"); await till(float(v), func() -> float: return p.swapping)
		"srun": hold(Vector2(0, 1)); await fr(30); await press("weapon_next"); await till(float(v), func() -> float: return p.swapping)
		"hurt": await fr(10); hurt(v.get_slice(",", 0)); await fr(1); await till(float(v.get_slice(",", 1)), func() -> float: return p.rig.time)
		_:
			await fr(8); p._strike(k.substr(1), Vector3.ZERO, null); await till(float(v), func() -> float: return p.rig.time)
func till(t: float, f: Callable) -> void:
	var n := 0
	while float(f.call()) < t - 0.004 and n < 200 and (p.st != Player.S.FREE or p.drinking >= 0.0 or p.swapping >= 0.0): await fr(1); n += 1
func hurt(k: String) -> void:
	var dir: Vector3 = {"f": Vector3(0, 0, -1), "b": Vector3(0, 0, 1), "l": Vector3(-1, 0, 0), "r": Vector3(1, 0, 0)}[k.right(1)]; dir = p.global_basis * dir; var h := HitInfo.make(null, {"damage": 5.0, "poise": 200.0, "dir": dir, "point": p.global_position + Vector3.UP * 1.2 - dir * 0.2, "normal": -dir, "knockback": 0.7, "stamina": 10.0})
	if k.begins_with("heavy"): h.heavy = true; h.knockback = 1.6
	elif k.begins_with("launch"): h.heavy = true; h.launch = true; h.knockback = 1.6
	elif k.begins_with("block"): h.poise = 5.0
	elif k.begins_with("break"): h.stamina = 999.0
	elif k.begins_with("nudge"): h.poise = 0.0
	p.receive_hit(h)
## to: attack heavy art parry heal swap guard | dodge:dir or dodge | move:dir stop sprint | hit names for hurt()
func go(w: String, from: String, to: String, watch := 0.85) -> void:
	var n := "%s | %-14s > %s" % [w, from, to]
	if not want(n): return
	reset(w); await fr(4); await reach(from); start(n); var k := to.get_slice(":", 0); var v := to.get_slice(":", 1) if to.contains(":") else ""
	match k:
		"dodge": await press("dodge", DIRS[v] if v != "" else Vector2.ZERO)
		"move": hold(DIRS[v].normalized(), {})
		"walk": hold(DIRS[v].normalized() * 0.5, {})
		"sprint": hold(Vector2(0, 1), {"sprint": true})
		"stop": hold(Vector2.ZERO)
		"guard": hold(_mv, {"guard": true})
		"swap": await press("weapon_next")
		"release": hold(Vector2.ZERO)
		"end": hold(Vector2.ZERO)
		"hurt": hurt(v)
		_:
			if k == "heavy": _hd = {}
			await press(k)
	var t := 0.0
	while t < watch: await fr(1); t += get_process_delta_time()
	stop()

# ---------- the sets ----------
func _set_A(w: String) -> void: # locomotion
	for d: String in DIRS:
		await go(w, "idle", "move:" + d, 0.6); await go(w, "idle", "walk:" + d, 0.6); await go(w, "lock", "move:" + d, 0.6); await go(w, "glock", "move:" + d, 0.6)
		await go(w, "lock:" + d, "stop", 0.6); await go(w, "lock:" + d, "guard", 0.6); await go(w, "glock:" + d, "stop", 0.6)
		var ks := DIRS.keys(); for i: int in [1, 2, 3, 4]: await go(w, "lock:" + d, "move:" + ks[(ks.find(d) + i) % 8], 0.6)
		if d != "f": await go(w, "jog:f", "move:" + d, 0.6)
	await go(w, "jog:f", "stop", 0.6); await go(w, "jog:f", "sprint", 0.6); await go(w, "sprint:f", "move:f", 0.6); await go(w, "sprint:f", "stop", 0.6); await go(w, "sprint:f", "move:b", 0.7); await go(w, "sprint:f", "guard", 0.6); await go(w, "guard", "stop", 0.5); await go(w, "idle", "guard", 0.5); await go(w, "walk:f", "stop", 0.6); await go(w, "walk:f", "move:f", 0.6)
func _set_B(w: String) -> void: # every action out of every movement
	for s: String in ["idle", "jog:f", "sprint:f", "lock:l", "lock:r", "lock:b", "guard", "glock:l", "glock:b"]:
		for a: String in ["attack", "heavy", "art", "heal", "swap"] + (["parry"] if w == "ls" else []): await go(w, s, a, 0.75)
		await go(w, s, "dodge", 0.6)
		for d: String in DIRS: await go(w, s, "dodge:" + d, 0.6)
func _set_C(w: String) -> void: # out of every attack, as early as the game allows and late
	var W: Dictionary = Arsenal.W[w]
	for c: String in W.light + [W.run, W.roll, W.rel, W.artc]:
		var m := p.rig.meta(StringName(c)); var cm := float((m.get("combo", [m.cancel]) as Array)[0]); var cn := float(m.cancel); var early := minf(cm, cn * 0.86) - 0.2
		for t: float in [early, cn + 0.12]:
			for a: String in ["attack", "heavy", "art", "dodge", "dodge:f", "dodge:l", "dodge:b", "dodge:r", "guard", "move:f", "move:b"]:
				if t == early and a.begins_with("move") or t == early and a == "guard": if c != W.light[0]: continue
				await go(w, "@%s:%.2f" % [c, t], a, 0.7 if t != early else maxf(cn - early, 0.0) + 0.45)
		await go(w, "@%s:%.2f" % [c, float(m.len) - 0.2], "end", 0.6)
	for t: String in ["0.12", "0.3", "0.8", "1.5"]: for a: String in ["release", "dodge:l", "dodge:b", "dodge"]: await go(w, "charge:" + t, a, 0.8)
func _set_D(w: String) -> void: # out of rolls, steps, parries and reactions
	var S := ["roll:0.4", "roll:0.7", "backstep:0.2", "backstep:0.45", "hurt:hit_f,0.31", "hurt:hit_b,0.31", "hurt:hit_l,0.31", "hurt:hit_r,0.31", "hurt:heavy_f,0.8", "hurt:launch_f,1.15"]
	if w == "ls": S.append_array(["parry:0.3", "parry:0.5"])
	for s: String in S:
		for a: String in ["attack", "heavy", "art", "dodge", "dodge:f", "dodge:l", "dodge:b", "guard", "move:f", "move:l", "move:b", "end"] + (["parry"] if w == "ls" else []): await go(w, s, a, 0.75)
	for a: String in ["move:f", "dodge:l", "end", "attack"]: reset(w); await go(w, "guard", "hurt:break_f", 0.5); await go(w, "hurt:launch_f,1.15", a, 1.7)
func _set_E(w: String) -> void: # struck in the middle of everything
	var W: Dictionary = Arsenal.W[w]; var S := ["idle", "jog:f", "sprint:f", "lock:l", "lock:b", "charge:0.2", "charge:0.8", "roll:0.55", "backstep:0.4", "drink:0.5", "drun:0.9", "swap:0.3", "swap:0.55", "guard"]
	if w == "ls": S.append("parry:0.4")
	for c: String in W.light + [W.run, W.roll, W.rel, W.artc]: var h0 := float(p.rig.meta(StringName(c)).hit[0][0]); S.append_array(["@%s:%.2f" % [c, h0 * 0.5], "@%s:%.2f" % [c, h0 + 0.06], "@%s:%.2f" % [c, float(p.rig.meta(StringName(c)).cancel) * 0.9]])
	for s: String in S:
		for a: String in ["hit_f", "hit_b", "hit_l", "hit_r", "heavy_f", "heavy_b", "launch_f", "launch_l"]:
			if s.begins_with("@") and a in ["hit_l", "heavy_b", "launch_l"]: continue
			await go(w, s, "hurt:" + a, 0.55)
	for s: String in ["guard", "glock:l", "glock:b", "glock:f"]: await go(w, s, "hurt:block_f", 0.6); await go(w, s, "hurt:break_f", 0.6)
	await go(w, "idle", "hurt:nudge_f", 0.5)
func _set_F(w: String) -> void: # flask and swap
	for s: String in ["drink:0.2", "drink:0.8", "drink:1.3", "drun:0.3", "drun:1.0", "swap:0.15", "swap:0.38", "swap:0.6", "srun:0.2", "srun:0.5"]:
		for a: String in ["attack", "heavy", "dodge", "dodge:l", "dodge:f", "guard", "move:f", "move:l", "stop", "sprint"]: await go(w, s, a, 0.9)

func _report() -> void:
	var thr := float(A.thr); var bad := rows.filter(func(r: Dictionary) -> bool: return r.j > thr and r.ex > 2.0); bad.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.j > b.j); var top := int(A.top)
	print("CASES %d   over %.0f m/s because of the transition: %d" % [rows.size(), thr, bad.size()])
	for r: Dictionary in bad.slice(0, top): print("  jump %5.1f own %4.1f  %-8s at %-24s  %s" % [r.j, r.own, r.b, r.at, r.n])
	for q: Array in [["blade under the floor", "low", -0.05, -1, "n"], ["blade in the body", "pen", 0.05, 1, "penb"], ["off hand off the hilt", "gap", 0.05, 1, "gapb"], ["shield in the floor", "shl", -0.04, -1, "shb"], ["standing foot slides (sum)", "slide", 0.22, 1, "slb"]]:
		var b := rows.filter(func(r: Dictionary) -> bool: return float(r[q[1]]) * q[3] > float(q[2]) * q[3]); b.sort_custom(func(a: Dictionary, c: Dictionary) -> bool: return float(a[q[1]]) * q[3] > float(c[q[1]]) * q[3]); print("%s: %d" % [q[0], b.size()])
		for r: Dictionary in b.slice(0, mini(top, 12)): print("  %.2f  %-34s  %s" % [r[q[1]], r[q[4]] if q[4] != "n" else "", r.n])
	var mx := rows.map(func(r: Dictionary) -> float: return r.j); mx.sort(); if mx.size() > 3: print("median %.1f  90%% %.1f  worst %.1f" % [mx[mx.size() / 2], mx[int(mx.size() * 0.9)], mx[-1]])

# ---------- the cape in fast turns ----------
func _cape(w: String) -> void:
	var tips: Array[int] = []; var sk := p.rig.skeleton; for i in 5: tips.append(sk.find_bone("cape_%d_4" % i))
	var hem := {}; var rigid := {}; var grab := func() -> void: for b in tips: hem[b] = sk.global_transform * sk.get_bone_global_pose(b)
	p.rig.springs.modification_processed.connect(grab) # only here the simulated cloth can be read: the skeleton takes its own pose back right afterwards
	var far := 0.0
	for q: Array in [["turn180", 0.0], ["yaw 900 deg/s x 180", 900.0], ["yaw 1800 deg/s x 180", 1800.0], ["snap 180", 99999.0], ["roll back", 0.0], ["jog zigzag", 0.0], ["sprint turn", 0.0], ["gate ahead", 0.0], ["gate behind", 0.0], ["gate side", 0.0], ["gate behind, running", 0.0], ["roll f", 0.0], ["roll l", 0.0], ["backstep", 0.0]]:
		reset(w); await fr(60); var hi := -9.0; var fwd := -9.0; var left := 180.0; var t := 0.0; var worst_t := 0.0; var over := 0.0
		if q[0] in ["turn180", "jog zigzag"]: hold(Vector2(0, 1)); await fr(50)
		if q[0] == "sprint turn": hold(Vector2(0, 1), {"sprint": true}); await fr(60)
		if q[0] in ["turn180", "sprint turn"]: hold(Vector2(0, -1), _hd)
		if q[0] == "roll back": press("dodge", Vector2(0, -1))
		if q[0] == "roll f": press("dodge", Vector2(0, 1))
		if q[0] == "roll l": press("dodge", Vector2(1, 0))
		if q[0] == "backstep": press("dodge", Vector2.ZERO)
		if String(q[0]).begins_with("gate"): # the same tween as world/fog_gate.gd
			if String(q[0]).ends_with("running"): hold(Vector2(0, 1), {"sprint": true}); await fr(50); hold(Vector2.ZERO)
			var g := {"gate ahead": [Vector3(0, 0, 2.2), 0.3], "gate behind": [Vector3(0, 0, -2.2), PI], "gate side": [Vector3(2.2, 0, 0), PI * 0.5]}.get(q[0], [Vector3(0, 0, -2.2), PI]) as Array
			var a := p.global_position + p.global_basis.orthonormalized() * (g[0] as Vector3); var tt := clampf(p.global_position.distance_to(a) / 5.0, 0.18, 0.45)
			var tw := create_tween().set_parallel(); tw.tween_property(p, "global_position", a, tt); tw.tween_property(p, "rotation:y", p.rotation.y + float(g[1]), 0.22)
		while t < 1.4:
			if q[0] == "jog zigzag": hold(Vector2(1 if int(t / 0.3) % 2 == 0 else -1, 0.2).normalized())
			if q[1] > 0.0 and left > 0.0: var s := minf(left, float(q[1]) * get_process_delta_time()); p.rotation.y += deg_to_rad(s); left -= s
			await fr(1); t += get_process_delta_time(); var neck := p.rig.bone_pos(&"neck_01").y; var I := p.global_transform.affine_inverse()
			for b in tips:
				var x: Transform3D = hem[b]; var y := x.origin.y - neck; far = maxf(far, x.origin.distance_to((sk.global_transform * sk.get_bone_global_pose(b)).origin))
				if y > hi: hi = y; worst_t = t
				fwd = maxf(fwd, (I * x.origin).z)
				if y > -0.15: over += get_process_delta_time() / 5.0
		print("CAPE %s %-22s hem at most %.2f m above the neck (at %.2f s), %.2f s of hem above the shoulders, furthest forward %.2f m, cloth off the clip by up to %.2f m" % [w, q[0], hi, worst_t, over, fwd, far]); far = 0.0

# ---------- how far apart are the poses that get blended? near 180 degrees a joint may flip over ----------
func _poses(w: String) -> void:
	var L: Dictionary = Arsenal.loco(w); var sk := p.rig.skeleton
	for q: Array in [["walk_f", "walk_l"], ["walk_l", "walk_b"], ["walk_b", "walk_r"], ["walk_r", "walk_f"], ["jog_f", "jog_l"], ["jog_l", "jog_b"], ["jog_b", "jog_r"], ["jog_r", "jog_f"], ["walk_f", "jog_f"], ["walk_l", "jog_l"], ["walk_b", "jog_b"], ["walk_r", "jog_r"], ["jog_f", "sprint"], ["idle", "walk_f"], ["idle", "walk_b"], ["idle", "sprint"]]:
		var a := p.rig.tree.get_animation(p.rig._path(StringName(L[q[0]]))); var b := p.rig.tree.get_animation(p.rig._path(StringName(L[q[1]]))); var o := {}
		for i in sk.get_bone_count():
			var n := sk.get_bone_name(i); var np := NodePath("Armature/Skeleton3D:" + n); var ta := a.find_track(np, Animation.TYPE_ROTATION_3D); var tb := b.find_track(np, Animation.TYPE_ROTATION_3D)
			if ta < 0 or tb < 0: continue
			for k in 12: var x := rad_to_deg(a.rotation_track_interpolate(ta, a.length * k / 12.0).angle_to(b.rotation_track_interpolate(tb, b.length * k / 12.0))); o[n] = maxf(o.get(n, 0.0), x)
		var ks := o.keys(); ks.sort_custom(func(x: String, y: String) -> bool: return o[x] > o[y]); print("%s %-8s %-8s " % [w, q[0], q[1]], ks.slice(0, 5).map(func(n: String) -> String: return "%s %.0f" % [n, o[n]]))
	for c: String in L.values(): var t := p.rig.tree.get_animation(p.rig._path(StringName(c))); var B := ["root", "pelvis", "spine_01", "spine_02", "spine_03", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "weapon_r"]; print("   %-10s blade " % c, [0.0, 0.25, 0.5, 0.75].map(func(f: float) -> Vector3: return AnimDB.fk(t, sk, B, t.length * f).basis.y.snapped(Vector3.ONE * 0.01)))
	if A.has("bone"):
		var np := NodePath("Armature/Skeleton3D:" + String(A.bone)); var S := String(A.pair).split("-")
		var a := p.rig.tree.get_animation(p.rig._path(StringName(S[0]))); var b := p.rig.tree.get_animation(p.rig._path(StringName(S[1]))); var ta := a.find_track(np, Animation.TYPE_ROTATION_3D); var tb := b.find_track(np, Animation.TYPE_ROTATION_3D); var o := []; var j := []
		for k in 43: var qa := a.rotation_track_interpolate(ta, a.length * k / 42.0); var qb := b.rotation_track_interpolate(tb, b.length * k / 42.0); o.append(int(rad_to_deg(qa.angle_to(qb)))); if k > 0: j.append(int(rad_to_deg(qb.angle_to(b.rotation_track_interpolate(tb, b.length * (k - 1) / 42.0)))))
		print(A.pair, " ", A.bone, " apart ", o, "\n  step of ", S[1], " ", j)
