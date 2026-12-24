class_name UiMenu extends Control
## Base of every menu: own selection model (so focus cannot get lost), eased highlight, shared widgets and footer. The router in ui.gd feeds nav / accept / back / mouse.
## items: {id, label, kind: "button"|"slider"|"option"|"toggle"|"gap", rect, on: Callable, get, set, min, max, step, opts, off: bool, hint}
const K := preload("res://ui/kit.gd")
const G := preload("res://ui/glyphs.gd")
var ui: Node; var items: Array[Dictionary] = []; var sel := 0; var a := 0.0; var t := 0.0; var closing := false; var opened := false; var hl := Rect2(); var hot := 0.0; var press := 0.0; var drag := -1; var footer: Array = [["ui:ok", "Select"], ["ui:back", "Back"]]; var after: Callable; var speed := 5.0; var modal := true
func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; build(); layout(); sel = _first(); _snap(); get_viewport().size_changed.connect(func() -> void: layout(); _snap()); opened = true
## Override: fill items.
func build() -> void: pass
## Override: give items their rects.
func layout() -> void: pass
func paint() -> void: pass
func on_back() -> void: close()
func tab(_d: int) -> void: pass
func extra(_a: String) -> bool: return false ## other actions, e.g. "reset"
func close(then := Callable()) -> void:
	if closing: return
	closing = true; after = then; drag = -1
func _first() -> int:
	for i in items.size(): if _can(i): return i
	return 0
func _can(i: int) -> bool: return i >= 0 and i < items.size() and items[i].get("kind", "button") != "gap" and not items[i].get("off", false)
func ensure() -> void:
	if not _can(sel): sel = _first()
func cur() -> Dictionary: return items[sel] if sel >= 0 and sel < items.size() else {}
func id_at(id: String) -> int:
	for i in items.size(): if items[i].get("id", "") == id: return i
	return -1
func select(i: int, quiet := false) -> void:
	if i == sel or not _can(i): return
	sel = i; hot = 0.0; if not quiet: K.snd("menu_move")
	on_select()
func on_select() -> void: pass
func nav(v: Vector2i) -> void:
	if closing or items.is_empty(): return
	if v.y != 0:
		var i := sel
		for n in items.size():
			i = posmod(i + v.y, items.size())
			if _can(i): break
		select(i)
	elif v.x != 0: adjust(v.x)
func adjust(s: int) -> void:
	var e := cur(); var k: String = e.get("kind", "button")
	if e.is_empty() or not _can(sel): return
	match k:
		"slider":
			var v: float = e.get.call(); var n := clampf(snappedf(v + s * float(e.step), float(e.step)), e.min, e.max)
			if not is_equal_approx(n, v): e.set.call(n); K.snd("menu_move", -3.0, 0.9 + 0.4 * (n - float(e.min)) / (float(e.max) - float(e.min)))
			press = 1.0
		"option": var o: Array = e.opts; var i := posmod(int(e.get.call()) + s, o.size()); e.set.call(i); K.snd("menu_move"); press = 1.0
		"toggle": e.set.call(not bool(e.get.call())); K.snd("menu_move"); press = 1.0
func accept() -> void:
	if closing or not _can(sel): return
	var e := cur(); press = 1.0
	match String(e.get("kind", "button")):
		"button": K.snd("menu_confirm"); if e.has("on"): e.on.call()
		"slider": pass
		_: adjust(1)
func back() -> void:
	if closing: return
	K.snd("menu_back"); on_back()
func at_mouse(p: Vector2) -> int:
	for i in items.size(): if _can(i) and items[i].has("rect") and (items[i].rect as Rect2).has_point(p): return i
	return -1
func hover(p: Vector2) -> void:
	if closing: return
	if drag >= 0: _drag_to(p); return
	var i := at_mouse(p)
	if i >= 0: select(i)
func click(p: Vector2) -> void:
	if closing: return
	var i := at_mouse(p)
	if i < 0: return
	select(i, true); var e := items[i]
	match String(e.get("kind", "button")):
		"slider": drag = i; _drag_to(p)
		"option": var tr: Rect2 = _track(e); adjust(-1 if p.x < tr.get_center().x and p.x > tr.position.x - 50 else 1)
		_: accept()
