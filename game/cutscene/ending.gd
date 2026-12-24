class_name CineEnding extends RefCounted
## The knight gives the light back (76 s, ending.ogg): the flame climbs, the black sun opens, morning walks over the grave land, Oldren sees it, and in the king's crown a flower opens.
var D: Director; var F: Node3D; var kF: CineSets.Sky2; var flower: MeshInstance3D; var flame: MeshInstance3D; var glow_l: OmniLight3D; var fm: ShaderMaterial; var kD: CineSets.Sky2 ## the dawn over the real world: its own sky, everything else follows the mood of the level
func _init(d: Director) -> void: D = d
func build() -> void:
	F = CineSets.field(D.sets); kF = CineSets.sky(F, {"fog": 0.010, "fog_len": 90.0, "shaft": 1.6, "exposure": 1.2, "ambient": 1.0, "shadow": 90.0, "sat": 0.90}); kF.warm = Color(1.0, 0.86, 0.70); kF.sun_e = 2.6; kF.aim(11.0, 12.0); kF.eclipse(Vector2(9, 3))
	kF.p("zenith", Color(0.22, 0.34, 0.55)); kF.p("horizon", Color(1.0, 0.72, 0.50)); kF.p("cloud_lit", Color(1.0, 0.80, 0.62)); kF.p("cloud_dark", Color(0.28, 0.29, 0.36)); kF.p("cover", 0.42)
	var hid := Node3D.new(); hid.name = "Dawn"; hid.visible = false; D.sets.add_child(hid); kD = CineSets.sky(hid); var we: WorldEnvironment = null
	for q: Node in Game.world.find_children("*", "WorldEnvironment", true, false): we = q
	if we: var sk := kD.env.sky; _wenv = we.environment; kD.env = _wenv.duplicate(); kD.env.background_mode = Environment.BG_SKY; kD.env.sky = sk
	var sd: Variant = (_wenv.sky.sky_material as ShaderMaterial).get_shader_parameter("sun_dir") if _wenv and _wenv.sky and _wenv.sky.sky_material is ShaderMaterial else null
	sun_d = (sd as Vector3).normalized() if sd is Vector3 else CineSets.Sky2.dir(20.0, 0.0); face_l = CineSets.spot(D.sets, Vector3.ZERO, Vector3.FORWARD, Color(1.0, 0.80, 0.56), 0.0, 16.0, 20.0, true); face_l.top_level = true; kD.p("sun_dir", sun_d); kD.p("sun_r", 0.050); kD.warm = Color(1.0, 0.86, 0.66); kD.p("horizon", Color(0.95, 0.66, 0.46)); kD.p("zenith", Color(0.20, 0.31, 0.50)); kD.p("cloud_lit", Color(1.0, 0.80, 0.60)); kD.p("cloud_dark", Color(0.24, 0.26, 0.33)); kD.p("cover", 0.46)
	flower = CineSets.flower(); F.add_child(flower); flower.position = Vector3(0.012, 0.035, 0.008); fm = flower.material_override; fm.set_shader_parameter("grow", 0.0); fm.set_shader_parameter("bloom", 0.0); fm.set_shader_parameter("petal_a", Color(0.66, 0.62, 0.58)); fm.set_shader_parameter("petal_b", Color(0.72, 0.36, 0.17))
