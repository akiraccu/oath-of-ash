extends Node3D
## Stage preview film. --part=hero|boss|play ; record with X="--write-movie <file>.avi" gd.sh run ...
var part := "hero"; var ui: Label; var sub: Label; var cam: Camera3D; var key: SpotLight3D; var fade: ColorRect
const FOE := {"bones": ["bones", ["ls", "bones"]], "vigil": ["vigil", ["vigil"]], "cantor": ["cantor", ["cantor"]]}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--part="): part = a.substr(7)
		elif a.begins_with("--seed="): seed(int(a.substr(7)))
	_stage(); _overlay()
	if part == "play": await _play()
	elif part == "boss": await _boss()
	else: await _hero()
	get_tree().quit()
func _stage() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://tests/stage_nave.json"))
	for p: Array in d.place:
		var path := "res://env/%s.glb" % p[0]
		if not ResourceLoader.exists(path): continue
		var n: Node3D = (load(path) as PackedScene).instantiate(); add_child(n); n.position = Vector3(p[1], p[2], p[3]); n.rotation_degrees = Vector3(p[6], p[4], p[7]); n.scale = Vector3.ONE * float(p[5])
	for l: Array in d.lights:
		var o := OmniLight3D.new(); o.position = Vector3(l[0], l[1], l[2]); o.light_energy = float(l[3]) * 0.55; o.light_color = Color(l[4][0], l[4][1], l[4][2]); o.omni_range = l[5]; o.light_volumetric_fog_energy = 1.2; add_child(o); var f: Node3D = Vfx.fire(0.8, false, false); add_child(f); f.position = o.position - Vector3(0, 0.6, 0)
	var s := DirectionalLight3D.new(); s.rotation_degrees = Vector3(-30, 152, 0); s.light_color = Color(0.62, 0.74, 1.0); s.light_energy = 1.7; s.shadow_enabled = true; s.directional_shadow_max_distance = 70; s.directional_shadow_pancake_size = 150; s.directional_shadow_blend_splits = true; s.light_volumetric_fog_energy = 1.6; add_child(s)
	var we := WorldEnvironment.new(); var e := Environment.new(); var sky := Sky.new(); var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color(0.05, 0.07, 0.12); sm.sky_horizon_color = Color(0.2, 0.25, 0.36); sm.ground_horizon_color = Color(0.12, 0.14, 0.2); sm.ground_bottom_color = Color(0.03, 0.03, 0.05); sm.sun_angle_max = 6.0; sky.sky_material = sm
	e.background_mode = Environment.BG_SKY; e.sky = sky; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy = 0.8; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 1.25; e.ssao_enabled = true; e.ssil_enabled = true; e.glow_enabled = true; e.glow_intensity = 0.7; e.glow_bloom = 0.04
	e.volumetric_fog_enabled = true; e.volumetric_fog_density = 0.012; e.volumetric_fog_albedo = Color(0.72, 0.8, 1.0); e.volumetric_fog_length = 70; e.volumetric_fog_ambient_inject = 0.25; we.environment = e; add_child(we)
	Vfx.ash_fall(0.55, 0.08); get_viewport().use_taa = true; get_viewport().msaa_3d = Viewport.MSAA_2X
	cam = Camera3D.new(); add_child(cam); cam.current = true; key = SpotLight3D.new(); key.light_color = Color(1.0, 0.72, 0.46); key.light_energy = 9.0; key.spot_range = 18; key.spot_angle = 38; key.shadow_enabled = true; key.light_volumetric_fog_energy = 0.0; add_child(key)
func _overlay() -> void:
	var cl := CanvasLayer.new(); cl.layer = 90; add_child(cl); var f: Font = null
	if ResourceLoader.exists("res://ui/fonts/cz.ttf"): f = load("res://ui/fonts/cz.ttf")
	ui = Label.new(); sub = Label.new()
	for q: Array in [[ui, 50, -150, Color(0.93, 0.88, 0.78)], [sub, 28, -84, Color(0.78, 0.74, 0.66)]]:
		var l: Label = q[0]; cl.add_child(l); l.add_theme_font_size_override("font_size", q[1]); if f: l.add_theme_font_override("font", f)
		l.add_theme_color_override("font_color", q[3]); l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.8)); l.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT); l.position = Vector2(76, get_viewport().get_visible_rect().size.y + q[2])
	fade = ColorRect.new(); fade.color = Color.BLACK; fade.set_anchors_preset(Control.PRESET_FULL_RECT); cl.add_child(fade)
