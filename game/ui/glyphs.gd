class_name UiGlyph extends RefCounted
## Own drawn key caps, mouse and gamepad buttons, and text with inline {action} glyphs. Labels come from the live input map, the device from Settings.using_pad.
const K := preload("res://ui/kit.gd")
## Menu-only pseudo actions: [keyboard event, pad event]
static var _ui := {}
static func _menu_ev(n: String, pad: bool) -> InputEvent:
	if _ui.is_empty():
		var k := func(c: int) -> InputEvent: var e := InputEventKey.new(); e.physical_keycode = c as Key; return e
		var b := func(c: int) -> InputEvent: var e := InputEventJoypadButton.new(); e.button_index = c as JoyButton; return e
		_ui = {"ui:ok": [k.call(KEY_ENTER), b.call(JOY_BUTTON_A)], "ui:back": [k.call(KEY_ESCAPE), b.call(JOY_BUTTON_B)], "ui:tab_l": [k.call(KEY_Q), b.call(JOY_BUTTON_LEFT_SHOULDER)], "ui:tab_r": [k.call(KEY_E), b.call(JOY_BUTTON_RIGHT_SHOULDER)],
			"ui:left": [k.call(KEY_LEFT), b.call(JOY_BUTTON_DPAD_LEFT)], "ui:right": [k.call(KEY_RIGHT), b.call(JOY_BUTTON_DPAD_RIGHT)], "ui:reset": [k.call(KEY_R), b.call(JOY_BUTTON_Y)]}
	return _ui[n][1 if pad else 0]
static func event(action: String, pad: bool) -> InputEvent:
	if action.begins_with("ui:"): return _menu_ev(action, pad)
	if action == "sprint" and pad: action = "dodge" # one button on the pad: tap to roll, hold to run
	if not InputMap.has_action(action): return null
	for e in InputMap.action_get_events(action):
		if (e is InputEventJoypadButton or e is InputEventJoypadMotion) == pad: return e
	return null
static func key_name(e: InputEventKey) -> String:
	var c := e.physical_keycode if e.physical_keycode != KEY_NONE else e.keycode
	match c:
		KEY_SPACE: return "Space"
		KEY_ESCAPE: return "Esc"
		KEY_ENTER: return "Enter"
		KEY_SHIFT: return "Shift"
		KEY_CTRL: return "Ctrl"
		KEY_ALT: return "Alt"
		KEY_TAB: return "Tab"
		KEY_LEFT: return "<"
		KEY_RIGHT: return ">"
		KEY_UP: return "^"
		KEY_DOWN: return "v"
	if DisplayServer.get_name() != "headless":
		var l := DisplayServer.keyboard_get_label_from_physical(c)
		if l != KEY_NONE: c = l
	return OS.get_keycode_string(c).to_upper()
static func pad_name(e: InputEvent) -> String:
	if e is InputEventJoypadButton:
		match e.button_index:
			JOY_BUTTON_A: return "A"
			JOY_BUTTON_B: return "B"
			JOY_BUTTON_X: return "X"
			JOY_BUTTON_Y: return "Y"
			JOY_BUTTON_LEFT_SHOULDER: return "LB"
			JOY_BUTTON_RIGHT_SHOULDER: return "RB"
			JOY_BUTTON_LEFT_STICK: return "L3"
			JOY_BUTTON_RIGHT_STICK: return "R3"
			JOY_BUTTON_DPAD_LEFT: return "dl"
			JOY_BUTTON_DPAD_RIGHT: return "dr"
			JOY_BUTTON_DPAD_UP: return "du"
			JOY_BUTTON_DPAD_DOWN: return "dd"
			JOY_BUTTON_START: return "start"
			JOY_BUTTON_BACK: return "select"
	elif e is InputEventJoypadMotion:
		match e.axis:
			JOY_AXIS_TRIGGER_LEFT: return "LT"
			JOY_AXIS_TRIGGER_RIGHT: return "RT"
			JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y: return "LS"
			JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y: return "RS"
	return "?"
static func width(action: String, h: float, pad := Settings.using_pad) -> float:
	if action == "move" or action == "look":
		if pad: return h
		return h * 1.0 * 3.12 if action == "move" else h * 0.72
	var e := event(action, pad)
	if e == null: return h
	if e is InputEventKey: var n := key_name(e); return h if n.length() < 2 else K.tw("gar", int(h * 0.58), n) + h * 0.62
	if e is InputEventMouseButton: return h * 0.72
	var p := pad_name(e); return h * 1.42 if p in ["LB", "RB", "start", "select"] else (h * 1.12 if p in ["LT", "RT"] else h)
