extends Node
## Eyes of the picture department: the real game (boot.tscn, Continue), the real camera, the real foes, a picture every few metres of the way.
##   --route=main|loop|arena  --step=8  --i0= --i1= (which stops)  --back (look back)  --yaw=deg --pitch=deg (added)  --q=0..3  --w= --h=  --out=name  --n=frames before a picture
##   --at="x,y,z,yaw,pitch;..." free list of stops instead of a route      --foe=kind,dist   puts one foe in front of him at every stop (AI off)
##   --perf  no pictures: GPU and frame times per stop      --run  sprints the whole route and prints statistics per area and every slow frame      --kill  fights on the way
##   --set=key:value;... numbers of the mood      --env=prop:value;... properties of the environment      --hide=node paths under World, comma separated
const HILL: Array = [Vector2(3, 153), Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-7.5, 131), Vector2(-4, 122), Vector2(3.5, 115), Vector2(4, 108), Vector2(1, 101), Vector2(0, 94), Vector2(0, 87)]
const TAIL: Array = [Vector2(0, 78), Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22), Vector2(0, 13), Vector2(0, 2), Vector2(0.4, -8), Vector2(0, -18.5), Vector2(0, -27), Vector2(0, -38.5), Vector2(0, -51), Vector2(1.5, -60), Vector2(0, -69), Vector2(0, -77), Vector2(-9, -78.4), Vector2(-3, -82), Vector2(0, -85), Vector2(0, -92), Vector2(0, -106.6)]
const LOOP: Array = [Vector2(0, 0.5), Vector2(9, 1.5), Vector2(15.6, 8), Vector2(16, 13.7), Vector2(19.95, 13.7), Vector2(19.95, 2.5), Vector2(19.95, -9), Vector2(23.8, -9.4), Vector2(24, 8), Vector2(24, 14), Vector2(26.4, 19.8), Vector2(24, 25.2), Vector2(24, 28), Vector2(24, 60), Vector2(24, 88), Vector2(24.2, 96), Vector2(18, 94.4), Vector2(14.3, 94.2)]
var A := {"route": "main", "step": "8", "i0": "0", "i1": "999", "yaw": "0", "pitch": "-4", "q": "2", "w": "1600", "h": "900", "out": "look", "n": "40"}
var boot: Boot; var p: Player; var c: SoulsCamera; var w: World; var _us := 0; var S := {}; var _here := ""; var _log := false; var _pipe := 0
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func pipes() -> int: var P := Performance; return int(P.get_monitor(P.PIPELINE_COMPILATIONS_DRAW) + P.get_monitor(P.PIPELINE_COMPILATIONS_SPECIALIZATION) + P.get_monitor(P.PIPELINE_COMPILATIONS_SURFACE) + P.get_monitor(P.PIPELINE_COMPILATIONS_MESH))
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings.v.quality = int(A.q); if A.has("scale"): Settings.v.render_scale = float(A.scale)
	get_window().size = Vector2i(int(A.w), int(A.h)); process_priority = 200; process_mode = Node.PROCESS_MODE_ALWAYS; add_child(_first)
	boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); add_child(boot); await boot.at_title; print("title after ", Time.get_ticks_msec(), " ms, pipelines ", pipes())
	w = Game.world; boot.score._shown = {"arena": true, "hill": true, "bridge": true, "ward": true, "steps": true}; boot._on_continue(); await boot.in_game; p = Game.player; c = Game.cam
	for f: Oathflame in w.flames.values(): f.light_up(0.1)
	var vp := get_viewport().get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(vp, true); RenderingServer.viewport_set_measure_render_time(w.water.vp.get_viewport_rid(), true); DirAccess.make_dir_recursive_absolute("user://shots/look")
	for q: String in String(A.get("hide", "")).split(",", false): w.get_node(q).visible = false
	if A.has("noui"): for q: Node in boot.ui.find_children("*", "CanvasLayer", true, false): (q as CanvasLayer).visible = false
	if A.has("uidraw"): _watch_ui(); _first.done = _ui_costs
	if A.has("run"): await _sprint(); get_tree().quit(); return
	if A.has("boss"): await _boss(); get_tree().quit(); return
	var stops := _stops(); var i := 0
	for s: Array in stops:
		if i < int(A.i0) or i > int(A.i1): i += 1; continue
		await _stop(s, i); i += 1
	get_tree().quit()
