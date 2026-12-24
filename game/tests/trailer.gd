extends Node
## Trailer camera: the real game without HUD, subtitles, letterbox or voices, filmed from free lenses.
##   -- --test --save=user://trailer.json --shots=hill,bridge,... [--probe=6 --w=640] | [--film=C:/dir --slow]  [--q=3]
## probe: a contact sheet user://shots/tr_<name>.jpg per shot.  film: <dir>/<name>/00000.jpg ... at the size of the window.
var A := {}; var boot: Boot; var w: World; var p: Player; var b: Boss; var D: Director; var cam: Camera3D; var bot: BossBot
var on := false; var shot: Cine.Shot; var t := 0.0; var secs := 0.0; var nm := ""; var n := 0; var slow := 1.0; var stills: Array[Image] = []; var next := 0.0; var every := 0.0; var steps := Callable(); var jobs: Array[int] = []; var show_title := false; var noise := FastNoiseLite.new(); var _stamp := 0.0; var shake := 0.0; var back := Vector3.BACK
const WIN := {"hill": [[0.0, 4.4]], "descent": [[0.3, 3.7]], "bridge": [[0.3, 3.9]], "rampart": [[1.5, 3.8]], "ward": [[0.0, 2.2]], "steps": [[0.0, 2.6]], "oath": [[0.0, 2.4]], "meet": [[10.4, 14.6], [21.2, 24.4]], "sweep": [[0.3, 2.5]], "leap": [[0.1, 2.6]], "burn": [[10.9, 14.2]], "dash": [[0.8, 3.1]], "spin": [[0.5, 2.7]], "air": [[1.0, 3.6]], "nova": [[1.5, 3.8]], "card": [[0.0, 4.6]]}
const DT := 1.0 / 60.0; const K := preload("res://ui/kit.gd")

func fr(k: int) -> void: for i in k: await get_tree().process_frame
func _ready() -> void:
	process_priority = 56 # after souls camera (50) and director (55), before the mirror of the water (70)
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	seed(7); noise.frequency = 1.0; noise.fractal_octaves = 3; Settings.v.quality = int(A.get("q", "3")); Settings.v.subtitles = 0; Settings.v.shake = float(A.get("shake", "0.35")); AudioServer.set_bus_mute(0, true)
	if A.has("size"): var W := get_window(); W.borderless = true; await fr(2); W.size = Vector2i(int(String(A.size).get_slice("x", 0)), int(String(A.size).get_slice("x", 1))); W.position = Vector2i(-6000, 100); await fr(2); print("window ", W.size, " picture ", get_viewport().get_texture().get_size())
	Events.shake.connect(func(k: float, o: Vector3) -> void: if on: shake = clampf(shake + k * 0.7 * (1.0 if o == Vector3.INF else clampf(1.25 - cam.global_position.distance_to(o) / 30.0, 0.0, 1.0)), 0.0, 0.8))
	boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); add_child(boot); await boot.at_title; D = boot.director
	var want := String(A.get("shots", "hill")).split(",", false)
	if "logo" in want: await s_logo(); want.remove_at(want.find("logo"))
	else: boot.score._shown = {"arena": true, "hill": true}; boot._on_continue(); await boot.in_game
	while boot.busy: await get_tree().process_frame
	w = Game.world; p = Game.player; b = Game.boss; cam = Game.cam.cam; bot = BossBot.new(p, b); add_child(bot); bot.perfect = true; bot.rng.seed = 9; p.invulnerable = true; p.owned = ["ls", "gs", "kt"]; Vfx.ash_fall(0.6, 0.2)
	for e: Node in w.enemies: if is_instance_valid(e): e.queue_free() # empty streets: a foe stands only where a shot asks for one
	w.enemies.clear(); await fr(4)
	for s: String in want:
		print("SHOT ", s, "  ", Time.get_ticks_msec() / 1000); seed(hash(s)); await call("s_" + s); on = false; Engine.time_scale = 1.0; slow = 1.0; Engine.physics_ticks_per_second = 60; steps = Callable(); release()
	await done()
