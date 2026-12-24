class_name Director extends Node
## Plays Cine timelines on the game camera: splines, focal length, focus, handheld noise, cuts, live crossfades, music sync, skip. Owns the camera only while a scene runs
## and always gives it back: the last thing every scene does is its `done` callable, which must build the complete end state from any moment.
signal over(name: String, skipped: bool)
var cur: Cine; var T := 0.0; var busy := false; var frozen := false; var sets: Node3D; var _i := 0; var _shot := -1; var _skip := false; var _skipping := false; var _mus := false
var attr := CameraAttributesPractical.new(); var _noise := FastNoiseLite.new(); var _keep := {}; var title_on := false; var _tt := 0.0
var ui: GameUI; var keep_visible: Array = []; var _xv: SubViewport; var _xc: Camera3D; var _xr: TextureRect; var _xl: CanvasLayer; var _xa := CameraAttributesPractical.new(); var speed := 1.0 ## tests may run faster
func _ready() -> void:
	process_priority = 55; sets = Node3D.new(); sets.name = "Sets"; add_child(sets); _noise.frequency = 1.0; _noise.fractal_octaves = 3
	_xl = CanvasLayer.new(); _xl.layer = 4; add_child(_xl); _xr = TextureRect.new(); _xr.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); _xr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; _xr.stretch_mode = TextureRect.STRETCH_SCALE; _xr.mouse_filter = Control.MOUSE_FILTER_IGNORE; _xr.visible = false; _xl.add_child(_xr)
	Events.shake.connect(func(t: float, o: Vector3) -> void: if busy and camera(): bump(t * 0.8 * (1.0 if o == Vector3.INF else clampf(1.25 - camera().global_position.distance_to(o) / 30.0, 0.0, 1.0))))
	RenderingServer.camera_attributes_set_dof_blur_quality(RenderingServer.DOF_BLUR_QUALITY_MEDIUM, true); RenderingServer.camera_attributes_set_dof_blur_bokeh_shape(RenderingServer.DOF_BOKEH_CIRCLE)
func camera() -> Camera3D: return Game.cam.cam if is_instance_valid(Game.cam) else null
func skip() -> void:
	if busy and cur.skippable: _skip = true
## Awaitable. Returns true when the player skipped.
func play(c: Cine) -> bool:
	while busy: await get_tree().process_frame
	busy = true; cur = c; c.ready(); T = 0.0; _i = 0; _shot = -1; _skip = false; _skipping = false; _mus = false; _take(); Game.set_state(Game.State.CUTSCENE); Events.letterbox.emit(c.letterbox)
	while busy and T < c.length and not _skip: await get_tree().process_frame
	var sk := _skip
	if sk:
		_skipping = true; Voice.stop(); Events.fade.emit(1.0, 0.35, Color.BLACK); await _real(0.4)
	_finish(sk); return sk
func _finish(sk: bool) -> void:
	if not busy: return
	var c := cur; busy = false; cur = null; _skipping = false; _drop_x(); _give(); Events.letterbox.emit(false)
	if sk: Voice.stop(); Vfx.clear(); Engine.time_scale = 1.0
	if c.done.is_valid(): c.done.call(sk)
	if Game.state == Game.State.CUTSCENE: Game.set_state(c.state_after as Game.State) # whatever happens, the player gets the game back
	if sk: Events.fade.emit(0.0, c.fade_in_after_skip, Color.BLACK)
	over.emit(c.name, sk)
## Hard stop without running the end state (quit to title, scene change).
var _held := false
func hold(on: bool) -> void: ## stops picture, voice, music and actors in the middle of a scene and lets them go on
	if on == _held or on and (not busy or get_tree().paused): return
	_held = on; frozen = on; get_tree().paused = on; Voice.set_process(not on)
	for q: Node in Sfx._mus + [Voice._p2, Voice._p3]: q.set("stream_paused", on)
func abort() -> void:
	hold(false)
	if busy: busy = false; cur = null; _skip = false; _drop_x(); _give(); Events.letterbox.emit(false)
	title_on = false; clear_sets(); CineSets.eyes(1.0)
	if is_instance_valid(Game.world) and Game.world.has_method("show_angel"): Game.world.show_angel(1.0)
func clear_sets() -> void:
	for n: Node in sets.get_children(): n.queue_free()
