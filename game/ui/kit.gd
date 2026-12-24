class_name UiKit extends RefCounted
## Drawing library shared by every screen: palette, fonts, engraved vector ornaments (anti-aliased, crisp at any resolution), layout helpers.
const GILT := Color(0.79, 0.665, 0.425); const GILT_HI := Color(0.98, 0.90, 0.71); const GILT_LO := Color(0.43, 0.35, 0.215)
const BONE := Color(0.885, 0.855, 0.785); const DIM := Color(0.615, 0.585, 0.52); const FAINT := Color(0.40, 0.375, 0.335)
const BLOOD := Color(0.60, 0.055, 0.045); const EMBER := Color(1.0, 0.47, 0.14); const HOT := Color(1.0, 0.80, 0.45); const INK := Color(0.018, 0.015, 0.013)
static var _f := {}; static var _v := {}; static var _adv := {}; static var _t := {}

# ---------- resources ----------
## cz / czb Cinzel, gar / gari EB Garamond, jp / jpb Shippori Mincho. A trailing "M" = distance-field version for text that moves or scales.
static func font(k: String, track := 0) -> Font:
	if _f.is_empty(): _load_fonts()
	if track == 0: return _f[k]
	var id := "%s|%d" % [k, track]
	if not _v.has(id): var fv := FontVariation.new(); fv.base_font = _f[k]; fv.set_spacing(TextServer.SPACING_GLYPH, track); _v[id] = fv
	return _v[id]
static func _load_fonts() -> void:
	for e: Array in [["jp", "jp"], ["jpb", "jp_b"], ["cz", "cz"], ["czb", "cz_b"], ["gar", "gar"], ["gari", "gar_i"]]:
		var f: FontFile = load("res://ui/fonts/%s.ttf" % e[1])
		f.hinting = TextServer.HINTING_NONE; f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_ONE_QUARTER; f.allow_system_fallback = false; f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
		if e[0] != "jp": f.fallbacks = [_f["jp"]] as Array[Font]
		_f[e[0]] = f
		if e[0] in ["cz", "czb", "jpb", "gar"]:
			var m := FontFile.new(); m.data = f.data; m.hinting = TextServer.HINTING_NONE; m.allow_system_fallback = false; m.multichannel_signed_distance_field = true; m.msdf_pixel_range = 10; m.msdf_size = 72
			m.fallbacks = [_f["jpbM"] if e[0] != "jpb" else _f["jp"]] as Array[Font] # the bold set is small: anything new falls back to the full one
			_f[e[0] + "M"] = m
static func tex(n: String) -> Texture2D:
	if not _t.has(n): var p := "res://ui/tex/%s.png" % n; _t[n] = load(p) if ResourceLoader.exists(p) else null
	return _t[n]
static func icon(n: String) -> Texture2D:
	var k := "i:" + n
	if not _t.has(k): var p := "res://ui/icons/%s.png" % n; _t[k] = load(p) if ResourceLoader.exists(p) else null
	return _t[k]
static func rd(d: float) -> float: return minf(d / maxf(Engine.time_scale, 0.01), 0.1)
static func to(v: float, target: float, rate: float, d: float) -> float: return lerpf(v, target, 1.0 - exp(-rate * d))
static func ss(a: float, b: float, x: float) -> float: return smoothstep(a, b, x)
static func out3(x: float) -> float: x = clampf(x, 0.0, 1.0); return 1.0 - pow(1.0 - x, 3.0)
static func a(c: Color, al: float) -> Color: return Color(c.r, c.g, c.b, c.a * al)
static func snd(k: String, db := 0.0, pitch := 1.0) -> void:
	if Sfx.has(k): Sfx.play(k, db, pitch)
## Central area that HUD and panels stay inside on very wide screens.
static func safe(vp: Vector2) -> Rect2: var w := minf(vp.x, vp.y * 2.08); return Rect2((vp.x - w) * 0.5, 0, w, vp.y)

# ---------- text ----------
static var _wid := {}
static func tw(k: String, size: int, s: String, track := 0) -> float:
	var key := hash([k, size, track, s]); var w: Variant = _wid.get(key)
	if w == null:
		if _wid.size() > 1500: _wid.clear()
		w = font(k, track).get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x; _wid[key] = w # Godot adds no spacing after the last glyph, so there is nothing to take off
	return w
