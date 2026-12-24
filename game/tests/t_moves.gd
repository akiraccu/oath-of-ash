extends "res://tests/t_reel.gd"
## Animation film: each chain at full speed, then slowed down from another side. --part=a (weapons) | b (runs, executions, falls) | c (enemies, boss)
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--part="): part = a.substr(7)
	_stage(); _overlay()
	if part == "a": await _a()
	elif part == "b": await _b()
	else: await _c()
	get_tree().quit()
const FEET := [&"ball_l", &"ball_r"]
## seq entry: [clip, blend, from, until] ; until 0 = first chain point, -1 = end, loops: seconds to play. other = second rig driven in step: [rig, seq, weapon]
func _go(rig: ActorRig, seq: Array, sh: Array, w: Array, spd := 1.0, other: Array = [], fxmap := Callable()) -> void:
	var cb := func(k: StringName, data: Variant) -> void:
		if k == &"swoosh" and spd > 0.9: w[1].call("start")
		elif k == &"hit_off": w[1].call("stop")
		elif k == &"step": Sfx.play_at("step_stone", rig.global_position)
		elif k == &"fx" and fxmap.is_valid(): fxmap.call(String(data.id), w)
	rig.event.connect(cb); var h := rig.body_scale; var A := [[rig, seq, 0, 0.0]]; if not other.is_empty(): A.append([other[0], other[1], 0, 0.0])
	for q: Array in A:
		var r0: ActorRig = q[0]; var s0: Array = q[1][0]
		for i in 26: r0.play(StringName(s0[0]), 0.0, 1.0, float(s0[2])); r0.reset_blend(); r0.tick(1.0 / 60.0)
		r0.play(StringName(s0[0]), 0.0, 1.0, float(s0[2])); q[3] = _len(r0, s0)
	var tot := 0.0
	for s: Array in seq: rig.play(StringName(s[0]), 0.0, 1.0, float(s[2])); tot += _len(rig, s)
	rig.play(StringName(seq[0][0]), 0.0, 1.0, float(seq[0][2])); rig.reset_blend()
	var T := 0.0; var foc := rig.global_position + Vector3.UP * float(sh[5]) * h
	while T < tot - 0.001:
		var d := spd / 60.0; T += d
		for q: Array in A:
			var r: ActorRig = q[0]; var mm := r.m; r.position += r.global_basis.orthonormalized() * r.tick(d)
			if mm.get("loop", false) and mm.has("speed"): r.position += r.global_basis.orthonormalized() * Vector3(0, 0, float(mm.speed) * d * h)
			q[3] = float(q[3]) - d
			if float(q[3]) <= 0.0 and int(q[2]) + 1 < (q[1] as Array).size():
				q[2] = int(q[2]) + 1; var s: Array = q[1][q[2]]; r.play(StringName(s[0]), float(s[1]), 1.0, float(s[2])); q[3] = float(q[3]) + _len(r, s)
		var k := smoothstep(0.0, 1.0, T / tot); foc = foc.lerp(rig.global_position + Vector3.UP * float(sh[5]) * h, 1.0 - exp(-7.0 * d)); var y := deg_to_rad(lerpf(sh[0], sh[1], k)); var D := lerpf(sh[2], sh[3], k) * h
		cam.fov = sh[6]; cam.position = foc + Vector3(sin(y) * D, float(sh[4]) * h, cos(y) * D); cam.position.y = maxf(cam.position.y, 0.25); cam.look_at(foc)
		key.position = foc + Vector3(sin(y + 0.9) * 6.0, 4.2, cos(y + 0.9) * 6.0) * maxf(1.0, h * 0.8); key.look_at(foc)
		var rt := T / spd; var rl := (tot - T) / spd; fade.color.a = clampf(maxf(1.0 - rt * 6.0, 1.0 - rl * 6.0), 0.0, 1.0)
		await get_tree().process_frame
	rig.event.disconnect(cb)
func _len(r: ActorRig, s: Array) -> float:
	var mm := r.m; var en := float(s[3])
	if mm.get("loop", false): return en
	if en == 0.0: en = float(mm.combo[0]) if mm.get("combo") else float(mm.get("cancel", r.length))
	elif en < 0.0: en = r.length - 0.02
	return en - float(s[2])
func _twice(ch: String, libs: Array, wp: Array, seq: Array, z: float, s1: Array, s2: Array, cap: Array, slow := 0.3, fxmap := Callable()) -> void:
	for i in 2:
		var r := _actor(ch, libs); r.position = Vector3(0, 0, z); var w: Array = _prop.callv([r] + wp); _cap(cap[0], cap[1] if i == 0 else "Slow motion")
		await _go(r, seq, s1 if i == 0 else s2, w, 1.0 if i == 0 else slow, [], fxmap); r.queue_free(); await get_tree().process_frame
