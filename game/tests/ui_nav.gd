extends Node3D
## Drives every menu with simulated keyboard, gamepad and mouse events and asserts the results. Prints one line per failure and a summary.
const Stand := preload("res://tests/ui_shots.gd")
var ui: GameUI; var p: Player; var bad := 0; var n_ok := 0; var got: Array[String] = []; var keep: Dictionary; var part := ""; var pad := false;
func ok(c: bool, what: String) -> void:
	if c: n_ok += 1
	else: bad += 1; print("FAIL [", part, " ", "pad" if pad else "key", "] ", what)
func frames(n: int) -> void:
	for i in n: await get_tree().process_frame
func secs(s: float) -> void: await frames(ceili(s * 60.0))
func send(e: InputEvent) -> void: Input.parse_input_event(e); Input.flush_buffered_events()
func key(k: Key, hold := 2) -> void:
	var e := InputEventKey.new(); e.physical_keycode = k; e.keycode = k; e.pressed = true; send(e); await frames(hold); var r := e.duplicate() as InputEventKey; r.pressed = false; send(r); await frames(2)
func btn(b: JoyButton, hold := 2) -> void:
	var e := InputEventJoypadButton.new(); e.button_index = b; e.pressed = true; send(e); await frames(hold); var r := e.duplicate() as InputEventJoypadButton; r.pressed = false; send(r); await frames(2)
func stick(ax: JoyAxis, v: float, hold := 2) -> void:
	var e := InputEventJoypadMotion.new(); e.axis = ax; e.axis_value = v; send(e); await frames(hold); var r := e.duplicate() as InputEventJoypadMotion; r.axis_value = 0.0; send(r); await frames(2)
func at(q: Vector2) -> Vector2: return get_viewport().get_final_transform() * q
func mouse(q: Vector2) -> void: var e := InputEventMouseMotion.new(); e.position = at(q); e.global_position = e.position; e.relative = Vector2(9, 0); send(e); await frames(2)
func mbtn(q: Vector2, down: bool, b := MOUSE_BUTTON_LEFT) -> void: var e := InputEventMouseButton.new(); e.button_index = b; e.pressed = down; e.position = at(q); e.global_position = e.position; send(e); await frames(2)
func click(q: Vector2, b := MOUSE_BUTTON_LEFT) -> void: await mouse(q); await mbtn(q, true, b); await mbtn(q, false, b)
# the same action on whichever device is under test
func up() -> void:
	if pad: await btn(JOY_BUTTON_DPAD_UP)
	else: await key(KEY_W)
func down() -> void:
	if pad: await stick(JOY_AXIS_LEFT_Y, 1.0)
	else: await key(KEY_DOWN)
func left() -> void:
	if pad: await btn(JOY_BUTTON_DPAD_LEFT)
	else: await key(KEY_LEFT)
func right() -> void:
	if pad: await btn(JOY_BUTTON_DPAD_RIGHT)
	else: await key(KEY_D)
func yes() -> void:
	if pad: await btn(JOY_BUTTON_A)
	else: await key(KEY_ENTER)
func no() -> void:
	if pad: await btn(JOY_BUTTON_B)
	else: await key(KEY_ESCAPE)
func page(d: int) -> void:
	if pad: await btn(JOY_BUTTON_RIGHT_SHOULDER if d > 0 else JOY_BUTTON_LEFT_SHOULDER)
	else: await key(KEY_E if d > 0 else KEY_Q)
func is_top(c: Variant, what: String) -> void: ok(ui.top() != null and is_instance_of(ui.top(), c), what + " is on top (got %s)" % [ui.top()])
func focus() -> void: var m := ui.top(); ok(m != null and not m.items.is_empty() and m._can(m.sel) and m.cur().has("rect"), "focus is on a usable item in %s" % [m])
func goto(id: String) -> void:
	var m := ui.top(); var want := m.id_at(id); ok(want >= 0, "item %s exists" % id)
	for i in m.items.size() + 1:
		if m.sel == want: return
		await down()
	ok(m.sel == want, "can reach %s" % id)
