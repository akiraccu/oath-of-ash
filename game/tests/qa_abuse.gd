extends "res://tests/qa_flow.gd"
## Attack on the flow. Same options as qa_flow; parts: deaths  twice  fightquit  pauses  scenes  settings  rush  leaks  pads. Start each with a fresh --save file (seeded here).
func seed_(cp: String, fl: Array = [], ash := 0) -> void: ## a save as if he had come this far, then Continue
	Game.progress = Game.fresh(); Game.progress.started = true; Game.progress.checkpoint = cp; Game.progress.ash = ash
	for k: String in fl: Game.progress.flags[k] = true
	Game.save()
func at(k: String) -> Vector3: return CineBoss.mark(k, Transform3D()).origin
func put(v: Vector3) -> void: var p := Game.player; p.global_position = v; p.velocity = Vector3.ZERO; p.air_time = 0.0; Game.cam.snap(); await f(6)
func enter(cp: String, fl: Array = [], ash := 0) -> void: ## rebuild the title from the seeded save so that the world reads the flags
	seed_(cp, fl, ash); boot.busy = false; boot.to_title(); await boot.at_title; await cont()
func reborn(tag: String) -> void:
	await until(func() -> bool: return Game.state == Game.State.DEAD, 25.0, tag + ": he dies"); await until(func() -> bool: return Game.state == Game.State.PLAYING, 14.0, tag + ": back"); await until(func() -> bool: return Game.player.st == Player.S.FREE, 6.0, tag + ": on his feet", true)
	var p := Game.player; ok(p.hp == p.max_hp and p.global_position.distance_to(Game.checkpoint_xf().origin) < 1.5 and not p.invulnerable and Game.cam.lock == null and not Game.cam.cine, "%s: whole, at '%s', camera his, lost ash %d at %s" % [tag, Game.progress.checkpoint, int(Game.progress.lost_ash), Game.progress.lost_pos]); await controls_live(tag)
	ok(ui.hud.vis > 0.5 or p.hp == p.max_hp, "HUD"); await until(func() -> bool: return fade_a == 0.0 and ui.fader.get("a") != 1.0, 3.0, "picture", true)
func hurt(d: float, kind := &"slash") -> int: var p := Game.player; return p.receive_hit(HitInfo.make(null, {"damage": d, "poise": 60.0, "kind": kind, "point": p.lock_point(), "normal": Vector3.BACK, "dir": Vector3.FORWARD}))
func hit_boss(d: float) -> int: var b := Game.boss; return b.receive_hit(HitInfo.make(Game.player, {"damage": d, "poise": 1.0, "kind": &"slash", "point": b.lock_point(), "normal": Vector3.BACK, "dir": Vector3.FORWARD}))

