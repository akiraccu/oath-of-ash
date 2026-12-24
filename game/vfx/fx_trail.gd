extends Node
## Weapon ribbon. Samples the final blade pose once per drawn frame (RenderingServer.frame_pre_draw); the vertex shader rebuilds smooth arcs from the samples.
var V: Node; var node: Node3D; var a := Vector3.ZERO; var b := Vector3.UP; var on := false; var force := false; var m: ShaderMaterial; var mi: MeshInstance3D; var S: Dictionary
var _pa := PackedVector4Array(); var _pb := PackedVector4Array(); var _k := 0.0; var _lb := Vector3.ZERO; var _la := Vector3.ZERO; var _has := false; var _rig: Variant = null; var _looked := false; var _em := 0.0; var _len := 1.0; var _ps := PackedFloat32Array(); var _way := 0.0
const MAXN := 48; const GAP := 0.0095
## smin/smax: tip speed (m/s, per metre of blade) where the ribbon appears / is full. shed = embers per second, lick = flames per second
const STYLES := {
	&"steel": {"life": 0.17, "energy": 0.40, "hot": Color(0.88, 0.93, 1.0), "mid": Color(0.42, 0.47, 0.55), "inner": 0.90, "erode": 0.9, "streak": 0.95, "tip_line": 0.95, "tip_w": 30.0, "lead": 6.0, "lead_k": 0.7, "focus": 1.7, "shrink": 0.5, "refr": 0.0, "smin": 4.0, "smax": 13.0},
	&"great": {"life": 0.30, "energy": 0.42, "hot": Color(0.92, 0.92, 0.92), "mid": Color(0.46, 0.45, 0.44), "dark": Color(0.10, 0.095, 0.090, 0.26), "inner": 0.80, "erode": 0.9, "streak": 0.95, "tip_line": 0.70, "tip_w": 22.0, "lead": 5.0, "lead_k": 0.6, "focus": 1.3, "shrink": 0.30, "refr": 0.020, "smin": 4.0, "smax": 11.0},
	&"katana": {"life": 0.15, "energy": 0.95, "hot": Color(0.80, 0.93, 1.0), "mid": Color(0.26, 0.44, 0.80), "inner": 0.95, "erode": 0.8, "streak": 0.75, "tip_line": 1.6, "tip_w": 34.0, "lead": 9.0, "lead_k": 0.45, "focus": 1.8, "body_e": 0.7, "shrink": 0.7, "refr": 0.0, "smin": 5.0, "smax": 14.0},
	&"ember": {"life": 0.34, "energy": 2.6, "hot": Color(1.0, 0.92, 0.80), "mid": Color(1.0, 0.5, 0.15), "inner": 0.35, "lead": 9.0, "shrink": 0.35, "refr": 0.0, "rise": 0.40, "flame": 1.0, "smin": 3.0, "smax": 10.0, "shed": 95.0, "lick": 26.0},
	&"boss": {"life": 0.50, "energy": 2.6, "hot": Color(1.0, 0.40, 0.11), "mid": Color(0.62, 0.060, 0.014), "dark": Color(0.0085, 0.0075, 0.0078, 0.95), "molten": 1.0, "inner": 0.22, "lead": 11.0, "shrink": 0.20, "refr": 0.024, "smin": 2.0, "smax": 6.0, "shed": 75.0, "soot": 26.0},
	&"boss2": {"life": 0.46, "energy": 3.2, "hot": Color(1.0, 0.90, 0.78), "mid": Color(1.0, 0.42, 0.10), "dark": Color(0.014, 0.010, 0.009, 0.55), "inner": 0.28, "lead": 7.0, "shrink": 0.22, "refr": 0.030, "rise": 0.8, "flame": 1.0, "smin": 2.0, "smax": 6.0, "shed": 130.0, "lick": 60.0, "soot": 10.0},
	&"spectral": {"life": 0.32, "energy": 0.95, "hot": Color(1.0, 0.84, 0.58), "mid": Color(0.42, 0.28, 0.85), "inner": 0.45, "erode": 1.0, "streak": 0.9, "tip_line": 0.9, "lead": 6.0, "shrink": 0.5, "refr": 0.0, "rise": 0.2, "smin": 3.0, "smax": 10.0, "shed": 22.0}}
static var _grid: ArrayMesh
func setup(style: StringName) -> void:
	S = STYLES.get(&"ember" if style == &"oath" else style, STYLES[&"steel"]); var p := {"seed": randf()}
	for k: String in ["life", "energy", "hot", "mid", "dark", "inner", "erode", "streak", "tip_line", "lead", "lead_k", "focus", "shrink", "refr", "rise", "flame", "tip_w", "body_e", "molten"]: if S.has(k): p[k] = S[k]
	m = V.own("trail_r" if float(S.get("refr", 0.0)) > 0.0 else "trail", p, 2 if float(S.get("refr", 0.0)) > 0.0 else 6); mi = V.node3(_mesh(), m, self); mi.visible = false; _len = maxf(a.distance_to(b), 0.05)
static func _mesh() -> ArrayMesh:
	if _grid: return _grid
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var X := 110; var Y := 7
	for j in Y + 1: for i in X + 1: st.set_uv(Vector2(float(i) / X, float(j) / Y)); st.add_vertex(Vector3(float(i) / X, float(j) / Y, 0))
	for j in Y: for i in X: var q := j * (X + 1) + i; for k: int in [q, q + X + 1, q + 1, q + 1, q + X + 1, q + X + 2]: st.add_index(k)
	_grid = st.commit(); return _grid
