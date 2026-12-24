extends Node
## VFX library facade (autoload `Vfx`). See docs/VFX.md. Everything is pooled: an impact writes a few dozen particle records into MultiMesh ring buffers
## (stateless motion, evaluated in the vertex shader) and re-arms pooled lights / decals / projectors. Nothing is instantiated in combat, idle systems are hidden.
const SH := "res://vfx/shaders/"; const TX := "res://vfx/tex/"; const Fx := preload("res://vfx/fx_nodes.gd"); const TrailFx := preload("res://vfx/fx_trail.gd"); const NOFLOOR := -10000.0
var now := 0.0                          ## effect clock: game time, slows with Engine.time_scale, stops in the pause menu
var mats := {}; var tex := {}; var _timed := {}; var pool := {}; var trails: Array = []; var auto_screen := true ## low-health vignette and death grade follow Events by themselves
var vol: ImageTexture3D; var _vol: PackedByteArray; var _later: Array = []; var quad: QuadMesh; var box: BoxMesh
signal rippled(pos: Vector3, strength: float) ## something touched water (for a water shader that wants to join in)

# ================================================================ set-up
func _enter_tree() -> void:
	process_priority = -50
func _ready() -> void:
	quad = QuadMesh.new(); quad.size = Vector2(2, 2); box = BoxMesh.new(); box.size = Vector3.ONE
	var im: Array[Image] = []; var full := (load(TX + "noise3.png") as Texture2D).get_image()
	if full.is_compressed(): full.decompress()
	full.convert(Image.FORMAT_L8); _vol = full.get_data()
	for z in 32: im.append(Image.create_from_data(32, 32, false, Image.FORMAT_L8, _vol.slice(z * 1024, z * 1024 + 1024)))
	vol = ImageTexture3D.new(); vol.create(Image.FORMAT_L8, 32, 32, 32, false, im)
	for e: Array in [["spark", "spark", 1024, 7, {}], ["drop", "spark", 512, 3, {"opaque": 1.0, "restitution": 0.0}], ["ember", "ember", 1024, 7, {"wind_k": 0.7}], ["puff", "smoke", 224, 3, {"map_a": "puff_a", "map_b": "puff_b", "wind_k": 0.5, "dusty": 1.0}], ["roll", "smoke", 128, 4, {"dusty": 0.55, "map_a": "roll_a", "map_b": "roll_b", "wind_k": 0.25}],
		["lick", "lick", 1280, 5, {"map_a": "lick"}], ["flake", "flake", 2048, 4, {"bits_tex": "bits", "wind_k": 1.0}], ["chip", "chip", 256, 0, {"bits_tex": "bits"}], ["splat", "splat", 96, 3, {"map_a": "splat"}], ["glint", "glint", 64, 7, {}]]:
		pool[e[0]] = Pool.new(self, e[0], e[1], e[2], e[3], e[4])
	_build_lights(); _build_ground(); _build_screen(); RenderingServer.frame_pre_draw.connect(_pre_draw)
	Events.player_stats_changed.connect(_auto_low); Events.player_died.connect(func() -> void: if auto_screen: screen(&"desat", 0.8, 2.2); screen(&"dark", 0.5, 2.6))
	Events.world_reset.connect(_auto_clear); Events.player_respawned.connect(_auto_clear); get_tree().node_added.connect(_on_node)
func _on_node(n: Node) -> void:
	if n is ActorRig: _prep_later.call_deferred(n)
func _prep_later(r: Variant) -> void:
	if is_instance_valid(r) and (r as ActorRig).skeleton:
		prepare(r)
		if (r as Node).get_parent() is Boss: _ghost_book(r); for i in 3: _ghosts[r.get_instance_id()].g.append(_make_ghost(r)) # three bodies of ash cost 40 ms: while loading, not at his first dash
func t2(n: String) -> Texture2D:
	if not tex.has(n): tex[n] = load(TX + n + ".png")
	return tex[n]
## Shared material (one per name); string parameters are texture names. `own()` = private copy, release it with untime().
func mat(id: String, shader: String, params := {}, prio := 0) -> ShaderMaterial:
	if not mats.has(id): mats[id] = own(shader, params, prio)
	return mats[id]
func own(shader: String, params := {}, prio := 0) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = load(SH + shader + ".gdshader"); m.render_priority = prio; m.set_shader_parameter("noise_tex", t2("noise")); m.set_shader_parameter("now", now)
	for k: String in params: m.set_shader_parameter(k, t2(params[k]) if params[k] is String else params[k])
	_timed[m] = true; return m
func untime(m: ShaderMaterial) -> void: _timed.erase(m)
func after(t: float, c: Callable) -> void: _later.append([now + t, c])
func camera() -> Camera3D: return get_viewport().get_camera_3d()
func cam_dist(p: Vector3) -> float: var c := camera(); return c.global_position.distance_to(p) if c else 0.0
func floor_y(p: Vector3, depth := 4.0) -> float: ## height of the world below p, NOFLOOR when there is none
	var w := get_viewport().find_world_3d()
	if w == null: return NOFLOOR
	var q := PhysicsRayQueryParameters3D.create(p + Vector3.UP * 0.4, p + Vector3.DOWN * depth, 1); var r := w.direct_space_state.intersect_ray(q); return r.position.y if r else NOFLOOR
func node3(m: Mesh, mt: Material, parent: Node = null) -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = m; n.material_override = mt; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; n.set_meta("vfx", true); (parent if parent else self).add_child(n); return n

class Pool: ## one particle class = one MultiMesh = one draw call
	var mm := MultiMesh.new(); var node := MultiMeshInstance3D.new(); var cap := 0; var i := 0; var until := -1.0; var m: ShaderMaterial; var V: Node
	func _init(v: Node, id: String, shader: String, n: int, prio: int, params: Dictionary) -> void:
		V = v; cap = n; m = v.mat("p_" + id, shader, params, prio); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_colors = true; mm.use_custom_data = true; mm.mesh = v.quad; mm.instance_count = n; mm.custom_aabb = AABB(Vector3.ONE * -4000.0, Vector3.ONE * 8000.0)
		node.multimesh = mm; node.material_override = m; node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; node.visible = false; node.name = id; v.add_child(node)
	func put(p: Vector3, v: Vector3, delay: float, life: float, size: float, grow: float, spin: float, c: Color, grav := 0.0, drag := 1.0, extra := 0.0, variant := 0.0) -> void:
		var b: float = V.now + delay; mm.set_instance_transform(i, Transform3D(v, Vector3(b, life, randf()), Vector3(size, grow, spin), p)); mm.set_instance_color(i, c); mm.set_instance_custom_data(i, Color(grav, drag, extra, variant)); i = (i + 1) % cap
		if b + life > until:
			until = b + life
			if not node.visible: node.visible = true
	func clear() -> void:
		var z := Transform3D(Vector3.ZERO, Vector3(-100, 0.001, 0), Vector3.ZERO, Vector3.ZERO); for k in cap: mm.set_instance_transform(k, z)
		until = -1.0; node.visible = false

# ================================================================ frame
func _process(d: float) -> void:
	now += d
	for m: ShaderMaterial in _timed: m.set_shader_parameter("now", now)
	for p: Pool in pool.values():
		if p.node.visible and now > p.until: p.node.visible = false
	if _later.size() > 0:
		for k in range(_later.size() - 1, -1, -1):
			if now >= _later[k][0]: var c: Callable = _later[k][1]; _later.remove_at(k); if c.is_valid(): c.call()
	_tick_lights(); _tick_ground(); _tick_bodies(d); _tick_dissolves(); _tick_screen(d); _tick_orbs()
var _pd := 0.0
func _pre_draw() -> void: ## after every actor has its final pose: the ribbon starts exactly on the blade that is about to be drawn
	var d := now - _pd; _pd = now
	for k in range(trails.size() - 1, -1, -1):
		if is_instance_valid(trails[k]): trails[k].sample(d)
		else: trails.remove_at(k)

# ---------------------------------------------------------------- lights
var _lights: Array[OmniLight3D] = []; var _lrec: Array = []
func _build_lights() -> void:
	for i in 10:
		var l := OmniLight3D.new(); l.visible = false; l.shadow_enabled = false; l.light_volumetric_fog_energy = 0.5; l.light_specular = 0.6; l.omni_attenuation = 1.4; add_child(l); _lights.append(l); _lrec.append([-10.0, 0.01, 0.0, Vector3.ZERO])
func flash(pos: Vector3, color: Color, energy: float, radius: float, time: float) -> void:
	_light(pos, color, energy, radius, time, 0.0, Vector3.ZERO)
func _light(pos: Vector3, color: Color, energy: float, radius: float, time: float, delay := 0.0, vel := Vector3.ZERO) -> void:
	var best := 0; var bs := INF
	for i in _lights.size():
		var r: Array = _lrec[i]; var left: float = (r[0] + r[1] - now) * r[2]
		if left < bs: bs = left; best = i
	var l := _lights[best]; l.position = pos; l.light_color = color; l.omni_range = radius; l.light_energy = 0.0; _lrec[best] = [now + delay, maxf(time, 0.02), energy, vel]
func _tick_lights() -> void:
	for i in _lights.size():
		var r: Array = _lrec[i]; var x: float = (now - r[0]) / r[1]; var l := _lights[i]; var on := x >= 0.0 and x < 1.0
		if on: l.light_energy = r[2] * (1.0 - x) * (1.0 - x) * (0.88 + 0.12 * sin(now * 70.0 + i)); if r[3] != Vector3.ZERO: l.position += r[3] * get_process_delta_time()
		if l.visible != on: l.visible = on

# ---------------------------------------------------------------- ground: decals, projectors, ripples, waves
var _decals: Array[Decal] = []; var _drec: Array = []; var _scr: Array[Decal] = []; var _srec: Array = []; var _proj := {}; var _di := 0; var _si := 0; var _stn: Array[Decal] = []; var _strec: Array = []; var _sti := 0
func _build_ground() -> void:
	for i in 10:
		var d := Decal.new(); var v := str(i % 2); d.texture_albedo = t2("crack%s_d" % v); d.texture_normal = t2("crack%s_n" % v); d.visible = false; d.normal_fade = 0.45; d.upper_fade = 1.2; d.lower_fade = 1.2; d.distance_fade_enabled = true; d.distance_fade_begin = 45.0; d.cull_mask = 1; add_child(d); _decals.append(d); _drec.append([-1.0, 0.0])
	for i in 8:
		var d := Decal.new(); d.texture_albedo = t2("scratch_d"); d.texture_emission = t2("scratch_e"); d.visible = false; d.upper_fade = 1.0; d.lower_fade = 1.0; d.distance_fade_enabled = true; d.distance_fade_begin = 20.0; add_child(d); _scr.append(d); _srec.append([-1.0, 0.0])
	for i in 14:
		var d := Decal.new(); d.texture_albedo = t2("stain%d" % (i % 2)); d.texture_orm = t2("stain%d_o" % (i % 2)); d.visible = false; d.upper_fade = 0.5; d.lower_fade = 0.5; d.normal_fade = 0.4; d.distance_fade_enabled = true; d.distance_fade_begin = 22.0; d.cull_mask = 1; add_child(d); _stn.append(d); _strec.append([-1.0, 0.0])
	_proj.ring = Ring.new(self, 6, box, mat("g_ring", "g_ring", {}, 1)); _proj.crack = Ring.new(self, 12, box, mat("g_crack", "g_crack", {"crack0": "crack0", "crack1": "crack1"}, 1)); _proj.line = Ring.new(self, 10, box, mat("g_line", "g_line", {}, 1)); var pm := PlaneMesh.new(); pm.size = Vector2(2, 2); _proj.ripple = Ring.new(self, 20, pm, mat("ripple", "ripple", {}, 2)); _proj.wave = Ring.new(self, 4, _tube(96, 5), mat("wave", "wave", {}, 5))
	var sm := SphereMesh.new(); sm.radius = 1.0; sm.height = 2.0; sm.radial_segments = 72; sm.rings = 36; _proj.nova = Ring.new(self, 3, sm, mat("nova", "nova", {"vol": vol}, 5)); _proj.column = Ring.new(self, 4, _tube(40, 1), mat("column", "column", {}, 6)); _proj.orb = Ring.new(self, 5, Fx.id_quads(28), mat("orb", "orb", {}, 7))
	for n: MeshInstance3D in _proj.orb.n + _proj.wave.n: n.custom_aabb = AABB(Vector3.ONE * -40.0, Vector3.ONE * 80.0)