func release() -> void: drag = -1
func _drag_to(p: Vector2) -> void:
	var e := items[drag]; var tr := _track(e); var v := clampf(snappedf(lerpf(e.min, e.max, clampf((p.x - tr.position.x) / tr.size.x, 0.0, 1.0)), float(e.step)), e.min, e.max)
	if not is_equal_approx(v, float(e.get.call())): e.set.call(v); K.snd("menu_move", -8.0, 1.2)
## Control area of a setting row (right part).
func _track(e: Dictionary) -> Rect2: var r: Rect2 = e.rect; return Rect2(r.end.x - 300.0, r.position.y, 214.0, r.size.y)
func _snap() -> void: if cur().has("rect"): hl = cur().rect
func _process(dd: float) -> void:
	var d := K.rd(dd); t += d; a = move_toward(a, 0.0 if closing else 1.0, d * speed); hot = minf(1.0, hot + d * 5.0); press = maxf(0.0, press - d * 4.0); ensure()
	if cur().has("rect"): var r: Rect2 = cur().rect; var k := 1.0 - exp(-22.0 * d); hl = Rect2(hl.position.lerp(r.position, k), hl.size.lerp(r.size, k))
	tick(d); queue_redraw()
	if closing and a <= 0.0: set_process(false); ui.pop(self); if after.is_valid(): after.call()
func tick(_d: float) -> void: pass
func ea() -> float: return a * a * (3.0 - 2.0 * a)
func _draw() -> void: paint()

# ---------- shared widgets ----------
func highlight(al := 1.0, m := 0.16) -> void:
	if not _can(sel): return
	al *= ea(); K.sheen(self, hl, Color(0.72, 0.34, 0.12, (0.34 + 0.05 * sin(t * 2.4) + 0.25 * press) * al), m); K.glow(self, Vector2(hl.position.x + hl.size.x * m, hl.get_center().y), hl.size.x * 0.32, Color(1.0, 0.45, 0.14, (0.10 + 0.12 * press) * al), hl.size.y / hl.size.x * 1.5)
	for y: float in [hl.position.y, hl.end.y]: K.rule(self, Vector2(hl.position.x, y), Vector2(hl.end.x, y), 1.4, K.a(K.GILT, 0.72 * al), clampf(m * 1.6, 0.05, 0.5), 0.55)
## Centred button list
func draw_buttons(size_: int, al := 1.0, align := 0.5, font := "cz", track := 2) -> void:
	highlight(al, 0.5 if align == 0.5 else 0.16)
	for i in items.size():
		var e := items[i]
		if e.get("kind", "button") != "button" or not e.has("rect"): continue
		var r: Rect2 = e.rect; var on := i == sel; var col := K.FAINT if e.get("off", false) else (K.GILT_HI if on else K.BONE.darkened(0.22)); var f := K.font(font); var by := r.get_center().y + f.get_ascent(size_) * 0.36; var x := r.get_center().x if align == 0.5 else r.position.x + 28.0
		var w := K.txt(self, font, size_, e.label, Vector2(x, by), K.a(col, al * ea()), align, track, 0.55)
		if on:
			var h := K.out3(hot); var y := r.get_center().y
			if align == 0.5:
				for s: float in [-1.0, 1.0]: K.diamond(self, Vector2(x + s * (w * 0.5 + 16 + 10 * h), y), 4.6 * h, K.a(K.GILT_HI, al * ea())); K.rule(self, Vector2(x + s * (w * 0.5 + 24 + 10 * h), y), Vector2(x + s * (w * 0.5 + 24 + 44 * h), y), 1.4, K.a(K.GILT, al * ea()), 0.0, 0.8)
			else: K.diamond(self, Vector2(r.position.x + 11, y), 4.6 * h, K.a(K.GILT_HI, al * ea()))
func draw_footer(al := 1.0) -> void:
	var vp := get_viewport_rect().size; var x := K.safe(vp).end.x - 70.0; var y := vp.y - 46.0; var gh := 32.0; al *= ea()
	for i in range(footer.size() - 1, -1, -1):
		var e: Array = footer[i]; var w := K.tw("gar", 23, e[1]); x -= w; K.txt(self, "gar", 23, e[1], Vector2(x, y + 7), K.a(K.DIM, al), 0.0, 0, 0.7); x -= 10.0
		var gs := (e[0] as String).split(" "); gs.reverse()
		for g: String in gs: x -= G.width(g, gh); G.draw(self, g, Vector2(x, y), gh, al); x -= 6.0
		x -= 26.0
