class_name UiHud extends Control
## Status bars, equipment cross, ash counter. Polls Game.player, wakes on events, sleeps in peace.
const K := preload("res://ui/kit.gd")
const PEACE := 8.0
class Meter extends RefCounted:
	const PRE := 14.0 ## runs on under the crest, so that no gap shows between them
	var max_v := 0.0; var v := 0.0; var shown := 0.0; var chunk := 0.0; var hold := 0.0; var ln := 0.0; var h := 14.0; var y := 0.0; var per := 3.0; var node: ColorRect; var mat: ShaderMaterial; var flash := 0.0; var ghost := 0.0; var up := 9.0
	func setup(parent: Control, yy: float, hh: float, p: float, lo: Color, hi: Color) -> void:
		y = yy; h = hh; per = p; node = ColorRect.new(); node.mouse_filter = Control.MOUSE_FILTER_IGNORE; mat = ShaderMaterial.new(); mat.shader = preload("res://ui/bar.gdshader"); node.material = mat; parent.add_child(node); node.position = Vector2(-PRE, y); mat.set_shader_parameter("pre", PRE); mat.set_shader_parameter("noise", UiKit.tex("noise")); mat.set_shader_parameter("lo", lo); mat.set_shader_parameter("hi", hi); mat.set_shader_parameter("tip_r", 0.62)
	func snap(nv: float, nm: float) -> void: max_v = nm; v = nv; shown = maxf(nv, 0.0); chunk = shown; ln = minf(nm * per, 900.0)
	## true when the frame has to be redrawn (length changed)
	func feed(nv: float, nm: float, d: float) -> bool:
		if max_v <= 0.0: snap(nv, nm)
		if v - nv > nm * 0.018: hold = 0.8
		v = nv; max_v = nm; var tv := maxf(nv, 0.0); shown = UiKit.to(shown, tv, 34.0 if tv < shown else up, d)
		hold -= d
		if chunk < shown: chunk = shown
		elif hold <= 0.0: chunk = maxf(shown, UiKit.to(chunk, shown, 4.5, d) - max_v * 0.10 * d)
		flash = maxf(0.0, flash - d * 1.9); var tl := minf(nm * per, 900.0); var moved := absf(tl - ln) > 0.3; ln = UiKit.to(ln, tl, 5.0, d) if moved else tl
		node.size = Vector2(ln + PRE, h); mat.set_shader_parameter("cool", clampf(0.8 - hold, 0.0, 1.0)); mat.set_shader_parameter("px", node.size); mat.set_shader_parameter("fill", shown / max_v); mat.set_shader_parameter("chunk", chunk / max_v); mat.set_shader_parameter("ghost", clampf(ghost / max_v, 0.0, 1.0)); mat.set_shader_parameter("flash", flash * (0.5 + 0.5 * cos(flash * TAU * 3.0)) if flash > 0.0 else 0.0); return moved
var hp := Meter.new(); var fp := Meter.new(); var sp := Meter.new(); var bars: Control; var crest: Control; var cross: Control; var purse: Control
var need := PEACE; var vis := 0.0; var force := -1; var hush := false; var t := 0.0; var _low := 0.0; var _ghosting := false
# cross
var weapon := ""; var prev_weapon := ""; var swap_t := 1.0; var name_t := 99.0; var flasks := -1; var flask_k := 0.0; var owned_n := 0
# ash
var ash_shown := 0.0; var ash_target := 0; var delta := 0; var delta_t := 99.0; var ash_k := 0.0; var _ash_drawn := -1

func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE
	bars = _layer(_draw_bars); cross = _layer(_draw_cross); purse = _layer(_draw_purse)
	hp.setup(bars, 8.0, 18.0, 3.2, Color(0.20, 0.010, 0.010), Color(0.54, 0.042, 0.034)); fp.setup(bars, 34.0, 11.0, 4.4, Color(0.025, 0.055, 0.15), Color(0.14, 0.27, 0.56)); sp.setup(bars, 52.0, 11.0, 2.75, Color(0.035, 0.10, 0.03), Color(0.23, 0.43, 0.17)); sp.up = 26.0; fp.up = 14.0; crest = Control.new(); crest.mouse_filter = MOUSE_FILTER_IGNORE; bars.add_child(crest); crest.draw.connect(_draw_crest)
	for e: Array in [[fp, Color(0.62, 0.74, 0.95), Color(0.24, 0.31, 0.50)], [sp, Color(0.80, 0.88, 0.60), Color(0.34, 0.40, 0.21)]]: e[0].mat.set_shader_parameter("loss_hot", e[1]); e[0].mat.set_shader_parameter("loss_cold", e[2]) # spent, not lost: quieter than a wound
	Events.player_damaged.connect(func(_a: float) -> void: wake()); Events.enemy_damaged.connect(func(_e: Node3D, _a: float, _c: bool) -> void: wake()); Events.lock_on_changed.connect(func(_n: Node3D) -> void: wake()); Events.enemy_alerted.connect(func(_e: Node3D) -> void: wake()); Events.boss_started.connect(func(_e: Node3D) -> void: wake())
	Events.weapon_changed.connect(_on_weapon); Events.weapon_acquired.connect(func(i: StringName) -> void: _new = String(i); _new_t = Time.get_ticks_msec(); if weapon == _new: name_t = 99.0; wake()); Events.ash_changed.connect(_on_ash); Events.player_spawned.connect(func(_p: Node3D) -> void: snap()); Events.player_respawned.connect(snap)
	ash_target = int(Game.progress.ash); ash_shown = ash_target; modulate.a = 0.0; Settings.changed.connect(_scale); _scale(); get_viewport().size_changed.connect(_scale)
