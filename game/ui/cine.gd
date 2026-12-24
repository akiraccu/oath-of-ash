class_name UiCine extends RefCounted
## Letterbox, fade, subtitles and skip hint. Four small controls living on different layers; all on real time.
const K := preload("res://ui/kit.gd")
class Letterbox extends Control:
	var k := 0.0; var on := false
	func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; Events.letterbox.connect(func(o: bool) -> void: on = o)
	func bar_h() -> float: var vp := get_viewport_rect().size; return maxf(vp.y * 0.062, (vp.y - vp.x / 2.39) * 0.5)
	func height() -> float: return bar_h() * _e()
	func _e() -> float: return k * k * (3.0 - 2.0 * k)
	func _process(dd: float) -> void:
		var o := k; k = move_toward(k, 1.0 if on else 0.0, UiKit.rd(dd) / 0.7)
		if k != o: queue_redraw()
	func _draw() -> void:
		if k <= 0.0: return
		var vp := get_viewport_rect().size; var h := height(); draw_rect(Rect2(0, 0, vp.x, h), Color.BLACK); draw_rect(Rect2(0, vp.y - h, vp.x, h + 1), Color.BLACK)
class Fade extends ColorRect:
	var a0 := 0.0; var a1 := 0.0; var c0 := Color.BLACK; var c1 := Color.BLACK; var t := 1.0; var T := 1.0; var al := 0.0
	func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; color = Color(0, 0, 0, 0); visible = false; Events.fade.connect(go)
	func go(alpha: float, time: float, c: Color) -> void:
		a0 = al; a1 = clampf(alpha, 0.0, 1.0); c0 = color if al > 0.01 else c; c1 = c; t = 0.0; T = time
		if a1 < 0.01 and al > 0.01: c1 = c0
		if time <= 0.0: t = 1.0; T = 1.0; _apply()
	func _process(dd: float) -> void:
		if t >= T: return
		t = minf(T, t + dd / maxf(Engine.time_scale, 0.01)); _apply()
	func _apply() -> void: var k := clampf(t / T, 0.0, 1.0); al = lerpf(a0, a1, k * k * (3.0 - 2.0 * k)); var c := c0.lerp(c1, k); color = Color(c.r, c.g, c.b, al); visible = al > 0.0
class Subs extends Control:
	var box: Letterbox; var boss: Control; var cur := {}; var a := 0.0; var left := 0.0; var out: Array = []; var y := -1.0
	func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; Events.subtitle.connect(say)
	const WHO := {"narrator": "", "valzein": "Valzein, the Ashen Seraph", "oldren": "Oldren, the Last Sentinel", "cantor": "Ash Cantor"} ## Voice sends ids, people read names
	func say(who: String, en: String, jp: String, dur: float) -> void:
		who = WHO.get(who.to_lower(), who)
		var had := not cur.is_empty()
		if had: out = [cur, a]
		cur = {}
		if en == "" or int(Settings.v.subtitles) == 0: queue_redraw(); return
		var fight: bool = Game.state == Game.State.PLAYING and boss != null and boss.visible and boss.modulate.a > 0.05
		var w := minf(UiKit.safe(get_viewport_rect().size).size.x * (0.80 if fight else 0.62), 1500.0 if fight else 1240.0); cur = {"who": "" if fight else who, "fight": fight, "cine": Game.state == Game.State.CUTSCENE, "se": FE if fight else E, "sj": FJ if fight else J}
		cur.en = UiKit.wrap_bal("gar", cur.se, en, w); cur.jp = UiKit.wrap_bal("jp", cur.sj, jp, w * 0.92) if int(Settings.v.subtitles) == 2 else PackedStringArray(); left = dur if dur > 0.0 else 4.0; a = 0.0
	const E := 33; const J := 27; const FE := 25; const FJ := 21 ## sizes: a scene, and a cry in the middle of the fight (small, high up, no name: it stands on the bar below). vfx/warm_text.gd writes the same ones
	static func high(c: Dictionary) -> float: return c.en.size() * float(c.se) * 1.24 + (c.jp.size() * float(c.sj) * 1.33 + 5.0 if c.jp.size() else 0.0) + (32.0 if c.who else 0.0)
	const FLOW := 1.2 ## what was said in a scene stays no longer than this once the player has the sword again
	## Upper edge of what is being said, INF while nobody speaks. Prompts, messages and item cards stay above it.
	func top_y() -> float: var h := maxf(high(cur) if cur and not cur.fight else 0.0, high(out[0]) if out and not out[0].fight else 0.0); return y - h - 8.0 if h > 0.0 else INF
	func _process(dd: float) -> void:
		var d := UiKit.rd(dd); var act := false
		if out: out[1] = move_toward(out[1], 0.0, d * 6.0); act = true; if out[1] <= 0.0: out = []
		if cur and cur.cine and Game.state == Game.State.PLAYING: cur.cine = false; left = minf(left, FLOW)
		if cur: left -= d; a = move_toward(a, 0.0 if left < 0.18 else 1.0, d * (5.5 if left >= 0.18 else 6.0)); act = true; if left <= 0.0 and a <= 0.0: cur = {}
		var vp := get_viewport_rect().size; var by := vp.y - maxf(box.height() + 26.0 if box else 0.0, 212.0 if boss and boss.visible and boss.modulate.a > 0.05 else 92.0); y = by if y < 0.0 or not act else UiKit.to(y, by, 8.0, d)
		if act: queue_redraw()
	func _draw() -> void:
		if out: _one(out[0], out[1])
		if cur: _one(cur, a)
	func _one(c: Dictionary, al: float) -> void:
		var vp := get_viewport_rect().size; var cx := vp.x * 0.5; var en: PackedStringArray = c.en; var jp: PackedStringArray = c.jp; var h := high(c); var w := 0.0; var se: int = c.se; var sj: int = c.sj; var base := vp.y * 0.115 + h if c.fight else y
		for l in en: w = maxf(w, UiKit.tw("gar", se, l))
		for l in jp: w = maxf(w, UiKit.tw("jp", sj, l, 1))
		UiKit.band(self, Rect2(cx - w * 0.5 - 210, base - h - 34, w + 420, h + 66), Color(0, 0, 0, (0.42 if c.fight else 0.60) * al)); var yy := base - h
		if c.who: UiKit.txt(self, "cz", 19, String(c.who).to_upper(), Vector2(cx, yy + 17), UiKit.a(UiKit.GILT, al), 0.5, 3, 1.0); yy += 32.0
		for l in en: UiKit.txt(self, "gar", se, l, Vector2(cx, yy + se * 0.94), UiKit.a(Color(0.95, 0.93, 0.88), al), 0.5, 0, 1.0); yy += se * 1.24
		yy += 5.0
		for l in jp: UiKit.txt(self, "jp", sj, l, Vector2(cx, yy + sj), UiKit.a(Color(0.90, 0.87, 0.80), al), 0.5, 1, 1.25); yy += sj * 1.33