func in_win(T: float) -> bool: return not WIN.has(nm) or WIN[nm].any(func(q: Array) -> bool: return T >= q[0] - 0.001 and T <= q[1])
func done() -> void:
	for j in jobs: WorkerThreadPool.wait_for_task_completion(j)
	print("TRAILER END"); get_tree().quit()
func _ui() -> void: # nothing written on the picture
	if boot == null or boot.ui == null or D == null: return
	for k: String in boot.ui.layers: if k != "bright": (boot.ui.layers[k] as CanvasLayer).visible = show_title and k == "title"
	for q: Node in D.get_children(): if q is CanvasLayer and (q as CanvasLayer).layer == 36: (q as CanvasLayer).visible = false
func hold() -> void: ## takes the lens, the game itself goes on
	if D._keep.is_empty(): D._take()
	cam = Game.cam.cam; cam.attributes = D.attr
func release() -> void: D._give()
## Films `len_` real seconds. o: k (camera keys like in Cine), hand, ease, focus, blur, exposure, slow (time scale), pre (seconds the scene runs before the first frame), step (called every frame with seconds)
func take(name_: String, len_: float, o: Dictionary) -> void:
	hold(); var c := Cine.new(name_, len_); shot = c.shot(0.0, o); shot.t1 = len_; slow = o.get("slow", 1.0); steps = o.get("step", Callable()); t = -float(o.get("pre", 0.0)); secs = len_; nm = name_; n = 0; next = 0.0; every = len_ / maxf(1.0, float(A.get("probe", "6")) - 1.0); stills.clear(); shake = 0.0
	if slow < 1.0: Engine.physics_ticks_per_second = roundi(60.0 / slow)
	on = true
	while on: await get_tree().process_frame
	if stills: _sheet()
func _sheet() -> void:
	var W := int(A.get("w", "640")); var H := W * 9 / 16; var c := 3; var sh := Image.create(W * c, H * ceili(float(stills.size()) / c), false, Image.FORMAT_RGB8)
	for i in stills.size(): stills[i].convert(Image.FORMAT_RGB8); sh.blit_rect(stills[i], Rect2i(0, 0, W, H), Vector2i(i % c * W, i / c * H))
	DirAccess.make_dir_recursive_absolute("user://shots"); sh.save_jpg("user://shots/tr_%s.jpg" % nm, 0.9)
func _process(d: float) -> void:
	_ui()
	if not on: return
	if t > secs: on = false; return
	Engine.time_scale = slow # the hit pause of the game would break the slow motion
	if steps.is_valid(): steps.call(t)
	_aim()
	if t >= 0.0:
		if A.has("film") and in_win(t): _stamp = t; RenderingServer.frame_post_draw.connect(_grab, CONNECT_ONE_SHOT)
		elif not A.has("film") and t >= next - 0.001: next += every; RenderingServer.frame_post_draw.connect(_still, CONNECT_ONE_SHOT)
	t += DT
func _aim() -> void:
	var T := maxf(t, 0.0); var e := shot.eval(T); var x: Transform3D = e[0]; var fov: float = e[1]; var h := shot.hand * fov / 40.0; var q := t + 20.0; var a := D.attr
	if h > 0.0: x.basis = x.basis * Basis.from_euler(Vector3(noise.get_noise_2d(q * 0.32, 3.0), noise.get_noise_2d(q * 0.32, 57.0), noise.get_noise_2d(q * 0.25, 91.0) * 0.6) * 0.022 * h)
	if shake > 0.0: shake = maxf(0.0, shake - DT * 0.9); x.basis = x.basis * Basis.from_euler(Vector3(noise.get_noise_2d(q * 13.0, 201.0), noise.get_noise_2d(q * 13.0, 233.0), noise.get_noise_2d(q * 13.0, 271.0) * 0.7) * 0.055 * shake * shake * fov / 45.0)
	a.exposure_multiplier = (D._src.exposure_multiplier if D._src else 1.0) * shot.exposure
	cam.global_transform = x; cam.fov = fov; cam.h_offset = 0.0; cam.v_offset = 0.0; var fd := shot.focus_at(T, x); var f := fd > 0.0 and shot.blur > 0.001; a.dof_blur_near_enabled = f; a.dof_blur_far_enabled = f
	if f: a.dof_blur_amount = shot.blur; a.dof_blur_far_distance = fd * 1.10; a.dof_blur_far_transition = maxf(0.05, fd * 2.2); a.dof_blur_near_distance = fd * 0.90; a.dof_blur_near_transition = maxf(0.03, fd * 0.62)