class Ring: ## round-robin pool of mesh instances that hide themselves when their time is over
	var n: Array[MeshInstance3D] = []; var end: PackedFloat64Array = []; var i := 0
	func _init(v: Node, count: int, m: Mesh, mt: Material) -> void:
		for k in count: var q: MeshInstance3D = v.node3(m, mt); q.visible = false; n.append(q); end.append(-1.0)
	func take(until: float) -> MeshInstance3D: var q := n[i]; end[i] = until; i = (i + 1) % n.size(); q.visible = true; return q
func _tube(seg: int, rows: int) -> ArrayMesh: # open unit cylinder, y 0..1, uv.x round, uv.y up
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in rows + 1:
		for i in seg + 1: var a := TAU * i / seg; st.set_uv(Vector2(float(i) / seg, float(j) / rows)); st.set_normal(Vector3(cos(a), 0, sin(a))); st.add_vertex(Vector3(cos(a), float(j) / rows, sin(a)))
	for j in rows:
		for i in seg: var a := j * (seg + 1) + i; var b := a + seg + 1; for k: int in [a, b, a + 1, a + 1, b, b + 1]: st.add_index(k)
	return st.commit()
func _tick_ground() -> void:
	for r: Ring in _proj.values():
		for k in r.n.size():
			if r.end[k] >= 0.0 and now > r.end[k]: r.n[k].visible = false; r.end[k] = -1.0
	for s: Array in [[_decals, _drec], [_scr, _srec], [_stn, _strec]]:
		for k in s[0].size():
			var e: Array = s[1][k]
			if e[0] < 0.0: continue
			var left: float = e[0] + e[1] - now; var d: Decal = s[0][k]
			if left <= 0.0: d.visible = false; e[0] = -1.0
			else:
				d.modulate.a = clampf(left / minf(1.6, e[1] * 0.5), 0.0, 1.0)
				if s[0] == _stn: d.modulate.a = clampf(left / 5.0, 0.0, 1.0) * smoothstep(0.0, 0.30, now - e[0]); d.visible = now >= e[0]
				if s[0] == _scr: d.emission_energy = 3.2 * pow(maxf(0.0, 1.0 - (now - e[0]) / 0.5), 2.5)

# ================================================================ ground effects
func _onto(p: Vector3) -> Vector3: var y := floor_y(p, 1.6); return Vector3(p.x, y, p.z) if y > NOFLOOR else p
## Fractured ground; `glow` 0..1.5 pours molten light into the cracks, which cools from the tips inwards.
func crack(pos: Vector3, radius: float, glow: float, life: float) -> void:
	pos = _onto(pos); var yaw := randf() * TAU; var d := _decals[_di]; _drec[_di] = [now, life]; d.size = Vector3(radius * 2.0, 0.9, radius * 2.0); d.position = pos; d.rotation.y = yaw; d.modulate = Color.WHITE; d.visible = true
	if glow > 0.02: _molten(pos, radius, glow * 2.5, minf(life, 1.1 + 2.0 * clampf(glow, 0.3, 1.5)), 0.12, 0.10, 0.0, yaw, _di % 2); _light(pos + Vector3.UP * 0.45, Color(1.0, 0.50, 0.16), 1.5 * glow, radius * 2.0 + 0.6, 1.0 + 0.7 * glow)
	for i in int(clampf(radius * 7.0, 4, 26)): var a := randf() * TAU; var o := Vector3(cos(a), 0, sin(a)); pool.chip.put(pos + o * radius * randf_range(0.05, 0.45) + Vector3.UP * 0.05, o * randf_range(0.5, 2.2) + Vector3.UP * randf_range(1.6, 4.6), 0.0, minf(life, randf_range(2.6, 5.0)), randf_range(0.014, 0.050) * (0.7 + 0.15 * radius), 1.0, randf_range(-16, 16), Color(0.21, 0.20, 0.19), 13.0, 0.7, pos.y, 12 + randi() % 4)
	_di = (_di + 1) % _decals.size()
func _molten(pos: Vector3, radius: float, energy: float, life: float, grow: float, hold: float, tele: float, yaw: float, kind: int, tint := Color(1, 0.5, 0.2, 0.0)) -> MeshInstance3D:
	var q: MeshInstance3D = _proj.crack.take(now + life); q.position = pos; q.rotation = Vector3(0, yaw, 0); q.scale = Vector3(radius * 2.0, 0.9, radius * 2.0); q.set_instance_shader_parameter(&"fx_t", Vector4(now, life, randf() * 10.0, kind)); q.set_instance_shader_parameter(&"fx_c", tint); q.set_instance_shader_parameter(&"fx_p", Vector4(energy, grow, hold, tele)); return q
## Diegetic warning: the floor starts to glow through hairline cracks that spread for `time`, then die down quickly.
func telegraph(pos: Vector3, radius: float, time: float, color := Color(1.0, 0.42, 0.1)) -> void:
	pos = _onto(pos); var c := color; c.a = 0.25; _molten(pos, radius, 2.1, time + 0.5, time * 0.95, time, 1.0, randf() * TAU, randi() % 2, c)
	for i in int(radius * 5.0): var a := randf() * TAU; pool.ember.put(pos + Vector3(cos(a), 0.02, sin(a)) * radius * sqrt(randf()) * 0.85, Vector3(0, randf_range(0.2, 0.8), 0), randf() * time, randf_range(0.6, 1.2), 0.007, 0.6, 2.0, Color(1.0, 0.45, 0.12, 2.6), -0.5, 1.0, 0.12)
## Expanding shock front. Longer than 0.5 s = a gameplay ring: it then travels linearly from 0.8 m at radius/time m/s, exactly on the hit front, with a standing wall of fire and dust.
func shockwave(pos: Vector3, radius: float, time: float, color: Color) -> void:
	pos = _onto(pos); var lin := time > 0.5; var R := radius + 0.8; var q: MeshInstance3D = _proj.ring.take(now + time); q.position = pos; q.scale = Vector3(R * 2.0 + 1.5, 1.3, R * 2.0 + 1.5); q.set_instance_shader_parameter(&"fx_t", Vector4(now, time, randf() * 7.0, 1.0 if lin else 0.0)); q.set_instance_shader_parameter(&"fx_c", color); q.set_instance_shader_parameter(&"fx_p", Vector4(radius, 0.55 if lin else 0.70, 0.05 if lin else 0.11, 0.42 if lin else clampf(radius * 0.12, 0.16, 0.5)))
	if lin:
		var w: MeshInstance3D = _proj.wave.take(now + time); w.position = pos; w.set_instance_shader_parameter(&"fx_t", Vector4(now, time, randf() * 7.0, 0)); w.set_instance_shader_parameter(&"fx_c", color); w.set_instance_shader_parameter(&"fx_p", Vector4(radius, 0.8, 1.25, 2.5))
		var v := radius / time; var n := int(clampf(radius * 3.4, 16, 46))
		for i in n:
			var a := TAU * i / n * 2.0 + randf() * 0.3; var r := lerpf(1.2, radius * 0.96, float(i) / n); var dir := Vector3(cos(a), 0, sin(a)); pool.puff.put(pos + dir * r + Vector3.UP * 0.2, dir * v * 0.30 + Vector3.UP * 0.35, (r - 0.8) / v, randf_range(0.9, 1.7), 0.80, 2.4, randf_range(-0.4, 0.4), Color(0.085, 0.076, 0.072, 0.52), -0.10, 1.5, 0.0, 5814 + randi() % 14)
			pool.ember.put(pos + dir * r + Vector3.UP * 0.1, dir * v * 0.35 + Vector3.UP * randf_range(1.0, 2.6), (r - 0.8) / v, randf_range(0.6, 1.3), 0.011, 0.6, 3.0, Color(1.0, 0.42, 0.10, 4.0), 0.6, 1.6, 0.2)
	else:
		var n := int(clampf(8.0 + radius * 3.0, 12, 26)); var v := radius / maxf(time, 0.1)
		for i in n: var a := TAU * (i + randf() * 0.8) / n; var dir := Vector3(cos(a), 0, sin(a)); pool.puff.put(pos + dir * radius * randf_range(0.10, 0.32) + Vector3.UP * 0.12, dir * v * randf_range(0.5, 1.0) + Vector3.UP * randf_range(0.05, 0.3), 0.0, randf_range(0.7, 1.3), 0.30 + minf(radius, 6.0) * 0.095, 2.5, randf_range(-0.6, 0.6), Color(0.38, 0.355, 0.33, 0.42), -0.03, 3.2, 0.0, 5814 + randi() % 14)
func dust(pos: Vector3, amount: float, dir: Vector3) -> void: ## a low skirt that rolls outwards along the floor, a thin core that rises, grit that stays a moment
	var y := _onto(pos); var fl := y.y; var s := 0.55 + 0.45 * amount; var n := int(clampf(5.0 + amount * 6.0, 5, 20))
	for i in n:
		var a := TAU * (i + randf()) / n; var o := Vector3(cos(a), 0, sin(a)); pool.puff.put(y + o * randf_range(0.10, 0.45) * amount + Vector3.UP * 0.10 * s, (o * randf_range(1.3, 3.4) + dir * 0.8) * s + Vector3.UP * randf_range(0.05, 0.35), randf() * 0.03, randf_range(0.9, 1.7) * (0.8 + 0.2 * amount), randf_range(0.30, 0.46) * s, 2.7, randf_range(-0.6, 0.6), Color(0.40, 0.375, 0.35, 0.50), -0.03, 3.0, 0.0, 5814 + randi() % 14)
	for i in int(2.0 + amount * 1.5): pool.puff.put(y + Vector3(randfn(0, 0.12), 0.2, randfn(0, 0.12)) * s, dir * 0.6 + Vector3(randfn(0, 0.3), randf_range(0.7, 1.5), randfn(0, 0.3)) * s, 0.02, randf_range(0.8, 1.4), 0.34 * s, 2.2, 0.4, Color(0.36, 0.335, 0.31, 0.34), 0.05, 2.2, 0.0, 5820 + randi() % 8)
	for i in int(amount * 9.0): var a := randf() * TAU; pool.chip.put(y + Vector3.UP * 0.06, Vector3(cos(a) * randf_range(0.8, 3.2), randf_range(1.6, 4.4), sin(a) * randf_range(0.8, 3.2)) + dir, 0.0, randf_range(1.6, 3.6), randf_range(0.010, 0.034) * (0.8 + 0.2 * amount), 1.0, randf_range(-22, 22), Color(0.26, 0.25, 0.24), 13.0, 0.8, fl, 12 + randi() % 4)
	for i in int(amount * 5.0): pool.flake.put(y + Vector3(randf_range(-0.4, 0.4), 0.1, randf_range(-0.4, 0.4)) * amount, Vector3(randf_range(-1, 1), randf_range(0.6, 2.0), randf_range(-1, 1)), 0.0, randf_range(1.2, 2.4), randf_range(0.01, 0.022), 1.0, 5.0, Color(0.32, 0.31, 0.31, 0.0), 0.5, 1.5, 0.15, randi() % 8)