func walk() -> void: ## all the way round, both directions
	var m := ui.top(); var usable := 0; for i in m.items.size(): if m._can(i): usable += 1
	var s0 := m.sel; var seen := {}
	for i in usable: await down(); focus(); seen[m.sel] = true
	ok(seen.size() == usable and m.sel == s0, "down visits all %d items and wraps" % usable); await up(); focus(); if usable > 1: ok(m.sel != s0, "up moves")
	await down(); ok(m.sel == s0, "down undoes up")
	for i in m.items.size(): if m._can(i): await mouse((m.items[i].rect as Rect2).get_center()); ok(m.sel == i, "mouse hover selects %s" % m.items[i].get("id", i))
	await mouse(Vector2(3, 3)); focus(); m.select(s0, true)
func idle(s := 0.7) -> void: await secs(s)
const BAK := "user://ui_nav_keep.cfg" ## the player's options while the test plays with them; empty = there were none
func _restore() -> void:
	var c := FileAccess.get_file_as_bytes(BAK); DirAccess.remove_absolute(BAK)
	if c.is_empty(): DirAccess.remove_absolute(Settings.PATH)
	else: var f := FileAccess.open(Settings.PATH, FileAccess.WRITE); f.store_buffer(c); f.close()
	Settings.load_cfg(); Settings.apply()
func arg(k: String) -> String:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--%s=" % k): return a.get_slice("=", 1)
	return ""
func _ready() -> void:
	if FileAccess.file_exists(BAK): _restore() # an earlier run was killed before it could put the options back
	var b := FileAccess.open(BAK, FileAccess.WRITE); b.store_buffer(FileAccess.get_file_as_bytes(Settings.PATH) if FileAccess.file_exists(Settings.PATH) else PackedByteArray()); b.close()
	keep = Settings.v.duplicate(); Game.progress = Game.fresh(); Game.progress.merge({"ash": 5000, "level": 1, "weapons": ["ls", "gs", "kt"]}, true); Game.progress.stats = {"vigor": 0, "endurance": 0, "strength": 0, "focus": 0}
	p = Stand.Hero.new(); add_child(p); var cam := SoulsCamera.new(); add_child(cam); cam.cine = true; Game.cam = cam
	ui = (load("res://ui/ui.tscn") as PackedScene).instantiate(); ui.fake_save = true; add_child(ui); await frames(3)
	for s: String in ["new_game", "continue_game", "quit_game", "quit_to_title", "skip_requested", "credits_finished"]: ui.connect(s, func() -> void: got.append(s))
	var only := arg("only").split(",", false)
	for d: bool in [false, true]:
		pad = d
		for t: String in ["title", "pause", "settings", "equip", "rest", "level", "until", "state", "mouse", "cine", "monkey"]:
			if not only.is_empty() and not t in only: continue
			if d and t in ["mouse", "cine"]: continue
			part = t; got.clear(); Game.progress.ash = 5000; Game.progress.level = 1; Game.progress.stats = {"vigor": 0, "endurance": 0, "strength": 0, "focus": 0}; p.apply_stats(true); await call("t_" + t); await clear(); print("done ", t, " ", "pad" if d else "key", "  ok ", n_ok, "  bad ", bad)
	_restore()
	print("UI NAV: %d checks passed, %d failed" % [n_ok, bad]); get_tree().quit(1 if bad else 0)
func clear() -> void: Game.resting = false; ui._clear(); Game.set_state(Game.State.BOOT); await frames(3); Events.fade.emit(0.0, 0.0, Color.BLACK); Events.letterbox.emit(false); await secs(0.2)
func play() -> void: Game.set_state(Game.State.PLAYING); await secs(0.7)
func pause() -> void:
	if pad: await btn(JOY_BUTTON_START)
	else: await key(KEY_ESCAPE)
	await idle(0.4)
func live(what: String) -> void: ok(ui.stack.is_empty() and Game.state == Game.State.PLAYING and not get_tree().paused and Game.can_control(), what + ": back in play, unpaused, no menu left")

