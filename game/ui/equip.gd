class_name UiEquip extends UiMenu
## Equipment: owned weapons, large render, lore and numbers. The choice is worn at once in the menu; the knight changes blades when the game resumes.
var show_id := ""; var sw := 1.0
func build() -> void:
	footer = [["ui:ok", "Equip"], ["ui:back", "Back"]]; items = []
	for id: String in ["ls", "gs", "kt"]:
		if Game.progress.weapons.has(id): items.append({"id": id, "label": Arsenal.W[id].name, "on": func() -> void: ui.equip(id)})
func _ready() -> void: super(); select(maxi(0, id_at(ui.equipped())), true); show_id = cur().id; _snap()
func layout() -> void:
	var s := K.safe(get_viewport_rect().size)
	for i in items.size(): items[i].rect = Rect2(s.position.x + 104, 262 + i * 146, 600, 130)
func on_select() -> void: show_id = cur().id; sw = 0.0
func tick(d: float) -> void: sw = minf(1.0, sw + d * 3.4)
func paint() -> void:
	var vp := get_viewport_rect().size; var s := K.safe(vp); var e := ea(); header("Equipment", "装備", s.position.x + 110, 190); highlight(); var eq: String = ui.equipped()
	for i in items.size():
		var r: Rect2 = items[i].rect; var id: String = items[i].id; var W: Dictionary = Arsenal.W[id]; var on := i == sel; var sl := Rect2(r.position + Vector2(12, 12), Vector2(106, 106)); K.slot(self, sl, e, 1.0 if on else 0.15); var ic := K.icon(id)
		if ic: draw_texture_rect(ic, sl.grow(-6), false, Color(1, 1, 1, e * (1.0 if on else 0.75)))
		K.txt(self, "jp", 17, W.jp, Vector2(r.position.x + 142, r.position.y + 42), K.a(K.GILT, e), 0.0, 3); K.txt(self, "cz", 26, W.name, Vector2(r.position.x + 142, r.position.y + 76), K.a(K.GILT_HI if on else K.BONE.darkened(0.15), e), 0.0, 1)
		if id == eq: K.diamond(self, Vector2(r.position.x + 149, r.position.y + 100), 5.0, K.a(K.HOT, e)); K.txt(self, "gari", 21, "In hand", Vector2(r.position.x + 164, r.position.y + 107), K.a(K.HOT.lerp(K.BONE, 0.3), e))
	var x := s.position.x + 770; var r := Rect2(x, 128, s.end.x - 110 - x, 776); K.panel(self, r, e); K.frame(self, r, e); _detail(r, e * K.out3(sw)); draw_footer()
func _detail(r: Rect2, e: float) -> void:
	var W: Dictionary = Arsenal.W[show_id]; var sz := minf(r.size.x * 0.66, 520.0); var c := Vector2(r.end.x - 40 - sz * 0.5 - 10, r.position.y + 40 + sz * 0.5 - 8); K.glow(self, c, sz * 0.62, Color(0.95, 0.50, 0.20, 0.16 * e)); var ic := K.icon(show_id + "_l")
	if ic: var o := Vector2(18.0, -18.0) * (1.0 - K.out3(sw)); draw_texture_rect(ic, Rect2(c - Vector2.ONE * sz * 0.5 + o + Vector2(6, 9), Vector2.ONE * sz), false, Color(0, 0, 0, 0.55 * e)); draw_texture_rect(ic, Rect2(c - Vector2.ONE * sz * 0.5 + o, Vector2.ONE * sz), false, Color(1, 1, 1, e))
	var x := r.position.x + 56; K.txt(self, "jp", 21, W.jp, Vector2(x, r.position.y + 78), K.a(K.GILT, e), 0.0, 6); var nm := K.wrp("cz", 37, W.name, 330.0)
	for i in nm.size(): K.txt(self, "cz", 37, nm[i], Vector2(x, r.position.y + 124 + i * 44), K.a(K.GILT_HI.lerp(K.BONE, 0.5), e), 0.0, 1)
	var sc: float = Game.player.damage_scale() if is_instance_valid(Game.player) else 1.0 + 0.09 * int(Game.progress.stats.strength); var j := Arsenal.json(W.mesh)
	var st := [["Attack", str(roundi(float(W.dmg) * sc))], ["Guard", "%d%%" % roundi(float(W.block) * 100.0)], ["Weight", "%.1f kg" % float(j.get("weight_kg", 0.0))], ["Reach", "%.2f m" % float(j.get("length", 0.0))]]; var y := r.position.y + 268.0
	for i in 4: K.txt(self, "gar", 24, st[i][0], Vector2(x, y + i * 42), K.a(K.DIM, e)); K.txt(self, "gar", 26, st[i][1], Vector2(x + 220, y + i * 42), K.a(K.BONE, e), 1.0); K.rule(self, Vector2(x, y + i * 42 + 11), Vector2(x + 220, y + i * 42 + 11), 1.0, K.a(K.GILT_LO, e * 0.6), 0.0, 0.6)
	y = r.end.y - 236.0; K.rule(self, Vector2(x, y - 26), Vector2(r.end.x - 56, y - 26), 1.4, K.a(K.GILT, e * 0.8), 0.0, 0.6); K.txt(self, "cz", 24, "Weapon Art: " + W.art, Vector2(x, y + 14), K.a(K.HOT.lerp(K.BONE, 0.35), e), 0.0, 1); K.txt(self, "gar", 23, "%d Focus" % int(W.art_cost), Vector2(r.end.x - 56, y + 14), K.a(Color(0.55, 0.68, 0.92), e), 1.0)
	var ls := K.wrp("gari", 27, W.desc, r.size.x - 112.0)
	for i in ls.size(): K.txt(self, "gari", 27, ls[i], Vector2(x, y + 64 + i * 37), K.a(K.BONE.darkened(0.05), e))
