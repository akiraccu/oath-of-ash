class_name UiRest extends UiMenu
## Oathflame menu: the world stays visible, a soft shadow on the left carries the text.
var cov := 0.0
func build() -> void:
	speed = 2.6; footer = [["ui:ok", "Select"], ["ui:back", "Leave"]]
	items = [{"id": "level", "label": "Level Up", "on": func() -> void: ui.open(UiLevel.new())}, {"id": "until", "label": "Rest until\u2026", "on": func() -> void: ui.open(UiUntil.new())}, {"id": "leave", "label": "Leave", "on": func() -> void: close()}]
func layout() -> void:
	var s := K.safe(get_viewport_rect().size)
	for i in items.size(): items[i].rect = Rect2(s.position.x + 104, 372 + i * 68, 400, 58)
func ea() -> float: return super.ea() * (1.0 - cov)
func tick(d: float) -> void: cov = move_toward(cov, 0.0 if ui.top() == self else 1.0, d * 6.0)
func shade(e: float) -> void:
	var vp := get_viewport_rect().size; var x := K.safe(vp).position.x + 900.0; draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(x, 0), Vector2(x, vp.y), Vector2(0, vp.y)]), PackedColorArray([Color(0, 0, 0, 0.84 * e), Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, 0.84 * e)]))
func paint() -> void:
	shade(super.ea()); var s := K.safe(get_viewport_rect().size); var x := s.position.x + 110; var e := ea(); header("Oathflame", "誓火", x, 232); K.txt(self, "gari", 25, "The fire remembers what you swore.", Vector2(x, 298), K.a(K.DIM, e)); draw_buttons(34, 1.0, 0.0); draw_footer()
	var y := 372.0 + 3 * 68.0 + 60.0; K.rule(self, Vector2(x, y), Vector2(x + 340, y), 1.2, K.a(K.GILT_LO, e), 0.0, 0.7)
	for i in 3: K.txt(self, "gar", 25, ["Level", "Ash held", "Ash to next level"][i], Vector2(x, y + 46 + i * 38), K.a(K.DIM, e)); K.txt(self, "gar", 26, [str(int(Game.progress.level)), UiHud._grp(int(Game.progress.ash)), UiHud._grp(Game.level_cost())][i], Vector2(x + 330, y + 46 + i * 38), K.a(K.BONE if i != 2 or int(Game.progress.ash) >= Game.level_cost() else Color(0.80, 0.36, 0.28), e), 1.0)
