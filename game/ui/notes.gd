class_name UiNotes extends Control
## Transient announcements: big banners, area titles, item cards, interaction prompt, message box.
const K := preload("res://ui/kit.gd")
const G := preload("res://ui/glyphs.gd")
# kind: [text, kanji, size, in, hold until, out, colours top/mid/bottom, glow]
const KIND := {
	&"died": ["YOU DIED", "灰に還る", 138.0, 1.7, 5.3, 0.6, Color(0.64, 0.050, 0.040), Color(0.56, 0.026, 0.024), Color(0.38, 0.012, 0.014), Color(0.42, 0.010, 0.008)],
	&"victory": ["SERAPH FELLED", "熾天使陥落", 124.0, 1.6, 6.2, 1.8, Color(1.0, 0.94, 0.77), Color(0.86, 0.66, 0.34), Color(0.56, 0.37, 0.17), Color(0.95, 0.55, 0.16)],
	&"oathflame": ["OATHFLAME KINDLED", "誓火", 92.0, 0.9, 3.4, 1.2, Color(1.0, 0.90, 0.66), Color(0.95, 0.56, 0.22), Color(0.70, 0.27, 0.08), Color(1.0, 0.40, 0.08)],
	&"ash": ["ASH RECOVERED", "還灰", 70.0, 0.6, 2.3, 0.9, Color(0.95, 0.91, 0.82), Color(0.68, 0.62, 0.52), Color(0.44, 0.39, 0.32), Color(0.75, 0.42, 0.18)],
}
var bk: StringName = &""; var bt := 0.0; var ink: Control; var foil: ShaderMaterial; var subs: UiCine.Subs; var sp := 0.0; var sm := 0.0 ## how far prompt / message are pushed up right now
var area := {}; var at := 0.0; var aink: Control; var afoil: ShaderMaterial
var items: Array = []; var it := 0.0; var last_item := ""; var last_t := -99.0
var prompt_s := ""; var pl := {}; var pa := 0.0; var pw := ""
var msg := ""; var ml := {}; var ma := 0.0; var mt := 0.0; var mpos := Vector3.ZERO; var shut_s := ""; var shut_t := 99.0
var _act := false; var pad_was := false; var t := 0.0; var _drew := false
func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; foil = _mat(); ink = _ink(foil, _draw_ink); afoil = _mat(); aink = _ink(afoil, _draw_area_ink)
	Events.banner.connect(func(k: StringName) -> void: if KIND.has(k): bk = k; bt = 0.0; rush = false; area = {}; if k != &"ash": UiKit.snd("death_sting" if k == &"died" else "banner")) # the ash stain sounds by itself, where it lies
	Events.area_entered.connect(func(jp: String, en: String) -> void: next_area = {"jp": jp, "en": en}; next_t = 0.0)
	Events.item_acquired.connect(_item); Events.weapon_acquired.connect(func(id: StringName) -> void: var w: Dictionary = Arsenal.W.get(String(id), {}); if w: _push(w.name, w.jp, w.desc, String(id)))
	Events.prompt.connect(func(s: String) -> void: prompt_s = s; if s != "": _lay_prompt()); Events.message.connect(_message)
	Events.state_changed.connect(func(s: int) -> void: rush = s == Game.State.CUTSCENE and bk != &"") # a new scene begins under an old banner: it leaves at once
	Events.state_changed.connect(func(s: int) -> void: if s in [Game.State.TITLE, Game.State.DEAD]: msg = ""; items = []; prompt_s = ""; if s == Game.State.TITLE: area = {}; next_area = {}; bk = &"")
## Is somebody after him? Place names wait for the end of the fight, item cards step aside.
var rush := false; var next_area := {}; var next_t := 0.0; var _hot := false; var _hot_t := 0.0
const HOT := [Enemy.A.ALERT, Enemy.A.CHASE, Enemy.A.CIRCLE, Enemy.A.ATTACK, Enemy.A.HURT, Enemy.A.PARRIED, Enemy.A.VICTIM, Enemy.A.SPECIAL, Enemy.A.RISE]
func _threat(r: float) -> bool:
	if not is_instance_valid(Game.player): return false
	for c: Combatant in Combat.actors:
		if c is Enemy and not c.dead and (c as Enemy).ai in HOT and c.global_position.distance_squared_to(Game.player.global_position) < r * r: return true
	return false
func _busy_hands() -> bool:
	for a: String in ["attack", "heavy", "dodge", "lock", "guard"]: if InputMap.has_action(a) and Input.is_action_just_pressed(a): return true
	return false