## One line on a baseline. align 0 left, 0.5 centre, 1 right. halo = soft dark glow that keeps it readable over anything.
static func txt(ci: CanvasItem, k: String, size: int, s: String, pos: Vector2, col: Color, align := 0.0, track := 0, halo := 0.0) -> float:
	if s == "" or col.a <= 0.003: return 0.0
	var f := font(k, track); var w := tw(k, size, s, track); var p := (pos - Vector2(w * align, 0)).round()
	if halo > 0.0:
		for h: Array in [[size / 3 + 4, 0.10], [size / 5 + 3, 0.18], [size / 9 + 2, 0.34]]: ci.draw_string_outline(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, h[0], Color(0, 0, 0, col.a * halo * h[1]))
	ci.draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, size, col); return w
static func _advs(k: String, s: String) -> PackedFloat32Array:
	var id := k + "|" + s
	if not _adv.has(id):
		var f := font(k); var o := PackedFloat32Array()
		for i in s.length():
			var nx := s.substr(i + 1, 1); o.append((f.get_string_size(s.substr(i, 2), HORIZONTAL_ALIGNMENT_LEFT, -1, 200).x - (f.get_string_size(nx, HORIZONTAL_ALIGNMENT_LEFT, -1, 200).x if nx else 0.0)) / 200.0)
		if _adv.size() > 200: _adv.clear()
		_adv[id] = o
	return _adv[id]
static func mw(k: String, size: float, s: String, track := 0.0) -> float:
	var w := 0.0
	for x in _advs(k, s): w += x * size + track
	return w - track
## Distance-field text placed glyph by glyph: fractional tracking and scale without jitter. on = 0..1 letter-by-letter reveal.
static func mtxt(ci: CanvasItem, k: String, size: float, s: String, pos: Vector2, col: Color, align := 0.0, track := 0.0, on := 1.0, outline := 0) -> void:
	var f := font(k); var ad := _advs(k, s); var n := s.length(); var x := pos.x - mw(k, size, s, track) * align; var rid := ci.get_canvas_item(); var isz := maxi(1, roundi(size)); var sc := size / isz
	if absf(sc - 1.0) > 0.001: ci.draw_set_transform(Vector2(x, pos.y), 0.0, Vector2.ONE * sc)
	for i in n:
		var al := 1.0 if on >= 1.0 else smoothstep(0.0, 1.0, clampf(on * (n + 3.0) - i, 0.0, 3.0) / 3.0)
		var p := Vector2(x, pos.y) if absf(sc - 1.0) <= 0.001 else Vector2((x - (pos.x - mw(k, size, s, track) * align)) / sc, 0)
		if al > 0.0:
			if outline > 0: f.draw_char_outline(rid, p, s.unicode_at(i), isz, outline, a(col, al))
			else: f.draw_char(rid, p, s.unicode_at(i), isz, a(col, al))
		x += ad[i] * size + track
	if absf(sc - 1.0) > 0.001: ci.draw_set_transform(Vector2.ZERO)
static func wrp(k: String, size: int, s: String, w: float) -> PackedStringArray:
	var o := PackedStringArray(); var cjk := false
	for i in s.length():
		if s.unicode_at(i) > 0x2e80: cjk = true; break
	var line := ""
	if cjk: # break anywhere except before closing punctuation
		for i in s.length():
			var ch := s[i]
			if line != "" and tw(k, size, line + ch) > w and not ch in "。、」』）！？ー…・": o.append(line); line = ""
			line += ch
	else:
		for word in s.split(" ", false):
			var t := word if line == "" else line + " " + word
			if line != "" and tw(k, size, t) > w: o.append(line); line = word
			else: line = t
	if line != "": o.append(line)
	return o
## Wrap into the fewest lines, then balance them (no orphan words).
static func wrap_bal(k: String, size: int, s: String, w: float) -> PackedStringArray:
	var o := wrp(k, size, s, w)
	if o.size() < 2: return o
	var lo := w * 0.4; var hi := w
	for i in 7:
		var m := (lo + hi) * 0.5
		if wrp(k, size, s, m).size() <= o.size(): hi = m
		else: lo = m
	return wrp(k, size, s, hi)