func _still() -> void: var im := get_viewport().get_texture().get_image(); im.resize(int(A.get("w", "640")), int(A.get("w", "640")) * 9 / 16, Image.INTERPOLATE_LANCZOS); stills.append(im)
func _grab() -> void:
	var im := get_viewport().get_texture().get_image(); var dir := String(A.film) + "/" + nm
	if n == 0: DirAccess.make_dir_recursive_absolute(dir); print("size ", im.get_size())
	var path := "%s/%05d.jpg" % [dir, roundi(_stamp * 60.0)]; n += 1
	jobs.append(WorkerThreadPool.add_task(func() -> void: im.convert(Image.FORMAT_RGB8); im.save_jpg(path, 0.96)))
	if jobs.size() > 14: WorkerThreadPool.wait_for_task_completion(jobs.pop_front())

# ---------------------------------------------------------------- places
func put(at: Vector3, yaw: float, mood: String) -> void: ## the hero stands somewhere else, the light goes with him
	Vfx.clear(); Game.cam.set_lock(null); p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at + Vector3.UP * 0.04)); p.invulnerable = true; p.auto = {"world": true}; w.auto_area = false; w.set_mood(mood, 0.0); boot.set_process(true); await fr(4)
func walk(dir: Vector2, sprint := false) -> Callable: return func(T: float) -> void: p.auto = {"world": true, "move": dir, "hold": {"sprint": true} if sprint else {}, "press": {}}
func P(o: Vector3) -> Callable: return func() -> Vector3: return p.global_position + o

class Card extends Control: ## the burning name of the game, nothing else on it
	var tt := 0.0; var logo: ColorRect; var y := 0.5; const LW := 1500.0
	func _ready() -> void: set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); logo = UiTitle.make_logo(); add_child(logo)
	func go(T: float) -> void:
		tt = T; var vp := get_viewport_rect().size; logo.size = Vector2(LW, LW * 0.25); logo.position = Vector2((vp.x - LW) * 0.5, vp.y * y - LW * 0.125); UiTitle.drive(logo.material, T * 1.75, 0.35); logo.material.set_shader_parameter("fade", 1.0); logo.material.set_shader_parameter("noise", K.tex("noise")); queue_redraw()
	func _draw() -> void:
		var vp := get_viewport_rect().size; var cx := vp.x * 0.5; var jy := logo.position.y + LW * 0.265; var jl := K.ss(1.35, 2.2, tt); var k := (tt - 1.35) / 1.0; var e := K.ss(0.0, 0.8, tt); K.band(self, Rect2(cx - 1050, vp.y * y - 260, 2100, 520), Color(0, 0, 0, 0.40 * e))
		K.mtxt(self, "jpbM", 46.0, "灰の誓い", Vector2(cx, jy), Color(0, 0, 0, 0.8 * jl), 0.5, 22.0, 1.0, 14); K.mtxt(self, "jpbM", 46.0, "灰の誓い", Vector2(cx, jy), K.a(K.BONE.lerp(K.GILT, 0.45), jl), 0.5, 22.0)
		for q: float in [-1.0, 1.0]: K.rule(self, Vector2(cx + q * 166, jy - 16), Vector2(cx + q * (166 + 280 * K.out3(clampf(k, 0.0, 1.0))), jy - 16), 1.8, K.a(K.GILT, jl), 0.0, 0.8); K.diamond(self, Vector2(cx + q * 158, jy - 16), 4.4, K.a(K.GILT, jl))
func s_card() -> void:
	await put(Vector3(-0.6, 15.0, 152.0), 180, "hill"); p.visible = false; var cl := CanvasLayer.new(); cl.layer = 30; add_child(cl); var c := Card.new(); c.y = float(A.get("ly", "0.52")); cl.add_child(c)
	await take("card", 4.6, {"world": true, "pre": 1.5, "hand": 0.06, "ease": 0.3, "step": func(T: float) -> void: c.go(maxf(T, 0.0)), "k": [[Vector3(0.0, 19.4, 152.0), Vector3(0.0, float(A.get("cy", "24.2")), 100.0), 36.0], [Vector3(0.0, 19.9, 148.5), Vector3(0.0, float(A.get("cy", "24.2")) + 0.1, 100.0), 34.5]]}); cl.queue_free(); p.visible = true