func _mat() -> ShaderMaterial: var m := ShaderMaterial.new(); m.shader = preload("res://ui/foil.gdshader"); m.set_shader_parameter("noise", K.tex("noise")); return m
func _ink(m: ShaderMaterial, f: Callable) -> Control: var c := Control.new(); c.mouse_filter = MOUSE_FILTER_IGNORE; c.material = m; add_child(c); c.draw.connect(f); return c
func _item(title: String, sub: String, icon: StringName) -> void:
	var p := sub.split("|"); _push(title, p[0] if p.size() > 1 else "", p[p.size() - 1], String(icon)); K.snd("item_get")
func _push(title: String, jp: String, desc: String, icon: String) -> void:
	if title == last_item and t - last_t < 2.0: return
	last_item = title; last_t = t; items.append({"n": title, "jp": jp, "d": K.wrap_bal("gari", 23, desc, 470.0), "i": icon})
	if items.size() == 1: it = 0.0 # no sound for weapons: the pickup in the world has played it
func _lay_prompt() -> void: pw = prompt_s; pl = G.layout(prompt_s if "{" in prompt_s else "{interact}  " + prompt_s, "gar", 30, 900.0)
func _message(s: String) -> void:
	if s == "" : msg = ""; return
	if s == shut_s and shut_t < 0.35: return
	if msg == s: return
	msg = s; mt = 0.0; ml = G.layout(s, "gar", 31, minf(K.safe(get_viewport_rect().size).size.x * 0.5, 880.0)); K.snd("menu_move", -4.0, 0.8)
	if is_instance_valid(Game.player): mpos = Game.player.global_position
func message_open() -> bool: return msg != ""
func _process(dd: float) -> void:
	var d := K.rd(dd); t += d; bt = maxf(bt + d * 5.0, (KIND[bk][4] if bk != &"" else 0.0)) if rush else bt + d; at += d; it += d; mt += d; shut_t += d; var act := false
	if Settings.using_pad != pad_was:
		pad_was = Settings.using_pad
		if prompt_s != "": _lay_prompt()
		if msg != "": ml = G.layout(msg, "gar", 31, minf(K.safe(get_viewport_rect().size).size.x * 0.5, 880.0))
	if bk != &"": act = true; var e: Array = KIND[bk]; if bt > e[4] + e[5]: bk = &""; rush = false; ink.queue_redraw()
	if area: act = true; if at > 5.4: area = {}; aink.queue_redraw()
	_hot_t -= d
	if _hot_t <= 0.0 and (items or next_area): _hot_t = 0.15; _hot = _threat(12.0)
	if next_area: # held back while he fights; after half a minute nobody asks any more
		next_t += d
		if next_t > 30.0: next_area = {}
		elif not _hot and _hot_t < 0.15 and Game.state != Game.State.DEAD: area = next_area; next_area = {}; at = 0.0; if bk == &"": UiKit.snd("banner", -7.0)
	if items:
		act = true
		if it > 0.7 and it < 4.6 and Game.state == Game.State.PLAYING and (_hot or _busy_hands()): items[0].seen = it > 2.6 or not _hot; it = 4.6
		if it > 5.2:
			if items[0].get("seen", true): items.pop_front()
			else: items[0].seen = true
			it = 0.0
		elif it < 0.05 and _hot: it = 0.0 # the next card waits until it is quiet
	var play := Game.state == Game.State.PLAYING
	if msg != "" and mt > 0.35 and play:
		var far := is_instance_valid(Game.player) and Game.player.global_position.distance_to(mpos) > 3.5
		if far or Input.is_action_just_pressed("interact") or Input.is_action_just_pressed("dodge"): shut_s = msg; shut_t = 0.0; msg = ""
	var pv := prompt_s != "" and play and msg == "" and not Game.resting; var o := pa + ma; pa = move_toward(pa, 1.0 if pv else 0.0, d * 7.0); ma = move_toward(ma, 1.0 if msg != "" and play else 0.0, d * 5.0)
	if act or o > 0.0 or pa + ma > 0.0 or _drew: queue_redraw(); _drew = act or pa + ma > 0.0
	if act or _act: ink.queue_redraw(); aink.queue_redraw()
	_act = act; _stack(d)
## Everything at the bottom centre keeps clear of the line being spoken and of each other: subtitles, then prompt or message. The item card stands apart, low on the right.
func _stack(d: float) -> void:
	var h := get_viewport_rect().size.y; var lim := (subs.top_y() if subs else INF); var e := 1.0 - exp(-11.0 * d); var wp := maxf(0.0, h * 0.775 + 27.0 + 12.0 - lim); var wm := maxf(0.0, h * 0.80 + 17.0 + 12.0 - lim)
	sp = lerpf(sp, wp, e) if pa > 0.02 else wp; sm = lerpf(sm, wm, e) if ma > 0.02 else wm
	if pa > 0.02 and prompt_s != "": lim = minf(lim, h * 0.775 - 27.0 - sp)
	if ma > 0.02 and ml: lim = minf(lim, h * 0.80 - (ml.h + 74.0) - sm)
