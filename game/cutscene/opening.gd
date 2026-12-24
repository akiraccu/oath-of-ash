class_name CineOpening extends RefCounted
## The opening, 78 s, cut to opening.ogg (cues in docs/MUSIC.md). Nine shots on film sets, then the real grave: the knight rises and the camera ends behind his shoulder without a cut.
var D: Director; var S: Node3D; var N: Node3D; var F: Node3D; var C: Node3D
var kS: CineSets.Sky2; var kN: CineSets.Sky2; var kF: CineSets.Sky2; var kC: CineSets.Sky2
var seraph: CineSets.Body; var hollow: CineSets.Body; var orb: MeshInstance3D; var orb_l: OmniLight3D; var orb_k := 1.0; var orb_in := 0.0; var fire_l: OmniLight3D; var glowed := 0.03
var flames: Array = []; var flame_l: Array[OmniLight3D] = []; var flame_t: Array = []; var wave_t := -1.0; var built := false; var _cl: Array = []; var ember_l: OmniLight3D; var last_p := Vector3(0, 1.3, 0.3)
const SUN := Vector2(15.0, 0.0)
## Heavy part, behind the loading screen. Yields between sets so that the loading screen stays alive.
func build(d: Director) -> void:
	D = d; var h := d.sets; var tr := d.get_tree()
	S = CineSets.statue(h); kS = CineSets.sky(S, {"fog": 0.010, "fog_len": 60.0, "shaft": 2.2, "exposure": 1.05, "ambient": 0.32, "inject": 0.05, "sat": 1.04}); kS.p("zenith", Color(0.10, 0.19, 0.36)); kS.p("cloud_dark", Color(0.10, 0.115, 0.16)); kS.env.adjustment_contrast = 1.14; await tr.process_frame
	N = CineSets.nave(h); kN = CineSets.sky(N, {"fog": 0.0062, "fog_len": 64.0, "shaft": 1.3, "exposure": 1.2, "ambient": 0.20, "inject": 0.0, "shadow": 70.0}); kN.env.ssr_enabled = true; kN.env.ssr_max_steps = 72; kN.env.ssr_fade_out = 1.0; await tr.process_frame
	F = CineSets.field(h); kF = CineSets.sky(F, {"fog": 0.013, "fog_len": 90.0, "shaft": 0.55, "exposure": 1.2, "ambient": 0.8, "shadow": 90.0, "sat": 0.82}); kF.cor_e = 1.7; kF.cold = Color(1.0, 0.66, 0.42); kF.aim(10.5, -5.0, Vector2(17.0, -24.0)); kF.p("sun_r", 0.062); kF.p("burn", 0.42); kF.p("cover", 0.55); kF.p("sky_e", 0.9)
	_cl = [CineSets.spot(F, Vector3(-1.5, 0.95, -1.35), Vector3(0, 0.06, 0), Color(1.0, 0.72, 0.46), 2.6, 5.0, 24.0), CineSets.spot(F, Vector3(1.6, 0.9, 1.5), Vector3(0, 0.06, 0), Color(1.0, 0.86, 0.70), 1.5, 5.0, 26.0, false)]; await tr.process_frame
	C = CineSets.chapel(h); kC = CineSets.sky(C, {"fog": 0.030, "fog_len": 24.0, "exposure": 1.2, "ambient": 0.30, "inject": 0.0, "shaft": 3.0}); kC.cor_e = 0.30; kC.cold = Color(0.50, 0.62, 0.95); kC.aim(40.0, 20.0, Vector2(38.0, 16.0)); kC.p("sky_e", 0.10); kC.p("corona", 0.0); kC.eclipse(Vector2(0.012, 0.004)); await tr.process_frame
	seraph = CineSets.Body.new(); N.add_child(seraph); seraph.make("boss", ["loco", "ls", "boss1", "boss2"], "requiem"); CineSets.boss_grip(seraph); seraph.rooted = false
	hollow = CineSets.Body.new(); F.add_child(hollow); hollow.make("bones", ["loco", "bones"]); await tr.process_frame
	Vfx.glow(seraph.rig, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), 0.03, 0.01); orb = CineSets.quad(N, "light", Vector2(3.4, 3.4)); orb_l = CineSets.omni(N, Vector3.ZERO, Color(1.0, 0.66, 0.34), 5.0, 13.0, true, 1.4); fire_l = CineSets.omni(N, Vector3.ZERO, Color(1.0, 0.30, 0.07), 0.0, 16.0, false, 1.0)
	flames = C.get_meta("flames"); var last: Array = []
	for i in flames.size(): flame_t.append(0.0)
	_order_flames()
	for p: Vector3 in [Vector3(-0.8, 1.45, 0.25), Vector3(0.85, 1.42, 0.25), Vector3(-2.3, 1.6, -0.65), Vector3(2.3, 1.6, -0.85)]: flame_l.append(CineSets.omni(C, p, Color(1.0, 0.52, 0.20), 1.5, 6.5, flame_l.size() < 2, 0.8))
	built = true