## Draws the glyph with its left edge at p.x, centred on p.y. Returns the width.
static func draw(ci: CanvasItem, action: String, p: Vector2, h: float, al := 1.0, pad := Settings.using_pad) -> float:
	var w := width(action, h, pad)
	if action == "move" and not pad:
		var x := p.x
		for n: String in ["move_f", "move_l", "move_b", "move_r"]: _cap(ci, Rect2(x, p.y - h * 0.36, h * 0.72, h * 0.72), key_name(event(n, false)), al); x += h * 0.8
		return w
	if action == "look" and not pad: _mouse(ci, p + Vector2(w * 0.5, 0), h, 0, al); return w
	if action in ["move", "look"]: _stick(ci, p + Vector2(w * 0.5, 0), h, "L" if action == "move" else "R", false, al); return w
	var e := event(action, pad)
	if e is InputEventKey: _cap(ci, Rect2(p.x, p.y - h * 0.5, w, h), key_name(e), al)
	elif e is InputEventMouseButton: _mouse(ci, p + Vector2(w * 0.5, 0), h, e.button_index, al)
	elif e != null: _pad(ci, p + Vector2(w * 0.5, 0), h, w, pad_name(e), al)
	return w
static func _round(r: Rect2, c: float) -> PackedVector2Array:
	var o := PackedVector2Array(); o.append_array(K.arc(r.position + Vector2(c, c), c, PI, PI * 1.5, 6)); o.append_array(K.arc(Vector2(r.end.x - c, r.position.y + c), c, PI * 1.5, TAU, 6)); o.append_array(K.arc(r.end - Vector2(c, c), c, 0, PI * 0.5, 6)); o.append_array(K.arc(Vector2(r.position.x + c, r.end.y - c), c, PI * 0.5, PI, 6)); return o
static func _body(ci: CanvasItem, p: PackedVector2Array, al: float, col := K.GILT, bg := Color(0.05, 0.043, 0.038, 0.9)) -> void:
	K.shape(ci, p, K.a(bg, al)); var q := p.duplicate(); q.append(p[0]); K.ribbon(ci, q, 1.5, 1.5, 1.5, K.a(col, al))
static func _mid(ci: CanvasItem, s: String, c: Vector2, size: int, col: Color, k := "gar") -> void: var f := K.font(k); K.txt(ci, k, size, s, Vector2(c.x, c.y + (f.get_ascent(size) * 0.64) * 0.5), col, 0.5)
static func _cap(ci: CanvasItem, r: Rect2, n: String, al: float) -> void:
	_body(ci, _round(r, r.size.y * 0.2), al); K.rule(ci, Vector2(r.position.x + r.size.y * 0.2, r.end.y - r.size.y * 0.11), Vector2(r.end.x - r.size.y * 0.2, r.end.y - r.size.y * 0.11), 1.0, K.a(K.GILT, al * 0.45), 0.1, 0.1)
	var c := r.get_center() + Vector2(0, -r.size.y * 0.035); var s := r.size.y * 0.17; var g := K.a(K.BONE, al)
	match n:
		"<": K.shape(ci, PackedVector2Array([c + Vector2(-s, 0), c + Vector2(s * 0.7, -s), c + Vector2(s * 0.7, s)]), g)
		">": K.shape(ci, PackedVector2Array([c + Vector2(s, 0), c + Vector2(-s * 0.7, s), c + Vector2(-s * 0.7, -s)]), g)
		"^": K.shape(ci, PackedVector2Array([c + Vector2(0, -s), c + Vector2(s, s * 0.7), c + Vector2(-s, s * 0.7)]), g)
		"v": K.shape(ci, PackedVector2Array([c + Vector2(0, s), c + Vector2(-s, -s * 0.7), c + Vector2(s, -s * 0.7)]), g)
		_: _mid(ci, n, c, int(r.size.y * (0.66 if n.length() < 2 else 0.58)), g)
