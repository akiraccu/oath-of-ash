class_name UiPause extends UiMenu
## Pause menu with a status sheet. The state is restored by the router when the last menu has faded.
func build() -> void:
	items = [{"id": "resume", "label": "Resume", "on": func() -> void: close()}, {"id": "equip", "label": "Equipment", "on": func() -> void: ui.open(UiEquip.new())}, {"id": "settings", "label": "Settings", "on": func() -> void: ui.open(UiSettings.new())}, {"id": "controls", "label": "Controls", "on": func() -> void: ui.open(UiControls.new())},
		{"id": "title", "label": "Return to Title", "on": func() -> void: ui.open(UiConfirm.make("Return to the title?", "Your oath is kept as it was at the last Oathflame. Ash carried on you stays with you.", "Return", func() -> void: ui.leave_to_title()))}]
func layout() -> void:
	var s := K.safe(get_viewport_rect().size)
	for i in items.size(): items[i].rect = Rect2(s.position.x + 104, 330 + i * 66, 430, 56)
var cov := 0.0
func ea() -> float: return super.ea() * (1.0 - cov)
func tick(d: float) -> void: cov = move_toward(cov, 0.0 if ui.top() == self or ui.top() is UiConfirm else 1.0, d * 6.0)
func paint() -> void:
	var vp := get_viewport_rect().size; var s := K.safe(vp); header("Oath of Ash", "灰の誓い", s.position.x + 110, 190); draw_buttons(33, 1.0, 0.0); draw_footer(); _sheet(Rect2(s.end.x - 110 - 640, 128, 640, 790))
func _sheet(r: Rect2) -> void:
	var e := ea(); r.position.x += 24.0 * (1.0 - K.out3(a)); K.panel(self, r, e); K.frame(self, r, e); var cx := r.get_center().x; var P := Game.progress; var p := Game.player; var y := r.position.y
	K.glow(self, Vector2(cx, y + 112), 150.0, Color(1.0, 0.42, 0.10, 0.13 * e)); var ic := K.icon("crest")
	if ic: draw_texture_rect(ic, Rect2(cx - 66, y + 42, 132, 132), false, Color(1, 1, 1, e))
	else: K.sigil(self, Vector2(cx, y + 108), 58.0, K.a(K.GILT_HI, e))
	K.txt(self, "cz", 33, "The Oathbound", Vector2(cx, y + 216), K.a(K.BONE, e), 0.5, 3); K.txt(self, "jp", 18, "誓いの騎士", Vector2(cx, y + 244), K.a(K.GILT, e), 0.5, 6); K.divider(self, Vector2(cx, y + 272), 230, K.a(K.GILT, e), t / 0.8)
	var x0 := r.position.x + 62; var x1 := cx - 26; var x2 := cx + 26; var x3 := r.end.x - 62; var st: Dictionary = P.stats
	var L := [["Level", str(int(P.level))], ["Vigor", str(10 + int(st.vigor))], ["Endurance", str(10 + int(st.endurance))], ["Strength", str(10 + int(st.strength))], ["Focus", str(10 + int(st.focus))]]; var v := UiLevel.probe(st); var ok := is_instance_valid(p)
	var R := [["Health", "%d / %d" % [ceili(p.hp) if ok else int(v.hp), int(v.hp)]], ["Focus points", "%d / %d" % [int(p.fp) if ok else int(v.fp), int(v.fp)]], ["Stamina", str(int(v.st))], ["Poise", str(int(v.poise))], ["Attack", str(roundi(v.atk))]]
	for i in 5: _pair(L[i], x0, x1, y + 328 + i * 44, e); _pair(R[i], x2, x3, y + 328 + i * 44, e)
	K.rule(self, Vector2(x0, y + 536), Vector2(x3, y + 536), 1.2, K.a(K.GILT_LO, e), 0.2, 0.2); var tm := int(P.time); var nx := Game.level_cost()
	for i in 4: _pair([["Ash held", UiHud._grp(int(P.ash))], ["Ash to next level", UiHud._grp(nx)], ["Time under the ash", "%d:%02d:%02d" % [tm / 3600, (tm / 60) % 60, tm % 60]], ["Deaths", str(int(P.deaths))]][i], x0, x3, y + 582 + i * 44, e)
func _pair(p: Array, x0: float, x1: float, y: float, e: float) -> void: K.txt(self, "gar", 25, p[0], Vector2(x0, y), K.a(K.DIM, e)); K.txt(self, "gar", 26, p[1], Vector2(x1, y), K.a(K.BONE, e), 1.0)
