extends Node3D
## VFX gallery: plays effects in a dark foggy court and writes time-lapse contact sheets to user://shots/vfx_<name>.jpg
## gd.sh run 55 res://tests/vfx_gallery.tscn <proj> -- --fx=trail_steel,parry [--tm=agx]      list: every method below named fx_*      --fx=perf measures cost
var night := false; var env: Environment; var cam: Camera3D; var t := 0.0; var P := "user://shots/"; var stage: Node3D; var pillar: StaticBody3D
func _ready() -> void:
	var want: PackedStringArray = []; var tm := "agx"
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--fx="): want = a.substr(5).split(",")
		if a.begins_with("--tm="): tm = a.substr(5)
		if a == "--night": night = true
	DirAccess.make_dir_recursive_absolute(P); Vfx.auto_screen = false; _world(tm); cam = Camera3D.new(); cam.fov = 45; add_child(cam); view(Vector3(0, 1.6, 5), Vector3(0, 1.1, 0)); cam.make_current(); await wait(0.1)
	for f in want:
		if not has_method("fx_" + f): print("no fx ", f); continue
		stage = Node3D.new(); add_child(stage); var t0 := Time.get_ticks_msec(); await call("fx_" + f); print(f, " ", Time.get_ticks_msec() - t0, " ms"); stage.queue_free(); Vfx.clear(); await wait(0.05)
	get_tree().quit()
func _process(d: float) -> void: t += d
func _world(tm: String) -> void:
	env = Environment.new(); var we := WorldEnvironment.new(); we.environment = env; add_child(we); env.background_mode = Environment.BG_COLOR; env.background_color = Color(0.020, 0.023, 0.030); env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.56, 0.62, 0.74); env.ambient_light_energy = 0.42
	env.tonemap_mode = {"aces": Environment.TONE_MAPPER_ACES, "agx": Environment.TONE_MAPPER_AGX, "filmic": Environment.TONE_MAPPER_FILMIC}[tm]; env.tonemap_white = 6.0; env.glow_enabled = true; env.glow_hdr_threshold = 1.0; env.glow_intensity = 0.7; env.glow_bloom = 0.0; env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
	env.volumetric_fog_enabled = true; env.volumetric_fog_density = 0.014; env.volumetric_fog_albedo = Color(0.74, 0.78, 0.85); env.volumetric_fog_length = 60.0; env.fog_enabled = true; env.fog_light_color = Color(0.040, 0.046, 0.058); env.fog_density = 0.010; env.ssao_enabled = true
	var moon := DirectionalLight3D.new(); moon.rotation_degrees = Vector3(-38, 148, 0); moon.light_color = Color(0.74, 0.82, 1.0); moon.light_energy = 1.1; moon.light_volumetric_fog_energy = 0.35; moon.shadow_enabled = true; add_child(moon); var key := DirectionalLight3D.new(); key.rotation_degrees = Vector3(-30, -40, 0); key.light_color = Color(1.0, 0.86, 0.72); key.light_energy = 0.22; key.light_volumetric_fog_energy = 0.0; add_child(key); var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); var bs := BoxShape3D.new(); bs.size = Vector3(80, 1, 80); cs.shape = bs; cs.position.y = -0.5; fl.add_child(cs); fl.collision_layer = 1; add_child(fl)
	var pm := PlaneMesh.new(); pm.size = Vector2(80, 80); fl.add_child(_mesh(pm, _mat("slab", 0.30, 0.55), Vector3.ZERO))
	for i in 6: # colonnade in the back, one pillar at the side for clash tests
		var c := CylinderMesh.new(); c.top_radius = 0.55; c.bottom_radius = 0.62; c.height = 7.0; add_child(_mesh(c, _mat("wall", 0.4, 0.9), Vector3(-10.0 + i * 4.0, 3.5, -9.0)))
	pillar = StaticBody3D.new(); var b := BoxMesh.new(); b.size = Vector3(1.0, 5.0, 1.0); pillar.add_child(_mesh(b, _mat("wall", 0.5, 0.9), Vector3.ZERO)); var c2 := CollisionShape3D.new(); var b2 := BoxShape3D.new(); b2.size = b.size; c2.shape = b2; pillar.add_child(c2); pillar.position = Vector3(12, 2.5, 0); add_child(pillar)
	if night: env.ambient_light_energy = 0.16; env.background_color = Color(0.008, 0.010, 0.014); env.fog_light_color = Color(0.016, 0.019, 0.026); moon.light_energy = 0.85; key.light_energy = 0.08; env.volumetric_fog_density = 0.010
