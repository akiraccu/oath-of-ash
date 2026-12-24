extends "res://tests/qa_flow.gd"
## The full-run film: one journey from the title to the ending in four parts, every scene watched in full, real keys on the road, the expert of qa_boss_bot against the seraph at normal strength.
##   --part=f_hill|f_ward|f_steps|f_boss --save=user://lead_x.json --mul=4 [--seed=1] [--skill=expert]      prints MARK <second of the film> <label> for the cut
const Duelist := preload("res://tests/qa_boss_bot.gd")
func mark(s: String) -> void: print("MARK %7.2f %s" % [Engine.get_process_frames() / 60.0, s])
func strong() -> void:
	var s: Dictionary = Game.progress.stats
	if A.part == "f_boss": s.vigor = 2; s.strength = 1
	else: s.strength = maxi(int(s.strength), int(A.mul)); s.vigor = maxi(int(s.vigor), int(A.mul))
	Game.player.apply_stats(true)
func next_swing(p: Player) -> String:
	var r := rng.randf()
	if r < 0.16 and p.sp > 45.0: return "heavy"
	if r < 0.27 and p.sp > 40.0 and float(p.get("fp") if p.get("fp") != null else 0.0) > 30.0: return "art"
	return "attack"
func fight(e: Combatant, lim := 75.0) -> bool:
	if e is Boss: return await super(e, lim)
	var t0 := T; var p := Game.player; var wait := 0.0; var plan := ""; var held_ := 0.0; var who := String(e.get("kind")); var hp0 := p.hp; mark("fight " + who)
	while T - t0 < lim:
		if Game.state != Game.State.PLAYING: release_all(); died = Game.state == Game.State.DEAD; return Game.state != Game.State.DEAD
		if not is_instance_valid(e) or e.dead: break
		var L := e.global_position.distance_to(p.global_position); if L > 16.0 or not int(e.get("ai")) in HOT and int(e.get("ai")) != Enemy.A.VICTIM: break
		if int(e.get("ai")) == Enemy.A.VICTIM: await f(1); continue
		var d := get_process_delta_time(); var to := (e.global_position - p.global_position).slide(Vector3.UP).normalized(); wait -= d
		if Game.cam.lock == null and L < 14.0 and wait <= 0.0: await tap("lock"); wait = 0.25; continue
		if int(e.get("ai")) == Enemy.A.PARRIED and L < 3.0: press("guard", false); steer(to if L > 1.7 else Vector3.ZERO); if L < 2.2 and wait <= 0.0 and p.st == Player.S.FREE: wait = 0.4; await tap("attack"); await f(20)
		if int(e.get("ai")) == Enemy.A.PARRIED: await f(1); continue
		var soon := INF; for c: Combatant in Combat.actors: if is_instance_valid(c) and c.team != 0 and not c.dead and c.global_position.distance_to(p.global_position) < 5.0 + c.body_radius * 2.0: soon = minf(soon, eta(c))
		if soon > 1.2: plan = ""
		if soon < 1.0 and plan == "": var r := rng.randf(); plan = ("parry" if r < 0.3 else ("guard" if r < 0.58 else "roll")) if p.weapon == "ls" else ("guard" if p.weapon == "kt" and r < 0.5 else "roll")
		if held_ > 0.0:
			held_ -= d; steer(Vector3.ZERO); if held_ <= 0.0: press("guard", false); plan = ""
			await f(1); continue
		if p.st in [Player.S.FREE, Player.S.ATTACK]:
			if plan == "roll" and soon < 0.24 and p.sp > 5.0: plan = "done"; _dodging = true; steer(to if rng.randf() < 0.6 else to.cross(Vector3.UP) * (1.0 if rng.randf() < 0.5 else -1.0)); await tap("dodge", 4); _dodging = false; await f(14); continue
			if plan == "guard" and soon < (0.13 if p.weapon == "kt" else 0.4): plan = "done"; steer(Vector3.ZERO); press("guard", true); held_ = maxf(soon, 0.0) + 0.5; continue
			if plan == "parry" and soon < 0.175 and p.st == Player.S.FREE: plan = "done"; await tap("parry", 2); await f(10); continue
		if p.hp < p.max_hp * 0.5 and p.flasks > 0 and p.drinking < 0.0 and soon > 1.0 and p.st == Player.S.FREE: await tap("heal"); steer(-to); await f(40); continue
		if L > 1.9 + e.body_radius * 0.6: steer(to, L > 7.0)
		else:
			steer(Vector3.ZERO)
			if wait <= 0.0 and p.sp > 24.0 and soon > 0.55: wait = 0.24; await tap(next_swing(p), 2); continue
		await f(1)
	release_all(); var won := not is_instance_valid(e) or e.dead
	if won: kills += 1; mark("won, hp %.0f -> %.0f, flasks %d" % [hp0, p.hp, p.flasks]); await secs(0.5)
	if Game.cam.lock and foe() == null: await tap("lock")
	return true
