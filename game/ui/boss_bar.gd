class_name UiBossBar extends Control
## Bottom-centre boss bar: engraved wings, fill-up on entry, delayed damage chunk + running number, phase 2 cracks and refill, shatters on defeat.
const K := preload("res://ui/kit.gd")
const H := 17.0
const JP := "灰翼の熾天使 ヴァルゼイン"
enum M { OFF, WAIT, ENTER, LIVE, BREAK }
var m := M.OFF; var en := ""; var jp := ""; var hp := 1.0; var mx := 1.0; var shown := 0.0; var chunk := 0.0; var hold := 0.0; var t := 0.0; var mt := 0.0; var W := 1000.0
var phase := 1; var pend := false; var ph_t := -1.0; var heat := 0.0; var front := 0.0; var from := 0.0; var dmg := 0.0; var dt := 99.0; var pop := 0.0; var shake := 0.0; var vis := 0.0
var under: Control; var bar: ColorRect; var mat: ShaderMaterial; var shards: Array = []; var sparks: CPUParticles2D
func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; under = Control.new(); under.show_behind_parent = true; under.mouse_filter = MOUSE_FILTER_IGNORE; add_child(under); under.draw.connect(func() -> void: var v := get_viewport_rect().size; var q := _org(v); K.band(under, Rect2(v.x * 0.5 - W * 0.74, q.y - 104, W * 1.48, 176), Color(0, 0, 0, 0.62 * (1.0 - (K.ss(0.9, 2.2, mt) if m == M.BREAK else 0.0)) * (K.out3(mt) if m == M.ENTER else 1.0)))); bar = ColorRect.new(); bar.mouse_filter = MOUSE_FILTER_IGNORE; mat = ShaderMaterial.new(); mat.shader = preload("res://ui/bar.gdshader"); bar.material = mat; bar.show_behind_parent = true; add_child(bar)
	for e: Array in [["noise", K.tex("noise")], ["lo", Color(0.20, 0.010, 0.010)], ["hi", Color(0.54, 0.042, 0.034)], ["tip_l", 0.8], ["tip_r", 0.8]]: mat.set_shader_parameter(e[0], e[1])
	sparks = CPUParticles2D.new(); sparks.emitting = false; sparks.amount = 70; sparks.lifetime = 1.7; sparks.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE; sparks.gravity = Vector2(12, -46); sparks.initial_velocity_min = 12; sparks.initial_velocity_max = 60; sparks.spread = 180; sparks.scale_amount_min = 0.03; sparks.scale_amount_max = 0.10; sparks.texture = K.tex("glow"); var g := Gradient.new(); g.set_color(0, Color(1.0, 0.75, 0.35, 1.0)); g.set_color(1, Color(0.9, 0.18, 0.03, 0.0)); sparks.color_ramp = g; var am := CanvasItemMaterial.new(); am.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD; sparks.material = am; add_child(sparks)
	Events.boss_started.connect(_start); Events.boss_hp_changed.connect(_hp); Events.boss_phase_changed.connect(func(p: int) -> void: if p >= 2 and m != M.OFF: pend = true; phase = p)
	Events.boss_defeated.connect(func(_b: Node3D) -> void: _shatter()); Events.world_reset.connect(func() -> void: if m != M.BREAK: m = M.OFF)
	Events.state_changed.connect(func(s: int) -> void: if s == Game.State.TITLE: m = M.OFF)
func _start(b: Node3D) -> void:
	en = "Valzein, the Ashen Seraph"; jp = JP; hp = 1.0; mx = 1.0
	if b is Combatant: hp = b.hp; mx = b.max_hp; if b.display_name != "": en = b.display_name
	if is_instance_valid(b): var j: Variant = b.get("display_name_jp") if b.get("display_name_jp") != null else b.get_meta("display_name_jp", JP); jp = str(j)
	m = M.WAIT; mt = 0.0; shown = 0.0; chunk = 0.0; phase = 1; pend = false; ph_t = -1.0; heat = 0.0; front = 0.0; dmg = 0.0; dt = 99.0; shards = []; sparks.emitting = false # a retry after dying in phase 2 starts cold again
func _hp(h: float, mh: float, damage: float) -> void:
	hp = h; mx = maxf(mh, 1.0)
	if damage > 0.0 and m != M.OFF:
		if dt > 1.8: dmg = 0.0
		dmg += damage; dt = 0.0; pop = 1.0; hold = 0.85; shake = clampf(shake + damage / mx * 10.0, 0.15, 1.0)