static func ready_(o: CineOpening) -> bool: return o != null and o.built and is_instance_valid(o.S)
func _order_flames() -> void: ## snuffed from the wings to the middle; the very last one is the candle nearest to the praying hands
	var idx := range(flames.size())
	var key := func(i: int) -> float: var p := (flames[i] as Node3D).position; return -(absf(p.x - 0.05) + 0.25 * absf(p.z - 0.36)) + fposmod(i * 0.618, 1.0) * 0.55
	idx.sort_custom(func(a: int, b: int) -> bool: return key.call(a) < key.call(b)); var n := idx.size(); var best: int = idx[-1]; var bd := 99.0
	for i: int in idx: var p := (flames[i] as Node3D).position; var dd := p.distance_to(Vector3(0.05, 1.25, 0.36)) - p.y * 0.8; if dd < bd: bd = dd; best = i
	idx.erase(best); idx.append(best); last_p = (flames[best] as Node3D).position
	for k in n: flame_t[idx[k]] = 53.05 if k == n - 1 else 47.0 + 5.0 * pow(float(k) / maxf(1.0, n - 2), 0.82)
func _at(set_: Node3D, v: Vector3) -> Vector3: return set_.position + v
func _bone(n: StringName, off := Vector3.ZERO) -> Vector3: return seraph.rig.bone_pos(n) + off
func _off(n: StringName, off: Vector3) -> Vector3: return seraph.rig.bone_pos(n) + seraph.global_basis * off ## in his own axes: x his left, z his front
func _facing(yaw: float, pos: Vector3, clip: StringName, t: float) -> void: seraph.position = pos; seraph.rotation.y = yaw; seraph.settle(clip, t, 30)