func deaths() -> void:
	await enter("flame1", ["flame1"], 300); fights = false; hush = false
	await put(Vector3(-6.6, 9.4, 126.4)); await reborn("bones"); ok(is_instance_valid(Game.world.stain), "the ash lies there")
	await put(Vector3(6.5, 1.0, 60)); steer(Vector3(1, 0, 0), true); await secs(1.5); release_all(); var y := Game.player.global_position.y; say("beside the bridge y %.1f" % y); await put(Vector3(40, -5, 60)); await reborn("fall"); say("stain at %s" % (Game.world.stain.global_position if is_instance_valid(Game.world.stain) else Vector3.INF))
	Game.world.fog_gate.interact(Game.player) if false else null
	await enter("flame2", ["flame1", "flame2", "elite_dead"], 500); await to_mist(); ok(hurt(9999.0) == HitInfo.Result.IGNORED, "nothing can kill him in the mist"); await scene("meeting", 45.0, false); await secs(1.0); var b := Game.boss as Boss
	await reborn("phase 1"); ok(b.ai == Boss.A.DORMANT and b.phase == 1 and not ui.boss_bar.visible or ui.boss_bar.modulate.a < 0.05, "seraph back at the altar, ai %d phase %d bar %s music '%s'" % [b.ai, b.phase, ui.boss_bar.visible, Sfx.music_name])
	await to_mist(); await scene("meeting again", 12.0, true); await secs(0.6); ok(Sfx.music_name == "boss1" and b.ai != Boss.A.DORMANT, "second try runs")
	say("- dead in the frame before the first bar empties"); hurt(9999.0); await f(1); hit_boss(9999.0); await f(2); say("  boss phase %d ai %d hp %.0f, busy %s" % [b.phase, b.ai, b.hp, D.busy]); await reborn("both at the change"); ok(b.phase == 1 and not b.burning and b.ai == Boss.A.DORMANT, "seraph whole again: phase %d burning %s ai %d hp %.0f" % [b.phase, b.burning, b.ai, b.hp])
	await to_mist(); await scene("meeting again", 12.0, true); await secs(0.6); hit_boss(9999.0); await until(func() -> bool: return D.busy, 4.0, "phase scene"); await secs(1.0); ok(hurt(9999.0) == HitInfo.Result.IGNORED, "nothing kills him in the scene"); await scene("burning", 30.0, true); await secs(0.6)
	await reborn("phase 2"); ok(b.phase == 1 and not b.burning, "phase one again"); await to_mist(); await scene("meeting again", 12.0, true); await secs(0.6); hit_boss(9999.0); await scene("burning again", 14.0, true); await secs(0.4); ok(b.phase == 2, "phase 2")
	say("- both fall in the same moment"); Game.progress.ash = 777; hurt(9999.0); await secs(0.8); hit_boss(9999.0); await secs(0.2); ok(b.dead, "seraph dead"); await scene("victory", 40.0, false); await secs(0.5); ok(not Game.player.dead and Game.player.st != Player.S.DEAD and int(Game.progress.ash) >= 777, "he lives, ash %d" % int(Game.progress.ash)); await controls_live("after the double fall"); await secs(6.0); ok(Game.state == Game.State.PLAYING and is_instance_valid(boot.altar), "nothing wakes up late, altar there")
	hurt(9999.0); await reborn("after the victory"); ok(is_instance_valid(boot.altar) and boot.altar.enabled and Game.world.fog_gate.body.collision_layer == 0, "the way to the altar stays open"); say("music '%s'" % Sfx.music_name)
func twice() -> void:
	await enter("flame1", ["flame1"], 640); fights = false; await put(Vector3(-2, 1.5, 88)); hurt(9999.0); await reborn("first"); ok(int(Game.progress.lost_ash) == 640 and int(Game.progress.ash) == 0, "640 lie on the ground"); Game.add_ash(50); await put(Vector3(2, 1.5, 88)); hurt(9999.0); await reborn("second"); ok(int(Game.progress.lost_ash) == 50, "only the last 50 lie there"); await f(3); var n := 0
	for c: Node in Game.world.get_children(): if c is AshStain: n += 1
	ok(n == 1, "%d stain" % n); hurt(9999.0); await reborn("third, nothing on him"); ok(int(Game.progress.lost_ash) == 0 and not is_instance_valid(Game.world.stain), "all gone, no stain")
	Game.add_ash(90); await put(Vector3(-1, 1.2, 90)); hurt(9999.0); await reborn("fourth"); await quit_title(); await cont(); ok(is_instance_valid(Game.world.stain), "stain there after Continue"); var s: Vector3 = Game.world.stain.global_position; await go(Vector2(s.x, s.z), false, 0.6); await secs(0.4); ok(int(Game.progress.ash) == 90 and int(Game.progress.lost_ash) == 0, "ash %d back" % int(Game.progress.ash))
func fightquit() -> void:
	await enter("flame2", ["flame1", "flame2", "elite_dead"], 100); fights = false
	for i in 3:
		say("- round %d" % (i + 1)); await to_mist(); await scene("meeting", 45.0, false); await secs(1.0 + i * 1.7); if i == 1: hit_boss(9999.0); await scene("burning", 30.0, false); await secs(0.7)
		await tap("lock"); press("attack", true); await secs(0.2); await tap("pause"); press("attack", false); await secs(0.4); if not ok(ui.top() is UiPause, "pause in the fight"): return
		await pick("title"); await secs(0.4); await nav("right"); await nav("ok"); await boot.at_title; await secs(1.0); ok(Game.state == Game.State.TITLE and Sfx.music_name == "title", "title, music '%s', world of %d nodes" % [Sfx.music_name, get_tree().get_node_count()]); await cont(); ok((Game.boss as Boss).ai == Boss.A.DORMANT and not ui.boss_bar.visible or ui.boss_bar.modulate.a < 0.05, "he sleeps again, no bar")
