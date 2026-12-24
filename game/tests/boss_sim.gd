extends "res://tests/boss_stage.gd"
## Fights the boss over and over without drawing a pixel.   --skill=0.5 --fights=99 --secs=48 (wall) --seed=1 --perfect --phase=1|2 (start there) --weapon=ls
var bot: BossBot; var rows: Array = []; var moves := {}; var hurt := {}; var src := ""; var dead_time := 0.0; var worst_dead := 0.0; var idle_sum := 0.0; var fight_t := 0.0; var ph_t := [0.0, 0.0]; var dealt := 0.0; var stag := 0; var stuck := 0.0; var last_ai := -1; var got := 0; var dmg_in := 0.0; var p2_seen := 0; var stuck_n := {}
func _ready() -> void:
	parse({"skill": "0.5", "fights": "99", "secs": "48", "seed": "1", "phase": "1", "weapon": "ls"}); ground(); await cast(7.0, 1); Settings.v.shake = 0.0; b.rig.springs.active = false; p.rig.springs.active = false
	if args.weapon != "ls": p.give_weapon(args.weapon); p.equip(args.weapon, true)
	for q: Dictionary in Events.player_died.get_connections(): if (q.callable as Callable).get_object() == Game: Events.player_died.disconnect(q.callable) # the simulator respawns by itself
	bot = BossBot.new(p, b); add_child(bot); bot.skill = float(args.skill); bot.perfect = args.has("perfect"); bot.pacifist = args.has("pacifist"); bot.rng.seed = int(args.seed); b.rng.seed = int(args.seed) * 7 + 3
	b.moved.connect(func(c: StringName) -> void: moves[c] = int(moves.get(c, 0)) + 1; dead_time = 0.0)
	p.hit_received.connect(func(h: HitInfo, r: int) -> void:
		if r == HitInfo.Result.HIT and args.has("pacifist"): print("  hurt %7.1f by %-9s t %.2f  st %s rt %.2f  dist %.1f  haz %s" % [fight_t, b.cur, b.rig.time, Player.S.keys()[p.st], p.rig.time, b.dist(), str(b.magic.haz.map(func(z: BossMagic.Haz) -> String: return z.get_script().resource_path + "%.2f" % z.eta(p) if false else ("W" if z is BossMagic.Wave else ("A" if z is BossMagic.Arc else ("F" if z is BossMagic.Fissure else "b"))) + "%.2f" % z.eta(p)))])
		if r == HitInfo.Result.HIT: got += 1; dmg_in += h.damage; var k: String = b.cur if b.trace.active else ("magic/" + b.cur); hurt[k] = int(hurt.get(k, 0)) + 1)
	Events.boss_hp_changed.connect(func(_h: float, _m: float, dm: float) -> void: dealt += dm)
	Events.boss_defeated.connect(func(_x: Node) -> void: row("WIN"))
	bot.verbose = args.has("log")
	if args.has("log"): Events.enemy_damaged.connect(func(_e: Node, dm: float, _c: bool) -> void: print("   %6.2f     player hits for %.0f" % [fight_t, dm])); b.moved.connect(func(cl: StringName) -> void: print("%6.2f %-10s dist %.1f  boss %.0f  player %.0f st %.0f" % [fight_t, cl, b.dist(), b.hp, p.hp, p.sp])); p.hit_received.connect(func(h: HitInfo, r: int) -> void: print("   %6.2f     >> player %s %.0f by %s" % [fight_t, HitInfo.Result.keys()[r], h.damage, b.cur]))
	Engine.physics_ticks_per_second = 30; Vfx.set_process(false); var step := 1.0 / float(args.get("fps", "30")); var wall := Time.get_ticks_msec(); var n := 0; var f := 0; var game_s := 0.0
	while Time.get_ticks_msec() - wall < float(args.secs) * 1000.0 and n < int(args.fights):
		n += 1; new_fight()
		while not done and Time.get_ticks_msec() - wall < float(args.secs) * 1000.0:
			await get_tree().process_frame; f += 1; var d := get_process_delta_time(); game_s += d; bot.step(d); watch(d)
			if p.dead: row("dead")
			if fight_t > 900.0: row("TIMEOUT")
		if not done: print("... unfinished at %.0f s, phase %d, boss %.0f%%" % [fight_t, b.phase, 100.0 * b.hp / b.max_hp])
	print("\nsim %d frames = %.0f s of game in %.0f s" % [f, game_s, (Time.get_ticks_msec() - wall) / 1000.0]); print("moves ", moves); print("hurt by ", hurt)
	print("punish windows after a finished combo (s until his next move): phase 1 %s | phase 2 %s" % [quant(wins_[0]), quant(wins_[1])])
	print("hits taken %d (%.1f avg), rolls %d, staggers %d, longest lull %.1f s, stuck %s" % [got, dmg_in / maxf(got, 1), bot.log_rolls, stag, worst_dead, str(stuck_n)]); var wins := rows.filter(func(r: Array) -> bool: return r[0] == "WIN"); print("RESULT %d fights, %d wins, reached phase 2: %d" % [rows.size(), wins.size(), p2_seen]); get_tree().quit()
