class_name HitDebug extends MeshInstance3D
## Hitbox view (F3 in game, or --hitboxes): bone hurt capsules of every fighter, the live blade capsule with the area it swept, and the contact points.
## Colours: green i-frames / blue guarding / gold hyper armour / white normal; red = blade is cutting, grey = blade is harmless.
static var on := false; static var _node: HitDebug
var _im := ImmediateMesh.new(); var _sweep := {}; var _marks: Array = []; var _seen := {}
static func show_all(v: bool) -> void:
	on = v
	if v and not is_instance_valid(_node): _node = HitDebug.new(); (Engine.get_main_loop() as SceneTree).root.add_child.call_deferred(_node)
	elif not v and is_instance_valid(_node): _node.queue_free(); _node = null
func _ready() -> void:
	top_level = true; mesh = _im; cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; extra_cull_margin = 1000.0; process_mode = Node.PROCESS_MODE_ALWAYS
	var m := StandardMaterial3D.new(); m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; m.vertex_color_use_as_albedo = true; m.no_depth_test = true; m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.cull_mode = BaseMaterial3D.CULL_DISABLED; m.disable_fog = true; material_override = m
	RenderingServer.frame_pre_draw.connect(_draw_all)
func _exit_tree() -> void:
	if RenderingServer.frame_pre_draw.is_connected(_draw_all): RenderingServer.frame_pre_draw.disconnect(_draw_all)
func _line(a: Vector3, b: Vector3, c: Color) -> void: _im.surface_set_color(c); _im.surface_add_vertex(a); _im.surface_set_color(c); _im.surface_add_vertex(b)
func _capsule(p: Vector3, q: Vector3, r: float, c: Color) -> void:
	var ax := (q - p).normalized() if p.distance_to(q) > 0.001 else Vector3.UP; var u := ax.cross(Vector3.RIGHT if absf(ax.x) < 0.8 else Vector3.UP).normalized(); var v := ax.cross(u); const N := 12
	for i in N:
		var a0 := TAU * i / N; var a1 := TAU * (i + 1) / N; var d0 := (u * cos(a0) + v * sin(a0)) * r; var d1 := (u * cos(a1) + v * sin(a1)) * r
		_line(p + d0, p + d1, c); _line(q + d0, q + d1, c)
		if i % 3 == 0: _line(p + d0, q + d0, c)
		if i < N / 2:
			for w: Vector3 in [u, v]: var e0 := (w * cos(a0) + ax * sin(a0)) * r; var e1 := (w * cos(a1) + ax * sin(a1)) * r; _line(q + e0, q + e1, c); _line(p - e0, p - e1, c)
func _draw_all() -> void:
	_im.clear_surfaces()
	if not on: return
	_im.surface_begin(Mesh.PRIMITIVE_LINES); _line(Vector3.ZERO, Vector3.ZERO, Color(0, 0, 0, 0)); var quads: Array = []
	for c: Combatant in Combat.actors:
		if not is_instance_valid(c) or c.rig == null or not c.rig.ready_ok or not c.is_visible_in_tree(): continue
		if not _seen.has(c): _seen[c] = true; c.hit_received.connect(func(h: HitInfo, res: int) -> void: _marks.append([h.point, res, 0.7]))
		var col := Color(0.9, 0.95, 1.0, 0.55)
		if c.iframes or c.invulnerable: col = Color(0.2, 1.0, 0.4, 0.8)
		elif c.get("guarding"): col = Color(0.35, 0.6, 1.0, 0.8)
		elif c.hyper > 0.1: col = Color(1.0, 0.8, 0.2, 0.8)
		if not c.dead:
			for s: PackedVector3Array in c.rig.hurt_segments(): _capsule(s[0], s[1], s[2].x, col)
		var tr: WeaponTrace = c.get("trace")
		if tr == null or not is_instance_valid(tr.node) or not tr.node.is_inside_tree(): continue
		var x := tr.node.global_transform; var a := x * tr.a; var b := x * tr.b; _capsule(a, b, tr.r, Color(1.0, 0.12, 0.08, 1.0) if tr.active else Color(0.6, 0.6, 0.6, 0.6)); var h: Array = _sweep.get_or_add(c, [])
		if tr.active: h.append([a, b, 0.5])
		for i in range(1, h.size()): if absf(float(h[i][2]) - float(h[i - 1][2])) < 0.09: quads.append([h[i - 1][0], h[i - 1][1], h[i][1], h[i][0], h[i][2]])
		for q: Array in h: q[2] -= get_process_delta_time()
		_sweep[c] = h.filter(func(q: Array) -> bool: return q[2] > 0.0)
	for m: Array in _marks:
		m[2] -= get_process_delta_time(); var col: Color = [Color.GRAY, Color(1.0, 0.95, 0.2), Color(0.3, 0.6, 1.0), Color(1.0, 0.4, 0.9), Color(0.2, 1.0, 1.0), Color(0.2, 1.0, 0.3)][m[1]]
		for ax: Vector3 in [Vector3.RIGHT, Vector3.UP, Vector3.BACK]: _line(m[0] - ax * 0.12, m[0] + ax * 0.12, col); 
		_capsule(m[0], m[0], 0.05, col)
	_marks = _marks.filter(func(m: Array) -> bool: return m[2] > 0.0); _im.surface_end()
	if not quads.is_empty():
		_im.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		for q: Array in quads:
			_im.surface_set_color(Color(1.0, 0.15, 0.05, 0.28 * clampf(float(q[4]) * 2.0, 0.0, 1.0)))
			for i: int in [0, 1, 2, 0, 2, 3]: _im.surface_add_vertex(q[i])
		_im.surface_end()