func _mat(n: String, uv: float, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.uv1_triplanar = true; m.uv1_world_triplanar = true; m.uv1_scale = Vector3.ONE * uv; m.roughness = rough; m.albedo_color = Color(0.5, 0.5, 0.52)
	if ResourceLoader.exists("res://tex/%s_d.jpg" % n): m.albedo_texture = load("res://tex/%s_d.jpg" % n); m.normal_enabled = true; m.normal_texture = load("res://tex/%s_n.jpg" % n)
	return m
func _mesh(m: Mesh, mt: Material, p: Vector3) -> MeshInstance3D: var q := MeshInstance3D.new(); q.mesh = m; q.material_override = mt; q.position = p; return q
func view(from: Vector3, at: Vector3, fov := 45.0) -> void: cam.global_position = from; cam.fov = fov; cam.look_at(at)
func wait(s: float) -> void: for i in maxi(1, int(s * 60)): await get_tree().process_frame
## Runs T seconds, keeps n frames, writes one sheet. crop = normalised part of the screen to keep.
func film(out: String, T: float, n: int, cols := 4, crop := Rect2(0, 0, 1, 1), step := Callable(), t0 := 0.0) -> void:
	var F := int(T * 60.0); var want := {}; var sheet: Image; var w := 0; var h := 0; var r: Rect2i
	for i in n: want[int(round(lerpf(t0 * 60.0, F - 1, float(i) / maxi(1, n - 1))))] = i
	for f in F:
		if step.is_valid(): step.call(f / 60.0)
		if want.has(f): await RenderingServer.frame_post_draw
		if want.has(f):
			var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8)
			if sheet == null: r = Rect2i(Vector2i(crop.position * Vector2(im.get_size())), Vector2i(crop.size * Vector2(im.get_size()))); w = r.size.x; h = r.size.y; sheet = Image.create(w * cols, h * int(ceil(float(n) / cols)), false, Image.FORMAT_RGB8)
			sheet.blit_rect(im, r, Vector2i((want[f] % cols) * w, (want[f] / cols) * h))
		await get_tree().process_frame
	sheet.save_jpg(P + "vfx_" + out + ".jpg", 0.90)
# ------------------------------------------------------------------ actors
var rig: ActorRig; var wpn: Node3D; var pos := Vector3.ZERO
func actor(ch: String, weapon: String, libs := ["loco", "ls", "gskt"], at := Vector3.ZERO, yaw := 0.0) -> ActorRig:
	var L: Array = []; for l: String in libs: if ResourceLoader.exists("res://anim/%s.glb" % l): L.append(l)
	var r := ActorRig.new(); stage.add_child(r); r.setup(ch, L); r.position = at; r.rotation.y = yaw; wpn = null
	if weapon != "": wpn = Arsenal.make(weapon); r.attach(wpn, &"weapon_r")
	rig = r; pos = at; return r
func ends(w: String) -> Array: var j := Arsenal.json(w); var q: Dictionary = j.get("trail", {"base_y": 0.2, "tip_y": 0.9}); return [Vector3(0, q.base_y, 0), Vector3(0, q.tip_y, 0)]
func swing(out: String, ch: String, weapon: String, clip: StringName, style: StringName, from: Vector3, at: Vector3, T := 1.1, n := 12, crop := Rect2(0.18, 0.0, 0.64, 1.0), t0 := 0.2, spd := 1.0) -> void:
	actor(ch, weapon); var e := ends(weapon); var tr := Vfx.trail(wpn, e[0], e[1], style); rig.play(clip, 0.0); rig.reset_blend(); view(from, at); var act := [false]
	rig.event.connect(func(k: StringName, _d: Variant) -> void: if k == &"swoosh": act[0] = true)
	await film(out, T, n, 4, crop, func(x: float) -> void: pos += rig.basis * rig.tick(spd / 60.0); rig.position = pos; tr.on = x > 0.08 and x < T - 0.35, t0)
	tr.queue_free()
func fx_trail_steel() -> void: await swing("trail_steel", "player", "longsword", &"ls_l1", &"steel", Vector3(-2.3, 1.9, 3.6), Vector3(0, 1.0, 0.8), 0.75, 12, Rect2(0.18, 0, 0.64, 1), 0.30)
func fx_trail_great() -> void: await swing("trail_great", "player", "claymore", &"gs_l1", &"great", Vector3(-2.8, 2.1, 4.4), Vector3(0, 1.0, 0.9), 1.6, 12, Rect2(0.1, 0, 0.8, 1), 0.5)
func fx_trail_katana() -> void: await swing("trail_katana", "player", "katana", &"kt_l1", &"katana", Vector3(-2.3, 1.9, 3.6), Vector3(0, 1.0, 0.8), 0.95, 12, Rect2(0.1, 0, 0.8, 1), 0.15)
func fx_trail_ember() -> void:
	actor("player", "longsword"); var e := ends("longsword"); var f := Vfx.ignite(wpn, e[0], e[1], &"oath"); rig.play(&"ls_l1", 0.0); rig.reset_blend(); view(Vector3(-2.3, 1.9, 3.6), Vector3(0, 1.0, 0.8)); await film("trail_ember", 1.1, 12, 4, Rect2(0.1, 0, 0.8, 1), func(_x: float) -> void: pos += rig.tick(1.0 / 60.0); rig.position = pos, 0.2); f.stop()
func fx_trail_boss() -> void: await swing("trail_boss", "boss", "requiem", &"gs_l1", &"boss", Vector3(-6.0, 3.4, 8.6), Vector3(0, 2.0, 1.5), 1.7, 12, Rect2(0.05, 0, 0.9, 1), 0.5)
func fx_trail_boss2() -> void: await swing("trail_boss2", "boss", "requiem", &"gs_l1", &"boss2", Vector3(-6.0, 3.4, 8.6), Vector3(0, 2.0, 1.5), 1.7, 12, Rect2(0.05, 0, 0.9, 1), 0.5)
func fx_trail_spectral() -> void: await swing("trail_spectral", "player", "staff", &"gs_l1", &"spectral", Vector3(-2.8, 2.1, 4.4), Vector3(0, 1.0, 0.9), 1.6, 12, Rect2(0.1, 0, 0.8, 1), 0.5)
# ------------------------------------------------------------------ as the player sees it: game camera behind the player, trails driven by the real clip events, every 2nd frame
func gview(out: String, clip: StringName, weapon: String, style: StringName, a: float, b: float, n := 12) -> void:
	actor("player", weapon); var e := ends(weapon); var tr := Vfx.trail(wpn, e[0], e[1], style); _wire(tr); rig.play(clip, 0.0); rig.reset_blend(); view(Vector3(0.0, 2.15, -3.7), Vector3(0, 1.35, 1.0), 58.0)
	await film(out, b, n, 4, Rect2(0.2, 0.05, 0.6, 0.9), func(_x: float) -> void: pos += rig.basis * rig.tick(1.0 / 60.0); rig.position = pos, a); tr.queue_free()