static func _item_h(e: Dictionary) -> float: return maxf(156.0, 134.0 + 30.0 * e.d.size() - (0.0 if e.jp else 22.0))
func _env(k: StringName) -> float: var e: Array = KIND[k]; return K.ss(0.0, e[3], bt) * (1.0 - K.ss(e[4], e[4] + e[5], bt))
func _draw() -> void:
	var vp := get_viewport_rect().size; var cx := vp.x * 0.5
	if bk != &"":
		var e: Array = KIND[bk]; var al := _env(bk); var cy := vp.y * 0.5 if bk == &"died" else vp.y * 0.42; var sz: float = e[2]; var bh := sz * 2.1; var died := bk == &"died"
		draw_texture_rect(K.tex("band"), Rect2(-vp.x * (0.28 if died else 0.02), cy - bh * 0.72, vp.x * (1.56 if died else 1.04), bh * 1.44), false, Color(0, 0, 0, (0.93 if died else 0.72) * al)); K.glow(self, Vector2(cx, cy), vp.y * (0.80 if died else 0.95), K.a(e[9], (0.34 if died else 0.13) * al), 0.24)
		if died:
			var ca := al * K.ss(1.5, 3.2, bt); var y2 := cy + sz * 0.80 + 16.0; K.band(self, Rect2(cx - 230, y2 - 40, 460, 62), Color(0, 0, 0, 0.62 * ca)); K.txt(self, "jp", 27, e[1], Vector2(cx, y2), K.a(Color(0.80, 0.22, 0.17), ca), 0.5, 18, 1.0)
		else:
			K.txt(self, "jp", 25, e[1], Vector2(cx, cy + sz * 0.80 + 46), K.a((e[7] as Color).lerp(K.GILT_HI, 0.4), al * K.ss(0.5, e[3] + 0.6, bt)), 0.5, 14, 0.7)
			var k := K.out3((bt - 0.25) / 1.3); var w := K.mw("czM", sz, e[0], sz * 0.16) * 0.5 + 60.0
			for s: float in [-1.0, 1.0]: K.divider(self, Vector2(cx, cy + s * sz * 0.80), w, K.a((e[7] as Color).lerp(K.GILT_HI, 0.25), al * 0.95), k)
	if area:
		var al := K.ss(0.1, 0.9, at) * (1.0 - K.ss(4.0, 5.3, at)); var y := vp.y * 0.36; K.band(self, Rect2(cx - 760, y - 130, 1520, 250), Color(0, 0, 0, 0.60 * al)); K.mtxt(self, "jpbM", 29.0, area.jp, Vector2(cx, y - 42), K.a(K.GILT, al), 0.5, 11.0 + 2.5 * K.out3(at / 4.0)); K.divider(self, Vector2(cx, y + 48), clampf(K.mw("czM", 66.0, area.en, 8.0) * 0.5 + 70.0, 260.0, 720.0), K.a(K.GILT, al), (at - 0.35) / 1.5)
	if items: _draw_item(items[0], vp)
	if pa > 0.0 and pl:
		var y := vp.y * 0.775 - sp; var w: float = pl.w; K.band(self, Rect2(cx - w * 0.5 - 130, y - 40, w + 260, 80), Color(0, 0, 0, 0.72 * pa)); G.draw_layout(self, pl, Vector2(cx, y - pl.lh * 0.5), K.a(K.BONE, pa), 0.7); var q := w * 0.5 + 60.0 * K.out3(pa)
		for s: float in [-1.0, 1.0]: K.rule(self, Vector2(cx - q, y + s * 27), Vector2(cx + q, y + s * 27), 1.2, K.a(K.GILT, pa * 0.55), 0.5, 0.5)
	if ma > 0.0 and ml:
		var e := K.out3(ma); var h: float = ml.h + 74.0; var w := maxf(ml.w + 130.0, 480.0); var r := Rect2(cx - w * 0.5, vp.y * 0.80 - sm - h + 12.0 * (1.0 - e), w, h); K.panel(self, r, ma, Color(0.022, 0.018, 0.016, 0.88), 24.0); K.frame(self, r, ma * 0.95, 24.0); G.draw_layout(self, ml, Vector2(cx, r.position.y + 35), K.a(K.BONE, ma)); var gl := 27.0
		var cw := K.tw("gari", 20, "Close"); var gw := G.width("interact", gl); K.band(self, Rect2(cx - 110, r.end.y - 17, 220, 34), Color(0, 0, 0, 0.9 * ma)); G.draw(self, "interact", Vector2(cx - (cw + gw + 10) * 0.5, r.end.y), gl, ma); K.txt(self, "gari", 20, "Close", Vector2(cx - (cw + gw + 10) * 0.5 + gw + 10, r.end.y + 6), K.a(K.DIM, ma))
