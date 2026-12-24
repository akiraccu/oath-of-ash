class_name UiMarks extends Control
## Things pinned to the 3D world: lock-on ember, health bars over damaged or locked enemies with the running damage number.
const K := preload("res://ui/kit.gd")
var t := 0.0; var lock_t := 0.0; var _lk: Node3D; var _lp := Vector2.ZERO; var _la := 0.0; var foes := {}
class Foe extends RefCounted:
	var shown := 1.0; var chunk := 1.0; var hold := 0.0; var a := 0.0; var idle := 0.0; var dmg := 0.0; var dt := 99.0; var crit := false; var pop := 0.0; var pos := Vector2.ZERO; var ok := false; var dead := 0.0
func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; Events.enemy_damaged.connect(_hit); Events.world_reset.connect(func() -> void: foes.clear()); Events.lock_on_changed.connect(func(n: Node3D) -> void: lock_t = 0.0; if n: _lk = n)
func _hit(e: Node3D, amount: float, crit: bool) -> void:
	if not is_instance_valid(e) or e == Game.boss or not e is Combatant: return
	var f := _foe(e, amount); f.idle = 0.0; f.hold = 0.7
	if f.dt > 1.7: f.dmg = 0.0; f.crit = false
	f.dmg += amount; f.dt = 0.0; f.crit = f.crit or crit; f.pop = 1.0
func _foe(e: Node3D, back := 0.0) -> Foe:
	if not foes.has(e): var f := Foe.new(); foes[e] = f; var c := e as Combatant; f.shown = clampf((c.hp + back) / maxf(c.max_hp, 1.0), 0.0, 1.0); f.chunk = f.shown
	return foes[e]
func _cam() -> Camera3D: return get_viewport().get_camera_3d()
var hush := false ## the rest menu is open
func _process(dd: float) -> void:
	var d := K.rd(dd); t += d; lock_t += d; var cam := _cam(); var live := not hush and Game.state in [Game.State.PLAYING, Game.State.MENU] and cam != null; var lk: Node3D = Game.cam.lock if live and is_instance_valid(Game.cam) else null; var act := false
	if is_instance_valid(lk): _lk = lk
	else: lk = null
	if lk and cam and not cam.is_position_behind((lk as Combatant).lock_point()): _lp = cam.unproject_position((lk as Combatant).lock_point()); _la = K.to(_la, 1.0, 16.0, d)
	else: _la = K.to(_la, 0.0, 14.0, d)
	if lk and lk != Game.boss and lk is Combatant: _foe(lk).idle = 0.0
	for e: Variant in foes.keys():
		if not is_instance_valid(e): foes.erase(e); continue
		var c := e as Combatant; var f: Foe = foes[e]; f.idle += d; f.dt += d; f.hold -= d; f.pop = maxf(0.0, f.pop - d * 4.0)
		var k := clampf(c.hp / maxf(c.max_hp, 1.0), 0.0, 1.0); f.shown = K.to(f.shown, k, 30.0, d); if f.hold <= 0.0: f.chunk = maxf(f.shown, K.to(f.chunk, f.shown, 5.0, d) - 0.1 * d)
		f.chunk = maxf(f.chunk, f.shown); var hide: bool = not live or f.idle > 5.0 or not c.is_visible_in_tree()
		if c.dead: f.dead += d; hide = hide or f.dead > 1.9
		f.a = move_toward(f.a, 0.0 if hide else 1.0, d * (6.0 if not hide else 2.5))
		if hide and f.a <= 0.0 and f.dt > 1.0: foes.erase(e); continue
		var w := _head(c); f.ok = cam != null and not cam.is_position_behind(w) and cam.global_position.distance_to(w) < 45.0
		if f.ok: f.pos = cam.unproject_position(w)
		act = true
	if act or _la > 0.004 or _was: queue_redraw()
	_was = act or _la > 0.004
