extends Node
## The journey as a player meets it, through core/boot.tscn on the real world, with key presses, the real fog gate, the real prompts. Prints what happened and stores a contact sheet.
##   -- --part=arena | end | menu   arena: title, New Game, opening, mist, seraph, death, second try, both second phases.   end: last blow, prompt at the altar, ending, credits, title.   menu: Continue, pause, focus loss, window modes
var A := {"part": "arena", "out": "chain", "cols": "4", "w": "640"}; var boot: Boot; var D: Director; var imgs: Array[Image] = []; var bad := 0; var t0 := 0
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.contains("="): A[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	process_mode = Node.PROCESS_MODE_ALWAYS; boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); add_child(boot); await boot.at_title; D = boot.director; await call(String(A.part)); print("CHAIN ", A.part, " bad: ", bad); _sheet(); get_tree().quit()
func secs(s: float) -> void: await get_tree().create_timer(s, true, false, true).timeout
func ok(c: bool, s: String) -> void:
	print("  ", "ok    " if c else "FAIL  ", s); if not c: bad += 1
func key(k: Key) -> void:
	for d: bool in [true, false]: var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = d; Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame
func act(a: String) -> void: ## presses the key the player has bound
	for e: InputEvent in InputMap.action_get_events(a): if e is InputEventKey: var k := e as InputEventKey; await key(k.keycode if k.keycode != KEY_NONE else k.physical_keycode); return
	ok(false, "no key for " + a)
func snap() -> void: await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(int(A.w), int(A.w) * 9 / 16, Image.INTERPOLATE_LANCZOS); imgs.append(im)
func until(f: Callable, lim: float, what: String) -> bool:
	var t := 0.0
	while not f.call() and t < lim: await get_tree().process_frame; t += get_process_delta_time() / maxf(Engine.time_scale, 0.01)
	ok(t < lim, "%s (%.1f s)" % [what, t]); return t < lim
func to_gate() -> void: ## in front of the mist, as if he had walked up the nave
	var g: Node3D = Game.world.get("fog_gate"); var f := g.global_basis.z; Game.player.revive(CineBoss.facing(CineBoss._floor(g.global_position - f * 2.4), CineBoss.flat(f))); Game.cam.snap(); await secs(0.7)
func through_gate(first: bool) -> void:
	await to_gate(); ok(is_instance_valid(Game.player.interactable), "prompt at the mist: " + (Game.player.interactable.text if Game.player.interactable else "none")); await snap(); await act("interact")
	if not await until(func() -> bool: return D.busy, 9.0, "the scene starts after the mist"): return
	var L := D.cur.length if D.cur else 0.0; ok((L > 20.0) == first, "length of the intro %.1f s" % L)
	for q: float in ([3.0, 23.0, 25.4] if first else [0.9]):
		while D.busy and D.T < q: await get_tree().process_frame
		await snap()
	await until(func() -> bool: return not D.busy and not boot.busy, 40.0, "the fight begins"); await secs(0.5); var b := Game.boss as Boss; ok(Game.state == Game.State.PLAYING and b.ai != Boss.A.CINE and b.ai != Boss.A.DORMANT and not b.invulnerable, "control, seraph awake (ai %d), music %s" % [b.ai, Sfx.music_name]); await snap()
func phase2(first: bool) -> void:
	var b := Game.boss as Boss; Game.player.invulnerable = true; b._break_phase(); await until(func() -> bool: return D.busy, 3.0, "phase scene starts"); ok((D.cur.length > 10.0) == first, "length of the phase scene %.1f s" % D.cur.length); if not first: await secs(3.4); await snap()
	await until(func() -> bool: return not D.busy and not boot.busy, 25.0, "phase 2 runs"); await secs(0.4); ok(b.phase == 2 and Sfx.music_name == "boss2", "phase %d, music %s" % [b.phase, Sfx.music_name]); await snap()
func die() -> void:
	var p := Game.player; p.invulnerable = false; p.hp = 1.0; p._die(null); await until(func() -> bool: return Game.state == Game.State.DEAD, 4.0, "he dies"); await secs(2.6); await snap(); await until(func() -> bool: return Game.state == Game.State.PLAYING, 12.0, "back at the flame"); await secs(1.6); await snap(); ok((Game.boss as Boss).ai == Boss.A.DORMANT and not boot._fight, "the seraph kneels again")
func arena() -> void:
	await secs(1.6); await snap(); await key(KEY_ENTER); await secs(1.2); await snap(); ok(boot.ui.top() != null and boot.ui.top().cur().get("id", "") in ["new", "continue"], "menu stands on " + String(boot.ui.top().cur().get("id", "?")))
	if boot.ui.top().cur().get("id", "") == "new": await key(KEY_ENTER)
	else: boot._on_new()
	await until(func() -> bool: return D.busy and D.cur.length > 40.0, 12.0, "New Game starts the opening"); await secs(3.0); boot.ui.skip_requested.emit(); await until(func() -> bool: return not boot.busy, 6.0, "opening skipped"); await secs(1.0); ok(Game.state == Game.State.PLAYING, "he stands at his grave"); await snap()
	await through_gate(true); await die(); await through_gate(false); await phase2(true); await die(); await through_gate(false); await phase2(false)