static func _mouse(ci: CanvasItem, c: Vector2, h: float, b: int, al: float) -> void:
	var w := h * 0.62; var r := Rect2(c - Vector2(w, h) * 0.5, Vector2(w, h)); var o := _round(r, w * 0.48); _body(ci, o, al); var my := r.position.y + h * 0.42; var hot := K.a(K.EMBER.lerp(K.HOT, 0.35), al)
	if b == MOUSE_BUTTON_LEFT or b == MOUSE_BUTTON_RIGHT:
		var s := -1.0 if b == MOUSE_BUTTON_LEFT else 1.0; var p := PackedVector2Array([Vector2(c.x + s * 1.6, my - 1.0), Vector2(c.x + s * 1.6, r.position.y + 2.4)])
		for i in 9: var an := lerpf(PI * 1.5, PI * 1.5 + s * PI * 0.5, i / 8.0); p.append(Vector2(c.x, r.position.y + w * 0.48) + Vector2(cos(an) * (w * 0.5 - 2.4), sin(an) * (w * 0.48 - 2.4)) + Vector2(s * 0.6 if i == 0 else 0.0, 0))
		p.append(Vector2(c.x + s * (w * 0.5 - 2.4), my - 1.0)); K.shape(ci, p, hot)
	K.rule(ci, Vector2(r.position.x + 1, my), Vector2(r.end.x - 1, my), 1.2, K.a(K.GILT, al * 0.8), 0.0, 0.0); K.rule(ci, Vector2(c.x, r.position.y + 1), Vector2(c.x, my), 1.2, K.a(K.GILT, al * 0.8), 0.0, 0.0)
	var wheel := b in [MOUSE_BUTTON_MIDDLE, MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]; K.shape(ci, _round(Rect2(c.x - h * 0.055, r.position.y + h * 0.14, h * 0.11, h * 0.22), h * 0.05), hot if wheel else K.a(K.GILT_LO, al))
	if b == 0: for s: float in [-1.0, 1.0]: K.shape(ci, PackedVector2Array([c + Vector2(s * w * 0.92, h * 0.1), c + Vector2(s * w * 0.68, h * 0.1 - 4), c + Vector2(s * w * 0.68, h * 0.1 + 4)]), K.a(K.BONE, al))
static func _stick(ci: CanvasItem, c: Vector2, h: float, s: String, press: bool, al: float) -> void:
	K.disc(ci, c, h * 0.48, K.a(Color(0.05, 0.043, 0.038, 0.9), al)); K.ring(ci, c, h * 0.48, 1.5, K.a(K.GILT, al)); K.ring(ci, c, h * 0.33, 1.2, K.a(K.GILT, al * 0.6)); _mid(ci, s, c, int(h * 0.44), K.a(K.BONE, al), "cz")
	if press: K.shape(ci, PackedVector2Array([c + Vector2(0, h * 0.56), c + Vector2(-h * 0.13, h * 0.40), c + Vector2(h * 0.13, h * 0.40)]), K.a(K.EMBER.lerp(K.HOT, 0.35), al))
	else: for i in 4: var d := Vector2.from_angle(i * PI * 0.5); K.shape(ci, PackedVector2Array([c + d * h * 0.47, c + d * h * 0.38 + d.orthogonal() * h * 0.06, c + d * h * 0.38 - d.orthogonal() * h * 0.06]), K.a(K.BONE, al * 0.8))
static func _pad(ci: CanvasItem, c: Vector2, h: float, w: float, n: String, al: float) -> void:
	var tint: Dictionary = {"A": Color(0.52, 0.68, 0.36), "B": Color(0.80, 0.33, 0.24), "X": Color(0.40, 0.58, 0.80), "Y": Color(0.88, 0.70, 0.30)}
	if tint.has(n): K.disc(ci, c, h * 0.48, K.a(Color(0.05, 0.043, 0.038, 0.92), al)); K.ring(ci, c, h * 0.48, 1.8, K.a(tint[n].lerp(K.GILT, 0.25), al)); _mid(ci, n, c, int(h * 0.60), K.a(tint[n].lightened(0.35), al), "czb"); return
	match n:
		"L3", "R3": _stick(ci, c, h, n[0], true, al)
		"LS", "RS": _stick(ci, c, h, n[0], false, al)
		"LB", "RB":
			var s := -1.0 if n == "LB" else 1.0; var p := PackedVector2Array(); var x := w * 0.5 - 1.0; var y := h * 0.32
			p.append_array([c + Vector2(-s * x, -y), c + Vector2(s * x * 0.45, -y)]); p.append_array(K.bez(c + Vector2(s * x * 0.45, -y), c + Vector2(s * x * 0.85, -y), c + Vector2(s * x, -y * 0.3), c + Vector2(s * x, y), 8).slice(1)); p.append(c + Vector2(-s * x, y)); _body(ci, p, al); _mid(ci, n, c, int(h * 0.46), K.a(K.BONE, al), "cz")
		"LT", "RT":
			var s := -1.0 if n == "LT" else 1.0; var x := w * 0.5 - 1.0; var y := h * 0.48; var p := PackedVector2Array([c + Vector2(-s * x, y), c + Vector2(-s * x, -y * 0.55)]); p.append_array(K.bez(c + Vector2(-s * x, -y * 0.55), c + Vector2(-s * x * 0.8, -y), c + Vector2(s * x * 0.5, -y), c + Vector2(s * x, y * 0.5), 10).slice(1)); p.append(c + Vector2(s * x * 0.95, y)); _body(ci, p, al); _mid(ci, n, c + Vector2(-s * w * 0.04, h * 0.06), int(h * 0.42), K.a(K.BONE, al), "cz")
		"dl", "dr", "du", "dd":
			var t := h * 0.155; var L := h * 0.46; var p := PackedVector2Array(); var hot := {"dr": 0, "dd": 1, "dl": 2, "du": 3}[n] as int
			for i in 4: var d := Vector2.from_angle(i * PI * 0.5); var o := d.orthogonal(); p.append_array([c + d * L + o * t, c + d * L - o * t, c + d * t - o * t])
			ci.draw_colored_polygon(p, K.a(Color(0.05, 0.043, 0.038, 0.92), al)); var q := p.duplicate(); q.append(p[0]); K.ribbon(ci, q, 1.4, 1.4, 1.4, K.a(K.GILT, al)); var d := Vector2.from_angle(hot * PI * 0.5); var o := d.orthogonal(); K.shape(ci, PackedVector2Array([c + d * (L - 2.5), c + d * L * 0.42 + o * (t - 0.6), c + d * L * 0.42 - o * (t - 0.6)]), K.a(K.EMBER.lerp(K.HOT, 0.35), al))
		_:
			_body(ci, _round(Rect2(c - Vector2(w * 0.42, h * 0.3), Vector2(w * 0.84, h * 0.6)), h * 0.29), al)
			for i in 3: K.rule(ci, c + Vector2(-h * 0.19, (i - 1) * h * 0.14), c + Vector2(h * 0.19, (i - 1) * h * 0.14), 1.7, K.a(K.BONE, al), 0.0, 0.0)

