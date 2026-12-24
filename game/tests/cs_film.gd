extends Node
## Flow reel for --write-movie: runs the real game and prints the movie frames where each part worth seeing begins (ON) and ends (OFF); the rest is muted and cut away with ffmpeg.
## Only the opening may be fast-forwarded: the clips of the seraph run on their own clock, so his scenes always play in real time.
##   -- [--parts=TABCDE]   O the whole opening (alone or with T), I with C or D: the whole scene instead of its end;   T title, A the disc closes, B the grave and the first steps, C the seraph rises and the fight begins, D he burns, E the last blow
var boot: Boot; var D: Director; var parts := "TABCD"
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--parts="): parts = a.substr(8)
	AudioServer.set_bus_mute(0, true); boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); add_child(boot); await boot.at_title; D = boot.director; print("title at frame ", Engine.get_frames_drawn())
	if parts.contains("T"): await secs(0.6); _on("T"); await secs(7.6); _off("T")
	if parts.contains("O"): # the whole opening at its real pace, up to his first steps
		boot._on_new(); await _busy(); _on("O"); await _until(77.9); var q := Game.player; await secs(0.35); q.auto = {"world": true, "move": Vector2(0.10, -0.85)}; await secs(3.6); q.auto = {}; _off("O"); get_tree().quit(); return
	if parts.contains("A") or parts.contains("B"):
		boot._on_new(); await _busy()
		if parts.contains("A"): await _to(28.4, 21.5); await _until(36.35); _off("A")
		if parts.contains("B"): await _to(63.15, INF); await _until(77.9); var p := Game.player; await secs(0.35); p.auto = {"world": true, "move": Vector2(0.10, -0.85)}; await secs(3.2); p.auto = {}; _off("B")
		else: D.skip()
	else: boot._on_continue(); await boot.in_game
	while boot.busy: await get_tree().process_frame
	if parts.contains("C") or parts.contains("D") or parts.contains("E"):
		boot.score._shown = {"arena": true, "hill": true}; var g: Node3D = Game.world.get("fog_gate"); Game.player.revive(CineBoss.facing(CineBoss._floor(g.global_position + g.global_basis.z * 1.5), CineBoss.flat(g.global_basis.z)))
		await secs(7.0 if parts.contains("I") else 0.5); if not boot._fight: boot._meet()
		await _busy()
		if not parts.contains("C"): D.skip()
		else: await _until(0.05 if parts.contains("I") else 15.6); _on("C"); await _until(29.85); await _fight(3.0); _off("C")
		while boot.busy: await get_tree().process_frame
	if parts.contains("D"):
		await secs(0.4); (Game.boss as Boss)._break_phase(); await _busy(); await _until(0.05 if parts.contains("I") else 10.4); _on("D"); await _until(16.65); await _fight(2.0); _off("D")
	if parts.contains("E"):
		await secs(0.4); var b := Game.boss as Boss; if b.phase != 2: b.ignite(); b.begin_phase2(); Game.world.set_mood("arena2", 0.0); Game.world.fire_ring(true); await secs(1.5)
		b.dead = true; b.hp = 0.0; b.on_death(null); await _busy(); await _until(5.0); _on("E"); await _until(24.6); _off("E")
	get_tree().quit()
func secs(t: float) -> void: await get_tree().create_timer(t).timeout
func _on(n: String) -> void: AudioServer.set_bus_mute(0, false); print("ON ", n, " ", Engine.get_frames_drawn(), " T=", snappedf(D.T, 0.01))
func _busy() -> void: while not D.busy: await get_tree().process_frame
func _until(t: float) -> void: while D.busy and D.T < t: await get_tree().process_frame
func _to(t: float, voice: float) -> void:
	D.speed = 30.0
	while D.T < t - 0.55: await get_tree().process_frame
	D.speed = 1.0; var m := Sfx._mus[Sfx._cur]; if D.cur.music != "" and m.playing: m.seek(D.T - D.cur.music_at + D.cur.music_from)
	if voice < INF: for q: Node in [Voice._p2, Voice._p3]: if q.get("playing"): q.call("seek", D.T - voice)
	while D.T < t: await get_tree().process_frame
	_on("AB")
func _off(n: String) -> void: print("OFF ", n, " ", Engine.get_frames_drawn()); AudioServer.set_bus_mute(0, true)
func _fight(t: float) -> void: ## a few honest seconds of play: close in, roll through, answer
	var p := Game.player; Game.cam.set_lock(Game.boss); p.auto = {"move": Vector2(0.45, -0.9)}; await secs(t * 0.42); await _press("dodge", Vector2(0.8, -0.6)); await secs(t * 0.24); await _press("attack", Vector2(0, -1)); await secs(t * 0.34); p.auto = {}; Game.cam.set_lock(null)
func _press(a: String, m: Vector2) -> void: Game.player.auto = {"move": m, "press": {a: true}}; await get_tree().physics_frame; await get_tree().process_frame; Game.player.auto = {"move": m}
