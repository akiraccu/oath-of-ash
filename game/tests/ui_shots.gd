extends Node3D
## Puts every interface state on a representative background and saves full-resolution frames.
## --sv=3440x1440 renders into a viewport of that size (a window cannot be larger than the monitor).
## --only=a,b  runs just those shots, --list prints them, --strip=name saves a contact sheet over time, --tag=x file prefix.
class Foe extends Combatant:
	func _ready() -> void: team = 1; max_hp = 180.0; hp = 180.0
	func lock_point() -> Vector3: return global_position + Vector3.UP * 1.25
	func crit_open() -> bool: return false
class Hero extends Player: ## the real Player class without body or input: only its numbers are needed here
	func _ready() -> void: owned = Game.progress.weapons; Game.player = self; weapon = Game.progress.equipped; W = Arsenal.W[weapon]; apply_stats(true)
	func _process(_d: float) -> void: pass
	func equip(id: String, _i := false) -> void: weapon = id; Game.progress.equipped = id; Events.weapon_changed.emit(StringName(id))
	func _swap(id: String) -> void: equip(id)
	func script_clip(_n: StringName, _b := 0.15, _h := false) -> void: pass
var V: Viewport; var ui: GameUI; var p: Hero; var foe: Foe; var boss: Foe; var cam: SoulsCamera; var tag := "ui"; var only: PackedStringArray = []; var strip := ""
func arg(k: String) -> String:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--%s=" % k): return a.get_slice("=", 1)
	return ""
func _ready() -> void:
	tag = arg("tag") if arg("tag") else "ui"; strip = arg("strip"); only = arg("only").split(",", false); DirAccess.make_dir_recursive_absolute("user://shots")
	V = get_viewport(); var H: Node = self
	if arg("hud"): Settings.v.hud_scale = float(arg("hud"))
	if arg("sv"):
		var sv := SubViewport.new(); var q := arg("sv").split("x"); sv.size = Vector2i(int(q[0]), int(q[1])); sv.size_2d_override = Vector2i(roundi(1080.0 * sv.size.x / sv.size.y), 1080); sv.size_2d_override_stretch = true; sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS; sv.own_world_3d = true; sv.audio_listener_enable_3d = false; add_child(sv); V = sv; H = sv
	var bg := CanvasLayer.new(); bg.layer = -10; var tr := TextureRect.new(); tr.texture = load("res://tests/ui_bg.jpg"); tr.set_anchors_preset(Control.PRESET_FULL_RECT); tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE; tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED; bg.add_child(tr); H.add_child(bg)
	var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_CANVAS; e.background_canvas_max_layer = -5; we.environment = e; H.add_child(we)
	Game.progress = Game.fresh(); Game.progress.merge({"ash": 4210, "level": 6, "deaths": 7, "time": 5113.0, "weapons": ["ls", "gs", "kt"]}, true); Game.progress.stats = {"vigor": 2, "endurance": 1, "strength": 2, "focus": 0}
	p = Hero.new(); H.add_child(p); cam = SoulsCamera.new(); H.add_child(cam); cam.cine = true; cam.cam.position = Vector3(0, 1.7, 5); cam.cam.fov = 50; foe = Foe.new(); foe.position = Vector3(1.6, 0, -2); H.add_child(foe); boss = Foe.new(); boss.max_hp = 3000.0; boss.hp = 3000.0; boss.display_name = "Valzein, the Ashen Seraph"; boss.position = Vector3(-1, 0, -6); H.add_child(boss)
	ui = (load("res://ui/ui.tscn") as PackedScene).instantiate(); H.add_child(ui); await frames(3); await run_all(); get_tree().quit()
func frames(n: int) -> void:
	for i in n: await get_tree().process_frame
func secs(s: float) -> void: await frames(roundi(s * 60.0))
func snap(n: String) -> void:
	await RenderingServer.frame_post_draw; var im := V.get_texture().get_image(); im.convert(Image.FORMAT_RGB8); var f := "user://shots/%s_%s_%d.png" % [tag, n, im.get_width()]; im.save_png(f); print("shot ", n, " ", im.get_size())