func _layer(f: Callable) -> Control: var c := Control.new(); c.mouse_filter = MOUSE_FILTER_IGNORE; add_child(c); c.draw.connect(f); return c
func _scale() -> void:
	var s: float = clampf(float(Settings.v.hud_scale), 0.6, 1.6); var vp := get_viewport_rect().size; scale = Vector2.ONE * s; set_anchors_preset(PRESET_TOP_LEFT); size = vp / s; var r := K.safe(vp); var m := 58.0
	bars.position = Vector2((r.position.x + m) / s + 88.0, 34.0 / s + 10.0); cross.position = Vector2((r.position.x + m) / s + 134.0, (vp.y - 44.0) / s - 236.0); purse.position = Vector2((r.end.x - m) / s, (vp.y - 58.0) / s)
	for c: Control in [bars, crest, cross, purse]: c.queue_redraw()
func wake(t2 := 0.0) -> void: need = minf(need, -t2)
func snap() -> void:
	var p := Game.player
	if is_instance_valid(p): hp.snap(p.hp, p.max_hp); fp.snap(p.fp, p.max_fp); sp.snap(p.sp, p.max_st); bars.queue_redraw()
	wake()
var _new := ""; var _new_t := -9999 ## the card of a find already says its name
func _on_weapon(id: StringName) -> void:
	if String(id) == weapon: return
	prev_weapon = weapon; weapon = String(id); swap_t = 0.0 if prev_weapon != "" else 1.0; name_t = 0.0 if prev_weapon != "" and not (weapon == _new and Time.get_ticks_msec() - _new_t < 6000) else 99.0; wake()
func _on_ash(total: int, dl: int) -> void:
	if dl == 0: ash_target = total; delta = 0; delta_t = 99.0; wake(); return
	if delta_t < 1.3 and signi(delta) == signi(dl): delta += dl
	else: delta = dl; ash_shown = ash_target
	ash_target = total; delta_t = 0.0; ash_k = 1.0; wake(1.5)
func _process(dd: float) -> void:
	var d := K.rd(dd); t += d; var p := Game.player; var live := is_instance_valid(p) and Game.state == Game.State.PLAYING; need += d
	if is_instance_valid(p):
		var busy: bool = p.hp < p.max_hp * 0.5 or p.sp < p.max_st - 1.0 or p.drinking >= 0.0 or p.swapping >= 0.0 or (is_instance_valid(Game.cam) and Game.cam.lock != null)
		if busy: wake()
		if sp.max_v > 0.0 and p.sp <= 0.5 and sp.v > 0.5: sp.flash = 1.0
		var heal: float = float(p.get("_heal_left")) if p.get("_heal_left") != null else 0.0
		hp.ghost = minf(p.max_hp, p.hp + heal) if heal > 0.0 else (minf(p.max_hp, p.hp + 48.0 + 0.1 * p.max_hp) if p.drinking >= 0.0 and p.drinking < 0.72 else 0.0)
		var moved := hp.feed(p.hp, p.max_hp, d); moved = fp.feed(p.fp, p.max_fp, d) or moved; moved = sp.feed(p.sp, p.max_st, d) or moved
		var low := 1.0 if p.hp < p.max_hp * 0.28 and not p.dead else 0.0; _low = K.to(_low, low, 4.0, d)
		if moved or sp.flash > 0.0: bars.queue_redraw()
		if _low > 0.01: crest.queue_redraw()
		for m: Meter in [hp, fp, sp]: m.mat.set_shader_parameter("t", t)
		if weapon != p.weapon: _on_weapon(StringName(p.weapon))
		if flasks != p.flasks: flask_k = 1.0 if flasks >= 0 else 0.0; flasks = p.flasks; cross.queue_redraw()
		if owned_n != p.owned.size(): owned_n = p.owned.size(); cross.queue_redraw()
	var want := 0.0
	if force == 1: want = 1.0
	elif force == 0: want = 0.0
	elif hush: want = 0.0 # the rest menu is open, but the state is still PLAYING
	elif live and need < PEACE: want = 1.0
	vis = move_toward(vis, want, d * (6.5 if want > vis else (3.2 if not live or hush else 0.75))); modulate.a = smoothstep(0.0, 1.0, vis); visible = vis > 0.001
	if not visible: return
	if swap_t < 1.0 or name_t < 4.0 or flask_k > 0.0: swap_t = minf(1.0, swap_t + d / 0.28); name_t += d; flask_k = maxf(0.0, flask_k - d * 2.4); cross.queue_redraw()
	delta_t += d; ash_k = maxf(0.0, ash_k - d * 1.6)
	if delta_t > 0.75: ash_shown = K.to(ash_shown, ash_target, 7.0, d) if absf(ash_shown - ash_target) > 0.6 else float(ash_target)
	var av := int(round(ash_shown)) # same rounding as the text, or the last step is never drawn
	if av != _ash_drawn or delta_t < 3.0 or ash_k > 0.0: _ash_drawn = av; purse.queue_redraw()