func start() -> void: on = true
func stop() -> void: on = false
func clear() -> void: _pa.clear(); _pb.clear(); _ps.clear(); _has = false; if mi: mi.visible = false
func sample(d: float) -> void: ## called by Vfx right before drawing
	if not is_instance_valid(node): queue_free(); return
	if is_queued_for_deletion() or d <= 0.0: return
	var vis := node.is_inside_tree() and node.is_visible_in_tree()
	if not vis:
		_has = false
		if _pa.is_empty(): return
	var x := node.global_transform if vis else Transform3D(); var na := x * a; var nb := x * b; var now: float = V.now; var spd := 0.0
	if _has: spd = nb.distance_to(_lb) / d
	if spd > 220.0: clear(); spd = 0.0 # teleport
	_way += spd * d / _len; if _way > 400.0 and _pa.is_empty(): _way = 0.0
	_k = move_toward(_k, 1.0 if on and vis else 0.0, d * (28.0 if on else 13.0)); var sc := maxf(node.global_basis.get_scale().y if vis else 1.0, 0.01) * lerpf(1.0, _len, 0.35); var s := _k * smoothstep(float(S.smin) * sc, float(S.smax) * sc, spd)
	if force: s = 1.0
	if not _looked: # hit-stop freezes the rig, not the clock: the ribbon holds its breath with it
		_looked = true; var q := node
		while q and not q is ActorRig: q = q.get_parent() as Node3D
		_rig = q
	if is_instance_valid(_rig) and (_rig as ActorRig)._stop > 0.0:
		for i in _pa.size(): var q := _pa[i]; q.w += d * 0.95; _pa[i] = q
	else:
		if vis and (_k > 0.0 or force):
			var va := Vector4(na.x, na.y, na.z, now); var vb := Vector4(nb.x, nb.y, nb.z, s)
			if _pa.size() < 2 or now - _pa[1].w >= GAP: _pa.insert(0, va); _pb.insert(0, vb); _ps.insert(0, _way); if _pa.size() > MAXN: _pa.resize(MAXN); _pb.resize(MAXN); _ps.resize(MAXN)
			else: _pa[0] = va; _pb[0] = vb; _ps[0] = _way
	while _pa.size() > 0 and now - _pa[-1].w > float(S.life) * 1.15: _pa.resize(_pa.size() - 1); _pb.resize(_pb.size() - 1); _ps.resize(_ps.size() - 1)
	if _has and s > 0.25 and vis: _shed(d, s, na, nb, spd)
	_la = na; _lb = nb; _has = vis; var show_ := _pa.size() > 2
	if mi.visible != show_: mi.visible = show_
	if show_:
		m.set_shader_parameter("pa", _pa); m.set_shader_parameter("pb", _pb); m.set_shader_parameter("ps", _ps); m.set_shader_parameter("n", _pa.size()); m.set_shader_parameter("now", now); var c := Vector3(_pa[0].x, _pa[0].y, _pa[0].z); var R := _len * sc * 4.0 + 1.0; RenderingServer.instance_set_custom_aabb(mi.get_instance(), AABB(c - Vector3.ONE * R, Vector3.ONE * R * 2.0))
func _shed(d: float, s: float, na: Vector3, nb: Vector3, spd: float) -> void: # particles are born along the swept quad, not at frame positions
	var P: Dictionary = V.pool; var vel := (nb - _lb) / d
	if S.has("shed"):
		_em += float(S.shed) * d * s
		while _em >= 1.0:
			_em -= 1.0; var u := randf(); var f := 1.0 - randf() * randf() * 0.9; var p := _la.lerp(na, u).lerp(_lb.lerp(nb, u), f); var c := Color(0.80, 0.58, 1.0, 3.2) if S.mid.b > S.mid.r else Color(1.0, 0.34, 0.07, randf_range(2.2, 4.6)); P.ember.put(p, vel * randf_range(0.04, 0.24) * f + Vector3(randfn(0, 0.5), randfn(0.4, 0.5), randfn(0, 0.5)), 0.0, randf_range(0.45, 1.25), randf_range(0.006, 0.012) * lerpf(1.0, _len, 0.35), 0.5, 3.0, c, 0.3, 2.2, 0.14)
	if S.has("lick"):
		for i in int(float(S.lick) * d * s + randf()): var u := randf(); var f := randf_range(0.15, 1.0); var p := _la.lerp(na, u).lerp(_lb.lerp(nb, u), f); P.lick.put(p, vel * f * 0.10 + Vector3.UP * 0.6, 0.0, randf_range(0.25, 0.5), randf_range(0.22, 0.42) * lerpf(1.0, _len, 0.3), 1.4, 1.2, Color(1, 1, 1, 2.6), -3.5, 2.4, 0.10, randi() % 8)
	if S.has("soot") and randf() < float(S.soot) * d * s: P.roll.put(_la.lerp(na, 0.7).lerp(_lb.lerp(nb, 0.7), randf_range(0.2, 0.9)), vel * 0.13 + Vector3.UP * 0.2, 0.05, randf_range(0.45, 0.8), randf_range(0.18, 0.30) * _len, 2.0, 0.6, Color(0.030, 0.026, 0.026, 0.34), -0.3, 2.4, 0.0, 5018)
func _notification(w: int) -> void:
	if w == NOTIFICATION_PREDELETE and m and is_instance_valid(V): V.untime(m)