func _stops() -> Array: # [position, yaw]
	var r: Array = []
	if A.has("at"):
		for q: String in String(A.at).split(";", false): var v := q.split_floats(","); r.append([Vector3(v[0], v[1], v[2]), deg_to_rad(v[3]), deg_to_rad(v[4]) if v.size() > 4 else INF])
		return r
	var pts: Array = LOOP if A.route == "loop" else HILL + TAIL; var y := w.spawn.origin.y if A.route != "loop" else -4.0; var step := float(A.step); var left := 0.0; var fine: Array[Vector3] = []
	for i in pts.size() - 1:
		var a: Vector2 = pts[i]; var b: Vector2 = pts[i + 1]; var L := a.distance_to(b); var n := maxi(1, ceili(L / 0.5))
		for k in n: var q := a.lerp(b, float(k) / n); var h := w.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(q.x, y + 2.2, q.y), Vector3(q.x, -30, q.y), 1)); y = h.position.y if h else y; fine.append(Vector3(q.x, y, q.y))
	for i in range(0, fine.size(), int(step * 2.0)): var t: Vector3 = fine[mini(i + 14, fine.size() - 1)] - fine[i]; r.append([fine[i], atan2(t.x, t.z), INF])
	return r
func _stop(s: Array, i: int) -> void:
	var yaw: float = s[1] + deg_to_rad(float(A.yaw)) + (PI if A.has("back") else 0.0); p.invulnerable = true; p.revive(Transform3D(Basis(Vector3.UP, yaw), s[0] + Vector3.UP * 0.05)); p.auto = {"world": true}; w._here = &""; boot._area_here()
	var ar := String(w.area_at(s[0] + Vector3.UP * 0.3)); w._here = StringName(ar); c.set_lock(null); c.snap(); c.pitch = deg_to_rad(float(A.pitch)) if s[2] == INF else s[2]; _tune(); var foe: Enemy = null
	if A.has("foe"):
		var f := Vector3(sin(yaw), 0, cos(yaw)); var g: Vector3 = s[0] + f * float(String(A.foe).get_slice(",", 1)) + f.cross(Vector3.UP) * float(A.get("side", "2.2")); var h := w.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(g + Vector3.UP * 2.5, g + Vector3.DOWN * 5.0, 1)); if h: g = h.position
		foe = Enemy.spawn(String(A.foe).get_slice(",", 0), Transform3D(Basis(Vector3.UP, yaw + PI), g), w, {"puppet": not A.has("awake")})
	await fr(int(A.n)); var gpu := 0.0; var g2 := 0.0; var N := 50 if A.has("perf") else 4; var t0 := Time.get_ticks_usec()
	var G: Array[float] = []
	for k in N: await get_tree().process_frame; G.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()) + (RenderingServer.viewport_get_measured_render_time_gpu(w.water.vp.get_viewport_rid()) if w.water.on else 0.0)); gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()); g2 += RenderingServer.viewport_get_measured_render_time_gpu(w.water.vp.get_viewport_rid()) if w.water.on else 0.0
	var ms := (Time.get_ticks_usec() - t0) / 1000.0 / N
	if not A.has("perf"): await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_jpg("user://shots/look/%s_%02d.jpg" % [A.out, i], 0.92)
	if A.has("swing"): # --awake (the foe fights) --gap=frames between pictures; --swing=light|heavy: a strip of one blow, eight pictures, three frames apart
		p.auto = {"world": true, "press": {String(A.swing): true}}; await fr(3); p.auto = {"world": true}; await fr(int(A.get("wait", "10")))
		for k in int(A.get("shots", "8")): await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_jpg("user://shots/look/%s_%02d_%d.jpg" % [A.out, i, k], 0.93); await fr(int(A.get("gap", "3")))
	print("%02d %-7s (%.1f, %.1f, %.1f) yaw %.0f  frame %.1f  gpu %.2f + %.2f  cpu %.2f  draws %d  prims %.2f M  mem %d" % [i, ar, s[0].x, s[0].y, s[0].z, rad_to_deg(yaw), ms, gpu / N, g2 / N, RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid()), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) >> 20])
	if A.has("perf"): G.sort(); print("   LEVEL q%s scale %s  inner %.2f of %s  gpu median %.2f  best tenth %.2f" % [A.q, A.get("scale", "1"), get_viewport().scaling_3d_scale, get_window().size, G[N / 2], G[N / 10]])
	if A.has("ab"): print("    ", await _ab())
	if foe: foe.queue_free()