func _shatter() -> void:
	if m == M.OFF or m == M.BREAK: return
	m = M.BREAK; mt = 0.0; shards = []; var x := 0.0; var r := RandomNumberGenerator.new(); r.seed = 4; var j0 := H * r.randf_range(0.3, 0.7); var skew := r.randf_range(-9, 9)
	while x < W - 4.0:
		var x2 := minf(W, x + r.randf_range(14, 44)); var j1 := H * r.randf_range(0.25, 0.75); var sk2 := r.randf_range(-11, 11) if x2 < W else 0.0
		for q: Array in [[Vector2(x + skew, 0), Vector2(x2 + sk2, 0), Vector2(x2, j1), Vector2(x, j0)], [Vector2(x, j0), Vector2(x2, j1), Vector2(x2 - sk2, H), Vector2(x - skew, H)]]:
			var c: Vector2 = (q[0] + q[1] + q[2] + q[3]) / 4.0; var pts := PackedVector2Array()
			for e: Vector2 in q: pts.append(e - c)
			shards.append({"p": pts, "c": c, "v": Vector2((c.x - W * 0.5) * 0.10 + r.randf_range(-40, 40), r.randf_range(-120, 10)), "w": r.randf_range(-5, 5), "d": absf(c.x - W * 0.5) / W * 0.55 + r.randf() * 0.12, "h": r.randf()})
		x = x2; j0 = j1; skew = sk2
	sparks.position = Vector2.ZERO; sparks.amount = 130; sparks.one_shot = true; sparks.explosiveness = 0.75; sparks.restart(); sparks.emitting = true
func _process(dd: float) -> void:
	var d := K.rd(dd); t += d; var live := Game.state in [Game.State.PLAYING, Game.State.MENU]
	if m == M.OFF and Game.state != Game.State.PLAYING: W = _width(get_viewport_rect().size); _prebake() # at the title, behind the loading screen, in the menu where the size is set
	if m == M.OFF: vis = move_toward(vis, 0.0, d * 3.0); visible = vis > 0.0; modulate.a = vis; if visible: queue_redraw(); return
	visible = true; mt += d; dt += d; hold -= d; pop = maxf(0.0, pop - d * 4.0); shake = maxf(0.0, shake - d * 3.4)
	match m:
		M.WAIT: mt = 0.0; if live: m = M.ENTER; vis = 1.0
		M.ENTER: shown = hp / mx * K.ss(0.75, 2.35, mt); chunk = shown; if mt > 2.6: m = M.LIVE
		M.LIVE:
			if pend and live and vis > 0.9 and ph_t < 0.0: pend = false; ph_t = 0.0; from = shown; sparks.one_shot = false; sparks.explosiveness = 0.0; sparks.amount = 46; sparks.emitting = true
			if ph_t >= 0.0 and ph_t < 3.0:
				ph_t += d; heat = K.ss(0.0, 0.5, ph_t); front = K.ss(0.05, 1.15, ph_t); shown = lerpf(from, hp / mx, K.ss(1.05, 2.5, ph_t)); chunk = maxf(shown, from); shake = maxf(shake, 0.55 * (1.0 - K.ss(0.4, 1.4, ph_t)))
			else:
				if ph_t >= 0.0: heat = 1.0; front = 1.0
				var k := clampf(hp / mx, 0.0, 1.0); shown = K.to(shown, k, 34.0 if k < shown else 6.0, d); if hold <= 0.0: chunk = K.to(chunk, shown, 4.0, d) - 0.03 * d
				chunk = maxf(chunk, shown)
		M.BREAK: if mt > 3.2: m = M.OFF; vis = 0.0; sparks.emitting = false
	if m in [M.ENTER, M.LIVE, M.BREAK]: vis = move_toward(vis, 1.0 if live else 0.0, d * (2.6 if live else 8.0)) # gone before the bars of the film close over it
	modulate.a = K.ss(0.0, 1.0, vis) if m != M.WAIT else 0.0
	var vp := get_viewport_rect().size; W = _width(vp); var org := _org(vp)
	bar.visible = m != M.BREAK; var grow := K.out3(mt / 0.9) if m == M.ENTER else 1.0; bar.position = org + Vector2(W * 0.5 * (1.0 - grow), 0); bar.size = Vector2(maxf(W * grow, 2.0), H)
	for e: Array in [["px", bar.size], ["fill", shown], ["chunk", chunk], ["cool", clampf(0.85 - hold, 0.0, 1.0)], ["heat", heat], ["front", front], ["t", t], ["flash", maxf(0.0, 1.0 - absf(ph_t - 1.1) * 5.0) * 0.8 if ph_t >= 0.0 else 0.0]]: mat.set_shader_parameter(e[0], e[1])
	sparks.position = org + Vector2(W * 0.5 * (1.0 if m == M.BREAK or ph_t > 1.2 or ph_t < 0.0 else front * 2.0), H * 0.5); sparks.emission_rect_extents = Vector2(W * 0.5 if m == M.BREAK or ph_t > 1.2 or ph_t < 0.0 else 10.0, H * 0.5)
	queue_redraw(); under.queue_redraw()