func _cap(a: String, b: String) -> void: ui.text = a; sub.text = b
func _prop(rig: ActorRig, w: String, style: StringName, off := false, two := "") -> Array:
	var n := Arsenal.make(w); rig.attach(n, &"weapon_r"); var j := Arsenal.json(w); var tj: Dictionary = j.get("trail", {"base_y": 0.3, "tip_y": 1.0}); var tr: Node = Vfx.trail(n, Vector3(0, tj.base_y, 0), Vector3(0, tj.tip_y, 0), style)
	if off: rig.mods.offhand = true; rig.mods.offhand_y = float(j.get("offhand_y", -0.2))
	if two != "":
		var sh := Arsenal.make(two); rig.attach(sh, &"shield_l"); var sa: Dictionary = rig.info.get("shield_arm", {})
		if sa.has("p"): sh.position = Vector3(sa.p[0], sa.p[1], sa.p[2]); sh.quaternion = Quaternion(sa.q[0], sa.q[1], sa.q[2], sa.q[3]).normalized()
	return [n, tr, Vector3(0, tj.tip_y, 0)]
func _actor(ch: String, libs: Array) -> ActorRig: var r := ActorRig.new(); add_child(r); r.setup(ch, libs); return r
## seq: [clip, blend, from, until(0 = combo/cancel point, -1 = end)]   shot: yaw0, yaw1, dist0, dist1, height, look height, fov
func _film(rig: ActorRig, seq: Array, sh: Array, w: Array = [], fxmap := Callable()) -> void:
	var cb := func(k: StringName, data: Variant) -> void:
		if k == &"swoosh" and not w.is_empty(): w[1].call("start")
		elif k == &"hit_off" and not w.is_empty(): w[1].call("stop")
		elif k == &"fx" and fxmap.is_valid(): fxmap.call(String(data.id), w)
	rig.event.connect(cb); var tot := 0.0; var T := 0.0; var h := rig.body_scale; var i := 0
	for s: Array in seq:
		rig.play(StringName(s[0]), 0.0); var mm := rig.m; var en: float = s[3]
		if en == 0.0: en = float(mm.combo[0]) if mm.get("combo") else float(mm.get("cancel", rig.length))
		elif en < 0.0: en = rig.length - 0.02
		tot += en - float(s[2])
	for q in 24: rig.play(StringName(seq[0][0]), 0.0, 1.0, float(seq[0][2])); rig.reset_blend(); rig.tick(1.0 / 60.0) # settle the cloth
	var foc := rig.global_position + Vector3.UP * float(sh[5]) * h
	for s: Array in seq:
		rig.play(StringName(s[0]), float(s[1]), 1.0, float(s[2])); var mm := rig.m; var en: float = s[3]
		if en == 0.0: en = float(mm.combo[0]) if mm.get("combo") else float(mm.get("cancel", rig.length))
		elif en < 0.0: en = rig.length - 0.02
		while rig.time < en - 0.001:
			var d := 1.0 / 60.0; rig.position += rig.global_basis.orthonormalized() * rig.tick(d); T += d; var k := smoothstep(0.0, 1.0, T / tot)
			foc = foc.lerp(rig.global_position + Vector3.UP * float(sh[5]) * h, 1.0 - exp(-4.0 * d)); var y := deg_to_rad(lerpf(sh[0], sh[1], k)); var D := lerpf(sh[2], sh[3], k) * h
			cam.fov = sh[6]; cam.position = foc + Vector3(sin(y) * D, float(sh[4]) * h, cos(y) * D); cam.position.y = maxf(cam.position.y, 0.25); cam.look_at(foc)
			key.position = foc + Vector3(sin(y + 0.9) * 6.0, 4.2, cos(y + 0.9) * 6.0) * maxf(1.0, h * 0.8); key.look_at(foc); fade.color.a = maxf(0.0, 1.0 - T * 5.0) if T < 0.3 else clampf((T - tot + 0.22) * 5.0, 0.0, 1.0)
			await get_tree().process_frame
		i += 1
	rig.event.disconnect(cb)
