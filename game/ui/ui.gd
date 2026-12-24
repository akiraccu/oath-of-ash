class_name GameUI extends Node
## The whole interface. Owns the canvas layers, the menu stack and all menu input. See docs/UI.md for the contract.
signal new_game
signal continue_game
signal quit_game
signal quit_to_title
signal skip_requested
signal credits_finished
const K := preload("res://ui/kit.gd")
var locked := Callable() ## returns true while the flow is between two places (the seraph falls, the mist closes): no pause then
var skip_enabled := true:
	set(v):
		skip_enabled = v
		if skip: skip.enabled = v
var title_skip_press := false; var fake_save := false
var hud: UiHud; var marks: UiMarks; var boss_bar: UiBossBar; var notes: UiNotes; var box: UiCine.Letterbox; var fader: UiCine.Fade; var subs: UiCine.Subs; var skip: UiCine.Skip; var loader: UiLoading; var credits: UiCredits; var title: UiTitle
var stack: Array[UiMenu] = []; var backdrop: ColorRect; var bmat: ShaderMaterial; var blur_k := 0.0; var t := 0.0; var apply_video := true; var _bright: ColorRect; var _bbc: BackBufferCopy; var layers := {}
var _dir := Vector2i.ZERO; var _rep := 0.0; var _run := 0; var _stick := Vector2i.ZERO; var _pend_equip := ""; var _paused_by_us := false; var _rest_open := false
func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS; process_priority = 60 # after the camera
	for e: Array in [["bright", 5], ["hud", 10], ["note", 20], ["title", 30], ["box", 35], ["fade", 40], ["subs", 45], ["menu", 50], ["load", 60]]: var c := CanvasLayer.new(); c.layer = e[1]; c.name = String(e[0]).capitalize(); add_child(c); layers[e[0]] = c
	marks = UiMarks.new(); layers.hud.add_child(marks); hud = UiHud.new(); layers.hud.add_child(hud); _abc = _alphabet(); boss_bar = UiBossBar.new(); layers.hud.add_child(boss_bar); notes = UiNotes.new(); layers.note.add_child(notes); box = UiCine.Letterbox.new(); layers.box.add_child(box); fader = UiCine.Fade.new(); layers.fade.add_child(fader)
	subs = UiCine.Subs.new(); subs.box = box; subs.boss = boss_bar; notes.subs = subs; layers.subs.add_child(subs); skip = UiCine.Skip.new(); skip.box = box; skip.enabled = skip_enabled; skip.done.connect(func() -> void: skip_requested.emit()); layers.subs.add_child(skip); loader = UiLoading.new(); layers.load.add_child(loader)
	backdrop = ColorRect.new(); backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE; bmat = ShaderMaterial.new(); bmat.shader = preload("res://ui/backdrop.gdshader"); bmat.set_shader_parameter("noise", K.tex("noise")); backdrop.material = bmat; backdrop.visible = false; layers.menu.add_child(backdrop)
	Events.state_changed.connect(_state); Events.oathflame_rested.connect(func(_f: Node3D) -> void: open_rest())
	_bbc = BackBufferCopy.new(); _bbc.copy_mode = BackBufferCopy.COPY_MODE_VIEWPORT; layers.bright.add_child(_bbc); _bright = ColorRect.new(); _bright.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); _bright.mouse_filter = Control.MOUSE_FILTER_IGNORE; var gm := ShaderMaterial.new(); gm.shader = preload("res://ui/gamma.gdshader"); _bright.material = gm; layers.bright.add_child(_bright); Settings.changed.connect(_video); _video()
	var cur := K.icon("cursor")
	if cur and DisplayServer.get_name() != "headless": Input.set_custom_mouse_cursor(cur, Input.CURSOR_ARROW, Vector2(3, 2))
	if Game.state == Game.State.TITLE: _state(Game.State.TITLE)