func footstep(pos: Vector3, surface: StringName, strength: float) -> void:
	if cam_dist(pos) > 26.0: return
	var fy := floor_y(pos, 1.2); var p := Vector3(pos.x, fy if fy > NOFLOOR else pos.y, pos.z)
	match surface:
		&"water":
			ripple(p, 0.55 + 0.55 * strength, 0.35 + 0.45 * strength); var n := int(3 + 7 * strength)
			for i in n: var a := randf() * TAU; var s := randf_range(0.25, 0.9) * (0.7 + 0.5 * strength); pool.drop.put(p + Vector3(cos(a), 0.2, sin(a)) * 0.10 * strength, Vector3(cos(a) * s, randf_range(0.8, 2.3) * (0.6 + 0.4 * strength), sin(a) * s), 0.0, randf_range(0.3, 0.55), randf_range(0.004, 0.009), 1.0, 0.03, Color(0.42, 0.48, 0.56, 0.75), 11.0, 0.4, p.y)
			if strength > 1.2: for i in 5: var a := randf() * TAU; pool.puff.put(p + Vector3(cos(a), 0.2, sin(a)) * 0.35, Vector3(cos(a) * 1.4, 0.8, sin(a) * 1.4), 0.0, 0.7, 0.3, 2.0, 0.4, Color(0.42, 0.46, 0.52, 0.22), 0.5, 3.0, 0.0, 3000 + randi() % 6)
		&"grass", &"dirt":
			for i in 1 + int(strength * 1.6): pool.puff.put(p + Vector3(randf_range(-0.05, 0.05), 0.05, randf_range(-0.05, 0.05)), Vector3(randf_range(-0.3, 0.3), 0.25, randf_range(-0.3, 0.3)), 0.0, randf_range(0.5, 0.9), 0.12 + 0.06 * strength, 2.5, 0.4, Color(0.30, 0.25, 0.20, 0.42 + 0.16 * strength), -0.05, 2.5, 0.0, 4005 + randi() % 6)
			for i in int(strength * 3.0): pool.chip.put(p + Vector3.UP * 0.04, Vector3(randf_range(-0.8, 0.8), randf_range(0.7, 1.9), randf_range(-0.8, 0.8)), 0.0, 0.7, randf_range(0.006, 0.013), 1.0, 15.0, Color(0.13, 0.11, 0.09), 11.0, 0.8, p.y, 12 + randi() % 4)
		_:
			for i in 1 + int(strength): pool.puff.put(p + Vector3.UP * 0.04, Vector3(randf_range(-0.35, 0.35), 0.15, randf_range(-0.35, 0.35)), 0.0, randf_range(0.5, 0.85), 0.10 + 0.06 * strength, 2.5, 0.4, Color(0.36, 0.34, 0.32, 0.24 + 0.14 * strength), -0.04, 2.6, 0.0, 4005 + randi() % 6)
func ripple(pos: Vector3, radius: float, strength: float) -> void:
	rippled.emit(pos, strength); var bw: Variant = Game.world.get("water") if is_instance_valid(Game.world) else null
	if bw is BlackWater and (bw as BlackWater).covers(pos): return # the mirror in the nave draws its own rings into the picture
	var q: MeshInstance3D = _proj.ripple.take(now + 1.1 + radius * 0.35); q.position = pos + Vector3.UP * 0.034; q.scale = Vector3(radius, 1, radius); q.set_instance_shader_parameter(&"fx_t", Vector4(now, 1.1 + radius * 0.35, 0, 0)); q.set_instance_shader_parameter(&"fx_p", Vector4(clampf(strength, 0.0, 1.4), 0, 0, 0))

# ================================================================ impacts
const HOT := Color(1.0, 0.44, 0.12); const BLOOD := Color(0.115, 0.0070, 0.0050)
## Blood that lands: a wet stain thrown along `d`, about where the drops come down. Fades after ~22 s; 14 at most.
func _spill(p: Vector3, d: Vector3, size: float, fl: float, tone := BLOOD) -> void:
	if fl <= NOFLOOR or p.y - fl > 2.6: return
	var h := Vector3(d.x, 0, d.z); h = h.normalized() if h.length() > 0.2 else Vector3(randfn(0, 1), 0, randfn(0, 1)).normalized(); h = h.rotated(Vector3.UP, randfn(0, 0.22)); var s := _stn[_sti]; _strec[_sti] = [now + 0.16 + 0.12 * (p.y - fl), 22.0]; _sti = (_sti + 1) % _stn.size()
	s.size = Vector3(size, 0.5, size); s.global_transform = Transform3D(Basis(h, Vector3.UP, h.cross(Vector3.UP)), Vector3(p.x, fl, p.z) + h * (0.18 + size * 0.34)); var b := tone / maxf(BLOOD.r, 0.001); s.modulate = Color(clampf(b.r, 0.2, 1.0), clampf(b.r, 0.2, 1.0), clampf(b.r, 0.2, 1.0), 0.0); s.visible = false
func _cone(axis: Vector3, spread: float) -> Vector3: return (axis + Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)) * spread).normalized()
func sparks(p: Vector3, axis: Vector3, n: int, speed: float, spread: float, color := HOT, energy := 9.0, size := 1.0) -> void:
	var fl := floor_y(p)
	for i in n:
		var u := randf(); var v := _cone(axis, spread) * speed * lerpf(0.18, 1.15, u * u); var big := randf() < 0.16; pool.spark.put(p, v, randf() * 0.012, randf_range(0.45, 1.0) if big else randf_range(0.10, 0.42), (0.0036 if big else 0.0021) * size, 0.5, randf_range(0.026, 0.050), Color(color.r, color.g, color.b, energy * randf_range(0.6, 1.5)), 12.0, 1.7, fl)
func _blood(p: Vector3, d: Vector3, n: Vector3, k: float, fl: float, tone := BLOOD) -> void:
	p += n * 0.05; var ax := (d + n * 0.35 + Vector3.UP * 0.20).normalized(); var back := (d * 0.35 + n * 1.0 + Vector3.UP * 0.30).normalized(); var s := 0.72 + 0.28 * k
	pool.splat.put(p + n * 0.04, d * 0.5, 0.0, 0.20, 0.24 * s, 1.0, 0.0, Color(tone.r, tone.g, tone.b, 0.95), 0.0, 2.0, 0.0, 8 + randi() % 4) # burst on the wound, then two or three jets that arc and fall apart
	for i in int(2.2 + 0.8 * k): pool.splat.put(p, _cone(ax if i % 3 != 1 else back, 0.13) * (1.5 + 0.7 * k), i * 0.018, randf_range(0.34, 0.52), 0.36 * s * randf_range(0.8, 1.25), 1.05, 0.5, Color(tone.r, tone.g, tone.b, 0.98), 4.5, 2.6, 1.0, randi() % 8)
	for i in int(26 * k): pool.drop.put(p, _cone(ax if randf() < 0.65 else back, 0.30) * randf_range(1.6, 6.4) * (0.75 + 0.25 * k), randf() * 0.04, randf_range(0.35, 0.85), randf_range(0.0022, 0.0075), 0.7, 0.016, Color(tone.r * 0.8, tone.g * 0.8, tone.b * 0.8, 0.98), 11.0, 1.1, fl)
	for i in int(1.4 + k * 0.6): pool.puff.put(p + d * 0.08, _cone(ax, 0.30) * randf_range(0.8, 1.6), 0.0, randf_range(0.35, 0.6), 0.17 * (0.75 + 0.25 * k), 2.2, 0.8, Color(tone.r * 1.1 + 0.012, tone.g * 1.4 + 0.010, tone.b * 1.4 + 0.010, 0.38), 0.6, 3.0, 0.0, 5020 + randi() % 8) # fine mist
	for i in int(5 * k): pool.flake.put(p, _cone(ax, 0.55) * randf_range(0.6, 3.0), 0.0, randf_range(0.9, 2.0), randf_range(0.006, 0.014), 1.0, 7.0, Color(0.10, 0.075, 0.07, 0.0), 0.8, 2.2, 0.12, randi() % 8)
	if k > 0.5: _spill(p, d, randf_range(0.85, 1.15) * (0.75 + 0.35 * k), fl, tone)
func _chips(p: Vector3, d: Vector3, n: int, kind: int, tone: Color, fl: float, sz := 1.0) -> void:
	for i in n: pool.chip.put(p, _cone(d + Vector3.UP * 0.45, 0.42) * randf_range(1.6, 4.8), 0.0, randf_range(0.9, 1.9), randf_range(0.014, 0.036) * sz, 1.0, randf_range(-26, 26), tone * randf_range(0.7, 1.15), 12.5, 0.7, fl, kind + randi() % 4)
func _star(p: Vector3, size: float, e: float, c := Color(1.0, 0.80, 0.52)) -> void:
	pool.glint.put(p, Vector3.ZERO, 0.0, 0.11, size, 1.25, 0.0, Color(c.r, c.g, c.b, e), 0, 0, 0, 1); pool.glint.put(p, Vector3.ZERO, 0.0, 0.16, size * 1.5, 1.3, 0.0, Color(c.r, c.g * 0.72, c.b * 0.45, e * 0.10), 0, 0, 0, 0)