# ---------- geometry cache ----------
# Anti-aliased strokes are built point by point in script, so finished shapes are kept: memo() bakes a whole ornament into one mesh that is
# drawn with a transform and a tint; single ribbons and shapes that repeat unchanged come from _geo.
static var _rec: Array = []; static var _mesh := {}; static var _geo := {}
static func _emit(ci: CanvasItem, ix: PackedInt32Array, v: PackedVector2Array, c: PackedColorArray) -> void:
	if _rec.is_empty(): RenderingServer.canvas_item_add_triangle_array(ci.get_canvas_item(), ix, v, c); return
	var b: int = _rec[1].size(); _rec[1].append_array(v); _rec[2].append_array(c)
	for i in ix: _rec[0].append(i + b)
static func _keep(k: int, ix: PackedInt32Array, v: PackedVector2Array, c: PackedColorArray) -> void:
	if _rec.is_empty():
		if _geo.size() > 1200: _geo.clear()
		_geo[k] = [ix, v, c]
## Draws the mesh stored under key; build(null as canvas item) is called once and must place its shapes around the origin.
static func memo(ci: CanvasItem, key: String, xf: Transform2D, tint: Color, build: Callable) -> void:
	if tint.a <= 0.002: return
	if not _rec.is_empty(): # nested in another recording: bake straight into it
		var outer := _rec; _rec = [PackedInt32Array(), PackedVector2Array(), PackedColorArray()]; build.call(null); var got := _rec; _rec = outer; var v: PackedVector2Array = xf * (got[1] as PackedVector2Array); var c: PackedColorArray = got[2]
		for i in c.size(): c[i] = c[i] * tint
		_emit(ci, got[0], v, c); return
	var m := bake(key, build)
	if m.get_surface_count() > 0: RenderingServer.canvas_item_add_mesh(ci.get_canvas_item(), m.get_rid(), xf, tint)
## The mesh behind memo(). Call it ahead of time for costly shapes, so that the first frame that shows them is not the one that pays.
static func bake(key: String, build: Callable) -> ArrayMesh:
	var m: ArrayMesh = _mesh.get(key)
	if m == null:
		_rec = [PackedInt32Array(), PackedVector2Array(), PackedColorArray()]; build.call(null); var got := _rec; _rec = []; m = ArrayMesh.new()
		if got[0].size() > 0: var A := []; A.resize(Mesh.ARRAY_MAX); A[Mesh.ARRAY_VERTEX] = got[1]; A[Mesh.ARRAY_COLOR] = got[2]; A[Mesh.ARRAY_INDEX] = got[0]; m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, A)
		if _mesh.size() > 700: _mesh.clear()
		_mesh[key] = m
	return m
## Distance-field letters are generated on first use, about 2 ms each: ask for them before the moment that shows them.
static func letters(k: String, s: String) -> void:
	var f := font(k) as FontFile
	if f == null or not f.multichannel_signed_distance_field: return
	for i in s.length():
		var id := "%s|%d" % [k, s.unicode_at(i)]
		if not _made.has(id): _made[id] = true; f.render_glyph(0, Vector2i(f.msdf_size, 0), f.get_glyph_index(f.msdf_size, s.unicode_at(i), 0))
static var _made := {}
static func baked(key: String) -> bool: return _mesh.has(key)
static func _at(p: Vector2) -> Transform2D: return Transform2D(0.0, p)
static func _solid(c: Color) -> Color: return Color(c.r, c.g, c.b, 1.0)