# ---------- public ----------
func loading(progress: float, on: bool) -> void: loader.go(progress, on)
func title_card(seconds := 5.0) -> void: var c := UiCredits.Card.new(); c.T = seconds; layers.subs.add_child(c)
func credits_roll(full := true) -> void:
	if is_instance_valid(credits): return
	credits = UiCredits.new(); credits.full = full; layers.load.add_child(credits); credits.finished.connect(func() -> void: credits = null; credits_finished.emit())
func skip_hint(on: bool) -> void: skip.forced = on
func hud_force(mode: int) -> void: hud.force = mode
func menu_open() -> bool: return not stack.is_empty() or is_instance_valid(credits)
func top() -> UiMenu: return stack.back() if stack else null
func open(m: UiMenu) -> UiMenu: m.ui = self; stack.append(m); (layers.title if m is UiTitle else layers.menu).add_child(m); return m
func pop(m: UiMenu) -> void:
	stack.erase(m); m.queue_free()
	if m == title: title = null
	if m is UiPause: _resume()
	elif m is UiRest: _leave_rest()
func open_pause() -> void:
	if Game.state != Game.State.PLAYING or is_instance_valid(credits) or Game.resting or loader.on or locked.is_valid() and locked.call() or stack.any(func(m: UiMenu) -> bool: return not m.closing): return # a title that is still fading out must not swallow the key
	_paused_by_us = true; Game.set_state(Game.State.MENU); open(UiPause.new()); K.snd("menu_confirm", -3.0, 0.9)
func open_rest() -> void:
	for m: UiMenu in stack.duplicate(): stack.erase(m); m.queue_free() # a page that is still fading out must not leave him sitting there without a menu
	_rest_open = true; open(UiRest.new())
func leave_to_title() -> void: ## called by the confirm dialogue
	_paused_by_us = false; _clear(); _apply_equip()
	if quit_to_title.get_connections().is_empty(): Game.save(); Game.set_state(Game.State.TITLE)
	else: quit_to_title.emit()
func do_quit() -> void:
	if quit_game.get_connections().is_empty(): get_tree().quit()
	else: quit_game.emit()
func equipped() -> String: return _pend_equip if _pend_equip != "" else String(Game.progress.equipped)
func equip(id: String) -> void: _pend_equip = id; Game.progress.equipped = id

## Brightness (gamma over the finished 3D image, no cost at 100%) and render scale. Set apply_video = false if something else handles them.
func _video() -> void:
	var b := float(Settings.v.brightness); var on := apply_video and absf(b - 1.0) > 0.01; _bbc.visible = on; _bright.visible = on; (_bright.material as ShaderMaterial).set_shader_parameter("gamma", 1.0 / maxf(b, 0.1))
	if apply_video: var sc := clampf(float(Settings.v.render_scale), 0.25, 2.0); if not is_equal_approx(get_viewport().scaling_3d_scale, sc): get_viewport().scaling_3d_scale = sc

# ---------- state ----------
func _resume() -> void:
	if _paused_by_us and Game.state == Game.State.MENU: Game.set_state(Game.State.PLAYING)
	_paused_by_us = false; _apply_equip()
func _apply_equip() -> void:
	var id := _pend_equip; _pend_equip = ""; var p := Game.player
	if id == "" or not is_instance_valid(p) or p.weapon == id: return
	p._swap(id)
	if p.swapping < 0.0: p.equip(id)
func _leave_rest() -> void: _rest_open = false; if Game.resting: Game.stop_rest()
func _clear() -> void:
	for m: UiMenu in stack.duplicate(): stack.erase(m); m.queue_free()
	title = null; _rest_open = false
func _state(s: int) -> void:
	match s:
		Game.State.TITLE: _paused_by_us = false; _clear(); title = open(UiTitle.new()) as UiTitle
		Game.State.MENU: pass
		_:
			for m: UiMenu in stack.duplicate():
				if m is UiTitle:
					if not m.closing: m.speed = 1.6; m.close()
				elif s != Game.State.PLAYING: # a cutscene, death or victory takes the screen
					stack.erase(m); m.queue_free(); _paused_by_us = false; _rest_open = false
