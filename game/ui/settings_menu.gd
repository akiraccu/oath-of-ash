class_name UiSettings extends UiMenu
## Every key of Settings.v, in four tabs, applied and saved at once, with a live preview pane.
const TABS := ["Game", "Video", "Audio", "Controls"]
const TIPS := {
	"subtitles": "Language of the subtitles under the Japanese voices.", "damage_numbers": "Show the damage dealt beside enemy health bars.", "hud_scale": "Size of the health bars, equipment and ash counter.", "shake": "Strength of the camera's shudder on heavy blows. Zero keeps the camera still.", "vibration": "Gamepad rumble on hits, parries and quakes.",
	"fullscreen": "Fill the whole screen, or play in a window.", "vsync": "Match the display's refresh rate. Prevents tearing.", "fps_cap": "Upper limit for the frame rate.", "quality": "Shadows, fog, reflections and particle density.", "render_scale": "Resolution of the 3D image. Lower it for speed; the interface stays sharp.", "brightness": "Raise or lower until the left sigil is barely visible.",
	"master": "Everything at once.", "music": "The choir and the strings.", "sfx": "Steel, stone, fire and footsteps.", "voice": "The spoken lines.", "ambience": "Wind, embers and distant bells.",
	"sens": "How far the camera turns with the mouse.", "pad_sens": "How fast the camera turns with the right stick.", "invert_y": "Push up to look down.", "view": "See every key and button.", "reset": "Return every option on this page to its first state."}
const CAPS := [0, 30, 60, 75, 90, 120, 144, 165, 240]
static var last_tab := 0
var tab_i := 0; var tt := 1.0; var pv := 0.0; var sound_t := 0.0; var defaults: Dictionary
func build() -> void:
	tab_i = last_tab; footer = [["ui:tab_l ui:tab_r", "Page"], ["ui:left ui:right", "Change"], ["ui:back", "Back"]]; defaults = {"master": 0.9, "music": 0.75, "sfx": 0.9, "voice": 1.0, "ambience": 0.8, "sens": 1.0, "pad_sens": 1.0, "invert_y": false, "vibration": true, "shake": 1.0, "fullscreen": true, "vsync": true, "quality": 2, "render_scale": 1.0, "brightness": 1.0, "fps_cap": 0, "subtitles": 2, "damage_numbers": true, "hud_scale": 1.0}; _fill()
func _tog(k: String, l: String) -> Dictionary: return {"id": k, "label": l, "kind": "toggle", "get": func() -> bool: return bool(Settings.v[k]), "set": func(x: bool) -> void: Settings.setv(k, x)}
func _opt(k: String, l: String, o: Array) -> Dictionary: return {"id": k, "label": l, "kind": "option", "opts": o, "get": func() -> int: return clampi(int(Settings.v[k]), 0, o.size() - 1), "set": func(x: int) -> void: Settings.setv(k, x)}
func _sli(k: String, l: String, lo: float, hi: float, st: float, f := Callable()) -> Dictionary:
	var e := {"id": k, "label": l, "kind": "slider", "min": lo, "max": hi, "step": st, "get": func() -> float: return float(Settings.v[k]), "set": func(x: float) -> void: Settings.setv(k, x)}
	if f.is_valid(): e.fmt = f
	return e
func _fill() -> void:
	var pct := func(x: float) -> String: return "%d%%" % roundi(x * 100.0)
	var mul := func(x: float) -> String: return "%.2f" % x
	match tab_i:
		0: items = [_opt("subtitles", "Subtitles", ["Off", "English", "English + 日本語"]), _tog("damage_numbers", "Damage numbers"), _sli("hud_scale", "Interface size", 0.75, 1.3, 0.05, pct), _sli("shake", "Camera shake", 0.0, 1.5, 0.1, pct), _tog("vibration", "Vibration")]
		1: items = [_tog("fullscreen", "Fullscreen"), _opt("quality", "Quality", ["Low", "Medium", "High", "Ultra"]), _sli("render_scale", "Render scale", 0.5, 1.5, 0.05, pct), _sli("brightness", "Brightness", 0.6, 1.6, 0.05, pct), _tog("vsync", "Vertical sync"), {"id": "fps_cap", "label": "Frame rate limit", "kind": "option", "opts": CAPS.map(func(c: int) -> String: return "None" if c == 0 else str(c)), "get": func() -> int: return maxi(0, CAPS.find(int(Settings.v.fps_cap))), "set": func(x: int) -> void: Settings.setv("fps_cap", CAPS[x])}]
		2: items = [_sli("master", "Master volume", 0.0, 1.0, 0.05), _sli("music", "Music", 0.0, 1.0, 0.05), _sli("sfx", "Effects", 0.0, 1.0, 0.05), _sli("voice", "Voices", 0.0, 1.0, 0.05), _sli("ambience", "Ambience", 0.0, 1.0, 0.05)]
		3: items = [_sli("sens", "Mouse sensitivity", 0.1, 3.0, 0.05, mul), _sli("pad_sens", "Stick sensitivity", 0.2, 3.0, 0.05, mul), _tog("invert_y", "Invert vertical look"), _tog("vibration", "Vibration"), {"id": "view", "label": "View controls", "kind": "button", "on": func() -> void: ui.open(UiControls.new())}]
	items.append({"id": "reset", "label": "Restore defaults", "kind": "button", "on": _reset}); sel = 0