## result: HitInfo.Result ; surface: flesh bone armour stone ghost wood
func impact(info: HitInfo, result: int, surface: StringName) -> void:
	var p := info.point; var n := info.normal.normalized() if info.normal.length() > 0.1 else Vector3.UP; var d := info.dir.normalized() if info.dir.length() > 0.1 else -n; var k := 1.0; var fl := floor_y(p)
	if info.heavy: k = 1.6
	if info.crit: k = 2.6
	match result:
		HitInfo.Result.HIT:
			match surface:
				&"bone":
					_chips(p + n * 0.06, (d + n * 0.7).normalized(), int(20 * k), 8, Color(0.52, 0.43, 0.31), fl, 1.25); _chips(p + n * 0.06, (d + n * 0.4).normalized(), int(14 * k), 8, Color(0.42, 0.345, 0.25), fl, 0.5); sparks(p, (d + n * 0.5).normalized(), int(9 * k), 6.0, 0.4, HOT, 6.0, 0.9); _star(p + n * 0.04, 0.15 * k, 1.1)
					for i in 2 + int(k): pool.puff.put(p + n * 0.05, _cone((d + n * 0.5).normalized(), 0.28) * randf_range(1.6, 3.0), 0.0, randf_range(0.30, 0.50), 0.14 * (0.8 + 0.2 * k), 2.4, 0.8, Color(0.30, 0.27, 0.23, 0.22), 0.2, 4.5, 0.0, 5020 + randi() % 8)
					for i in int(10 * k): pool.flake.put(p, _cone(d, 0.5) * randf_range(0.8, 3.4), 0.0, randf_range(0.8, 1.8), randf_range(0.006, 0.015), 1.0, 7.0, Color(0.34, 0.30, 0.25, 0.0), 1.2, 2.2, 0.12, randi() % 8)
				&"armour": sparks(p, (d * 0.35 + n + Vector3.UP * 0.25).normalized(), int(20 * k), 7.5, 0.42, HOT, 9.0); _star(p, 0.24 * k, 2.2); _blood(p, d, n, k * 0.55, fl)
				&"ghost": for i in int(12 * k): pool.ember.put(p, _cone(d, 0.6) * randf_range(0.8, 3.5), 0.0, randf_range(0.5, 1.1), 0.007, 0.5, 2.0, Color(0.72, 0.50, 1.0, 3.0) if i % 3 else Color(1.0, 0.75, 0.42, 3.0), -0.4, 2.4, 0.16); 
				&"stone": _chips(p, n, int(7 * k), 12, Color(0.30, 0.29, 0.28), fl); sparks(p, (d.bounce(n) + n * 0.4).normalized(), int(12 * k), 6.5, 0.35)
				&"wood": _chips(p, d, int(7 * k), 8, Color(0.20, 0.13, 0.08), fl)
				_: _blood(p, d, n, k, fl)
			if surface == &"ghost": _blood(p, d, n, k * 0.55, fl, Color(0.03, 0.026, 0.038)); _light(p + n * 0.25, Color(0.62, 0.42, 1.0), 2.4 * k, 3.4, 0.26); sparks(p, (d + Vector3.UP * 0.25).normalized(), int(16 * k), 6.0, 0.42, Color(0.55, 0.34, 1.0), 2.0, 1.1); _wisps(p, d, int(3 + 2 * k), k)
			else: _light(p + n * 0.22, Color(1.0, 0.62, 0.34), (0.35 if surface == &"flesh" else 0.7) * k, 2.2 + k * 0.8, 0.10)
			if info.kind == &"fire" or info.kind == &"blast" or info.burn > 0.4: _burst(p, d, 0.55 * k)
			elif info.kind == &"spectral": for i in 10: pool.ember.put(p, _cone(d, 0.5) * randf_range(1.0, 4.0), 0.0, 0.7, 0.010, 0.5, 2.0, Color(0.62, 0.42, 1.0, 3.6), 0.0, 2.6, 0.1)
			if info.crit:
				if surface == &"bone": # nothing to bleed: ribs splinter and a hundred years of dust come out of the back
					for i in 34: var u := randf() * 0.26; pool.chip.put(p, _cone((d + Vector3.UP * (0.45 + u * 1.3)).normalized(), 0.24) * randf_range(2.4, 7.0), u, randf_range(0.9, 1.9), randf_range(0.016, 0.046), 1.0, randf_range(-26, 26), Color(0.52, 0.43, 0.31) * randf_range(0.7, 1.15), 12.0, 0.7, fl, 8 + randi() % 4)
					for i in 9: var u := i * 0.03; pool.puff.put(p + d * 0.1, _cone((d + Vector3.UP * (0.3 + u)).normalized(), 0.22) * randf_range(1.8, 4.2), u, randf_range(0.45, 0.85), 0.24 * randf_range(0.7, 1.2), 2.6, 0.8, Color(0.33, 0.29, 0.24, 0.34), 0.3, 3.6, 0.0, 5020 + randi() % 8)
				else:
					var tone := Color(0.03, 0.026, 0.038) if surface == &"ghost" else BLOOD
					for i in 7: var u := i * 0.035; var ax := (d * (1.0 - u * 1.4) + Vector3.UP * (0.35 + u * 1.6)).normalized(); pool.splat.put(p, _cone(ax, 0.16) * (3.0 - u * 3.0), u, 0.46, 0.50 * randf_range(0.7, 1.15), 1.0, 0.4, Color(tone.r, tone.g, tone.b, 0.94), 5.0, 2.6, 1.0, randi() % 8)
					for i in 46: var u := randf() * 0.30; pool.drop.put(p, _cone((d + Vector3.UP * (0.5 + u * 1.5)).normalized(), 0.20) * randf_range(2.0, 7.5), u, randf_range(0.45, 1.0), randf_range(0.003, 0.011), 0.8, 0.018, Color(tone.r, tone.g, tone.b, 1.0), 11.0, 0.9, fl)
					_spill(p, d.rotated(Vector3.UP, 0.7), 1.3, fl, tone); _spill(p, d.rotated(Vector3.UP, -0.8), 1.1, fl, tone)
				pool.glint.put(p, Vector3.ZERO, 0.0, 0.20, 0.55, 1.6, 0.0, Color(1.0, 0.34, 0.12, 0.9), 0, 0, 0, 4); pool.glint.put(p, Vector3.ZERO, 0.0, 0.24, 0.9, 1.3, 0.0, Color(1.0, 0.34, 0.12, 0.55), 0, 0, 0, 0); _star(p, 0.45, 2.4, Color(1.0, 0.6, 0.35)); _light(p, Color(1.0, 0.42, 0.18), 5.0, 6.0, 0.3); screen(&"radial", 0.45, 0.30)
		HitInfo.Result.BLOCKED:
			var r := (d.bounce(n) + n * 0.6 + Vector3.UP * 0.15).normalized(); var wood := surface == &"wood"; sparks(p, r, int((10 if wood else 48) * k), 9.5, 0.34, HOT, 9.0 if not wood else 5.0); _star(p, (0.20 if wood else 0.36) * k, 2.4); _light(p + n * 0.15, Color(1.0, 0.66, 0.34), 2.0 * k, 4.0, 0.12)
			pool.puff.put(p, r * 1.2, 0.0, 0.45, 0.12, 2.6, 0.5, Color(0.36, 0.34, 0.32, 0.16), 0.0, 3.0, 0.0, 5020)
			if wood: _chips(p, r, int(6 * k), 8, Color(0.17, 0.11, 0.07), fl, 0.9)
		HitInfo.Result.PARRIED:
			var r := (n + Vector3.UP * 0.35).normalized(); sparks(p, r, 110, 10.5, 0.60, Color(1.0, 0.50, 0.16), 11.0, 1.15); sparks(p, r.cross(d).normalized(), 24, 14.0, 0.12, Color(1.0, 0.60, 0.24), 13.0); sparks(p, -r.cross(d).normalized(), 24, 14.0, 0.12, Color(1.0, 0.60, 0.24), 13.0)
			_star(p, 0.66, 4.8, Color(1.0, 0.80, 0.52)); pool.glint.put(p, Vector3.ZERO, 0.0, 0.20, 0.62, 1.7, 0.0, Color(1.0, 0.62, 0.28, 2.0), 0, 0, 0, 4); pool.glint.put(p, Vector3.ZERO, 0.03, 0.24, 0.40, 2.2, 0.0, Color(1.0, 0.50, 0.18, 1.2), 0, 0, 0, 4); pool.glint.put(p, Vector3.ZERO, 0.0, 0.12, 0.95, 1.2, randf_range(-0.12, 0.12), Color(1.0, 0.74, 0.44, 0.8), 0, 0, 0, 3)
			for i in 8: pool.ember.put(p, _cone(r, 0.7) * randf_range(0.8, 2.6), 0.02, randf_range(0.7, 1.4), 0.009, 0.5, 3.0, Color(1.0, 0.62, 0.25, 4.0), 0.2, 1.8, 0.15)
			_light(p, Color(1.0, 0.82, 0.58), 6.0, 7.0, 0.20); screen(&"chroma", 0.55, 0.22)
		HitInfo.Result.GUARD_BROKEN:
			sparks(p, n, int(44 * k), 9.0, 0.7, Color(1.0, 0.36, 0.09), 10.0, 1.2); _star(p, 0.46, 3.2, Color(1.0, 0.52, 0.22)); pool.glint.put(p, Vector3.ZERO, 0.0, 0.24, 0.55, 1.8, 0.0, Color(1.0, 0.36, 0.10, 1.5), 0, 0, 0, 4); _light(p, Color(1.0, 0.5, 0.2), 4.5, 6.0, 0.22); _chips(p, n, 8, 12, Color(0.18, 0.17, 0.17), fl, 0.8); screen(&"chroma", 0.8, 0.35)
			for i in 3: pool.puff.put(p, _cone(n, 0.7) * randf_range(1.6, 3.2), 0.0, randf_range(0.35, 0.6), 0.18, 2.6, 0.7, Color(0.30, 0.28, 0.26, 0.16), 0.0, 4.0, 0.0, 5020 + randi() % 6)
## Blade meets architecture: sparks, stone dust, a gouge that glows for half a second.
func world_clash(pos: Vector3, normal: Vector3, dir: Vector3, heavy: bool) -> void:
	var k := 1.7 if heavy else 1.0; var r := (dir.bounce(normal) + normal * 0.5).normalized(); var fl := floor_y(pos); sparks(pos + normal * 0.02, r, int(20 * k), 8.5, 0.34, HOT, 9.0); _star(pos + normal * 0.03, 0.24 * k, 2.2); _chips(pos + normal * 0.03, normal, int(5 * k), 12, Color(0.32, 0.31, 0.30), fl, 0.75); _light(pos + normal * 0.15, Color(1.0, 0.68, 0.36), 1.8 * k, 3.6, 0.12)
	for i in int(3 * k): pool.puff.put(pos + normal * 0.05, (normal * 0.7 + _cone(r, 0.5)) * randf_range(0.5, 1.5), 0.0, randf_range(0.6, 1.1), 0.11 * k, 2.8, 0.9, Color(0.38, 0.36, 0.34, 0.20), 0.10, 2.8, 0.0, 4006 + randi() % 8)
	var t := dir.slide(normal); if t.length() < 0.05: t = normal.cross(Vector3.FORWARD if absf(normal.z) < 0.9 else Vector3.RIGHT)
	t = t.normalized(); var s := _scr[_si]; _srec[_si] = [now, 14.0]; _si = (_si + 1) % _scr.size(); s.size = Vector3(0.46 * k, 0.16, 0.11 * k); s.global_transform = Transform3D(Basis(t, normal, t.cross(normal)).orthonormalized(), pos); s.modulate = Color.WHITE; s.visible = true
func embers(pos: Vector3, amount: int, spread: float, color: Color) -> void:
	for i in amount: var o := Vector3(randfn(0, 0.45), randfn(0, 0.45), randfn(0, 0.45)) * spread; pool.ember.put(pos + o, o * randf_range(0.6, 2.2) + Vector3.UP * randf_range(0.2, 1.3), randf() * 0.10, randf_range(0.8, 2.3), randf_range(0.0065, 0.014), 0.6, randf_range(-4, 4), Color(color.r, color.g, color.b, randf_range(2.2, 5.0)), -0.45, 1.3, randf_range(0.10, 0.26))
func _burst(p: Vector3, d: Vector3, k: float) -> void: ## small fire blossom
	for i in int(7 * k + 3): pool.lick.put(p + _cone(d, 1.0) * 0.12 * k, _cone(d + Vector3.UP * 0.5, 0.5) * randf_range(0.8, 2.8) * k, randf() * 0.05, randf_range(0.28, 0.5), randf_range(0.20, 0.36) * k, 1.5, 1.6, Color(1, 1, 1, 3.2), -3.0, 2.5, 0.10, randi() % 8)
	for i in int(2 * k + 1): pool.roll.put(p, _cone(d, 0.5) * 0.9 * k, 0.03, 0.9, 0.34 * k, 2.0, 0.4, Color(0.13, 0.115, 0.11, 0.55), -0.5, 2.0, 0.8, 3804)
	embers(p, int(9 * k), 0.25 * k, Color(1.0, 0.5, 0.15)); _light(p, Color(1.0, 0.45, 0.15), 3.2 * k, 4.5, 0.28)

# ================================================================ fire & magic
## Fireball with rolling smoke, sparks, molten crater. scale 1 = about 3 m across.
func explosion(pos: Vector3, scale := 1.0) -> void:
	var g := _onto(pos); var s := scale
	var nr := 6 if s > 1.3 else 9 # big ones fill the screen: fewer, denser balls
	for i in nr: var a := TAU * i / nr + randf(); var o := Vector3(cos(a), 0, sin(a)); pool.roll.put(g + (o * randf_range(0.1, 0.6) + Vector3.UP * randf_range(0.25, 0.9)) * s, (o * randf_range(0.8, 2.6) + Vector3.UP * randf_range(1.2, 4.2)) * s, 0.03 + randf() * 0.10, randf_range(1.3, 2.5), randf_range(0.62, 1.0) * s, 2.1, randf_range(-0.35, 0.35), Color(0.052, 0.045, 0.042, 0.66), -0.7, 2.0, randf_range(0.7, 1.1), 5806 + randi() % 8)
	for i in 8: var a := TAU * i / 8.0 + randf() * 0.6; var o := Vector3(cos(a), 0, sin(a)); pool.lick.put(g + (o * 0.35 + Vector3.UP * randf_range(0.2, 0.7)) * s, (o * randf_range(1.0, 2.6) + Vector3.UP * randf_range(1.0, 3.6)) * s, randf() * 0.05, randf_range(0.45, 0.75), randf_range(0.85, 1.25) * s, 1.5, 0.9, Color(1, 1, 1, 3.0), -2.0, 2.4, 0.14, randi() % 8) # body of the fireball
	for i in int(34 * minf(s, 1.2)): pool.lick.put(g + Vector3.UP * 0.2, _cone(Vector3.UP, 0.75) * randf_range(2.5, 8.5) * s, randf() * 0.12, randf_range(0.35, 0.85), randf_range(0.28, 0.62) * s, 1.6, 2.0, Color(1, 1, 1, 3.2), -2.0, 2.6, 0.14, randi() % 8)
	sparks(g + Vector3.UP * 0.2, Vector3.UP, int(60 * s), 13.0, 0.75, HOT, 9.0, 1.5); embers(g + Vector3.UP * 0.6, int(50 * s), 1.1 * s, Color(1.0, 0.40, 0.10)); _chips(g + Vector3.UP * 0.1, Vector3.UP, int(22 * s), 12, Color(0.20, 0.19, 0.18), g.y, 2.4)
	pool.glint.put(g + Vector3.UP * 0.5 * s, Vector3.ZERO, 0.0, 0.16, 1.3 * s, 1.3, 0.0, Color(1.0, 0.55, 0.22, 1.3), 0, 0, 0, 0); pool.glint.put(g + Vector3.UP * 0.5 * s, Vector3.ZERO, 0.0, 0.22, 1.5 * s, 1.7, 0.0, Color(1.0, 0.48, 0.16, 1.2), 0, 0, 0, 4); _light(g + Vector3.UP * 1.0 * s, Color(1.0, 0.54, 0.20), 13.0, 15.0 * s, 0.85); shockwave(g, 4.6 * s, 0.45, Color(1.0, 0.45, 0.14)); screen(&"radial", 0.55, 0.4)