func gaze(dir: Vector3, s: float) -> void: ## stands and lets the lens drift to a view
	release_all(); var e := T + s
	while T < e: look(dir); await f(1)
func f_hill() -> void:
	mark("title"); await secs(5.0); await nav("ok"); await secs(2.2); mark("new"); await nav("ok"); if ui.top() is UiConfirm: await secs(0.3); await nav("right"); await nav("ok")
	await scene("opening", 90.0, true); mark("play"); strong(); await secs(1.2)
	if not await go(Vector2(2.5, 151.2), false, 0.5): return
	await use("Read"); await secs(2.6); await tap("interact"); await secs(0.3)
	await path([Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-6.6, 134.2), Vector2(-7.0, 130), Vector2(-4, 122), Vector2(3.5, 115), Vector2(4, 108), Vector2(1, 101)]); mark("graves done"); await go(Vector2(-5.6, 95.9), false, 0.5)
	for i in 3:
		var od: Oldren = Game.world.oldren; await face(od.global_position - Game.player.global_position); release_all(); mark("speak"); await use("Speak"); await f(5); await until(func() -> bool: return not od._busy, 16.0, "he has finished", true); await secs(0.4)
	await path([Vector2(-5.2, 99.4), Vector2(-1.6, 99.4)]); mark("flame1"); await sit("flame1"); await pick("level"); await secs(0.8); await nav("right"); await secs(1.0); await nav("ok"); await secs(0.8); mark("levelled")
	if not ui.top() is UiRest: await nav("back"); await secs(0.4)
	await leave(); mark("hill over"); await secs(1.0); await quit_title()
func sit(id: String) -> void:
	var fl: Oathflame = Game.world.flames[id]; var g := fl.global_position; var seat: Vector3 = Game.world.checkpoints[id].origin; await go(Vector2(seat.x, seat.z), false, 0.5); await face(g - Game.player.global_position); release_all(); await secs(0.3)
	if not fl.lit: await use("Kindle"); await until(func() -> bool: return fl.lit and Game.player.st == Player.S.FREE, 9.0, "kindled"); await secs(1.6)
	await use("Rest"); await until(func() -> bool: return ui.top() is UiRest, 6.0, "rest menu"); await secs(1.2)
func leave() -> void:
	await pick("leave"); await until(func() -> bool: return not Game.resting and Game.player.st == Player.S.FREE, 6.0, "stands up again")
func f_ward() -> void:
	await cont(); await secs(0.6); mark("ward on"); await path([Vector2(0, 94), Vector2(0, 87), Vector2(0, 78)]); mark("bridge"); await path([Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22), Vector2(0, 13), Vector2(0, 2)], true); mark("ward"); await path([Vector2(-2.5, -4), Vector2(-5.2, -7.0)]); await face(Vector3(-0.6, 0, -1.1)); release_all(); await secs(0.2)
	if not Game.progress.weapons.has("gs"): mark("claymore"); await use("Claymore"); await until(func() -> bool: return Game.player.owned.has("gs") and Game.player.st == Player.S.FREE, 6.0, "claymore taken"); await secs(0.8)
	await tap("weapon_next"); await secs(1.6); var e := foe(14.0); if e: await fight(e)
	e = foe(14.0); if e: await fight(e)
	await path([Vector2(0, -4), Vector2(0, 0.5), Vector2(9, 1.5), Vector2(15.6, 8), Vector2(16, 13.7), Vector2(19.95, 13.7)]); mark("side stair"); await path([Vector2(19.95, 2.5), Vector2(19.95, -9), Vector2(23.8, -9.4), Vector2(24, 8), Vector2(24, 14.5)]); await secs(0.6); mark("rampart"); e = foe(12.0); if e: await fight(e)
	e = foe(12.0); if e: await fight(e)
	await go(Vector2(26.2, 20.3)); await face(Vector3(0.8, 0, 0.9)); release_all(); await secs(0.2); mark("katana"); await use("Yugiri"); await until(func() -> bool: return Game.player.owned.has("kt") and Game.player.st == Player.S.FREE, 6.0, "katana taken"); await secs(0.8); await tap("weapon_next"); await go(Vector2(24.0, 21.0)); await face(Vector3(0, 0, -1)); release_all(); await secs(0.8)
	for a: String in ["attack", "attack", "attack", "art"]: await tap(a, 2); await secs(0.55 if a == "attack" else 2.2)
	await secs(1.0); await go(Vector2(25.6, 18.6)); await gaze(Vector3(1, 0, 0.35), 3.0); mark("wall walk"); await path([Vector2(24, 25.2), Vector2(24, 28), Vector2(24, 60), Vector2(24, 88), Vector2(24.2, 96), Vector2(18, 94.4), Vector2(14.4, 94.2)], true); await face(Vector3(-1, 0, 0)); release_all(); mark("gate"); await use("gate"); await until(func() -> bool: return Game.world.gate.open and Game.world.gate.body.collision_layer == 0 and Game.player.st == Player.S.FREE, 8.0, "gate open"); await secs(1.4); mark("ward over")
	await path([Vector2(8, 94.6), Vector2(0, 95)]); await sit("flame1"); await leave(); await quit_title()