func _reset() -> void:
	for e in items: if defaults.has(e.id): Settings.v[e.id] = defaults[e.id]
	Settings.apply(); Settings.save_cfg()
func tab(d: int) -> void:
	if closing: return
	tab_i = posmod(tab_i + d, TABS.size()); last_tab = tab_i; tt = 0.0; K.snd("menu_move", 0.0, 0.85); _fill(); layout(); _snap(); hot = 0.0
func layout() -> void:
	var s := K.safe(get_viewport_rect().size)
	for i in items.size(): items[i].rect = Rect2(s.position.x + 104, 306 + i * 66 + (18 if items[i].id == "reset" else 0), 830, 58)
func _tab_rect(i: int) -> Rect2: var s := K.safe(get_viewport_rect().size); return Rect2(s.position.x + 140 + i * 190, 226, 180, 50)
func click(p: Vector2) -> void:
	for i in 4: if _tab_rect(i).has_point(p): if i != tab_i: tab(i - tab_i); return
	super(p)
var cov := 0.0
func ea() -> float: return super.ea() * (1.0 - cov)
func tick(d: float) -> void: tt = minf(1.0, tt + d * 4.0); pv += d; cov = move_toward(cov, 0.0 if ui.top() == self else 1.0, d * 6.0)
func paint() -> void:
	var vp := get_viewport_rect().size; var s := K.safe(vp); var e := ea(); header("Settings", "設定", s.position.x + 110, 190); var x0 := s.position.x + 110
	G.draw(self, "ui:tab_l", Vector2(x0 - 4, 251), 28.0, e * 0.9); G.draw(self, "ui:tab_r", Vector2(x0 + 30 + 4 * 190, 251), 28.0, e * 0.9)
	for i in 4:
		var r := _tab_rect(i); var on := i == tab_i; K.txt(self, "cz", 24, TABS[i], Vector2(r.get_center().x, 260), K.a(K.GILT_HI if on else K.DIM.darkened(0.1), e), 0.5, 2)
		if on: var k := K.out3(tt); K.band(self, Rect2(r.position.x - 20, r.position.y, r.size.x + 40, r.size.y), Color(0.80, 0.42, 0.16, 0.16 * e)); K.rule(self, Vector2(r.get_center().x - 80 * k, 278), Vector2(r.get_center().x + 80 * k, 278), 2.0, K.a(K.GILT_HI, e), 0.4, 0.4); K.diamond(self, Vector2(r.get_center().x, 278), 4.0 * k, K.a(K.GILT_HI, e))
	var te := e * K.out3(tt); highlight(K.out3(tt))
	for i in items.size():
		if items[i].kind == "button":
			var r: Rect2 = items[i].rect; K.txt(self, "gar", 28, items[i].label, Vector2(r.position.x + 28, r.get_center().y + 9), K.a(K.GILT_HI if i == sel else K.BONE.darkened(0.14), te))
			if i == sel: K.diamond(self, Vector2(r.position.x + 12, r.get_center().y), 4.4 * K.out3(hot), K.a(K.GILT_HI, te))
		else: draw_row(items[i], i == sel, te)
	K.txt(self, "gari", 25, TIPS.get(cur().get("id", ""), ""), Vector2(x0, vp.y - 116), K.a(K.BONE.darkened(0.12), e * K.out3(hot))); K.rule(self, Vector2(x0, vp.y - 156), Vector2(x0 + 820, vp.y - 156), 1.2, K.a(K.GILT_LO, e), 0.0, 0.6); draw_footer()
	var px := s.position.x + 1010; var pr := Rect2(px, 226, s.end.x - 110 - px, 640); K.panel(self, pr, e); K.frame(self, pr, e); K.txt(self, "cz", 18, "PREVIEW", Vector2(pr.get_center().x, pr.position.y + 48), K.a(K.GILT, e * 0.8), 0.5, 6); _preview(Rect2(pr.position + Vector2(30, 70), pr.size - Vector2(60, 100)), e * K.out3(hot))