func meteor(pos: Vector3) -> void: explosion(pos, 1.7); crack(pos, 4.2, 1.1, 12.0)
## One pillar of fire bursting from the ground (glowing crack first is fissure_line / telegraph).
func eruption(pos: Vector3, scale := 1.0) -> void:
	var g := _onto(pos); var s := scale; var cd := cam_dist(g); var q := minf(clampf(9.0 / maxf(cd, 0.1), 0.4, 1.0), clampf(cd / 6.0, 0.35, 1.0)); var na := maxi(4, int(9 * q)); var nb := int(15 * q) # far pillars need fewer sheets, those next to the camera would fill the screen
	for i in na: var u := i / float(na); pool.lick.put(g + Vector3(randfn(0, 0.10), 0.10 + 0.25 * randf(), randfn(0, 0.10)) * s, Vector3(randfn(0, 0.25), randf_range(3.2, 6.2), randfn(0, 0.25)) * s, u * 0.30, randf_range(0.42, 0.66), randf_range(0.75, 1.10) * s, 1.25, 0.35, Color(1, 1, 1, lerpf(3.0, 2.2, u)), -1.0, 3.4, 0.24, randi() % 8) # the jet: tall overlapping sheets
	for i in nb: var u := i / float(nb); pool.lick.put(g + Vector3(randfn(0, 0.16), 0.05, randfn(0, 0.16)) * s, Vector3(randfn(0, 0.7), lerpf(randf_range(6.0, 12.5), randf_range(1.0, 3.5), u), randfn(0, 0.7)) * s, u * 0.44, randf_range(0.32, 0.66), lerpf(randf_range(0.40, 0.70), randf_range(0.30, 0.46), u) * s, 1.4, 0.7, Color(1, 1, 1, lerpf(3.0, 2.0, u)), -1.5, 3.2, 0.18, randi() % 8)
	if cd > 3.5 and cd < 14.0: pool.puff.put(g + Vector3(randfn(0, 0.12), 1.1, randfn(0, 0.12)) * s, Vector3(randfn(0, 0.4), randf_range(2.0, 3.4), randfn(0, 0.4)) * s, 0.20, randf_range(1.0, 1.7), 0.50 * s, 3.0, randf_range(-0.4, 0.4), Color(0.050, 0.044, 0.042, 0.36), -0.5, 2.0, 0.0, 5822 + randi() % 12)
	sparks(g + Vector3.UP * 0.1, Vector3.UP, 12, 9.5, 0.30, HOT, 9.0, 1.2); embers(g + Vector3.UP * 0.8, 9, 0.6 * s, Color(1.0, 0.42, 0.10)); _chips(g, Vector3.UP, 6, 12, Color(0.18, 0.17, 0.16), g.y, 1.8); _light(g + Vector3.UP * 0.9, Color(1.0, 0.50, 0.17), 5.0, 6.0, 0.5)
## Glowing fissure racing from `from` along `dir`; erupts (white-hot) `delay` seconds later, then cools for ~3 s. Pair with eruption() per step.
func fissure_line(from: Vector3, dir: Vector3, length: float, delay: float) -> void:
	dir = dir.slide(Vector3.UP).normalized(); var g := _onto(from); var q: MeshInstance3D = _proj.line.take(now + delay + 4.0); q.transform = Transform3D(Basis(Vector3.UP.cross(dir) * 2.4, Vector3.UP * 1.0, dir * length), g + dir * length * 0.5); q.set_instance_shader_parameter(&"fx_t", Vector4(now, delay + 4.0, randf(), delay)); q.set_instance_shader_parameter(&"fx_p", Vector4(5.0, delay * 0.55, length, 2.4))
	for i in int(length * 3.0): var u := randf(); pool.ember.put(g + dir * length * u + Vector3(randfn(0, 0.12), 0.03, randfn(0, 0.12)), Vector3(0, randf_range(0.3, 1.2), 0), delay * (0.55 * u + randf() * 0.4), randf_range(0.5, 1.1), 0.008, 0.6, 2.0, Color(1.0, 0.45, 0.12, 3.2), -0.6, 1.0, 0.10)
	_light(g + dir * length * 0.4 + Vector3.UP * 0.3, Color(1.0, 0.38, 0.10), 1.6, length * 0.6, delay * 2.0)
## Full line in one call: cracks, wait, marching pillars.
func fissure(from: Vector3, dir: Vector3, length: float, delay := 0.75, spacing := 1.5, step := 0.045) -> void:
	dir = dir.slide(Vector3.UP).normalized(); fissure_line(from, dir, length, delay)
	for i in int(length / spacing): after(delay + i * step, eruption.bind(from + dir * (1.4 + i * spacing), 1.0))
func nova(pos: Vector3, radius := 5.0) -> void:
	var q: MeshInstance3D = _proj.nova.take(now + 0.75); q.position = pos; q.custom_aabb = AABB(Vector3.ONE * -radius, Vector3.ONE * radius * 2.0); q.set_instance_shader_parameter(&"fx_t", Vector4(now, 0.75, randf(), 0)); q.set_instance_shader_parameter(&"fx_p", Vector4(radius, 3.6, 0, 0)); _light(pos, Color(1.0, 0.45, 0.15), 11.0, radius * 3.2, 0.6); pool.glint.put(pos, Vector3.ZERO, 0.0, 0.22, 1.3, 1.5, 0.0, Color(1.0, 0.50, 0.18, 1.5), 0, 0, 0, 0); pool.glint.put(pos, Vector3.ZERO, 0.0, 0.26, 1.6, 1.8, 0.0, Color(1.0, 0.45, 0.14, 1.2), 0, 0, 0, 4)
	for i in 52: var v := _cone(Vector3.UP * 0.1, 1.0); pool.lick.put(pos + v * 0.6, v * radius * randf_range(1.3, 2.6), randf() * 0.05, randf_range(0.35, 0.75), randf_range(0.40, 0.85), 1.6, 0.8, Color(1, 1, 1, 3.0), -1.5, 2.6, 0.16, randi() % 8)
	for i in 9: var a := TAU * i / 9.0 + randf() * 0.5; var o := Vector3(cos(a), randf_range(-0.15, 0.5), sin(a)); pool.puff.put(pos + o * 0.8, o * radius * randf_range(1.2, 1.9), 0.10, randf_range(0.9, 1.5), 0.60, 2.8, 0.4, Color(0.060, 0.052, 0.049, 0.36), -0.4, 2.4, 0.0, 5822 + randi() % 12)
	embers(pos, 40, 1.8, Color(1.0, 0.5, 0.15)); screen(&"radial", 0.6, 0.45)
func bolt_impact(pos: Vector3, normal: Vector3) -> void: ## ash bolt of the Cantor
	for i in 5: pool.roll.put(pos + normal * 0.08, (normal + _cone(normal, 0.8)) * randf_range(0.3, 1.0), 0.0, randf_range(0.7, 1.1), 0.24, 2.1, 0.6, Color(0.075, 0.07, 0.085, 0.8), 0.0, 2.6, 0.35, 3806)
	for i in 16: pool.ember.put(pos, _cone(normal, 0.75) * randf_range(1.0, 4.5), 0.0, randf_range(0.4, 0.9), 0.009, 0.5, 3.0, Color(0.70, 0.45, 1.0, 3.6) if i % 3 else Color(1.0, 0.66, 0.32, 4.0), 1.5, 2.2, 0.12)
	for i in 14: pool.flake.put(pos, _cone(normal, 0.8) * randf_range(0.6, 3.0), 0.0, randf_range(0.9, 1.9), 0.016, 1.0, 6.0, Color(0.14, 0.13, 0.15, 0.6), 0.6, 2.0, 0.15, randi() % 8)
	_star(pos + normal * 0.05, 0.42, 2.0, Color(0.82, 0.62, 1.0)); _light(pos + normal * 0.2, Color(0.72, 0.52, 1.0), 3.0, 4.5, 0.28)
## Threads of ash drawn from `from` into `to` (any Node3D; a Combatant is met at the chest).
var _orbs: Array = []
func ash_orbs(from: Vector3, to: Node3D, n := 10, color := Color(1.0, 0.70, 0.36)) -> void:
	var q: MeshInstance3D = _proj.orb.take(now + 1.35); q.set_instance_shader_parameter(&"fx_t", Vector4(now, 1.35, randf() * 20.0, clampi(n, 1, 28))); q.set_instance_shader_parameter(&"fx_c", color); q.set_instance_shader_parameter(&"fx_a", Vector4(from.x, from.y, from.z, 0)); _orbs.append([q, to, now + 1.35, from]); _aim_orb(_orbs[-1]); embers(from, 10, 0.4, color); after(1.0, _orb_in.bind(weakref(to), color))
func _aim_orb(o: Array) -> void:
	if is_instance_valid(o[1]) and (o[1] as Node3D).is_inside_tree(): var p := _chest(o[1]); (o[0] as MeshInstance3D).set_instance_shader_parameter(&"fx_b", Vector4(p.x, p.y, p.z, 0))
func _tick_orbs() -> void:
	for k in range(_orbs.size() - 1, -1, -1):
		if now > _orbs[k][2]: _orbs.remove_at(k)
		else: _aim_orb(_orbs[k])
func _chest(n: Node3D) -> Vector3:
	var r: Variant = n if n is ActorRig else n.get("rig"); return (r as ActorRig).bone_pos(&"spine_03") if r is ActorRig and (r as ActorRig).ready_ok else n.global_position + Vector3.UP * 1.2
func _orb_in(w: WeakRef, color: Color) -> void:
	var n: Node3D = w.get_ref()
	if n and n.is_inside_tree(): _light(_chest(n), color, 1.3, 3.0, 0.5); embers(_chest(n), 6, 0.25, color); var r: Variant = n.get("rig"); if r is ActorRig: rim(r, color, 0.55, 0.6)
## Flask: warmth climbs the body, embers spiral up, edges glow.
func heal(target: Node3D) -> void:
	var c := Color(1.0, 0.60, 0.22); var p := target.global_position; var r: Variant = target if target is ActorRig else target.get("rig")
	if r is ActorRig: rim(r, c, 0.9, 1.3)
	for i in 34: var a := i * 0.75; var rr := randf_range(0.28, 0.55); pool.ember.put(p + Vector3(cos(a) * rr, randf_range(0.0, 1.0), sin(a) * rr), Vector3(-sin(a), 1.1, cos(a)) * randf_range(0.5, 1.1), i * 0.022, randf_range(0.7, 1.4), randf_range(0.007, 0.012), 0.6, 2.0, Color(c.r, c.g, c.b, 4.0), -0.6, 0.9, 0.06)
	column(p, 0.62, 2.1, 1.3, c, 0.55, 1.0); _light(p + Vector3.UP * 1.1, c, 1.6, 4.0, 1.1); screen(&"heal", 0.5, 1.0)
