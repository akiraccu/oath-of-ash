extends RefCounted
## Persistent effect nodes handed out by the Vfx facade (V). Continuous emission goes into the shared particle pools and is culled by distance.
static var _cache := {}
static func id_quads(n: int) -> ArrayMesh: ## n quads (corners -1..1), quad index in UV2.x
	var key := "q%d" % n
	if _cache.has(key): return _cache[key]
	var v := PackedVector3Array(); var u := PackedVector2Array(); var u2 := PackedVector2Array(); var ix := PackedInt32Array()
	for i in n:
		for c: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]: v.append(Vector3(c.x, c.y, 0)); u.append(c * 0.5 + Vector2(0.5, 0.5)); u2.append(Vector2(i, 0))
		for k: int in [0, 1, 2, 0, 2, 3]: ix.append(i * 4 + k)
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v; a[Mesh.ARRAY_TEX_UV] = u; a[Mesh.ARRAY_TEX_UV2] = u2; a[Mesh.ARRAY_INDEX] = ix; var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); _cache[key] = m; return m

class Base extends Node3D: ## tiny shared part: clock, distance culling, soft end
	var V: Node; var on := true; var t := 0.0; var k := 0.0; var acc := 0.0; var life_out := 0.8; var near_ := true; var _c := 0
	func _ready() -> void: set_meta("vfx", true); build()
	func build() -> void: pass
	func tick(_d: float) -> void: pass
	static func omni(parent: Node3D, c: Color, e: float, r: float, y := 0.0) -> OmniLight3D: var l := OmniLight3D.new(); l.light_color = c; l.light_energy = e; l.omni_range = r; l.omni_attenuation = 1.3; l.shadow_enabled = false; l.light_volumetric_fog_energy = 0.7; l.position.y = y; l.distance_fade_enabled = true; l.distance_fade_begin = 38.0; l.distance_fade_length = 14.0; l.set_meta("vfx", true); parent.add_child(l); return l
	static var _strips := {}
	static func strip(X: int, Y: int, f: Callable, key: String) -> ArrayMesh:
		if _strips.has(key): return _strips[key]
		var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for j in Y + 1: for i in X + 1: var u := Vector2(float(i) / X, float(j) / Y); st.set_uv(u); st.set_normal(Vector3.UP); st.add_vertex(f.call(u))
		for j in Y: for i in X: var q := j * (X + 1) + i; for k: int in [q, q + X + 1, q + 1, q + 1, q + X + 1, q + X + 2]: st.add_index(k)
		var m := st.commit(); _strips[key] = m; return m
	func stop() -> void: on = false
	func _process(d: float) -> void:
		t += d; k = move_toward(k, 1.0 if on else 0.0, d / (0.25 if on else life_out)); _c = (_c + 1) % 12
		if _c == 0 or t < 0.05: near_ = V.cam_dist(global_position) < 42.0
		if not on and k <= 0.0: queue_free(); return
		if is_visible_in_tree(): tick(d)
	func rate(r: float, d: float) -> int: acc += r * d; var n := int(acc); acc -= n; return n

