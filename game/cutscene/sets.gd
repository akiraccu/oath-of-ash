class_name CineSets extends RefCounted
## Film sets of the opening and the ending, built in code from the world kit, far above the level so that nothing else is in frame. Each returns a Node3D with its metadata.
const HIGH := Vector3(0, 900, 0)
static var _scenes := {}
## The cold ember behind the slits of the knight's helmet, as a share of its usual strength. Every scene that touches it ends with eyes(1.0).
static var _em := {} ## material -> its own energy
static func eyes(k: float) -> void:
	if k == 1.0 and _em.is_empty(): return
	if _em.is_empty() and is_instance_valid(Game.player) and Game.player.rig:
		for m: MeshInstance3D in Game.player.rig.find_children("*", "MeshInstance3D", true, false):
			for i in (m.mesh.get_surface_count() if m.mesh else 0): var q := m.get_active_material(i); if q is BaseMaterial3D and (q as BaseMaterial3D).emission_enabled: _em[q] = (q as BaseMaterial3D).emission_energy_multiplier
	for q: BaseMaterial3D in _em: q.emission_energy_multiplier = float(_em[q]) * k
	if k == 1.0: _em.clear()
static func kit(name: String, parent: Node3D, pos: Vector3, yaw := 0.0, scl := 1.0, tilt := Vector2.ZERO) -> Node3D:
	if not _scenes.has(name): _scenes[name] = load("res://env/%s.glb" % name)
	var n: Node3D = (_scenes[name] as PackedScene).instantiate(); parent.add_child(n); n.position = pos; n.rotation_degrees = Vector3(tilt.x, yaw, tilt.y); n.scale = Vector3.ONE * scl
	for b: Node in n.find_children("*", "CollisionObject3D", true, false): b.free()
	return n