func t_title() -> void:
	Game.set_state(Game.State.TITLE); await secs(1.2); is_top(UiTitle, "title"); ok(ui.title.stage == 0, "waits for a button"); await down(); ok(ui.title.stage == 1 if not pad else ui.title.stage == 0, "a key opens the menu, a stick twitch does not")
	if ui.title.stage == 0: await yes()
	await idle(); ok(got.is_empty(), "the first press starts nothing"); ok(ui.title.id_at("continue") == 0 and ui.title.cur().id == "continue", "Continue is offered and preselected with a save"); await walk()
	await goto("settings"); await yes(); await idle(); is_top(UiSettings, "settings"); await no(); await idle(); is_top(UiTitle, "title"); ok(ui.title.cur().id == "settings", "selection kept after settings")
	await goto("controls"); await yes(); await idle(); is_top(UiControls, "controls"); await no(); await idle(); is_top(UiTitle, "title")
	await goto("credits"); await yes(); await idle(1.2); ok(is_instance_valid(ui.credits), "credits roll"); await no(); await idle(1.4); ok(not is_instance_valid(ui.credits) and "credits_finished" in got, "credits can be left"); is_top(UiTitle, "title")
	await goto("quit"); await yes(); await idle(); is_top(UiConfirm, "quit asks"); focus(); await walk_h(); await no(); await idle(); is_top(UiTitle, "title"); ok(not "quit_game" in got, "no quit without a yes")
	await no(); await idle(0.3); is_top(UiTitle, "back on the title does nothing")
	await goto("new"); await yes(); await idle(); is_top(UiConfirm, "new game asks when a save exists"); ok(ui.top().cur().get("id", "") != "yes", "the safe answer is preselected"); await yes(); await idle(); ok(not "new_game" in got, "safe answer keeps the save"); is_top(UiTitle, "title")
	await goto("new"); await yes(); await idle(); await goto_h("yes"); await yes(); await secs(1.5); ok(got.count("new_game") == 1, "new_game emitted once (%s)" % [got]); ok(ui.stack.is_empty(), "title gone")
	Game.set_state(Game.State.BOOT); Game.set_state(Game.State.TITLE); await secs(1.2); await yes(); await idle(); await yes(); await secs(1.5); ok(got.count("continue_game") == 1 and ui.stack.is_empty(), "continue_game emitted once")
	Game.set_state(Game.State.BOOT); Game.set_state(Game.State.TITLE); await secs(1.2); await yes(); await idle(); await goto("quit"); await yes(); await idle(); await goto_h("yes"); await yes(); await idle(1.0); ok(got.count("quit_game") == 1, "quit_game emitted once")
func walk_h() -> void: var m := ui.top(); var a := m.sel; await right(); focus(); ok(m.sel != a, "right moves in the dialogue"); await left(); ok(m.sel == a, "left moves back")
func goto_h(id: String) -> void:
	var m := ui.top(); var want := m.id_at(id); ok(want >= 0, "dialogue has %s" % id)
	for i in 3: if m.sel != want: await right()
	ok(m.sel == want, "can reach %s" % id)
func t_pause() -> void:
	await play(); await pause(); is_top(UiPause, "pause"); ok(get_tree().paused and Game.state == Game.State.MENU, "game is paused"); await walk()
	await no(); await idle(); live("back"); await pause(); await yes(); await idle(); live("Resume")
	for q: Array in [["equip", UiEquip], ["settings", UiSettings], ["controls", UiControls], ["title", UiConfirm]]:
		await pause(); await goto(q[0]); await yes(); await idle(0.5); is_top(q[1], q[0]); ok(get_tree().paused, "still paused in %s" % q[0]); await no(); await idle(0.6); is_top(UiPause, "pause after " + q[0]); ok(ui.top().cur().id == q[0], "selection kept on " + q[0]); await no(); await idle(); live("after " + q[0])
	if pad: await pause(); await goto("settings"); await yes(); await idle(0.5); await btn(JOY_BUTTON_START); await idle(0.9); live("Start closes everything")
	await pause(); await pause(); await idle(); live("pause pressed twice"); for i in 6: await no()
	await idle(1.2); if not ui.stack.is_empty(): await no(); await idle()
	live("mashing back"); await pause(); await goto("title"); await yes(); await idle(); await goto_h("yes"); await yes(); await idle(); ok(got.count("quit_to_title") == 1, "quit_to_title emitted once"); ok(ui.stack.is_empty(), "all menus gone")
	Game.set_state(Game.State.TITLE); await frames(2); ok(not get_tree().paused, "title is not paused"); is_top(UiTitle, "title again")