func _width(vp: Vector2) -> float: return clampf(minf(K.safe(vp).size.x * 0.52, K.safe(vp).size.x - 2.0 * (58.0 + 265.0 * clampf(float(Settings.v.hud_scale), 0.6, 1.6) + 128.0)), 620.0, 1120.0)
func _org(vp: Vector2) -> Vector2: var s := Vector2(sin(t * 71.0), cos(t * 87.0)) * shake * 3.2; return Vector2((vp.x - W) * 0.5, vp.y - 98.0) + s
func _draw() -> void:
	if m in [M.OFF, M.WAIT] and vis <= 0.0: return
	var vp := get_viewport_rect().size; var o := _org(vp); var k := K.out3(mt / 1.0) if m == M.ENTER else 1.0; var brk := K.ss(0.9, 2.2, mt) if m == M.BREAK else 0.0; var al := 1.0 - brk; var cx := vp.x * 0.5
	var g := K.GILT.lerp(Color(1.0, 0.56, 0.22), 0.5 * heat); var ga := K.a(g, al * k)
	if heat > 0.0 and m != M.BREAK: K.glow(self, Vector2(cx, o.y + H * 0.5), W * 0.56, Color(1.0, 0.28, 0.05, 0.13 * heat * (0.85 + 0.15 * sin(t * 2.2))), 0.085)
	K.memo(self, _key(), Transform2D(Vector2(maxf(k, 0.01), 0.0), Vector2(0.0, 1.0), Vector2(cx, o.y)), ga, _rim)
	for s: float in [-1.0, 1.0]: K.memo(self, "bosswing%d" % int(s), Transform2D(Vector2(lerpf(0.30, 1.0, k), 0.0), Vector2(0.0, lerpf(0.12, 1.0, k)), Vector2(cx + s * (W * 0.5 * k + 14.0), o.y + H * 0.5)), ga, _wing.bind(s)) # the wings open with the bar
	if m == M.BREAK: _draw_shards(o)
	# names
	var na := (K.ss(0.35, 1.3, mt) if m == M.ENTER else 1.0) * (1.0 - K.ss(0.5, 1.6, mt) if m == M.BREAK else 1.0); var dr := (1.0 - K.out3((mt - 0.35) / 2.2)) * 5.0 if m == M.ENTER else 0.0; var nc := K.BONE.lerp(Color(1.0, 0.80, 0.56), heat * 0.6)
	K.txt(self, "jp", 19, jp, Vector2(cx, o.y - 58), K.a(g, na * 0.95), 0.5, 6, 0.8); K.mtxt(self, "czM", 34.0, en, Vector2(cx, o.y - 21.5), Color(0, 0, 0, 0.75 * na), 0.5, 1.6 + dr, 1.0, 12); K.mtxt(self, "czM", 34.0, en, Vector2(cx, o.y - 22), K.a(nc, na), 0.5, 1.6 + dr)
	if dt < 2.1 and dmg > 0.0 and Settings.v.damage_numbers:
		var da := (1.0 - K.ss(1.5, 2.1, dt)) * (1.0 - K.ss(0.35, 1.0, mt) if m == M.BREAK else 1.0); var sz := 31.0 * (1.0 + 0.25 * pop * pop); var q := Vector2(cx + W * 0.5 - 4.0, o.y - 14); K.mtxt(self, "czM", sz, str(roundi(dmg)), q + Vector2(0, 1.5), Color(0, 0, 0, 0.8 * da), 1.0, 0.0, 1.0, 10); K.mtxt(self, "czM", sz, str(roundi(dmg)), q, K.a(K.BONE.lerp(Color.WHITE, pop), da), 1.0)
## Made once, long before the fight: the letters of his name (30 ms in the first frame of the bar otherwise) and the gilt (7 ms a frame while it opened), which is only moved and stretched from then on.
func _key() -> String: return "boss%.0f" % W
func _prebake() -> void:
	K.letters("czM", "Valzein, the Ashen Seraph0123456789")
	if K.baked(_key()) and K.baked("bosswing1") and K.baked("bosswing-1"): return
	K.bake(_key(), _rim); for s: float in [-1.0, 1.0]: K.bake("bosswing%d" % int(s), _wing.bind(s))