class Skip extends Control:
	signal done
	var show_t := 0.0; var forced := false; var enabled := true; var hold := 0.0; var a := 0.0; var fired := false; var box: Letterbox; const NEED := 0.7
	func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; Events.state_changed.connect(func(_s: int) -> void: hold = 0.0; fired = false; show_t = 0.0)
	func poke() -> void: show_t = 3.0
	func _process(dd: float) -> void:
		var d := UiKit.rd(dd); var on := enabled and Game.state == Game.State.CUTSCENE; show_t -= d
		if on and not fired and Input.is_action_pressed("skip"):
			hold += d; show_t = maxf(show_t, 1.0)
			if hold >= NEED: fired = true; UiKit.snd("menu_confirm"); done.emit()
		else: hold = maxf(0.0, hold - d * 2.5)
		if fired and not Input.is_action_pressed("skip"): fired = false; hold = 0.0; show_t = 0.0
		var o := a; a = move_toward(a, 1.0 if on and (forced or show_t > 0.0) else 0.0, d * 3.5)
		if a > 0.0 or o > 0.0: queue_redraw()
	func _draw() -> void:
		if a <= 0.0: return
		var vp := get_viewport_rect().size; var r := UiKit.safe(vp); var bh := box.height() if box else 0.0; var gh := 34.0; var s := "Hold to skip"; var w := UiKit.tw("gari", 24, s); var gw := UiGlyph.width("skip", gh); var x := r.end.x - 60.0 - w; var y := vp.y - maxf(bh * 0.5, 44.0)
		UiKit.txt(self, "gari", 24, s, Vector2(x, y + 7), UiKit.a(UiKit.BONE, a * 0.9), 0.0, 0, 0.8); var g := Vector2(x - 26.0 - gw, y); UiGlyph.draw(self, "skip", g, gh, a); var c := g + Vector2(gw * 0.5, 0)
		var k := clampf(hold / NEED, 0.0, 1.0); var x0 := g.x - 2.0; UiKit.rule(self, Vector2(x0, y + 24), Vector2(x0 + gw + 4.0, y + 24), 1.2, UiKit.a(UiKit.GILT_LO, a), 0.0, 0.0)
		if k > 0.0: UiKit.rule(self, Vector2(x0, y + 24), Vector2(x0 + (gw + 4.0) * k, y + 24), 2.6, UiKit.a(UiKit.HOT, a), 0.0, 0.0); UiKit.glow(self, Vector2(x0 + (gw + 4.0) * k, y + 24), 13.0, UiKit.a(UiKit.EMBER, a * 0.8)); UiKit.glow(self, c, 30.0 * k, UiKit.a(UiKit.EMBER, a * 0.2))
