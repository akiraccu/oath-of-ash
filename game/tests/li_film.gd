extends Node3D
## The way through the light: grave, flame, bridge, ward, steps, mist, black water, burning nave. Real level, real camera, real foes and boss, bots hold the pad.
##   --part=012345678   --time (no film: prints every frame that took longer than 14 ms of real time)   Record: X="--write-movie out.avi" RES=1920x1080 gd.sh run ...
var p: Player; var c: SoulsCamera; var w: World; var b: Boss; var bot: BossBot; var foe: Enemy; var A := {}; var veil: ColorRect; var ui: Node; var T := 0.0; var _us := 0; var _here := "load"; var S := {}; var _on := false
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	var cl := CanvasLayer.new(); cl.layer = 99; add_child(cl); veil = ColorRect.new(); veil.color = Color.BLACK; veil.set_anchors_preset(Control.PRESET_FULL_RECT); cl.add_child(veil); seed(4); Game.progress = Game.fresh(); Game.progress.ash = 240
	if A.has("q"): Settings.v.quality = int(A.q)
	w = (load("res://world/world.tscn") as PackedScene).instantiate(); w.auto_area = false; w.with_foes = false; add_child(w)
	while not w.ready_: await get_tree().process_frame
	ui = (load("res://ui/ui.tscn") as PackedScene).instantiate(); add_child(ui); Enemy.warm()
	p = Player.new(); add_child(p); Game.player = p; p.auto = {"world": true}; p.global_transform = w.spawn; c = SoulsCamera.new(); c.target = p; add_child(c); await fr(8); Game.state = Game.State.PLAYING; await Vfx.warmup(c.cam)
	var h: Transform3D = (load("res://cutscene/boss_scenes.gd") as GDScript).call("home"); b = Boss.new(); add_child(b); b.arena_center = w.arena_center; b.arena_radius = w.arena_radius; b.rng.seed = 4; b.dormant(Transform3D(h.basis.rotated(Vector3.UP, PI), h.origin)); bot = BossBot.new(p, b); add_child(bot); bot.perfect = true; bot.rng.seed = 9
	b.visible = false; b.process_mode = Node.PROCESS_MODE_DISABLED; await fr(4); _us = Time.get_ticks_usec(); print("FILM START frame ", Engine.get_process_frames()); var parts: String = A.get("part", "012345678")
	if "0" in parts: Sfx.music("explore", 0.5); await _open(Vector3(2.7, 14.95, 151.5), 184, -0.02, "hill"); await go([Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-7.5, 131)], 3.0); await _close()
	if "1" in parts: await _open(Vector3(-1.4, 1.0, 97.9), 232, -0.10, "hill", 28); await tap("interact", 2.4); await _close()
	if "2" in parts: await _open(Vector3(0.2, 0, 70), 180, -0.03, "bridge"); await go([Vector2(0, 60), Vector2(-0.3, 30)], 3.0, true); await _close()
	if "3" in parts: await _open(Vector3(0, 0, 13.6), 180, -0.10, "ward"); await go([Vector2(0, 4), Vector2(-1.5, -3), Vector2(-4.4, -6.6)], 2.9); await _close()
	if "4" in parts:
		foe = Enemy.spawn("vigil", Transform3D(Basis(), Vector3(0.4, 4.05, -63.0)), self, {}); await _open(Vector3(0, 4.0, -53.6), 180, -0.05, "steps"); await go([Vector2(0, -58)], 1.1); c.set_lock(foe); await duel(3.8); await _close(); foe.queue_free(); c.set_lock(null)
	if "5" in parts: await _open(Vector3(0.0, 8.0, -105.6), 180, 0.0, "nave"); Sfx.music("", 2.0); await go([Vector2(0.0, -108.6)], 0.55); await tap("interact", 2.75); w.set_mood("arena1", 1.0); await go([Vector2(0, -133)], 2.2); await _close()
	if "w" in parts: # four awake foes in the ward, only for measuring
		var four: Array[Enemy] = []; for q: Array in [["bones", 1.6, -4.0], ["bones", -1.8, -4.6], ["vigil", 3.2, -7.0], ["cantor", -0.6, -10.5]]: four.append(Enemy.spawn(q[0], Transform3D(Basis(), Vector3(q[1], -3.95, q[2])), self, {}))
		await _open(Vector3(0, -4.0, 1.0), 180, -0.06, "ward"); _here = "ward x%d" % four.size(); foe = four[0]; c.set_lock(foe); await duel(9.0); await _close(); for e: Enemy in four: if is_instance_valid(e): e.queue_free()
		c.set_lock(null)
	if "6" in parts: await stage(1); await act([["a_sweep_r", "a_slam"]]); await _close()
	if "7" in parts: await stage(2); await act([["b_dash_1", "b_dash_2", "b_dash_3"], ["AIR"]]); await _close()
	for k: String in S:
		var f: Array = S[k][0]; var g: Array = S[k][1]; if f.size() < 30: continue
		f.sort(); g.sort(); print("%-8s %4d frames   frame ms  median %.1f  p99 %.1f  max %.1f   gpu ms  median %.1f  p99 %.1f  max %.1f" % [k, f.size(), f[f.size() / 2], f[int(f.size() * 0.99)], f[-1], g[g.size() / 2], g[int(g.size() * 0.99)], g[-1]])
	await fr(8); print("FILM END frame ", Engine.get_process_frames(), "  t=%.1f" % T); get_tree().quit()