func _wire(tr: Node) -> void: rig.event.connect(_ev.bind(tr))
func _ev(k: StringName, _d: Variant, tr: Node) -> void:
	if k == &"swoosh" or k == &"hit_on": tr.start()
	elif k == &"hit_off": tr.stop()
func fx_g_ls() -> void: await gview("g_ls", &"ls_l1", "longsword", &"steel", 0.32, 0.72)
func fx_g_ls2() -> void: await gview("g_ls2", &"ls_l2", "longsword", &"steel", 0.28, 0.68)
func fx_g_gs() -> void: await gview("g_gs", &"gs_l1", "claymore", &"great", 0.74, 1.16)
func fx_g_kt() -> void: await gview("g_kt", &"kt_l1", "katana", &"katana", 0.29, 0.62)
func fx_g_art() -> void:
	actor("player", "longsword"); Vfx.ignite(wpn, Vector3(0, 0.12, 0), Vector3(0, 0.9, 0), &"oath"); rig.play(&"ls_art", 0.0); rig.reset_blend(); view(Vector3(0.0, 2.15, -3.7), Vector3(0, 1.35, 1.0), 58.0); await film("g_art", 1.36, 12, 4, Rect2(0.2, 0.05, 0.6, 0.9), func(_x: float) -> void: pos += rig.basis * rig.tick(1.0 / 60.0); rig.position = pos, 0.6)
## boss attack seen over the player's shoulder. two = phase 2 look (burning blade, open fissures)
func bossview(out: String, clip: StringName, a: float, b: float, two := false, n := 12, fx := Callable()) -> void:
	actor("boss", "requiem", ["ls", "gskt", "boss1", "boss2"], Vector3(0, 0, 4.4), PI); rig.mods.offhand = true; rig.mods.offhand_y = float(Arsenal.json("requiem").get("offhand_y", -0.27)); var e := ends("requiem"); var tr := Vfx.trail(wpn, e[0], e[1], &"boss2" if two else &"boss"); _wire(tr); Vfx.glow(rig, "res://char/boss_glow.png", Color(1.0, 0.33, 0.06), 3.2 if two else 0.55, 0.01)
	if two: Vfx.ignite(wpn, e[0], e[1], &"boss")
	var me := rig; var sw := wpn; rig.play(clip, 0.0); rig.reset_blend(); rig.root_scale = 0.3; me.event.connect(func(k: StringName, d: Variant) -> void: if k == &"fx" and fx.is_valid(): fx.call(String(d.id), sw.global_transform * (e[1] as Vector3))); var at := pos; var p2 := actor("player", "longsword"); p2.set_loco({"idle": "ls_idle"}); view(Vector3(0.0, 2.6, -5.3), Vector3(0, 1.9, 2.0), 61.0)
	await film(out, b, n, 4, Rect2(0.1, 0.0, 0.8, 1.0), func(_x: float) -> void: at += me.basis * me.tick(1.0 / 60.0); me.position = at; p2.tick(1.0 / 60.0), a); tr.queue_free()
func _slam(id: String, tip: Vector3) -> void: # what BossMagic.slam does
	if id in ["slam", "ground", "impact"]: tip.y = 0.0; Vfx.crack(tip, 2.9 * 0.75, 0.7, 7.0); Vfx.shockwave(tip, 2.9 * 1.5, 0.4, Color(1.0, 0.6, 0.3)); Vfx.dust(tip, 1.8, Vector3.ZERO)
func fx_b_sweep() -> void: await bossview("b_sweep", &"a_sweep_r", 1.05, 1.62)
func fx_b_slam() -> void: await bossview("b_slam", &"a_slam", 1.28, 2.20, false, 12, _slam)
func fx_b_flurry() -> void: await bossview("b_flurry", &"b_flurry", 0.76, 1.40, true)
func fx_b_fissure() -> void: ## the real load: five fissures and their eruptions at once
	view(Vector3(0.0, 3.0, 11.5), Vector3(0, 1.2, 0), 61.0); await film("b_fissure", 2.4, 12, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: if x == 0.0: for i in 5: Vfx.fissure(Vector3(0, 0, -7), Vector3(0, 0, 1).rotated(Vector3.UP, (i - 2) * 0.42), 15.0), 0.4)
func fx_b_wave() -> void: ## the nova pulse and its ring rolling towards the player
	actor("player", "longsword", ["loco"], Vector3(0, 0, 0), PI); rig.set_loco({"idle": "ls_idle"}); view(Vector3(0.0, 2.3, 3.9), Vector3(0, 1.5, -2.0), 61.0); await film("b_wave", 1.1, 12, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.shockwave(Vector3(0, 0, -6), 20.0, 20.0 / 13.5, Color(1.0, 0.5, 0.18)); Vfx.nova(Vector3(0, 2.0, -6), 5.0))