# ---------- drawing ----------
func _draw_bars() -> void:
	var c := bars; var o := Vector2(-46.0, 36.0) # crest centre
	K.glow(c, o, 74.0, Color(0, 0, 0, 0.55)); K.band(c, Rect2(-70, -26, maxf(hp.ln, sp.ln) + 190.0, 124.0), Color(0, 0, 0, 0.34))
	for m: Meter in [hp, fp, sp]:
		var y0 := m.y - 2.0; var y1 := m.y + m.h + 2.0; var tip := m.h * 0.62; var x1 := m.ln; var g := K.a(K.GILT, 0.88); var ym := (y0 + y1) * 0.5
		if m == sp and m.flash > 0.0: g = g.lerp(Color(1.0, 0.30, 0.16), 0.5 + 0.5 * cos(m.flash * TAU * 3.0))
		var top := PackedVector2Array([Vector2(-14, y0), Vector2(x1 * 0.5, y0), Vector2(x1 - tip + 0.7, y0), Vector2(x1 + 3.2, ym)]); var bot := PackedVector2Array([Vector2(-14, y1), Vector2(x1 * 0.5, y1), Vector2(x1 - tip + 0.7, y1), Vector2(x1 + 3.2, ym)])
		K.ribbon(c, top, 1.3, 1.5, 1.7, g); K.ribbon(c, bot, 1.3, 1.5, 1.7, K.a(g, 0.72)); K.diamond(c, Vector2(x1 + 9.0, ym), 4.6 if m == hp else 3.2, g)
func _draw_crest() -> void:
	var c := crest; var o := Vector2(-46.0, 36.0)
	if _low > 0.01: K.glow(c, o, 62.0, Color(0.95, 0.16, 0.06, _low * (0.34 + 0.26 * sin(t * 5.2))))
	var ic := K.icon("crest")
	if ic: c.draw_texture_rect(ic, Rect2(o - Vector2(48, 48), Vector2(96, 96)), false, Color(1, 1, 1, 1))
	else:
		K.disc(c, o, 42.0, Color(0.045, 0.036, 0.032, 0.95)); K.ring(c, o, 42.0, 2.4, K.GILT); K.ring(c, o, 37.0, 1.0, K.a(K.GILT_LO, 0.9)); K.sigil(c, o, 33.0, K.GILT_HI)