func header(title: String, jp: String, x: float, y: float, al := 1.0) -> void:
	al *= ea(); var k := K.out3(t / 0.7); K.txt(self, "jp", 21, jp, Vector2(x + 3, y - 46), K.a(K.GILT, al), 0.0, 8); K.txt(self, "cz", 50, title, Vector2(x, y), K.a(K.GILT_HI.lerp(K.BONE, 0.5), al), 0.0, 4); K.rule(self, Vector2(x, y + 18), Vector2(x + 620.0 * k, y + 18), 1.8, K.a(K.GILT, al), 0.0, 0.8); K.diamond(self, Vector2(x - 12, y + 18), 5.0, K.a(K.GILT, al))
## One settings-like row
func draw_row(e: Dictionary, on: bool, al: float) -> void:
	var r: Rect2 = e.rect; var y := r.get_center().y + 9.0; var col := K.GILT_HI if on else K.BONE.darkened(0.14); K.txt(self, "gar", 28, e.label, Vector2(r.position.x + 28, y), K.a(col, al)); if on: K.diamond(self, Vector2(r.position.x + 12, r.get_center().y), 4.4 * K.out3(hot), K.a(K.GILT_HI, al))
	var tr := _track(e); var cy := r.get_center().y
	match String(e.kind):
		"slider":
			var v: float = e.get.call(); var u := clampf((v - float(e.min)) / (float(e.max) - float(e.min)), 0.0, 1.0); var kx := tr.position.x + tr.size.x * u; K.rule(self, Vector2(tr.position.x, cy), Vector2(tr.end.x, cy), 2.0, K.a(K.GILT_LO, al * 0.9), 0.0, 0.0)
			if u > 0.0: K.rule(self, Vector2(tr.position.x, cy), Vector2(kx, cy), 3.4, K.a(K.GILT if not on else K.HOT, al), 0.0, 0.0)
			for q: float in [0.0, 1.0]: K.rule(self, Vector2(lerpf(tr.position.x, tr.end.x, q), cy - 5), Vector2(lerpf(tr.position.x, tr.end.x, q), cy + 5), 1.4, K.a(K.GILT_LO, al), 0.0, 0.0)
			if on: K.glow(self, Vector2(kx, cy), 26.0, K.a(K.EMBER, al * 0.5))
			K.diamond(self, Vector2(kx, cy), 8.5 if on else 7.0, K.a(K.GILT_HI, al)); K.txt(self, "gar", 25, String(e.fmt.call(v)) if e.has("fmt") else str(roundi(v * 100.0)) , Vector2(r.end.x - 24, y), K.a(col, al), 1.0)
		"option", "toggle":
			var s: String = (e.opts as Array)[int(e.get.call())] if e.kind == "option" else ("On" if e.get.call() else "Off"); var c := Vector2(tr.position.x + (r.end.x - 24 - tr.position.x) * 0.5, y); K.txt(self, "gar", 26, s, c, K.a(col if s != "Off" else (K.DIM if not on else col), al), 0.5)
			for q: float in [-1.0, 1.0]: var p := Vector2(c.x + q * ((r.end.x - 24 - tr.position.x) * 0.5 - 6.0), cy); K.shape(self, PackedVector2Array([p + Vector2(q * 6, 0), p + Vector2(-q * 4, -7), p + Vector2(-q * 4, 7)]), K.a(K.GILT_HI if on else K.GILT_LO, al * (0.9 if on else 0.55)))
			if e.kind == "option":
				var n: int = e.opts.size(); var w := 13.0
				for i in n: K.diamond(self, Vector2(c.x + (i - (n - 1) * 0.5) * w, cy + 23), 2.6 if i != int(e.get.call()) else 3.6, K.a(K.GILT_HI if i == int(e.get.call()) else K.GILT_LO, al * (0.9 if on else 0.6)))
		"button": pass