func _hero() -> void:
	var r := _actor("player", ["loco", "ls", "gskt"]); var w := _prop(r, "longsword", &"steel", false, "kshield"); _cap("The Oathbound", "Longsword and kite shield"); r.position = Vector3(0, 0, 6)
	await _film(r, [["ls_idle", 0.0, 0.0, 3.2]], [38, 8, 2.7, 2.1, 0.12, 1.08, 38], w)
	r.position = Vector3(0, 0, 4); await _film(r, [["ls_idle", 0.0, 0.0, 0.35], ["ls_l1", 0.12, 0.0, 0.0], ["ls_l2", 0.12, 0.0, 0.0], ["ls_l3", 0.12, 0.0, -1.0]], [-62, -28, 3.3, 3.0, 0.25, 0.95, 42], w); r.queue_free()
	r = _actor("player", ["loco", "ls", "gskt"]); w = _prop(r, "claymore", &"great", true); _cap("The Oathbound", "Claymore"); r.position = Vector3(0, 0, 4)
	await _film(r, [["gs_idle", 0.0, 0.0, 0.4], ["gs_l1", 0.16, 0.0, 0.0], ["gs_l2", 0.16, 0.0, -1.0]], [60, 24, 3.5, 3.2, 0.2, 0.95, 42], w); r.queue_free()
	r = _actor("player", ["loco", "ls", "gskt"]); w = _prop(r, "katana", &"steel", true); _cap("The Oathbound", "Katana"); r.position = Vector3(0, 0, 4)
	await _film(r, [["kt_idle", 0.0, 0.0, 0.4], ["kt_l1", 0.1, 0.0, 0.0], ["kt_l2", 0.1, 0.0, 0.0], ["kt_l3", 0.1, 0.0, -1.0]], [-50, -20, 3.2, 3.0, 0.2, 0.95, 42], w); r.queue_free()
	r = _actor("bones", ["ls", "bones"]); w = _prop(r, "bonesword", &"steel"); _cap("Hollow Bones", ""); r.position = Vector3(0, 0, 5); await _film(r, [["idle", 0.0, 0.0, 0.8], ["a3", 0.15, 0.0, -1.0]], [30, 8, 2.9, 2.6, 0.05, 1.0, 42], w); r.queue_free()
	r = _actor("vigil", ["vigil"]); w = _prop(r, "halberd", &"great", true); _cap("Cursed Vigilant", ""); r.position = Vector3(0, 0, 3); await _film(r, [["idle", 0.0, 0.0, 0.7], ["a_combo", 0.18, 0.0, -1.0]], [-34, -10, 4.0, 3.6, 0.0, 1.0, 42], w); r.queue_free()
	r = _actor("cantor", ["cantor"]); w = _prop(r, "staff", &"ember"); _cap("Ash Cantor", ""); r.position = Vector3(0, 0, 4); await _film(r, [["idle", 0.0, 0.0, 1.0], ["cast", 0.2, 0.0, -1.0]], [26, 10, 3.2, 2.7, 0.0, 1.05, 40], w)
func _boss() -> void:
	key.light_energy = 26.0; key.spot_range = 30.0
	var r := _actor("boss", ["loco", "ls", "boss1", "boss2"]); var w := _prop(r, "requiem", &"boss"); _cap("Valzein, the Ashen Seraph", "Phase I"); r.position = Vector3(0, 0, 2); r.rotation.y = PI; var fl: Array = [null]
	Vfx.glow(r, "res://char/boss_glow.png", Color(1.0, 0.36, 0.08), 0.55, 0.0)
	var fx := func(id: String, ww: Array) -> void:
		var g: Vector3 = (ww[0] as Node3D).global_transform * (ww[2] as Vector3); g.y = 0.0
		match id:
			"slam", "ground", "impact": Vfx.crack(g, 2.2, 0.8, 5.0); Vfx.shockwave(g, 4.5, 0.4, Color(1.0, 0.6, 0.3)); Vfx.dust(g, 2.0, Vector3.ZERO)
			"wings_open": Vfx.dust(r.global_position, 1.6, Vector3.ZERO); Vfx.embers(r.global_position + Vector3.UP * 2.5, 60, 2.0, Color(1.0, 0.5, 0.2))
			"scrape": Vfx.embers(g, 14, 0.4, Color(1.0, 0.6, 0.2))
	await _film(r, [["cin_rise", 0.0, 3.6, -1.0]], [12, 0, 3.3, 3.9, -0.28, 1.0, 42], w, fx)
	r.rotation.y = 0.0; r.position = Vector3(0, 0, -3); await _film(r, [["idle", 0.0, 0.0, 0.5], ["a_sweep_r", 0.2, 0.0, 0.0], ["a_sweep_l", 0.2, 0.0, 0.0], ["a_slam", 0.2, 0.0, -1.0]], [-44, -16, 4.0, 3.9, -0.1, 0.95, 46], w, fx)
	_cap("Valzein, the Ashen Seraph", "Phase II"); r.position = Vector3(0, 0, 1); var fx2 := func(id: String, ww: Array) -> void:
		fx.call(id, ww)
		if id == "wings_open" and fl[0] == null: Vfx.glow(r, "res://char/boss_glow.png", Color(1.0, 0.33, 0.06), 3.2, 0.5); fl[0] = Vfx.ignite(ww[0], Vector3(0, 0.6, 0), ww[2], &"boss"); Vfx.nova(r.global_position + Vector3.UP * 2.0, 5.0)
	await _film(r, [["cin_ignite", 0.0, 3.0, -1.0]], [-14, 4, 3.6, 4.1, -0.25, 1.0, 44], w, fx2)
	var w2 := [w[0], Vfx.trail(w[0], Vector3(0, 0.8, 0), w[2], &"boss2"), w[2]]; r.position = Vector3(0, 0, -5); await _film(r, [["b_idle", 0.0, 0.0, 0.4], ["b_flurry", 0.2, 0.0, -1.0]], [40, 12, 4.4, 4.2, -0.12, 0.95, 46], w2, fx)