func pauses() -> void: ## the pause key in every state he can be in, then five seconds of nothing: nothing may move, everything goes on
	await enter("flame1", ["flame1", "flame2", "elite_dead"], 100); fights = false; var p := Game.player; p.owned.append("gs"); p.owned.append("kt")
	for q: Array in [["standing", func() -> void: pass, 0.0], ["running", func() -> void: steer(Vector3(0, 0, -1), true), 0.5], ["rolling", func() -> void: await tap("dodge"), 0.15], ["swinging", func() -> void: await tap("attack"), 0.25], ["heavy, held", func() -> void: press("heavy", true), 0.4], ["guarding", func() -> void: press("guard", true), 0.3], ["swapping", func() -> void: await tap("weapon_next"), 0.15], ["drinking", func() -> void: p.hp = 40.0; await tap("heal"), 0.4], ["arts", func() -> void: await tap("art"), 0.3], ["hit", func() -> void: hurt(1.0), 0.1], ["falling", func() -> void: p.global_position.y += 5.0, 0.3]]:
		await until(func() -> bool: return p.st == Player.S.FREE and p.swapping < 0.0 and p.drinking < 0.0, 6.0, "free", true); p.hp = maxf(p.hp, 60.0); await (q[1] as Callable).call(); await secs(q[2]); var c := p.rig.clip; await tap("pause"); await f(3)
		if not ok(get_tree().paused and ui.top() is UiPause, "pause while " + q[0]): continue
		var o := p.global_position; var h := p.rig.time; await secs(1.5); ok(o == p.global_position and p.rig.clip == c or p.rig.clip == &"", "nothing moves (%s)" % c) if absf(p.rig.time - h) < 0.05 else ok(false, "clip runs in the pause"); release_all(); await nav("back"); await until(func() -> bool: return Game.state == Game.State.PLAYING, 3.0, "goes on", true); await secs(0.2)
	await until(func() -> bool: return p.st == Player.S.FREE, 6.0, "free at the end")
	say("- menus at the wrong moment"); var fl: Oathflame = Game.world.flames.flame1; var seat: Vector3 = Game.world.checkpoints.flame1.origin; await put(seat); await face(fl.global_position - p.global_position); release_all(); await secs(0.3); await tap("interact"); await secs(0.3); await tap("pause"); await f(3); ok(ui.top() == null and Game.resting, "no pause while he sits down"); ok(hurt(9999.0) == HitInfo.Result.IGNORED, "nothing kills him there"); await until(func() -> bool: return ui.top() is UiRest, 4.0, "rest menu"); await secs(0.4); await nav("back"); await f(2); await tap("pause"); await tap("interact"); await secs(0.3); await tap("pause"); await until(func() -> bool: return not Game.resting, 5.0, "stands"); await secs(0.4); ok(ui.stack.is_empty() and Game.state == Game.State.PLAYING, "no menu left over"); await controls_live("after rest")
	say("- interact and pause in the same frame"); await until(func() -> bool: return p.st == Player.S.FREE, 4.0, "free", true); await put(seat); await face(fl.global_position - p.global_position); release_all(); await secs(0.3); press("interact", true); press("pause", true); await f(3); press("interact", false); press("pause", false); await secs(2.5); say("  state %d resting %s top %s" % [Game.state, Game.resting, ui.top()])
	for i in 4: if ui.top(): await nav("back"); await secs(0.6)
	await until(func() -> bool: return not Game.resting and Game.state == Game.State.PLAYING and p.st == Player.S.FREE, 8.0, "all closed"); await controls_live("after both")
	say("- pause in the dead"); hurt(9999.0); await secs(0.5); await tap("pause"); ok(ui.top() == null, "no pause while he dies"); await reborn("after that"); await tap("pause", 2); await tap("pause", 2); await secs(1.0); say("  double tap: state %d top %s" % [Game.state, ui.top()]); if ui.top(): await nav("back"); await secs(0.6)
	ok(Game.state == Game.State.PLAYING, "plays"); await controls_live("at the end")