func end() -> void:
	boot.score._shown = {"arena": true}; Game.progress.started = true; Game.progress.flags["boss_met"] = true; Game.progress.flags["boss_burned"] = true; boot._on_continue(); await boot.in_game; await through_gate(false); await phase2(false)
	var b := Game.boss as Boss; Game.player.invulnerable = true; b.dead = true; b.hp = 0.0; b.on_death(null); await until(func() -> bool: return D.busy, 6.0, "death scene"); await secs(9.0); await snap(); await until(func() -> bool: return not boot.busy, 25.0, "victory over, control back"); await secs(0.8); ok(is_instance_valid(boot.altar) and Game.state == Game.State.PLAYING, "a light waits on the altar"); await snap()
	var al := boot.altar.global_transform; Game.player.revive(CineBoss.facing(CineBoss._floor(al.origin + al.basis.z * 2.4), CineBoss.flat(-al.basis.z))); Game.cam.snap(); await secs(1.0); ok(Game.player.interactable == boot.altar, "prompt: " + (Game.player.interactable.text if Game.player.interactable else "none")); await snap(); await act("interact")
	await until(func() -> bool: return D.busy, 6.0, "ending starts"); await secs(2.0); await snap(); D.speed = 6.0; await until(func() -> bool: return is_instance_valid(boot.ui.credits), 40.0, "credits roll"); D.speed = 1.0
	for q in 7: await secs(1.6 if q == 0 else 2.4); await snap(); var kd := InputEventKey.new(); kd.keycode = KEY_SPACE; kd.physical_keycode = KEY_SPACE; kd.pressed = true; Input.parse_input_event(kd)
	var ku := InputEventKey.new(); ku.keycode = KEY_SPACE; ku.physical_keycode = KEY_SPACE; Input.parse_input_event(ku); if is_instance_valid(boot.ui.credits): boot.ui.credits.skip()
	await until(func() -> bool: return Game.state == Game.State.TITLE, 25.0, "back at the title"); await secs(4.0); await snap(); ok(Game.player != null and not Game.flag("boss_dead") and (Game.boss as Boss).ai == Boss.A.DORMANT, "a new journey waits")
func menu() -> void:
	boot.score._shown = {"hill": true}; Game.progress.started = true; Game.progress.checkpoint = "flame1"; Game.progress.flags["flame1"] = true; boot.ui.fake_save = true; await boot.to_title(); await secs(1.2); await key(KEY_ENTER); await secs(1.0); await snap(); ok(boot.ui.top().cur().get("id", "") == "continue", "menu stands on " + String(boot.ui.top().cur().get("id", "?"))); await key(KEY_ENTER)
	await until(func() -> bool: return Game.state == Game.State.PLAYING and not boot.busy, 12.0, "Continue"); await secs(3.4); var c := Game.checkpoint_xf().origin; ok(Game.player.global_position.distance_to(c) < 2.5 and Game.player.st == Player.S.FREE, "he rises at the flame, %.1f m, music %s" % [Game.player.global_position.distance_to(c), Sfx.music_name]); await snap()
	await act("pause"); await secs(0.8); ok(get_tree().paused and Game.state == Game.State.MENU, "pause holds the world"); await snap(); await key(KEY_ESCAPE); await secs(0.8); ok(not get_tree().paused and Game.state == Game.State.PLAYING, "Escape resumes")
	Game.test_mode = false; boot.ui.notification(NOTIFICATION_APPLICATION_FOCUS_OUT); Game.test_mode = true; await secs(0.8); ok(get_tree().paused, "losing the focus pauses"); await key(KEY_ESCAPE); await secs(0.8); ok(not get_tree().paused, "and Escape resumes")
	boot._meet(); await until(func() -> bool: return D.busy and D.T > 2.0, 6.0, "a scene runs"); var T := D.T; boot.focus(false); await secs(1.0); ok(D.T - T < 0.1 and get_tree().paused, "focus lost in a scene: it waits (went on %.2f s)" % (D.T - T)); boot.focus(true); await secs(1.0); ok(D.T - T > 0.8 and not get_tree().paused, "and goes on (%.2f s)" % (D.T - T)); D.skip(); await until(func() -> bool: return not boot.busy, 4.0, "scene over"); await secs(0.5); ok(Game.state == Game.State.PLAYING and not get_tree().paused, "control after it")
func _sheet() -> void:
	if imgs.is_empty(): return
	var W := int(A.w); var H := W * 9 / 16; var c := int(A.cols); var sh := Image.create(W * c, H * ceili(float(imgs.size()) / c), false, Image.FORMAT_RGB8)
	for i in imgs.size(): imgs[i].convert(Image.FORMAT_RGB8); sh.blit_rect(imgs[i], Rect2i(0, 0, W, H), Vector2i(i % c * W, i / c * H))
	DirAccess.make_dir_recursive_absolute("user://shots"); sh.save_jpg("user://shots/%s.jpg" % A.out, 0.9)