func t_settings() -> void:
	await play(); await pause(); await goto("settings"); await yes(); await idle(0.5); UiSettings.last_tab = 0; var m := ui.top() as UiSettings; while m.tab_i != 0: await page(1)
	var touched := {}
	for tb in 4:
		ok(m.tab_i == tb, "page %d" % tb); await idle(0.4); await walk()
		for i in m.items.size():
			var e := m.items[i]; var id: String = e.id
			if e.kind == "button": continue
			await goto(id); var v0: Variant = Settings.v[id]; await right(); var v1: Variant = Settings.v[id]
			if v1 == v0: await left(); v1 = Settings.v[id]
			ok(v1 != v0, "%s changes" % id); ok(typeof(v1) == typeof(v0), "%s keeps its type" % id); touched[id] = true
			if e.kind == "slider":
				if pad: await stick(JOY_AXIS_LEFT_X, 1.0, 150)
				else: await key(KEY_RIGHT, 150)
				ok(is_equal_approx(float(Settings.v[id]), float(e.max)), "%s: holding right runs to the end (%s)" % [id, Settings.v[id]]); await right(); ok(is_equal_approx(float(Settings.v[id]), float(e.max)), "%s stops at the end" % id)
			var c := ConfigFile.new(); c.load(Settings.PATH); ok(c.get_value("s", id, null) == Settings.v[id], "%s is saved" % id)
		if m.id_at("view") >= 0: await goto("view"); await yes(); await idle(0.5); is_top(UiControls, "view controls"); await no(); await idle(0.5); is_top(UiSettings, "settings")
		await goto("reset"); await yes(); await frames(3)
		for e in m.items: if m.defaults.has(e.id): ok(Settings.v[e.id] == m.defaults[e.id], "%s restored to default" % e.id)
		await page(1)
	ok(m.tab_i == 0, "pages wrap"); await page(-1); ok(m.tab_i == 3, "pages wrap backwards")
	for k: String in keep: ok(touched.has(k), "setting %s is reachable" % k)
	Settings.setv("render_scale", 0.75); ok(is_equal_approx(get_viewport().scaling_3d_scale, 0.75), "render scale applied"); Settings.setv("brightness", 1.2); ok(ui._bright.visible, "brightness applied"); Settings.setv("brightness", 1.0); Settings.setv("render_scale", 1.0); ok(not ui._bright.visible, "no brightness pass at 100%")
	await no(); await idle(0.6); await no(); await idle(); live("after settings")
func t_equip() -> void:
	p.equip("ls")
	for id: String in ["gs", "kt", "ls"]:
		await play(); await pause(); await goto("equip"); await yes(); await idle(0.5); is_top(UiEquip, "equipment"); await walk(); await goto(id); await yes(); await idle(0.5); while ui.top(): await no(); await idle()
		live("equip"); ok(p.weapon == id and Game.progress.equipped == id, "%s in hand (%s)" % [id, p.weapon])
func rest() -> void: await play(); Game.resting = true; Events.oathflame_rested.emit(p); await idle(0.8)
func t_rest() -> void:
	await rest(); is_top(UiRest, "rest"); ok(not get_tree().paused, "the fire keeps burning"); await walk(); await goto("level"); await yes(); await idle(); is_top(UiLevel, "level up"); await no(); await idle(); is_top(UiRest, "rest"); await goto("until"); await yes(); await idle(); is_top(UiUntil, "until"); await walk(); await no(); await idle(); is_top(UiRest, "rest")
	await goto("leave"); await yes(); await idle(1.0); ok(not Game.resting, "Leave stands up"); live("Leave"); await rest(); await no(); await idle(1.0); ok(not Game.resting, "back stands up"); live("back")