func scenes() -> void: ## every cutscene skipped at random moments
	for i in int(A.get("n", "3")):
		seed_("flame2", ["flame1", "flame2", "elite_dead"], 100); boot.busy = false; boot.to_title(); await boot.at_title; await open_title(); await pick("new"); await secs(0.3); await nav("right"); await nav("ok"); await _cut("opening", 78.0); ok(Game.state == Game.State.PLAYING and Game.player.global_position.distance_to(Game.world.spawn.origin) < 3.0, "stands at the grave, %.1f m from the spawn" % Game.player.global_position.distance_to(Game.world.spawn.origin)); await until(func() -> bool: return Game.player.st == Player.S.FREE, 4.0, "free", true); await controls_live("opening")
		await enter("flame2", ["flame1", "flame2", "elite_dead"], 100); fights = false; await to_mist(); await _cut("meeting", 29.0); await controls_live("meeting"); hit_boss(9999.0); await _cut("burning", 16.0); ok((Game.boss as Boss).phase == 2, "phase 2"); await controls_live("burning"); (Game.player as Player).hp = 100.0; hit_boss(9999.0); await _cut("victory", 24.0); await controls_live("victory"); await put(at("altar") + Vector3(0, 0.1, 2.0)); await face(Vector3(0, 0, -1)); release_all(); await secs(0.2); await use("light"); await until(func() -> bool: return D.busy, 6.0, "ending"); await secs(rng.randf() * 60.0); press("skip", true); await secs(0.9); press("skip", false); await until(func() -> bool: return is_instance_valid(ui.credits), 90.0, "credits"); await secs(rng.randf() * 4.0); await nav("back"); await boot.at_title; await secs(0.5)
func _cut(n: String, L: float) -> void:
	if not await until(func() -> bool: return D.busy, 14.0, n + " starts", true): return
	var w := rng.randf() * L; while D.busy and D.T < w: await f(1)
	press("skip", true); await until(func() -> bool: return not D.busy, 2.5, "%s skipped at %.1f" % [n, w]); press("skip", false); await until(func() -> bool: return not boot.busy, 3.0, "handed over", true); await secs(0.6); ok(not Game.cam.cine and not box and Game.player.visible and (not Voice.speaking() or Voice.bark(Voice.current)) and fade_a == 0.0 and Engine.time_scale == 1.0, "camera, bars, voice, fade, time given back (line '%s' cine %s box %s vis %s voice %s fade %.1f ts %.1f)" % [Voice.current if Voice.speaking() else "", Game.cam.cine, box, Game.player.visible, Voice.speaking(), fade_a, Engine.time_scale])
func rush() -> void: ## never lifts the sword: from the first flame to the mist at a run
	await enter("flame1", ["flame1"], 0); fights = false; var d0 := int(Game.progress.deaths); await path(UP, true); say("ran past everybody, hp %.0f, deaths %d" % [Game.player.hp, int(Game.progress.deaths) - d0]); await to_mist(); ok(D.busy or Game.world.fog_gate.busy or boot.busy, "into the mist with the pack behind him"); await scene("meeting", 45.0, false); await secs(1.0); var n := 0
	for e: Enemy in Game.world.enemies: if not e.dead and e.global_position.z < -110.0: n += 1
	ok(n == 0, "%d of them followed into the nave" % n); ok(Game.state == Game.State.PLAYING, "fight runs")
func leaks() -> void: ## title and back, over and over
	seed_("flame1", ["flame1"]); boot.busy = false; boot.to_title(); await boot.at_title; var o0 := 0; var n0 := 0
	for i in int(A.get("n", "5")): await cont(); await secs(0.5); await quit_title(); await secs(0.5); var o := int(Performance.get_monitor(Performance.OBJECT_COUNT)); var n := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)); var r := int(Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT)); var orp := int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)); say("  objects %d (%+d) nodes %d (%+d) resources %d orphans %d mem %.1f MB" % [o, o - o0, n, n - n0, r, orp, OS.get_static_memory_usage() / 1048576.0]); o0 = o; n0 = n