func s_logo() -> void: ## end of the opening: the knight before the valley, the name of the game appears
	boot._on_new(); await _wait_busy(); D.speed = 20.0
	while D.T < 71.0: await get_tree().process_frame
	D.speed = 1.0; nm = "logo"; stills.clear(); n = 0; next = 72.0; every = 6.0 / maxf(1.0, float(A.get("probe", "6")) - 1.0)
	while D.busy and D.T < 78.0:
		if D.T >= 72.0:
			if A.has("film"): RenderingServer.frame_post_draw.connect(_grab, CONNECT_ONE_SHOT)
			elif not A.has("film") and D.T >= next: next += every; RenderingServer.frame_post_draw.connect(_still, CONNECT_ONE_SHOT)
		await get_tree().process_frame
	if stills: _sheet()
	await boot.in_game
func _wait_busy() -> void: while not D.busy: await get_tree().process_frame

func s_hill() -> void: ## graves in the foreground, the lens rises, eclipse and cathedral behind the valley
	await put(Vector3(-0.6, 15.0, 152.0), 180, "hill"); p.visible = false
	await take("hill", 4.4, {"world": true, "pre": 1.5, "hand": 0.10, "ease": 0.45, "k": [[Vector3(1.9, 16.6, 157.0), Vector3(-0.4, 23.5, 100.0), 41.0], [Vector3(0.9, 18.7, 155.0), Vector3(0.0, 23.8, 100.0), 38.0]]}); p.visible = true
func s_descent() -> void: ## behind the knight down the path
	await put(Vector3(1.8, 14.95, 150.5), 185, "hill")
	await take("descent", 4.2, {"world": true, "pre": 1.2, "hand": 0.18, "ease": 0.4, "step": walk(Vector2(-0.25, -0.62)), "k": [[P(Vector3(1.35, 1.65, 4.5)), P(Vector3(-0.5, 2.45, -6.0)), 47.0], [P(Vector3(0.6, 2.25, 5.3)), P(Vector3(-0.15, 3.2, -8.0)), 47.0]]})
func s_bridge() -> void: ## flight along the bridge, past the running knight, the castle opens
	await put(Vector3(0.6, 0.05, 57.0), 180, "bridge")
	await take("bridge", 4.2, {"world": true, "pre": 1.0, "hand": 0.12, "ease": 0.4, "step": walk(Vector2(0, -1), true), "k": [[Vector3(0.2, 1.5, 66.0), Vector3(0, 5.2, 30.0), 50.0], [Vector3(-0.3, 4.6, 55.0), Vector3(0, 8.2, 10.0), 49.0], [Vector3(0.0, 10.5, 45.0), Vector3(0, 12.5, -20.0), 48.0]]})
func s_ward() -> void: ## the great tree in the sunken court
	await put(Vector3(1.2, -3.95, 1.8), 205, "ward")
	await take("ward", 4.0, {"world": true, "pre": 1.2, "hand": 0.15, "ease": 0.4, "step": walk(Vector2(-0.30, -0.42)), "k": [[P(Vector3(1.5, 0.55, 3.4)), Vector3(-4.0, 1.2, -12.0), 47.0], [P(Vector3(0.9, 1.0, 4.4)), Vector3(-4.2, 2.6, -12.0), 48.0]]})
func s_rampart() -> void:
	await put(Vector3(24.2, 4.05, 40.5), 180, "rampart")
	await take("rampart", 4.0, {"world": true, "pre": 1.2, "hand": 0.15, "ease": 0.4, "step": walk(Vector2(0, -0.62)), "k": [[P(Vector3(-0.5, 1.7, 4.0)), P(Vector3(1.0, 3.0, -9.0)), 47.0], [P(Vector3(0.1, 2.6, 5.0)), P(Vector3(1.2, 4.0, -10.0)), 47.0]]})