func t_level() -> void: ## the bars must be gone while the fire menu is open, even right after a fight
	await play(); ui.hud.wake(3.0); await secs(0.5); ok(ui.hud.vis > 0.9, "bars are awake before the rest"); await rest(); await secs(0.5); ok(ui.hud.vis <= 0.0, "bars leave for the rest menu"); await no(); await idle()

	Game.progress.ash = 1000; Game.progress.level = 1; Game.progress.stats = {"vigor": 0, "endurance": 0, "strength": 0, "focus": 0}; p.apply_stats(true); var hp0: float = p.max_hp
	await rest(); await goto("level"); await yes(); await idle(); var m := ui.top() as UiLevel; await walk(); await goto("vigor"); await right(); await right(); ok(int(m.add.vigor) == 2, "two points planned"); ok(is_equal_approx(p.max_hp, hp0), "preview leaves the player alone"); ok(float(m.now.hp) > float(m.was.hp), "preview shows more health"); await left(); ok(int(m.add.vigor) == 1, "one taken back"); await down(); await right(); focus()
	var c := m.cost(); ok(c == 180 + 230, "cost of two levels (%d)" % c); await no(); await idle(); ok(Game.progress.ash == 1000 and Game.progress.level == 1, "leaving spends nothing"); await yes(); await idle(); m = ui.top() as UiLevel; ok(m != null and m.count() == 0, "plan discarded"); await goto("vigor")
	for i in 40: await right()
	ok(m.cost() <= 1000 and m.cost(m.count() + 1) > 1000, "cannot plan beyond the purse (%d points, %d ash)" % [m.count(), m.cost()]); var n := m.count(); c = m.cost(); await goto("ok"); await yes(); await idle(0.4)
	ok(Game.progress.ash == 1000 - c, "ash spent"); ok(Game.progress.level == 1 + n and Game.progress.stats.vigor == n, "levels gained"); ok(p.max_hp > hp0 and is_equal_approx(p.hp, p.max_hp), "health grown and full"); focus(); await no(); await idle(); await no(); await idle(1.0); live("after levelling")
func t_until() -> void:
	var resets := [0]; var f := func() -> void: resets[0] += 1
	Events.world_reset.connect(f); await rest(); await goto("until"); await yes(); await idle(); await goto("dawn"); await yes(); await secs(1.3); ok(ui.fader.al > 0.95, "night passes in black (%.2f)" % ui.fader.al); await no(); await yes(); await secs(6.5); ok(resets[0] == 1, "world reset once"); is_top(UiRest, "back at the fire"); ok(ui.fader.al < 0.05, "light returns"); await no(); await idle(1.0); live("after waiting"); Events.world_reset.disconnect(f)
func t_state() -> void: ## things that interrupt a menu
	Game.set_state(Game.State.TITLE); await secs(1.2); Game.set_state(Game.State.PLAYING); await frames(8); ok(ui.top() is UiTitle and ui.top().closing, "title is still fading over the game"); await pause(); is_top(UiPause, "pause under the fading title"); await secs(0.8); is_top(UiPause, "pause survives the end of the fade"); ok(get_tree().paused, "game is paused"); await no(); await idle(); live("after an early pause")
	await play(); await pause(); await goto("settings"); await yes(); await idle(0.4); Game.set_state(Game.State.DEAD); await frames(3); ok(ui.stack.is_empty() and not get_tree().paused, "death clears the menus"); await pause(); ok(ui.stack.is_empty(), "no pause while dead")
	Game.set_state(Game.State.CUTSCENE); await pause(); ok(ui.stack.is_empty(), "no pause in a cutscene"); await play(); await rest(); await pause(); ok(not ui.top() is UiPause, "no pause menu over the fire"); Game.resting = false; ui._clear(); await play(); ui.loading(0.4, true); await secs(0.6); await pause(); ok(ui.stack.is_empty(), "no pause while loading"); ui.loading(1.0, false); await secs(1.6); await pause(); is_top(UiPause, "pause works after loading"); await no(); await idle(); live("end")
func t_mouse() -> void:
	await play(); await pause(); var m := ui.top(); await click((m.items[m.id_at("settings")].rect as Rect2).get_center()); await idle(0.5); is_top(UiSettings, "click opens settings"); var s := ui.top() as UiSettings
	await click(s._tab_rect(2).get_center()); await idle(0.4); ok(s.tab_i == 2, "click on a tab"); var i := s.id_at("music"); var tr := s._track(s.items[i]); await mouse(tr.get_center()); await mbtn(Vector2(tr.position.x + tr.size.x * 0.25, tr.get_center().y), true); ok(absf(float(Settings.v.music) - 0.25) < 0.03, "click on a slider sets it (%s)" % Settings.v.music); await mouse(Vector2(tr.position.x + tr.size.x * 0.8, tr.get_center().y + 200.0)); ok(absf(float(Settings.v.music) - 0.8) < 0.03, "drag follows outside the row"); await mbtn(tr.get_center(), false); await mouse(Vector2(tr.position.x, tr.get_center().y)); ok(absf(float(Settings.v.music) - 0.8) < 0.03, "release ends the drag")
	await click(s._tab_rect(0).get_center()); await idle(0.4); i = s.id_at("damage_numbers"); var b: bool = Settings.v.damage_numbers; await click(Vector2(s._track(s.items[i]).get_center().x, (s.items[i].rect as Rect2).get_center().y)); ok(Settings.v.damage_numbers != b, "click flips a toggle"); await click(Vector2(1800, 1000), MOUSE_BUTTON_RIGHT); await idle(0.5); is_top(UiPause, "right click goes back"); await click(Vector2(1800, 1000)); ok(ui.top() is UiPause, "click on nothing does nothing"); await click((m.items[0].rect as Rect2).get_center()); await idle(); live("click Resume")
	await rest(); await goto("level"); await yes(); await idle(); var l := ui.top() as UiLevel; var r: Rect2 = l.items[1].rect; await click(Vector2(r.end.x - 43, r.get_center().y)); ok(int(l.add.endurance) == 1, "click the right arrow"); await click(Vector2(r.end.x - 147, r.get_center().y)); ok(int(l.add.endurance) == 0, "click the left arrow")