# ---------- strokes ----------
## Anti-aliased stroke with width w0 -> w1 (middle) -> w2. fade = share of the length that fades out at the start / end.
static func ribbon(ci: CanvasItem, p: PackedVector2Array, w0: float, w1: float, w2: float, col: Color, f0 := 0.0, f1 := 0.0) -> void:
	var n := p.size()
	if n < 2 or col.a <= 0.002: return
	var key := hash([p, w0, w1, w2, col, f0, f1]); var hit: Variant = _geo.get(key)
	if hit != null: _emit(ci, hit[0], hit[1], hit[2]); return
	var L := PackedFloat32Array([0.0]); L.resize(n)
	for i in range(1, n): L[i] = L[i - 1] + p[i].distance_to(p[i - 1])
	var tot := maxf(L[n - 1], 0.001); var v := PackedVector2Array(); var c := PackedColorArray(); var ix := PackedInt32Array(); var fe := 0.75
	for i in n:
		var tg := (p[mini(i + 1, n - 1)] - p[maxi(i - 1, 0)]).normalized(); var nm := Vector2(-tg.y, tg.x); var t := L[i] / tot
		var w := lerpf(w0, w1, t * 2.0) if t < 0.5 else lerpf(w1, w2, t * 2.0 - 1.0); var al := col.a * clampf(w, 0.0, 1.0); var hw := maxf(w * 0.5 - fe * 0.5, 0.08)
		if f0 > 0.0: al *= smoothstep(0.0, f0, t)
		if f1 > 0.0: al *= smoothstep(0.0, f1, 1.0 - t)
		var c1 := Color(col.r, col.g, col.b, al); var c0 := Color(col.r, col.g, col.b, 0.0)
		v.append_array([p[i] - nm * (hw + fe), p[i] - nm * hw, p[i] + nm * hw, p[i] + nm * (hw + fe)]); c.append_array([c0, c1, c1, c0])
		if i > 0:
			var b := i * 4
			for q in 3: ix.append_array([b - 4 + q, b - 3 + q, b + q, b - 3 + q, b + 1 + q, b + q])
	_keep(key, ix, v, c); _emit(ci, ix, v, c)
static func rule(ci: CanvasItem, p0: Vector2, p1: Vector2, w: float, col: Color, f0 := 0.35, f1 := 0.35) -> void:
	var d := p1 - p0; var l := d.length()
	if l < 0.7: return
	var n := d / l; memo(ci, "r%.2f_%.2f_%.2f" % [w, f0, f1], Transform2D(d, Vector2(-n.y, n.x), p0), col, func(_c: CanvasItem) -> void: # one unit long, stretched to length
		var p := PackedVector2Array()
		for i in 13: p.append(Vector2(i / 12.0, 0))
		ribbon(null, p, w * (0.45 if f0 > 0.0 else 1.0), w, w * (0.45 if f1 > 0.0 else 1.0), Color.WHITE, f0, f1))
static func arc(c: Vector2, r: float, a0: float, a1: float, n := 32) -> PackedVector2Array:
	var o := PackedVector2Array()
	for i in n + 1: o.append(c + Vector2.from_angle(lerpf(a0, a1, float(i) / n)) * r)
	return o
static func bez(a0: Vector2, b: Vector2, c: Vector2, d: Vector2, n := 20) -> PackedVector2Array:
	var o := PackedVector2Array()
	for i in n + 1: o.append(a0.bezier_interpolate(b, c, d, float(i) / n))
	return o
static func ring(ci: CanvasItem, c: Vector2, r: float, w: float, col: Color) -> void: memo(ci, "o%.1f_%.1f" % [r, w], _at(c), col, func(_c: CanvasItem) -> void: ribbon(null, arc(Vector2.ZERO, snappedf(r, 0.1), 0.0, TAU + 0.02, 72), w, w, w, Color.WHITE))
## Filled convex shape with a feathered edge.
static func shape(ci: CanvasItem, p: PackedVector2Array, col: Color, fe := 0.8) -> void:
	var key := hash([p, col, fe]); var hit: Variant = _geo.get(key)
	if hit != null: _emit(ci, hit[0], hit[1], hit[2]); return
	var n := p.size(); var c := Vector2.ZERO
	for q in p: c += q
	c /= n; var v := PackedVector2Array([c]); var cs := PackedColorArray([col]); var ix := PackedInt32Array()
	for i in n:
		var dr := (p[i] - c).normalized(); v.append(p[i] - dr * fe * 0.5); cs.append(col); v.append(p[i] + dr * fe * 0.5); cs.append(Color(col.r, col.g, col.b, 0.0))
	for i in n:
		var i0 := 1 + i * 2; var i1 := 1 + ((i + 1) % n) * 2; ix.append_array([0, i0, i1, i0, i0 + 1, i1, i1, i0 + 1, i1 + 1])
	_keep(key, ix, v, cs); _emit(ci, ix, v, cs)
