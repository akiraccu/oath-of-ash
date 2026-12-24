class_name QaBossBot extends Node
## Three simulated people at the real input layer. What they know is what a person can know: a new blow is noticed `react` seconds after its wind-up begins, his state is
## seen `react` seconds late, and each blow is answered correctly only with probability `ok`. A correct answer still has a hand's jitter; a wrong one is a roll far too
## early, a late one, the wrong way or nothing at all.
##   novice 350 ms, 70 %, greedy     good 230 ms, 88 %, two cuts and out     expert 180 ms, 95 %, knows what the ground does after a slam, keeps stamina back
const P := {
	"novice": {"react": 0.35, "ok": 0.70, "jit": 0.09, "swings": 4, "greed": 0.55, "heal": 34.0, "calm": 0.25, "gap": 0.32, "keep": 0.0},
	"good": {"react": 0.23, "ok": 0.88, "jit": 0.05, "swings": 2, "greed": 0.10, "heal": 62.0, "calm": 0.8, "gap": 0.16, "keep": 18.0},
	"expert": {"react": 0.18, "ok": 0.95, "jit": 0.03, "swings": 3, "greed": 0.0, "heal": 76.0, "calm": 1.0, "gap": 0.08, "keep": 34.0},
	"perfect": {"react": 0.0, "ok": 1.0, "jit": 0.0, "swings": 3, "greed": 0.0, "heal": 60.0, "calm": 1.0, "gap": 0.0, "keep": 28.0}}
const REACH := {"ls": [2.5, 1.75, 2.8], "gs": [2.8, 2.0, 3.1], "kt": [2.05, 0.0, 2.05]} ## standing, out of a roll, in a chain: measured with tests/qa_boss --do=reach. The claymore gets one swing less per opening
var p: Player; var b: Boss; var rng := RandomNumberGenerator.new(); var skill := "good"; var pacifist := false; var verbose := false
var threats := {}; var clock := 0.0; var circle := 1.0; var wait := 0.0; var cuts := 0; var rolls := 0; var heals := 0; var answers := {"right": 0, "wrong": 0}; var why := {}; var last_wrong := -9.0; var last_right := -9.0
var drunk := 0; var spilt := 0; var _dk := -1.0; var _hl := 0.0; var _most := 2; var _was_low := false; var _panic := false; var spent := {}; var landed := 0; var _born := {}; var _alias := {}; var _mem: Array = []; var _open := false
func _init(player: Player, boss: Boss) -> void: p = player; b = boss; process_priority = -10
func new_fight() -> void: threats.clear(); _born.clear(); _alias.clear(); wait = 0.4; cuts = 0; _mem.clear(); last_wrong = -9.0; last_right = -9.0
## [id, seconds to contact, way out, name] of everything on its way
func look() -> Array:
	var out := []; var L := b.dist(); var nb := b.next_blow(); var to := b.to_player() * -1.0; var side := to.cross(Vector3.UP) * circle
	if nb < 3.0 and b.cur != "" and b.ai in [Boss.A.ATTACK, Boss.A.AIR]:
		var reach := 6.0 + (9.0 if b.cur in ["a_thrust", "a_leap", "b_dash_1", "b_dash_2", "b_dash_3", "b_dive"] else 0.0)
		if L < reach:
			var i := 0; var hs: Array = b.rig.m.get("hit", [])
			while i < hs.size() and b.rig.time > BossMoves.touch(b.cur, i, hs[i]): i += 1
			var d := to if L > 1.6 else side
			if b.cur == "a_spin": d = -to # the blade comes round twice: get out, do not roll in
			if i < hs.size(): out.append(["%s:%d:%d" % [b.cur, i, b.moves_made], nb, d, b.cur + str(i)])
	if b.cur == "a_spin" and b.ai == Boss.A.ATTACK and L > 2.6 and b.rig.time < 1.75 and not b.trace.done.has(p): out.append(["a_spin:again:%d" % b.moves_made, (1.75 - b.rig.time) / b.rig.speed, -to, "a_spin again"]) # the blade comes round a second time, longer
	# rings that his body announces: the rhythm of the clip tells when they leave him
	if b.ai == Boss.A.ATTACK:
		var fx: Array = b.rig.m.get("fx", [])
		for i in fx.size():
			if not String(fx[i].id) in ["pulse", "burst"]: continue
			var u := (float(fx[i].t) - b.rig.time) / maxf(b.rig.speed, 0.1); var key := "fx:%s:%d:%d" % [b.cur, i, b.moves_made]
			if u > 0.0 and u < 1.6: out.append([key, u + maxf(0.0, L - 1.2) / 11.0, to if L > 1.5 else side, "ring"]); _born[key] = clock + u
	for h: BossMagic.Haz in b.magic.haz:
		var e := h.eta(p)
		if h is BossMagic.Wave and h.near > 0.0 and L > h.near - 0.7 and not h.done.has(p): var lw: float = (p.global_position - h.c).slide(Vector3.UP).length(); if lw > h.inner and lw < h.r1 and lw > h.r - 1.0: e = maxf(0.0, (lw - h.r - 0.35) / h.v) + maxf(0.0, h.hold - h.t) # he knows that his own step takes him out of the lee
		if e > 2.0: continue
		var d := side; var k := "blade"
		if h is BossMagic.Wave:
			d = (h.c - p.global_position).slide(Vector3.UP).normalized(); k = "wave"
			if (h.c - p.global_position).slide(Vector3.UP).length() < 1.5: d = side
		elif h is BossMagic.Arc: d = -h.dir; k = "arc"
		elif h is BossMagic.Fissure: d = h.dir.cross(Vector3.UP) * signf((p.global_position - h.from).dot(h.dir.cross(Vector3.UP)) + 0.001); k = "fissure"
		var id := str(h.get_instance_id())
		if h is BossMagic.Wave and h.hold <= 0.0:
			if not _alias.has(id): _alias[id] = id; for key: String in _born: if absf(float(_born[key]) - clock) < 0.12: _alias[id] = key
			id = _alias[id]
		if h is BossMagic.Arc: if not _alias.has(id): _alias[id] = "a_back:0:%d" % b.moves_made
		if h is BossMagic.Arc: id = _alias[id]
		out.append([id, e, d, k])
	return out