class Fire extends Base: ## braziers, Oathflame, camp fires. set_power(0..1, time)
	var size := 1.0; var with_light := true; var with_smoke := true; var mm: MultiMeshInstance3D; var l: OmniLight3D; var hz: Node3D; var energy := 3.0; var p := 1.0; var pw := 1.0; var pt := 0.4; var a2 := 0.0; var a3 := 0.0; var tint := Color(1, 1, 1, 1); var l0 := 0.0
	func build() -> void:
		mm = MultiMeshInstance3D.new(); var x := MultiMesh.new(); x.transform_format = MultiMesh.TRANSFORM_3D; x.use_colors = true; x.use_custom_data = true; var q := QuadMesh.new(); x.mesh = q; x.instance_count = 4; mm.multimesh = x; mm.material_override = V.mat("fire", "fire", {"map_a": "fire"}, 5); mm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mm.set_meta("vfx", true); add_child(mm)
		for i in 4: var s: float = [1.0, 0.78, 0.68, 0.55][i]; var o := Vector3([0.0, 0.17, -0.16, 0.03][i], 0.0, [0.0, -0.10, 0.11, 0.14][i]); x.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(1.36 * s, 1.50 * s, 1.0)), o + Vector3.UP * 0.0)); x.set_instance_color(i, tint); x.set_instance_custom_data(i, Color(fposmod(randf() + i * 0.27, 1.0), [1.0, 1.13, 0.91, 1.22][i], energy * [1.0, 0.8, 0.8, 0.9][i], 0.8 + 0.3 * i))
		mm.custom_aabb = AABB(Vector3(-0.8, -0.2, -0.8), Vector3(1.6, 1.9, 1.6)); mm.scale = Vector3.ONE * size
		if with_light: l0 = 2.6 * lerpf(1.0, size, 0.6); l = omni(self, Color(1.0, 0.52, 0.20), l0, 5.5 + 4.0 * size, 0.62 * size)
		hz = V.haze(Vector2(1.0, 1.7) * size, 0.011); add_child(hz); hz.position.y = 1.35 * size
	func set_power(v: float, time := 0.6) -> void: p = v; pt = maxf(time, 0.01)
	func tick(d: float) -> void:
		pw = move_toward(pw, p, d / pt); var e := pw * k; mm.set_instance_shader_parameter(&"power", e); mm.visible = e > 0.01; hz.visible = e > 0.3 and near_ and V.cam_dist(global_position) < 14.0
		if l: var n: float = V.now; l.light_energy = l0 * e * (0.86 + 0.09 * sin(n * 11.3 + position.x * 7.0) + 0.06 * sin(n * 23.7 + 1.3) + 0.05 * sin(n * 5.1)); l.position = Vector3(0.05 * sin(n * 7.1), 0.62 + 0.05 * sin(n * 9.7), 0.05 * cos(n * 6.3)) * size
		if not near_ or e < 0.1: return
		var g := global_position; var s := size * global_basis.get_scale().y
		for i in rate(7.0 * e, d): V.pool.ember.put(g + Vector3(randfn(0, 0.13), randf_range(0.15, 0.7), randfn(0, 0.13)) * s, Vector3(randfn(0, 0.22), randf_range(0.9, 2.2), randfn(0, 0.22)) * lerpf(1.0, s, 0.5), 0.0, randf_range(1.0, 2.6), randf_range(0.006, 0.011) * lerpf(1.0, s, 0.4), 0.6, 3.0, Color(1.0, 0.50, 0.16, randf_range(3.0, 5.5)), -0.35, 0.8, 0.22)
		a3 += d * 2.6 * e; if a3 > 1.0: a3 = 0.0; var c := g + Vector3(randfn(0, 0.07), randf_range(0.75, 1.0), randfn(0, 0.07)) * s; V.pool.lick.put(c, Vector3(0, 1.3, 0) * s, 0.0, 0.42, 0.24 * s, 1.2, 1.0, Color(1, 1, 1, 1.8 * e), -1.5, 1.0, 0.05, randi() % 8)
		if with_smoke:
			a2 += d * 1.5 * e; if a2 > 1.0: a2 = 0.0; V.pool.puff.put(g + Vector3(randfn(0, 0.05), 1.15, randfn(0, 0.05)) * s, Vector3(0, 0.75, 0) * lerpf(1.0, s, 0.5), 0.0, randf_range(2.6, 3.8), 0.26 * s, 3.2, 0.25, Color(0.082, 0.080, 0.074, 0.20), -0.12, 0.5, 0.0, 5010)
class Plume extends Base:
	var size := 1.0; var tint := Color(0.16, 0.15, 0.15, 0.4)
	func tick(d: float) -> void:
		if near_: for i in rate(2.2, d): V.pool.puff.put(global_position + Vector3(randfn(0, 0.1), 0, randfn(0, 0.1)) * size, Vector3(0, 0.8, 0) * size, 0.0, randf_range(3.2, 4.6), 0.3 * size, 3.4, 0.22, Color(tint.r, tint.g, tint.b, tint.a * k), -0.10, 0.4, 0.0, 5510)
class Embers extends Base:
	var size := Vector3(14, 3, 14); var rate_ := 10.0; var color := Color(1.0, 0.5, 0.16)
	func tick(d: float) -> void:
		if near_: for i in rate(rate_ * k, d): V.pool.ember.put(global_position + Vector3(randf() - 0.5, randf() * 0.6, randf() - 0.5) * size, Vector3(randfn(0, 0.2), randf_range(0.15, 0.7), randfn(0, 0.2)), 0.0, randf_range(2.5, 5.0), randf_range(0.007, 0.014), 0.7, 2.0, Color(color.r, color.g, color.b, randf_range(1.8, 4.0)), -0.12, 0.6, 0.35)