func _notification(w: int) -> void:
	if w == NOTIFICATION_APPLICATION_FOCUS_OUT and is_inside_tree() and not Game.test_mode: open_pause()
## Every large letter the game will ever show, made one per frame while nobody plays: the first YOU DIED or area title must not cost a stumble in the middle of a fight.
var _abc: Array = []
func _alphabet() -> Array:
	var o := []; var q := func(k: String, s: String) -> void: for c in s: if not [k, c] in o: o.append([k, c])
	q.call("czM", "0123456789"); q.call("czbM", "0123456789")
	for e: Array in UiNotes.KIND.values() + World.TITLES.values(): for s: String in [e[0], e[1]]: q.call("jpbM" if s.unicode_at(0) > 0x2e80 else "czM", s)
	return o
func _process(dd: float) -> void:
	var d := K.rd(dd); t += d; var want := 0.0
	if _abc and Game.state != Game.State.PLAYING: var c: Array = _abc.pop_back(); K.letters(c[0], c[1])
	for m in stack: if (m is UiPause and not m.closing) or ((m is UiSettings or m is UiControls or m is UiEquip) and not m.closing): want = 1.0
	if not boss_bar.m in [UiBossBar.M.OFF, UiBossBar.M.BREAK]: hud.wake() # as long as the seraph stands the knight's bars stay
	hud.hush = _rest_open; marks.hush = _rest_open; blur_k = move_toward(blur_k, want, d * 4.5); backdrop.visible = blur_k > 0.0
	if backdrop.visible: var vp := get_viewport().get_visible_rect().size; bmat.set_shader_parameter("k", blur_k * blur_k * (3.0 - 2.0 * blur_k)); bmat.set_shader_parameter("t", t); bmat.set_shader_parameter("aspect", Vector2(vp.x / vp.y, 1.0))
	_mouse_mode()
	if not menu_open(): _dir = Vector2i.ZERO; _stick = Vector2i.ZERO; return
	var h := _stick if _stick != Vector2i.ZERO else _dir
	if h == Vector2i.ZERO: _run = 0
	elif stack:
		_rep -= d
		if _rep <= 0.0: _run += 1; _rep = 0.03 if _run > 7 and h.x != 0 and top().cur().get("kind", "") == "slider" else 0.085; top().nav(h)
func _mouse_mode() -> void:
	if Game.test_mode or DisplayServer.get_name() == "headless": return
	var want := -1
	if stack and top().modal and not top().closing: want = Input.MOUSE_MODE_HIDDEN if Settings.using_pad else Input.MOUSE_MODE_VISIBLE
	elif Game.state in [Game.State.PLAYING, Game.State.CUTSCENE, Game.State.DEAD]: want = Input.MOUSE_MODE_CAPTURED
	if want >= 0 and Input.mouse_mode != want: Input.mouse_mode = want as Input.MouseMode

# ---------- input ----------
const KEYS := {KEY_UP: Vector2i.UP, KEY_W: Vector2i.UP, KEY_DOWN: Vector2i.DOWN, KEY_S: Vector2i.DOWN, KEY_LEFT: Vector2i.LEFT, KEY_A: Vector2i.LEFT, KEY_RIGHT: Vector2i.RIGHT, KEY_D: Vector2i.RIGHT}
const PADS := {JOY_BUTTON_DPAD_UP: Vector2i.UP, JOY_BUTTON_DPAD_DOWN: Vector2i.DOWN, JOY_BUTTON_DPAD_LEFT: Vector2i.LEFT, JOY_BUTTON_DPAD_RIGHT: Vector2i.RIGHT}
func _input(e: InputEvent) -> void:
	Settings._input(e) # an open menu keeps the event for itself: without this the autoload never learns that the player has picked up the pad
	if loader.on: get_viewport().set_input_as_handled(); return
	if is_instance_valid(credits):
		if (e is InputEventKey and e.pressed and e.physical_keycode in [KEY_ESCAPE, KEY_ENTER, KEY_BACKSPACE]) or (e is InputEventJoypadButton and e.pressed and e.button_index in [JOY_BUTTON_B, JOY_BUTTON_START]): credits.skip()
		get_viewport().set_input_as_handled(); return
	if stack.is_empty() or stack.size() == 1 and stack[0] is UiTitle and stack[0].closing and Game.state in [Game.State.PLAYING, Game.State.CUTSCENE]: # the game already runs under the fading title
		if e.is_action_pressed("pause") and Game.state == Game.State.PLAYING: open_pause(); get_viewport().set_input_as_handled()
		elif Game.state == Game.State.CUTSCENE and _is_press(e): skip.poke()
		return
	if e is InputEventMouseMotion or e is InputEventMouseButton or e is InputEventKey or e is InputEventJoypadButton or e is InputEventJoypadMotion: _menu_input(e); get_viewport().set_input_as_handled()
