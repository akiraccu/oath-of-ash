class_name UiConfirm extends UiMenu
## Small yes / no dialogue. Focus starts on "Back" so nothing is lost by accident.
var title := ""; var body: PackedStringArray; var yes := ""; var act: Callable; var r := Rect2()
static func make(ti: String, bo: String, y: String, f: Callable) -> UiConfirm: var c := UiConfirm.new(); c.title = ti; c.body = K.wrap_bal("gar", 27, bo, 620.0); c.yes = y; c.act = f; return c
func build() -> void: speed = 6.0; items = [{"id": "no", "label": "Back", "on": func() -> void: close()}, {"id": "yes", "label": yes, "on": func() -> void: close(act)}]
func layout() -> void:
	var vp := get_viewport_rect().size; var h := 236.0 + body.size() * 36.0; r = Rect2((vp.x - 800) * 0.5, (vp.y - h) * 0.5, 800, h)
	for i in 2: items[i].rect = Rect2(r.get_center().x + (-300.0 if i == 0 else 20.0), r.end.y - 92, 280, 52)
func nav(v: Vector2i) -> void: super.nav(Vector2i(0, v.x + v.y))
func paint() -> void:
	var e := ea(); var vp := get_viewport_rect().size; draw_rect(Rect2(Vector2.ZERO, vp), Color(0.004, 0.003, 0.003, 0.86 * e)); var q := r; q.position.y += 10.0 * (1.0 - e); K.panel(self, q, e, Color(0.026, 0.021, 0.018, 0.95), 30.0); K.frame(self, q, e, 30.0); K.txt(self, "cz", 36, title, Vector2(q.get_center().x, q.position.y + 72), K.a(K.GILT_HI.lerp(K.BONE, 0.4), e), 0.5, 2); K.divider(self, Vector2(q.get_center().x, q.position.y + 100), 230, K.a(K.GILT, e), t / 0.6)
	for i in body.size(): K.txt(self, "gar", 27, body[i], Vector2(q.get_center().x, q.position.y + 148 + i * 36), K.a(K.BONE.darkened(0.08), e), 0.5)
	draw_buttons(27)