## n frames, every step frames, `cols` wide
func sheet(n: String, count: int, step: int, cols := 4, crop := Rect2(0, 0, 1, 1), w := 640) -> void:
	var out: Image = null; var h := 0
	for i in count:
		await frames(step); await RenderingServer.frame_post_draw; var im := V.get_texture().get_image(); var s := Vector2(im.get_size()); im = im.get_region(Rect2i(crop.position * s, crop.size * s)); h = int(w * im.get_height() / float(im.get_width())); im.resize(w, h, Image.INTERPOLATE_LANCZOS); im.convert(Image.FORMAT_RGB8)
		if out == null: out = Image.create(w * cols, h * ceili(count / float(cols)), false, Image.FORMAT_RGB8)
		out.blit_rect(im, Rect2i(0, 0, w, h), Vector2i((i % cols) * w, (i / cols) * h))
	out.save_jpg("user://shots/%s_%s_sheet.jpg" % [tag, n], 0.92); print("sheet ", n)
func close_all() -> void:
	while ui.top() and not ui.top() is UiTitle: ui.top().close(); await secs(0.6)
func state(s: Game.State) -> void: Game.set_state(s); await frames(2)
var names: Array = ["title_press", "title_menu", "title_confirm", "hud", "hud_lock", "prompt", "message", "item", "area", "boss_in", "boss", "boss_p2", "boss_break", "died", "victory", "oathflame", "ash", "sub", "sub_box", "skip", "pause", "equip", "controls", "set_game", "set_video", "set_audio", "set_controls", "rest", "until", "level", "loading", "card", "credits", "combo", "bright", "flicker", "cost"]
func run_all() -> void:
	if arg("list"): print(names); return
	for n: String in names:
		if not only.is_empty() and not n in only: continue
		await call("s_" + n)
		await reset()
func reset() -> void:
	await close_all(); Events.prompt.emit(""); Events.message.emit(""); Events.letterbox.emit(false); Events.fade.emit(0.0, 0.0, Color.BLACK); ui.notes.items = []; ui.notes.area = {}; ui.notes.bk = &""; Settings.using_pad = false; cam.lock = null; ui.boss_bar.m = 0; ui.boss_bar.vis = 0.0; ui.skip.forced = false; await secs(0.3)
func s_title_press() -> void:
	ui.fake_save = true; await state(Game.State.TITLE)
	if strip == "title": await sheet("title", 16, 24, 4); return
	await secs(5.6); await snap("title_press")
func s_title_menu() -> void: ui.fake_save = true; ui.title_skip_press = true; await state(Game.State.BOOT); await state(Game.State.TITLE); await secs(6.4); ui.title.select(0); await secs(0.4); await snap("title_menu")
func s_title_confirm() -> void: ui.fake_save = true; ui.title_skip_press = true; await state(Game.State.BOOT); await state(Game.State.TITLE); await secs(4.5); ui.title.select(1); ui.title.accept(); await secs(0.7); await snap("title_confirm")
func s_hud() -> void:
	await state(Game.State.PLAYING); p.hp = p.max_hp; ui.hud.snap(); p.equip("gs"); await secs(0.5); p.hp -= 46.0; p.sp = 38.0; p.fp = 31.0; Events.player_damaged.emit(46.0); Game.add_ash(320)
	if strip == "hud": await sheet("hud", 12, 8, 3, Rect2(0, 0, 0.36, 0.2), 640); return
	await secs(0.35); await snap("hud"); await secs(1.2)
func s_hud_lock() -> void:
	await state(Game.State.PLAYING); cam.lock = foe; Events.lock_on_changed.emit(foe); await secs(0.3); foe.hp = 118.0; Events.enemy_damaged.emit(foe, 34.0, false); await secs(0.25); foe.hp = 40.0; Events.enemy_damaged.emit(foe, 78.0, true); p.drinking = 0.3; p.hp = 60.0
	if strip == "lock": await sheet("lock", 12, 5, 4, Rect2(0.5, 0.22, 0.24, 0.3), 480); return
	await secs(0.12); await snap("hud_lock"); p.drinking = -1.0
func s_prompt() -> void: await state(Game.State.PLAYING); Events.prompt.emit("Read the message"); ui.hud.wake(); await secs(0.6); await snap("prompt_kb"); Settings.using_pad = true; await secs(0.2); await snap("prompt_pad")
func s_message() -> void: await state(Game.State.PLAYING); Events.message.emit("{dodge} Roll through the blow, not away from it.\nHold to sprint. {lock} binds your gaze to a foe, {guard} raises the shield."); await secs(0.7); await snap("message_kb"); Settings.using_pad = true; await secs(0.3); await snap("message_pad")
func s_item() -> void: await state(Game.State.PLAYING); Events.weapon_acquired.emit(&"kt"); await secs(0.9); await snap("item"); ui.notes.items = []; ui.notes.last_item = ""; Events.item_acquired.emit("Ember of the First Oath", "原初の誓火|Warm to the touch, though nothing has burned here for an age.", &"none"); await secs(0.8); await snap("item2")
func s_area() -> void:
	await state(Game.State.PLAYING); Events.area_entered.emit("誓いの橋", "Bridge of Vows")
	if strip == "area": await sheet("area", 12, 26, 4, Rect2(0.15, 0.15, 0.7, 0.4), 640); return
	await secs(2.2); await snap("area")