func t_cine() -> void:
	Game.set_state(Game.State.CUTSCENE); await secs(0.3); Events.fade.emit(1.0, 0.5, Color.BLACK); await frames(15); ok(absf(ui.fader.al - 0.5) < 0.06, "fade is half way at half time (%.2f)" % ui.fader.al); await frames(17); ok(is_equal_approx(ui.fader.al, 1.0), "fade is complete on time"); Events.fade.emit(0.0, 0.0, Color.BLACK); await frames(2); ok(ui.fader.al == 0.0 and not ui.fader.visible, "zero-time fade cuts")
	Events.letterbox.emit(true); await secs(1.5); ok(is_equal_approx(ui.box.k, 1.0) and ui.box.height() > 40.0, "letterbox in"); Events.letterbox.emit(false); await secs(1.5); ok(ui.box.k == 0.0, "letterbox out")
	await key(KEY_A, 4); await secs(0.2); ok(ui.skip.show_t > 0.0, "any key shows the skip hint"); await key(KEY_SPACE, 12); await frames(2); ok(not "skip_requested" in got, "a tap does not skip"); await key(KEY_SPACE, 110); ok(got.count("skip_requested") == 1, "holding skips once (%d)" % got.count("skip_requested")); ui.skip_enabled = false; await key(KEY_SPACE, 110); ok(got.count("skip_requested") == 1, "skip can be disabled"); ui.skip_enabled = true
	Game.set_state(Game.State.PLAYING); Settings.v.subtitles = 2; Events.subtitle.emit("Oldren", "Go.", "行け。", 1.0); await secs(0.5); ok(not ui.subs.cur.is_empty() and ui.subs.cur.en[0] == "Go.", "subtitle shown"); await secs(1.4); ok(ui.subs.cur.is_empty(), "subtitle gone after its time")
func t_monkey() -> void: ## random presses with invariants, then the way out must still work
	var R := RandomNumberGenerator.new(); R.seed = (7 if pad else 3) + int(arg("seed")); await play(); var worst := ""
	for i in (int(arg("n")) if arg("n") else 400):
		if ui.stack.is_empty() and Game.state != Game.State.PLAYING: Game.set_state(Game.State.PLAYING); await frames(2)
		if ui.stack.is_empty(): await pause()
		match R.randi() % 9:
			0, 1: await down()
			2: await up()
			3: await left()
			4, 5: await right()
			6, 7: await yes()
			8:
				if R.randf() < 0.5: await no()
				else: await page(1 if R.randf() < 0.5 else -1)
		if is_instance_valid(ui.credits): ui.credits.skip()
		await frames(R.randi() % 14); var m := ui.top()
		if m and not m.closing and (not m._can(m.sel) or m.items.is_empty()): worst = "no focus in %s after %d" % [m, i]
		if m == null and get_tree().paused and Game.state != Game.State.MENU: worst = "paused without a menu after %d" % i
		if m and Game.state == Game.State.PLAYING and not m is UiRest and not ui.stack[0] is UiRest: worst = "menu %s open while playing after %d" % [m, i]
	ok(worst == "", "invariants hold: " + worst); if ui.stack.is_empty() and Game.state != Game.State.PLAYING: await play()
	for i in 6: if ui.top(): await no(); await idle(0.5)
	live("after the monkey")