func step(d: float) -> void:
	var q: Dictionary = P[skill]; clock += d; wait -= d; var a := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}, "release": {}}; p.auto = a
	_mem.append([clock, b.ai, b.cur, b.next_blow(), b.magic.haz.is_empty()])
	while _mem.size() > 1 and float(_mem[1][0]) <= clock - float(q.react): _mem.pop_front()
	if p._heal_left > _hl + 5.0: drunk += 1
	if p.drinking < 0.0 and _dk >= 0.0 and _dk < 0.95: spilt += 1; say("  %6.1f    SPILT after %.2f s, hero %s, he %s %s" % [clock, _dk, Player.S.keys()[p.st], Boss.A.keys()[b.ai], b.cur])
	_dk = p.drinking
	_hl = p._heal_left
	if p.dead: return
	var seen: Array = _mem[0]; var L := b.dist(); var to := b.to_player() * -1.0; var side := to.cross(Vector3.UP) * circle; var mv := Vector3.ZERO; var soon := INF
	for th: Array in look():
		if not threats.has(th[0]):
			var right := rng.randf() < float(q.ok); var kind: String = "right" if right else ["early", "early", "late", "none", "way"][rng.randi() % 5]
			threats[th[0]] = {"seen": clock, "kind": kind, "err": rng.randfn(0.0, float(q.jit)), "done": false, "name": th[3]}; answers["right" if right else "wrong"] += 1
		var m: Dictionary = threats[th[0]]; m.due = clock + float(th[1])
		if clock - m.seen < float(q.react): continue
		soon = minf(soon, th[1])
		if m.done: continue
		var at: float = 0.24 + m.err; var dir: Vector3 = th[2]
		match m.kind:
			"early": at = 0.62 + absf(m.err)
			"late": at = 0.02
			"none": m.done = true; last_wrong = clock; continue
			"way": dir = -dir
		if th[1] <= at:
			m.done = true; m.at = clock; m.st = Player.S.keys()[p.st] + " %.2f" % p.rig.time; m.sp = p.sp; mv = dir; a.press["dodge"] = true; rolls += 1; if m.kind == "right": last_right = clock
			else: last_wrong = clock
			if rng.randf() < 0.15: circle = -circle
	if a.press.has("dodge"): a.move = Vector2(mv.x, mv.z); cuts = 0; return
	if p.st in [Player.S.HIT, Player.S.DOWN]: return
	# what he believes: is it my turn?
	var _keep := float(q.keep) * (1.2 if b.phase == 2 else 1.0)
	var idle: bool = seen[1] in [Boss.A.THINK, Boss.A.RECOVER, Boss.A.MOVE, Boss.A.TURN, Boss.A.STAGGER]; var turn: bool = idle and soon > 0.9 or seen[1] == Boss.A.ATTACK and float(seen[3]) > 1.35 and soon > 1.2
	if turn != _open: _open = turn; if turn: cuts = 0; _most = int(q.swings) + (1 if skill == "good" and rng.randf() < 0.5 else 0)
	if not turn and rng.randf() < float(q.greed) * d * 3.0: turn = true # cannot help himself
	var fire := false # glowing ground or a ring on its way: nobody drinks or cuts in front of that
	for h: BossMagic.Haz in b.magic.haz: if h is BossMagic.Wave and not h.done.has(p) and h.r < (h.c - p.global_position).slide(Vector3.UP).length() + 1.0: fire = true
	if skill in ["expert", "perfect"] and (fire and L > 2.9 or b.cur == "b_fissure" and b.rig.time < 2.95): turn = false # he has seen this before: the ground answers a second time
	if pacifist: turn = false
	var w := "his turn" if not turn else ("tired" if p.sp <= 8.0 + _keep + 17.0 * float(cuts == 0) else ("satisfied" if cuts >= _most else ("walking in" if L > 2.8 else ("in a swing" if p.st == Player.S.ATTACK else String(Player.S.keys()[p.st])))))
	spent[w] = float(spent.get(w, 0.0)) + d
	if p.drinking >= 0.0: mv = -to * 0.6 + side; a.move = Vector2(mv.x, mv.z); return
	if b.ai == Boss.A.STAGGER and b._open and not pacifist:
		var fr_ := b.global_basis.z.slide(Vector3.UP).normalized(); var facing := fr_.dot(-to); mv = to if L > 2.2 else Vector3.ZERO
		if facing < 0.45: mv = (b.global_position + fr_ * 2.4 - p.global_position).slide(Vector3.UP).normalized(); if facing < -0.2: mv = (mv + to.cross(Vector3.UP) * 0.8 * (1.0 if to.cross(Vector3.UP).dot(fr_) > 0.0 else -1.0)).normalized() # round to his chest: that is where he is open
		a.move = Vector2(mv.x, mv.z); if b.crit_open() and facing > 0.3 and L < 2.5 and wait <= 0.0: a.press["attack"] = true; wait = 0.3
		return
	var low := p.hp < float(q.heal) and p.flasks > 0 and p.st == Player.S.FREE
	if low and not _was_low: _panic = rng.randf() > float(q.calm)
	_was_low = low
	if low and wait <= 0.0 and p.drinking < 0.0 and (_panic and soon > 0.4 or not fire and turn and L > 3.4 and soon > 1.3): wait = 0.5; a.press["heal"] = true; heals += 1; say("  %6.1f    DRINKS at hp %.0f, L %.1f, he %s %s, soon %.2f" % [clock, p.hp, L, Boss.A.keys()[b.ai], b.cur, soon]); return
	if low and turn: mv = -to; a.move = Vector2(mv.x, mv.z); if L < 5.0: a.hold["sprint"] = true
	if low and turn: return
	if turn and p.sp > 8.0 + _keep + 17.0 * float(cuts == 0) and seen[1] != Boss.A.AIR and cuts < (maxi(1, _most - 1) if p.weapon == "gs" else _most):
		if L > 6.0: a.hold["sprint"] = true
		var rc: Array = REACH.get(p.weapon, REACH.ls); var near: float = rc[1] if p.st == Player.S.ROLL else (rc[2] if p.st == Player.S.ATTACK else rc[0]) # tests/qa_boss --do=reach: a cut out of a roll is short
		if L > near: mv = to; a.move = Vector2(mv.x, mv.z)
		elif wait <= 0.0: a.press["attack"] = true; if verbose: print("  %6.1f       presses attack, L %.1f state %s, sees %s %s soon %.2f" % [clock, L, Player.S.keys()[p.st], Boss.A.keys()[seen[1]], seen[2], soon])
		if a.press.has("attack"): wait = 0.38 + rng.randf() * float(q.gap); cuts += 1
		return
	# neutral: hold sword range, circle, let stamina return
	var lee := skill != "novice" and b.magic.haz.any(func(h: BossMagic.Haz) -> bool: return h is BossMagic.Wave and h.near > 0.0 and L < h.near + 0.3)
	var want := 3.6 if skill == "novice" else (2.3 if lee else 3.0); mv = side * 0.8 + to * clampf((L - want) * 0.7, -1.0, 1.0)
	if b.ai == Boss.A.AIR or b.cur == "b_nova": mv = to if L > 1.2 else Vector3.ZERO
	a.move = Vector2(mv.x, mv.z).limit_length(1.0)
	if rng.randf() < 0.18 * d: circle = -circle
## Why did that blow land? The threat that was due right now and what he did about it.
func reason() -> String:
	var best := {}; var bd := 0.45
	for k: String in threats:
		var m: Dictionary = threats[k]; var e := absf(float(m.get("due", -9.0)) - clock)
		if e < bd: bd = e; best = m
	if best.is_empty(): return "UNSEEN"
	if best.kind != "right": return "mistake (%s) %s" % [best.kind, best.name]
	if not best.has("at"): return "NO TIME %s, first seen %.2f s ago" % [best.name, clock - float(best.seen)]
	if float(best.sp) <= 0.0: return "no stamina %s" % best.name
	if not String(best.st).begins_with("FREE"): return "busy in %s %s" % [best.st, best.name]
	return "CLEAN ROLL %s, pressed %.2f s ago, jitter %.2f, due in %.2f" % [best.name, clock - float(best.at), float(best.err), float(best.due) - clock]
func say(s: String) -> void: if verbose: print(s)