# ------------------------------------------------------------------ impacts
func info(p: Vector3, n: Vector3, d: Vector3) -> HitInfo: var h := HitInfo.new(); h.point = p; h.normal = n; h.dir = d; return h
func hit(out: String, surf: StringName, res: int, mod := Callable(), T := 0.7, dummy := "") -> void:
	view(Vector3(0.95, 1.4, 2.15), Vector3(0.18, 1.22, 0)); if dummy != "": actor(dummy, ""); rig.set_loco({"idle": "ls_idle"}); rig.tick(0.1)
	var h := info(Vector3(0.02, 1.25, 0.16), Vector3(-0.2, 0.1, 1).normalized(), Vector3(1, 0.05, -0.25).normalized()); if mod.is_valid(): mod.call(h)
	var step := func(x: float) -> void:
		if x == 0.0: Vfx.impact(h, res, surf)
		if x == 0.0 and res == 0 and dummy != "": Vfx.hit_flash(rig, Color(1, 0.5, 0.3), 0.08)
		if dummy != "": rig.tick(1.0 / 60.0)
	await wait(0.1); await film(out, T, 12, 4, Rect2(0.15, 0.0, 0.7, 1.0), step)
func ghit(out: String, surf: StringName, res: int, dummy: String, mod := Callable(), T := 0.9) -> void: ## the same hit from the game camera: 1.7 m in front of the player, floor in view
	actor(dummy, "", ["ls", "loco"], Vector3(0, 0, 1.7), PI); rig.set_loco({"idle": "ls_idle"}); view(Vector3(0.35, 2.15, -3.7), Vector3(0.1, 1.15, 1.0), 58.0); var h := info(Vector3(0.05, 1.25, 1.52), Vector3(0.2, 0.1, -1).normalized(), Vector3(-0.92, -0.1, 0.38).normalized()); if mod.is_valid(): mod.call(h)
	await wait(0.1); await film(out, T, 12, 4, Rect2(0.25, 0.15, 0.5, 0.7), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.impact(h, res, surf); if res == 0: Vfx.hit_flash(rig, Color(1, 0.5, 0.3), 0.08))
func fx_g_hit() -> void: await ghit("g_hit", &"flesh", HitInfo.Result.HIT, "player")
func fx_g_heavy() -> void: await ghit("g_heavy", &"armour", HitInfo.Result.HIT, "vigil", func(h: HitInfo) -> void: h.heavy = true)
func fx_g_bone() -> void: await ghit("g_bone", &"bone", HitInfo.Result.HIT, "bones")
func fx_g_crit() -> void: await ghit("g_crit", &"flesh", HitInfo.Result.HIT, "player", func(h: HitInfo) -> void: h.crit = true; h.heavy = true, 1.2)
func fx_g_parry() -> void: await ghit("g_parry", &"armour", HitInfo.Result.PARRIED, "vigil")
func fx_g_block() -> void: await ghit("g_block", &"armour", HitInfo.Result.BLOCKED, "vigil")
func fx_flesh() -> void: await hit("flesh", &"flesh", HitInfo.Result.HIT, Callable(), 0.6, "player")
func fx_heavy() -> void: await hit("heavy", &"flesh", HitInfo.Result.HIT, func(h: HitInfo) -> void: h.heavy = true, 0.7, "player")
func fx_bone() -> void: await hit("bone", &"bone", HitInfo.Result.HIT, Callable(), 0.7, "bones")
func fx_armour() -> void: await hit("armour", &"armour", HitInfo.Result.HIT, Callable(), 0.6, "vigil")
func fx_ghost() -> void: await hit("ghost", &"ghost", HitInfo.Result.HIT, Callable(), 0.7, "cantor")
func fx_blocked() -> void: await hit("blocked", &"armour", HitInfo.Result.BLOCKED, Callable(), 0.6, "player")
func fx_parry() -> void: await hit("parry", &"armour", HitInfo.Result.PARRIED, Callable(), 0.6, "player")
func fx_gbreak() -> void: await hit("gbreak", &"armour", HitInfo.Result.GUARD_BROKEN, Callable(), 0.6, "player")
func fx_crit() -> void: await hit("crit", &"flesh", HitInfo.Result.HIT, func(h: HitInfo) -> void: h.crit = true; h.heavy = true, 0.9, "player")
func fx_firehit() -> void: await hit("firehit", &"flesh", HitInfo.Result.HIT, func(h: HitInfo) -> void: h.kind = &"fire"; h.burn = 1.0, 0.7, "player")
func fx_clash() -> void:
	view(Vector3(10.6, 1.6, 2.2), Vector3(11.5, 1.3, 0.2)); await wait(0.1); await film("clash", 1.2, 12, 4, Rect2(0.1, 0, 0.8, 1), func(x: float) -> void: if x == 0.0: Vfx.world_clash(Vector3(11.7, 1.35, 0.5), Vector3(0, 0, 1), Vector3(0.8, -0.35, -0.4).normalized(), true))