func _preview(r: Rect2, e: float) -> void:
	var c := r.get_center(); var id: String = cur().get("id", ""); var w := r.size.x; var v: Dictionary = Settings.v
	match id:
		"subtitles":
			K.band(self, Rect2(r.position.x - 20, c.y - 90, w + 40, 190), Color(0, 0, 0, 0.7 * e))
			if int(v.subtitles) == 0: K.txt(self, "gari", 26, "No subtitles", Vector2(c.x, c.y + 8), K.a(K.FAINT, e), 0.5)
			else:
				K.txt(self, "cz", 17, "OLDREN, THE LAST SENTINEL", Vector2(c.x, c.y - 36), K.a(K.GILT, e), 0.5, 3); K.txt(self, "gar", 30, "Go. Long talk ill suits the dead.", Vector2(c.x, c.y + 6), K.a(K.BONE, e), 0.5)
				if int(v.subtitles) == 2: K.txt(self, "jp", 20, "行け。死者に、長話は似合わん。", Vector2(c.x, c.y + 44), K.a(K.BONE.darkened(0.12), e), 0.5, 1)
		"damage_numbers":
			var k := fposmod(pv, 2.6); var f := 1.0 - 0.42 * K.ss(0.4, 0.48, k); var p := Vector2(c.x - 120, c.y); draw_rect(Rect2(p, Vector2(240, 10)), Color(0.02, 0.015, 0.012, e)); draw_rect(Rect2(p, Vector2(240 * (1.0 - 0.42 * K.ss(1.3, 1.8, k)), 10)), Color(0.88, 0.76, 0.42, e)); draw_rect(Rect2(p, Vector2(240 * f, 10)), Color(0.66, 0.07, 0.05, e)); K.rule(self, p + Vector2(0, -2), p + Vector2(240, -2), 1.2, K.a(K.GILT, e), 0, 0); K.rule(self, p + Vector2(0, 12), p + Vector2(240, 12), 1.2, K.a(K.GILT, e), 0, 0)
			if v.damage_numbers and k > 0.4: K.mtxt(self, "czM", 38.0 * (1.0 + 0.3 * maxf(0.0, 1.0 - (k - 0.4) * 4.0)), "128", p + Vector2(240, -14), K.a(K.BONE, e * (1.0 - K.ss(1.9, 2.4, k))), 1.0)
		"hud_scale":
			w = minf(w, (r.size.y - 24.0) / 0.5625); var q := float(v.hud_scale) * w / 1920.0 * 1.0; var sr := Rect2(c.x - w * 0.5, c.y - w * 0.28, w, w * 0.5625); draw_rect(sr, Color(0.05, 0.05, 0.055, e)); K.glow(self, sr.get_center() + Vector2(0, -10), w * 0.32, Color(0.62, 0.30, 0.13, 0.16 * e)); _hud_mini(sr, q, e); var o := PackedVector2Array([sr.position, Vector2(sr.end.x, sr.position.y), sr.end, Vector2(sr.position.x, sr.end.y), sr.position]); K.ribbon(self, o, 1.4, 1.4, 1.4, K.a(K.GILT_LO, e))
		"shake", "vibration":
			var amp: float = float(v.shake) if id == "shake" else (0.8 if v.vibration else 0.0); var k := fposmod(pv, 1.8); var im := exp(-k * 4.5) * amp; var o := Vector2(sin(pv * 83.0), cos(pv * 97.0)) * im * 15.0; K.glow(self, c, 150.0 + 60.0 * exp(-k * 5.0), Color(1.0, 0.42, 0.1, e * (0.16 + 0.35 * exp(-k * 5.0) * minf(amp, 1.0)))); K.sigil(self, c + o, 96.0, K.a(K.GILT_HI, e), K.a(K.EMBER, e), 1.5)
		"brightness":
			var b := float(v.brightness); draw_rect(Rect2(c.x - w * 0.5, c.y - 120, w, 240), Color(0, 0, 0, e))
			for i in 3: var l: float = [0.022, 0.09, 0.62][i]; l = pow(l, 1.0 / b) if b > 0.0 else l; K.sigil(self, Vector2(c.x + (i - 1) * w * 0.31, c.y), 66.0, Color(l, l * 0.95, l * 0.88, e), Color(l, l * 0.6, l * 0.35, e), 1.3)
		"quality": # light, haze and embers come with each step
			var ql := int(v.quality); var br := 0.5 + 0.5 * sin(pv * 1.9)
			if ql >= 1: K.glow(self, c, 150.0 + 40.0 * ql, Color(1.0, 0.43, 0.12, e * (0.05 + 0.055 * ql + 0.02 * br)))
			if ql >= 2:
				for i in 18: var d := Vector2.from_angle(TAU * i / 18.0 + pv * 0.05); var l2 := (54.0 if i % 2 else 34.0) + 7.0 * sin(pv * 1.3 + i * 2.1); K.ribbon(self, PackedVector2Array([c + d * 134.0, c + d * (134.0 + l2 * 0.4), c + d * (134.0 + l2)]), 0.8, 2.6, 0.3, K.a(K.GILT.lerp(K.EMBER, 0.5), e * 0.5))
			K.sigil(self, c, 112.0, K.a(K.GILT_HI, e), K.a(K.EMBER, e * (0.45 + 0.18 * ql)), 1.6)
			for i in [0, 9, 24, 60][ql]:
				var h := fposmod(i * 0.61803, 1.0); var life := fposmod(pv * (0.16 + 0.12 * h) + i * 0.377, 1.0); var q2 := c + Vector2((fposmod(i * 0.7548, 1.0) - 0.5) * 330.0 + sin(pv * 1.1 + i) * 16.0, 150.0 - 330.0 * life); K.glow(self, q2, 5.0 + 6.0 * h, Color(1.0, 0.55, 0.2, e * 0.85 * sin(life * PI)))
			K.txt(self, "gari", 24, ["Low", "Medium", "High", "Ultra"][ql], Vector2(c.x, c.y + 214), K.a(K.DIM, e), 0.5)
		"render_scale":
			var n: float = lerpf(11.0, 1.0, clampf((float(v.render_scale) - 0.5) / 0.5, 0.0, 1.0)); var R := 118.0 # a sigil sampled at the chosen fineness
			if n <= 1.5: K.glow(self, c, 200.0, Color(1.0, 0.45, 0.12, 0.18 * e)); K.sigil(self, c, R, K.a(K.GILT_HI, e), K.a(K.EMBER, e), 1.7)
			else:
				var m := int(R * 2.0 / n)
				for iy in m: for ix in m:
					var p := Vector2((ix + 0.5) * n - R, (iy + 0.5) * n - R); var u := p / R; var s := 0.0; var hot2 := 0.0; var l := u.length(); s = maxf(s, 1.0 - clampf(absf(l - 0.93) * R / (n * 0.6 + 1.5), 0.0, 1.0)); var tb := 0.07 * R + n * 0.3; if u.y > -0.7 and u.y < 0.72: s = maxf(s, 1.0 - clampf((absf(p.x) - tb * 0.5) / n, 0.0, 1.0))
					if absf(u.y + 0.4) < 0.05 + n * 0.3 / R and absf(u.x) < 0.27: s = 1.0
					var fx := 0.30 + 0.22 * sin((u.y + 0.5) * 2.7); if u.y > -0.52 and u.y < 0.62: hot2 = 1.0 - clampf(absf(absf(u.x) - fx * 0.8) * R / (n * 0.5 + 2.5), 0.0, 1.0)
					if s > 0.05 or hot2 > 0.05: draw_rect(Rect2(c + p - Vector2.ONE * n * 0.5, Vector2.ONE * n), K.a(K.GILT_HI, e * s) if s >= hot2 else K.a(K.EMBER, e * hot2 * 0.8))
			K.txt(self, "gari", 24, "%d x %d" % [roundi(get_window().size.x * float(v.render_scale)), roundi(get_window().size.y * float(v.render_scale))], Vector2(c.x, c.y + 196), K.a(K.DIM, e), 0.5)
		"fullscreen", "vsync", "fps_cap":
			var fs: bool = v.fullscreen or id != "fullscreen"; var m := Rect2(c.x - 190, c.y - 125, 380, 214); K.ribbon(self, _loop(m), 2.0, 2.0, 2.0, K.a(K.GILT, e)); K.rule(self, Vector2(c.x - 60, m.end.y + 34), Vector2(c.x + 60, m.end.y + 34), 2.4, K.a(K.GILT, e), 0.0, 0.0); K.rule(self, Vector2(c.x, m.end.y + 2), Vector2(c.x, m.end.y + 34), 6.0, K.a(K.GILT_LO, e), 0.0, 0.0); var g := m.grow(-6) if fs else Rect2(m.position + Vector2(66, 34), Vector2(236, 134)); draw_rect(g, Color(0.10, 0.07, 0.055, e)); K.glow(self, g.get_center(), g.size.x * 0.42, Color(1.0, 0.42, 0.12, 0.30 * e), 0.6); K.sigil(self, g.get_center(), g.size.y * 0.34, K.a(K.GILT_HI, e))
			if id == "vsync" and not v.vsync: var ty := m.position.y + fposmod(pv * 90.0, m.size.y - 24) + 12; draw_rect(Rect2(m.position.x + 6, ty - 1, m.size.x - 12, 2.0), Color(0.9, 0.85, 0.75, 0.5 * e))
			if id == "fps_cap": K.txt(self, "cz", 25, "%d fps now" % Engine.get_frames_per_second(), Vector2(c.x, c.y + 186), K.a(K.DIM, e), 0.5)
		"master", "music", "sfx", "voice", "ambience":
			var lv := float(v[id]) * (1.0 if id == "master" else float(v.master)); var n := 27
			for i in n: # a ring of blades that breathes with the level
				var an := TAU * i / n - PI * 0.5; var h := 26.0 + 96.0 * lv * (0.35 + 0.65 * absf(sin(pv * (1.7 + (i % 5) * 0.55) + i * 1.9))); var d := Vector2.from_angle(an); K.ribbon(self, PackedVector2Array([c + d * 74.0, c + d * (74.0 + h * 0.5), c + d * (74.0 + h)]), 1.0, 4.0, 0.6, K.a(K.GILT.lerp(K.EMBER, lv * 0.6), e * (0.35 + 0.65 * lv)))
			K.ring(self, c, 66.0, 1.6, K.a(K.GILT, e)); K.txt(self, "cz", 40, str(roundi(float(v[id]) * 100.0)), Vector2(c.x, c.y + 14), K.a(K.BONE, e), 0.5)
		"sens", "pad_sens", "invert_y":
			var sp: float = float(v.sens) if id != "pad_sens" else float(v.pad_sens); var iv := -1.0 if v.invert_y else 1.0; var o := Vector2(sin(pv * 1.5) * 150.0 * clampf(sp * 0.55, 0.05, 1.35), (sin(pv * 1.5) if id == "invert_y" else sin(pv * 3.0) * 0.25) * -70.0 * iv); draw_set_transform(Vector2.ZERO); K.ring(self, c, 170.0, 1.2, K.a(K.GILT_LO, e))
			for i in 24: var d := Vector2.from_angle(TAU * i / 24.0); K.rule(self, c + d * 170.0, c + d * (162.0 if i % 6 else 150.0), 1.4, K.a(K.GILT_LO, e), 0, 0)
			K.glow(self, c + o, 44.0, Color(1.0, 0.45, 0.12, 0.6 * e)); K.disc(self, c + o, 5.0, K.a(K.GILT_HI, e))
			if id == "invert_y": var q := Vector2(c.x + 128, c.y); G._mouse(self, q + Vector2(0, sin(pv * 1.5) * -34.0), 62.0, -1, e)
		_: K.sigil(self, c, 80.0, K.a(K.GILT, e * 0.5), K.a(K.EMBER, e * 0.5), 1.2)