class Blade extends Base: ## burning blade: licks born along the swept blade in world space, hot sheath, embers, light, ember trail
	var a := Vector3.ZERO; var b := Vector3.UP; var style := &"oath"; var l: OmniLight3D; var sh: MeshInstance3D; var m: ShaderMaterial; var tr: Node; var pa := Vector3.ZERO; var pb := Vector3.ZERO; var has := false; var L := 1.0; var big := false; var a2 := 0.0
	func build() -> void:
		life_out = 0.45; L = a.distance_to(b); big = L > 1.3; var y := (a + b) * 0.5; m = V.own("sheath", {"pa": a, "pb": b, "width": 0.12 if not big else 0.26, "energy": 0.75 if not big else 1.3}, 5); sh = V.node3(Fx_strip(), m, self); sh.custom_aabb = AABB(y - Vector3.ONE * L, Vector3.ONE * L * 2.0); l = omni(self, Color(1.0, 0.50, 0.17), 0.0, 5.0 if not big else 10.0); l.position = y; l.light_volumetric_fog_energy = 0.9
		if style != &"boss": tr = V.trail(get_parent(), a, b, &"ember"); tr.start()
	static func Fx_strip() -> ArrayMesh: return strip(2, 18, func(u: Vector2) -> Vector3: return Vector3(u.x * 2.0 - 1.0, u.y, 0), "sheath")
	func stop() -> void: super(); if is_instance_valid(tr): tr.stop()
	func tick(d: float) -> void:
		var x := global_transform; var na := x * a; var nb := x * b; m.set_shader_parameter("power", k); l.light_energy = (1.1 if not big else 3.2) * k * (0.84 + 0.10 * sin(V.now * 17.0) + 0.06 * sin(V.now * 31.0)); if not has: pa = na; pb = nb; has = true
		var vb := (nb - pb) / d; var va := (na - pa) / d; if vb.length() > 200.0: vb = Vector3.ZERO; va = vb; pa = na; pb = nb
		var P: Dictionary = V.pool; var n := rate((74.0 if not big else 62.0) * L * k * (1.0 + minf(vb.length() * 0.035, 0.9)), d)
		for i in n:
			var u := randf(); var f := sqrt(randf()) if big else randf(); var p := pa.lerp(na, u).lerp(pb.lerp(nb, u), f); var v := va.lerp(vb, f); var s := (randf_range(0.075, 0.135) if not big else randf_range(0.17, 0.33)) * lerpf(1.15, 0.8, f)
			P.lick.put(p + Vector3(randfn(0, 0.012), randfn(0, 0.012), randfn(0, 0.012)) * (3.0 if big else 1.0), v * 0.13 + Vector3(randfn(0, 0.12), randf_range(0.35, 0.8), randfn(0, 0.12)) * (1.7 if big else 1.0), -d * (1.0 - u), randf_range(0.20, 0.38) * (1.25 if big else 1.0), s, 1.35, 0.9, Color(1, 1, 1, 1.25 if not big else 2.1), -2.6 if not big else -4.5, 2.6, 0.12, randi() % 8)
		a2 += d * (16.0 if not big else 34.0) * k
		while a2 > 1.0: a2 -= 1.0; var f := randf(); P.ember.put(na.lerp(nb, f), va.lerp(vb, f) * 0.18 + Vector3(randfn(0, 0.35), randf_range(0.4, 1.3), randfn(0, 0.35)), 0.0, randf_range(0.6, 1.5), randf_range(0.006, 0.011) * (1.3 if big else 1.0), 0.6, 3.0, Color(1.0, 0.5, 0.15, randf_range(3.0, 5.5)), -0.4, 1.4, 0.18)
		if big and randf() < d * 5.0 * k: P.roll.put(na.lerp(nb, randf_range(0.3, 1.0)) + Vector3.UP * 0.3, vb * 0.05 + Vector3.UP * 0.7, 0.0, randf_range(1.0, 1.6), 0.30, 2.4, 0.4, Color(0.026, 0.022, 0.021, 0.30), -0.5, 1.2, 0.0, 4412)
		pa = na; pb = nb
	func _notification(w: int) -> void:
		if w == NOTIFICATION_PREDELETE and is_instance_valid(V):
			if m: V.untime(m)
			if is_instance_valid(tr): tr.on = false; V.after(0.5, tr.queue_free)
class FireRing extends Base: ## arena border: a low wall of real flames. set via on/stop(); rises over 1.4 s
	var radius := 21.0; var height := 1.7; var mm: MultiMeshInstance3D; var ls: Array[OmniLight3D] = []; var rise := 0.0
	func build() -> void:
		life_out = 1.6; mm = MultiMeshInstance3D.new(); var x := MultiMesh.new(); x.transform_format = MultiMesh.TRANSFORM_3D; x.use_colors = true; x.use_custom_data = true; x.mesh = QuadMesh.new(); var n := int(clampf(TAU * radius / 0.62, 8, 340)); x.instance_count = n; mm.multimesh = x; mm.material_override = V.mat("fire", "fire", {"map_a": "fire"}, 5); mm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mm.set_meta("vfx", true); add_child(mm)
		for i in n: var a := TAU * (i + randf_range(-0.3, 0.3)) / n; var r := radius + randf_range(-0.35, 0.40); var h := height * randf_range(1.05, 1.75) * (1.0 if i % 7 else 1.45); x.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(h * 1.15, h, 1)), Vector3(cos(a) * r, 0, sin(a) * r))); x.set_instance_color(i, Color(1, 1, 1, 1)); x.set_instance_custom_data(i, Color(randf(), randf_range(0.85, 1.2), randf_range(1.9, 2.8), randf_range(0.6, 1.2)))
		mm.custom_aabb = AABB(Vector3(-radius - 1, -0.3, -radius - 1), Vector3(radius * 2 + 2, height * 2.8, radius * 2 + 2))
		if radius > 3.0: for i in 6: var a := TAU * i / 6.0; var l := omni(self, Color(1.0, 0.45, 0.15), 0.0, radius * 0.75, 1.0); l.position = Vector3(cos(a) * (radius - 0.6), 0.9, sin(a) * (radius - 0.6)); l.distance_fade_begin = 70.0; ls.append(l)
	func tick(d: float) -> void:
		rise = move_toward(rise, 1.0 if on else 0.0, d / (1.4 if on else life_out)); mm.set_instance_shader_parameter(&"power", rise * rise * (3.0 - 2.0 * rise)); var j := 0
		for l in ls: l.light_energy = 3.4 * rise * (0.88 + 0.12 * sin(V.now * 9.0 + j * 2.0)); j += 1
		if near_: for i in rate(26.0 * rise, d): var a := randf() * TAU; V.pool.ember.put(global_position + Vector3(cos(a) * radius, randf_range(0.3, 1.2), sin(a) * radius), Vector3(randfn(0, 0.3), randf_range(0.8, 2.0), randfn(0, 0.3)), 0.0, randf_range(1.2, 2.8), 0.013, 0.6, 3.0, Color(1.0, 0.5, 0.15, 4.0), -0.3, 0.8, 0.3)
