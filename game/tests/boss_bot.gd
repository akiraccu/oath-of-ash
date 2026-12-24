class_name BossBot extends Node
## Plays the real player against the real boss through the same input layer a hand uses.
## It is not omniscient: a new blow is noticed `react` seconds after it starts, its timing is guessed with an error that shrinks each time that blow has been met,
## it sometimes panics, gets greedy, and forgets to heal.  skill 0 = first-timer ... 1 = perfect (no noise, used for the "can everything be survived" proof)
var p: Player; var b: Boss; var rng := RandomNumberGenerator.new(); var skill := 0.5; var perfect := false; var pacifist := false; var react := 0.23
var know := {}; var threats := {}; var clock := 0.0; var plan := ""; var plan_t := 0.0; var swings := 0; var circle := 1.0; var wait := 0.0; var log_rolls := 0; var verbose := false; var _tick := 0
func _init(player: Player, boss: Boss) -> void: p = player; b = boss; process_priority = -10
func forget_fight() -> void: threats.clear(); plan = ""; wait = 0.5
func sigma(id: String) -> float:
	if perfect: return 0.0
	return lerpf(0.15, 0.07, skill) * exp(-float(know.get(id, 0)) / lerpf(9.0, 4.0, skill)) + lerpf(0.055, 0.03, skill)
## [id, eta, direction] of everything on its way
func look() -> Array:
	var out := []; var L := b.dist(); var nb := b.next_blow(); var to := b.to_player() * -1.0; var side := to.cross(Vector3.UP) * circle
	if nb < 3.0 and b.cur != "":
		var reach := 6.0 + (9.0 if b.cur in ["a_thrust", "a_leap", "b_dash_1", "b_dash_2", "b_dash_3", "b_dive"] else 0.0)
		if L < reach:
			var i := 0; var hs: Array = b.rig.m.get("hit", [])
			while i < hs.size() and b.rig.time > BossMoves.contact(hs[i]): i += 1
			var d := to if L > 1.6 else side
			if b.cur == "a_spin" and (perfect or rng.randf() < 0.4 + 0.12 * int(know.get("a_spin0", 0))): d = -to # the blade comes round twice: get out, do not roll in
			if b.cur in ["a_slam", "a_leap", "b_dash_3", "b_dive"] and rng.randf() < 0.5 and not perfect: d = (to + side).normalized()
			if i < hs.size(): out.append(["%s:%d:%d" % [b.cur, i, b.moves_made], nb, d, b.cur + str(i)])
	for h: BossMagic.Haz in b.magic.haz:
		var e := h.eta(p)
		if e > 2.0: continue
		var d := side; var k := "blade"
		if h is BossMagic.Wave:
			d = (h.c - p.global_position).slide(Vector3.UP).normalized(); k = "wave"
			if (h.c - p.global_position).slide(Vector3.UP).length() < 1.5: d = side
		elif h is BossMagic.Arc: d = -h.dir if perfect or rng.randf() < 0.6 else side; k = "arc"
		elif h is BossMagic.Fissure: d = h.dir.cross(Vector3.UP) * signf((p.global_position - h.from).dot(h.dir.cross(Vector3.UP)) + 0.001); k = "fissure"
		out.append([str(h.get_instance_id()), e, d, k])
	return out
func step(d: float) -> void:
	clock += d; wait -= d; var a := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}, "release": {}}; p.auto = a
	if p.dead: return
	var L := b.dist(); var to := b.to_player() * -1.0; var side := to.cross(Vector3.UP) * circle; var mv := Vector3.ZERO; var danger := false; var soon := INF
	for th: Array in look():
		if not threats.has(th[0]): threats[th[0]] = {"seen": clock, "err": rng.randfn(0.0, sigma(th[3])), "lapse": not perfect and rng.randf() < lerpf(0.13, 0.03, skill) + 0.12 * exp(-float(know.get(th[3], 0)) / 3.0), "done": false}; know[th[3]] = int(know.get(th[3], 0)) + 1
		var m: Dictionary = threats[th[0]]; soon = minf(soon, th[1])
		if clock - m.seen < (0.0 if perfect else react): continue
		danger = danger or th[1] < 1.0
		if m.done or m.lapse: continue
		if th[1] <= 0.2 + m.err: m.done = true; mv = th[2]; a.press["dodge"] = true; log_rolls += 1; if rng.randf() < 0.15: circle = -circle
	if a.press.has("dodge"): a.move = Vector2(mv.x, mv.z); plan = ""; return
	var open := b.ai == Boss.A.STAGGER or (b.ai in [Boss.A.THINK, Boss.A.RECOVER, Boss.A.MOVE, Boss.A.TURN] or b.ai == Boss.A.ATTACK and b.next_blow() > 1.25) and soon > 0.9
	if pacifist: open = false
	if p.st in [Player.S.HIT, Player.S.DOWN]: return
	if verbose and int(clock * 4.0) != _tick: _tick = int(clock * 4.0); print("        bot %.2f  L %.1f open %s soon %.2f nb %.2f st %s sp %.0f hp %.0f ai %s cur %s" % [clock, L, open, soon, b.next_blow(), Player.S.keys()[p.st], p.sp, p.hp, Boss.A.keys()[b.ai], b.cur])
	if p.drinking >= 0.0: mv = -to * 0.6 + side; a.move = Vector2(mv.x, mv.z); return
	if b.ai == Boss.A.STAGGER and b._open:
		mv = to if L > 2.2 else Vector3.ZERO; a.move = Vector2(mv.x, mv.z); if b.crit_open() and L < 2.5 and wait <= 0.0: a.press["attack"] = true; wait = 0.3
		return
	if open and p.hp < lerpf(38.0, 58.0, skill) and p.flasks > 0 and L > 3.4 and p.st == Player.S.FREE: a.press["heal"] = true; return
	if open and p.hp < lerpf(38.0, 58.0, skill) and p.flasks > 0: mv = -to; a.move = Vector2(mv.x, mv.z); return
	if open and p.sp > 26.0 and not b.ai == Boss.A.AIR:
		if L > 6.0: a.hold["sprint"] = true
		if L > 2.35: mv = to; a.move = Vector2(mv.x, mv.z)
		elif wait <= 0.0: a.press["attack"] = true; wait = 0.18 if perfect else rng.randf_range(0.16, 0.4)
		return
	# neutral: hold sword range, circle, let stamina return
	var want := 3.6 if danger else 3.2; mv = side * 0.8 + to * clampf((L - want) * 0.7, -1.0, 1.0)
	if b.ai == Boss.A.AIR or b.cur == "b_nova": mv = to if L > 1.2 else Vector3.ZERO
	a.move = Vector2(mv.x, mv.z).limit_length(1.0)
	if rng.randf() < 0.003: circle = -circle
