class_name UiTitle extends UiMenu
## Title overlay: burning logotype, drifting ash, press any button, main menu. Sits on its own layer over the live world.
const LW := 1290.0
var stage := 0; var st_t := 0.0; var logo: ColorRect; var mat: ShaderMaterial; var ash: Array[CPUParticles2D] = []; var tipfx: CPUParticles2D; var par := Vector2.ZERO; var info := ""; var cov := 0.0; var leaving := false; var mk := 0.0
static func make_logo() -> ColorRect:
	var c := ColorRect.new(); c.mouse_filter = MOUSE_FILTER_IGNORE; var m := ShaderMaterial.new(); m.shader = preload("res://ui/logo.gdshader"); m.set_shader_parameter("map", K.tex("logo")); m.set_shader_parameter("noise", K.tex("noise")); c.material = m; return c
static func drive(m: ShaderMaterial, tt: float, start := 0.4) -> void: ## common animation: burn-in, then a sweep every 7.5 s
	m.set_shader_parameter("t", tt); m.set_shader_parameter("reveal", 0.0 if tt < start else minf(1.0, pow((tt - start) / 3.0, 0.85))); var s := fposmod(tt - start - 3.0, 7.5) if tt > start + 3.0 else -1.0; m.set_shader_parameter("sweep", -0.15 + s / 2.6 * 1.4 if s >= 0.0 and s < 2.6 else -1.0)
func build() -> void:
	speed = 1.6; footer = [["ui:ok", "Select"]]; logo = make_logo(); mat = logo.material; add_child(logo); logo.show_behind_parent = false
	for i in 2: var p := flakes(i); add_child(p); ash.append(p)
	tipfx = CPUParticles2D.new(); tipfx.amount = 26; tipfx.lifetime = 2.2; tipfx.texture = K.tex("glow"); tipfx.gravity = Vector2(6, -34); tipfx.initial_velocity_min = 4; tipfx.initial_velocity_max = 26; tipfx.spread = 180; tipfx.scale_amount_min = 0.018; tipfx.scale_amount_max = 0.05; tipfx.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE; tipfx.emission_rect_extents = Vector2(7, 60); var g := Gradient.new(); g.set_color(0, Color(1.0, 0.80, 0.42, 0.95)); g.set_color(1, Color(0.9, 0.2, 0.03, 0.0)); tipfx.color_ramp = g; var am := CanvasItemMaterial.new(); am.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD; tipfx.material = am; add_child(tipfx)
	var sv: bool = Game.has_save() or ui.fake_save; items = []
	if sv: items.append({"id": "continue", "label": "Continue", "on": func() -> void: _leave(ui.continue_game)}); info = _save_info()
	items.append_array([{"id": "new", "label": "New Game", "on": func() -> void:
		if sv: ui.open(UiConfirm.make("Begin anew?", "Your old oath will be forgotten. Its ash, its arms and every flame you have kindled will be lost.", "Begin anew", func() -> void: _leave(ui.new_game)))
		else: _leave(ui.new_game)},
		{"id": "settings", "label": "Settings", "on": func() -> void: ui.open(UiSettings.new())}, {"id": "controls", "label": "Controls", "on": func() -> void: ui.open(UiControls.new())}, {"id": "credits", "label": "Credits", "on": func() -> void: ui.credits_roll(false)},
		{"id": "quit", "label": "Quit", "on": func() -> void: ui.open(UiConfirm.make("Leave the vigil?", "The ash will keep your place.", "Quit", func() -> void: ui.do_quit()))}])
	if ui.title_skip_press: stage = 1; st_t = 5.0
## Soft ash falling across the whole screen, layer 0 far, 1 near.
static func flakes(i: int) -> CPUParticles2D:
	var p := CPUParticles2D.new(); p.amount = [90, 26][i]; p.lifetime = [15.0, 10.0][i]; p.preprocess = p.lifetime; p.texture = K.tex("flakes"); var m := CanvasItemMaterial.new(); m.particles_animation = true; m.particles_anim_h_frames = 4; m.particles_anim_v_frames = 1; p.material = m; p.anim_offset_min = 0.0; p.anim_offset_max = 1.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE; p.direction = Vector2(0.45, 1); p.spread = 14.0; p.gravity = Vector2.ZERO; p.initial_velocity_min = [46.0, 90.0][i]; p.initial_velocity_max = [88.0, 170.0][i]; p.angular_velocity_min = -50.0; p.angular_velocity_max = 50.0; p.angle_max = 360.0; p.scale_amount_min = [0.05, 0.16][i]; p.scale_amount_max = [0.15, 0.34][i]
	var c := Gradient.new(); c.set_color(0, Color(0.72, 0.68, 0.63, 0.0)); c.add_point(0.12, Color(0.72, 0.68, 0.63, [0.50, 0.26][i])); c.add_point(0.85, Color(0.60, 0.56, 0.52, [0.42, 0.2][i])); c.set_color(c.get_point_count() - 1, Color(0.5, 0.46, 0.43, 0.0)); p.color_ramp = c; return p
func _save_info() -> String:
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(Game.SAVE)) if Game.has_save() else null
	if not j is Dictionary: return "Level 1"
	var s := int(j.get("time", 0.0)); return "Level %d     %d h %02d m     %s ash" % [int(j.get("level", 1)), s / 3600, (s / 60) % 60, UiHud._grp(int(j.get("ash", 0)))]