func _real(s: float) -> void: await get_tree().create_timer(s, false, false, true).timeout
# ---------- camera ownership ----------
func _take() -> void:
	var c := camera(); if c == null: return
	Game.cam.cine = true; Game.cam.set_lock(null)
	if _keep.is_empty(): _keep = {"attr": c.attributes, "env": c.environment, "near": c.near}; _expo(attr); _expo(_xa)
var _src: CameraAttributes ## exposure of the world, may change while a scene runs
func _expo(a: CameraAttributesPractical) -> void: # exposure belongs to the lighting department: copy it, own only the focus
	var src: CameraAttributes = _keep.attr if _keep.attr else null
	if src == null and is_instance_valid(Game.world):
		for w: Node in Game.world.find_children("*", "WorldEnvironment", true, false): src = (w as WorldEnvironment).camera_attributes
	_src = src; a.exposure_multiplier = src.exposure_multiplier if src else 1.0; a.exposure_sensitivity = src.exposure_sensitivity if src else 100.0; a.auto_exposure_enabled = src.auto_exposure_enabled if src else false
	if src: a.auto_exposure_scale = src.auto_exposure_scale; a.auto_exposure_speed = src.auto_exposure_speed
	if src is CameraAttributesPractical: a.auto_exposure_min_sensitivity = src.auto_exposure_min_sensitivity; a.auto_exposure_max_sensitivity = src.auto_exposure_max_sensitivity
func _give() -> void:
	var c := camera()
	if c and not _keep.is_empty(): c.attributes = _keep.attr; c.environment = _keep.env; c.near = _keep.near; c.h_offset = 0.0; c.v_offset = 0.0
	_keep = {}
	if is_instance_valid(Game.world): Game.world.visible = true
	if is_instance_valid(Game.cam): Game.cam.cine = false
## Where the gameplay camera would stand right now: scenes that end without a cut fly there. -> [Transform3D, fov]
func gameplay_view() -> Array:
	var s := Game.cam; var c := s.cam; var was := [c.global_transform, c.fov, s.cine, c.near]; s.cine = false; s.snap(); var r := [c.global_transform, c.fov]; s.cine = was[2]; c.global_transform = was[0]; c.fov = was[1]; return r
# ---------- frame ----------
func _process(d: float) -> void:
	if frozen: return
	var rd := minf(d / maxf(Engine.time_scale, 0.01), 0.25)
	if title_on: _title(rd); return
	if not busy or cur == null: return
	T += rd * speed
	if cur.music != "" and _mus and speed == 1.0 and not Game.test_mode and Sfx.music_name == cur.music: # follow the score: a hitch must not shift picture against music
		var mp := Sfx.music_pos()
		if mp > 0.1: var drift := mp - cur.music_from - (T - cur.music_at); if absf(drift) > 0.05: T += clampf(drift, -0.6, 0.6) * minf(1.0, rd * 3.0)
	if cur.music != "" and not _mus and T >= cur.music_at and not _skipping:
		_mus = true; Sfx.music(cur.music, 0.02 if cur.music_from <= 0.0 else 0.12)
		if cur.music_from > 0.0: Sfx._mus[Sfx._cur].seek(cur.music_from)
	while cur and _i < cur.cues.size() and T >= float(cur.cues[_i][0]):
		var q: Array = cur.cues[_i]; _i += 1
		if not _skipping and (q[2] as Callable).is_valid(): (q[2] as Callable).call()
	if cur == null: return
	if cur.tick.is_valid(): cur.tick.call(T, rd * speed)
	_camera()
func _camera() -> void:
	if cur.shots.is_empty(): return
	var c := camera(); if c == null: return
	var n := cur.shot_at(T); var s := cur.shots[n]
	if n != _shot:
		var first := _shot < 0; _shot = n; if s.begin.is_valid(): s.begin.call()
		c.environment = s.env; c.near = s.near; c.attributes = attr
		if s.xfade > 0.0 and n > 0 and not first: _start_x(cur.shots[n - 1])
		else: _drop_x()
	var fading := _xr.visible and T < s.t0 + s.xfade
	if _xr.visible and not fading: _drop_x()
	var vis := {}; for q: Node3D in s.sets: vis[q] = true
	if fading: for q: Node3D in cur.shots[n - 1].sets: vis[q] = true
	for q: Node in sets.get_children(): if q is Node3D: (q as Node3D).visible = vis.has(q) or keep_visible.has(q)
	if is_instance_valid(Game.world): var w := s.world or fading and cur.shots[n - 1].world; if Game.world.visible != w: Game.world.visible = w
	_aim(c, s, attr)
	if fading: _aim(_xc, cur.shots[n - 1], _xa); _xr.modulate.a = 1.0 - smoothstep(s.t0, s.t0 + s.xfade, T)