func nodes() -> void: ## which nodes stay
	seed_("flame1", ["flame1"]); boot.busy = false; boot.to_title(); await boot.at_title; var old := {}
	for i in 3:
		await cont(); await secs(0.5); await quit_title(); await secs(0.5); var now := {}; _count(get_tree().root, "", now); print("-- round ", i)
		for k: String in now: if i > 0 and now[k] != old.get(k, 0): print("   %+d %s" % [now[k] - int(old.get(k, 0)), k])
		old = now
func _count(n: Node, path_: String, o: Dictionary) -> void:
	var nm: String = path_ + "/" + (String(n.name) if not "@" in String(n.name) else n.get_class()) + (":" + String((n.get_script() as Script).resource_path).get_file() if n.get_script() else ""); if nm.length() > 220: return
	o[nm] = int(o.get(nm, 0)) + 1
	for c: Node in n.get_children(true): _count(c, nm, o)
func settings() -> void: ## every setting, both ways, from the pause menu while the seraph fights; the player's own settings file comes back afterwards
	var had := FileAccess.file_exists(Settings.PATH); var mine := FileAccess.get_file_as_bytes(Settings.PATH); var was: Dictionary = Settings.v.duplicate(); await _sweep(); A.erase("god"); Game.player.invulnerable = false
	Settings.v = was; Settings.apply(); Settings.changed.emit() # whatever went wrong in the sweep
	if had: var fl := FileAccess.open(Settings.PATH, FileAccess.WRITE); fl.store_buffer(mine); fl.close()
	else: DirAccess.remove_absolute(ProjectSettings.globalize_path(Settings.PATH))
func _sweep() -> void:
	await enter("flame2", ["flame1", "flame2", "elite_dead"], 100); fights = false; await to_mist(); await scene("meeting", 45.0, false); await secs(0.5); A["god"] = "1"; await tap("pause"); await secs(0.4); await pick("settings"); await secs(0.4)
	for tb in 4:
		var m := ui.top() as UiSettings; var ids: Array = m.items.map(func(e: Dictionary) -> String: return e.id if e.kind != "button" else ""); say("tab %d %s" % [tb, ids])
		for id: String in ids:
			if id == "": continue
			var bad0 := bad
			for i in 4: if not (ui.top() as UiSettings).items.any(func(e: Dictionary) -> bool: return e.id == id): await nav("tab"); await f(4)
			for i in 12: if cur() != id: await nav("down")
			var before: Variant = Settings.v[id]; await nav("right"); var up: Variant = Settings.v[id]; await nav("left"); await nav("left"); var dn: Variant = Settings.v[id]
			if up == before and dn == before: ok(false, "%s does not change (%s)" % [id, before])
			for q: String in ["back", "back"]: await nav(q); await secs(0.35)
			if not ok(Game.state == Game.State.PLAYING, "%s live: %s / %s / %s" % [id, before, up, dn]): return
			steer(Vector3(1, 0, 0)); await secs(0.35); release_all(); await snap(); await tap("pause"); await secs(0.35); await pick("settings"); await secs(0.35)
			if bad > bad0 + 1: return
		await nav("tab"); await f(4)
	await nav("back"); await secs(0.4); await nav("back"); await secs(0.4); ok(Game.state == Game.State.PLAYING, "plays on")
func around() -> void: ## eight looks from where he starts, with the mouse
	seed_("", []); boot.busy = false; boot.to_title(); await boot.at_title; await cont(); await secs(3.0)
	for i in 8:
		var w := Vector3(0, 0, -1).rotated(Vector3.UP, i * PI / 4.0)
		for j in 90: look(w); await f(1)
		await snap()