func cine() -> Cine:
	var c := Cine.new("opening", 78.0); c.music = "opening"; c.music_at = 0.0; c.tick = _tick
	# ---- 1. the light: a stone angel against the sun, the lens climbs until the disc is her halo ----
	var hd := Vector3(0.0, 4.72, 0.15); var sd := CineSets.Sky2.dir(SUN.x, SUN.y); var e1 := hd - sd * 10.5
	c.shot(0.0, {"sets": [S], "env": kS.env, "hand": 0.12, "ease": 0.7, "focus": 9.5, "blur": 0.05, "k": [[_at(S, Vector3(2.3, 0.75, 9.8)), _at(S, Vector3(0.5, 2.9, 0)), 34.0, 1.5], [_at(S, Vector3(1.1, 1.5, 10.2)), _at(S, Vector3(0.2, 3.7, 0)), 33.0, 0.6], [_at(S, e1 + Vector3(0.05, -0.05, 0)), _at(S, Vector3(0.0, 4.45, 0)), 31.0]],
		"begin": func() -> void: Vfx.ash_fall(0.45, 0.0)})
	# ---- 2. the nave: he kneels alone before the altar, the Light in front of him ----
	c.shot(9.3, {"sets": [N], "env": kN.env, "xfade": 1.5, "hand": 0.14, "focus": 14.0, "blur": 0.03, "k": [[_at(N, Vector3(-4.9, 0.42, 6.2)), _at(N, Vector3(-0.9, 2.6, -11)), 31.0], [_at(N, Vector3(-2.4, 0.46, 1.6)), _at(N, Vector3(-0.7, 2.5, -11)), 31.0]],
		"begin": func() -> void: _facing(PI, Vector3(0, 0, -11.0), &"cin_kneel", 0.5); kN.aim(24.0, 14.0, Vector2(38.0, 62.0)); Vfx.ash_fall(0.30, 0.1)})
	# ---- 3. the keeper: his face over the hilt, warmed by what he guards ----
	c.shot(15.5, {"sets": [N], "env": kN.env, "hand": 0.10, "focus": func() -> Vector3: return _bone(&"Head"), "blur": 0.07, "near": 0.03, "k": [[func() -> Vector3: return _off(&"Head", Vector3(-1.75, -0.62, 2.35)), func() -> Vector3: return _off(&"Head", Vector3(0.10, -0.30, 0.1)), 33.0, -2.0], [func() -> Vector3: return _off(&"Head", Vector3(-1.10, -0.30, 2.45)), func() -> Vector3: return _off(&"Head", Vector3(0.10, 0.02, 0.1)), 31.0]],
		"begin": func() -> void: _pose = CinePose.on(seraph.rig, CineBoss.PRAY); _pose.k = 1.0})
	# ---- 4. "devoured the light": face on, wings like a shrine; the Light sinks into him and the cracks answer ----
	c.shot(21.3, {"sets": [N], "env": kN.env, "hand": 0.16, "focus": func() -> Vector3: return _bone(&"Head"), "blur": 0.05, "k": [[func() -> Vector3: return _off(&"spine_03", Vector3(0.35, -0.95, 5.6)), func() -> Vector3: return _off(&"spine_03", Vector3(0.0, 0.25, 0.0)), 40.0, 1.0], [func() -> Vector3: return _off(&"spine_03", Vector3(0.12, -0.55, 3.6)), func() -> Vector3: return _off(&"spine_03", Vector3(0.0, 0.22, 0.0)), 38.0]]})
	# ---- 5. the disc closes ----
	c.shot(27.0, {"sets": [S], "env": kS.env, "hand": 0.10, "ease": 0.4, "k": [[_at(S, Vector3(0.0, 34.0, 13.0)), _at(S, Vector3(0.0, 34.0, 13.0) + CineSets.Sky2.dir(21.2, -2.6) * 10.0), 15.0, -3.0], [_at(S, Vector3(0.0, 34.0, 13.0)), _at(S, Vector3(0.0, 34.0, 13.0) + CineSets.Sky2.dir(22.8, -0.9) * 10.0), 12.0, -1.0]],
		"begin": func() -> void: kS.aim(24.0, 0.0); kS.env.glow_intensity = 0.20; kS.env.glow_bloom = 0.0; kS.p("sun_e", 6.0); Vfx.ash_fall(0.25, 0.0)})
	# ---- 6. wings of ember under the black sun, the sky catches fire on the hit (33.1) ----
	var hs := CineSets.Sky2.dir(19.5, 0.0); var e6 := _at(N, Vector3(0.0, 2.95, -11.0)) - hs * 7.4
	c.shot(31.0, {"sets": [N], "env": kN.env, "hand": 0.30, "ease": 0.6, "k": [[e6 + Vector3(0.0, 0.0, -0.6), _at(N, Vector3(0.0, 2.35, -11)), 50.0, -1.5], [e6 - hs * 1.6, _at(N, Vector3(0.0, 2.55, -11)), 54.0, 0.0]],
		"begin": func() -> void:
			if is_instance_valid(_pose): _pose.queue_free()
			_facing(0.0, Vector3(0, 0, -11.0), &"cin_ignite", 2.2); orb_k = 0.0; kN.aim(19.5, 0.0, Vector2(30.0, 24.0)); kN.p("sun_r", 0.115); kN.p("cover", 0.40); Vfx.ash_fall(0.35, 0.5)
			for q: Node3D in N.get_meta("far"): q.visible = false})
	# ---- 7. all that remained: the field ----
	c.shot(36.5, {"sets": [F], "env": kF.env, "hand": 0.16, "focus": [[36.5, 2.4], [38.6, 2.4], [40.6, 16.0]], "blur": 0.07, "k": [[_at(F, Vector3(-0.15, 0.62, 13.8)), _at(F, Vector3(0.1, 1.35, -14)), 37.0, 1.0], [_at(F, Vector3(0.10, 0.50, 9.4)), _at(F, Vector3(0.1, 1.55, -14)), 37.0]],
		"begin": func() -> void: Vfx.ash_fall(0.9, 0.35); hollow.settle(&"walk_f" if hollow.rig.has(&"walk_f") else &"idle", 0.3, 10); hollow.halt = true})
	# ---- 8. the crown in the mud; something that was a man goes by behind it ----
	c.shot(42.0, {"sets": [F], "env": kF.env, "hand": 0.10, "near": 0.02, "focus": func() -> Vector3: return _at(F, Vector3(0.03, 0.08, 0.09)), "blur": 0.13, "k": [[_at(F, Vector3(0.34, 0.125, 0.66)), _at(F, Vector3(-0.02, 0.085, 0.0)), 25.0, 2.0], [_at(F, Vector3(0.16, 0.115, 0.60)), _at(F, Vector3(-0.02, 0.09, 0.0)), 25.0]],
		"begin": func() -> void: hollow.position = Vector3(-2.7, 0.05, -4.6); hollow.rotation.y = deg_to_rad(82.0); hollow.halt = false; hollow.rig.loco_vel = Vector2(0, 0.8)})
	# ---- 9. candles ----
	c.shot(46.0, {"sets": [C], "env": kC.env, "hand": 0.12, "ease": 0.9, "focus": [[46.0, func() -> Vector3: return _at(C, Vector3(-0.2, 1.4, 0.1))], [50.0, func() -> Vector3: return _at(C, last_p)]], "blur": 0.09, "k": [[_at(C, Vector3(1.15, 1.30, 4.1)), _at(C, Vector3(-0.05, 1.78, -0.6)), 42.0], [_at(C, Vector3(0.85, 1.32, 2.7)), _at(C, last_p + Vector3(0.05, 0.22, 0)), 36.0], [_at(C, last_p + Vector3(0.42, 0.05, 1.15)), _at(C, last_p + Vector3(0.0, 0.0, 0)), 32.0]],
		"begin": func() -> void: Vfx.ash_fall(0.0, 0.0)})
	_grave(c)
	c.fade(0.0, 1.0, 0.0); c.fade(0.25, 0.0, 2.6); c.fade(53.5, 1.0, 0.5); c.fade(54.5, 0.0, 1.8)
	for q: Array in [[3.0, "n01"], [9.5, "n02"], [21.5, "n03"], [36.5, "n04"], [46.0, "n05"], [54.0, "n06"], [63.5, "n07"]]: c.say(q[0], q[1])
	c.at(0.0, func() -> void: Sfx.ambience({"wind_night": -10.0}, 1.0)); c.sfx(1.0, "wind_gust", null, -8.0); c.sfx(10.2, "chain_sway", null, -14.0)
	c.at(9.3, func() -> void: Sfx.ambience({"cathedral_hum": -8.0, "water_drip": -8.0}, 1.2)); c.sfx(33.1, "boss_burst", null, -7.0); c.sfx(33.15, "wing_burst", null, -4.0)
	c.at(36.5, func() -> void: Sfx.ambience({"wind_night": -5.0, "ember_crackle": -12.0}, 0.8)); c.sfx(38.5, "crow", null, -10.0); c.at(46.0, func() -> void: Sfx.ambience({"cathedral_hum": -6.0}, 0.8))
	c.at(33.1, func() -> void: _burst()); return c
