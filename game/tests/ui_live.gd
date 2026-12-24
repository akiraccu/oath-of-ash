extends "res://tests/t_reel.gd"
## The interface over the REAL game classes: Player, Enemy, Boss, SoulsCamera and the death / respawn flow of Game, on the preview stage.
## --part=duel  lock-on, hits, enemy bar, flask, ash      --part=boss  boss bar, wounds, YOU DIED, respawn, retry, phase 2, victory
## Saves full frames user://shots/live_<name>.png and contact sheets live_<name>_sheet.jpg. Prints PASS / FAIL lines, exit code 1 on failure.
var gui: GameUI; var p: Player; var c: SoulsCamera; var bad := 0; var good := 0
const WANT := {"duel": 9, "boss": 13} ## checks each part must reach: a script error ends a part early and must not look like a success
func _ready() -> void:
	part = "duel"
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--part="): part = a.substr(7)
	seed(3); Game.progress = Game.fresh(); Game.progress.ash = 1240; Game.progress.weapons = ["ls", "gs"]; DirAccess.make_dir_recursive_absolute("user://shots"); _stage(); key.queue_free()
	gui = (load("res://ui/ui.tscn") as PackedScene).instantiate(); add_child(gui)
	var fi := DirectionalLight3D.new(); fi.rotation_degrees = Vector3(-35, -20, 0); fi.light_color = Color(0.85, 0.86, 1.0); fi.light_energy = 0.55; fi.light_volumetric_fog_energy = 0.0; add_child(fi)
	var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl); fl.position.y = -0.02
	p = Player.new(); add_child(p); p.global_transform = Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.05, 15)); c = SoulsCamera.new(); add_child(c); c.target = p; p.auto = {"world": true}
	for n: Node in c.find_children("*", "Camera3D", true, false): (n as Camera3D).current = true
	Game.world = Stage.new(); add_child(Game.world); Game.set_state(Game.State.PLAYING); await fr(2); c.snap(); await fr(20)
	if part == "boss": await boss_part()
	else: await duel()
	if good + bad < int(WANT.get(part, 1)): bad += 1; print("FAIL only %d of %d checks ran" % [good, WANT.get(part, 1)])
	print("ui_live %s: %d passed, %d failed" % [part, good, bad]); get_tree().quit(1 if bad else 0)
class Stage extends Node3D:
	var spawn := Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.05, 15)); var checkpoints := {}
func ok(b: bool, what: String) -> void:
	if b: good += 1
	else: bad += 1
	print("PASS " if b else "FAIL ", what)
func fr(n: int) -> void:
	for i in n: await get_tree().process_frame
func still(n: String) -> void: await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8); im.save_png("user://shots/live_%s.png" % n)
func strip(n: String, count: int, step: int, cols := 4, w := 640) -> void:
	var o: Image = null; var h := 0
	for i in count:
		await fr(step); await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.convert(Image.FORMAT_RGB8); h = int(w * im.get_height() / float(im.get_width())); im.resize(w, h, Image.INTERPOLATE_LANCZOS)
		if o == null: o = Image.create(w * cols, h * ceili(count / float(cols)), false, Image.FORMAT_RGB8)
		o.blit_rect(im, Rect2i(0, 0, w, h), Vector2i((i % cols) * w, (i / cols) * h))
	o.save_jpg("user://shots/live_%s_sheet.jpg" % n, 0.9)
func act(press := {}, move := Vector2.ZERO) -> void: p.auto = {"world": true, "press": press, "move": move}; await fr(1); p.auto = {"world": true, "move": move}
func duel() -> void:
	var foe := Enemy.spawn("bones", Transform3D(Basis(), Vector3(0.2, 0.05, 11.6)), self, {}); await fr(30); c.toggle_lock(); await fr(20); ok(c.lock == foe, "lock-on found the enemy"); ok(gui.marks._la > 0.5, "lock-on ember is shown"); await still("lock")
	var hp0 := foe.hp
	for i in 200: # walk up and swing until something lands
		if foe.hp < hp0 or foe.dead: break
		if p.global_position.distance_to(foe.global_position) > 1.9: p.auto = {"world": true, "move": Vector2(0, -1)}; await fr(1)
		else: await act({"attack": true}); await fr(12)
	await fr(5); ok(foe.hp < hp0, "a real sword blow landed"); ok(gui.marks.foes.has(foe), "enemy bar is shown"); await still("hit"); p.receive_hit(HitInfo.make(foe, {"damage": 38.0, "poise": 5.0, "point": p.global_position + Vector3.UP})); await fr(6); ok(gui.hud.vis > 0.9, "bars woke up"); await still("wound")
	foe.receive_hit(HitInfo.make(p, {"damage": 500.0, "poise": 50.0, "heavy": true, "point": foe.hurt_center()})); await fr(30); ok(foe.dead, "enemy is dead"); await still("kill"); await fr(70); var h1 := p.hp; await act({"heal": true}); await strip("flask", 8, 9); ok(p.hp > h1, "flask healed"); ok(gui.hud.flasks == p.flasks, "flask counter follows")
	Events.area_entered.emit("誓いの橋", "Bridge of Vows"); await fr(140); await still("area"); await fr(200); await act({"weapon_next": true}); await fr(50); ok(gui.hud.weapon == "gs", "weapon cross follows a real swap"); await still("swap")