static func disc(ci: CanvasItem, c: Vector2, r: float, col: Color, fe := 1.0) -> void: memo(ci, "d%.1f_%.1f" % [r, fe], _at(c), col, func(_c: CanvasItem) -> void: shape(null, arc(Vector2.ZERO, snappedf(r, 0.1), 0.0, TAU * 47.0 / 48.0, 47), Color.WHITE, fe))
static func diamond(ci: CanvasItem, c: Vector2, r: float, col: Color, k := 1.0) -> void:
	if r < 0.05: return
	memo(ci, "a%.1f_%.1f" % [r, k], _at(c), col, func(_c: CanvasItem) -> void: var q := maxf(0.1, snappedf(r, 0.1)); shape(null, PackedVector2Array([Vector2(0, -q), Vector2(q * k, 0), Vector2(0, q), Vector2(-q * k, 0)]), Color.WHITE))
static func glow(ci: CanvasItem, c: Vector2, r: float, col: Color, sy := 1.0) -> void: ci.draw_texture_rect(tex("glow"), Rect2(c - Vector2(r, r * sy), Vector2(r, r * sy) * 2.0), false, col)
static func band(ci: CanvasItem, r: Rect2, col: Color) -> void: ci.draw_texture_rect(tex("band"), r, false, col)

# ---------- engraved ornaments ----------
## Centre diamond, two tapering lines and small scrolls. k = 0..1 how far it is drawn.
static func divider(ci: CanvasItem, c: Vector2, half: float, col: Color, k := 1.0, scroll := true) -> void:
	k = out3(k); var h := half * k
	if h < 2.0: return
	if k >= 1.0 and c != Vector2.ZERO: memo(ci, "v%.0f_%s_%s" % [half, scroll, _solid(col).to_html()], _at(c), Color(1, 1, 1, col.a), func(_c: CanvasItem) -> void: divider(null, Vector2.ZERO, half, _solid(col), 1.0, scroll)); return
	for s: float in [-1.0, 1.0]:
		rule(ci, c + Vector2(s * 13, 0), c + Vector2(s * h, 0), 1.7, col, 0.0, 0.75)
		if scroll:
			var al := a(col, ss(0.3, 0.9, k))
			ribbon(ci, bez(c + Vector2(s * 13, 0), c + Vector2(s * 26, -8), c + Vector2(s * 40, -10), c + Vector2(s * 46, -4.5)), 0.8, 1.7, 0.7, al); ribbon(ci, bez(c + Vector2(s * 13, 0), c + Vector2(s * 26, 8), c + Vector2(s * 40, 10), c + Vector2(s * 46, 4.5)), 0.8, 1.7, 0.7, al)
	diamond(ci, c, 6.5 * k, col); diamond(ci, c, 2.8 * k, Color(INK.r, INK.g, INK.b, col.a))
static func corner(ci: CanvasItem, p: Vector2, sx: float, sy: float, s: float, col: Color) -> void:
	var m := func(q: PackedVector2Array) -> PackedVector2Array:
		var o := PackedVector2Array()
		for e in q: o.append(p + Vector2(e.x * sx, e.y * sy) * s)
		return o
	ribbon(ci, m.call(arc(Vector2.ZERO, 0.62, 0.0, PI * 0.5, 16)), 1.5, 1.8, 1.5, col); ribbon(ci, m.call(arc(Vector2.ZERO, 0.80, 0.16, PI * 0.5 - 0.16, 16)), 0.5, 1.1, 0.5, a(col, 0.75))
	for f: bool in [false, true]:
		var b := bez(Vector2(0.62, 0.0), Vector2(0.86, 0.16), Vector2(1.18, 0.26), Vector2(1.46, 0.10), 18); b.append_array(bez(Vector2(1.46, 0.10), Vector2(1.52, 0.03), Vector2(1.42, 0.0), Vector2(1.38, 0.07), 8).slice(1))
		if f: for i in b.size(): b[i] = Vector2(b[i].y, b[i].x)
		ribbon(ci, m.call(b), 1.4, 1.9, 0.6, col)
	diamond(ci, p + Vector2(sx, sy) * s * 0.27, s * 0.115, col)