class FogWall extends Base: ## Z is the walking direction, origin at the bottom centre. touch(world_pos) = traverse ripple, open(t) dissolves, close(t) restores
	var size := Vector2(4, 5); var m: ShaderMaterial; var q: MeshInstance3D; var op := 0.0; var op_to := 0.0; var op_t := 1.0; var l: OmniLight3D
	func build() -> void:
		m = V.own("fogwall", {"flow_tex": "flow", "size": size}, 2); var p := PlaneMesh.new(); p.size = size; p.orientation = PlaneMesh.FACE_Z; q = V.node3(p, m, self); q.position.y = size.y * 0.5; l = omni(self, Color(0.80, 0.86, 1.0), 1.2, maxf(size.x, size.y) * 1.5, size.y * 0.30); l.light_specular = 0.3
	func touch(p: Vector3) -> void: var o := q.global_transform.affine_inverse() * p; m.set_shader_parameter("touch", Vector4(o.x, o.y, V.now, 1.0)); for i in 26: V.pool.ember.put(p + Vector3(randfn(0, 0.3), randfn(0, 0.5), randfn(0, 0.1)), global_basis.z * randfn(0, 0.9) + Vector3(randfn(0, 0.4), randf_range(0.1, 0.9), 0), randf() * 0.6, randf_range(0.8, 1.8), 0.009, 0.6, 2.0, Color(1.0, 0.82, 0.52, 2.8), -0.2, 1.4, 0.2)
	func open(time := 1.4) -> void: op_to = 1.0; op_t = maxf(time, 0.01)
	func close(time := 1.0) -> void: op_to = 0.0; op_t = maxf(time, 0.01)
	func tick(d: float) -> void:
		op = move_toward(op, op_to, d / op_t); m.set_shader_parameter("open", maxf(op, 1.0 - k)); q.visible = op < 0.995; l.light_energy = (1.1 + 0.10 * sin(t * 1.3)) * (1.0 - op) * k
		if near_ and op < 0.5: # mist rolls out along the floor on both sides, a few golden motes hang in front
			for i in rate(size.x * 1.1, d): V.pool.puff.put(global_position + global_basis.x * randf_range(-0.48, 0.48) * size.x + Vector3.UP * 0.16, global_basis.z * (randf_range(0.25, 0.75) * (1.0 if randf() < 0.5 else -1.0)) + Vector3.UP * 0.02, 0.0, randf_range(2.4, 3.8), randf_range(0.45, 0.70), 2.0, 0.15, Color(0.52, 0.57, 0.66, 0.24), -0.01, 0.5, 0.0, 5816 + randi() % 10)
			for i in rate(size.x * 0.8, d): V.pool.ember.put(global_position + global_basis.x * randf_range(-0.5, 0.5) * size.x + Vector3.UP * randf_range(0.1, 0.7) * size.y + global_basis.z * randfn(0, 0.15), global_basis.z * randfn(0, 0.12) + Vector3.UP * randf_range(-0.05, 0.12), 0.0, randf_range(2.0, 4.0), 0.0045, 1.0, 1.0, Color(1.0, 0.84, 0.58, 1.6), 0.0, 0.4, 0.12)
	func _notification(w: int) -> void:
		if w == NOTIFICATION_PREDELETE and m and is_instance_valid(V): V.untime(m)
class Glow extends Base: ## item on a corpse: soft core, turning wisps, a breath of rising motes
	var color := Color(1.0, 0.82, 0.55); var l: OmniLight3D; var q: MeshInstance3D; var c: MeshInstance3D
	func build() -> void:
		q = V.node3(QuadMesh.new(), V.mat("aura", "aura", {}, 6), self); q.scale = Vector3.ONE * 0.85; q.position.y = 0.22; q.set_instance_shader_parameter(&"fx_c", color); c = V.node3(V._tube(24, 1), V.mat("column", "column", {}, 6), self); c.scale = Vector3(0.13, 0.95, 0.13); c.position.y = 0.10; c.set_instance_shader_parameter(&"fx_c", color); l = omni(self, color, 0.9, 2.6, 0.35)
	func tick(d: float) -> void:
		var br := 0.9 + 0.1 * sin(t * 2.2); q.set_instance_shader_parameter(&"fx_p", Vector4(1.15 * k * br, 0.8, 0.8, 0.55)); c.set_instance_shader_parameter(&"fx_p", Vector4(0.85 * k, 0.55, 0.5, 1.0)); l.light_energy = 0.9 * k * br
		if near_: for i in rate(3.5, d): V.pool.ember.put(global_position + Vector3(randfn(0, 0.09), 0.15, randfn(0, 0.09)), Vector3(randfn(0, 0.06), randf_range(0.18, 0.5), randfn(0, 0.06)), 0.0, randf_range(1.2, 2.4), 0.007, 0.6, 1.5, Color(color.r, color.g, color.b, 2.6), -0.05, 0.5, 0.09)
	func collect(to: Node3D) -> void: V.ash_orbs(global_position + Vector3.UP * 0.25, to, 5, color); V.flash(global_position + Vector3.UP * 0.3, color, 2.5, 4.0, 0.4); stop()