func _draw_ink() -> void:
	if bk == &"": return
	var vp := get_viewport_rect().size; var e: Array = KIND[bk]; var sz: float = e[2]; var died := bk == &"died"; var cy := vp.y * 0.5 if died else vp.y * 0.42; var y := cy + sz * 0.35; var dr := K.out3(bt / 6.5)
	foil.set_shader_parameter("y0", y - sz * 0.72); foil.set_shader_parameter("y1", y + sz * 0.02); foil.set_shader_parameter("top", e[6]); foil.set_shader_parameter("mid", e[7]); foil.set_shader_parameter("bot", e[8]); foil.set_shader_parameter("burn", 0.0 if died else 1.12 * (1.0 - K.ss(0.05, e[3] * 1.15, bt))); foil.set_shader_parameter("sweep", -9999.0 if died else vp.x * (0.1 + 0.9 * K.ss(e[3], e[3] + 1.7, bt))); foil.set_shader_parameter("wear", 0.42 if died else 0.30)
	var tr := sz * (0.10 + 0.115 * dr) if died else sz * (0.085 + 0.05 * dr); var s2 := sz * (1.0 + 0.045 * dr); var w := K.mw("czM", s2, e[0], tr); var mxw := vp.x * 0.86; if w > mxw: s2 *= mxw / w; tr *= mxw / w
	K.mtxt(ink, "czM", s2, e[0], Vector2(vp.x * 0.5, y), Color(1, 1, 1, _env(bk)), 0.5, tr)
func _draw_area_ink() -> void:
	if area.is_empty(): return
	var vp := get_viewport_rect().size; var y := vp.y * 0.36 + 22.0; var al := K.ss(0.35, 1.3, at) * (1.0 - K.ss(4.0, 5.2, at)); afoil.set_shader_parameter("y0", y - 48.0); afoil.set_shader_parameter("y1", y + 2.0); afoil.set_shader_parameter("top", Color(0.97, 0.93, 0.84)); afoil.set_shader_parameter("mid", Color(0.86, 0.79, 0.66)); afoil.set_shader_parameter("bot", Color(0.55, 0.45, 0.31)); afoil.set_shader_parameter("wear", 0.2)
	K.mtxt(aink, "czM", 66.0, area.en, Vector2(vp.x * 0.5, y), Color(1, 1, 1, al), 0.5, 5.0 + 5.0 * K.out3(at / 5.0))
func _draw_item(e: Dictionary, vp: Vector2) -> void:
	var al := K.ss(0.0, 0.35, it) * (1.0 - K.ss(4.6, 5.15, it)); var o := K.out3(it / 0.5); var dl: PackedStringArray = e.d; var tw := maxf(K.tw("cz", 32, e.n, 1), 300.0)
	for l in dl: tw = maxf(tw, K.tw("gari", 23, l))
	var w := tw + 128.0 + 96.0; var bh := 68.0 + 30.0 * dl.size() - (0.0 if e.jp else 22.0); var h := _item_h(e); var c := Vector2(K.safe(vp).end.x - 64.0 - w * 0.5, vp.y * 0.655); var r := Rect2(c.x - w * 0.5 + 26.0 * (1.0 - o), c.y - h * 0.5, w, h); K.panel(self, r, al * 0.95, Color(0.022, 0.018, 0.016, 0.86), 22.0); K.frame(self, r, al * o, 22.0); K.glow(self, Vector2(r.position.x + 88, r.get_center().y), 120.0, Color(1.0, 0.45, 0.12, 0.22 * al))
	var sl := Rect2(r.position.x + 36, r.get_center().y - 52, 104, 104); K.slot(self, sl, al, 0.9); var tx := K.icon(e.i)
	if tx: draw_texture_rect(tx, sl.grow(-6), false, Color(1, 1, 1, al))
	else: K.sigil(self, sl.get_center(), 36.0, K.a(K.GILT_HI, al))
	var x := sl.end.x + 30.0; var y := r.get_center().y - bh * 0.5 + 15.0
	if e.jp: K.txt(self, "jp", 18, e.jp, Vector2(x, y), K.a(K.GILT, al), 0.0, 3); y += 34.0
	else: y += 12.0
	K.txt(self, "cz", 32, e.n, Vector2(x, y), K.a(K.BONE, al), 0.0, 1); y += 12.0; K.rule(self, Vector2(x, y), Vector2(x + tw * o, y), 1.3, K.a(K.GILT, al * 0.8), 0.0, 0.7); y += 28.0
	for l in dl: K.txt(self, "gari", 23, l, Vector2(x, y), K.a(K.DIM.lightened(0.18), al)); y += 30.0