func _aim(c: Camera3D, s: Cine.Shot, a: CameraAttributesPractical) -> void:
	var e := s.eval(T); var x: Transform3D = e[0]; var fov: float = e[1]; var h := s.hand * fov / 40.0; var q := T + s.seed_
	if h > 0.0: # breathing operator: slow drift plus a little tremor, less with long lenses in degrees, more in feeling
		var r := Vector3(_noise.get_noise_2d(q * 0.32, 3.0), _noise.get_noise_2d(q * 0.32, 57.0), _noise.get_noise_2d(q * 0.25, 91.0) * 0.6) * 0.022 + Vector3(_noise.get_noise_2d(q * 2.1, 13.0), _noise.get_noise_2d(q * 2.1, 77.0), 0.0) * 0.0035
		x.basis = x.basis * Basis.from_euler(r * h); x.origin += x.basis * Vector3(_noise.get_noise_2d(q * 0.3, 133.0), _noise.get_noise_2d(q * 0.3, 171.0), 0.0) * 0.03 * s.hand
	if shake > 0.0: shake = maxf(0.0, shake - get_process_delta_time() * 0.55); var k := shake * shake * float(Settings.v.shake) * fov / 45.0; x.basis = x.basis * Basis.from_euler(Vector3(_noise.get_noise_2d(q * 24.0, 201.0), _noise.get_noise_2d(q * 24.0, 233.0), _noise.get_noise_2d(q * 24.0, 271.0) * 0.8) * 0.09 * k)
	a.exposure_multiplier = (_src.exposure_multiplier if s.world and _src else 1.0) * s.exposure # film sets are graded for 1.0
	c.global_transform = x; c.fov = fov; var fd := s.focus_at(T, x); var on := fd > 0.0 and s.blur > 0.001; a.dof_blur_near_enabled = on; a.dof_blur_far_enabled = on
	if on: a.dof_blur_amount = s.blur; a.dof_blur_far_distance = fd * 1.10; a.dof_blur_far_transition = maxf(0.05, fd * 2.2); a.dof_blur_near_distance = fd * 0.90; a.dof_blur_near_transition = maxf(0.03, fd * 0.62)
var shake := 0.0
func bump(t: float) -> void: shake = clampf(shake + t, 0.0, 1.0)
# ---------- live crossfade: the outgoing shot keeps running in a second view of the same world ----------
func _start_x(s: Cine.Shot) -> void:
	var root := get_viewport()
	if _xv == null: _xv = SubViewport.new(); add_child(_xv); _xc = Camera3D.new(); _xv.add_child(_xc); _xv.world_3d = root.world_3d
	_xv.size = Vector2i((root as Window).size if root is Window else Vector2i(root.get_visible_rect().size)); _xv.msaa_3d = root.msaa_3d; _xv.use_taa = root.use_taa; _xv.scaling_3d_mode = root.scaling_3d_mode; _xv.scaling_3d_scale = root.scaling_3d_scale; _xv.screen_space_aa = root.screen_space_aa; _xv.mesh_lod_threshold = root.mesh_lod_threshold; _xv.positional_shadow_atlas_size = root.positional_shadow_atlas_size
	var c := camera(); _xc.environment = s.env if s.env else _keep.get("env"); _xc.near = s.near; _xc.far = c.far; _xc.attributes = _xa; _xc.current = true; _xv.render_target_update_mode = SubViewport.UPDATE_ALWAYS; _xr.texture = _xv.get_texture(); _xr.modulate.a = 1.0; _xr.visible = true
func _drop_x() -> void:
	if _xr == null: return
	_xr.visible = false; _xr.texture = null
	if _xv: _xv.queue_free(); _xv = null; _xc = null