class Stain extends Base: ## the ash you dropped when you died: smouldering ground, slow flames without heat, threads reaching up
	var color := Color(1.0, 0.48, 0.14); var l: OmniLight3D; var q: MeshInstance3D; var c: MeshInstance3D; var g: MeshInstance3D; var dc: Decal
	func build() -> void:
		dc = Decal.new(); dc.texture_albedo = V.t2("scorch"); dc.size = Vector3(1.7, 0.8, 1.7); dc.modulate.a = 0.85; add_child(dc); g = V.node3(V.box, V.mat("g_crack", "g_crack", {"crack0": "crack0", "crack1": "crack1"}, 1), self); g.scale = Vector3(1.9, 0.7, 1.9); g.set_instance_shader_parameter(&"fx_t", Vector4(V.now, 1.0e6, randf(), 1)); g.set_instance_shader_parameter(&"fx_c", Color(color.r, color.g, color.b, 0.35)); g.set_instance_shader_parameter(&"fx_p", Vector4(1.5, 1.6, 9.0e5, 0.6))
		q = V.node3(QuadMesh.new(), V.mat("aura", "aura", {}, 6), self); q.scale = Vector3.ONE * 1.25; q.position.y = 0.32; q.set_instance_shader_parameter(&"fx_c", color); c = V.node3(V._tube(24, 1), V.mat("column", "column", {}, 6), self); c.scale = Vector3(0.30, 1.7, 0.30); c.set_instance_shader_parameter(&"fx_c", color); l = omni(self, color, 1.6, 4.2, 0.45)
	func tick(d: float) -> void:
		var br := 0.85 + 0.15 * sin(t * 1.7); q.set_instance_shader_parameter(&"fx_p", Vector4(0.75 * k * br, 1.5, 1.1, 0.0)); c.set_instance_shader_parameter(&"fx_p", Vector4(1.35 * k, 0.6, 0.8, 1.0)); l.light_energy = 1.6 * k * br; dc.modulate.a = 0.85 * k
		if near_:
			for i in rate(9.0, d): var a := randf() * TAU; var r := randf_range(0.05, 0.65); V.pool.ember.put(global_position + Vector3(cos(a) * r, 0.03, sin(a) * r), Vector3(-sin(a) * 0.25, randf_range(0.35, 0.95), cos(a) * 0.25), 0.0, randf_range(1.0, 2.3), 0.009, 0.6, 2.0, Color(color.r, color.g, color.b, 3.6), -0.15, 0.6, 0.12)
			if randf() < d * 6.0: var a := randf() * TAU; V.pool.lick.put(global_position + Vector3(cos(a), 0, sin(a)) * randf() * 0.32, Vector3(0, 0.5, 0), 0.0, randf_range(0.5, 0.8), randf_range(0.13, 0.24), 1.5, 0.8, Color(1, 1, 1, 1.5 * k), -0.6, 1.0, 0.03, randi() % 8)
	func collect(to: Node3D) -> void: V.ash_orbs(global_position + Vector3.UP * 0.4, to, 22, color); V.flash(global_position + Vector3.UP * 0.5, color, 5.0, 6.0, 0.6); V.embers(global_position + Vector3.UP * 0.4, 40, 0.8, color); V.shockwave(global_position, 1.8, 0.4, color); life_out = 0.4; stop()