func focus() -> void: ## the player looks at another window: in every scene, twice, once with the skip key pressed meanwhile
	await enter("flame2", ["flame1", "flame2", "elite_dead"], 100); fights = false; await to_mist(); await until(func() -> bool: return D.busy, 12.0, "scene", true); await secs(3.0); await _away("meeting"); await _away("meeting", true); await until(func() -> bool: return not boot.busy, 5.0, "skipped after coming back"); await controls_live("meeting")
	hit_boss(9999.0); await until(func() -> bool: return D.busy, 4.0, "scene", true); await secs(6.0); await _away("burning"); await until(func() -> bool: return not boot.busy, 20.0, "runs to its end"); ok((Game.boss as Boss).phase == 2, "phase 2"); await controls_live("burning")
	boot.focus(false); await secs(0.5); ok(not get_tree().paused and Game.state == Game.State.PLAYING, "in play boot leaves it to the pause menu"); boot.focus(true); ui.open_pause(); await secs(0.4); ok(ui.top() is UiPause, "which opens"); await nav("back"); await until(func() -> bool: return Game.state == Game.State.PLAYING, 3.0, "goes on")
func _away(n: String, skip := false) -> void:
	boot.focus(false); await f(2); var T0 := D.T; var x := Game.cam.cam.global_transform; hush = true
	if skip: press("skip", true); await secs(1.0); press("skip", false)
	await secs(2.0); hush = false; ok(D.T == T0 and Game.cam.cam.global_transform == x and get_tree().paused, "%s stands still at %.1f" % [n, T0]); boot.focus(true); await secs(0.5); ok(D.T > T0 or not D.busy, "and goes on")
func still() -> void: ## he only stands there, a metre from the first of the dead
	await enter("flame1", ["flame1"], 300); fights = false; await put(Vector3(-6.9, 9.6, 129.5))
	for i in 24:
		await secs(0.5); var p := Game.player
		for e: Enemy in Game.world.enemies: if e.global_position.distance_to(p.global_position) < 9.0: print("  %.1f %s ai %d clip %s d %.2f y %+.2f facing %.2f hp %.0f / he %s hp %.0f at %s" % [T, e.kind, e.ai, e.rig.clip, e.global_position.distance_to(p.global_position), e.global_position.y - p.global_position.y, e.global_basis.z.dot((p.global_position - e.global_position).normalized()), e.hp, Player.S.keys()[p.st], p.hp, p.global_position])
func meets() -> void: ## the meeting skipped at many moments: which line is heard afterwards?
	for i in int(A.get("n", "8")):
		await enter("flame2", ["flame1", "flame2", "elite_dead"], 100); fights = false; await to_mist(); await _cut("meeting", 29.0)
		for k in 8: await secs(0.25); if Voice.speaking(): say("  hears %s, left %.2f, boss t %.1f ai %d, he %s" % [Voice.current, Voice._left, (Game.boss as Boss).t, (Game.boss as Boss).ai, Player.S.keys()[Game.player.st]]); break
func grace() -> void: ## how long is he left alone once the keys are his again: skipped early, skipped late, second visit; he stands still
	for i in int(A.get("n", "6")):
		await enter("flame2", ["flame1", "flame2", "elite_dead"] + (["boss_met"] if i % 2 else []), 100); fights = false; Game.player.hp = Game.player.max_hp; await to_mist(); await until(func() -> bool: return D.busy, 14.0, "scene", true)
		var w := rng.randf() * (24.0 if i % 2 == 0 else 0.1); while D.busy and D.T < w: await f(1)
		if i % 2 == 0: press("skip", true)
		await until(func() -> bool: return Game.can_control() and not D.busy, 20.0, "his", true); press("skip", false); release_all(); var b := Game.boss as Boss; var t0 := T; var t1 := -1.0; var c := ""; var d0 := b.global_position.distance_to(Game.player.global_position); var h0 := Game.player.hp
		while T - t0 < 8.0 and Game.player.hp >= h0 and not Game.player.dead:
			if t1 < 0.0 and b.rig.clip != &"": t1 = T - t0; c = b.rig.clip
			await f(1)
		say("  %s at %.1f: %.1f m apart, first move %s after %.2f s, first wound after %.2f s" % ["again" if i % 2 else "first", w, d0, c, t1, T - t0])