func _wisps(p: Vector3, d: Vector3, n: int, k: float) -> void: ## a soul bleeding out of a robe: dark violet shreds that are lit by the hit light and drift up
	for i in n: pool.puff.put(p + _cone(d, 1.0) * 0.06, _cone((d + Vector3.UP * 0.5).normalized(), 0.45) * randf_range(0.8, 2.2), randf() * 0.05, randf_range(0.7, 1.3), randf_range(0.16, 0.26) * sqrt(k), 2.4, randf_range(-0.6, 0.6), Color(0.34, 0.24, 0.52, 0.55), -0.5, 2.8, 0.0, 5814 + randi() % 14)
func level_up(target: Node3D) -> void:
	var c := Color(1.0, 0.66, 0.28); var p := _onto(target.global_position); var r: Variant = target if target is ActorRig else target.get("rig")
	if r is ActorRig: rim(r, c, 1.5, 2.2)
	column(p, 0.62, 8.5, 2.4, c, 1.7, 0.35); column(p, 1.15, 3.6, 2.0, Color(1.0, 0.5, 0.16), 1.0, 0.8); _molten(p, 1.5, 2.0, 2.6, 0.35, 0.6, 0.0, randf() * TAU, randi() % 2, Color(1.0, 0.62, 0.25, 0.5)); shockwave(p, 3.4, 0.45, c); _light(p + Vector3.UP * 1.3, c, 6.0, 8.0, 2.2); pool.glint.put(p + Vector3.UP * 1.1, Vector3.ZERO, 0.0, 0.42, 1.15, 1.5, 0.0, Color(1.0, 0.50, 0.17, 0.55), 0, 0, 0, 0)
	for i in 70: var a := randf() * TAU; var rr := randf_range(0.3, 1.3); pool.ember.put(p + Vector3(cos(a) * rr, 0.05, sin(a) * rr), Vector3(-sin(a) * 0.5, randf_range(1.0, 2.8), cos(a) * 0.5), randf() * 1.3, randf_range(0.9, 1.9), randf_range(0.007, 0.015), 0.6, 2.0, Color(c.r, c.g, c.b, 4.5), -0.5, 0.7, 0.12)
func column(pos: Vector3, radius: float, height: float, time: float, color: Color, energy: float, wisps := 0.0) -> void: ## rising light; wisps 0 = fine streaks .. 1 = soft smoke-like veils
	var q: MeshInstance3D = _proj.column.take(now + time); q.position = pos; q.scale = Vector3(radius, height, radius); q.set_instance_shader_parameter(&"fx_t", Vector4(now, time, randf(), 0)); q.set_instance_shader_parameter(&"fx_c", color); q.set_instance_shader_parameter(&"fx_p", Vector4(energy, 1.0, 1.0, wisps))

# ---------------------------------------------------------------- persistent nodes (add them where you want, queue_free() or stop() to end)
func trail(node: Node3D, base: Vector3, tip: Vector3, style: StringName) -> Node: ## start() / stop(); style: steel great katana ember boss boss2 spectral
	var t := TrailFx.new(); t.V = self; t.node = node; t.a = base; t.b = tip; t.setup(style); add_child(t); trails.append(t); return t
func ignite(node: Node3D, base: Vector3, tip: Vector3, style: StringName) -> Node3D: ## flames along a blade; stop() lets them die, queue_free() cuts them
	var f := Fx.Blade.new(); f.V = self; f.a = base; f.b = tip; f.style = style; node.add_child(f); return f
func fire(scale := 1.0, light := true, smoke := true) -> Node3D: var f := Fx.Fire.new(); f.V = self; f.size = scale; f.with_light = light; f.with_smoke = smoke; return f
func smoke(scale := 1.0, tint := Color(0.16, 0.15, 0.15, 0.4)) -> Node3D: var f := Fx.Plume.new(); f.V = self; f.size = scale; f.tint = tint; return f
func ember_field(size := Vector3(14, 3, 14), rate := 10.0, color := Color(1.0, 0.5, 0.16)) -> Node3D: var f := Fx.Embers.new(); f.V = self; f.size = size; f.rate_ = rate; f.color = color; return f
func fog_wall(size := Vector2(4.0, 5.0)) -> Node3D: var f := Fx.FogWall.new(); f.V = self; f.size = size; return f
func ash_stain(color := Color(1.0, 0.48, 0.14)) -> Node3D: var f := Fx.Stain.new(); f.V = self; f.color = color; return f
func item_glow(color := Color(1.0, 0.82, 0.55)) -> Node3D: var f := Fx.Glow.new(); f.V = self; f.color = color; return f
func spectral_sword(length := 1.3) -> Node3D: var f := Fx.Spectral.new(); f.V = self; f.length = length; return f
func crescent(width := 3.0) -> Node3D: var f := Fx.Crescent.new(); f.V = self; f.width = width; return f
func feather(length := 0.7) -> Node3D: var f := Fx.Feather.new(); f.V = self; f.length = length; return f
func ash_bolt(scale := 1.0) -> Node3D: var f := Fx.Bolt.new(); f.V = self; f.size = scale; return f
## rock: a cracked burning boulder in the middle; always left out when `node` is a character
func meteor_trail(node: Node3D, scale := 1.0, rock := true) -> Node3D: var f := Fx.Meteor.new(); f.V = self; f.size = scale; f.rock = rock and not (node is ActorRig or node is CharacterBody3D); node.add_child(f); return f
func fire_ring(radius := 21.0, height := 1.7) -> Node3D: var f := Fx.FireRing.new(); f.V = self; f.radius = radius; f.height = height; return f
func haze(size := Vector2(1.4, 2.0), amount := 0.012) -> Node3D: var n := node3(quad, mat("haze%d" % int(amount * 1000), "haze", {"amount": amount}, 1), null); remove_child(n); n.scale = Vector3(size.x * 0.5, size.y * 0.5, 1); return n
var _ash: Node3D
func ash_fall(amount := 1.0, ember := 0.05) -> Node3D: ## 0..1 ; one global volume glued to the camera, call again to change it
	if not is_instance_valid(_ash): _ash = Fx.AshFall.new(); _ash.V = self; add_child(_ash)
	_ash.want = amount; _ash.ember = ember; return _ash

# ================================================================ characters
class Body:
	var rig: ActorRig; var m: Array[ShaderMaterial] = []; var prev: Array = []; var on := false; var fl_c := Color.WHITE; var fl_t := -1.0; var fl_T := 0.1; var rim_c := Color.WHITE; var rim_t := -1.0; var rim_T := 1.0; var rim_a := 0.0; var rim_hold := 0.0
	var g := 0.0; var g0 := 0.0; var g1 := 0.0; var gt := -1.0; var gT := 1.0; var gc := Color.WHITE; var base := [] ; var last := [-1.0, -1.0, -1.0, Color.BLACK]
var _bodies := {}
func _body(rig: ActorRig) -> Body:
	var id := rig.get_instance_id()
	if not _bodies.has(id): var b := Body.new(); b.rig = rig; _bodies[id] = b
	var b: Body = _bodies[id]
	while b.m.size() < rig.meshes.size(): b.m.append(own("body", {"mask_tex": "black", "pulse": 0.35}, 1)); b.prev.append(null)
	return b
func hit_flash(rig: ActorRig, color: Color, time: float) -> void: var b := _body(rig); b.fl_c = color; b.fl_t = now; b.fl_T = maxf(time, 0.02)
## Edge light: rises fast, fades over `time`. time <= 0 holds until rim(rig, color, 0).
func rim(rig: ActorRig, color: Color, amount: float, time := 0.0) -> void:
	var b := _body(rig); b.rim_c = color
	if time > 0.0: b.rim_t = now; b.rim_T = time; b.rim_a = amount
	else: b.rim_hold = amount
## Ember fissures 0..5 (animated emissive mask, base emission is taken over). Meshes named <char>_<part> look for <mask>_<part>.png first.
func glow(rig: ActorRig, mask_path: String, color: Color, amount: float, time := 0.5) -> void:
	var b := _body(rig); b.gc = color; b.g0 = b.g; b.g1 = amount; b.gt = now; b.gT = maxf(time, 0.001)
	for i in rig.meshes.size():
		var part := String(rig.meshes[i].name).get_slice("_", 1) if String(rig.meshes[i].name).contains("_") else ""; var alt := "%s_%s.%s" % [mask_path.get_basename(), part, mask_path.get_extension()]; var p := alt if part != "" and ResourceLoader.exists(alt) else (mask_path if mask_path != "" and ResourceLoader.exists(mask_path) else ""); var t: Texture2D = load(p) if p != "" else null
		if t: b.m[i].set_shader_parameter("mask_tex", t)
		b.m[i].set_shader_parameter("has_mask", 1.0 if t else 0.0); b.m[i].set_shader_parameter("glow_c", color)
	if b.base.is_empty(): # take the authored constant emission over so that `amount` is the whole truth; blades keep theirs, scaled
		for q: MeshInstance3D in _all_meshes(rig):
			for s in q.mesh.get_surface_count():
				var bm := q.get_active_material(s) as BaseMaterial3D
				if bm and bm.emission_enabled: var c: BaseMaterial3D = bm.duplicate(); b.base.append([q, s, q.get_surface_override_material(s), c, bm.emission_energy_multiplier, rig.meshes.has(q)]); q.set_surface_override_material(s, c)
func _tick_bodies(d: float) -> void:
	for id: int in _bodies.keys():
		var b: Body = _bodies[id]
		if not is_instance_valid(b.rig):
			for m in b.m: untime(m)
			_bodies.erase(id); continue
		var f := clampf(1.0 - (now - b.fl_t) / b.fl_T, 0.0, 1.0) if b.fl_t >= 0.0 else 0.0; var r := b.rim_hold
		if b.rim_t >= 0.0: var x := (now - b.rim_t) / b.rim_T; r = maxf(r, b.rim_a * smoothstep(0.0, 0.12, x) * (1.0 - smoothstep(0.3, 1.0, x)) if x < 1.0 else 0.0); if x >= 1.0: b.rim_t = -1.0
		if b.gt >= 0.0: var x := clampf((now - b.gt) / b.gT, 0.0, 1.0); b.g = lerpf(b.g0, b.g1, x * x * (3.0 - 2.0 * x)); if x >= 1.0: b.gt = -1.0
		if f <= 0.0: b.fl_t = -1.0
		var on := (f > 0.0 or r > 0.001 or b.g > 0.001) and not _gone.has(id)
		if on != b.on:
			b.on = on
			for i in b.m.size():
				var q := b.rig.meshes[i]
				if not is_instance_valid(q): continue
				if on: b.prev[i] = q.material_overlay; q.material_overlay = b.m[i]
				elif q.material_overlay == b.m[i]: q.material_overlay = b.prev[i]
		if on and (b.last[0] != f or b.last[1] != r or b.last[2] != b.g or b.last[3] != b.rim_c):
			b.last = [f, r, b.g, b.rim_c]
			for i in b.m.size(): var m := b.m[i]; var thin := i < b.rig.meshes.size() and is_instance_valid(b.rig.meshes[i]) and String(b.rig.meshes[i].name).to_lower().contains("wing"); m.set_shader_parameter("flash_c", Color(b.fl_c.r, b.fl_c.g, b.fl_c.b, f * f * 1.6)); m.set_shader_parameter("rim_c", Color(b.rim_c.r, b.rim_c.g, b.rim_c.b, r * (0.12 if thin else 2.2))); m.set_shader_parameter("glow", b.g) # a membrane seen edge-on is all rim: it would turn white
			for e: Array in b.base: (e[3] as BaseMaterial3D).emission_energy_multiplier = 0.0 if e[5] else e[4] * (0.25 + b.g * 0.9)