func _tune() -> void:
	if A.has("set"):
		var k := w.mood.cur
		for q: String in String(A.set).split(";", false): var n := q.get_slice(":", 0); var v := q.get_slice(":", 1); k[n] = Color(float(v.get_slice(",", 0)), float(v.get_slice(",", 1)), float(v.get_slice(",", 2))) if v.contains(",") else float(v)
		w.mood.apply(k)
	for q: String in String(A.get("env", "")).split(";", false): w.mood.env.set(q.get_slice(":", 0), str_to_var(q.get_slice(":", 1)))
func _sprint() -> void:
	var stops := _stops(); p.invulnerable = true; p.revive(Transform3D(Basis(Vector3.UP, stops[int(A.i0)][1]), stops[int(A.i0)][0] + Vector3.UP * 0.05)); p.auto = {"world": true}; boot._area_here(); c.snap(); await fr(30); _log = true; _us = Time.get_ticks_usec(); _pipe = pipes(); var foe: Enemy = null; var ft := 0.0
	for k in range(int(A.i0), mini(int(A.i1), stops.size() - 1) + 1):
		var to: Vector3 = stops[k][0]; var t := 0.0; var pr := 0
		if A.has("kill"): print("   stop %d at %s hp %d, foes dead %d of %d" % [k, p.global_position.snappedf(0.1), int(p.hp), w.enemies.filter(func(e: Enemy) -> bool: return is_instance_valid(e) and e.dead).size(), w.enemies.size()])
		while t < 8.0:
			var v := Vector2(to.x - p.global_position.x, to.z - p.global_position.z); if v.length() < 1.0: break
			_here = String(w.area_at(p.global_position + Vector3.UP * 0.3)); foe = null
			if A.has("kill"): for e in w.enemies: if is_instance_valid(e) and not e.dead and not e.asleep and e.global_position.distance_to(p.global_position) < 5.0: foe = e
			if foe:
				ft += get_process_delta_time(); var u := (foe.global_position - p.global_position).slide(Vector3.UP); c.set_lock(foe); if ft > 5.0: foe.hp = 1.0
				p.auto = {"world": true, "move": Vector2(u.x, u.z).normalized() if u.length() > 1.9 else Vector2.ZERO, "press": {"attack": u.length() < 2.3 and pr % 20 == 0}}
			else:
				ft = 0.0; t += get_process_delta_time(); c.set_lock(null); p.auto = {"world": true, "move": v.normalized(), "hold": {"dodge": true}, "press": {"dodge": pr % 60 == 0}}; c.yaw = lerp_angle(c.yaw, atan2(-v.x, -v.y), 0.06)
			pr += 1; await get_tree().process_frame
	_log = false; print_stats()
## --boss=12v  the real meeting: gate, scene (skipped after a moment), both phases with a bot, his death.  --secs=  per phase
func _boss() -> void:
	var b := Game.boss as Boss; var bot: Node = BossBot.new(p, b); add_child(bot); bot.set("perfect", true); p.invulnerable = true
	b.moved.connect(func(k: StringName) -> void: _here2 = String(k)); p.revive(Transform3D(Basis(Vector3.UP, PI), Vector3(0, 8.05, -112.0))); p.auto = {"world": true}; _here = "scene"; _log = true; _us = Time.get_ticks_usec(); _pipe = pipes(); boot._meet()
	await _until(6.0, func() -> bool: return false); boot.director.skip(); await _until(12.0, func() -> bool: return not boot.busy)
	for ph: int in [1, 2]:
		if ph == 2: _here = "scene2"; b.phase = 1; b._break_phase(); await _until(5.0, func() -> bool: return false); boot.director.skip(); await _until(12.0, func() -> bool: return not boot.busy)
		if not String(A.boss).contains(str(ph)): continue
		_here = "phase%d" % ph; var all: Array = [["a_sweep_r", "a_sweep_l", "a_slam"], ["a_thrust", "a_spin"], ["a_upper", "a_leap"], ["a_stomp", "a_wings", "a_back"]] if ph == 1 else [["b_dash_1", "b_dash_2", "b_dash_3"], ["AIR"], ["b_flurry", "b_spin2"], ["b_fissure", "a_slam"], ["b_nova"]]
		if A.has("few"): all = all.slice(0, int(A.few))
		for q: Array in all:
			b.hp = maxf(b.hp, b.max_hp * (0.8 if ph == 1 else 0.4)); b.force(q, 0.0); var one := [0.0]
			await _until(float(A.get("secs", "9")), func() -> bool: p.invulnerable = true; p.sp = 100.0; bot.call("step", get_process_delta_time()); one[0] += get_process_delta_time(); return one[0] > 1.0 and not b.ai in [Boss.A.ATTACK, Boss.A.AIR])
	if String(A.boss).contains("v"): _here = "victory"; b.phase = 2; b._doom = HitInfo.new(); await _until(9.0, func() -> bool: return false)
	_log = false; print_stats()