# ------------------------------------------------------------------ ground
func fx_slam() -> void: view(Vector3(-3.4, 2.6, 5.6), Vector3(0, 0.5, 0)); await film("slam", 1.6, 12, 4, Rect2(0, 0.1, 1, 0.9), func(x: float) -> void: if x == 0.0: Vfx.shockwave(Vector3.ZERO, 3.2, 0.35, Color(1.0, 0.62, 0.30)); Vfx.dust(Vector3.ZERO, 1.6, Vector3.ZERO); Vfx.crack(Vector3.ZERO, 2.2, 0.9, 8.0))
func fx_ring() -> void: view(Vector3(-6.0, 4.2, 12.0), Vector3(0, 0.6, 1)); await film("ring", 1.1, 8, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: if x == 0.0: Vfx.shockwave(Vector3.ZERO, 12.0, 12.0 / 14.0, Color(1.0, 0.55, 0.22)))
func fx_crack() -> void: view(Vector3(-1.6, 2.4, 3.0), Vector3(0, 0, 0)); await film("crack", 4.0, 8, 4, Rect2(0.05, 0, 0.9, 1), func(x: float) -> void: if x == 0.0: Vfx.crack(Vector3.ZERO, 1.6, 1.0, 4.0))
func fx_dust() -> void: view(Vector3(-1.6, 1.3, 3.6), Vector3(0, 0.5, 0)); await film("dust", 1.5, 8, 4, Rect2(0.05, 0, 0.9, 1), func(x: float) -> void: if x == 0.0: Vfx.dust(Vector3.ZERO, 1.0, Vector3(1, 0, 0)))
func fx_steps() -> void: view(Vector3(-0.9, 0.9, 2.0), Vector3(0.2, 0.15, 0)); await film("steps", 0.9, 12, 4, Rect2(0.05, 0.1, 0.9, 0.9), func(x: float) -> void: if x == 0.0: Vfx.footstep(Vector3(-0.5, 0, 0), &"stone", 1.0); Vfx.footstep(Vector3(0.1, 0, 0), &"dirt", 1.0); Vfx.footstep(Vector3(0.8, 0, 0), &"water", 1.0))
func fx_telegraph() -> void: view(Vector3(-3.0, 3.0, 4.6), Vector3(0, 0, 0)); await film("telegraph", 1.7, 12, 4, Rect2(0.05, 0, 0.9, 1), func(x: float) -> void: if x == 0.0: Vfx.telegraph(Vector3.ZERO, 1.8, 0.9); Vfx.after(0.9, Vfx.eruption.bind(Vector3.ZERO, 1.2)))
func fx_fissure() -> void: view(Vector3(-5.2, 3.6, 7.6), Vector3(0, 0.8, 2.0)); await film("fissure", 2.4, 16, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: if x == 0.0: Vfx.fissure(Vector3(0, 0, -5), Vector3(0, 0, 1), 11.0))
# ------------------------------------------------------------------ fire
func fx_fire() -> void:
	var f := Vfx.fire(1.0); stage.add_child(f); f.position = Vector3(-0.9, 0.5, 0); var g := Vfx.fire(2.0); stage.add_child(g); g.position = Vector3(1.5, 0.0, -1.5); view(Vector3(0, 1.5, 4.4), Vector3(0.2, 1.35, 0)); await wait(3.0); await film("fire", 0.8, 8, 4)