static func mesh_of(name: String) -> Mesh:
	var n: Node = (load(name if name.begins_with("res://") else "res://env/%s.glb" % name) as PackedScene).instantiate(); var m: Mesh = (n.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh; n.free(); return m
static func forget() -> void: _scenes.clear()

# ---------- sky ----------
class Sky2 extends RefCounted: ## sun, moon and the light they throw
	var env: Environment; var mat: ShaderMaterial; var sun: DirectionalLight3D; var vis := 1.0; var sun_e := 2.4; var cor_e := 0.24; var warm := Color(1.0, 0.80, 0.55); var cold := Color(0.60, 0.66, 0.82); var moon := Vector2(9, 3)
	func p(k: String, v: Variant) -> void: mat.set_shader_parameter(k, v)
	func aim(elev: float, azim: float, light := Vector2.INF) -> void: ## degrees; azimuth 0 = -Z, + to the right (+X). `light` lets the key come from somewhere kinder than the disc
		p("sun_dir", dir(elev, azim)); var l := light if light != Vector2.INF else Vector2(elev, azim); sun.basis = Basis.looking_at(-dir(l.x, l.y), Vector3.UP)
	static func dir(elev: float, azim: float) -> Vector3: var e := deg_to_rad(elev); var a := deg_to_rad(azim); return Vector3(sin(a) * cos(e), sin(e), -cos(a) * cos(e))
	func eclipse(m: Vector2) -> void: ## disc centre in sun radii; the light follows the visible sickle
		moon = m; p("moon", m); var R := 1.035; var d := m.length(); var A := 0.0
		if d <= R - 1.0: A = PI
		elif d < R + 1.0: var a := acos(clampf((d * d + 1.0 - R * R) / (2.0 * d), -1, 1)); var b := acos(clampf((d * d + R * R - 1.0) / (2.0 * d * R), -1, 1)); A = a - sin(2.0 * a) * 0.5 + R * R * (b - sin(2.0 * b) * 0.5)
		vis = clampf(1.0 - A / PI, 0.0, 1.0); p("vis", vis); sun.light_energy = lerpf(cor_e, sun_e, sqrt(vis)); sun.light_color = cold.lerp(warm, sqrt(vis))
static func sky(parent: Node3D, o := {}) -> Sky2:
	var s := Sky2.new(); var e := Environment.new(); s.env = e; s.mat = ShaderMaterial.new(); s.mat.shader = load("res://cutscene/sky.gdshader"); s.p("noise", load("res://tex/noise_rgba.png"))
	var k := Sky.new(); k.sky_material = s.mat; k.radiance_size = Sky.RADIANCE_SIZE_256; k.process_mode = Sky.PROCESS_MODE_REALTIME
	e.background_mode = Environment.BG_SKY; e.sky = k; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy = o.get("ambient", 0.8); e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = o.get("exposure", 1.15); e.glow_enabled = true; e.glow_intensity = 0.75; e.glow_bloom = 0.03; e.glow_hdr_threshold = 1.0; e.set_glow_level(1, 0.35); e.set_glow_level(2, 0.6); e.set_glow_level(3, 0.7); e.set_glow_level(4, 0.55); e.set_glow_level(5, 0.35)
	e.ssao_enabled = true; e.ssao_radius = 1.2; e.ssao_intensity = 2.2; e.ssil_enabled = true; e.ssil_intensity = 0.8
	e.volumetric_fog_enabled = true; e.volumetric_fog_density = o.get("fog", 0.012); e.volumetric_fog_albedo = o.get("fog_c", Color(0.80, 0.78, 0.76)); e.volumetric_fog_length = o.get("fog_len", 70.0); e.volumetric_fog_anisotropy = 0.55; e.volumetric_fog_ambient_inject = o.get("inject", 0.12); e.volumetric_fog_sky_affect = o.get("fog_sky", 0.0)
	e.adjustment_enabled = true; e.adjustment_contrast = 1.06; e.adjustment_saturation = o.get("sat", 0.94)
	s.sun = DirectionalLight3D.new(); s.sun.shadow_enabled = true; s.sun.directional_shadow_max_distance = o.get("shadow", 80.0); s.sun.directional_shadow_pancake_size = 150.0; s.sun.directional_shadow_blend_splits = true; s.sun.light_angular_distance = 0.6; s.sun.light_volumetric_fog_energy = o.get("shaft", 1.6); s.sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; parent.add_child(s.sun)
	return s
static func omni(parent: Node3D, pos: Vector3, c: Color, e: float, r: float, shadow := false, vol := 1.0) -> OmniLight3D:
	var l := OmniLight3D.new(); l.light_color = c; l.light_energy = e; l.omni_range = r; l.omni_attenuation = 1.2; l.shadow_enabled = shadow; l.light_volumetric_fog_energy = vol; l.light_size = 0.08; parent.add_child(l); l.position = pos; return l
static func spot(parent: Node3D, pos: Vector3, at: Vector3, c: Color, e: float, r: float, ang: float, shadow := true, vol := 0.0) -> SpotLight3D:
	var l := SpotLight3D.new(); l.light_color = c; l.light_energy = e; l.spot_range = r; l.spot_angle = ang; l.spot_angle_attenuation = 1.4; l.shadow_enabled = shadow; l.light_volumetric_fog_energy = vol; l.light_size = 0.2; parent.add_child(l); l.position = pos; l.basis = Basis.looking_at(at - pos, Vector3.UP if absf((at - pos).normalized().y) < 0.98 else Vector3.FORWARD); return l
static func quad(parent: Node3D, shader: String, size: Vector2, params := {}) -> MeshInstance3D:
	var m := MeshInstance3D.new(); var q := QuadMesh.new(); q.size = size; m.mesh = q; var t := ShaderMaterial.new(); t.shader = load("res://cutscene/%s.gdshader" % shader); t.set_shader_parameter("noise", load("res://tex/noise_rgba.png"))
	for k: String in params: t.set_shader_parameter(k, params[k])
	m.material_override = t; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; parent.add_child(m); return m
static func water(parent: Node3D, size: Vector2, pos: Vector3, tint := Color(0.006, 0.007, 0.009), ripple := 0.10) -> MeshInstance3D: ## a mirror three centimetres deep
	var m := MeshInstance3D.new(); var q := PlaneMesh.new(); q.size = size; m.mesh = q; var t := StandardMaterial3D.new(); t.albedo_color = tint; t.metallic = 0.0; t.metallic_specular = 0.7; t.roughness = 0.035
	var fn := FastNoiseLite.new(); fn.frequency = 0.011; fn.fractal_octaves = 3; var nt := NoiseTexture2D.new(); nt.width = 512; nt.height = 512; nt.seamless = true; nt.as_normal_map = true; nt.bump_strength = 3.0; nt.noise = fn; t.normal_enabled = true; t.normal_texture = nt; t.normal_scale = ripple; t.uv1_triplanar = true; t.uv1_world_triplanar = true; t.uv1_scale = Vector3.ONE * 0.22
	m.material_override = t; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; parent.add_child(m); m.position = pos; return m

# ---------- actors ----------
class Body extends Node3D: ## a character with its clip clock, moved by its own root motion
	var rig: ActorRig; var weapon: Node3D; var rooted := true; var halt := false; signal fx(id: String, data: Dictionary)
	func make(ch: String, libs: Array, w := "", sock: StringName = &"weapon_r") -> Body:
		rig = ActorRig.new(); add_child(rig); rig.setup(ch, libs); rig.event.connect(func(k: StringName, data: Variant) -> void: if k == &"fx": fx.emit(String(data.id), data))
		if w != "": weapon = Arsenal.make(w); rig.attach(weapon, sock)
		return self
	func _process(d: float) -> void:
		if halt or rig == null or not is_visible_in_tree(): return
		var r := rig.tick(minf(d, 0.05)); if rooted: position += basis.orthonormalized() * r
	func settle(clip: StringName, t: float, n := 40) -> void: ## hard pose with the cloth already hanging still
		rig.play(clip, 0.0, 1.0, t); rig.reset_blend()
		for i in n: rig.play(clip, 0.0, 1.0, t); rig.tick(1.0 / 60.0)
static func boss_grip(b: Body) -> void: b.rig.mods.offhand = true; b.rig.mods.offhand_y = float(Arsenal.json("requiem").get("offhand_y", -0.4))

# ---------- sets ----------
static func root(parent: Node3D, n: String, off := Vector3.ZERO) -> Node3D: var r := Node3D.new(); r.name = n; parent.add_child(r); r.position = HIGH + off; r.visible = false; return r
## 1. A mourning angel on a plinth, only ever seen against the sky.
static func statue(parent: Node3D) -> Node3D:
	var r := root(parent, "Statue"); kit("pedestal", r, Vector3.ZERO, 0, 1.25); kit("st_angel", r, Vector3(0, 1.5, 0), 0, 1.15)
	for q: Array in [["cross_b", -4.6, -3.0, 20, 1.2], ["tree_gnarl_a", 8.5, -9.0, 40, 1.1], ["st_gargoyle", 4.4, -2.0, -30, 1.3], ["tree_gnarl_b", -9.0, -8.0, 200, 1.1]]: kit(q[0], r, Vector3(q[1], -0.4, q[2]), q[3], q[4])
	return r
## 2. The nave: columns, broken wall bays, altar steps, a floor under black water.
static func nave(parent: Node3D) -> Node3D:
	var r := root(parent, "Nave", Vector3(0, 0, 300)); var far: Array[Node3D] = []; var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://cutscene/nave.json"))
	for p: Array in d.place:
		if String(p[0]).contains("@") or p[0] in ["candle_stand", "candles", "candelabra", "corpse_sit", "brazier"] or (p[0] == "floor_nave" and (absf(p[1]) > 12.0 or p[3] > 14.0 or p[3] < -30.0)): continue
		var k := kit(p[0], r, Vector3(p[1], p[2], p[3]), p[4], p[5], Vector2(p[6], p[7])); if p[3] < -21.0 and p[0] != "altar" and absf(p[1]) < 15.0: far.append(k)
	r.set_meta("far", far); water(r, Vector2(32, 60), Vector3(0, 0.035, 0)); return r
## 3. The field of the oath: swords to the horizon, a ridge, the crown in the mud at the origin.
static func height(x: float, z: float, n: FastNoiseLite) -> float:
	var ridge := 3.4 * exp(-pow((z + 34.0 + 3.0 * sin(x * 0.07)) / 9.0, 2.0)) + 1.2 * exp(-pow((x + 26.0) / 8.0, 2.0)); var flat := smoothstep(1.2, 7.0, Vector2(x, z).length()); return (n.get_noise_2d(x, z) * 0.55 + n.get_noise_2d(x * 4.0, z * 4.0) * 0.12) * flat + ridge
static func field(parent: Node3D) -> Node3D:
	var r := root(parent, "Field", Vector3(300, 0, 0)); var n := FastNoiseLite.new(); n.seed = 11; n.frequency = 0.035; var N := 150; var S := 170.0; var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var mn := FastNoiseLite.new(); mn.seed = 4; mn.frequency = 0.09
	for j in N + 1:
		for i in N + 1:
			var x := (float(i) / N - 0.5); var z := (float(j) / N - 0.5); x = signf(x) * (absf(x) * 0.35 + 0.65 * x * x * 2.0) * S; z = signf(z) * (absf(z) * 0.35 + 0.65 * z * z * 2.0) * S; var h := height(x, z, n)
			var mud := smoothstep(0.02, 0.35, mn.get_noise_2d(x, z)) * smoothstep(1.5, -0.2, h); st.set_color(Color(clampf(1.0 - mud * 1.3, 0.0, 1.0) * 0.85, 0.0, clampf(mud, 0.0, 1.0))); st.add_vertex(Vector3(x, h, z))
	for j in N: for i in N: var q := j * (N + 1) + i; for k: int in [q, q + 1, q + N + 1, q + 1, q + N + 2, q + N + 1]: st.add_index(k)
	st.generate_normals(); var g := MeshInstance3D.new(); g.mesh = st.commit(); g.material_override = load("res://env/mat/ground.tres"); r.add_child(g)
	var rng := RandomNumberGenerator.new(); rng.seed = 21; var kinds := [["sword_stuck_a", 760], ["sword_stuck_b", 260], ["grass_a", 500], ["grass_c", 700], ["cross_wood", 14]]
	for k: Array in kinds:
		var m := mesh_of(k[0]); var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = m; var xs: Array[Transform3D] = []
		for i in int(k[1]):
			var a := rng.randf() * TAU; var R := 3.2 + 62.0 * pow(rng.randf(), 0.62); var x := cos(a) * R; var z := sin(a) * R - 10.0
			if Vector2(x, z).length() < 2.6 or (absf(x) < 1.1 and z > 0.0 and z < 26.0): continue # the lens needs a lane
			var b := Basis.from_euler(Vector3(rng.randfn(0, 0.13), rng.randf() * TAU, rng.randfn(0, 0.13))).scaled(Vector3.ONE * rng.randf_range(0.9, 1.25)); xs.append(Transform3D(b, Vector3(x, height(x, z, n) - 0.02, z)))
		mm.instance_count = xs.size()
		for i in xs.size(): mm.set_instance_transform(i, xs[i])
		var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; r.add_child(mi); if String(k[0]).begins_with("grass"): mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for q: Array in [["sword_field", -7.0, -6.5, 30, 1.0], ["sword_field", 8.5, -12.0, 140, 1.1], ["banner_stand", 5.2, -8.0, 160, 1.15], ["banner_stand", -11.5, -20.0, 200, 1.25], ["cart", 13.0, -18.0, 70, 1.0], ["corpse_lie", -2.2, -2.8, 40, 1.0], ["corpse_sit", 3.1, -4.4, 200, 1.0], ["banner_stand", 15.0, -30.0, 170, 1.3], ["tree_dead_a", -19.0, -27.0, 80, 1.1], ["cross_b", 21.0, -31.0, 10, 1.4]]: kit(q[0], r, Vector3(q[1], height(q[1], q[2], n) - 0.03, q[2]), q[3], q[4])
	# hand placed blades for the foreground
	for q: Array in [["longsword", 1.05, 8.6, 0.10, 20.0, -0.12], ["claymore", -0.95, 6.6, -0.12, 70.0, 0.10], ["longsword", 1.5, 4.6, 0.16, 110.0, 0.05], ["longsword", -1.7, 11.2, -0.05, 160.0, -0.10], ["claymore", 2.0, 13.0, 0.08, 45.0, 0.13], ["longsword", -0.50, -0.42, 0.13, 35.0, -0.16], ["longsword", 0.75, 9.9, 0.1, 80.0, 0.12], ["claymore", -2.4, 8.0, 0.12, 15.0, 0.07], ["longsword", 2.6, 7.2, -0.1, 60.0, -0.09], ["claymore", 1.9, 3.0, 0.06, 130.0, -0.14], ["longsword", -2.1, 4.2, 0.13, 10.0, 0.09]]:
		var w := Arsenal.make(q[0]); r.add_child(w); var L := 0.86 if q[0] == "longsword" else 1.02; w.transform = Transform3D(Basis.from_euler(Vector3(PI + q[3], deg_to_rad(q[4]), q[5])), Vector3(q[1], height(q[1], q[2], n) + L * 0.80, q[2]))
		if q[1] == -0.95: var rv := kit("raven", r, Vector3.ZERO); rv.name = "Raven"; var up := -w.transform.basis.y.normalized(); var lean := Quaternion.IDENTITY.slerp(Quaternion(Vector3.UP, up), 0.6); rv.transform = Transform3D(Basis(lean) * Basis(Vector3.UP, deg_to_rad(200.0)), w.transform * Vector3(0, -0.34, 0) - up * 0.018) # his feet close round the pommel
	# the crown and its patch of mud
	var pm := PlaneMesh.new(); pm.size = Vector2(3.2, 3.2); pm.subdivide_width = 150; pm.subdivide_depth = 150; var ar := pm.get_mesh_arrays(); var V: PackedVector3Array = ar[Mesh.ARRAY_VERTEX]; var C := PackedColorArray(); C.resize(V.size()); var him := (load("res://tex/mud_h.jpg") as Texture2D).get_image(); him.decompress(); var W := him.get_width(); var fine := FastNoiseLite.new(); fine.seed = 5; fine.frequency = 2.4
	for i in V.size():
		var v := V[i]; var rr := Vector2(v.x, v.z).length(); var px := him.get_pixel(posmod(int(v.x / 0.9 * W), W), posmod(int(v.z / 0.9 * W), W)).r; var dent := exp(-pow((rr - 0.105) / 0.035, 2.0)) * 0.010 - exp(-pow((rr - 0.165) / 0.035, 2.0)) * 0.012; var e := smoothstep(1.55, 1.0, rr); v.y = (0.035 + (px - 0.5) * 0.045 + fine.get_noise_2d(v.x, v.z) * 0.030 - dent) * e - 0.06 * (1.0 - e); V[i] = v; C[i] = Color(clampf(fine.get_noise_2d(v.x * 0.5 + 9.0, v.z * 0.5) * 1.6 + 0.10, 0.0, 0.8), 0.0, 1.0)
	ar[Mesh.ARRAY_VERTEX] = V; ar[Mesh.ARRAY_COLOR] = C; ar[Mesh.ARRAY_TANGENT] = null; var am := ArrayMesh.new(); am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, ar); var s2 := SurfaceTool.new(); s2.create_from(am, 0); s2.generate_normals(); var patch := MeshInstance3D.new(); patch.name = "Patch"; patch.mesh = s2.commit(); var gm: ShaderMaterial = (load("res://env/mat/ground.tres") as ShaderMaterial).duplicate(); gm.set_shader_parameter("tile_m", Vector4(1.0, 0.8, 1.0, 0.9)); gm.set_shader_parameter("puddles", 0.9); patch.material_override = gm; r.add_child(patch)
	water(r, Vector2(0.9, 0.7), Vector3(0.34, 0.028, 0.22), Color(0.02, 0.018, 0.016), 0.05)
	var cr := crown(); r.add_child(cr); cr.position = Vector3(0, 0.035, 0); cr.rotation = Vector3(deg_to_rad(-13), deg_to_rad(28), deg_to_rad(9)); r.set_meta("noise", n); r.set_meta("crown", cr); return r