func _process(_d: float) -> void:
	if not A.has("time") or _us == 0: return
	var n := Time.get_ticks_usec(); var ms := (n - _us) / 1000.0; _us = n
	if veil.color.a < 0.01: # GPU and frame statistics of what the player really sees
		var r := get_viewport().get_viewport_rid(); if not _on: _on = true; RenderingServer.viewport_set_measure_render_time(r, true); if w.water: RenderingServer.viewport_set_measure_render_time(w.water.vp.get_viewport_rid(), true)
		if not S.has(_here): S[_here] = [[], []]
		S[_here][0].append(ms); S[_here][1].append(RenderingServer.viewport_get_measured_render_time_gpu(r) + (RenderingServer.viewport_get_measured_render_time_gpu(w.water.vp.get_viewport_rid()) if w.water.on else 0.0))
	if ms > 20.0: print("SPIKE %-8s t %.2f  %.1f ms   script %.1f  physics %.1f  gpu %.1f  pipelines %d  nodes %d" % [_here, T, ms, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_DRAW) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SPECIALIZATION) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SURFACE) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_MESH), Performance.get_monitor(Performance.OBJECT_NODE_COUNT)])
func _open(at: Vector3, yaw: float, pitch: float, m: String, side := 0.0) -> void:
	var n: Variant = ui.get("notes"); if n: n.area = {}; n.bk = &""; n.items = []
	_here = m; Vfx.clear(); c.set_lock(null); p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at + Vector3.UP * 0.04)); p.auto = {"world": true}; w.set_mood(m, 0.0)
	var am: Dictionary = World.AMB.get({"arena1": "arena", "arena2": "arena"}.get(m, m), {}); var beds := {}; for k: String in am: if Sfx.has(k): beds[k] = am[k]
	Sfx.ambience(beds, 0.4); await fr(3); c.snap(); c.yaw += deg_to_rad(side); c.pitch = pitch; print("PART ", m, " frame ", Engine.get_process_frames(), " t=%.1f" % T); await fr(7); create_tween().tween_property(veil, "color:a", 0.0, 0.3)