var _here2 := ""
## --uidraw: which part of the interface costs time when it is drawn for the first time (the `draw` signal comes just before _draw: the gap to the next one is the price)
var _dr: Array = []
func _watch_ui() -> void:
	for q: Node in boot.ui.find_children("*", "CanvasItem", true, false): (q as CanvasItem).draw.connect(func() -> void: _dr.append([Time.get_ticks_usec(), "%s/%s" % [q.get_parent().name, (q.get_script().resource_path as String).get_file() if q.get_script() else String(q.name)]]))
func _ui_costs() -> void:
	_dr.append([Time.get_ticks_usec(), "end"]); var o := ""
	for i in _dr.size() - 1: var ms: float = (_dr[i + 1][0] - _dr[i][0]) / 1000.0; if ms > 5.0: o += "  %s %.1f" % [_dr[i][1], ms]
	if o != "": print("  UI ", _here, " ", _here2, o)
	_dr.clear()
func _until(secs: float, stop: Callable) -> void:
	var t := 0.0
	while t < secs and not stop.call(): await get_tree().process_frame; t += get_process_delta_time()
func print_stats() -> void:
	for k: String in S:
		var f: Array = S[k][0]; var g: Array = S[k][1]; if f.size() < 20: continue
		f.sort(); g.sort(); print("%-8s %5d frames   ms median %.1f  p95 %.1f  p99 %.1f  max %.1f  (%.0f fps, 1%% low %.0f)   gpu median %.1f p99 %.1f" % [k, f.size(), f[f.size() / 2], f[int(f.size() * 0.95)], f[int(f.size() * 0.99)], f[-1], 1000.0 / f[f.size() / 2], 1000.0 / f[int(f.size() * 0.99)], g[g.size() / 2], g[int(g.size() * 0.99)]])
class First extends Node: ## stamps through a frame: signal, first script, (last script = QaLook), before drawing, after drawing
	var done := Callable(); var t := 0; var m := {"sig": 0, "pre": 0, "post": 0, "last": 0, "def": 0}; var before := {}
	func _init() -> void: process_priority = -100000; process_mode = PROCESS_MODE_ALWAYS
	func _ready() -> void:
		get_tree().process_frame.connect(func() -> void: before = m.duplicate(); m.sig = Time.get_ticks_usec()); RenderingServer.frame_pre_draw.connect(func() -> void: m.pre = Time.get_ticks_usec()); RenderingServer.frame_post_draw.connect(func() -> void: m.post = Time.get_ticks_usec())
		var z := Last.new(); z.f = self; add_child(z)
	func _process(_d: float) -> void: t = Time.get_ticks_usec()
class Last extends Node: ## after every other script; then the deferred calls; then timers and tweens until the drawing begins
	var f: First
	func _init() -> void: process_priority = 100000; process_mode = PROCESS_MODE_ALWAYS
	func _process(_d: float) -> void: f.m.last = Time.get_ticks_usec(); (func() -> void: f.m.def = Time.get_ticks_usec(); if f.done.is_valid(): f.done.call()).call_deferred()
var _first := First.new(); var _many := {}
func _process(_d: float) -> void:
	if not _log: return
	var scr := (Time.get_ticks_usec() - _first.t) / 1000.0
	var n := Time.get_ticks_usec(); var ms := (n - _us) / 1000.0; _us = n; var r := get_viewport().get_viewport_rid(); var g := RenderingServer.viewport_get_measured_render_time_gpu(r) + (RenderingServer.viewport_get_measured_render_time_gpu(w.water.vp.get_viewport_rid()) if w.water.on else 0.0)
	if not S.has(_here): S[_here] = [[], []]
	S[_here][0].append(ms); S[_here][1].append(g)
	_many[_here] = int(_many.get(_here, 0)) + int(ms > float(A.get("slow", "24")))
	if ms > float(A.get("slow", "24")) and int(_many[_here]) <= int(A.get("lines", "8")): print("  SLOW %-7s %-10s cine %s z %.0f  %.1f ms  coroutines %.1f  scripts %.1f  | last frame: late scripts %.1f  deferred %.1f  tweens, timers %.1f  draw %.1f  after draw + physics %.1f | gpu %.1f  new pipelines %d  nodes %d" % [_here, _here2, str(boot.busy), p.global_position.z, ms, (_first.t - _first.m.sig) / 1000.0, scr, (_first.before.last - (n - int(ms * 1000.0))) / 1000.0, (_first.before.def - _first.before.last) / 1000.0, (_first.before.pre - _first.before.def) / 1000.0, (_first.before.post - _first.before.pre) / 1000.0, (_first.m.sig - _first.before.post) / 1000.0, g, pipes() - _pipe, Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
	_pipe = pipes()
## --ab: what each part of the picture costs, measured by switching it off (GPU ms, median of 60 frames)
func _med(n: int) -> float:
	var a: Array[float] = []; await fr(8)
	for k in n: await get_tree().process_frame; a.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()) + (RenderingServer.viewport_get_measured_render_time_gpu(w.water.vp.get_viewport_rid()) if w.water.on else 0.0))
	a.sort(); return a[n / 2]