var log_ai := -1; var done := false; var saw2 := false
func new_fight() -> void:
	done = false; saw2 = false; fight_t = 0.0; ph_t = [0.0, 0.0]; dealt = 0.0; dead_time = 0.0; Game.progress.flags.erase("boss_dead"); Engine.time_scale = 1.0; b.reset(); p.revive(Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.02, 7.0))); p.flasks = 5; p.sp = 100.0; bot.forget_fight(); Combat.register(p)
	b.start_fight(); if int(args.phase) == 2: b.ignite(); b.begin_phase2(); b.hp = b.max_hp * float(args.get("hp", "1"))
var _blow := 0.0; var _had := false; var _mm := 0; var wins_ := [[], []]
func quant(a: Array) -> String:
	if a.is_empty(): return "-"
	a.sort(); return "n %d  p10 %.2f  median %.2f  p90 %.2f" % [a.size(), a[int(a.size() * 0.1)], a[a.size() / 2], a[int(a.size() * 0.9)]]
func watch(d: float) -> void:
	if b.ai == Boss.A.CINE or b.dead: return
	fight_t += d; ph_t[b.phase - 1] += d; if b.phase == 2 and not saw2: saw2 = true; p2_seen += 1
	# a window opens when the last blow of a combo is over and ends with his next move; the blow after it needs its own wind-up on top
	if b.ai == Boss.A.ATTACK and b.trace.active: _blow = fight_t; _had = _had or b.seq.is_empty()
	if b.moves_made != _mm:
		_mm = b.moves_made
		if _had and _blow > 0.0: wins_[b.phase - 1].append(fight_t - _blow)
		_had = false
	if b.ai == Boss.A.STAGGER and last_ai != Boss.A.STAGGER: stag += 1
	stuck = 0.0 if b.ai != last_ai else stuck + d; last_ai = b.ai
	if args.has("log") and b.ai != log_ai: log_ai = b.ai; print("%6.2f   -> %s" % [fight_t, Boss.A.keys()[b.ai]])
	if args.has("pacifist"): p.hp = p.max_hp; p.sp = maxf(p.sp, 40.0); if b.phase == 1: b.hp = maxf(b.hp, 400.0)
	if stuck > 12.0: print("STUCK ai %s cur '%s' clip '%s' t %.2f/%.2f speed %.2f stop %.2f seq %s chain %.2f van %.2f ts %.2f pdead %s dist %.1f" % [Boss.A.keys()[b.ai], b.cur, b.rig.clip, b.rig.time, b.rig.length, b.rig.speed, b.rig._stop, str(b.seq), b._chain, b._van, Engine.time_scale, p.dead, b.dist()])
	if stuck > 12.0: stuck_n[Boss.A.keys()[b.ai]] = int(stuck_n.get(Boss.A.keys()[b.ai], 0)) + 1; stuck = 0.0
	if b.ai in [Boss.A.ATTACK, Boss.A.AIR, Boss.A.STAGGER, Boss.A.VICTIM] or not b.magic.haz.is_empty(): dead_time = 0.0
	else: dead_time += d; worst_dead = maxf(worst_dead, dead_time)
func row(r: String) -> void:
	if done: return
	done = true; rows.append([r, fight_t]); print("%-7s %5.0f s  (p1 %3.0f, p2 %3.0f)  phase %d boss %3.0f%%  player %.0f hp, %d flasks, dps %.1f" % [r, fight_t, ph_t[0], ph_t[1], b.phase, 100.0 * b.hp / b.max_hp, p.hp, p.flasks, dealt / maxf(fight_t, 1.0)])