func s_boss_in() -> void: await state(Game.State.PLAYING); boss.hp = 3000.0; Events.boss_started.emit(boss); await sheet("boss_in", 12, 15, 3, Rect2(0.15, 0.80, 0.7, 0.2), 900)
func s_boss() -> void:
	await state(Game.State.PLAYING); boss.hp = 3000.0; Events.boss_started.emit(boss); await secs(3.0); boss.hp = 2240.0; Events.boss_hp_changed.emit(2240.0, 3000.0, 188.0); await secs(0.3); boss.hp = 2050.0; Events.boss_hp_changed.emit(2050.0, 3000.0, 190.0); await secs(0.2); await snap("boss")
	Events.subtitle.emit("Valzein, the Ashen Seraph", "Do not mend. It only draws out the suffering.", "癒えるな。苦しみが、長引くだけだ。", 4.0); await secs(0.6); await snap("boss_sub")
func s_boss_p2() -> void: await state(Game.State.PLAYING); boss.hp = 1200.0; Events.boss_started.emit(boss); await secs(3.0); boss.hp = 3000.0; Events.boss_hp_changed.emit(3000.0, 3000.0, 0.0); Events.boss_phase_changed.emit(2); await sheet("boss_p2", 12, 16, 3, Rect2(0.15, 0.80, 0.7, 0.2), 900); await snap("boss_p2")
func s_boss_break() -> void: await state(Game.State.PLAYING); boss.hp = 3000.0; Events.boss_started.emit(boss); Events.boss_phase_changed.emit(2); await secs(6.5); boss.hp = 0.0; Events.boss_hp_changed.emit(0.0, 3000.0, 240.0); await secs(0.2); Events.boss_defeated.emit(boss); await sheet("boss_break", 12, 9, 3, Rect2(0.15, 0.68, 0.7, 0.32), 900)
func s_died() -> void:
	Events.subtitle.emit("", "", "", 0.0); await secs(0.4)
	await state(Game.State.PLAYING); await state(Game.State.DEAD); Events.banner.emit(&"died")
	if strip == "died": await sheet("died", 12, 28, 4); return
	await secs(3.0); await snap("died")
func s_victory() -> void:
	await state(Game.State.PLAYING); Events.banner.emit(&"victory")
	if strip == "victory": await sheet("victory", 16, 20, 4, Rect2(0.05, 0.2, 0.9, 0.45), 640); return
	await secs(3.4); await snap("victory")
func _cost(n: String) -> void: ## medians over 90 frames: script + draw calls on the CPU, then the viewport on CPU and GPU
	var rid := V.get_viewport_rid(); RenderingServer.viewport_set_measure_render_time(rid, true); await frames(20); var A: Array = [[], [], []]
	for i in 90: await get_tree().process_frame; var t0 := Time.get_ticks_usec(); await RenderingServer.frame_pre_draw; A[0].append((Time.get_ticks_usec() - t0) / 1000.0); A[1].append(RenderingServer.viewport_get_measured_render_time_cpu(rid)); A[2].append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	for a: Array in A: a.sort()
	print("cost %-26s scripts + draw calls %.2f ms   render cpu %.2f ms   gpu %.2f ms   draws %d" % [n, A[0][45], A[1][45], A[2][45], RenderingServer.viewport_get_render_info(rid, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_CANVAS, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)])
func s_cost() -> void:
	for l: CanvasLayer in ui.layers.values(): l.visible = false
	await state(Game.State.PLAYING); await _cost("nothing (background only)"); for l: CanvasLayer in ui.layers.values(): l.visible = true
	p.hp = p.max_hp; ui.hud.snap(); await secs(3.0); await _cost("hud at rest"); boss.hp = 3000.0; Events.boss_started.emit(boss); await secs(3.0); Events.boss_phase_changed.emit(2); p.sp = 20.0; await secs(1.0); await _cost("hud + boss, phase 2"); ui.boss_bar.m = 0
	await secs(0.5); Events.banner.emit(&"victory"); await secs(2.0); await _cost("hud + banner"); ui.notes.bk = &""; ui.open_pause(); await secs(1.0); await _cost("pause (blurred backdrop)"); ui.open(UiSettings.new()); await secs(1.0); await _cost("settings"); await close_all(); Settings.v.brightness = 1.2; ui._video(); await secs(0.4); await _cost("hud + brightness pass"); Settings.v.brightness = 1.0; ui._video()
	ui.title_skip_press = true; await state(Game.State.BOOT); await state(Game.State.TITLE); await secs(5.0); await _cost("title menu")
