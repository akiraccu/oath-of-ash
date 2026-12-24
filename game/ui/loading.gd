class_name UiLoading extends Control
## Loading screen: an eclipse ringed by twelve blades that catch fire as the load proceeds, with a line of lore or advice.
const K := preload("res://ui/kit.gd")
const LINES := [["An oath outlives the tongue that swore it.", "誓いは、それを立てた舌よりも長く生きる。"], ["The bells of Ilvareth toll no more. No one is left to pull the rope.", "イルヴァレスの鐘は鳴らぬ。綱を引く者が、もういない。"], ["Ash lost in death waits where you fell. Fall again before you reach it, and it is gone.", "死して失くした灰は、倒れた場所で待っている。"], ["When the wings spread, do not retreat. Roll toward him.", "翼が広がったら、退くな。前へ転がれ。"],
	["Heavy steel carries through a blow. Light steel is gone before it lands.", "重き鋼は打撃を押し通し、軽き鋼は届く前に去る。"], ["Turn a blade aside at the last instant and its bearer stands open.", "刃を紙一重で弾けば、主は無防備となる。"], ["The dead do not hate you. They are only tired.", "死者は憎んではいない。ただ、疲れているのだ。"], ["Fire remembers. Rest beside it, and the dead remember too.", "火は憶えている。その傍で休めば、死者もまた目を覚ます。"], ["Breath is armour. The knight who spends all of it dies wearing iron.", "息こそが鎧。使い果たした騎士は、鉄をまとって死ぬ。"]]
var on := false; var p := 0.0; var shown := 0.0; var a := 0.0; var t := 0.0; var line := 0; var en: PackedStringArray
func _ready() -> void: set_anchors_and_offsets_preset(PRESET_FULL_RECT); mouse_filter = MOUSE_FILTER_IGNORE; visible = false
func go(progress: float, o: bool) -> void:
	if o and not on: line = randi() % LINES.size(); t = 0.0; shown = 0.0; en = K.wrap_bal("gari", 32, LINES[line][0], 900.0); a = maxf(a, 0.001) if a > 0.0 else 1.0
	on = o; p = clampf(progress, 0.0, 1.0); visible = visible or o
func _process(dd: float) -> void:
	if not visible: return
	var d := K.rd(dd); t += d; shown = K.to(shown, p, 6.0, d); a = move_toward(a, 1.0 if on else 0.0, d * (6.0 if on else 1.7)); if a <= 0.0 and not on: visible = false
	queue_redraw()
func _draw() -> void:
	var vp := get_viewport_rect().size; var e := K.ss(0.0, 1.0, a); draw_rect(Rect2(Vector2.ZERO, vp + Vector2.ONE), Color(0, 0, 0, e)); var i := K.ss(0.0, 0.7, t) * e; var c := Vector2(vp.x * 0.5, vp.y * 0.43); var r := 74.0; var br := 0.5 + 0.5 * sin(t * 1.3)
	K.glow(self, c, 330.0 + 14.0 * br, Color(1.0, 0.36, 0.08, (0.18 + 0.05 * br) * i)); K.glow(self, c, 158.0 + 5.0 * br, Color(1.0, 0.62, 0.28, 0.75 * i)); K.disc(self, c, r, Color(0.004, 0.003, 0.003, e), 2.5); K.ring(self, c, r + 0.5, 1.8, Color(1.0, 0.80, 0.52, 0.85 * i))
	K.ribbon(self, K.arc(c, r + 0.5, -PI * 0.5 + t * 0.7, -PI * 0.5 + t * 0.7 + 1.5, 30), 0.4, 5.0, 0.4, Color(1.0, 0.86, 0.62, 0.9 * i), 0.4, 0.4); K.ring(self, c, 172.0, 1.0, K.a(K.GILT_LO, 0.55 * i))
	for k in 12:
		var an := TAU * k / 12.0 - PI * 0.5; var d := Vector2.from_angle(an); var n := d.orthogonal(); var lit := K.ss(0.0, 1.0, shown * 12.0 - k); var q := c + d * (118.0 + 3.0 * sin(t * 1.6 + k * 1.3)); var col := K.GILT_LO.lerp(Color(1.0, 0.78, 0.46), lit)
		if lit > 0.0: K.glow(self, q + d * 22.0, 40.0, Color(1.0, 0.42, 0.10, 0.50 * lit * i), 1.0)
		K.shape(self, PackedVector2Array([q - d * 4.0 - n * 3.1, q - d * 4.0 + n * 3.1, q + d * 38.0 + n * 1.7, q + d * 46.0, q + d * 38.0 - n * 1.7]), K.a(col, i)); K.shape(self, PackedVector2Array([q - d * 6.5 - n * 9.0, q - d * 6.5 + n * 9.0, q - d * 3.0 + n * 9.0, q - d * 3.0 - n * 9.0]), K.a(col, i)); K.shape(self, PackedVector2Array([q - d * 18.0 - n * 1.4, q - d * 18.0 + n * 1.4, q - d * 6.0 + n * 1.4, q - d * 6.0 - n * 1.4]), K.a(col, i))
	var y := vp.y * 0.745; var li := K.ss(0.2, 1.1, t) * e
	for k in en.size(): K.txt(self, "gari", 32, en[k], Vector2(c.x, y + k * 42), K.a(K.BONE, li), 0.5)
	y += en.size() * 42.0 + 6.0; K.txt(self, "jp", 20, LINES[line][1], Vector2(c.x, y), K.a(K.DIM, li), 0.5, 2); K.divider(self, Vector2(c.x, vp.y * 0.69), 230, K.a(K.GILT, li), t / 1.2)
	var w := 300.0; K.rule(self, Vector2(c.x - w, vp.y - 74), Vector2(c.x + w, vp.y - 74), 1.2, K.a(K.GILT_LO, 0.7 * i), 0.15, 0.15)
	if shown > 0.01: K.rule(self, Vector2(c.x - w, vp.y - 74), Vector2(c.x - w + 2.0 * w * shown, vp.y - 74), 2.4, K.a(K.HOT, i), 0.1, 0.0); K.glow(self, Vector2(c.x - w + 2.0 * w * shown, vp.y - 74), 22.0, Color(1.0, 0.5, 0.15, 0.8 * i))