func _ab() -> String:
	var e := w.mood.env; var m := w.mood; var vp := get_viewport(); var grass: Array = m.quality.foliage; var om: Array = w.find_children("*", "OmniLight3D", true, false).filter(func(l: OmniLight3D) -> bool: return l.visible)
	var T: Dictionary = {
		"ssao": func(on: bool) -> void: e.ssao_enabled = on, "ssil": func(on: bool) -> void: e.ssil_enabled = on, "glow": func(on: bool) -> void: e.glow_enabled = on, "volfog": func(on: bool) -> void: e.volumetric_fog_enabled = on,
		"sunshadow": func(on: bool) -> void: m.sun.shadow_enabled = on, "firesh": func(on: bool) -> void: m.quality.set_process(on); (func() -> void: for l in m.quality.lamps: if is_instance_valid(l): l.shadow_enabled = false).call(), "omnis": func(on: bool) -> void: for l: OmniLight3D in om: if is_instance_valid(l): l.visible = on,
		"rays": func(on: bool) -> void: m.air.rays.visible = on, "grass": func(on: bool) -> void: for g: Array in grass: g[0].visible = on, "vfx": func(on: bool) -> void: for q: Node in Vfx.get_children(): if q is Node3D: q.visible = on,
		"look": func(on: bool) -> void: w._look.visible = on, "fsr2": func(on: bool) -> void: vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2 if on else Viewport.SCALING_3D_MODE_BILINEAR, "player": func(on: bool) -> void: p.visible = on}
	if A.has("tune"):
		var small: Array = w._look.get_children().filter(func(n: Node) -> bool: return n is MeshInstance3D and (n as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON and (n as MeshInstance3D).get_aabb().size.length() < 1.6)
		var mms: Array = w._look.get_children().filter(func(n: Node) -> bool: return n is MultiMeshInstance3D and (n as MultiMeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON)
		var q := func(l: Array) -> Callable: return func(on: bool) -> void: for n: GeometryInstance3D in l: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		print("    small casters ", small.size(), "  multimesh casters ", mms.size())
		T = {"small_sh": q.call(small), "mm_sh": q.call(mms), "far80": func(on: bool) -> void: m.sun.directional_shadow_max_distance = 120.0 if on else 80.0, "split2": func(on: bool) -> void: m.sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS if on else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS,
			"filter3": func(on: bool) -> void: RenderingServer.directional_soft_shadow_filter_set_quality(4 if on else 3), "atlas2k": func(on: bool) -> void: RenderingServer.directional_shadow_atlas_set_size(4096 if on else 2048, true), "lod2": func(on: bool) -> void: vp.mesh_lod_threshold = 1.0 if on else 2.0, "lod4": func(on: bool) -> void: vp.mesh_lod_threshold = 1.0 if on else 4.0, "foe": func(on: bool) -> void: m.foe.visible = on, "fill": func(on: bool) -> void: m.fill.visible = on,
			"blend": func(on: bool) -> void: m.sun.directional_shadow_blend_splits = on, "blur": func(on: bool) -> void: m.sun.shadow_blur = m.sun.shadow_blur * (2.0 if on else 0.5), "sunshadow": func(on: bool) -> void: m.sun.shadow_enabled = on, "sun": func(on: bool) -> void: m.sun.visible = on, "terrain": func(on: bool) -> void: for n: Node in w._look.get_children(): if n is MeshInstance3D and (n as MeshInstance3D).mesh.get_surface_count() > 0 and (n as MeshInstance3D).mesh.surface_get_material(0) == w.material("terrain"): (n as MeshInstance3D).visible = on}
	var base := await _med(60); var s := "base %.2f " % base
	for k: String in T: (T[k] as Callable).call(false); var x := await _med(60); (T[k] as Callable).call(true); s += " %s -%.2f" % [k, base - x]
	return s + "  again %.2f" % (await _med(60))