func _ember(T: float) -> void: ## the oath under the ash: one coal that breathes
	if is_instance_valid(ember_l): ember_l.light_energy = 1.1 * smoothstep(58.2, 60.5, T) * (1.0 - smoothstep(66.0, 70.0, T)) * (0.8 + 0.2 * sin(T * 2.6) + 0.08 * sin(T * 17.0))
var _pose: CinePose
func _burst() -> void:
	Vfx.glow(seraph.rig, "res://char/boss_glow.png", Color(1.0, 0.33, 0.06), 3.0, 0.9); var p := seraph.global_position; Vfx.embers(p + Vector3.UP * 2.6, 90, 2.2, Color(1.0, 0.42, 0.10)); D.bump(0.55); wave_t = 0.0
func _tick(T: float, d: float) -> void:
	# sun: far apart -> first bite at 21 s -> closed at 33.1
	var u := smoothstep(20.0, 33.05, T); var m := Vector2(2.5, 0.9).lerp(Vector2(0.012, 0.004), 1.0 - pow(1.0 - u, 1.35)); if is_instance_valid(S): kS.eclipse(m if T > 20.0 else Vector2(9, 3)); kN.eclipse(m if T > 26.0 else Vector2(9, 3))
	if is_instance_valid(S) and S.visible: kS.p("cover", lerpf(0.52, 0.42, u)); kS.p("corona", 1.0)
	_ember(T); _steps(d)
	if T > 54.0: CineSets.eyes(smoothstep(63.85, 64.35, T) * (1.0 + 2.2 * exp(-maxf(T - 64.35, 0.0) * 1.6)))
	# the Light and what it becomes
	if is_instance_valid(N) and N.visible and seraph.rig:
		var f := seraph.global_basis.z; var ch := seraph.rig.bone_pos(&"spine_03"); orb_in = smoothstep(22.8, 26.0, T); var o := Vector3(0.0, 1.95, 1.2) if T < 15.45 else Vector3(0.66, 0.02, 0.95).lerp(Vector3(0.10, -0.62, 1.05), smoothstep(20.9, 23.2, T)) # above his folded wings while the lens stands behind him, beside his face when it stands before him
		var pos := (seraph.rig.bone_pos(&"Head") + seraph.global_basis * o + Vector3.UP * 0.04 * sin(T * 0.9)).lerp(ch + f * 0.30 - Vector3.UP * 0.1, orb_in * orb_in * (3.0 - 2.0 * orb_in)); orb.global_position = pos; orb_k = (1.0 - smoothstep(25.0, 26.4, T)) if T < 30.0 else 0.0
		var close := smoothstep(15.45, 15.5, T); orb.scale = Vector3.ONE * lerpf(1.15, 0.62 if T > 21.3 else 0.40, close) * lerpf(1.0, 0.55, orb_in); (orb.material_override as ShaderMaterial).set_shader_parameter("power", orb_k * lerpf(0.9, 0.42, close) * (1.0 + 1.1 * sin(orb_in * PI))); (orb.material_override as ShaderMaterial).set_shader_parameter("wild", lerpf(0.25, 1.0, orb_in)); orb.visible = orb_k > 0.01
		orb_l.global_position = pos + f * 0.15; orb_l.light_energy = lerpf(5.0, 2.4, close) * orb_k * (0.94 + 0.06 * sin(T * 1.7)); orb_l.light_volumetric_fog_energy = lerpf(1.4, 0.35, close); var g := 0.03 + smoothstep(24.0, 26.8, T) * 2.0 if T < 30.0 else 0.8
		if T < 33.1 and absf(g - glowed) > 0.06: glowed = g; Vfx.glow(seraph.rig, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), g, 0.12)
		if wave_t >= 0.0:
			wave_t += d; var b := smoothstep(0.0, 0.5, wave_t); kN.p("burn", b); kN.p("wave", wave_t * 1.35 if wave_t < 2.3 else -1.0); fire_l.global_position = seraph.global_position + Vector3(0, 3.2, 1.0); fire_l.light_volumetric_fog_energy = 0.25; fire_l.light_energy = b * (4.0 + 1.2 * sin(T * 21.0) * sin(T * 13.7)); kN.sun.light_volumetric_fog_energy = 0.5; kN.sun.light_energy = 0.24 + 0.5 * b; kN.sun.light_color = Color(1.0, 0.42, 0.20)
		if orb_in > 0.05 and orb_in < 0.9 and randf() < d * 26.0: Vfx.embers(pos + Vector3(randf_range(-0.9, 0.9), randf_range(-0.7, 0.9), 0) - f * -0.6, 1, 0.3, Color(1.0, 0.62, 0.26))
	if is_instance_valid(C) and C.visible:
		var alive := [0.0, 0.0, 0.0, 0.0]; var tot := [0.0, 0.0, 0.0, 0.0]
		for i in flames.size():
			var x := T - float(flame_t[i]); var life := 1.0 if x < 0.0 else (1.0 - smoothstep(0.0, 0.32, x) if x < 0.4 else maxf(-1.0, -x * 0.35)); var fl: MeshInstance3D = flames[i]; fl.set_instance_shader_parameter("life", life); fl.set_instance_shader_parameter("draught", exp(-absf(x + 0.12) * 6.0) * 2.0)
			var p := fl.position; var k := (0 if p.x < 0.1 else 1) if absf(p.x) < 1.7 else (2 if p.x < 0.0 else 3); tot[k] += 1.0; alive[k] += clampf(life, 0.0, 1.0)
			if x >= 0.0 and x - d < 0.0: Vfx.pool.puff.put(fl.global_position + Vector3.UP * 0.03, Vector3(0.02, 0.16, 0.0), 0.05, 2.6, 0.03, 4.0, 0.4, Color(0.5, 0.5, 0.52, 0.10), 0.0, 1.0, 0.1); Sfx.play("cloth", -16.0, randf_range(1.2, 1.5))
		for k in 4: flame_l[k].light_energy = 1.7 * (alive[k] / maxf(1.0, tot[k])) * (0.92 + 0.08 * sin(T * 11.0 + k) * sin(T * 7.3 + k * 2.0)) * (1.35 if k < 2 else 1.0)
	if is_instance_valid(F) and F.visible: kF.eclipse(Vector2(0.012, 0.004))