## The light gathers over the water one step in front of the mark "altar" (feet of the knight, +Z towards the altar).
static func light_pos() -> Vector3: var al := CineBoss.mark("altar", Transform3D()); return al.origin + al.basis.z * 1.25 + Vector3.UP * 1.12
func _mk(n: String) -> Transform3D: return CineBoss.mark(n, Transform3D())
func cine() -> Cine:
	var p := Game.player; var al := _mk("altar"); var toward := CineBoss.flat(al.basis.z); al.origin += toward * 1.05; var A := CineBoss.facing(al.origin, -toward)
	var w := func(v: Vector3) -> Vector3: return A * v
	var c := Cine.new("ending", 76.0); c.music = "ending"; c.state_after = Game.State.VICTORY; c.fade_in_after_skip = 0.05
	var stand := CineBoss.facing(CineBoss._floor(A * Vector3(0.0, 0.3, 1.05)), toward)
	var top := func() -> Vector3: return flame.global_position if is_instance_valid(flame) else al.origin + Vector3.UP * 1.3
	c.done = func(_sk: bool) -> void: _clean()
	c.at(0.0, func() -> void:
		p.auto = {"world": true}; p.global_transform = stand; p.velocity = Vector3.ZERO; p.rig.stop(0.0); p.rig.reset_blend(); _lay_down(p, A)
		flame = CineSets.quad(Game.world, "light", Vector2(2.2, 2.2), {"power": 0.7}); flame.top_level = true; flame.global_position = light_pos(); glow_l = CineSets.omni(Game.world, Vector3.ZERO, Color(1.0, 0.72, 0.40), 1.2, 14.0, true, 1.6); glow_l.top_level = true; Sfx.ambience({"cathedral_hum": -6.0}, 2.0); Vfx.ash_fall(0.35, 0.05))
	c.shot(0.0, {"world": true, "hand": 0.12, "focus": func() -> Vector3: return p.rig.bone_pos(&"Head"), "blur": 0.06, "k": [[stand * Vector3(1.30, 1.52, 1.30), stand * Vector3(0.0, 1.36, 0.22), 36.0], [stand * Vector3(1.62, 1.28, 1.72), stand * Vector3(0.0, 1.62, 0.26), 42.0]]})
	c.at(12.5, func() -> void: if is_instance_valid(_pose): _pose.queue_free())
	c.shot(5.6, {"world": true, "env": kD.env, "hand": 0.14, "xfade": 0.8, "focus": 7.0, "blur": 0.03, "k": [[w.call(Vector3(-1.1, 0.8, 5.4)), w.call(Vector3(0.0, 1.9, 0.0)), 40.0], [w.call(Vector3(-0.7, 0.9, 6.6)), top, 44.0]]})
	c.shot(12.5, {"world": true, "env": kD.env, "hand": 0.10, "ease": 0.7, "k": [[w.call(Vector3(0.90, 0.42, 15.5)), w.call(Vector3(0.0, 5.7, 0.0)), 46.0], [w.call(Vector3(0.55, 0.60, 20.8)), w.call(Vector3(0.0, 6.6, 0.0)), 40.0]]})
	c.shot(19.0, {"world": true, "env": kD.env, "hand": 0.12, "focus": func() -> Vector3: return p.rig.bone_pos(&"Head"), "blur": 0.07, "k": [[func() -> Vector3: return p.rig.bone_pos(&"Head") + A.basis * Vector3(0.9, -0.30, -1.5), func() -> Vector3: return p.rig.bone_pos(&"Head") + A.basis * Vector3(0.0, -0.05, 0.0), 30.0], [func() -> Vector3: return p.rig.bone_pos(&"Head") + A.basis * Vector3(0.6, -0.35, -1.7), func() -> Vector3: return p.rig.bone_pos(&"Head") + A.basis * Vector3(0.0, 0.0, 0.0), 30.0]], "begin": func() -> void: p.rig.speed = 1.0; p.script_clip(&"awe", 0.4, true); D.keep_visible = [face_l]; var at_ := stand.origin + Vector3.UP * 1.6; face_l.global_transform = Transform3D(Basis.looking_at(-sun_d), at_ + sun_d * 7.0)})
	# 27: strings, morning
	var v := _mk("vista"); var vz := v.basis.z
	c.shot(26.0, {"world": true, "env": kD.env, "xfade": 1.6, "hand": 0.10, "k": [[v * Vector3(1.8, 1.7, -2.5), v.origin + vz * 40.0 + Vector3.UP * 4.0, 40.0], [v * Vector3(-0.6, 2.4, -0.5), v.origin + vz * 40.0 + Vector3.UP * 7.0, 40.0]], "begin": func() -> void: Vfx.ash_fall(0.12, 0.0); Sfx.ambience({"wind_night": -10.0}, 2.0)})
	var o := _mk("oldren"); var oz := o.basis
	c.shot(31.0, {"world": true, "env": kD.env, "xfade": 0.8, "hand": 0.10, "focus": func() -> Vector3: return _old_head(), "blur": 0.08, "k": [[o * Vector3(-1.75, 1.22, 2.55), func() -> Vector3: return _old_head() + oz * Vector3(0.34, 0.06, 0), 33.0], [o * Vector3(-1.45, 1.30, 2.30), func() -> Vector3: return _old_head() + oz * Vector3(0.30, 0.10, 0), 32.0]],
		"begin": func() -> void: _oldren_in(o)})
	c.shot(40.0, {"world": true, "env": kD.env, "xfade": 1.0, "hand": 0.12, "k": [[w.call(Vector3(2.45, 0.34, 4.45)), w.call(Vector3(0.0, 2.75, -1.0)), 62.0], [w.call(Vector3(3.5, 0.85, 7.4)), w.call(Vector3(0.0, 3.0, -1.0)), 55.0]], "begin": func() -> void: p.global_transform = stand; p.script_clip(&"rest_sit", 0.0, true); p.rig.reset_blend()})
	c.at(42.0, func() -> void: if p.rig.has(&"rest_idle"): p.rig.play(&"rest_idle", 0.5))
	# the field: from the horizon of swords down to the crown
	c.shot(50.5, {"sets": [F], "env": kF.env, "xfade": 1.6, "hand": 0.12, "k": [[D.sets.position + CineSets.HIGH + Vector3(300.2, 1.5, 12.5), CineSets.HIGH + Vector3(300.6, 1.2, -14.0), 40.0], [CineSets.HIGH + Vector3(300.1, 0.75, 8.2), CineSets.HIGH + Vector3(300.2, 0.7, -10.0), 38.0]], "begin": func() -> void: Vfx.ash_fall(0.06, 0.0)})
	c.shot(57.0, {"sets": [F], "env": kF.env, "xfade": 1.2, "hand": 0.08, "near": 0.02, "ease": 0.8, "focus": func() -> Vector3: return F.global_position + Vector3(0.02, 0.12, 0.02), "blur": 0.12, "k": [[F.position + Vector3(0.42, 0.16, 0.92), F.position + Vector3(0.0, 0.10, 0.0), 25.0], [F.position + Vector3(0.20, 0.17, 0.66), F.position + Vector3(0.015, 0.155, 0.01), 25.0], [F.position + Vector3(0.225, 0.20, 0.56), F.position + Vector3(0.02, 0.175, 0.01), 25.0]]})
	for q: Array in [[6.0, "e01"], [31.4, "s06"], [44.0, "e02"], [56.5, "e03"]]: c.say(q[0], q[1])
	c.at(17.6, func() -> void: _mood(9.0)); c.at(17.7, func() -> void: _touch_sky()); c.sfx(2.0, "oath_ignite", func() -> Vector3: return al.origin, 0.0, 0.8); c.sfx(29.0, "bell_far", null, -4.0); c.sfx(52.0, "wind_gust", null, -10.0)
	c.fade(72.5, 1.0, 3.2); c.tick = func(T: float, _d: float) -> void: _tick(T, al.origin)
	return c