var _was := false
func _head(c: Combatant) -> Vector3:
	if c.dead and c.rig == null: return c.global_position + Vector3.UP * 1.9
	var h := c.global_position + Vector3.UP * maxf(1.75, c.hurt_radius * 1.62)
	if c.rig and c.rig.ready_ok: var b := c.rig.bone_pos(&"Head"); if b.distance_to(c.global_position) < 6.0 and b != Vector3.ZERO: h = Vector3(b.x, maxf(b.y, c.global_position.y + 0.6), b.z) + Vector3.UP * 0.12
	return h + Vector3.UP * 0.30
func _draw() -> void:
	for f: Foe in foes.values():
		if not f.ok or f.a <= 0.0: continue
		var w := 124.0; var h := 7.0; var p: Vector2 = (f.pos - Vector2(w * 0.5, h)).round(); var al: float = f.a
		K.band(self, Rect2(p - Vector2(22, 12), Vector2(w + 44, h + 24)), Color(0, 0, 0, 0.55 * al)); var bg := PackedVector2Array([p + Vector2(-2, 0), p + Vector2(w, 0), p + Vector2(w + 5, h * 0.5), p + Vector2(w, h), p + Vector2(-2, h), p + Vector2(-6, h * 0.5)]); K.shape(self, bg, Color(0.03, 0.02, 0.018, 0.85 * al))
		if f.chunk > f.shown + 0.001: draw_rect(Rect2(p.x + w * f.shown, p.y + 1, w * (f.chunk - f.shown), h - 2), K.a(Color(1.0, 0.90, 0.72).lerp(Color(0.80, 0.43, 0.18), K.ss(0.05, 0.45, 0.7 - f.hold)), al))
		if f.shown > 0.001: draw_polygon(PackedVector2Array([p + Vector2(0, 1), p + Vector2(w * f.shown, 1), p + Vector2(w * f.shown, h - 1), p + Vector2(0, h - 1)]), PackedColorArray([Color(0.74, 0.09, 0.06, al), Color(0.74, 0.09, 0.06, al), Color(0.32, 0.02, 0.02, al), Color(0.32, 0.02, 0.02, al)]))
		bg.append(bg[0]); K.ribbon(self, bg, 1.1, 1.1, 1.1, K.a(K.GILT, 0.7 * al))
		if f.dt < 1.9 and Settings.v.damage_numbers:
			var da: float = al * (1.0 - K.ss(1.35, 1.9, f.dt)); var sz: float = (38.0 if f.crit else 27.0) * (1.0 + 0.32 * f.pop * f.pop); var c := K.BONE.lerp(Color.WHITE, f.pop)
			if f.crit: c = Color(1.0, 0.76, 0.32).lerp(Color.WHITE, f.pop * 0.7); K.glow(self, p + Vector2(w - 24, -20), 74.0, Color(1.0, 0.42, 0.10, 0.42 * da), 0.55)
			var q: Vector2 = p + Vector2(w + 2, -8); K.mtxt(self, "czbM" if f.crit else "czM", sz, str(roundi(f.dmg)), q + Vector2(0, 1.5), Color(0, 0, 0, 0.85 * da), 1.0, 0.0, 1.0, 9); K.mtxt(self, "czbM" if f.crit else "czM", sz, str(roundi(f.dmg)), q, K.a(c, da), 1.0)
	if _la > 0.004: # lock-on ember
		var k := K.out3(lock_t / 0.28); var pul := 0.5 + 0.5 * sin(t * 4.2); K.glow(self, _lp, 26.0 + 3.0 * pul, Color(0, 0, 0, 0.35 * _la)); K.glow(self, _lp, 17.0 + 3.0 * pul, Color(1.0, 0.46, 0.13, 0.75 * _la)); K.disc(self, _lp, 3.7, Color(1.0, 0.95, 0.84, _la))
		var r := lerpf(30.0, 11.5, k)
		for i in 4: K.ribbon(self, K.arc(_lp, r, PI * 0.5 * i + 0.42 + (1.0 - k) * 1.6, PI * 0.5 * (i + 1) - 0.42 + (1.0 - k) * 1.6, 8), 0.6, 1.7, 0.6, Color(1.0, 0.86, 0.62, 0.9 * _la * k))