func s_flicker() -> void: ## consecutive frames of a held banner may only change slowly
	for k: StringName in UiNotes.KIND:
		var e: Array = UiNotes.KIND[k]; await state(Game.State.BOOT); await state(Game.State.PLAYING); Events.banner.emit(k); await secs(float(e[3]) + (1.6 if k != &"ash" and k != &"oathflame" else 1.0)); var last := -1.0; var worst := 0.0
		for i in 40:
			await frames(1); await RenderingServer.frame_post_draw; var im := V.get_texture().get_image(); var s := Vector2(im.get_size()); var cy := 0.5 if k == &"died" else 0.42; im = im.get_region(Rect2i(Vector2(0.32, cy - 0.05) * s, Vector2(0.36, 0.1) * s)); im.convert(Image.FORMAT_RGBF); var sum := 0.0; var n := 0
			for y in range(0, im.get_height(), 3): for x in range(0, im.get_width(), 3): sum += im.get_pixel(x, y).get_luminance(); n += 1
			sum /= n; if last > 0.0: worst = maxf(worst, absf(sum - last) / last)
			last = sum
		print("%s flicker %s: largest frame-to-frame change %.1f%%" % ["PASS" if worst < 0.05 else "FAIL", k, worst * 100.0]); Events.banner.emit(&"none"); ui.notes.bk = &""
func s_combo() -> void: ## things that really happen at the same time must not touch each other
	var two := "Look to the cathedral. He is up there still, clutching the light he swallowed. Weeping, they say, though none who climbed ever came back down to tell of it."; var jp2 := "あの大聖堂を見ろ。奴は今もあそこで、喰らった灯を抱いて、泣いている。"
	await state(Game.State.PLAYING); Events.prompt.emit("Speak with Oldren"); Events.subtitle.emit("Oldren, the Last Sentinel", two, jp2, 6.0); await secs(0.9); await snap("combo_prompt_sub"); Events.prompt.emit("")
	Events.message.emit("{dodge} Roll through the blow, not away from it.\nHold to sprint."); await secs(0.7); await snap("combo_msg_sub"); Events.message.emit(""); await secs(0.4)
	Events.item_acquired.emit("Iron Key", "鉄の鍵|Opens the gate of the Sunken Ward.", &"key"); Events.subtitle.emit("Oldren, the Last Sentinel", two, jp2, 6.0); Events.prompt.emit("Open the gate"); await secs(0.9); await snap("combo_item_sub_prompt"); Events.subtitle.emit("", "", "", 0.0); Events.prompt.emit(""); ui.notes.items = []
	boss.hp = 3000.0; Events.boss_started.emit(boss); await secs(3.0); Events.subtitle.emit("Valzein, the Ashen Seraph", two, jp2, 6.0); Events.weapon_acquired.emit(&"kt"); Events.prompt.emit("Recover the ash"); await secs(0.9); await snap("combo_boss_all"); Events.subtitle.emit("", "", "", 0.0)
func s_bright() -> void: ## the brightness pass must compile and really change the picture
	await state(Game.State.PLAYING); await secs(0.3); var lum := []
	for b: float in [0.7, 1.0, 1.4]:
		Settings.v.brightness = b; ui._video(); await secs(0.2); await RenderingServer.frame_post_draw; var im := V.get_texture().get_image(); im.resize(64, 36, Image.INTERPOLATE_BILINEAR); var s := 0.0
		for i in 64 * 36: s += im.get_pixel(i % 64, i / 64).get_luminance()
		lum.append(s / (64 * 36))
	Settings.v.brightness = 1.0; ui._video(); print("%s brightness 70/100/140%%: mean luminance %.3f %.3f %.3f" % ["PASS" if lum[0] < lum[1] * 0.95 and lum[2] > lum[1] * 1.05 else "FAIL", lum[0], lum[1], lum[2]])