## Outline with concave corners of radius c.
static func notched(r: Rect2, c: float) -> PackedVector2Array:
	var o := PackedVector2Array(); var e := r.end
	o.append_array(arc(r.position, c, PI * 0.5, 0.0, 8)); o.append_array(arc(Vector2(e.x, r.position.y), c, PI, PI * 0.5, 8)); o.append_array(arc(e, c, PI * 1.5, PI, 8)); o.append_array(arc(Vector2(r.position.x, e.y), c, TAU, PI * 1.5, 8)); return o
static func panel(ci: CanvasItem, r: Rect2, al := 1.0, col := Color(0.022, 0.018, 0.016, 0.86), c := 30.0) -> void:
	memo(ci, "p%s_%s_%.1f" % [r.size, col.to_html(), c], _at(r.position), Color(1, 1, 1, al), func(_c: CanvasItem) -> void:
		var p := notched(Rect2(Vector2.ZERO, r.size), c); var cs := PackedColorArray()
		for q in p: var t := q.y / r.size.y; cs.append(Color(col.r * (1.6 - t), col.g * (1.5 - t * 0.8), col.b * (1.4 - t * 0.7), col.a))
		_emit(null, Geometry2D.triangulate_polygon(p), p, cs))
static func frame(ci: CanvasItem, r: Rect2, al := 1.0, c := 30.0, col := GILT) -> void:
	memo(ci, "f%s_%.1f_%s" % [r.size, c, col.to_html()], _at(r.position), Color(1, 1, 1, al), func(_c: CanvasItem) -> void: _frame(null, Rect2(Vector2.ZERO, r.size), 1.0, c, col))
static func _frame(ci: CanvasItem, r: Rect2, al: float, c: float, col: Color) -> void:
	var g := a(col, al); var x0 := r.position.x; var y0 := r.position.y; var x1 := r.end.x; var y1 := r.end.y; var q := c * 0.62 + 0.0; var i := 7.0
	for y: float in [y0, y1]: rule(ci, Vector2(x0 + q, y), Vector2(x1 - q, y), 1.6, g, 0.0, 0.0)
	for x: float in [x0, x1]: rule(ci, Vector2(x, y0 + q), Vector2(x, y1 - q), 1.6, g, 0.0, 0.0)
	var g2 := a(col, al * 0.34); var q2 := c * 1.5
	rule(ci, Vector2(x0 + q2, y0 + i), Vector2(x1 - q2, y0 + i), 1.0, g2, 0.06, 0.06); rule(ci, Vector2(x0 + q2, y1 - i), Vector2(x1 - q2, y1 - i), 1.0, g2, 0.06, 0.06); rule(ci, Vector2(x0 + i, y0 + q2), Vector2(x0 + i, y1 - q2), 1.0, g2, 0.06, 0.06); rule(ci, Vector2(x1 - i, y0 + q2), Vector2(x1 - i, y1 - q2), 1.0, g2, 0.06, 0.06)
	corner(ci, Vector2(x0, y0), 1, 1, c, g); corner(ci, Vector2(x1, y0), -1, 1, c, g); corner(ci, Vector2(x0, y1), 1, -1, c, g); corner(ci, Vector2(x1, y1), -1, -1, c, g)
## Small equipment / item slot.
static func slot(ci: CanvasItem, r: Rect2, al := 1.0, lit := 0.0) -> void:
	var c := r.size.x * 0.10; lit = snappedf(lit, 0.0625); var z := Rect2(Vector2.ZERO, r.size)
	memo(ci, "s%s" % r.size, _at(r.position), Color(1, 1, 1, al), func(_c: CanvasItem) -> void:
		var p := notched(z, c); var cs := PackedColorArray()
		for q in p: var t := q.y / r.size.y; cs.append(Color(0.055 - t * 0.03, 0.047 - t * 0.027, 0.042 - t * 0.026, 0.74))
		_emit(null, Geometry2D.triangulate_polygon(p), p, cs))
	glow(ci, r.get_center() + Vector2(0, r.size.y * 0.06), r.size.x * 0.44, Color(0.62, 0.40, 0.22, (0.14 + 0.24 * lit) * al))
	memo(ci, "t%s_%.3f" % [r.size, lit], _at(r.position), Color(1, 1, 1, al), func(_c: CanvasItem) -> void:
		var p := notched(z, c); p.append(p[0]); ribbon(null, p, 1.5, 1.5, 1.5, a(GILT_LO.lerp(GILT, 0.55 + 0.45 * lit), 0.92)); var q2 := notched(z.grow(-r.size.x * 0.045), c * 0.9); q2.append(q2[0]); ribbon(null, q2, 0.8, 0.8, 0.8, a(GILT_LO, 0.55)))
