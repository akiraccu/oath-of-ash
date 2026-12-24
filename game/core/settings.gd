extends Node
## Persistent options + input map (created in code so keyboard/mouse and gamepad always match).
signal changed
const PATH := "user://settings.cfg"
var v := {
	"master": 0.9, "music": 0.75, "sfx": 0.9, "voice": 1.0, "ambience": 0.8,
	"sens": 1.0, "pad_sens": 1.0, "invert_y": false, "vibration": true, "shake": 1.0,
	"fullscreen": true, "vsync": true, "quality": 2, "render_scale": 1.0, "brightness": 1.0, "fps_cap": 0,
	"subtitles": 2, "damage_numbers": true, "hud_scale": 1.0,
} ## quality 0 low 1 medium 2 high 3 ultra ; subtitles 0 off 1 EN 2 EN+JP
var using_pad := false
func _init() -> void:
	_build_input()
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for b: String in ["Music", "SFX", "Voice", "Ambience"]:
		if AudioServer.get_bus_index(b) < 0:
			AudioServer.add_bus(); var i := AudioServer.bus_count - 1; AudioServer.set_bus_name(i, b); AudioServer.set_bus_send(i, "Master")
	var lim := AudioEffectHardLimiter.new(); lim.ceiling_db = -1.0; AudioServer.add_bus_effect(0, lim) # several loud hits at once must not clip
	load_cfg(); apply()
func _input(e: InputEvent) -> void:
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.4): using_pad = true
	elif e is InputEventKey or e is InputEventMouseButton or (e is InputEventMouseMotion and e.relative.length() > 2.0): using_pad = false
func load_cfg() -> void:
	var c := ConfigFile.new()
	if c.load(PATH) == OK:
		for k: String in v: v[k] = c.get_value("s", k, v[k])
func save_cfg() -> void:
	if "--test" in OS.get_cmdline_user_args(): return # tests never touch what the player has chosen
	var c := ConfigFile.new()
	for k: String in v: c.set_value("s", k, v[k])
	c.save(PATH)
func setv(k: String, val: Variant) -> void:
	v[k] = val; apply(); save_cfg()
func apply() -> void:
	for p: Array in [["Master", "master"], ["Music", "music"], ["SFX", "sfx"], ["Voice", "voice"], ["Ambience", "ambience"]]:
		var i := AudioServer.get_bus_index(p[0])
		if i >= 0: AudioServer.set_bus_volume_db(i, linear_to_db(maxf(0.0001, float(v[p[1]]))))
	if not OS.has_feature("movie") and not "--test" in OS.get_cmdline_user_args() and DisplayServer.get_name() != "headless":
		var m := DisplayServer.WINDOW_MODE_FULLSCREEN if v.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != m: DisplayServer.window_set_mode(m)
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if v.vsync else DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = int(v.fps_cap)
	changed.emit()
func _build_input() -> void:
	var K := func(c: int) -> InputEvent: var e := InputEventKey.new(); e.physical_keycode = c as Key; return e
	var M := func(b: int) -> InputEvent: var e := InputEventMouseButton.new(); e.button_index = b as MouseButton; return e
	var B := func(b: int) -> InputEvent: var e := InputEventJoypadButton.new(); e.button_index = b as JoyButton; e.device = -1; return e
	var A := func(a: int, s: float) -> InputEvent: var e := InputEventJoypadMotion.new(); e.axis = a as JoyAxis; e.axis_value = s; e.device = -1; return e
	var t := {
		"move_f": [K.call(KEY_W), A.call(JOY_AXIS_LEFT_Y, -1.0)], "move_b": [K.call(KEY_S), A.call(JOY_AXIS_LEFT_Y, 1.0)],
		"move_l": [K.call(KEY_A), A.call(JOY_AXIS_LEFT_X, -1.0)], "move_r": [K.call(KEY_D), A.call(JOY_AXIS_LEFT_X, 1.0)],
		"look_u": [A.call(JOY_AXIS_RIGHT_Y, -1.0)], "look_d": [A.call(JOY_AXIS_RIGHT_Y, 1.0)], "look_l": [A.call(JOY_AXIS_RIGHT_X, -1.0)], "look_r": [A.call(JOY_AXIS_RIGHT_X, 1.0)],
		"dodge": [K.call(KEY_SPACE), B.call(JOY_BUTTON_B)],          # tap = roll / backstep, hold = sprint
		"sprint": [K.call(KEY_SHIFT)], "walk": [K.call(KEY_ALT)],
		"attack": [M.call(MOUSE_BUTTON_LEFT), B.call(JOY_BUTTON_RIGHT_SHOULDER)], "heavy": [K.call(KEY_F), M.call(MOUSE_BUTTON_XBUTTON1), A.call(JOY_AXIS_TRIGGER_RIGHT, 1.0)],
		"guard": [M.call(MOUSE_BUTTON_RIGHT), B.call(JOY_BUTTON_LEFT_SHOULDER)], "art": [K.call(KEY_Q), A.call(JOY_AXIS_TRIGGER_LEFT, 1.0)],
		"parry": [K.call(KEY_C), B.call(JOY_BUTTON_Y)],
		"lock": [M.call(MOUSE_BUTTON_MIDDLE), K.call(KEY_TAB), B.call(JOY_BUTTON_RIGHT_STICK)], "heal": [K.call(KEY_R), B.call(JOY_BUTTON_X)], "interact": [K.call(KEY_E), B.call(JOY_BUTTON_A)],
		"weapon_next": [K.call(KEY_X), M.call(MOUSE_BUTTON_WHEEL_DOWN), B.call(JOY_BUTTON_DPAD_RIGHT)], "weapon_prev": [K.call(KEY_Z), M.call(MOUSE_BUTTON_WHEEL_UP), B.call(JOY_BUTTON_DPAD_LEFT)],
		"weapon_1": [K.call(KEY_1)], "weapon_2": [K.call(KEY_2)], "weapon_3": [K.call(KEY_3)],
		"pause": [K.call(KEY_ESCAPE), B.call(JOY_BUTTON_START)], "skip": [K.call(KEY_SPACE), K.call(KEY_ENTER), K.call(KEY_ESCAPE), B.call(JOY_BUTTON_A), B.call(JOY_BUTTON_START)],
	}
	for a: String in t:
		if InputMap.has_action(a): InputMap.erase_action(a)
		InputMap.add_action(a, 0.35 if a in ["heavy", "art"] else 0.2)
		for e: InputEvent in t[a]: InputMap.action_add_event(a, e)