func _all_meshes(n: Node) -> Array[MeshInstance3D]:
	var o: Array[MeshInstance3D] = []
	for q: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if q.mesh and not q.has_meta("vfx"): o.append(q)
	return o
# ---- surface points for ash (cached per mesh, read back once while loading)
var _points := {}
func prepare(rig: ActorRig) -> void:
	for q in _all_meshes(rig): _pts(q, 700)
func _pts(q: MeshInstance3D, n: int) -> Array: # [pos, bones, weights] of random surface vertices
	var key := q.mesh.get_rid().get_id()
	if _points.has(key): return _points[key]
	var P := PackedVector3Array(); var B := PackedInt32Array(); var W := PackedFloat32Array(); var k := 4
	for s in q.mesh.get_surface_count():
		var a := q.mesh.surface_get_arrays(s); var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var bo: Variant = a[Mesh.ARRAY_BONES]; var we: Variant = a[Mesh.ARRAY_WEIGHTS]; var c := maxi(1, n / q.mesh.get_surface_count()); var skinned := bo != null and (bo as PackedInt32Array).size() > 0
		if skinned: k = (bo as PackedInt32Array).size() / v.size()
		for i in mini(c, v.size()):
			var j := randi() % v.size(); P.append(v[j])
			if skinned: for w in 4: B.append(bo[j * k + w]); W.append(we[j * k + w])
	_points[key] = [P, B, W]; return _points[key]
func _noise(p: Vector3) -> float: # same bytes, same mapping as `vol` in the shader (nearest)
	var x := posmod(int(floorf(p.x * 32.0)), 32); var y := posmod(int(floorf(p.y * 32.0)), 32); var z := posmod(int(floorf(p.z * 32.0)), 32); return _vol[z * 1024 + y * 32 + x] / 255.0
var _gone := {}; var _dis := {}
## Burns the body (and everything it carries) to drifting ash from the top down. Hidden at the end; undissolve() brings it back.
func dissolve(rig: ActorRig, time: float, color: Color) -> void: _dissolve(rig, time, color, false)
## Reverse: the body gathers itself from ash.
func assemble(rig: ActorRig, time: float, color := Color(1.0, 0.5, 0.18)) -> void: undissolve(rig); _dissolve(rig, time, color, true)
func _dissolve(rig: ActorRig, time: float, color: Color, back: bool) -> void:
	undissolve(rig); var id := rig.get_instance_id(); _gone[id] = true; var lo := INF; var hi := -INF; var inv := rig.global_transform.affine_inverse(); var span := 0.0
	for bn: StringName in [&"Head", &"foot_l", &"foot_r", &"hand_l", &"hand_r", &"pelvis", &"spine_03", &"calf_l", &"calf_r"]:
		if rig.bone(bn) >= 0: var p := inv * rig.bone_pos(bn); lo = minf(lo, p.y); hi = maxf(hi, p.y); span = maxf(span, Vector2(p.x, p.z).length())
	if lo == INF: lo = 0.0; hi = 1.8
	var hs: float = clampf(rig.body_scale, 0.6, 3.0); lo -= 0.12 * hs; hi += 0.26 * hs; var params := {"vol": vol, "edge_c": color, "centre": Vector3(0, (lo + hi) * 0.5, 0), "extent": maxf(0.3, (hi - lo) * 0.5), "cell": 1.15 / lerpf(1.0, hs, 0.6), "to_actor": inv, "bias": 0.62 if hi - lo > 1.0 * hs else 0.30, "cut": 1.0 if back else 0.0}
	var rec := {"rig": rig, "t0": now, "T": time, "back": back, "mats": [], "keep": [], "pts": [], "work": [], "p": params, "c": color, "s": hs, "seen": 0.0, "scale": rig.global_transform}
	for q in _all_meshes(rig):
		if not q.is_visible_in_tree(): continue
		for s in q.mesh.get_surface_count(): var m := _burn_mat(q.get_active_material(s), params); rec.keep.append([q, s, q.get_surface_override_material(s)]); q.set_surface_override_material(s, m); rec.mats.append(m)
		rec.work.append([q, _pts(q, 700), 0])
	var total := 1; for w: Array in rec.work: total += (w[1][0] as PackedVector3Array).size()
	rec["q"] = clampf((1000.0 + 420.0 * hs) / total, 0.05, 1.0); _dis[id] = rec # enough ash to read as a body, never more than the flake pool holds
func _burn_mat(src: Material, params: Dictionary) -> ShaderMaterial:
	var m := own("dissolve", params); var b := src as BaseMaterial3D
	if b:
		if b.albedo_texture: m.set_shader_parameter("albedo_tex", b.albedo_texture)
		m.set_shader_parameter("albedo", b.albedo_color); m.set_shader_parameter("rough", b.roughness); m.set_shader_parameter("metal", b.metallic); m.set_shader_parameter("spec", b.metallic_specular)
		if b.normal_enabled and b.normal_texture: m.set_shader_parameter("normal_tex", b.normal_texture); m.set_shader_parameter("nscale", b.normal_scale)
		var o: Texture2D = b.roughness_texture if b.roughness_texture else (b.orm_texture if b is ORMMaterial3D else null)
		if o: m.set_shader_parameter("orm_tex", o)
		if b.emission_enabled: var e := b.emission; m.set_shader_parameter("emis", Color(e.r, e.g, e.b, b.emission_energy_multiplier)); m.set_shader_parameter("emis_tex", b.emission_texture if b.emission_texture else t2("white"))
	elif src is ShaderMaterial: # best effort for custom character shaders that use common names
		for k: Array in [["albedo_tex", ["albedo_tex", "albedo_texture", "texture_albedo", "tex_d", "t_albedo"]], ["normal_tex", ["normal_tex", "normal_texture", "texture_normal", "tex_n", "t_normal"]], ["orm_tex", ["orm_tex", "orm_texture", "texture_orm", "t_orm"]]]:
			for n: String in k[1]: var v: Variant = (src as ShaderMaterial).get_shader_parameter(n); if v is Texture2D: m.set_shader_parameter(k[0], v); break
	return m
func undissolve(rig: ActorRig) -> void:
	var id := rig.get_instance_id(); _gone.erase(id)
	if not _dis.has(id): return
	var r: Dictionary = _dis[id]; _dis.erase(id)
	for e: Array in r.keep: if is_instance_valid(e[0]): (e[0] as MeshInstance3D).set_surface_override_material(e[1], e[2])
	for m: ShaderMaterial in r.mats: untime(m)
	if r.get("hid", false): rig.visible = true
func _tick_dissolves() -> void:
	for id: int in _dis.keys():
		var r: Dictionary = _dis[id]; var rig: Variant = r.rig
		if not is_instance_valid(rig):
			for m: ShaderMaterial in r.mats: untime(m)
			_dis.erase(id); _gone.erase(id); continue
		var x := clampf((now - r.t0) / r.T, 0.0, 1.0); var cut := 1.0 - x if r.back else x
		if r.get("hid", false): continue
		for m: ShaderMaterial in r.mats: m.set_shader_parameter("cut", cut)
		var budget := 170
		while budget > 0 and r.work.size() > 0: # skin a few hundred points per frame, remember when the edge will reach them
			var w: Array = r.work[-1]; var q: MeshInstance3D = w[0]; var P: PackedVector3Array = w[1][0]; var B: PackedInt32Array = w[1][1]; var W: PackedFloat32Array = w[1][2]
			if not is_instance_valid(q) or w[2] >= P.size(): r.work.pop_back(); continue
			var sk := (rig as ActorRig).skeleton; var skin := q.skin; var cs: Vector3 = r.p.centre; var ex: float = r.p.extent; var cell: float = r.p.cell; var bias: float = r.p.bias; var inv: Transform3D = r.p.to_actor; var X := (sk.global_transform if B.size() > 0 else q.global_transform); var fin := (rig as ActorRig).mods.final_xf
			for i in range(w[2], mini(w[2] + budget, P.size())):
				var v := P[i]
				if B.size() > 0 and skin:
					var o := Vector3.ZERO
					for c in 4:
						var wt := W[i * 4 + c]
						if wt < 0.02: continue
						var bind := B[i * 4 + c]; var bi := skin.get_bind_bone(bind); if bi < 0: bi = sk.find_bone(skin.get_bind_name(bind))
						o += ((fin[bi] if bi < fin.size() and (rig as ActorRig).capture.has(bi) else sk.get_bone_global_pose(bi)) * skin.get_bind_pose(bind) * v) * wt
					v = o
				var wp := X * v; var ap := inv * wp; var n := _noise(ap * cell) * 0.62 + _noise(ap * cell * 2.7 + Vector3.ONE * 0.31) * 0.38; var th := clampf(lerpf(n, clampf(0.5 - 0.5 * (ap.y - cs.y) / ex, 0.0, 1.0), bias), 0.0, 1.0); r.pts.append([(th + 0.06) / 1.12, wp])
			budget -= mini(budget, P.size() - w[2]); w[2] += 170
		var prev: float = r.seen; r.seen = cut; var hs: float = r.s; var c: Color = r.c
		for e: Array in r.pts:
			var hit: bool = (e[0] < cut and e[0] >= prev - 0.02) if not r.back else (e[0] >= cut and e[0] < prev + 0.02)
			if not hit or e.size() > 2: continue
			e.append(1)
			if randf() > r.q: continue
			var p: Vector3 = e[1]; var sw := Vector3(sin(p.y * 3.7 + now * 2.6), 0.45 * sin(p.x * 4.9 + now * 3.1), cos(p.y * 3.1 + now * 2.2)) # neighbours leave together: ribbons of ash, not confetti
			var u := (Vector3(0.62, 0.34, 0.34) * randf_range(0.45, 1.5) + sw * 0.34 + Vector3(randfn(0, 0.09), randfn(0.06, 0.10), randfn(0, 0.09))) * lerpf(1.0, hs, 0.5); var g := randf(); var lit := 1.0 if g < 0.16 else 0.0
			if r.back: p += u * 0.7; u = -u * 0.9
			pool.flake.put(p, u, 0.0, randf_range(1.2, 2.9) if not r.back else 0.8, randf_range(0.008, 0.017) * (1.0 + 1.1 * g * g) * lerpf(1.0, hs, 0.6), 0.7, randf_range(2, 7), Color(0.07, 0.066, 0.065, 0.55 * lit).lerp(Color(0.40, 0.385, 0.375, 0.55 * lit), randf() * randf()), -0.30 if not r.back else 0.0, 0.55, 0.16, randi() % 8)
			if randf() < 0.10: pool.ember.put(p, u * 1.1, 0.0, randf_range(0.5, 1.4), randf_range(0.004, 0.008) * lerpf(1.0, hs, 0.4), 0.6, 3.0, Color(c.r, c.g * 0.8, c.b * 0.7, 3.4), -0.4, 0.7, 0.14)
			if randf() < 0.065: pool.puff.put(p, u * 0.8, 0.0, randf_range(1.0, 1.7), 0.24 * hs, 2.6, 0.4, Color(0.10, 0.094, 0.092, 0.42), -0.25, 0.9, 0.0, 5012 + randi() % 10)
		if fmod(now, 0.12) < get_process_delta_time() and x > 0.05 and x < 0.9: _light((rig as ActorRig).global_position + Vector3.UP * lerpf(r.p.centre.y + r.p.extent, r.p.centre.y - r.p.extent * 0.5, cut), Color(1.0, 0.58, 0.26), 0.55 * hs, 2.6 * hs, 0.34)
		if x >= 1.0:
			if r.back: undissolve(rig)
			else: r["hid"] = true; (rig as ActorRig).visible = false
