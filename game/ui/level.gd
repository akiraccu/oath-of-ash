class_name UiLevel extends UiMenu
## Level up: spend ash on four attributes; every effect is shown before it is paid for. Numbers come from Player.apply_stats itself.
const ST := [["vigor", "Vigor", "生命力", "The wounds a body can carry before it yields."], ["endurance", "Endurance", "持久力", "Breath for blade, shield and flight. Steadies the stance."], ["strength", "Strength", "筋力", "The weight behind every blow."], ["focus", "Focus", "集中力", "The still mind that kindles weapon arts."]]
const OUT := [["hp", "Health"], ["st", "Stamina"], ["poise", "Poise"], ["fp", "Focus points"], ["atk", "Attack"]]
var add := {"vigor": 0, "endurance": 0, "strength": 0, "focus": 0}; var flash := 0.0; var deny := 0.0; var was := {}; var now := {}
## Derived values for a stat block. Uses the live player so the formulas exist only once; falls back to the documented ones.
static func probe(st: Dictionary) -> Dictionary:
	var p := Game.player; var w: Dictionary = Arsenal.W[Game.progress.equipped]
	if not is_instance_valid(p): return {"hp": 100.0 + 14.0 * int(st.vigor), "st": 100.0 + 8.0 * int(st.endurance), "fp": 60.0 + 10.0 * int(st.focus), "poise": 24.0 + 2.0 * int(st.endurance), "atk": float(w.dmg) * (1.0 + 0.09 * int(st.strength))}
	var keep: Dictionary = Game.progress.stats; var o := [p.max_hp, p.max_st, p.max_fp, p.max_poise]; Events.set_block_signals(true); Game.progress.stats = st; p.apply_stats(false); var r := {"hp": p.max_hp, "st": p.max_st, "fp": p.max_fp, "poise": p.max_poise, "atk": float(w.dmg) * p.damage_scale()}
	Game.progress.stats = keep; p.max_hp = o[0]; p.max_st = o[1]; p.max_fp = o[2]; p.max_poise = o[3]; Events.set_block_signals(false); return r
static func cost_at(l: int) -> int: var k: int = int(Game.progress.level); Game.progress.level = l; var c := Game.level_cost(); Game.progress.level = k; return c
func count() -> int: return int(add.vigor) + int(add.endurance) + int(add.strength) + int(add.focus)
func cost(n := -1) -> int:
	var c := 0
	for i in (count() if n < 0 else n): c += cost_at(int(Game.progress.level) + i)
	return c
func build() -> void:
	footer = [["ui:left ui:right", "Change"], ["ui:ok", "Confirm"], ["ui:back", "Back"]]; items = []
	for s: Array in ST: items.append({"id": s[0], "label": s[1], "kind": "stat"})
	items.append({"id": "ok", "label": "Strengthen", "off": true, "on": commit}); _calc()
func layout() -> void:
	var s := K.safe(get_viewport_rect().size)
	for i in 4: items[i].rect = Rect2(s.position.x + 104, 430 + i * 74, 760, 66)
	items[4].rect = Rect2(s.position.x + 104, 430 + 4 * 74 + 22, 760, 60)
func _calc() -> void:
	was = probe(Game.progress.stats); var n: Dictionary = Game.progress.stats.duplicate()
	for k: String in add: n[k] = int(n[k]) + int(add[k])
	now = probe(n); items[4].off = count() == 0
func adjust(s: int) -> void:
	var id: String = cur().get("id", "")
	if not add.has(id): return
	if s < 0:
		if add[id] > 0: add[id] -= 1; K.snd("menu_move", 0.0, 0.9)
	elif cost(count() + 1) <= int(Game.progress.ash): add[id] += 1; K.snd("menu_move", 0.0, 1.15); press = 1.0
	else: deny = 1.0; K.snd("ui_deny" if Sfx.has("ui_deny") else "menu_back")
	_calc()
func accept() -> void:
	if cur().get("kind", "") == "stat":
		if count() > 0: select(4)
		else: adjust(1)
	else: super()
func click(p: Vector2) -> void:
	var i := at_mouse(p)
	if i >= 0 and i < 4: select(i, true); var r: Rect2 = items[i].rect; adjust(-1 if p.x > r.end.x - 190 and p.x < r.end.x - 95 else 1)
	else: super(p)
func commit() -> void:
	var c := cost(); var n := count()
	if n == 0 or c > int(Game.progress.ash): return
	for k: String in add: Game.progress.stats[k] = int(Game.progress.stats[k]) + int(add[k]); add[k] = 0
	Game.progress.level = int(Game.progress.level) + n; Game.add_ash(-c); if is_instance_valid(Game.player): Game.player.apply_stats(true)
	Game.save(); flash = 1.0; K.snd("level_up"); _calc(); select(0, true)
func tick(d: float) -> void: flash = maxf(0.0, flash - d * 0.8); deny = maxf(0.0, deny - d * 2.5)
func _arrow(x: float, y: float, e: float) -> void: K.rule(self, Vector2(x - 13, y), Vector2(x + 8, y), 1.5, K.a(K.GILT, e), 0.5, 0.0); K.shape(self, PackedVector2Array([Vector2(x + 13, y), Vector2(x + 5, y - 5), Vector2(x + 5, y + 5)]), K.a(K.GILT, e))
func _dusk(x0: float, x1: float, vp: Vector2, e: float) -> void: ## the fire burns right behind the figures: the page brings its own shadow, and one under the footer
	var q := func(l: float, r: float, y0: float, y1: float, c: Array) -> void: draw_polygon(PackedVector2Array([Vector2(l, y0), Vector2(r, y0), Vector2(r, y1), Vector2(l, y1)]), PackedColorArray(c.map(func(v: float) -> Color: return Color(0.012, 0.010, 0.012, v * e))))
	q.call(0.0, x0, 0.0, vp.y, [0.72, 0.66, 0.66, 0.72]); q.call(x0, x1, 0.0, vp.y, [0.66, 0.0, 0.0, 0.66]); q.call(0.0, vp.x, vp.y - 190.0, vp.y, [0.0, 0.0, 0.7, 0.7])