static func crown() -> Node3D:
	var c: Node3D = (load("res://cutscene/crown.glb") as PackedScene).instantiate(); var m: MeshInstance3D = c.find_children("*", "MeshInstance3D", true, false)[0]; var g: ShaderMaterial = (load("res://env/mat/iron.tres") as ShaderMaterial).duplicate(); c.name = "Crown"
	for k: Array in [["tint", Color(1.0, 0.72, 0.36) * 2.3], ["ash", 0.75], ["ash_scale", 3.1], ["wear", 0.9], ["macro_strength", 0.5], ["metal_mul", 1.0], ["rough_mul", 0.62], ["specular_level", 0.6]]: g.set_shader_parameter(k[0], k[1])
	m.set_surface_override_material(0, g); var gem := StandardMaterial3D.new(); gem.albedo_color = Color(0.10, 0.004, 0.008); gem.roughness = 0.12; gem.metallic_specular = 0.8; gem.emission_enabled = true; gem.emission = Color(0.35, 0.01, 0.01); gem.emission_energy_multiplier = 0.25; if m.mesh.get_surface_count() > 1: m.set_surface_override_material(1, gem)
	return c
## 4. A side altar, a stone woman, two dozen candles. flames = [[node, life], ...] ordered from far to near.
static func chapel(parent: Node3D) -> Node3D:
	var r := root(parent, "Chapel", Vector3(-300, 0, 0)); kit("altar", r, Vector3.ZERO, 0, 1.0); kit("pedestal", r, Vector3(0.35, 0, -1.75), 0, 0.9); kit("st_mourner", r, Vector3(0.35, 1.05, -1.75), 8, 0.92); var F: Array = []
	for q: Array in [["ward_wall", -4, -3.1, 0], ["ward_win", 0, -3.1, 0], ["ward_wall", 4, -3.1, 0], ["ward_wall", -8, -3.1, 0], ["ward_wall", 8, -3.1, 0], ["ward_wall", -6.0, 0.9, 90], ["ward_wall", 6.0, 0.9, -90], ["ward_pier", -2.0, -2.8, 0], ["ward_pier", 2.6, -2.8, 0], ["corpse_sit", -1.9, 0.45, 118], ["rubble_c", 1.9, 0.9, 40], ["floor_a", 0, 0, 0], ["floor_c", -4, 0, 90], ["floor_a", 4, 0, 180], ["floor_a", 0, 4, 0], ["floor_c", 4, 4, 0], ["floor_a", -4, 4, 90]]: kit(q[0], r, Vector3(q[1], 0, q[2]), q[3])
	var put := func(name: String, p: Vector3, yaw: float, s := 1.0) -> void:
		var c := kit(name, r, p, yaw, s)
		for m: Node in c.find_children("fx_flame*", "Node3D", true, false): F.append((m as Node3D).global_position - r.global_position)
	put.call("candles", Vector3(-1.05, 1.08, 0.10), 20.0); put.call("candles", Vector3(-0.35, 1.08, -0.22), 130.0); put.call("candles", Vector3(0.62, 1.08, -0.05), 250.0, 0.9); put.call("candles", Vector3(1.12, 1.08, 0.12), 60.0, 0.85); put.call("candle_stand", Vector3(-2.35, 0, -0.75), 10.0); put.call("candle_stand", Vector3(2.35, 0, -0.95), 70.0); put.call("candles", Vector3(0.05, 1.08, 0.36), 310.0, 0.8)
	var mm := quad_mesh(); var mt := ShaderMaterial.new(); mt.shader = load("res://cutscene/candle.gdshader"); mt.set_shader_parameter("noise", load("res://tex/noise_rgba.png")); var out: Array = []
	for i in F.size():
		var m := MeshInstance3D.new(); m.mesh = mm; m.material_override = mt; m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; r.add_child(m); m.position = F[i]; m.extra_cull_margin = 0.2; m.set_instance_shader_parameter("seed", fposmod(i * 0.618, 1.0)); m.set_instance_shader_parameter("life", 1.0); out.append(m)
	r.set_meta("flames", out); return r