class Spectral extends Base: ## +Z = point. launch() = committed flight (you move the node), shatter() ends it
	var length := 1.3; var mi: Array[MeshInstance3D] = []; var au: MeshInstance3D; var m: ShaderMaterial; var st := 0; var s0 := 0.0; var heat := 0.0; var tr: Node; var l: OmniLight3D; var pv := Node3D.new(); var br := 0.0; var wasp := Vector3.ZERO; var vel := Vector3.ZERO; var sd := randf() * 9.0
	func build() -> void:
		pv.rotation.x = PI * 0.5; add_child(pv); m = V.mat("spectral%d" % int(length * 100), "spectral", {"len": length}, 5); var L := length
		if ResourceLoader.exists("res://weapons/specblade.glb"):
			var n: Node3D = (load("res://weapons/specblade.glb") as PackedScene).instantiate(); pv.add_child(n); var box := AABB(); var first := true
			for q: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false): mi.append(q); var bb: AABB = (n.global_transform.affine_inverse() * q.global_transform) * q.mesh.get_aabb(); box = bb if first else box.merge(bb); first = false
			var s := length / maxf(box.size.y, 0.05); n.scale = Vector3.ONE * s; n.position.y = -(box.position.y + box.size.y * 0.35) * s; m.set_shader_parameter("len", box.size.y)
		else:
			var p := PrismMesh.new(); p.size = Vector3(0.09, L, 0.02); mi.append(V.node3(p, m, pv)); mi[0].position.y = L * 0.15
		for q in mi: q.material_override = m; q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; q.set_meta("vfx", true)
		au = V.node3(QuadMesh.new(), V.mat("aura", "aura", {}, 6), self); au.scale = Vector3.ONE * length * 0.95; au.set_instance_shader_parameter(&"fx_c", Color(0.66, 0.42, 1.0)); l = omni(self, Color(0.78, 0.55, 1.0), 0.0, 3.6); tr = V.trail(pv, Vector3(-0.045, 0.1, 0) * 1.0, Vector3(0.045, 0.1, 0), &"spectral"); tr.S = tr.S.duplicate(); tr.S.smin = 1.0; tr.S.smax = 4.0; tr.S.life = 0.42; tr.S.shed = 45.0; tr.m.set_shader_parameter("life", 0.42); tr.m.set_shader_parameter("inner", 0.05); tr.m.set_shader_parameter("energy", 1.5); summon()
	func summon(_time := 0.4) -> void:
		st = 0; s0 = t
		for i in 14: var o := Vector3(randfn(0, 0.3), randfn(0, 0.3), randfn(0, 0.5)); V.pool.ember.put(global_position + o, -o * 2.6, randf() * 0.12, 0.36, 0.008, 0.4, 2.0, Color(0.72, 0.50, 1.0, 3.6) if i % 3 else Color(1.0, 0.75, 0.4, 4.0), 0.0, 1.0, 0.03)
	func aim(dir: Vector3) -> void: if dir.length() > 0.01: look_at(global_position + dir, Vector3.UP if absf(dir.normalized().y) < 0.98 else Vector3.RIGHT, true)
	func launch() -> void: st = 1; tr.start(); V.pool.glint.put(global_position, Vector3.ZERO, 0.0, 0.14, 0.34, 1.5, 0.0, Color(0.9, 0.7, 1.0, 1.6), 0, 0, 0, 1); V.flash(global_position, Color(0.85, 0.62, 1.0), 2.0, 4.0, 0.15)
	func shatter(normal := Vector3.UP) -> void:
		if st == 2: return
		st = 2; tr.stop(); on = false; life_out = 0.32; var p := global_position + global_basis.z.normalized() * length * 0.35; V._star(p, 0.42, 2.6, Color(0.86, 0.68, 1.0)); V.flash(p, Color(0.80, 0.58, 1.0), 3.0, 4.5, 0.22)
		for i in 20: var c := Color(0.70, 0.48, 1.0, 4.0) if i % 3 else Color(1.0, 0.78, 0.42, 5.0); V.pool.spark.put(p - global_basis.z.normalized() * randf() * length * 0.6, V._cone(normal - global_basis.z.normalized() * 0.4, 0.7) * randf_range(1.0, 5.5), 0.0, randf_range(0.25, 0.6), 0.0055, 0.4, 0.03, c, 7.0, 2.0, V.NOFLOOR)
		for i in 10: V.pool.ember.put(p, V._cone(normal, 0.9) * randf_range(0.4, 2.0), 0.0, randf_range(0.6, 1.3), 0.009, 0.5, 2.0, Color(0.72, 0.5, 1.0, 3.0), -0.3, 1.6, 0.14)
	func tick(d: float) -> void:
		var g := clampf((t - s0) / 0.42, 0.0, 1.0); heat = move_toward(heat, 1.0 if st == 1 else 0.25 * g, d * 5.0); br = 0.0 if st < 2 else 1.0 - k; var p := Vector4(g, heat, br, sd)
		for q in mi: q.set_instance_shader_parameter(&"fx_p", p)
		au.set_instance_shader_parameter(&"fx_p", Vector4((0.17 + 0.22 * heat) * g * k, 0.5, 0.5, 0.0)); l.light_energy = (0.7 + 0.9 * heat) * g * k; if st == 0: pv.rotation.y = sin(t * 1.3 + sd) * 0.25
		if near_ and st == 0 and randf() < d * 7.0: V.pool.ember.put(global_position + global_basis.z * randf_range(-0.4, 0.7) * length, Vector3(randfn(0, 0.15), -0.25, randfn(0, 0.15)), 0.0, 0.8, 0.006, 0.5, 2.0, Color(0.72, 0.5, 1.0, 2.6), 0.2, 1.0, 0.06)
	func _notification(w: int) -> void:
		if w == NOTIFICATION_PREDELETE and is_instance_valid(tr): tr.on = false; tr.queue_free()
