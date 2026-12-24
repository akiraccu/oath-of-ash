class_name UiUntil extends UiMenu
## "Rest until..." - the sky does not care. Fades, wakes the dead again, restores the knight.
const T := {"dusk": ["Dusk", "The dusk never left.", "黄昏は、まだ去っていなかった。"], "bell": ["The bell tolls", "The bell did not toll.", "鐘は、鳴らなかった。"], "dawn": ["Dawn", "No dawn came.", "夜明けは、来なかった。"]}
var busy := false
func build() -> void:
	speed = 5.0; items = []
	for id: String in ["dusk", "bell", "dawn"]: items.append({"id": id, "label": T[id][0], "on": _go.bind(id)})
	items.append({"id": "back", "label": "Back", "on": func() -> void: close()})
func layout() -> void:
	var s := K.safe(get_viewport_rect().size)
	for i in items.size(): items[i].rect = Rect2(s.position.x + 104, 372 + i * 64, 400, 55)
func back() -> void: if not busy: super()
func nav(v: Vector2i) -> void: if not busy: super(v)
func accept() -> void: if not busy: super()
func click(p: Vector2) -> void: if not busy: super(p)
var hide_k := 0.0
func ea() -> float: return super.ea() * (1.0 - hide_k)
func tick(d: float) -> void: hide_k = move_toward(hide_k, 1.0 if busy else 0.0, d * 2.2)
func _go(id: String) -> void:
	busy = true; Events.fade.emit(1.0, 1.1, Color.BLACK); var tr := get_tree(); await tr.create_timer(1.5, true, false, true).timeout; Events.subtitle.emit("", T[id][1], T[id][2], 2.6); Events.world_reset.emit()
	if is_instance_valid(Game.player): Game.player.apply_stats(true)
	Game.save(); await tr.create_timer(2.9, true, false, true).timeout; Events.fade.emit(0.0, 1.4, Color.BLACK); await tr.create_timer(0.7, true, false, true).timeout; busy = false; if is_inside_tree(): close()
func paint() -> void: var s := K.safe(get_viewport_rect().size); header("Rest until\u2026", "時を待つ", s.position.x + 110, 232); draw_buttons(32, 1.0, 0.0); draw_footer()