# ---------- title: slow cranes that melt into each other for as long as nobody presses anything ----------
const TITLE_T := 44.0; const TITLE_X := 4.0
var title_a := Transform3D(); var title_b := Transform3D(); var _tn := -1; var _ts: Array[Cine.Shot] = []
func title_start() -> void:
	_take(); title_on = true; _tt = 0.0; T = 0.0; _tn = -1; clear_sets_hidden(); _ts.clear()
	for q: Array in [[title_a, Vector3(-1.1, -0.25, 1.6), Vector3(0.9, 1.15, -1.8), 42.0, 37.0], [title_b, Vector3(1.4, 0.0, 1.2), Vector3(-1.2, 1.3, -1.5), 40.0, 36.0]]: # marks look along +Z; offsets: right, up, back
		var x: Transform3D = (q[0] as Transform3D).orthonormalized(); var b := x.basis * Basis(Vector3.UP, PI); var far := x.origin + x.basis.z * 60.0; var s := Cine.Shot.new(); s.keys = [[x.origin + b * (q[1] as Vector3), far + Vector3.UP * 7.0, q[3]], [x.origin + b * (q[2] as Vector3), far + Vector3.UP * 9.5, q[4]]]; s.ease_ = 0.55; s.hand = 0.10; s.world = true; s.over = TITLE_X; _ts.append(s)
	if is_instance_valid(Game.world): Game.world.visible = true
func title_stop() -> void: title_on = false; _drop_x()
func clear_sets_hidden() -> void: for q: Node in sets.get_children(): if q is Node3D: (q as Node3D).visible = false
func _title(d: float) -> void:
	_tt += d; T = _tt; var c := camera(); if c == null or _ts.is_empty(): return
	var n := int(_tt / TITLE_T); var s := _ts[n % _ts.size()]; var old := _ts[(n + 1) % _ts.size()]
	if n != _tn:
		_tn = n; s.t0 = n * TITLE_T; s.t1 = s.t0 + TITLE_T; s.seed_ = n * 7.3; c.attributes = attr; c.environment = null
		if n > 0: _start_x(old)
	_aim(c, s, attr)
	if _xr.visible:
		if _tt > s.t0 + TITLE_X: _drop_x()
		else: _aim(_xc, old, _xa); _xr.modulate.a = 1.0 - smoothstep(s.t0, s.t0 + TITLE_X, _tt)
func name_card(en: String, sub: String, jp: String, seconds := 4.5) -> void:
	var l := CanvasLayer.new(); l.layer = 36; add_child(l); var c := NameCard.new(); c.en = en; c.sub = sub; c.jp = jp; c.T = seconds; l.add_child(c); c.tree_exited.connect(l.queue_free); over.connect(c.cut)
class NameCard extends Control: ## who he is: letters drift apart while an ember line burns through under them
	const K := preload("res://ui/kit.gd")
	var en := ""; var sub := ""; var jp := ""; var T := 4.5; var t := 0.0
	func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE
	func cut(_n: String, skipped: bool) -> void: if skipped: queue_free()
	func _process(d: float) -> void:
		t += K.rd(d); queue_redraw()
		if t > T: queue_free()
	func _draw() -> void:
		var vp := get_viewport_rect().size; var u := vp.y / 1080.0; draw_set_transform(Vector2.ZERO, 0.0, Vector2(u, u)); var W := vp.x / u; var al := K.ss(0.0, 0.7, t) * (1.0 - K.ss(T - 1.1, T, t)); var cx := W * 0.5; var y := 800.0; var tr := 16.0 + 5.0 * t
		K.band(self, Rect2(cx - 900, y - 190, 1800, 330), Color(0, 0, 0, 0.55 * al)); K.mtxt(self, "jp", 34, jp, Vector2(cx, y - 96), K.a(K.GILT_HI, al * K.ss(0.25, 1.0, t)), 0.5, 10.0 + 2.0 * t); K.mtxt(self, "cz", 92, en, Vector2(cx, y), K.a(K.BONE, al), 0.5, tr)
		var half := 430.0 * K.out3((t - 0.15) / 1.4); K.rule(self, Vector2(cx - half, y + 26), Vector2(cx + half, y + 26), 2.0, K.a(K.EMBER, al)); K.glow(self, Vector2(cx, y + 26), half * 0.9, K.a(K.EMBER, al * 0.16), 0.10); K.mtxt(self, "gari", 34, sub, Vector2(cx, y + 72), K.a(K.GILT, al * K.ss(0.5, 1.4, t)), 0.5, 3.0)