## Gilt outline and studs around the origin (top centre of the bar), in white.
func _rim(ci: CanvasItem) -> void:
	var h2 := W * 0.5; var tip := H * 0.8 - 1.0; var ga := Color.WHITE # parallel to the tips of the bar
	for y: Array in [[-3.5, -1.0], [H + 3.5, 1.0]]:
		for s: float in [-1.0, 1.0]: K.ribbon(ci, PackedVector2Array([Vector2(0, y[0]), Vector2(s * (h2 - tip) * 0.5, y[0]), Vector2(s * (h2 - tip), y[0]), Vector2(s * (h2 + 6.6), H * 0.5)]), 1.7, 1.7, 1.9, ga)
		K.rule(ci, Vector2(-h2 * 0.94, y[0] + y[1] * 5.0), Vector2(h2 * 0.94, y[0] + y[1] * 5.0), 1.0, K.a(ga, 0.38), 0.12, 0.12)
	K.diamond(ci, Vector2(0, H + 8.5), 5.5, ga); K.diamond(ci, Vector2(0, -8.5), 4.0, ga)
## Seraph wing in low relief: long primaries laid over one another like shingles, a row of coverts, the arm along the leading edge.
func _wing(ci: CanvasItem, s: float) -> void:
	var p := Vector2.ZERO; var c := Color.WHITE
	var sh := func(v: float, al := 1.0) -> Color: return Color(c.r * minf(1.0, v * 1.06), c.g * v, c.b * v * lerpf(0.74, 1.0, v), c.a * al) # shadows of gold are brown, not olive
	var b := p + Vector2(s * 9.0, 1.0)
	for row: Array in [[7, 100.0, 40.0, -0.98, 0.34, 8.6, 0.0], [5, 46.0, 24.0, -0.86, 0.30, 7.0, 0.15]]:
		var n: int = row[0]
		for q in n: # lowest feather first, the leading one on top
			var u := 1.0 - q / float(n - 1); var L := lerpf(row[1], row[2], pow(u, 0.85)) ; var an := lerpf(row[3], row[4], u); var d := Vector2(cos(an) * s, sin(an)); var up := Vector2(d.y * s, -d.x * s)
			if L < 3.0: continue
			var r0 := b + Vector2(s * 2.0 * u, 3.0 * u - 1.0); var w: float = float(row[5]) * (1.0 - 0.28 * u); var pt := K.bez(r0, r0 + d * L * 0.36 - up * L * 0.17, r0 + d * L * 0.78 - up * L * 0.13, r0 + d * L + up * L * 0.10, 18); var hi := PackedVector2Array()
			for i in pt.size(): var f := float(i) / (pt.size() - 1); hi.append(pt[i] + up * w * 0.30 * sin(PI * minf(f * 1.05, 1.0)))
			K.ribbon(ci, pt, 3.0, w + 2.6, 1.4, sh.call(0.05, 0.92)); K.ribbon(ci, pt, 1.6, w, 0.5, sh.call(0.40 + 0.10 * (1.0 - u) + row[6])); K.ribbon(ci, hi, 0.7, 1.9, 0.5, sh.call(1.0, 0.95 - 0.25 * u)); K.ribbon(ci, pt, 0.5, 0.9, 0.3, sh.call(0.16, 0.8))
	K.diamond(ci, p, 6.4, c); K.diamond(ci, p, 2.6, sh.call(0.08))
func _draw_shards(o: Vector2) -> void:
	for q: Dictionary in shards:
		var tt := maxf(0.0, mt - q.d - 0.10); var al := 1.0 - K.ss(0.7, 1.9, tt)
		if al <= 0.0: continue
		var pos: Vector2 = o + q.c + q.v * tt + Vector2(0, 250.0) * tt * tt * 0.5; var hot := maxf(0.0, 1.0 - tt * 1.3); var pts := PackedVector2Array()
		for e: Vector2 in q.p: pts.append(pos + e.rotated(q.w * tt) * (1.0 - 0.25 * tt))
		K.shape(self, pts, Color(0.16 + 0.10 * q.h, 0.02, 0.016, al).lerp(Color(1.0, 0.45, 0.12, al), hot * (0.35 + 0.65 * q.h))); pts.append(pts[0]); K.ribbon(self, pts, 1.0, 1.0, 1.0, Color(1.0, 0.60, 0.24, al * (0.25 + 0.75 * hot)))