# ---- afterimages
var _ghosts := {}
## Soot silhouette of the current pose that smoulders and streams away (boss dash). Shares meshes; only one skeleton pose is copied.
func afterimage(rig: ActorRig, color := Color(1.0, 0.35, 0.10), time := 0.6, drift := Vector3(0.5, 0.25, 0.3)) -> void:
	_ghost_book(rig); var G: Dictionary = _ghosts[rig.get_instance_id()]
	if G.g.size() < 3: G.g.append(_make_ghost(rig)); G.i = G.g.size() - 1
	else: G.i = (G.i + 1) % 3
	var g: Array = G.g[G.i]; var sk: Skeleton3D = g[0]; var src := rig.skeleton; var fin := rig.mods.final_xf; var pose: Array[Transform3D] = []; pose.resize(src.get_bone_count())
	for i in src.get_bone_count():
		if rig.capture.has(i) and i < fin.size(): pose[i] = fin[i]
		else: var p := src.get_bone_parent(i); pose[i] = pose[p] * src.get_bone_pose(i) if p >= 0 else src.get_bone_pose(i)
		sk.set_bone_pose(i, pose[i])
	sk.global_transform = src.global_transform; sk.visible = true
	for e: Array in g[1]: var q: MeshInstance3D = e[0]; if e[1] and is_instance_valid(e[1]): q.global_transform = (e[1] as Node3D).global_transform; q.visible = (e[1] as Node3D).is_visible_in_tree()
	for e: Array in g[1]: e[0].set_instance_shader_parameter(&"fx_t", Vector4(now, time, 0, 0)); e[0].set_instance_shader_parameter(&"fx_c", color); e[0].set_instance_shader_parameter(&"fx_p", Vector4(drift.x, drift.y, drift.z, 0))
	after(time, func() -> void: if is_instance_valid(sk) and now - float(g[2][0]) >= time * 0.98: sk.visible = false)
	g[2][0] = now
	for i in 26: var bi: int = rig.capture[randi() % rig.capture.size()]; pool.flake.put(src.global_transform * pose[bi].origin + Vector3(randfn(0, 0.12), randfn(0, 0.12), randfn(0, 0.12)) * rig.body_scale, drift * randf_range(0.5, 2.0) + Vector3(randfn(0, 0.5), randf() * 0.8, randfn(0, 0.5)), randf() * time * 0.6, randf_range(0.8, 1.7), 0.012 * rig.body_scale, 0.8, 6.0, Color(0.10, 0.09, 0.09, 1.0), 0.0, 1.2, 0.2, randi() % 8)
func _ghost_book(rig: ActorRig) -> void:
	var id := rig.get_instance_id(); if not _ghosts.has(id): _ghosts[id] = {"i": 0, "g": [], "rig": rig}; rig.tree_exiting.connect(_drop_ghosts.bind(id), CONNECT_ONE_SHOT)
func _make_ghost(rig: ActorRig) -> Array:
	var sk := Skeleton3D.new(); sk.visible = false; var src := rig.skeleton; add_child(sk); var list: Array = []; var gm := mat("ghost", "ghost", {"vol": vol}, 2)
	for i in src.get_bone_count(): sk.add_bone(src.get_bone_name(i)); sk.set_bone_rest(i, src.get_bone_global_rest(i))
	for q in _all_meshes(rig):
		var n := node3(q.mesh, gm, sk)
		if q.skin and rig.meshes.has(q): n.skin = q.skin; n.transform = q.transform; n.skeleton = NodePath(".."); list.append([n, null])
		else: n.top_level = true; list.append([n, q])
		n.custom_aabb = AABB(Vector3(-4, -2, -4), Vector3(8, 9, 8))
	return [sk, list, [now]]
func _drop_ghosts(id: int) -> void:
	if _ghosts.has(id): for g: Array in _ghosts[id].g: if is_instance_valid(g[0]): (g[0] as Node).queue_free()
	_ghosts.erase(id)

# ================================================================ screen
var _lens: ColorRect; var _veil: ColorRect; var _lm: ShaderMaterial; var _vm: ShaderMaterial; var _scr_v := {}; var _low := 0.0; var _low_w := 0.0
const PULSE := [&"radial", &"chroma", &"hurt", &"flash", &"heal"] ## decay by themselves
const LEVEL := [&"desat", &"dark", &"haze", &"lines"]             ## move to `amount` in `time` seconds and stay there
func _build_screen() -> void:
	var c := CanvasLayer.new(); c.layer = 1; add_child(c); _lm = own("lens"); _vm = own("veil", {"veins": "veins"})
	for m: ShaderMaterial in [_lm, _vm]: var r := ColorRect.new(); r.material = m; r.set_anchors_preset(Control.PRESET_FULL_RECT); r.mouse_filter = Control.MOUSE_FILTER_IGNORE; r.visible = false; c.add_child(r); r.name = "lens" if m == _lm else "veil"
	_lens = c.get_node("lens"); _veil = c.get_node("veil")
## radial chroma hurt flash heal = pulses | desat dark haze lines = levels (call again with 0 to release)
func screen(kind: StringName, amount: float, time: float) -> void:
	var cur: float = _scr_v[kind][0] if _scr_v.has(kind) else 0.0
	if kind in PULSE: _scr_v[kind] = [maxf(amount, cur), maxf(amount, cur), 0.0, now, maxf(time, 0.02)]
	elif kind in LEVEL: _scr_v[kind] = [cur, cur, amount, now, maxf(time, 0.001)]
	else: push_warning("Vfx.screen: unknown kind " + kind)
func low_health(ratio: float) -> void: _low = clampf(1.0 - (ratio - 0.08) / 0.27, 0.0, 1.0) if ratio > 0.0 else 0.0
func _auto_low() -> void:
	if auto_screen and is_instance_valid(Game.player): low_health(Game.player.hp / maxf(Game.player.max_hp, 1.0))
func _auto_clear() -> void:
	if auto_screen: screen(&"desat", 0.0, 0.3); screen(&"dark", 0.0, 0.3); _low = 0.0
func _tick_screen(d: float) -> void:
	_low_w = move_toward(_low_w, _low, d * 1.2)
	if _scr_v.is_empty() and _low_w <= 0.0:
		if _lens.visible: _lens.visible = false
		if _veil.visible: _veil.visible = false
		return
	var v := {}
	for k: StringName in _scr_v.keys():
		var e: Array = _scr_v[k]; var x := clampf((now - e[3]) / e[4], 0.0, 1.0); e[0] = e[1] * (1.0 - x) * (1.0 - x) if k in PULSE else lerpf(e[1], e[2], x * x * (3.0 - 2.0 * x)); v[k] = e[0]
		if x >= 1.0 and (k in PULSE or e[2] <= 0.0): _scr_v.erase(k)
	var lens := false
	for k: StringName in [&"radial", &"chroma", &"haze", &"desat", &"dark"]: var a: float = v.get(k, 0.0); lens = lens or a > 0.002; _lm.set_shader_parameter(k, a)
	_lens.visible = lens; _vm.set_shader_parameter("hurt", v.get(&"hurt", 0.0)); _vm.set_shader_parameter("low", _low_w); _vm.set_shader_parameter("lines", v.get(&"lines", 0.0)); _vm.set_shader_parameter("flash", Color(1.0, 0.96, 0.88, clampf(v.get(&"flash", 0.0), 0.0, 1.0))); _vm.set_shader_parameter("heal", Color(1.0, 0.62, 0.25, v.get(&"heal", 0.0)))
	_veil.visible = _low_w > 0.0 or v.has(&"hurt") or v.has(&"lines") or v.has(&"flash") or v.has(&"heal")

# ================================================================ warm-up
## Draws every material once in front of `cam` (call behind the loading screen, await it): no first-use hitches in combat. ~8 frames.
func warmup(cam: Camera3D = null) -> void:
	if cam == null: cam = camera()
	if cam == null: return
	if Game.world is World and (Game.world as World).ready_: await (Game.world as World).tour(cam)
	await _warm_sounds(); await WarmText.run(self)
	var o := cam.global_position - cam.global_basis.z * 3.0; var keep := auto_screen; auto_screen = false; var tmp: Array[Node] = []; var hold := Node3D.new(); add_child(hold); hold.global_position = o; hold.scale = Vector3.ONE * 0.05
	for p: Pool in pool.values(): for i in 3: p.put(o, Vector3(0.01, 0.01, 0), 0.0, 0.6, 0.02, 1.0, 0.1, Color(1, 1, 1, 1), 0.0, 1.0, 0.0, 0.0)
	crack(o, 0.2, 1.0, 0.6); shockwave(o, 0.3, 0.3, Color.WHITE); shockwave(o, 0.3, 0.6, Color.WHITE); fissure_line(o, Vector3.RIGHT, 0.4, 0.1); nova(o, 0.2); ripple(o, 0.1, 1.0); column(o, 0.1, 0.2, 0.5, Color.WHITE, 1.0); ash_orbs(o, hold, 4); world_clash(o, Vector3.UP, Vector3.RIGHT, false); flash(o, Color.WHITE, 0.01, 1.0, 0.3)
	for n: Node3D in [fire(0.05), fog_wall(Vector2(0.2, 0.2)), item_glow(), ash_stain(), spectral_sword(), crescent(0.2), feather(0.1), ash_bolt(0.1), fire_ring(0.3, 0.1), haze(Vector2(0.1, 0.1))]: hold.add_child(n); tmp.append(n)
	tmp.append(meteor_trail(hold, 0.05))
	for s: StringName in TrailFx.STYLES.keys(): var t := trail(hold, Vector3.ZERO, Vector3.UP, s); t.start(); t.force = true; tmp.append(t)
	var bm := node3(quad, own("body", {"mask_tex": "black", "glow": 1.0}, 1), hold); var dm := node3(quad, own("dissolve", {"vol": vol, "cut": 0.3}), hold); var gm := node3(quad, mat("ghost", "ghost", {"vol": vol}, 2), hold); gm.set_instance_shader_parameter(&"fx_t", Vector4(now, 9, 0, 0)); tmp.append_array([bm, dm, gm]); ash_fall(maxf(0.01, _ash.want if is_instance_valid(_ash) else 0.0))
	for k: StringName in PULSE + LEVEL: screen(k, 0.01, 0.2)
	for id: int in _ghosts: if is_instance_valid(_ghosts[id].rig) and _ghosts[id].g: var g: Skeleton3D = _ghosts[id].g[0][0]; g.global_transform = Transform3D(Basis.from_scale(Vector3.ONE * 0.02), o); g.visible = true
	for i in 8: hold.position += Vector3(0.02, 0.01, 0); hold.rotation.z += 0.4; await get_tree().process_frame
	untime(bm.material_override); untime(dm.material_override)
	for n in tmp: if is_instance_valid(n): n.queue_free()
	hold.queue_free(); clear(); auto_screen = keep
	for id: int in _ghosts: for g: Array in _ghosts[id].g: if is_instance_valid(g[0]): (g[0] as Node3D).visible = false
func _warm_sounds() -> void: ## every take of every sound and every line from the disk before the first blow
	var t := Time.get_ticks_msec()
	for k: String in Sfx.table:
		for f: String in Sfx.table[k].get("files", []): Sfx.stream(f)
		if Time.get_ticks_msec() - t > 20: await get_tree().process_frame; t = Time.get_ticks_msec()
	for id: String in Voice.lines:
		var f := "res://audio/voice/" + String(Voice.lines[id].get("file", id + ".ogg")).get_file(); if ResourceLoader.exists(f): Sfx.stream(f)
		if Time.get_ticks_msec() - t > 20: await get_tree().process_frame; t = Time.get_ticks_msec()
func clear() -> void: ## wipe every running one-shot (scene change, cutscene cut)
	for p: Pool in pool.values(): p.clear()
	for r: Ring in _proj.values(): for k in r.n.size(): r.n[k].visible = false; r.end[k] = -1.0
	for i in _decals.size(): _decals[i].visible = false; _drec[i][0] = -1.0
	for i in _scr.size(): _scr[i].visible = false; _srec[i][0] = -1.0
	for i in _stn.size(): _stn[i].visible = false; _strec[i][0] = -1.0
	for i in _lrec.size(): _lrec[i][0] = -10.0
	_later.clear(); _scr_v.clear()