func _is_press(e: InputEvent) -> bool: return (e is InputEventKey and e.pressed and not e.echo) or (e is InputEventMouseButton and e.pressed) or (e is InputEventJoypadButton and e.pressed)
func _go(v: Vector2i) -> void: _dir = v; _rep = 0.36; _run = 0; top().nav(v)
func _menu_input(e: InputEvent) -> void:
	var m := top()
	if m == title and title and title.stage == 0 and not title.closing:
		if _is_press(e): title.any_key()
		return
	if e is InputEventKey:
		var k: int = e.physical_keycode if e.physical_keycode != KEY_NONE else e.keycode
		if e.echo: return
		if KEYS.has(k):
			if e.pressed: _go(KEYS[k])
			elif _dir == KEYS[k]: _dir = Vector2i.ZERO
		elif e.pressed:
			match k:
				KEY_ENTER, KEY_KP_ENTER, KEY_SPACE: m.accept()
				KEY_ESCAPE, KEY_BACKSPACE: m.back()
				KEY_Q, KEY_PAGEUP: m.tab(-1)
				KEY_E, KEY_PAGEDOWN:
					if m is UiSettings: m.tab(1)
					elif k == KEY_E: m.accept()
	elif e is InputEventJoypadButton:
		if PADS.has(e.button_index):
			if e.pressed: _go(PADS[e.button_index])
			elif _dir == PADS[e.button_index]: _dir = Vector2i.ZERO
		elif e.pressed:
			match e.button_index:
				JOY_BUTTON_A: m.accept()
				JOY_BUTTON_B: m.back()
				JOY_BUTTON_START:
					if stack[0] is UiPause: K.snd("menu_back"); _close_all()
					else: m.accept()
				JOY_BUTTON_LEFT_SHOULDER: m.tab(-1)
				JOY_BUTTON_RIGHT_SHOULDER: m.tab(1)
	elif e is InputEventJoypadMotion:
		if e.axis == JOY_AXIS_LEFT_X or e.axis == JOY_AXIS_LEFT_Y:
			var horiz: bool = e.axis == JOY_AXIS_LEFT_X; var v: float = e.axis_value; var o := _stick; var held: bool = (_stick.x != 0) if horiz else (_stick.y != 0)
			if absf(v) > 0.55 and _stick == Vector2i.ZERO: _stick = Vector2i(int(signf(v)), 0) if horiz else Vector2i(0, int(signf(v)))
			elif held and (absf(v) < 0.35 or signf(v) != (_stick.x if horiz else _stick.y)): _stick = Vector2i.ZERO
			if _stick != o and _stick != Vector2i.ZERO: _rep = 0.36; _run = 0; m.nav(_stick)
	elif e is InputEventMouseMotion:
		if e.relative.length() > 0.5 or m.drag >= 0: m.hover(e.position)
	elif e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed: m.click(e.position)
			else: m.release()
		elif e.pressed and e.button_index == MOUSE_BUTTON_RIGHT: m.back()
		elif e.pressed and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]: m.nav(Vector2i(0, -1 if e.button_index == MOUSE_BUTTON_WHEEL_UP else 1))
func _close_all() -> void: ## Start closes every pause page at once
	for i in range(stack.size() - 1, 0, -1): stack[i].close()
	stack[0].close()