var _wenv: Environment; var face_l: SpotLight3D; var sun_d := Vector3(0, 0.34, -0.94)
func _touch_sky() -> void: ## the light is home: ring of fire, and the dark lets go
	Sfx.play("boss_burst", -12.0, 0.62); D.bump(0.22); Vfx.screen(&"radial", 0.25, 1.2)
const SYNC := ["fog_light_color", "fog_light_energy", "fog_density", "fog_height", "fog_height_density", "fog_sun_scatter", "volumetric_fog_density", "volumetric_fog_albedo", "volumetric_fog_emission", "ambient_light_color", "ambient_light_energy", "adjustment_contrast", "adjustment_saturation", "glow_intensity", "tonemap_exposure"]
func _dawn(T: float) -> void: ## the disc slides off between the climbing of the flame and the strings: first the ring, then a sickle, at 27 s most of the sun
	var u := smoothstep(17.6, 34.0, T); kD.eclipse(Vector2(-0.006, 0.004).lerp(Vector2(-1.9, 0.55), pow(u, 1.3))); kD.p("sky_e", lerpf(0.42, 1.0, smoothstep(17.6, 27.0, T))); kD.p("corona", 1.0 + 1.6 * exp(-absf(T - 17.9) * 1.6)); face_l.light_energy = 5.5 * smoothstep(20.4, 24.4, T) if T < 27.8 else 3.2 * smoothstep(30.5, 35.0, T) * float(T < 41.0)
	if _wenv: for q: String in SYNC: kD.env.set(q, _wenv.get(q))
func _mood(t: float) -> void: if Game.world.has_method("set_mood"): Game.world.set_mood("ending", t)
## The watcher himself: the world owns him, the scene only borrows him
func _oldren_in(_x: Transform3D) -> void:
	var o: Node3D = Game.world.get("oldren") if Game.world.get("oldren") is Node3D else null
	if o == null: return
	var h := _old_head(); D.keep_visible = [face_l]; face_l.shadow_enabled = false; var from := h + _x.basis * Vector3(-3.4, 1.3, 2.6); face_l.global_transform = Transform3D(Basis.looking_at((h - Vector3.UP * 0.3 - from).normalized()), from) # the bright hillside throws the morning back on him
	var ap: AnimationPlayer = o.get("ap"); if ap: ap.play("look" if ap.has_animation("look") else "idle", 0.0); ap.speed_scale = 0.45
func _old_head() -> Vector3:
	var o: Node3D = Game.world.get("oldren") if Game.world.get("oldren") is Node3D else null
	if o == null: return _mk("oldren").origin + Vector3.UP * 1.62
	if _osk == null: _osk = o.find_children("*", "Skeleton3D", true, false)[0]
	return _osk.global_transform * _osk.get_bone_global_pose(maxi(0, _osk.find_bone("head"))).origin