## Real controls, real camera, real enemies: a scripted pad plays.
func _play() -> void:
	key.queue_free(); var fi := DirectionalLight3D.new(); fi.rotation_degrees = Vector3(-35, -20, 0); fi.light_color = Color(0.85, 0.86, 1.0); fi.light_energy = 0.55; fi.light_volumetric_fog_energy = 0.0; add_child(fi)
	var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl); fl.position.y = -0.02
	var p := Player.new(); add_child(p); p.global_transform = Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.05, 17)); Game.player = p; var c := SoulsCamera.new(); add_child(c); c.target = p; c.yaw = PI if part == "x" else 0.0; p.auto = {}; Game.state = Game.State.PLAYING; _cap("Live controls", "Scripted input on the real player, camera and enemy AI")
	for n: Node in c.find_children("*", "Camera3D", true, false): (n as Camera3D).current = true
	var foes: Array = [Enemy.spawn("bones", Transform3D(Basis(), Vector3(0.6, 0.05, 6.0)), self, {}), Enemy.spawn("bones", Transform3D(Basis(), Vector3(-3.4, 0.05, -5.0)), self, {})]; await get_tree().process_frame; if c.has_method("snap"): c.snap()
	var f := 0; var locked := false; var cd := 0; var steps := 0; var last := 0
	while f < 1320 and f - last < 130:
		f += 1; var a := {"move": Vector2.ZERO, "press": {}, "hold": {}}; var foe: Enemy = null; cd -= 1
		for e: Variant in foes: if is_instance_valid(e) and not (e as Enemy).dead: foe = e; break
		var danger := false; var busy := false
		for e: Variant in foes:
			if not is_instance_valid(e) or (e as Enemy).dead or (e as Enemy).ai != Enemy.A.ATTACK or p.global_position.distance_to((e as Enemy).global_position) > 3.6: continue
			for w: Array in (e as Enemy).rig.m.get("hit", []):
				var lead: float = float(w[0]) - (e as Enemy).rig.time
				if lead > 0.0 and lead < 0.17: danger = true
				if lead > 0.0 and lead < 0.6 or (e as Enemy).rig.time > float(w[0]) and (e as Enemy).rig.time < float(w[1]): busy = true
		if foe:
			var L := p.global_position.distance_to(foe.global_position); last = f
			if L < 9.0 and not locked: c.toggle_lock(); locked = true
			elif danger and p.st in [Player.S.FREE, Player.S.ATTACK] and cd < 30: a.press = {"dodge": true}; a.move = Vector2([-1, 1][steps % 2], -0.5); steps += 1; cd = 40
			elif L > 2.0 and p.st == Player.S.FREE: a.move = Vector2(0, -1); a.hold = {"dodge": true} if L > 10.0 else {}
			elif not busy and cd < 0 and p.sp > 25.0 and p.st in [Player.S.FREE, Player.S.ATTACK]:
				if foe.guarding and foe.ai == Enemy.A.CIRCLE: a.press = {"heavy": true}; cd = 60
				else: a.press = {"attack": true}; cd = 24
		else: a.move = Vector2(0, -1); locked = false
		p.auto = a; fade.color.a = maxf(0.0, 1.0 - f / 20.0)
		if f % 60 == 0: print("f", f, " st=", p.st, " hp=", int(p.hp), " pos=", p.global_position.snapped(Vector3.ONE * 0.1), " foes=", foes.map(func(e: Variant) -> String: return "gone" if not is_instance_valid(e) else "%d/%d" % [(e as Enemy).ai, int((e as Enemy).hp)]))
		await get_tree().process_frame
