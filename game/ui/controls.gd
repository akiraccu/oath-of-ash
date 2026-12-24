class_name UiControls extends UiMenu
## Keyboard and gamepad reference, drawn from the live input map.
const ROWS := [["Move", "move", "move"], ["Look", "look", "look"], ["Roll, backstep", "dodge", "dodge"], ["Sprint (hold)", "sprint", "dodge"], ["Attack", "attack", "attack"], ["Heavy attack (hold to charge)", "heavy", "heavy"], ["Weapon art", "art", "art"], ["Guard", "guard", "guard"], ["Parry", "parry", "parry"], ["Lock on", "lock", "lock"], ["Ember Flask", "heal", "heal"], ["Interact", "interact", "interact"], ["Change weapon", "weapon_prev weapon_next", "weapon_prev weapon_next"], ["Menu", "pause", "pause"]]
func build() -> void: footer = [["ui:back", "Back"]]; items = [{"id": "back", "label": "", "on": func() -> void: close()}]
func paint() -> void:
	var vp := get_viewport_rect().size; var s := K.safe(vp); var e := ea(); header("Controls", "操作", s.position.x + 110, 190); var r := Rect2(vp.x * 0.5 - 610, 232, 1220, 748); r.position.y += 12.0 * (1.0 - e); K.panel(self, r, e); K.frame(self, r, e); var c1 := r.position.x + 730; var c2 := r.position.x + 1010
	K.txt(self, "cz", 21, "KEYBOARD", Vector2(c1, r.position.y + 48), K.a(K.GILT if not Settings.using_pad else K.FAINT, e), 0.5, 4); K.txt(self, "cz", 21, "GAMEPAD", Vector2(c2, r.position.y + 48), K.a(K.GILT if Settings.using_pad else K.FAINT, e), 0.5, 4); K.rule(self, Vector2(r.position.x + 56, r.position.y + 64), Vector2(r.end.x - 56, r.position.y + 64), 1.3, K.a(K.GILT_LO, e), 0.1, 0.1)
	for i in ROWS.size():
		var y := r.position.y + 96 + i * 45.5; var q: Array = ROWS[i]; K.txt(self, "gar", 26, q[0], Vector2(r.position.x + 76, y + 8), K.a(K.BONE, e)); K.rule(self, Vector2(r.position.x + 76, y + 22), Vector2(r.end.x - 76, y + 22), 1.0, K.a(K.GILT_LO, e * 0.4), 0.0, 0.5)
		for p in 2:
			var gs: PackedStringArray = String(q[1 + p]).split(" "); var w := -10.0
			for g in gs: w += G.width(g, 33.0, p == 1) + 10.0
			var x := (c1 if p == 0 else c2) - w * 0.5
			for g in gs: x += G.draw(self, g, Vector2(x, y), 33.0, e * (1.0 if (p == 1) == Settings.using_pad else 0.62), p == 1) + 10.0
	draw_footer()