static func quad_mesh() -> QuadMesh: var q := QuadMesh.new(); q.size = Vector2(0.034, 0.060); q.center_offset = Vector3(0, 0.026, 0); return q
static func flower(petals := 7) -> MeshInstance3D: ## see flower.gdshader; all shape lives there
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var base := 0
	var strip := func(col: Color, nx: int, ny: int) -> void:
		for j in ny + 1: for i in nx + 1: st.set_color(col); st.set_uv(Vector2(float(i) / nx, float(j) / ny)); st.set_normal(Vector3.UP); st.add_vertex(Vector3(float(i) / nx, float(j) / ny, 0) * 0.01)
		for j in ny: for i in nx: var q: int = st.get_meta("b", 0) + j * (nx + 1) + i; for k: int in [q, q + nx + 1, q + 1, q + 1, q + nx + 1, q + nx + 2]: st.add_index(k)
		st.set_meta("b", int(st.get_meta("b", 0)) + (nx + 1) * (ny + 1))
	for ring in 2: for i in petals: strip.call(Color(0.0, (i + ring * 0.5 + 0.13 * sin(i * 2.1)) / petals, ring), 10, 18)
	strip.call(Color(0.33, 0, 0), 10, 24)
	for i in 3: strip.call(Color(0.66, [0.08, 0.46, 0.80][i], [0.0, 0.5, 1.0][i]), 6, 16)
	for i in 14: strip.call(Color(1.0, fposmod(i * 0.381966, 1.0), 0), 1, 6)
	var m := MeshInstance3D.new(); m.mesh = st.commit(); var t := ShaderMaterial.new(); t.shader = load("res://cutscene/flower.gdshader"); m.material_override = t; m.custom_aabb = AABB(Vector3(-0.2, -0.05, -0.2), Vector3(0.4, 0.5, 0.4)); return m
