class_name WarmText extends Control
## Under the loading screen: writes every spoken line and every place name once, almost invisible, with the same fonts, sizes and halos as the interface (ui/cine.gd Subs, ui/notes.gd).
## The first sight of a kanji costs a millisecond or two, a new line of speech cost 20 to 50 ms in the middle of a cut.
var todo: Array = []; var now: Array = []
static func run(host: Node) -> void:
	if DisplayServer.get_name() == "headless": return
	var c := CanvasLayer.new(); c.layer = 2; host.add_child(c); var w := WarmText.new(); w.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); w.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.add_child(w); w.collect(); await w.go(); c.queue_free()
func collect() -> void:
	for id: String in Voice.lines:
		var l: Dictionary = Voice.lines[id]; todo.append(["cz", 19, String(l.get("speaker", "")).to_upper(), 3, 1.0]); todo.append(["gar", UiCine.Subs.E, String(l.get("en", "")), 0, 1.0]); todo.append(["jp", UiCine.Subs.J, String(l.get("jp", "")), 1, 1.25])
		if id.begins_with("b"): todo.append(["gar", UiCine.Subs.FE, String(l.get("en", "")), 0, 1.0]); todo.append(["jp", UiCine.Subs.FJ, String(l.get("jp", "")), 1, 1.25])
	for a: Array in World.TITLES.values(): todo.append(["jpbM", 29, a[0], 0, -1.0]); todo.append(["czM", 66, a[1], 0, -1.0])
	for s: String in ["0123456789", "VALZEIN, THE ASHEN SERAPH", "Valzein, the Ashen Seraph"]: todo.append(["czM", 34, s, 0, -1.0]); todo.append(["cz", 34, s, 0, 0.6]); todo.append(["czb", 30, s, 0, 1.0])
	for s: String in ["灰翼の熾天使ヴァルゼイン"]: todo.append(["jp", 19, s, 6, 0.8]); todo.append(["jpbM", 29, s, 0, -1.0])
func go() -> void:
	while not todo.is_empty():
		now = [todo.pop_front()]; var t := Time.get_ticks_usec(); queue_redraw(); await get_tree().process_frame
		while Time.get_ticks_usec() - t < 12000 and not todo.is_empty(): now.append(todo.pop_front()); if now.size() >= 6: break
	now = []; await get_tree().process_frame
func _draw() -> void:
	var y := 60.0; var ink := Color(1, 1, 1, 0.005)
	for q: Array in now:
		if q[2] == "": continue
		if q[4] < 0.0: UiKit.mtxt(self, q[0], q[1], q[2], Vector2(40, y), ink); UiKit.mtxt(self, q[0], q[1], q[2], Vector2(40, y), ink, 0.0, 0.0, 1.0, 12)
		else: UiKit.txt(self, q[0], q[1], q[2], Vector2(40, y), Color(1, 1, 1, 0.01), 0.0, q[3], q[4])
		y += 60.0