var _osk: Skeleton3D
func _tick(T: float, o: Vector3) -> void:
	if T < 12.6: _hands(T)
	if T < 52.0: _dawn(T)
	CineSets.eyes(lerpf(1.0, 0.12, smoothstep(19.5, 25.0, T))) # the cold ember behind the slits needs no more watching when the sun is back
	if is_instance_valid(flame):
		var u := smoothstep(4.0, 19.0, T); var y := 1.12 + 0.55 * smoothstep(2.6, 5.4, T) + 0.9 * smoothstep(5.4, 9.5, T) + 8.6 * smoothstep(8.0, 15.6, T); var fly := smoothstep(14.0, 18.3, T); var far := 420.0 * fly * fly * fly; flame.global_position = o + sun_d.slide(Vector3.UP).normalized() * 0.2 + Vector3(sin(T * 0.7) * 0.18 * u * (1.0 - fly), y, 0.0) + sun_d * far; if T < 6.0 and is_instance_valid(Game.player): flame.global_position = _palms().lerp(flame.global_position, smoothstep(2.9, 6.0, T))
		var k := smoothstep(1.2, 5.6, T); (flame.material_override as ShaderMaterial).set_shader_parameter("power", (0.45 + 0.75 * k) * (1.0 - smoothstep(17.5, 17.95, T))); flame.scale = Vector3.ONE * (lerpf(0.15, 0.26, smoothstep(2.4, 4.6, T)) + 0.55 * k * smoothstep(1.8, 5.6, T) + 0.030 * far); glow_l.global_position = flame.global_position; glow_l.light_energy = lerpf(0.22, 1.0, smoothstep(2.4, 4.6, T)) * (1.0 + 4.0 * k) * (1.0 - smoothstep(20.0, 25.0, T)); glow_l.omni_range = 14.0 + 16.0 * u
		if T < 13.0 and randf() < 0.35 * k: Vfx.embers(flame.global_position, 1, 0.3, Color(1.0, 0.78, 0.45))
	if is_instance_valid(flower): fm.set_shader_parameter("grow", smoothstep(56.0, 64.0, T)); fm.set_shader_parameter("bloom", smoothstep(63.6, 68.5, T)); fm.set_shader_parameter("glow", 0.05 + 0.16 * exp(-pow((T - 65.6) / 1.4, 2.0)))
## He has put sword and shield away: the light lies in two open hands and leaves them by itself.
var _pose: CinePose; var _sword: Node3D
func _lay_down(p: Player, A: Transform3D) -> void:
	p._carry(false, true); p.wnode.visible = false; _sword = Arsenal.make(p.W.mesh); Game.world.add_child(_sword); var f := CineBoss._floor(A * Vector3(0.95, 0.4, 0.70)); _sword.global_transform = Transform3D(A.basis * Basis.from_euler(Vector3(PI + 0.10, 0.6, -0.07)), f + Vector3.UP * (0.80 if p.weapon == "ls" else 0.92))
	_pose = CinePose.on(p.rig, [[&"spine_03", Vector3.RIGHT, 8.0], [&"neck_01", Vector3.RIGHT, 12.0], [&"Head", Vector3.RIGHT, 12.0]]); _pose.kr = 1.0; _hands(0.0)
func _hands(T: float) -> void:
	if not is_instance_valid(_pose): return
	var u := smoothstep(1.4, 4.4, T); _pose.k = lerpf(1.0, -1.1, smoothstep(2.2, 5.2, T)); var y := lerpf(1.12, 1.27, u) + 0.008 * sin(T * 1.7); var z := lerpf(0.36, 0.45, u); var o := lerpf(0.085, 0.20, u); _palm = Vector3(0, y + lerpf(0.13, 0.20, u), z + 0.13); var n := Vector3(0, 1.0, -0.25 * u)
	for h: String in ["l", "r"]: var s := 1.0 if h == "l" else -1.0; _pose.reach[h] = [Vector3(s * (o + 0.03), y, z), Vector3(-s * lerpf(0.75, 0.10, u), lerpf(0.05, 0.45, u), 1.0), n + Vector3(-s * 0.30, 0, 0)]
var _palm := Vector3(0, 1.25, 0.49)
func _palms() -> Vector3: return Game.player.global_transform * _palm
func _clean() -> void:
	CineSets.eyes(1.0)
	if is_instance_valid(_pose): _pose.queue_free()
	if is_instance_valid(_sword): _sword.queue_free()
	if is_instance_valid(Game.player): Game.player.wnode.visible = true; Game.player._carry(Game.player.W.shield != "", true)
	Vfx.clear(); D.keep_visible = []
	for n: Variant in [F, flame, glow_l, face_l]: if is_instance_valid(n): (n as Node).queue_free()
	if is_instance_valid(Game.player): Game.player.auto = {}; Game.player.rig.speed = 1.0