## Horizontal gradient bar: transparent -> colour (at share m) -> transparent.
static func sheen(ci: CanvasItem, r: Rect2, col: Color, m := 0.5) -> void:
	var z := Color(col.r, col.g, col.b, 0.0); var h := Color(col.r, col.g, col.b, col.a * 0.55); var y0 := r.position.y; var y1 := r.end.y; var x := r.position.x; var w := r.size.x; var X := [x, x + w * m * 0.5, x + w * m, x + w * lerpf(m, 1.0, 0.45), x + w]; var C := [z, h, col, a(col, 0.42), z]
	for i in 4: ci.draw_polygon(PackedVector2Array([Vector2(X[i], y0), Vector2(X[i + 1], y0), Vector2(X[i + 1], y1), Vector2(X[i], y1)]), PackedColorArray([C[i], C[i + 1], C[i + 1], C[i]]))
## The oath sigil: a sword standing in a flame inside a broken ring (fallback icon, crest, save marker).
static func sigil(ci: CanvasItem, c: Vector2, r: float, col: Color, fire := EMBER, w := 1.0) -> void:
	if c != Vector2.ZERO and col.a > 0.002:
		var f2 := Color(fire.r, fire.g, fire.b, snappedf(fire.a / col.a, 0.05)); memo(ci, "g%.0f_%.1f_%s_%s" % [r, w, _solid(col).to_html(), f2.to_html()], _at(c), Color(1, 1, 1, col.a), func(_c: CanvasItem) -> void: sigil(null, Vector2.ZERO, r, _solid(col), f2, w)); return
	var P := func(q: Array) -> PackedVector2Array:
		var o := PackedVector2Array()
		for e: Vector2 in q: o.append(c + e * r)
		return o
	for s: float in [-1.0, 1.0]:
		var m := func(b: PackedVector2Array) -> PackedVector2Array:
			for i in b.size(): b[i] = c + Vector2(b[i].x * s, b[i].y) * r
			return b
		ribbon(ci, m.call(bez(Vector2(0.10, 0.62), Vector2(0.62, 0.42), Vector2(0.52, -0.02), Vector2(0.26, -0.52), 24)), 1.0 * w, 2.4 * w, 0.4 * w, fire); ribbon(ci, m.call(bez(Vector2(0.12, 0.50), Vector2(0.40, 0.30), Vector2(0.30, 0.05), Vector2(0.17, -0.16), 18)), 0.6 * w, 1.6 * w, 0.4 * w, a(fire, 0.8))
	shape(ci, P.call([Vector2(0.0, 0.72), Vector2(-0.055, 0.60), Vector2(-0.065, -0.38), Vector2(0.065, -0.38), Vector2(0.055, 0.60)]), col); shape(ci, P.call([Vector2(-0.27, -0.44), Vector2(-0.24, -0.36), Vector2(0.24, -0.36), Vector2(0.27, -0.44), Vector2(0.0, -0.40)]), col)
	shape(ci, P.call([Vector2(-0.032, -0.42), Vector2(0.032, -0.42), Vector2(0.032, -0.66), Vector2(-0.032, -0.66)]), col); diamond(ci, c + Vector2(0, -0.72) * r, 0.075 * r, col)
	for k in 4: ribbon(ci, arc(c, r * 0.94, PI * 0.5 * k + 0.13 - PI * 0.25 + PI * 0.25, PI * 0.5 * (k + 1) - 0.13, 24), 0.8 * w, 1.9 * w, 0.8 * w, col)