func paint() -> void:
	var vp := get_viewport_rect().size; var s := K.safe(vp); var e := ea(); var x := s.position.x + 110; _dusk(x + 700.0, x + 1010.0, vp, e); header("Level Up", "力を得る", x, 232); var L := int(Game.progress.level); var n := count(); var c := cost(); var have := int(Game.progress.ash); var nx := cost(n + 1) - c
	K.txt(self, "gar", 27, "Level", Vector2(x, 306), K.a(K.DIM, e)); K.txt(self, "cz", 32, str(L), Vector2(x + 128, 307), K.a(K.BONE, e), 0.5); if n: _arrow(x + 180, 297, e); K.txt(self, "cz", 34, str(L + n), Vector2(x + 232, 307), K.a(K.HOT, e), 0.5)
	K.txt(self, "gar", 27, "Ash held", Vector2(x + 330, 306), K.a(K.DIM, e)); K.txt(self, "cz", 28, UiHud._grp(have - c), Vector2(x + 620, 307), K.a(K.BONE, e), 1.0); K.txt(self, "gar", 27, "Next level", Vector2(x + 330, 348), K.a(K.DIM, e)); K.txt(self, "cz", 28, UiHud._grp(nx), Vector2(x + 620 + sin(deny * 30.0) * deny * 6.0, 349), K.a(K.BONE if have - c >= nx else Color(0.86, 0.34, 0.26), e), 1.0); K.rule(self, Vector2(x, 386), Vector2(x + 760, 386), 1.2, K.a(K.GILT_LO, e), 0.0, 0.4); highlight()
	for i in 4:
		var r: Rect2 = items[i].rect; var on := i == sel; var y := r.get_center().y + 10; var id: String = ST[i][0]; var base := 10 + int(Game.progress.stats[id]); var ad: int = add[id]; var col := K.GILT_HI if on else K.BONE.darkened(0.12)
		if on: K.diamond(self, Vector2(r.position.x + 12, r.get_center().y), 4.4 * K.out3(hot), K.a(K.GILT_HI, e))
		K.txt(self, "cz", 29, ST[i][1], Vector2(r.position.x + 28, y), K.a(col, e), 0.0, 1); K.txt(self, "jp", 17, ST[i][2], Vector2(r.position.x + 226, y - 2), K.a(K.GILT, e * 0.8), 0.0, 3); K.txt(self, "cz", 29, str(base), Vector2(r.end.x - 300, y), K.a(K.BONE, e), 0.5)
		if ad: _arrow(r.end.x - 238, r.get_center().y, e)
		var cx := r.end.x - 95.0; K.txt(self, "cz", 31, str(base + ad), Vector2(cx, y), K.a(K.HOT if ad else col, e), 0.5)
		for q: float in [-1.0, 1.0]: var p := Vector2(cx + q * 52.0, r.get_center().y); var can := (ad > 0) if q < 0 else (have - c >= nx); K.shape(self, PackedVector2Array([p + Vector2(q * 7, 0), p + Vector2(-q * 4, -8), p + Vector2(-q * 4, 8)]), K.a(K.GILT_HI if on and can else K.GILT_LO, e * (1.0 if can else 0.4)))
	var ok := items[4]; var rr: Rect2 = ok.rect; K.txt(self, "cz", 30, "Strengthen" if n == 0 else "Strengthen     %s ash" % UiHud._grp(c), Vector2(rr.get_center().x, rr.get_center().y + 10), K.a(K.FAINT if ok.off else (K.GILT_HI if sel == 4 else K.BONE.darkened(0.1)), e), 0.5, 2)
	if sel < 4: K.txt(self, "gari", 26, ST[sel][3], Vector2(x, vp.y - 116), K.a(K.BONE.darkened(0.12), e * K.out3(hot)))
	var pr := Rect2(s.end.x - 110 - 620, 404, 620, 420); pr.position.x += 24.0 * (1.0 - K.out3(a)); K.panel(self, pr, e); K.frame(self, pr, e); K.txt(self, "cz", 20, "THE OATHBOUND", Vector2(pr.get_center().x, pr.position.y + 56), K.a(K.GILT, e), 0.5, 5); K.divider(self, Vector2(pr.get_center().x, pr.position.y + 82), 190, K.a(K.GILT, e), t / 0.7, false)
	if flash > 0.0: K.glow(self, pr.get_center(), 420.0, Color(1.0, 0.50, 0.15, 0.40 * flash * flash * e), 0.7)
	for i in OUT.size():
		var y := pr.position.y + 142 + i * 55; var q := roundi(was[OUT[i][0]]); var z := roundi(now[OUT[i][0]]); K.txt(self, "gar", 28, OUT[i][1], Vector2(pr.position.x + 60, y), K.a(K.DIM.lightened(0.1), e)); K.txt(self, "cz", 28, str(q), Vector2(pr.end.x - 250, y), K.a(K.BONE, e), 0.5); _arrow(pr.end.x - 172, y - 9, e * (1.0 if z != q else 0.3)); K.txt(self, "cz", 29, str(z), Vector2(pr.end.x - 95, y), K.a(K.HOT if z != q else K.BONE, e), 0.5); K.rule(self, Vector2(pr.position.x + 60, y + 16), Vector2(pr.end.x - 56, y + 16), 1.0, K.a(K.GILT_LO, e * 0.5), 0.0, 0.4)
	draw_footer()