# ---------- the real grave ----------
func grave() -> Transform3D:
	var w := Game.world; var mk: Dictionary = w.get("mark") if w and w.get("mark") is Dictionary else {}; return mk.get("grave", w.spawn if w and w.get("spawn") else Transform3D())
func _grave(c: Cine) -> void:
	var G := grave(); G.basis = G.basis.orthonormalized(); var p := Game.player
	var w := func(v: Vector3) -> Vector3: return G * v
	var hip := func() -> Vector3: return p.rig.bone_pos(&"spine_03") if p.rig and p.rig.ready_ok else G.origin + Vector3.UP
	c.shot(53.95, {"world": true, "hand": 0.14, "focus": [[54.0, 14.0], [58.5, 14.0], [62.0, func() -> Vector3: return p.rig.bone_pos(&"Head")]], "blur": 0.05, "ease": 1.0, "k": [[w.call(Vector3(-2.3, 3.1, -8.6)), w.call(Vector3(1.5, 3.6, 40.0)), 42.0, 1.5], [w.call(Vector3(-1.5, 2.9, -5.2)), w.call(Vector3(0.7, 0.9, 7.0)), 41.0, 0.8], [w.call(Vector3(-0.45, 2.55, -1.9)), w.call(Vector3(0.05, 0.1, -0.1)), 39.0]],
		"begin": func() -> void:
			D.clear_sets(); Vfx.ash_fall(0.7, 0.06); Sfx.ambience({"wind_night": 0.0}, 2.0)
			if Game.world.has_method("set_mood"): Game.world.set_mood("hill", 0.0)
			_wake(p); p.revive(G); p.st = Player.S.SCRIPT; p.rig.play(&"rise_grave", 0.0, 0.0, 0.0); p.rig.reset_blend()
			ember_l = CineSets.omni(Game.world, Vector3.ZERO, Color(1.0, 0.62, 0.30), 0.0, 3.2, false, 1.0); ember_l.top_level = true; ember_l.global_position = w.call(Vector3(0.1, 0.55, -0.25))})
	for i in 14: c.at(58.6 + i * 0.32, func() -> void: Vfx.embers(p.rig.bone_pos(&"spine_03") + Vector3(0, 0.1, 0), 3, 0.22, Color(1.0, 0.46, 0.14)))
	c.at(63.6, func() -> void: _rise(p))
	# from here one single move: down on him at the bottom of the pit (from any lower his knees hide his face), sinking while he rises, round his right side while he climbs out, and into the gameplay camera
	var X := out(); X.basis = X.basis.orthonormalized()
	var w2 := func(v: Vector3) -> Vector3: return X * v
	var hd := func(y: float) -> Vector3: return (p.rig.bone_pos(&"Head") if p.rig and p.rig.ready_ok else G.origin + Vector3.UP) + Vector3.UP * y
	# the word reaches him: straight down on the helmet, and behind the slits something lights up
	var hr := func(v: Vector3) -> Vector3: return (p.rig.bone_pos(&"Head") if p.rig and p.rig.ready_ok else G.origin) + G.basis * v
	c.shot(63.2, {"world": true, "hand": 0.06, "ease": 0.5, "near": 0.02, "blur": 0.10, "focus": hr.bind(Vector3(0.0, 0.10, -0.08)), "k": [[hr.bind(Vector3(0.0, 0.66, -0.150)), hr.bind(Vector3(0.0, 0.08, -0.080)), 33.0, 180.0], [hr.bind(Vector3(0.0, 0.50, -0.145)), hr.bind(Vector3(0.0, 0.08, -0.082)), 30.0, 180.0]]})
	c.at(54.0, func() -> void: CineSets.eyes(0.0)); c.sfx(63.85, "oath_ignite", null, -13.0, 1.5)
	c.shot(65.1, {"world": true, "hand": 0.18, "ease": 1.0, "focus": [[65.2, func() -> Vector3: return p.rig.bone_pos(&"Head")], [74.5, func() -> Vector3: return p.rig.bone_pos(&"Head")], [77.0, 40.0]], "blur": 0.05, "near": 0.04, "k": [
		[w.call(Vector3(0.34, 1.42, 1.76)), func() -> Vector3: return (hip.call() as Vector3) + Vector3.UP * 0.12, 36.0, 1.5, 65.1], [w.call(Vector3(0.36, 1.26, 2.05)), func() -> Vector3: return (hip.call() as Vector3) + Vector3.UP * 0.14, 37.0, 0.8, 66.4], [w.call(Vector3(0.40, 0.74, 2.85)), hd.bind(-0.02), 38.0, 0.0, 69.6],
		[w2.call(Vector3(-1.35, 1.05, 1.9)), hd.bind(0.02), 40.0, 0.0, 72.1], [w2.call(Vector3(-2.05, 1.30, 0.45)), w2.call(Vector3(-0.1, 1.74, 0.80)), 43.0, 0.0, 73.7], [w2.call(Vector3(-1.75, 1.62, -1.45)), w2.call(Vector3(0.15, 1.98, 2.6)), 48.0, 0.0, 75.3], [func() -> Vector3: return (D.gameplay_view()[0] as Transform3D).origin, func() -> Vector3: var x: Transform3D = D.gameplay_view()[0]; return x.origin - x.basis.z * 5.0, 58.0, 0.0, 78.0]]})
	c.at(71.05, func() -> void: _climb = 0.0; p.process_mode = Node.PROCESS_MODE_DISABLED; p.rig.stop(0.45))
	c.at(73.4, func() -> void: if is_instance_valid(D.ui): D.ui.title_card(4.4))
	c.at(74.2, func() -> void: p.rig.play(&"awe", 0.5))
	c.done = _end