func f_steps() -> void:
	await cont(); if Game.player.weapon != "ls": await tap("weapon_1"); await secs(1.0)
	fights = false; await path([Vector2(0, 94), Vector2(0, 87), Vector2(0, 78), Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22), Vector2(0, 13), Vector2(0, 2)], true); fights = true; mark("steps on"); await path([Vector2(0.4, -8), Vector2(0, -18.5), Vector2(0, -27), Vector2(0, -38.5), Vector2(0, -51), Vector2(1.0, -57)])
	var v: Enemy = null; for e: Enemy in Game.world.enemies: if e.kind == "vigil": v = e
	mark("elite"); await secs(1.0); if v and not v.dead and Game.state == Game.State.PLAYING: ok(await fight(v, 150.0), "the elite falls")
	mark("elite down"); await path([Vector2(0, -69), Vector2(0, -77), Vector2(-7, -78.4)]); mark("flame2"); await sit("flame2"); mark("steps over"); await leave(); await quit_title()
func duel(b: Boss, ph: int) -> bool: ## the expert has the sword. false = the knight fell
	var p := Game.player; if Game.cam.lock == null: Game.cam.set_lock(b)
	var bot := Duelist.new(p, b); add_child(bot); bot.skill = String(A.get("skill", "expert")); bot.rng.seed = int(A.get("seed", "1")) * 31 + 7 + ph; bot.new_fight(); var t0 := T; hush = true
	var lg := func(_e: Node, dm: float, cr: bool) -> void: if A.has("log"): print("  %6.1f cut %.0f%s  %s %.2f  hero %s %s str %d  his hp %.0f/%.0f" % [T - t0, dm, " CRIT" if cr else "", b.rig.clip, b.rig.time, Player.S.keys()[p.st], p.rig.clip, int(Game.progress.stats.strength), b.hp, b.max_hp])
	Events.enemy_damaged.connect(lg)
	while is_instance_valid(b) and not b.dead and b.phase == ph and not D.busy and Game.state == Game.State.PLAYING:
		bot.step(get_process_delta_time()); if Game.cam.lock == null: Game.cam.set_lock(b)
		await f(1)
	Events.enemy_damaged.disconnect(lg); hush = false; p.auto = {}; bot.queue_free(); release_all(); mark("phase %d ends after %.0f s, hp %.0f, his %.0f, flasks %d" % [ph, T - t0, p.hp, b.hp, p.flasks]); return not p.dead
func f_boss() -> void:
	await cont(); await secs(0.6); mark("to the mist"); fights = false; var n := 0
	while n < 6:
		n += 1; await path([Vector2(-3, -82), Vector2(0, -85), Vector2(0, -92), Vector2(0, -106.6)], n > 1); await face(Vector3(0, 0, -1)); release_all(); mark("mist %d" % n); await use("mist"); await until(func() -> bool: return boot._fight and not D.busy and Game.state == Game.State.PLAYING and not boot.busy, 60.0, "the fight is on"); var b := Game.boss as Boss; mark("fight %d" % n)
		var up := await duel(b, 1)
		if up: await until(func() -> bool: return D.busy, 6.0, "burning starts", true); mark("burning"); await until(func() -> bool: return not D.busy and not boot.busy, 40.0, "burning over"); mark("phase 2"); up = await duel(b, 2)
		if up and b.dead: mark("felled"); break
		mark("he fell"); await until(func() -> bool: return Game.state == Game.State.PLAYING and Game.player.st == Player.S.FREE, 20.0, "back on his feet"); await secs(1.0)
	await until(func() -> bool: return D.busy, 12.0, "victory starts", true); mark("victory"); await until(func() -> bool: return not D.busy and not boot.busy, 60.0, "victory over"); mark("after victory"); await secs(1.6)
	var al := boot.altar.global_position; await go(Vector2(al.x, al.z + 1.9), false, 0.6); await face(Vector3(0, 0, -1)); release_all(); mark("altar"); await use("light"); await until(func() -> bool: return D.busy, 6.0, "ending starts"); mark("ending")
	await until(func() -> bool: return is_instance_valid(ui.credits), 90.0, "credits"); mark("credits"); await secs(14.0); mark("end")