const P := ["loco", "ls", "gskt"]
func _a() -> void:
	await _twice("player", P, ["longsword", &"steel", false, "kshield"], [["ls_idle", 0.0, 0.0, 0.4], ["ls_l1", 0.14, 0.0, 0.0], ["ls_l2", 0.14, 0.0, 0.0], ["ls_l3", 0.14, 0.0, 0.9], ["ls_idle", 0.3, 0.0, 0.35]], 3.0, [-58, -34, 3.4, 3.2, 0.2, 0.95, 42], [-24, 6, 3.1, 2.9, 0.1, 0.98, 40], ["Longsword", "Three-hit chain"])
	await _twice("player", P, ["claymore", &"great", true], [["gs_idle", 0.0, 0.0, 0.3], ["gs_h_charge", 0.2, 0.0, -1.0], ["gs_h_hold", 0.1, 0.0, 0.45], ["gs_h_rel", 0.1, 0.0, 1.5], ["gs_idle", 0.35, 0.0, 0.35]], 3.0, [56, 30, 3.6, 3.4, 0.15, 0.95, 42], [-52, -26, 3.2, 3.1, 0.05, 0.95, 42], ["Claymore", "Charged overhead"], 0.33)
	await _twice("player", P, ["katana", &"steel", true], [["kt_idle", 0.0, 0.0, 0.3], ["kt_l1", 0.12, 0.0, 0.0], ["kt_l2", 0.12, 0.0, 0.0], ["kt_l3", 0.12, 0.0, 0.87], ["kt_idle", 0.3, 0.0, 0.35]], 3.0, [-52, -24, 3.3, 3.1, 0.15, 0.95, 42], [40, 16, 2.9, 2.8, 0.1, 0.98, 40], ["Katana", "Three-hit chain"])
func _b() -> void:
	await _twice("player", P, ["longsword", &"steel", false, "kshield"], [["ls_sprint", 0.0, 0.0, 1.13], ["ls_run", 0.14, 0.0, 0.82], ["roll", 0.12, 0.0, 0.66], ["ls_roll", 0.12, 0.0, 0.66], ["ls_idle", 0.3, 0.0, 0.3]], -6.0, [-66, -50, 3.8, 3.5, 0.15, 0.9, 44], [-40, -14, 3.6, 3.3, 0.12, 0.9, 42], ["Sprint, cut, roll, cut", "Four different moves, one flow"])
	for i in 2:
		_cap("Riposte", "Player and enemy animated as a pair" if i == 0 else "Slow motion"); var r := _actor("player", P); r.position = Vector3(0, 0, 2); var w := _prop(r, "longsword", &"steel", false, "kshield"); var e := _actor("bones", ["ls", "bones"]); _prop(e, "bonesword", &"steel"); e.position = Vector3(0, 0, 2.0 + 0.95); e.rotation.y = PI
		await _go(r, [["ls_parry", 0.0, 0.0, 0.48], ["riposte", 0.15, 0.0, -1.0]], [-64, -84, 3.2, 3.0, 0.1, 0.95, 42] if i == 0 else [-108, -76, 2.8, 2.6, 0.06, 1.0, 40], w, 1.0 if i == 0 else 0.33, [e, [["parried", 0.0, 0.2, 0.68], ["riposted", 0.12, 0.0, -1.0]]], func(id: String, ww: Array) -> void: if id == "impale": Sfx.play_at("riposte", r.global_position); Vfx.embers((ww[0] as Node3D).global_transform * Vector3(0, 0.6, 0), 30, 1.0, Color(1.0, 0.6, 0.3)))
		r.queue_free(); e.queue_free(); await get_tree().process_frame
	await _twice("player", P, ["longsword", &"steel", false, "kshield"], [["ls_jog_f", 0.0, 0.0, 0.7], ["knockdown", 0.08, 0.0, -1.0], ["getup", 0.1, 0.0, 1.12], ["ls_idle", 0.3, 0.0, 0.35]], -1.0, [-60, -44, 3.5, 3.3, 0.2, 0.7, 42], [-34, -12, 3.4, 3.2, 0.22, 0.65, 42], ["Knocked down, back up", "Real speed"], 0.4)
func _c() -> void:
	await _twice("vigil", ["vigil"], ["halberd", &"great", true], [["idle", 0.0, 0.0, 0.4], ["a_combo", 0.2, 0.0, 3.13], ["idle", 0.35, 0.0, 0.3]], 1.0, [-46, -24, 3.9, 3.6, 0.05, 0.95, 42], [44, 22, 3.5, 3.4, 0.0, 0.95, 42], ["Cursed Vigilant", "Halberd combo"], 0.4)
	key.light_energy = 26.0; key.spot_range = 30.0
	for i in 2:
		var r := _actor("boss", ["loco", "ls", "boss1", "boss2"]); r.position = Vector3(0, 0, -6); var w := _prop(r, "requiem", &"boss"); Vfx.glow(r, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), 0.55 if i == 0 else 2.6, 0.0); _cap("Valzein, the Ashen Seraph", "Phase I" if i == 0 else "Phase II")
		var fx := func(id: String, ww: Array) -> void:
			var g: Vector3 = (ww[0] as Node3D).global_transform * (ww[2] as Vector3); g.y = 0.0
			if id in ["slam", "ground", "impact"]: Vfx.crack(g, 2.2, 0.8, 5.0); Vfx.shockwave(g, 4.5, 0.4, Color(1.0, 0.6, 0.3)); Vfx.dust(g, 2.0, Vector3.ZERO); Sfx.play_at("boss_slam", g)
		if i == 0: await _go(r, [["idle", 0.0, 0.0, 0.4], ["a_upper", 0.2, 0.0, 0.0], ["a_leap", 0.22, 0.0, -1.0]], [-46, -20, 4.2, 4.0, -0.1, 0.95, 46], w, 1.0, [], fx)
		else: await _go(r, [["b_idle", 0.0, 0.0, 0.4], ["b_dash_1", 0.18, 0.0, 0.0], ["b_dash_2", 0.14, 0.0, 0.0], ["b_dash_3", 0.14, 0.0, -1.0]], [40, 14, 4.8, 4.4, -0.12, 0.95, 48], w, 1.0, [], fx)
		r.queue_free(); await get_tree().process_frame