func out() -> Transform3D: var w := Game.world; return w.spawn if w and w.get("spawn") else grave() ## where the journey starts: one step out of the grave
var _climb := -1.0; const CLIMB := 2.9
func _steps(d: float) -> void: ## he leaves the pit on his own feet; the scene moves him, his legs keep pace
	var p := Game.player
	if _climb < 0.0 or not is_instance_valid(p) or p.process_mode != Node.PROCESS_MODE_DISABLED: return
	var a := grave(); var b := out(); var L := a.origin.distance_to(b.origin); var x0 := smoothstep(0.0, CLIMB, _climb); _climb += d; var x1 := smoothstep(0.0, CLIMB, _climb); var v := (x1 - x0) * L / maxf(d, 0.001)
	p.rig.loco_vel = Vector2(0.0, v); p.global_position = Vector3(lerpf(a.origin.x, b.origin.x, x1), lerpf(a.origin.y, b.origin.y, smoothstep(0.12, 0.62, x1)), lerpf(a.origin.z, b.origin.z, x1)); p.rig.tick(minf(d, 0.05))
func _wake(p: Player) -> void: p.visible = true; p.process_mode = Node.PROCESS_MODE_INHERIT
func _rise(p: Player) -> void:
	if is_instance_valid(p): p.st = Player.S.SCRIPT; p.rig.play(&"rise_grave", 0.0, 1.0, 0.0)
## Complete end state, from any moment.
func _end(_skipped: bool) -> void:
	free_sets(); var p := Game.player; _wake(p); CineSets.eyes(1.0)
	_climb = -1.0; p.rig.loco_vel = Vector2.ZERO; p.global_transform = out().orthonormalized(); p.st = Player.S.FREE; p.velocity = Vector3.ZERO; p.rig.stop(0.5)
	if _skipped: p.revive(out()); p.rig.reset_blend(); Vfx.ash_fall(0.7, 0.06); Sfx.music("explore", 2.5); Sfx.ambience({"wind_night": 0.0}, 1.5); if Game.world.has_method("set_mood"): Game.world.set_mood("hill", 0.0)
	Game.cam.snap(); Game.progress.started = true; Game.save()
func free_sets() -> void:
	for n: Variant in [S, N, F, C]: if is_instance_valid(n): (n as Node).queue_free()
	if is_instance_valid(ember_l): ember_l.queue_free()
	built = false; CineSets.forget()
