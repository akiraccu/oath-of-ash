extends "res://tests/boss_stage.gd"
## Everything that can go wrong around the fight: reset / death / phase break out of every state, borders, pillars, director hand-over.
var bad := 0; var defeated := 0; var broke := 0
func ok(c_: bool, what: String) -> void:
	if not c_: bad += 1
	print("%s %s" % ["ok  " if c_ else "BAD ", what])
func secs(s: float) -> void: for i in int(s * Engine.physics_ticks_per_second): await get_tree().process_frame
func until(f: Callable, max_s: float) -> bool:
	for i in int(max_s * Engine.physics_ticks_per_second):
		if f.call(): return true
		await get_tree().process_frame
	return false
func fresh(ph := 1, dist := 4.0) -> void:
	Game.progress.flags.erase("boss_dead"); Events.world_reset.emit(); b.auto_dissolve = false; p.revive(Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.02, dist))); p.auto = {"world": true, "move": Vector2.ZERO}; Combat.register(p); p.invulnerable = true; b.start_fight(); b.hold_ai = true
	if ph == 2: b.ignite(); b.begin_phase2()
	await secs(0.2)
func hit(d: float, poise := 0.0) -> int: return b.receive_hit(HitInfo.make(p, {"damage": d, "poise": poise, "point": b.hurt_center(), "dir": Vector3.BACK}))
func _ready() -> void:
	parse({"part": "abc"}); Engine.physics_ticks_per_second = 30; ground(); var pil := StaticBody3D.new(); var cs := CollisionShape3D.new(); var cy := CylinderShape3D.new(); cy.radius = 0.9; cy.height = 8.0; cs.shape = cy; cs.position.y = 4.0; pil.add_child(cs); add_child(pil); pil.position = Vector3(9, 0, 9)
	await cast(4.0, 1); Settings.v.shake = 0.0
	for q: Dictionary in Events.player_died.get_connections(): if (q.callable as Callable).get_object() == Game: Events.player_died.disconnect(q.callable) # no respawn here
	b.rig.springs.active = false; b.phase_break.connect(func() -> void: broke += 1); Events.boss_defeated.connect(func(_x: Node) -> void: defeated += 1)
	var states := {"think": [1, [], 0.3], "sweep": [1, ["a_sweep_r"], 1.2], "leap in air": [1, ["a_leap"], 1.4], "dash hidden": [2, ["b_dash_1"], 0.3], "flight": [2, ["AIR"], 2.5], "dive": [2, ["AIR"], 5.0], "halo": [2, ["b_ring"], 2.6], "nova": [2, ["b_nova"], 2.6], "stagger": [1, "S", 1.6], "riposted": [1, "R", 0.8], "phase fall": [1, "P", 1.0], "ignite clip": [1, "P", 5.0]}
	for k: String in states:
		var s: Array = states[k]
		if String(args.part).contains("a"):
			await into(s); Events.world_reset.emit(); await secs(0.1)
			var good := b.ai == Boss.A.DORMANT and b.rig.visible and is_equal_approx(b.hp, b.max_hp) and b.phase == 1 and b.magic.haz.is_empty() and b.collision_layer == 4 and b.global_position.distance_to(b.home.origin) < 0.1 and absf(b.rig.position.y) < 0.01 and b.invulnerable and not b.burning and not b.trace.active
			await secs(2.0); good = good and b.ai == Boss.A.DORMANT; b.start_fight(); b.hold_ai = false; var fights := await until(func() -> bool: return b.ai == Boss.A.ATTACK, 9.0); ok(good and fights, "reset from %-12s  (state %s, attacks again %s)" % [k, good, fights])
		if String(args.part).contains("b") and not k in ["phase fall", "ignite clip"]:
			await fresh(2); defeated = 0; await into([2, s[1], s[2]]); b.hp = 5.0
			if s[1] is String and s[1] == "R": await secs(4.0)
			hit(50.0); await until(func() -> bool: return b.dead, 9.0); await secs(2.0); ok(b.dead and b.ai == Boss.A.DEAD and defeated == 1 and b.rig.visible and String(b.rig.clip) == "death" and b.magic.haz.is_empty() and absf(b.rig.position.y) < 0.01, "killed during %-12s defeated x%d state %s clip %s" % [k, defeated, Boss.A.keys()[b.ai], b.rig.clip])
	if String(args.part).contains("c"): await others()
	print("EDGE bad: ", bad); get_tree().quit()