func s_steps() -> void: ## fire bowls left and right, the front of the cathedral grows
	await put(Vector3(-0.6, 4.05, -58.6), 180, "steps")
	await take("steps", 4.0, {"world": true, "pre": 1.0, "hand": 0.15, "ease": 0.4, "step": walk(Vector2(0.05, -0.62)), "k": [[Vector3(1.7, 4.5, -54.6), Vector3(0, 8.8, -95.0), 50.0], [Vector3(0.5, 6.6, -55.6), Vector3(0, 13.0, -95.0), 52.0]]})

# ---------------------------------------------------------------- blades
var foe: Enemy
func _cues(list: Array, T: float, st: Array) -> void:
	var pr := {}
	while st[0] < list.size() and T >= float(list[st[0]][0]):
		if list[st[0]][1] != "": pr[list[st[0]][1]] = true
		st[1] = list[st[0]][2]; st[0] += 1
	p.auto = {"world": true, "move": st[1], "press": pr, "hold": {}}
func _weak(T: float) -> void: ## the first blow makes him reel, the thrust fells him
	if not is_instance_valid(foe) or foe.dead: return
	if T > float(A.get("wind", "-0.5")) and foe._last == "": foe._begin_attack(foe.attack_named(String(A.get("atk", "a_slam"))))
	if T > 0.5: foe.poise = minf(foe.poise, 1.0)
	if T > float(A.get("fell", "1.35")): foe.hp = minf(foe.hp, 1.0)
func s_oath() -> void: ## the longsword takes fire and falls on a grave guard, before the windows of the cathedral
	await put(Vector3(-0.2, 4.05, -57.2), 180, "steps"); p.equip("ls", true); foe = Enemy.spawn("vigil", Transform3D(Basis(), Vector3(0.0, 4.05, float(A.get("foe", "-59.2")))), self, {}); await fr(6); foe.target = p
	var st := [0, Vector2.ZERO]; var L := [[-0.1, "art", Vector2(0, -0.6)], [1.9, "attack", Vector2(0, -0.8)], [2.5, "attack", Vector2(0, -0.8)]]
	await take("oath", 3.6, {"world": true, "pre": 0.6, "hand": 0.25, "ease": 0.3, "slow": float(A.get("slow", "0.6")), "step": func(T: float) -> void: _weak(T); _cues(L, T, st), "k": [[Vector3(3.0, 4.55, -57.0), Vector3(-0.3, 5.75, -59.4), 44.0], [Vector3(2.3, 4.7, -55.9), Vector3(-0.2, 5.7, -59.6), 42.0]]}); foe.queue_free()
func s_katana() -> void: ## one step through him
	await put(Vector3(0.0, 4.05, -56.4), 180, "steps"); p.equip("kt", true); foe = Enemy.spawn("bones", Transform3D(Basis(), Vector3(0.0, 4.05, -60.2)), self, {}); await fr(6)
	var st := [0, Vector2.ZERO]; var L := [[0.2, "art", Vector2(0, -0.6)]]
	await take("katana", 3.2, {"world": true, "pre": 0.6, "hand": 0.25, "ease": 0.3, "slow": float(A.get("slow", "0.6")), "step": func(T: float) -> void: _cues(L, T, st), "k": [[Vector3(-2.6, 4.7, -62.8), Vector3(0.1, 5.1, -58.4), 46.0], [Vector3(-2.2, 4.6, -63.4), Vector3(0.1, 5.2, -59.0), 44.0]]}); foe.queue_free(); p.equip("ls", true)