# ---------- text with glyphs ----------
## Lays out `text` (with {action} tokens) into balanced centred lines. Re-do it when the device changes.
static func layout(text: String, k: String, size: int, max_w: float) -> Dictionary:
	var gh := size * 1.28; var sp := K.tw(k, size, "n n") - K.tw(k, size, "nn"); var toks: Array = []
	for para in text.split("\n"):
		for w in para.split(" ", false):
			var parts: Array = []; var i := 0
			while i < w.length():
				var o := w.find("{", i); var c := w.find("}", o) if o >= 0 else -1
				if o < 0 or c < 0: parts.append(["t", w.substr(i), K.tw(k, size, w.substr(i))]); break
				if o > i: parts.append(["t", w.substr(i, o - i), K.tw(k, size, w.substr(i, o - i))])
				var ac := w.substr(o + 1, c - o - 1); parts.append(["g", ac, width(ac, gh)]); i = c + 1; if i >= w.length(): parts.append(["t", "", size * 0.10])
			var ww := 0.0
			for p: Array in parts: ww += p[2]
			toks.append({"p": parts, "w": ww})
		toks.append({"br": true})
	var pack := func(mx: float) -> Array:
		var ls: Array = []; var cur := {"w": 0.0, "t": []}
		for t: Dictionary in toks:
			if t.has("br"): ls.append(cur); cur = {"w": 0.0, "t": []}; continue
			var nw: float = cur.w + (sp if cur.t else 0.0) + t.w
			if cur.t and nw > mx: ls.append(cur); cur = {"w": 0.0, "t": []}; nw = t.w
			cur.t.append(t); cur.w = nw
		return ls
	var L: Array = pack.call(max_w); var lo := max_w * 0.4; var hi := max_w
	if L.size() > 1:
		for i in 7:
			var m := (lo + hi) * 0.5
			if pack.call(m).size() <= L.size(): hi = m
			else: lo = m
		L = pack.call(hi)
	var wide := 0.0
	for l: Dictionary in L: wide = maxf(wide, l.w)
	return {"lines": L, "w": wide, "lh": size * 1.42, "h": size * 1.42 * L.size(), "k": k, "size": size, "gh": gh, "sp": sp}
static func draw_layout(ci: CanvasItem, l: Dictionary, top: Vector2, col: Color, halo := 0.0, align := 0.5) -> void:
	var y: float = top.y + l.size * 1.02
	for ln: Dictionary in l.lines:
		var x: float = top.x - ln.w * align
		for t: Dictionary in ln.t:
			for p: Array in t.p:
				if p[0] == "t": K.txt(ci, l.k, l.size, p[1], Vector2(x, y), col, 0.0, 0, halo)
				else: draw(ci, p[1], Vector2(x, y - l.size * 0.31), l.gh, col.a)
				x += p[2]
			x += l.sp
		y += l.lh