func into(s: Array) -> void:
	await fresh(s[0])
	if s[1] is Array:
		if not s[1].is_empty(): b.force(s[1])
	elif s[1] == "P": hit(5000.0)
	else:
		b.poise = 1.0; hit(1.0, 50.0); await until(func() -> bool: return b.crit_open(), 4.0)
		if s[1] == "R": p.global_position = b.global_position + b.global_basis.z * 2.0; p._begin_crit(b, "riposte")
	await secs(s[2])
func others() -> void:
	await fresh(1); broke = 0; b.hp = 20.0; await into2(); await secs(1.0); ok(b.ai in [Boss.A.VICTIM, Boss.A.CINE], "riposte empties bar one, he is allowed to finish the clip"); var two := await until(func() -> bool: return b.phase == 2 and b.ai != Boss.A.CINE, 20.0); ok(two and broke == 1 and b.hp == b.max_hp and b.burning, "phase two follows by itself, phase_break x%d" % broke)
	await fresh(1); b.directed = true; broke = 0; hit(5000.0); await secs(4.0); ok(broke == 1 and b.ai == Boss.A.CINE and b.phase == 1, "directed: waits for the director"); await b.cine(&"cin_ignite"); ok(b.burning, "clip lit him at its own burst"); b.begin_phase2(); ok(b.phase == 2 and not b.invulnerable, "director starts phase two"); b.directed = false
	await fresh(1); p.invulnerable = false; p.hp = 5.0; b.hold_ai = false; b.force(["a_sweep_r", "a_sweep_l", "a_slam"]); b.hold_ai = false; var died := await until(func() -> bool: return p.dead, 5.0); var n := b.moves_made; await secs(12.0); ok(died and b.ai == Boss.A.THINK and b.moves_made <= n + 2 and b.magic.haz.is_empty(), "player dead: he finishes the combo and walks away (%d more moves, ai %s, %d hazards, died %s, %.1f m from altar)" % [b.moves_made - n, Boss.A.keys()[b.ai], b.magic.haz.size(), died, b.global_position.distance_to(b.home.origin)])
	for q: Vector3 in [Vector3(0, 0.02, 20.4), Vector3(-14.4, 0.02, -14.4), Vector3(10.3, 0.02, 10.3), Vector3(8, 0.02, 7.6)]:
		await fresh(2); p.global_position = q; var out := 0.0; var clip := false
		for m: Array in [["b_dash_1", "b_dash_2", "b_dash_3"], ["AIR"], ["a_leap"], ["a_thrust"]]:
			b.force(m); var i := 0
			while b.ai in [Boss.A.ATTACK, Boss.A.AIR] and i < 800: await get_tree().process_frame; i += 1; out = maxf(out, b.global_position.slide(Vector3.UP).length()); clip = clip or b.rig.visible and b.global_position.slide(Vector3.UP).distance_to(Vector3(9, 0, 9)) < 1.2
		ok(out < 20.5 and not clip and absf(b.global_position.y) < 0.2, "player in corner %s: boss max %.1f m out, inside pillar %s, y %.2f" % [q, out, clip, b.global_position.y])
	await fresh(1); p.invulnerable = false; p.hp = 100.0; var hits := [0]; var f := func(_h: HitInfo, r: int) -> void: if r == HitInfo.Result.HIT: hits[0] += 1
	p.hit_received.connect(f); b.force(["a_leap"]); await secs(3.0); ok(hits[0] == 1, "one leap hurts once (%d)" % hits[0]); hits[0] = 0
	await fresh(2, 6.0); p.invulnerable = false; p.hp = 100.0; p.max_hp = 100.0; b.force(["b_fissure"]); await secs(5.0); ok(hits[0] <= 2, "standing in the fissures hurts %d times" % hits[0]); hits[0] = 0
	await fresh(2, 6.0); p.invulnerable = false; p.max_hp = 1000.0; p.hp = 1000.0; b.force(["AIR"]); await secs(8.0); ok(hits[0] <= 3 and hits[0] > 0, "standing through a whole flight hurts %d times (volley, volley, dive)" % hits[0]); p.max_hp = 100.0
	await fresh(2); b._stagger(); b.hold_ai = false; var back := await until(func() -> bool: return b.ai == Boss.A.ATTACK, 14.0); ok(back, "stagger nobody uses ends by itself")
func into2() -> void: b.poise = 1.0; var h := HitInfo.make(p, {"damage": 1.0, "poise": 50.0, "dir": Vector3.BACK}); b.receive_hit(h); await until(func() -> bool: return b.crit_open(), 4.0); p.global_position = b.global_position + b.global_basis.z * 2.0; p._begin_crit(b, "riposte")