func _leave(sg: Signal) -> void: leaving = true; speed = 1.12; close(); sg.emit()
func on_back() -> void: pass
func layout() -> void:
	var vp := get_viewport_rect().size; var n := items.size(); var h := 55.0; var y0 := vp.y * 0.905 - n * h
	for i in n: items[i].rect = Rect2(vp.x * 0.5 - 210, y0 + i * h, 420, h - 5)
	for i in 2: ash[i].position = Vector2(vp.x * 0.42, vp.y * 0.28); ash[i].emission_rect_extents = Vector2(vp.x * 0.68, vp.y * 0.55)
func any_key() -> void:
	if stage == 0 and t > 0.8: stage = 1; st_t = 0.0; K.snd("title_start" if Sfx.has("title_start") else "menu_confirm"); _snap()
func tick(d: float) -> void:
	st_t += d; var vp := get_viewport_rect().size; var top: bool = ui.top() == self; cov = move_toward(cov, 0.0 if top else 1.0, d * 3.5); var mp := (get_viewport().get_mouse_position() / vp - Vector2(0.5, 0.5)) if not Settings.using_pad and not Game.test_mode else Vector2(sin(t * 0.21), cos(t * 0.17)) * 0.25
	par = par.lerp(mp.clamp(Vector2(-0.5, -0.5), Vector2(0.5, 0.5)), 1.0 - exp(-2.5 * d)); logo.size = Vector2(LW, LW * 0.25); logo.position = Vector2((vp.x - LW) * 0.5, vp.y * 0.145) - par * Vector2(16, 9); drive(mat, t); mat.set_shader_parameter("fade", (ea() if closing else 1.0) * (1.0 - cov))
	for i in 2: ash[i].modulate.a = K.ss(0.0, 2.0, t) * (ea() if closing else 1.0); ash[i].position = Vector2(vp.x * 0.42, vp.y * 0.28) + par * Vector2(26, 14) * (1.0 + i * 1.8)
	tipfx.position = logo.position + Vector2(0.309, 0.74) * logo.size; tipfx.modulate.a = K.ss(2.4, 4.0, t) * (1.0 - cov) * (ea() if closing else 1.0); mat.set_shader_parameter("noise", K.tex("noise"))
func paint() -> void:
	var vp := get_viewport_rect().size; var e := K.ss(0.0, 1.0, t / 1.6) * (ea() if closing else 1.0); var cx := vp.x * 0.5; mk = K.ss(0.0, 0.9, st_t) if stage == 1 else 0.0; var lo := lerpf(0.36, 0.80, mk) # the view stays open until a menu needs the contrast
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(vp.x, 0), Vector2(vp.x, vp.y * 0.34), Vector2(0, vp.y * 0.34)]), PackedColorArray([Color(0, 0, 0, 0.42 * e), Color(0, 0, 0, 0.42 * e), Color(0, 0, 0, 0.0), Color(0, 0, 0, 0.0)])); draw_polygon(PackedVector2Array([Vector2(0, vp.y * 0.48), Vector2(vp.x, vp.y * 0.48), vp, Vector2(0, vp.y)]), PackedColorArray([Color(0, 0, 0, 0), Color(0, 0, 0, 0), Color(0, 0, 0, lo * e), Color(0, 0, 0, lo * e)]))
	K.band(self, Rect2(cx - 900, vp.y * 0.12, 1800, 400), Color(0, 0, 0, 0.34 * e)); var o := (1.0 - cov) * (ea() if closing else 1.0); var jy := vp.y * 0.145 + LW * 0.25 * 1.04 - par.y * 9.0; var jl := K.ss(2.2, 3.6, t) * o; var k := (t - 2.2) / 1.6; var jx := cx - par.x * 16.0
	K.mtxt(self, "jpbM", 42.0, "灰の誓い", Vector2(jx, jy), Color(0, 0, 0, 0.8 * jl), 0.5, 20.0, 1.0, 14); K.mtxt(self, "jpbM", 42.0, "灰の誓い", Vector2(jx, jy), K.a(K.BONE.lerp(K.GILT, 0.45), jl), 0.5, 20.0)
	for s: float in [-1.0, 1.0]: K.rule(self, Vector2(jx + s * 150, jy - 14), Vector2(jx + s * (150 + 250 * K.out3(k)), jy - 14), 1.6, K.a(K.GILT, jl), 0.0, 0.8); K.diamond(self, Vector2(jx + s * 143, jy - 14), 4.0, K.a(K.GILT, jl))
	if stage == 0:
		var pa := K.ss(3.0, 4.2, t) * o * (0.62 + 0.38 * sin(t * 2.3)); K.txt(self, "cz", 27, "PRESS ANY BUTTON", Vector2(cx, vp.y * 0.785), K.a(K.BONE, pa), 0.5, 6, 0.9)
	else:
		var m := K.ss(0.05, 0.6, st_t) * (1.0 - cov); var r0: Rect2 = items[0].rect; var r1: Rect2 = items[-1].rect; for i in 2: K.band(self, Rect2(cx - 620, r0.position.y - 130, 1240, r1.end.y - r0.position.y + 230), Color(0, 0, 0, 0.66 * m)) # a soft dark field: the words stand on it, not on the ruins
		draw_buttons(30, m, 0.5, "cz", 3); draw_footer(m)
		if info != "" and cur().get("id", "") == "continue": K.txt(self, "gari", 28, info, Vector2(cx, items[0].rect.position.y - 20), K.a(K.DIM.lerp(K.BONE, 0.55), m * K.out3(hot) * ea()), 0.5, 0, 1.0)
	K.txt(self, "gar", 18, "v" + str(ProjectSettings.get_setting("application/config/version", "1.0")), Vector2(K.safe(vp).position.x + 60, vp.y - 40), K.a(K.FAINT, e * o * 0.8))