class Crescent extends Base: ## +Z = travel, origin = cutting edge centre at blade height; you move it
	var width := 3.0; var m: ShaderMaterial; var q: Array[MeshInstance3D] = []; var l: OmniLight3D; var pp := Vector3.ZERO
	func build() -> void:
		life_out = 0.35; m = V.own("crescent", {"seed": randf(), "energy": 2.7, "power": 0.0}, 5); var W := width
		var f := func(u: Vector2) -> Vector3: var a := (u.x - 0.5) * 2.5; var th := (1.0 - absf(u.x * 2.0 - 1.0)); return Vector3(sin(a) * 0.527, 0.0, (cos(a) - 1.0) * 0.40 - (1.0 - u.y) * (0.10 + 0.42 * smoothstep(0.0, 0.8, th)))
		var me := strip(36, 8, f, "crescent"); for i in 2: var n: MeshInstance3D = V.node3(me, m, self); n.scale = Vector3(W, W * 0.5, W * [1.0, 0.8][i]); n.rotation.z = [0.10, -0.22][i]; n.position.y = [0.0, 0.10][i]; n.custom_aabb = AABB(Vector3(-0.7, -0.6, -1.5), Vector3(1.4, 1.2, 2.0)); q.append(n)
		l = omni(self, Color(1.0, 0.48, 0.16), 0.0, 3.0 + W * 1.4); pp = global_position; V.embers(global_position, 16, W * 0.35, Color(1.0, 0.5, 0.15))
	func tick(d: float) -> void:
		m.set_shader_parameter("power", k); l.light_energy = 3.4 * k; var v := (global_position - pp) / d; if v.length() > 90.0: v = Vector3.ZERO
		for i in rate(width * 26.0 * k, d): var u := randf_range(-0.48, 0.48); var o := Vector3(sin(u * 2.5) * 0.527, 0.0, (cos(u * 2.5) - 1.0) * 0.4 - 0.08) * width; V.pool.lick.put(global_transform * o + Vector3.UP * randfn(0, 0.05) - v * randf() * d, v * 0.28 + Vector3.UP * 0.5, 0.0, randf_range(0.25, 0.5), randf_range(0.18, 0.34), 1.4, 1.0, Color(1, 1, 1, 2.8), -2.5, 3.0, 0.10, randi() % 8)
		if randf() < d * 40.0: V.pool.ember.put(global_transform * Vector3(randf_range(-0.45, 0.45) * width, 0, -0.2), v * 0.3 + Vector3(randfn(0, 0.6), randf_range(0.2, 1.4), randfn(0, 0.6)), 0.0, randf_range(0.6, 1.4), 0.011, 0.6, 3.0, Color(1.0, 0.5, 0.15, 4.5), 0.4, 1.6, 0.2)
		pp = global_position
	func _notification(w: int) -> void:
		if w == NOTIFICATION_PREDELETE and m and is_instance_valid(V): V.untime(m)
class Feather extends Base: ## +Z = point, you move it. burn(0..1) or stop()
	var length := 0.7; var q: Array[MeshInstance3D] = []; var sd := randf() * 9.0; var burnt := 0.0; var pp := Vector3.ZERO
	func build() -> void:
		life_out = 0.5; pp = global_position; var p := PlaneMesh.new(); p.size = Vector2(length * 0.26, length); p.orientation = PlaneMesh.FACE_Y
		for i in 2: var n: MeshInstance3D = V.node3(p, V.mat("feather", "featherb", {"map_a": "feather"}, 5), self); n.rotation = Vector3(0, PI, i * PI * 0.5 + 0.4); q.append(n)
	func burn(x: float) -> void: burnt = x
	func tick(d: float) -> void:
		var e := maxf(burnt, 1.0 - k) if t > 0.3 else (1.0 - k); for n in q: n.set_instance_shader_parameter(&"fx_p", Vector4(1, e, 0, sd))
		var v := (global_position - pp) / d; if v.length() > 90.0: v = Vector3.ZERO
		if near_: for i in rate(26.0 * k, d): V.pool.ember.put(global_position - v * d * randf() - global_basis.z * randf_range(-0.3, 0.5) * length, v * 0.15 + Vector3(randfn(0, 0.3), randf_range(0.0, 0.6), randfn(0, 0.3)), 0.0, randf_range(0.4, 1.0), 0.008, 0.5, 3.0, Color(1.0, 0.46, 0.13, 4.0), 0.4, 2.0, 0.12)
		if near_ and v.length() > 4.0 and randf() < d * 26.0: V.pool.lick.put(global_position - global_basis.z * length * 0.4, v * 0.35, 0.0, 0.28, 0.13, 1.3, 1.0, Color(1, 1, 1, 2.2), -1.0, 2.5, 0.12, randi() % 8)
		pp = global_position