func _draw_cross() -> void:
	var c := cross; var main := Rect2(-59, 0, 118, 118); var fl := Rect2(-40, 128, 80, 80); K.glow(c, Vector2(0, 104), 190.0, Color(0, 0, 0, 0.42))
	var o: Array = ["ls", "gs", "kt"].filter(func(x: String) -> bool: return Game.progress.weapons.has(x)); var i := o.find(weapon); var side: Array = ["", ""]
	if o.size() > 1: side[1] = o[(i + 1) % o.size()]
	if o.size() > 2: side[0] = o[posmod(i - 1, o.size())]
	for s in 2:
		var r := Rect2(-59 - 10 - 62 if s == 0 else 59 + 10, 62, 62, 62); K.slot(c, r, 0.9 if side[s] else 0.5)
		if side[s]: _icon(c, side[s], r.grow(-4), 0.72 * K.ss(0.2, 1.0, swap_t))
	K.slot(c, main, 1.0, 1.0); var e := K.out3(swap_t)
	if swap_t < 1.0: _icon(c, prev_weapon, main.grow(-5), 1.0 - e, Vector2(-26 * e, 0))
	_icon(c, weapon, main.grow(-5), e, Vector2(26 * (1.0 - e), 0))
	K.slot(c, fl, 1.0, 0.4 if flasks > 0 else 0.0); var tx := K.icon("flask"); var g := 1.0 + 0.16 * sin(flask_k * PI)
	if flasks > 0: K.glow(c, fl.get_center() + Vector2(0, 8), 42.0, Color(1.0, 0.36, 0.07, 0.30 + 0.5 * flask_k))
	if tx: var q := fl.grow(-7); q = Rect2(q.get_center() - q.size * 0.5 * g, q.size * g); c.draw_texture_rect(tx, q, false, Color.WHITE if flasks > 0 else Color(0.20, 0.19, 0.19, 0.85))
	var np := fl.end + Vector2(9, -5); K.txt(c, "czb", 30, str(maxi(flasks, 0)), np, K.BONE if flasks > 0 else Color(0.62, 0.20, 0.14), 0.0, 0, 1.0)
	if name_t < 4.0 and Arsenal.W.has(weapon):
		var al := K.ss(0.0, 0.35, name_t) * (1.0 - K.ss(3.0, 4.0, name_t)); var W: Dictionary = Arsenal.W[weapon]; var x := 86.0 - 10.0 * (1.0 - K.out3(name_t / 0.5)); K.band(c, Rect2(x - 90, -12, K.tw("cz", 27, W.name) + 200, 92), Color(0, 0, 0, 0.55 * al))
		K.txt(c, "jp", 17, W.jp, Vector2(x, 14), K.a(K.GILT, al * 0.95), 0.0, 3, 0.6); K.txt(c, "cz", 27, W.name, Vector2(x, 44), K.a(K.BONE, al), 0.0, 1, 0.7); K.rule(c, Vector2(x, 55), Vector2(x + (K.tw("cz", 27, W.name) + 40) * K.out3(name_t / 0.7), 55), 1.5, K.a(K.GILT, al * 0.9), 0.0, 0.7)
func _icon(c: Control, id: String, r: Rect2, al: float, off := Vector2.ZERO) -> void:
	var tx := K.icon(id)
	if tx == null or al <= 0.0: return
	c.draw_texture_rect(tx, Rect2(r.position + off + Vector2(2, 3), r.size), false, Color(0, 0, 0, 0.6 * al)); c.draw_texture_rect(tx, Rect2(r.position + off, r.size), false, Color(1, 1, 1, al))
func _draw_purse() -> void:
	var c := purse; var s := _grp(int(round(ash_shown))); var w := maxf(K.tw("cz", 34, s), 60.0); var x0 := -w - 62.0
	K.band(c, Rect2(x0 - 100, -54, w + 230, 82), Color(0, 0, 0, 0.62)); var g := K.a(K.GILT, 0.9)
	K.rule(c, Vector2(4, 10), Vector2(x0 - 46, 10), 1.6, g, 0.0, 0.6); K.diamond(c, Vector2(9, 10), 4.0, g)
	var ic := Vector2(x0 + 22, -13); K.glow(c, ic, 34.0 + 12.0 * ash_k, Color(1.0, 0.40, 0.10, 0.28 + 0.45 * ash_k)); var tx := K.icon("ash")
	if tx: c.draw_texture_rect(tx, Rect2(ic - Vector2(23, 23), Vector2(46, 46)), false)
	else: K.sigil(c, ic, 17.0, K.GILT_HI)
	K.txt(c, "cz", 34, s, Vector2(0, 0), K.BONE.lerp(K.HOT, ash_k * 0.7), 1.0, 0, 0.6)
	if delta_t < 2.4 and delta != 0:
		var al := K.ss(0.0, 0.18, delta_t) * (1.0 - K.ss(0.75, 1.35, delta_t)); var y := -44.0 - 8.0 * K.out3(delta_t / 0.4) + 22.0 * K.ss(0.75, 1.3, delta_t)
		K.txt(c, "cz", 25, ("+" if delta > 0 else "\u2212") + _grp(absi(delta)), Vector2(0, y), K.a(K.HOT if delta > 0 else Color(0.80, 0.42, 0.32), al), 1.0, 0, 0.8)
static func _grp(n: int) -> String:
	var s := str(absi(n)); var o := ""
	for i in s.length(): o += s[i]; if (s.length() - 1 - i) % 3 == 0 and i < s.length() - 1: o += ","
	return ("\u2212" if n < 0 else "") + o