func blow(b: Boss, dmg: float) -> void: ## swing until it connects: he dodges, and is untouchable for moments
	for i in 900:
		p.invulnerable = true
		if b.receive_hit(HitInfo.make(p, {"damage": dmg, "poise": 5.0, "point": b.hurt_center()})) == HitInfo.Result.HIT: break
		await fr(1)
	p.invulnerable = false
func boss_part() -> void:
	for id: String in Voice.lines: # every speaker in the real script
		var w := String(Voice.lines[id].get("speaker", "")); if w != "" and not UiCine.Subs.WHO.has(w): ok(false, "no display name for speaker " + w)
	Voice.say("n01"); await fr(30); ok(gui.subs.cur and gui.subs.cur.who == "", "narrator has no name tag"); await still("narrator"); Events.subtitle.emit("", "", "", 0.0)
	var b := Boss.new(); add_child(b); b.dormant(Transform3D(Basis(), Vector3(0, 0.05, 6))); await fr(10); b.start_fight(); c.set_lock(b); await strip("intro", 8, 22); ok(gui.boss_bar.m == UiBossBar.M.LIVE, "boss bar is live"); ok(gui.boss_bar.en == b.display_name, "boss name")
	await blow(b, 210.0); await fr(8); await still("boss_hit"); ok(absf(gui.boss_bar.hp - b.hp) < 1.0, "boss bar follows"); Voice.say("b01") if Voice.lines.has("b01") else Events.subtitle.emit("Valzein, the Ashen Seraph", "Do not mend. It only draws out the suffering.", "癒えるな。苦しみが、長引くだけだ。", 4.0); await fr(40); ok(gui.subs.cur and gui.subs.cur.who == "", "speaker is not named twice"); await still("boss_say")
	for i in 240: # a fresh wound grants a moment of grace
		if not p.iframes and not p.invulnerable: break
		await fr(1)
	p.receive_hit(HitInfo.make(b, {"damage": 900.0, "poise": 99.0, "heavy": true, "point": p.global_position + Vector3.UP})); await fr(4); ok(p.dead, "player died"); await strip("died", 10, 24, 5, 640); await fr(1); await still("died"); await strip("back", 10, 24, 5, 640); await fr(1); ok(Game.state == Game.State.PLAYING and not p.dead, "respawned"); ok(gui.boss_bar.m == UiBossBar.M.OFF, "boss bar is gone after death"); await fr(150); ok(gui.hud._ash_drawn == Game.progress.ash, "ash counter reached %d" % Game.progress.ash); await still("respawn")
	b.start_fight(); c.set_lock(b); await fr(160); await blow(b, b.hp + 1.0); ok(gui.boss_bar.pend or gui.boss_bar.phase == 2, "phase 2 reached the bar"); p.invulnerable = true; await strip("phase", 16, 40, 4, 640)
	for i in 600:
		if b.phase == 2 and not b.invulnerable: break
		await fr(1)
	await fr(60); ok(b.phase == 2 and gui.boss_bar.shown > 0.95, "bar is full again in phase 2 (%.2f)" % gui.boss_bar.shown); await blow(b, 700.0); await fr(10); await still("phase2_hit"); await fr(60)
	await blow(b, 9000.0); await fr(3); ok(gui.boss_bar.m == UiBossBar.M.BREAK, "bar shatters"); await strip("fall", 8, 12); Game.set_state(Game.State.VICTORY); Events.banner.emit(&"victory"); await fr(150); await still("victory"); ok(gui.hud.vis < 0.05, "bars hide on victory")