class Bolt extends Base: ## the Cantor's ash bolt: a knot of ash with a violet heart. You move it; hit(normal) = impact + end
	var size := 1.0; var au: MeshInstance3D; var l: OmniLight3D; var pp := Vector3.ZERO; var a2 := 0.0
	func build() -> void: life_out = 0.25; pp = global_position; au = V.node3(QuadMesh.new(), V.mat("aura", "aura", {}, 6), self); au.scale = Vector3.ONE * 1.0 * size; au.set_instance_shader_parameter(&"fx_c", Color(0.70, 0.44, 1.0)); l = omni(self, Color(0.72, 0.50, 1.0), 0.0, 4.2 * size)
	func hit(normal := Vector3.UP) -> void: V.bolt_impact(global_position, normal); stop()
	func tick(d: float) -> void:
		var v := (global_position - pp) / d; pp = global_position
		if v.length() > 90.0: v = Vector3.ZERO
		au.set_instance_shader_parameter(&"fx_p", Vector4(1.05 * k, 0.7, 0.7, 0.0)); l.light_energy = 1.2 * k * (0.85 + 0.15 * sin(V.now * 21.0))
		for i in rate(78.0 * k, d): V.pool.roll.put(global_position - v * d * randf() + Vector3(randfn(0, 0.045), randfn(0, 0.045), randfn(0, 0.045)) * size, v * 0.16 + Vector3(randfn(0, 0.25), randfn(0, 0.25), randfn(0, 0.25)), 0.0, randf_range(0.35, 0.8), randf_range(0.10, 0.17) * size, 2.4, 1.6, Color(0.040, 0.036, 0.050, 0.46), -0.25, 3.0, 0.0, 4410 + randi() % 10)
		a2 += d * 42.0 * k
		while a2 > 1.0: a2 -= 1.0; var a: float = V.now * 13.0 + randf() * 0.8 + (PI if randf() < 0.5 else 0.0); var s := Vector3.UP.cross(v.normalized() if v.length() > 0.1 else Vector3.FORWARD).normalized(); var o := (s * cos(a) + Vector3.UP * sin(a)) * 0.13 * size; V.pool.ember.put(global_position + o, v * 0.18 + o * 2.0, 0.0, randf_range(0.3, 0.7), 0.008 * size, 0.4, 3.0, Color(0.74, 0.50, 1.0, 4.0) if randf() < 0.7 else Color(1.0, 0.70, 0.36, 4.5), 0.0, 2.0, 0.05)
class Meteor extends Base: ## child of a falling body: comet tail of fire and smoke
	var size := 1.0; var rock := true; var pp := Vector3.ZERO; var l: OmniLight3D; var au: MeshInstance3D; var a2 := 0.0; var rk: MeshInstance3D; var rm: ShaderMaterial
	func build() -> void:
		if rock: _rock()
		pp = global_position; life_out = 0.3; l = omni(self, Color(1.0, 0.48, 0.16), 0.0, 13.0 * size); au = V.node3(QuadMesh.new(), V.mat("aura", "aura", {}, 6), self); au.scale = Vector3.ONE * 3.6 * size; au.set_instance_shader_parameter(&"fx_c", Color(1.0, 0.52, 0.18))
	func _rock() -> void: var sm := SphereMesh.new(); sm.radius = 0.5; sm.height = 1.0; sm.radial_segments = 28; sm.rings = 14; rm = V.own("rock", {"vol": V.vol}); rk = V.node3(sm, rm, self); rk.scale = Vector3.ONE * 0.95 * size; rk.rotation = Vector3(randf(), randf(), randf()) * TAU
	func tick(d: float) -> void:
		var v := (global_position - pp) / d; pp = global_position
		if v.length() > 140.0: v = Vector3.ZERO
		l.light_energy = 6.0 * k; au.set_instance_shader_parameter(&"fx_p", Vector4(0.55 * k, 0.9, 1.3, 0.0))
		if rk: rk.visible = on; rk.rotate_object_local(Vector3(0.4, 0.8, 0.3).normalized(), d * 3.4); rm.set_shader_parameter("lead", rk.global_basis.orthonormalized().inverse() * (v.normalized() if v.length() > 0.5 else Vector3.DOWN))
		for i in rate(150.0 * k, d): V.pool.lick.put(global_position - v * d * randf() + Vector3(randfn(0, 0.35), randfn(0, 0.35), randfn(0, 0.35)) * size, v * 0.22 + Vector3(randfn(0, 0.8), randfn(0, 0.8), randfn(0, 0.8)), 0.0, randf_range(0.3, 0.65), randf_range(0.35, 0.75) * size, 1.5, 1.0, Color(1, 1, 1, 2.8), -1.0, 2.0, 0.20, randi() % 8)
		a2 += d * 46.0 * k
		while a2 > 1.0: a2 -= 1.0; V.pool.puff.put(global_position - v * d * randf() + Vector3(randfn(0, 0.22), randfn(0, 0.22), randfn(0, 0.22)) * size, v * 0.10 + Vector3(randfn(0, 0.5), randfn(0, 0.5), randfn(0, 0.5)), 0.06, randf_range(1.0, 1.7), randf_range(0.45, 0.70) * size, 2.4, 0.4, Color(0.050, 0.044, 0.042, 0.34), -0.4, 1.6, 0.0, 5818 + randi() % 12); V.pool.ember.put(global_position, v * 0.2 + Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)) * 1.5, 0.0, randf_range(0.8, 1.8), 0.013, 0.6, 3.0, Color(1.0, 0.42, 0.10, 4.5), 0.4, 1.4, 0.25)
	func _notification(w: int) -> void:
		if w == NOTIFICATION_PREDELETE and rm and is_instance_valid(V): V.untime(rm)
class AshFall extends MeshInstance3D:
	var V: Node; var want := 1.0; var cur := 0.0; var ember := 0.05; var m: ShaderMaterial
	func _ready() -> void: mesh = V.Fx.id_quads(2600); m = V.own("ashfall", {"bits_tex": "bits"}, 4); material_override = m; cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; custom_aabb = AABB(Vector3.ONE * -4000.0, Vector3.ONE * 8000.0); set_meta("vfx", true)
	func _process(d: float) -> void: cur = move_toward(cur, want, d * 0.35); visible = cur > 0.002; m.set_shader_parameter("amount", cur); m.set_shader_parameter("ember", ember)
