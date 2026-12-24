class_name UiCredits extends Control
## Rolling credits over black (text: ui/credits.json) and the lone logotype card.
signal finished
const K := preload("res://ui/kit.gd")
class Card extends Control: ## logotype alone, over whatever is on screen
	var T := 5.0; var t := 0.0; var logo: ColorRect
	func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; logo = UiTitle.make_logo(); add_child(logo)
	func _process(dd: float) -> void:
		t += UiKit.rd(dd); var vp := get_viewport_rect().size; var w := 1500.0 * (1.0 + 0.012 * t); logo.size = Vector2(w, w * 0.25); logo.position = (vp - logo.size) * 0.5 + Vector2(0, -vp.y * 0.02); UiTitle.drive(logo.material, t * 1.35, 0.1); logo.material.set_shader_parameter("fade", 1.0 - UiKit.ss(T - 1.3, T, t)); queue_redraw()
		if t > T: queue_free()
	func _draw() -> void: var vp := get_viewport_rect().size; var al := UiKit.ss(1.5, 2.6, t) * (1.0 - UiKit.ss(T - 1.3, T, t)); UiKit.band(self, Rect2(vp.x * 0.5 - 1150, vp.y * 0.5 - 330, 2300, 660), Color(0, 0, 0, 0.5 * UiKit.ss(0.0, 1.0, t) * (1.0 - UiKit.ss(T - 1.3, T, t)))); UiKit.mtxt(self, "jpbM", 46.0, "灰の誓い", Vector2(vp.x * 0.5, vp.y * 0.5 + 200), UiKit.a(UiKit.BONE.lerp(UiKit.GILT, 0.45), al), 0.5, 22.0 + 2.0 * t)
var data: Array = []; var y := 0.0; var h := 0.0; var a := 0.0; var t := 0.0; var ending := false; var fast := false; var full := true
func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; var j: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://ui/credits.json")) if FileAccess.file_exists("res://ui/credits.json") else null; data = tidy(j if j is Array else [{"h": "Oath of Ash", "l": []}])
	for s: Dictionary in data: h += 150.0 + 44.0 * (s.get("l", []) as Array).size()
## credits.json is generated from the working notes in docs/. People read names, not file paths and links: file rows go, the archive links become one entry.
static func tidy(src: Array) -> Array:
	var out: Array = []
	for s: Dictionary in src:
		var l: Array = []; var tapes := false
		for x: Variant in s.get("l", []):
			var a := String(x[0]) if x is Array else String(x); var b := String(x[1]) if x is Array else ""
			if a.begins_with("https://archive.org/"): tapes = true; continue
			if b == "" and (a.contains("tex/") or a.contains("shaders/")): continue
			if a.length() > 70 and a.contains(":"): a = a.get_slice(":", 0)
			if a == "" and (l.is_empty() or l.back() is String and l.back() == ""): continue
			l.append([a, b] if b != "" else a)
		while not l.is_empty() and l.back() is String and l.back() == "": l.pop_back()
		if tapes: l += ["", "Sound effects: USC School of Cinematic Arts collections", "Sunset Editorial and Red libraries, Internet Archive  (CC0)"]
		if not l.is_empty(): out.append({"h": s.get("h", ""), "l": l})
	return out
func skip() -> void: ending = true
func _process(dd: float) -> void:
	var d := K.rd(dd); t += d; a = move_toward(a, 0.0 if ending else 1.0, d * 1.6); fast = Input.is_action_pressed("attack") or Input.is_key_pressed(KEY_SPACE) or Input.is_joy_button_pressed(0, JOY_BUTTON_A); var vp := get_viewport_rect().size
	if t > 0.8: y += d * (74.0 if not fast else 420.0)
	if y > h + vp.y * 1.02: ending = true
	queue_redraw()
	if ending and a <= 0.0: finished.emit(); queue_free()
func _draw() -> void:
	var vp := get_viewport_rect().size; var e := K.ss(0.0, 1.0, a); draw_rect(Rect2(Vector2.ZERO, vp + Vector2.ONE), Color(0, 0, 0, e if full else e * 0.93)); var cx := vp.x * 0.5; var yy := vp.y - y; K.glow(self, Vector2(cx, vp.y), vp.x * 0.5, Color(1.0, 0.35, 0.08, 0.10 * e), 0.35)
	for s: Dictionary in data:
		var L: Array = s.get("l", []); var bh := 150.0 + 44.0 * L.size()
		if yy + bh > -60.0 and yy < vp.y + 60.0:
			var f := func(q: float) -> float: return e * K.ss(-10.0, 170.0, q) * (1.0 - K.ss(vp.y - 170.0, vp.y + 10.0, q))
			K.txt(self, "cz", 34, s.h, Vector2(cx, yy + 50), K.a(K.GILT_HI.lerp(K.GILT, 0.4), f.call(yy + 50)), 0.5, 3); K.divider(self, Vector2(cx, yy + 74), 170, K.a(K.GILT, f.call(yy + 74)), 1.0, false)
			for i in L.size():
				var q := yy + 122.0 + i * 44.0; var al: float = f.call(q); var p: Array = L[i] if L[i] is Array else [L[i]]
				if al <= 0.0: continue
				if p.size() > 1: K.txt(self, "gar", 27, p[0], Vector2(cx - 22, q), K.a(K.DIM, al), 1.0); K.txt(self, "gar", 27, p[1], Vector2(cx + 22, q), K.a(K.BONE, al), 0.0)
				else: K.txt(self, "gar", 27, p[0], Vector2(cx, q), K.a(K.BONE, al), 0.5)
		yy += bh
	if t > 2.0: var s := "Skip"; var x := K.safe(vp).end.x - 70.0; var w := K.txt(self, "gar", 22, s, Vector2(x, vp.y - 40), K.a(K.FAINT, e * K.ss(2.0, 3.0, t)), 1.0); UiGlyph.draw(self, "ui:back", Vector2(x - w - 14 - UiGlyph.width("ui:back", 30), vp.y - 47), 30.0, 0.7 * e * K.ss(2.0, 3.0, t))