func fx_blade() -> void: actor("player", "longsword"); rig.set_loco({"idle": "ls_idle"}); var e := ends("longsword"); Vfx.ignite(wpn, e[0], e[1], &"oath"); view(Vector3(-0.9, 1.4, 2.2), Vector3(-0.1, 1.05, 0.2)); await film("blade", 1.2, 8, 4, Rect2(0.15, 0, 0.7, 1), func(_x: float) -> void: rig.tick(1.0 / 60.0), 0.5)
func fx_bossblade() -> void: actor("boss", "requiem"); rig.set_loco({"idle": "gs_idle"}); var e := ends("requiem"); Vfx.ignite(wpn, e[0], e[1], &"boss"); Vfx.glow(rig, "res://char/boss_glow.png", Color(1.0, 0.35, 0.08), 3.2, 0.5); view(Vector3(-3.4, 2.3, 6.2), Vector3(0, 2.0, 0.4)); await film("bossblade", 1.6, 8, 4, Rect2(0.1, 0, 0.8, 1), func(_x: float) -> void: rig.tick(1.0 / 60.0), 0.8)
func fx_explosion() -> void: view(Vector3(-4.0, 2.4, 9.0), Vector3(0, 1.6, 0)); await film("explosion", 2.0, 16, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: if x == 0.0: Vfx.meteor(Vector3.ZERO))
func fx_firering() -> void: var f := Vfx.fire_ring(21.0); stage.add_child(f); view(Vector3(0, 2.2, 8), Vector3(0, 1.6, -4), 60.0); await film("firering", 2.4, 8, 4)
func fx_meteor() -> void: var n := Node3D.new(); stage.add_child(n); n.position = Vector3(-6, 13, -14); Vfx.meteor_trail(n); view(Vector3(3.0, 1.8, 10.5), Vector3(-1.0, 4.4, 0)); await film("meteor", 1.6, 12, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: n.position = Vector3(-6, 13, -14).lerp(Vector3(0, 0.6, 0), minf(1.0, x / 0.7)); if absf(x - 0.7) < 0.005: Vfx.meteor(Vector3.ZERO); n.get_child(0).stop())
func fx_ash() -> void: Vfx.ash_fall(1.0, 0.12); view(Vector3(0, 1.6, 5), Vector3(0, 1.6, 0)); await wait(3.5); await film("ash", 0.6, 4, 2); Vfx.ash_fall(0.0)
# ------------------------------------------------------------------ world & items
func fx_fogwall() -> void:
	for q: Array in [[Vector3(1.0, 6.0, 1.2), Vector3(-2.4, 3.0, 0)], [Vector3(1.0, 6.0, 1.2), Vector3(2.4, 3.0, 0)], [Vector3(5.8, 1.6, 1.2), Vector3(0, 5.2, 0)]]: var bm := BoxMesh.new(); bm.size = q[0]; stage.add_child(_mesh(bm, _mat("wall", 0.5, 0.9), q[1]))
	var f := Vfx.fog_wall(Vector2(4, 4.6)); stage.add_child(f); actor("player", "longsword", ["loco"], Vector3(-0.8, 0, 1.6), PI); rig.set_loco({"idle": "ls_idle"}); view(Vector3(1.0, 1.7, 7.0), Vector3(0, 1.9, 0)); await wait(0.6); await film("fogwall", 3.0, 8, 4, Rect2(0.1, 0, 0.8, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.after(0.7, f.touch.bind(Vector3(-0.6, 1.2, 0))); Vfx.after(1.7, f.open.bind(1.1)))
func fx_items() -> void:
	var a := Vfx.item_glow(); stage.add_child(a); a.position = Vector3(-0.9, 0, 0); var b := Vfx.ash_stain(); stage.add_child(b); b.position = Vector3(0.9, 0, 0); view(Vector3(0, 1.3, 3.2), Vector3(0, 0.45, 0)); await wait(1.5); await film("items", 1.8, 8, 4)
func fx_orbs() -> void: actor("player", "longsword"); rig.set_loco({"idle": "ls_idle"}); rig.position = Vector3(1.2, 0, 1.0); view(Vector3(-1.2, 1.7, 5.2), Vector3(0, 1.0, 0)); await film("orbs", 1.6, 12, 4, Rect2(0.05, 0, 0.9, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.ash_orbs(Vector3(-1.6, 0.8, -0.6), rig, 14))
func fx_heal() -> void: actor("player", "longsword"); rig.set_loco({"idle": "ls_idle"}); view(Vector3(-1.2, 1.5, 3.6), Vector3(0, 1.0, 0)); await film("heal", 1.7, 8, 4, Rect2(0.15, 0, 0.7, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.heal(rig))
func fx_levelup() -> void: actor("player", "longsword"); rig.set_loco({"idle": "ls_idle"}); view(Vector3(-1.6, 1.7, 5.2), Vector3(0, 1.4, 0)); await film("levelup", 2.8, 12, 4, Rect2(0.15, 0, 0.7, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.level_up(rig))
# ------------------------------------------------------------------ bodies
func fx_dissolve() -> void: actor("bones", "bonesword"); rig.set_loco({"idle": "ls_idle"}); view(Vector3(-1.2, 1.4, 3.6), Vector3(0, 1.0, 0)); await wait(0.1); await film("dissolve", 2.2, 12, 4, Rect2(0.2, 0, 0.6, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.dissolve(rig, 1.8, Color(1.0, 0.48, 0.16)))
func fx_dissolve_boss() -> void: actor("boss", "requiem"); rig.set_loco({"idle": "gs_idle"}); view(Vector3(-3.0, 2.4, 8.0), Vector3(0, 2.0, 0)); await wait(0.1); await film("dissolve_boss", 4.6, 12, 4, Rect2(0.15, 0, 0.7, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.dissolve(rig, 4.0, Color(1.0, 0.48, 0.16)))
func fx_assemble() -> void: actor("bones", "bonesword"); rig.set_loco({"idle": "ls_idle"}); rig.tick(0.1); view(Vector3(-1.2, 1.4, 3.6), Vector3(0, 1.0, 0)); await film("assemble", 1.8, 8, 4, Rect2(0.2, 0, 0.6, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.assemble(rig, 1.5))
func fx_glow() -> void: actor("boss", "requiem"); rig.set_loco({"idle": "gs_idle"}); view(Vector3(-2.2, 2.6, 6.4), Vector3(0, 2.1, 0)); await film("glow", 3.6, 8, 4, Rect2(0.15, 0, 0.7, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.glow(rig, "res://char/boss_glow.png", Color(1.0, 0.35, 0.08), 0.55, 0.01); Vfx.after(1.0, Vfx.glow.bind(rig, "res://char/boss_glow.png", Color(1.0, 0.35, 0.08), 3.2, 1.0)))
func fx_after() -> void: actor("boss", "requiem"); rig.set_loco({"idle": "gs_idle"}); view(Vector3(-5.0, 2.8, 9.5), Vector3(1.0, 2.0, 0)); await wait(0.1); await film("after", 1.1, 8, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: rig.position.x = -2.5 + minf(x, 0.4) * 14.0; rig.tick(1.0 / 60.0); for k in 3: if absf(x - 0.08 - k * 0.12) < 0.005: Vfx.afterimage(rig, Color(1.0, 0.35, 0.10), 0.7))
func fx_flash() -> void: actor("player", "longsword"); rig.set_loco({"idle": "ls_idle"}); view(Vector3(-1.2, 1.5, 3.2), Vector3(0, 1.05, 0)); await film("flash", 1.0, 8, 4, Rect2(0.2, 0, 0.6, 1), func(x: float) -> void: rig.tick(1.0 / 60.0); if x == 0.0: Vfx.hit_flash(rig, Color(1, 0.5, 0.3), 0.12); Vfx.after(0.4, Vfx.rim.bind(rig, Color(1.0, 0.6, 0.25), 1.5, 0.6)))
# ------------------------------------------------------------------ boss magic
func fx_spectral() -> void:
	var s: Array = []; for i in 5: var q := Vfx.spectral_sword(); stage.add_child(q); q.position = Vector3(-1.6 + i * 0.8, 1.9 + 0.25 * sin(i * 2.0), 0); q.aim(Vector3(0.2, -0.45, 1)); s.append(q)
	var step := func(x: float) -> void:
		for i in 5:
			if not is_instance_valid(s[i]) or s[i].st == 2: continue
			if absf(x - 0.8 - i * 0.12) < 0.005: s[i].launch()
			if x > 0.8 + i * 0.12: s[i].position += s[i].global_basis.z * 20.0 / 60.0; if s[i].position.y < 0.25: s[i].shatter(Vector3.UP); Vfx.crack(s[i].position, 0.5, 0.3, 2.0)
	view(Vector3(-2.2, 1.7, 5.2), Vector3(0, 1.4, 0.6)); await film("spectral", 2.0, 12, 4, Rect2(0, 0, 1, 1), step)
func fx_crescent() -> void: var c := Vfx.crescent(3.2); stage.add_child(c); c.position = Vector3(0, 1.1, -6); view(Vector3(-3.4, 2.2, 5.4), Vector3(0, 1.0, -0.5)); await film("crescent", 0.9, 8, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: if is_instance_valid(c): c.position.z += 14.0 / 60.0; c.on = x < 0.6)
func fx_feather() -> void:
	var s: Array = []
	for i in 5: var q := Vfx.feather(); stage.add_child(q); q.position = Vector3(-1.6 + i * 0.8, 2.6, -4); q.look_at(Vector3(-1.0 + i * 0.5, 0, 3), Vector3.UP, true); s.append(q)
	view(Vector3(-2.4, 1.6, 4.0), Vector3(0, 1.2, 0)); await film("feather", 0.8, 8, 4, Rect2(0, 0, 1, 1), _fly.bind(s))
func _fly(_x: float, s: Array) -> void:
	for q: Variant in s:
		if is_instance_valid(q) and q.on: q.position += q.basis.z * 9.0 / 60.0; if q.position.y < 0.2: q.stop()
func fx_bolt() -> void: var b := Vfx.ash_bolt(); stage.add_child(b); var w: WeakRef = weakref(b); b.position = Vector3(-2.6, 1.4, 0); view(Vector3(0.4, 1.5, 3.8), Vector3(0.2, 1.2, 0)); await film("bolt", 1.0, 12, 4, Rect2(0, 0.05, 1, 0.9), func(_x: float) -> void: var q: Variant = w.get_ref(); if q and q.on: q.position.x += 9.0 / 60.0; if q.position.x > 1.6: q.hit(Vector3(-1, 0.2, 0)))
func fx_nova() -> void: view(Vector3(-4.0, 3.0, 11.0), Vector3(0, 1.6, 0)); await film("nova", 0.9, 12, 4, Rect2(0, 0, 1, 1), func(x: float) -> void: if x == 0.0: Vfx.nova(Vector3(0, 1.7, 0), 5.0))
# ------------------------------------------------------------------ screen
func fx_screen() -> void:
	actor("player", "longsword"); rig.set_loco({"idle": "ls_idle"}); view(Vector3(-1.2, 1.7, 3.4), Vector3(0, 1.0, 0)); var f := Vfx.fire(1.0); stage.add_child(f); f.position = Vector3(1.6, 0, -1.5); await wait(0.5); var k := [&"radial", &"chroma", &"hurt", &"flash", &"heal", &"lines", &"haze", &"dark", &"low"]
	var S: Image
	for i in k.size():
		if k[i] == &"low": Vfx.low_health(0.1); await wait(1.3)
		elif k[i] in Vfx.LEVEL: Vfx.screen(k[i], 1.0, 0.01); await wait(0.1)
		else: Vfx.screen(k[i], 1.0, 0.5); await wait(0.05)
		rig.tick(1.0 / 60.0); await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8); if S == null: S = Image.create(im.get_width() * 3, im.get_height() * 3, false, Image.FORMAT_RGB8)
		S.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(i % 3, i / 3) * im.get_size()); Vfx.screen(k[i], 0.0, 0.01) if k[i] in Vfx.LEVEL else null; Vfx.clear(); Vfx.low_health(1.0); await wait(1.0 if k[i] == &"low" else 0.1)
	S.save_jpg(P + "vfx_screen.jpg", 0.9)
# ------------------------------------------------------------------ measurements
func fx_warm() -> void:
	var a := Time.get_ticks_usec(); await Vfx.warmup(cam); print("warmup ms ", (Time.get_ticks_usec() - a) / 1000.0); await wait(0.3); var m := 0.0; var mk := 0
	for k in 60:
		var b := Time.get_ticks_usec()
		if k == 5: Vfx.meteor(Vector3.ZERO)
		if k == 20: Vfx.nova(Vector3(0, 1.5, 0))
		if k == 30: Vfx.fissure(Vector3(0, 0, -3), Vector3(0, 0, 1), 6.0, 0.2)
		await get_tree().process_frame; var ms := (Time.get_ticks_usec() - b) / 1000.0
		if ms > m: m = ms; mk = k
	print("worst frame after warmup ms ", m, " at ", mk)
func fx_perf() -> void: ## boss-fight worst case; prints GPU ms (median / highest rolling median) over the scene without VFX. Run it at the target resolution.
	var w := get_window(); w.mode = Window.MODE_WINDOWED; w.borderless = true; w.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED; w.size = Vector2i(3440, 1440); w.position = Vector2i(-6000, 0); await wait(0.3)
	var rid := get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(rid, true); view(Vector3(-3.5, 2.6, 8.5), Vector3(0, 1.8, 0)); actor("boss", "requiem"); rig.set_loco({"idle": "gs_idle"}); await wait(0.5); var step := func(_i: int) -> void: rig.tick(1.0 / 60.0)
	print("%s  %s" % [RenderingServer.get_video_adapter_name(), get_viewport().get_texture().get_size()]); var base := await _cost(rid, 90, step); print("scene without vfx: gpu %.2f  cpu %.2f" % [base[0], base[1]]); var e := ends("requiem"); var tr := Vfx.trail(wpn, e[0], e[1], &"boss2"); Vfx.ignite(wpn, e[0], e[1], &"boss"); Vfx.glow(rig, "res://char/boss_glow.png", Color(1.0, 0.35, 0.08), 3.2, 0.1); var fr := Vfx.fire_ring(21.0); stage.add_child(fr); Vfx.ash_fall(1.0, 0.1); await wait(1.5); var worst := 0.0
	var hold := await _cost(rid, 90, step); print("%-26s gpu +%.2f  cpu +%.2f" % ["always on (blade aura ring ash)", hold[0] - base[0], hold[1] - base[1]])
	var parts: Array = [["control: no effect", func() -> void: pass], ["radial blur", func() -> void: Vfx.screen(&"radial", 1.0, 1.0)], ["shockwave 12 m", func() -> void: Vfx.shockwave(Vector3.ZERO, 12.0, 0.85, Color(1, 0.55, 0.2))], ["nova", func() -> void: Vfx.nova(Vector3(0, 1.7, 0))], ["explosion", func() -> void: Vfx.explosion(Vector3(0, 0, 2), 1.0)], ["meteor", func() -> void: Vfx.meteor(Vector3(0, 0, 2))], ["fissure 11 m", func() -> void: Vfx.fissure(Vector3(0, 0, -4), Vector3(0, 0, 1), 11.0, 0.3)], ["fire swing", func() -> void: rig.play(&"gs_l1", 0.05); tr.start()], ["crit on armour", func() -> void: tr.stop(); var h := info(Vector3(0, 1.5, 2.5), Vector3(0, 0, 1), Vector3(1, 0, 0)); h.crit = true; Vfx.impact(h, 0, &"armour")], ["8 spectral swords", func() -> void: for i in 8: var s := Vfx.spectral_sword(); stage.add_child(s); s.position = Vector3(-3 + i, 3, 2)],
		["fog gate 4 x 4.6 m", func() -> void: var fw := Vfx.fog_wall(Vector2(4, 4.6)); stage.add_child(fw); fw.position = Vector3(0, 2.3, 3.5); get_tree().create_timer(1.4).timeout.connect(fw.queue_free)],
		["boss: slam", func() -> void: Vfx.crack(Vector3(0, 0, 2), 2.2, 1.2, 7.0); Vfx.shockwave(Vector3(0, 0, 2), 4.4, 0.4, Color(1.0, 0.55, 0.25)); Vfx.dust(Vector3(0, 0, 2), 2.0, Vector3.ZERO)],
		["boss: nova + fire ring", func() -> void: Vfx.shockwave(Vector3.ZERO, 20.0, 20.0 / 13.5, Color(1.0, 0.5, 0.18)); Vfx.nova(Vector3(0, 1.5, 0), 5.0)],
		["boss: 5 fissures 15 m", func() -> void: for i in 5: Vfx.fissure(Vector3(0, 0, -2), Vector3(sin((i - 2) * 0.45), 0, cos((i - 2) * 0.45)), 15.0, 0.4)],
		["control: no effect", func() -> void: await wait(5.0)]] # both controls must read like the always-on row, otherwise another program is using the GPU
	for q: Array in parts:
		await q[1].call(); var r := await _cost(rid, 60, step); print("%-26s gpu +%.2f  peak +%.2f  cpu +%.2f" % [q[0], r[0] - base[0], r[2] - base[0], r[1] - base[1]]); worst = maxf(worst, r[2] - base[0]); await wait(1.2)
	print("worst peak over the bare scene: +%.2f ms" % worst); tr.queue_free(); Vfx.ash_fall(0.0)
func _cost(rid: RID, n: int, step: Callable) -> Array:
	var g: Array[float] = []; var c: Array[float] = []
	for i in n:
		step.call(i); await get_tree().process_frame; g.append(RenderingServer.viewport_get_measured_render_time_gpu(rid)); c.append(RenderingServer.viewport_get_measured_render_time_cpu(rid))
	var top := 0.0
	for i in n - 8: var w := g.slice(i, i + 9); w.sort(); top = maxf(top, w[4])  # rolling median of 9 frames: ignores spikes of other programs on the GPU
	g.sort(); c.sort(); return [g[n / 2], c[n / 2], top]
