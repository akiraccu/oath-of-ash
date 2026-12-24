extends Node3D
## Shared ground for every boss test: floor, night light, real player, real boss, real camera.
var p: Player; var b: Boss; var c: SoulsCamera; var args := {}
func parse(def: Dictionary) -> void:
	args = def
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--"): var kv := a.substr(2).split("="); args[kv[0]] = kv[1] if kv.size() > 1 else "1"
func headless() -> bool: return DisplayServer.get_name() == "headless"
func ground() -> void:
	var fl := StaticBody3D.new(); fl.set_meta("surface", "water"); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl)
	if headless(): return
	var mi := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(90, 90); mi.mesh = pm; var m := StandardMaterial3D.new(); m.albedo_color = Color(0.09, 0.095, 0.11); m.roughness = 0.32; m.metallic = 0.1; mi.material_override = m; add_child(mi)
	for i in 40: # a sparse grid of tiles gives the eye something to judge sliding and distance with
		for ax in 2: var l := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = Vector3(0.03, 0.004, 44) if ax == 0 else Vector3(44, 0.004, 0.03); l.mesh = bm; var lm := StandardMaterial3D.new(); lm.albedo_color = Color(0.03, 0.03, 0.035); l.material_override = lm; l.position = Vector3((i - 20) * 1.1, 0.002, 0) if ax == 0 else Vector3(0, 0.002, (i - 20) * 1.1); add_child(l)
	var we := WorldEnvironment.new(); var e := Environment.new(); var sky := Sky.new(); var sm := ProceduralSkyMaterial.new(); sm.sky_top_color = Color(0.05, 0.07, 0.12); sm.sky_horizon_color = Color(0.2, 0.25, 0.36); sm.ground_horizon_color = Color(0.12, 0.14, 0.2); sm.ground_bottom_color = Color(0.03, 0.03, 0.05); sky.sky_material = sm
	e.background_mode = Environment.BG_SKY; e.sky = sky; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy = 0.9; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 1.35; e.ssao_enabled = true; e.glow_enabled = true; e.glow_intensity = 0.7; e.glow_bloom = 0.04; we.environment = e; add_child(we)
	var s := DirectionalLight3D.new(); s.rotation_degrees = Vector3(-34, 150, 0); s.light_color = Color(0.7, 0.8, 1.0); s.light_energy = 2.0; s.shadow_enabled = true; add_child(s); var f := DirectionalLight3D.new(); f.rotation_degrees = Vector3(-30, -25, 0); f.light_color = Color(1.0, 0.84, 0.68); f.light_energy = 0.8; add_child(f)
func cast(dist := 5.0, phase := 1) -> void:
	b = Boss.new(); add_child(b); b.arena_center = Vector3.ZERO; b.arena_radius = 21.0
	p = Player.new(); add_child(p); p.global_transform = Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.02, dist)); p.auto = {"move": Vector2.ZERO}; Game.player = p
	c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING
	b.dormant(Transform3D(Basis(), Vector3(0, 0.02, 0)))
	await get_tree().process_frame
	if phase == 2: b.ignite(); b.begin_phase2()
	b.start_fight(); c.snap(); c.set_lock(b); await get_tree().process_frame
func shot(name_: String, im: Image) -> void:
	DirAccess.make_dir_recursive_absolute("user://shots"); im.save_jpg("user://shots/%s.jpg" % name_, 0.88); print("saved ", name_)