func _close() -> void: await create_tween().tween_property(veil, "color:a", 1.0, 0.25).finished; p.auto = {"world": true}
func go(pts: Array, secs: float, sprint := false) -> void:
	var t := 0.0; var k := 0; var v := Vector2.ZERO; var first := true
	while t < secs:
		var to: Vector2 = pts[k] - Vector2(p.global_position.x, p.global_position.z)
		if to.length() < 1.2 and k < pts.size() - 1: k += 1; continue
		v = v.lerp(to.normalized() if to.length() > 0.5 else Vector2.ZERO, 0.12); p.auto = {"world": true, "move": v if v.length() < 0.98 else v.normalized(), "hold": {"dodge": sprint}, "press": {"dodge": sprint and first}}; first = false
		if v.length() > 0.2: c.yaw = lerp_angle(c.yaw, atan2(-v.x, -v.y), 0.025)
		await get_tree().process_frame; t += get_process_delta_time(); T += get_process_delta_time()
	if pts.size() and p.auto.has("move"): p.auto = {"world": true, "move": v}
func tap(btn: String, secs: float) -> void:
	await fr(20); p.auto = {"world": true, "press": {btn: true}}; await fr(1); p.auto = {"world": true}; var t := 0.0
	while t < secs: await get_tree().process_frame; t += get_process_delta_time(); T += get_process_delta_time()
func duel(secs: float) -> void: # keeps the distance, steps aside when he swings, answers once
	var t := 0.0; var hit := 0.0
	while t < secs:
		await get_tree().process_frame; var d := get_process_delta_time(); t += d; T += d; hit -= d; var u := (foe.global_position - p.global_position).slide(Vector3.UP); var L := u.length(); u /= maxf(L, 0.1); var s := u.cross(Vector3.UP); var a := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}}
		if foe.ai == Enemy.A.ATTACK and L < 4.2 and hit <= 0.0: a.press["dodge"] = true; a.move = Vector2(s.x, s.z); hit = 0.9
		elif L > 2.3: a.move = Vector2(u.x, u.z) * 0.85
		elif hit <= 0.0 and foe.ai != Enemy.A.ATTACK: a.press["attack"] = true; hit = 0.55
		p.auto = a
func stage(ph: int) -> void:
	_here = "arena%d" % ph; var h: Transform3D = (load("res://cutscene/boss_scenes.gd") as GDScript).call("home"); var f := -h.basis.z; Vfx.clear(); w.set_mood(_here, 0.0); w.fire_ring(ph == 2); b.visible = true; b.process_mode = Node.PROCESS_MODE_INHERIT
	b.global_transform = Transform3D(h.basis.rotated(Vector3.UP, PI), h.origin); p.revive(Transform3D(Basis(Vector3.UP, atan2(-f.x, -f.z)), h.origin + f * (8.5 if ph == 1 else 9.0) + Vector3.UP * 0.04)); p.auto = {"world": true}; bot.forget_fight()
	if ph == 1: b.start_fight(); Sfx.music("boss1", 0.1)
	else: b.ignite(); b.begin_phase2(); Sfx.music("boss2", 0.1)
	b.hold_ai = true; c.set_lock(null); c.snap(); await fr(2); c.set_lock(b); print("PART ", _here, " frame ", Engine.get_process_frames(), " t=%.1f" % T); await fr(16 if ph == 1 else 34); create_tween().tween_property(veil, "color:a", 0.0, 0.35); await run(0.45)
func run(s: float) -> void:
	var t0 := T
	while true:
		await get_tree().process_frame; T += get_process_delta_time(); bot.step(get_process_delta_time())
		if T - t0 >= s: return
func act(list: Array) -> void:
	for m: Array in list:
		var t0 := T
		while T - t0 < 0.7 and p.sp < 60.0: await run(0.0)
		b.force(m.duplicate(), 0.0); await run(0.2); t0 = T; var seen := false
		while T - t0 < 9.0:
			await run(0.0); seen = seen or b.ai in [Boss.A.STAGGER, Boss.A.VICTIM, Boss.A.ATTACK, Boss.A.AIR]
			if seen and b.ai == Boss.A.THINK: break