# ---------------------------------------------------------------- the seraph
var I := Transform3D(); var mid := Vector3.ZERO; var _seen := -1.0
func M(o: Vector3) -> Callable: return func() -> Vector3: return mid + I.basis * o ## offset from the (smoothed) middle between the two, +z = towards the gate, -z = eclipse
var chest := Vector3.ZERO
func V(k: float, o: Vector3) -> Callable: return func() -> Vector3: return (mid + Vector3.UP * 1.6).lerp(chest, k) + I.basis * o ## look point: between the duel (0) and his chest (1)
func Q(o: Vector3) -> Callable: return func() -> Vector3: return p.global_position + Basis(Vector3.UP, atan2(back.x, back.z)) * o ## behind the knight, away from the seraph
func scene_(name_: String, from: float, to: float) -> void: ## seconds of a real cutscene, without words
	nm = name_; stills.clear(); n = 0; next = from; every = (to - from) / maxf(1.0, float(A.get("probe", "6")) - 1.0)
	while not D.busy: await get_tree().process_frame
	D.speed = 8.0 if from > 2.0 else 1.0
	while D.busy and D.T < to:
		if D.T >= from - 1.2: D.speed = 1.0
		if D.T >= from:
			if A.has("film") and in_win(D.T): _stamp = D.T; RenderingServer.frame_post_draw.connect(_grab, CONNECT_ONE_SHOT)
			elif not A.has("film") and D.T >= next - 0.001: next += every; RenderingServer.frame_post_draw.connect(_still, CONNECT_ONE_SHOT)
		await get_tree().process_frame
	if stills: _sheet()
func _win(d1: float, d2: float) -> Array: return [float(A.get("from", str(d1))), float(A.get("to", str(d2)))]
func at_door() -> void: var a := CineBoss.mark("arena", Transform3D()); p.revive(CineBoss.facing(a.origin + Vector3(0, 0, 16), Vector3(0, 0, -1))); p.equip("ls", true); w.auto_area = true; await fr(4)
func s_meet() -> void: await at_door(); boot._meet(); var q := _win(5.6, 24.6); await scene_("meet", q[0], q[1]); D.skip(); while boot.busy: await get_tree().process_frame
func s_burn() -> void:
	if not boot._fight: Game.progress.flags["boss_met"] = true; await at_door(); boot._meet(); await _idle(); await fr(40)
	b._break_phase(); var q := _win(0.0, 14.4); await scene_("burn", q[0], q[1]); D.skip(); await _idle()
func s_fall() -> void:
	if not boot._fight: Game.progress.flags["boss_met"] = true; await at_door(); boot._meet(); await _idle(); await fr(40)
	b.ignite(); b.begin_phase2(); w.set_mood("arena2", 0.0); w.fire_ring(true); await fr(70); b.dead = true; b.hp = 0.0; b.on_death(null); var q := _win(0.0, 22.0); await scene_("fall", q[0], q[1])
func _idle() -> void:
	await fr(2)
	while boot.busy: await get_tree().process_frame
## A piece of the real fight: his moves are ordered, the knight is played by the bot, the lens is free.
func fight(name_: String, len_: float, ph: int, gap: float, moves: Array, when: float, o: Dictionary) -> void:
	Game.progress.flags["boss_met"] = true; boot._fight = true; boot.busy = false; w.auto_area = false; var h := CineBoss.home(); I = CineBoss.facing(h.origin, -h.basis.z); Vfx.clear(); b.visible = true; b.process_mode = Node.PROCESS_MODE_INHERIT; b.directed = true
	w.set_mood("arena%d" % ph, 0.0); w.fire_ring(ph == 2); b.global_transform = I; p.revive(CineBoss.facing(I * Vector3(0, 0.04, gap), -I.basis.z)); p.equip(String(o.get("weapon", "ls")), true); p.auto = {"world": true}; p.sp = 100.0; bot.forget_fight(); b.hp = b.max_hp; b.rng.seed = int(o.get("seed", hash(name_))); bot.rng.seed = b.rng.seed
	if ph == 1: b.start_fight()
	else: b.ignite(); b.begin_phase2()
	Game.set_state(Game.State.PLAYING); p.invulnerable = true; b.hold_ai = true; b.rig.stop(0.0); b.rig.reset_blend(); mid = I * Vector3(0, 0, gap * 0.5); chest = I * Vector3(0, 2.6, 0); back = I.basis.z; var sent := [false]
	o["world"] = true; o["step"] = func(T: float) -> void:
		if T >= when and not sent[0]: sent[0] = true; b.force(moves.duplicate(), 0.0)
		if A.has("stand"): p.auto = {"world": true}
		else: bot.step(get_process_delta_time())
		var to := (p.global_position + b.global_position) * 0.5; to.y = I.origin.y; var ab := (p.global_position - b.global_position).slide(Vector3.UP)
		if ab.length() > 3.0: back = back.slerp(ab.normalized(), 1.0 - exp(-2.2 * get_process_delta_time())).normalized()
		mid = mid.lerp(to, 1.0 - exp(-float(o.get("track", 3.0)) * get_process_delta_time())); chest = chest.lerp(b.rig.bone_pos(&"spine_03"), 1.0 - exp(-float(o.get("chase", 7.0)) * get_process_delta_time()))
	hold(); Game.cam.set_lock(b); await take(name_, len_, o); b.hold_ai = false