func _loop(r: Rect2) -> PackedVector2Array: var p := G._round(r, 8.0); p.append(p[0]); return p
func _hud_mini(r: Rect2, q: float, e: float) -> void:
	var o := r.position + Vector2(58, 44) * r.size.x / 1920.0; K.disc(self, o + Vector2(42, 36) * q, 42.0 * q, Color(0.05, 0.04, 0.035, e)); K.ring(self, o + Vector2(42, 36) * q, 42.0 * q, 1.2, K.a(K.GILT, e))
	for b: Array in [[8, 18, 320, Color(0.62, 0.06, 0.045)], [34, 11, 264, Color(0.16, 0.33, 0.7)], [52, 11, 275, Color(0.27, 0.52, 0.2)]]: draw_rect(Rect2(o + Vector2(88, b[0]) * q, Vector2(b[2], b[1]) * q), K.a(b[3], e))
	var bl := Vector2(r.position.x + 58 * r.size.x / 1920.0, r.end.y - 44 * r.size.x / 1920.0)
	for b: Array in [[75, -236, 118], [4, -174, 62], [203, -174, 62], [94, -108, 80]]: K.slot(self, Rect2(bl + Vector2(b[0], b[1]) * q, Vector2(b[2], b[2]) * q), e, 0.5)
	var br := Vector2(r.end.x - 58 * r.size.x / 1920.0, r.end.y - 58 * r.size.x / 1920.0); K.txt(self, "cz", maxi(6, int(34 * q)), "1,240", br, K.a(K.BONE, e), 1.0); K.rule(self, br + Vector2(4, 10) * q, br + Vector2(-190, 10) * q, 1.0, K.a(K.GILT, e), 0.0, 0.6)