func s_oathflame() -> void: await state(Game.State.PLAYING); Events.banner.emit(&"oathflame"); await secs(2.0); await snap("oathflame")
func s_ash() -> void: await state(Game.State.PLAYING); Events.banner.emit(&"ash"); Game.add_ash(1520); await secs(1.1); await snap("ash")
func s_sub() -> void: await state(Game.State.PLAYING); Events.subtitle.emit("Oldren, the Last Sentinel", "Look to the cathedral. He is up there still, clutching the light he swallowed. Weeping.", "あの大聖堂を見ろ。奴は今もあそこで、喰らった灯を抱いて、泣いている。", 4.0); await secs(0.7); await snap("sub")
func s_sub_box() -> void: await state(Game.State.CUTSCENE); Events.letterbox.emit(true); Events.subtitle.emit("", "The Primal Light, kept by the seraph Valzein. Beneath its warmth men were born, and beneath it they died.", "熾天使ヴァルゼインが守りし、原初の灯。人はその温もりの下に生まれ、その下に死んだ。", 6.0); ui.skip.forced = true; await secs(1.2); await snap("sub_box")
func s_skip() -> void: await state(Game.State.CUTSCENE); Events.letterbox.emit(true); Events.fade.emit(1.0, 0.3, Color.BLACK); ui.skip.forced = true; Events.subtitle.emit("", "And yet, at the bottom of the ash, a single oath still smoulders.", "それでも……灰の底で、ひとつの誓いが、まだ燻っている。", 6.0); await secs(1.0); Input.action_press("skip"); await secs(0.42); await snap("skip"); Input.action_release("skip")
func s_pause() -> void: await state(Game.State.PLAYING); await secs(0.3); ui.open_pause(); await secs(1.0); await snap("pause")
func s_equip() -> void: await state(Game.State.PLAYING); ui.open_pause(); await secs(0.4); ui.open(UiEquip.new()); await secs(1.0); await snap("equip"); ui.top().nav(Vector2i(0, 1)); await secs(0.7); await snap("equip2"); ui.top().nav(Vector2i(0, 1)); await secs(0.7); await snap("equip3")
func s_controls() -> void: await state(Game.State.PLAYING); ui.open_pause(); await secs(0.4); ui.open(UiControls.new()); await secs(1.0); await snap("controls")
func _page(i: int, n: String, rows: Array) -> void:
	await state(Game.State.PLAYING); ui.open_pause(); await secs(0.4); UiSettings.last_tab = i; var m := ui.open(UiSettings.new())
	for r: int in rows: m.select(r, true); await secs(0.9); await snap("%s_%d" % [n, r])
	UiSettings.last_tab = 0
func s_set_game() -> void: await _page(0, "set_game", [0, 2, 3])
func s_set_video() -> void: await _page(1, "set_video", [0, 1, 3])
func s_set_audio() -> void: await _page(2, "set_audio", [1])
func s_set_controls() -> void: await _page(3, "set_controls", [0])
func s_rest() -> void: await state(Game.State.PLAYING); ui.open_rest(); await secs(1.2); await snap("rest")
func s_until() -> void: await state(Game.State.PLAYING); ui.open_rest(); await secs(0.6); ui.open(UiUntil.new()); await secs(0.8); await snap("until")
func s_level() -> void:
	await state(Game.State.PLAYING); ui.open_rest(); await secs(0.6); var m := ui.open(UiLevel.new()); await secs(0.3); m.adjust(1); m.adjust(1); m.nav(Vector2i(0, 1)); m.nav(Vector2i(0, 1)); m.adjust(1); await secs(0.8); await snap("level")
func s_loading() -> void:
	ui.loading(0.0, true)
	for i in 90: ui.loading(i / 140.0, true); await frames(1)
	await snap("loading"); ui.loading(1.0, false); await secs(1.0)
func s_card() -> void:
	await state(Game.State.CUTSCENE); Events.fade.emit(1.0, 0.0, Color.BLACK); ui.title_card(6.0)
	if strip == "card": await sheet("card", 16, 20, 4, Rect2(0.05, 0.25, 0.9, 0.5), 640); return
	await secs(3.6); await snap("card"); await secs(2.6)
func s_credits() -> void:
	ui.credits_roll()
	if strip == "credits": # one frame per screen height of the whole roll
		await frames(3); var n := ceili((ui.credits.h + 1080.0) / 900.0); ui.credits.t = 1.0
		for i in n: ui.credits.a = 1.0; ui.credits.y = 900.0 * (i + 1); await frames(2); await snap("credits_%d" % i)
		ui.credits.skip(); await secs(1.2); return
	await secs(9.0); await snap("credits"); ui.credits.skip(); await secs(1.2)