func s_sweep() -> void: ## black water, eclipse, the first wide blow; he rolls under it
	await fight("sweep", 2.6, 1, 4.8, ["a_sweep_r", "a_sweep_l"], -0.45, {"pre": 1.2, "slow": 0.85, "hand": 0.3, "ease": 0.2, "k": [[M(Vector3(-3.6, 0.42, 6.6)), V(0.45, Vector3(-0.35, 0.3, 0)), 46.0], [M(Vector3(-2.6, 0.5, 6.9)), V(0.45, Vector3(-0.35, 0.4, 0)), 45.0]]})
func s_slam() -> void: ## the same water, the great downward blow
	await fight("slam", 3.2, 1, 4.6, ["a_sweep_r", "a_slam"], -1.1, {"pre": 1.8, "slow": 0.85, "hand": 0.3, "ease": 0.2, "k": [[M(Vector3(-3.4, 0.5, 6.4)), V(0.4, Vector3(0.4, 0.4, 0)), 46.0], [M(Vector3(-2.6, 0.6, 6.8)), V(0.4, Vector3(0.4, 0.4, 0)), 45.0]]})
func s_leap() -> void: ## he hangs before the eclipse and comes down
	await fight("leap", 2.6, 1, 9.5, ["a_leap"], -1.0, {"pre": 1.9, "slow": 0.8, "hand": 0.3, "ease": 0.2, "chase": 5.0, "k": [[M(Vector3(1.0, 0.34, 8.2)), V(0.35, Vector3(0.0, 0.5, 0.0)), 50.0], [M(Vector3(1.7, 0.42, 7.4)), V(0.35, Vector3(0.0, 0.5, 0.0)), 48.0]]})
func s_dash() -> void:
	await fight("dash", 3.6, 2, 8.5, ["b_dash_1", "b_dash_2", "b_dash_3"], -2.6, {"pre": 4.0, "slow": 0.85, "hand": 0.3, "ease": 0.2, "chase": 5.0, "k": [[M(Vector3(0.6, 0.5, 7.0)), V(0.4, Vector3(0.0, 0.5, 0.0)), 47.0], [M(Vector3(-0.8, 0.7, 7.2)), V(0.4, Vector3(0.0, 0.5, 0.0)), 47.0]]})
func s_air() -> void:
	await fight("air", 5.4, 2, 7.5, ["AIR"], -1.4, {"pre": 2.8, "hand": 0.3, "ease": 0.2, "chase": 6.0, "k": [[Q(Vector3(1.7, 0.6, 5.0)), V(0.6, Vector3(0.0, 0.3, 0.0)), 54.0], [Q(Vector3(1.4, 0.7, 5.8)), V(0.6, Vector3(0.0, 0.3, 0.0)), 54.0]]})
func s_nova() -> void: ## he hangs in the air, the fire breaks out of him in rings
	await fight("nova", 4.4, 2, 6.5, ["b_nova"], -0.3, {"pre": 1.7, "slow": 0.9, "hand": 0.3, "ease": 0.2, "k": [[M(Vector3(-1.0, 0.55, 8.6)), V(0.7, Vector3(0.0, -0.3, 0.0)), 50.0], [M(Vector3(-0.4, 0.75, 9.8)), V(0.7, Vector3(0.0, -0.4, 0.0)), 50.0]]})
func s_spin() -> void:
	await fight("spin", 2.8, 2, 4.6, ["b_spin2"], -0.7, {"pre": 2.1, "slow": 0.8, "hand": 0.3, "ease": 0.2, "k": [[M(Vector3(2.6, 0.5, 6.4)), V(0.45, Vector3(-0.2, 0.3, 0.0)), 47.0], [M(Vector3(1.6, 0.6, 6.9)), V(0.45, Vector3(-0.2, 0.3, 0.0)), 46.0]]})
