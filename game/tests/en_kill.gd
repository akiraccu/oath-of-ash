extends "res://tests/en_stage.gd"
## Kill, reset or free a foe in the middle of anything.  --kind=bones|vigil|cantor
## Every state x several moments x {kill light, kill heavy, reset, kill then reset, free}: dies once, pays once, disappears, comes back whole, leaves nothing behind.
var e: Enemy; var bad := {}; var slain_n := 0; var died_n := 0; var ash0 := 0; var cases := 0; var _seen := {}
func note(k: String, at: String) -> void: bad[k] = bad.get(k, []) + [at]
func _ready() -> void:
	stage(); var kind: String = A.get("kind", "bones"); Shards.prepare("bones"); var wall := Time.get_ticks_msec(); await _fresh(kind); await _wait(20); e.queue_free(); await _wait(4); var base := _nodes(); var cut := false
	var jobs: Array = [["idle", 0.1], ["alert", 0.3], ["circle", 0.4], ["hurt", 0.1], ["hurt", 0.3], ["stagger", 0.5], ["parried", 0.2], ["parried", 0.9], ["riposte", 0.1], ["riposte", 0.5], ["riposte", 1.3], ["backstab", 0.6], ["backstab", 1.3], ["dying", 0.15], ["dying", 1.0], ["dying", 2.5]]
	if kind == "bones": jobs += [["sleep", 0.2], ["rise", 0.2], ["rise", 1.2], ["guard", 0.3]]
	if kind == "cantor": jobs += [["blink", 0.2], ["blink", 0.6], ["blink", 0.95], ["blink", 1.2]]
	for a: Dictionary in Enemy.DB[kind].attacks: for x: float in [0.15, 0.7, 1.18, 1.6, 2.1]: jobs.append([a.c, x])
	var only: String = A.get("only", ""); var part := int(A.get("part", "0")); var parts := int(A.get("parts", "1")); var ji := -1
	for j: Array in jobs:
		ji += 1
		if only != "" and j[0] != only or ji % parts != part: continue
		for act_: String in ["light", "heavy", "reset", "kill+reset", "free"]:
			if Time.get_ticks_msec() - wall > int(float(A.get("wall", "75")) * 1000.0): cut = true; break
			await _case(kind, j[0], j[1], act_); cases += 1
	await _wait(200); var end := _nodes()
	print("KILL %s cases=%d%s  nodes %d -> %d  shards left %d  bolts left %d  tokens %d" % [kind, cases, " (wall time over)" if cut else "", base, end, _count("Shards"), get_tree().get_nodes_in_group("bolts").size(), Enemy.tokens.size()])
	print("  PROBLEMS ", bad.size()); for k: String in bad: print("   ! ", k, " x", bad[k].size(), "  ", bad[k].slice(0, 6))
	get_tree().quit()
func _nodes() -> int: return get_child_count()
func _count(_c: String) -> int: return get_children().filter(func(q: Node) -> bool: return q is Shards).size()
func _wait(n: int) -> void: for i in n: act(); await frame()
func _fresh(kind: String) -> void:
	e = Enemy.spawn(kind, Transform3D(Basis(), Vector3(0, 0.02, 0)), self, {"puppet": true}); slain_n = 0; died_n = 0; e.slain.connect(func(_x: Enemy) -> void: slain_n += 1); e.died.connect(func() -> void: died_n += 1); put_player(Vector3(0, 0.02, 1.7), PI); Engine.time_scale = 1.0; await _wait(3)
var _res := 0
func _strike(heavy: bool) -> int: var h := HitInfo.make(p, {"damage": 9999.0, "poise": 50.0, "heavy": heavy, "knockback": 1.0, "dir": Vector3(0, 0, -1), "point": e.global_position + Vector3.UP * 1.2}); _res = e.receive_hit(h); return _res
func _case(kind: String, what: String, x: float, act_: String) -> void:
	var at := "%s@%.2f/%s" % [what, x, act_]
	if what in ["sleep", "rise"]: e = Enemy.spawn(kind, Transform3D(Basis(), Vector3(0, 0.02, 0)), self, {"puppet": true, "asleep": true}); slain_n = 0; died_n = 0; e.slain.connect(func(_x: Enemy) -> void: slain_n += 1); e.died.connect(func() -> void: died_n += 1); put_player(Vector3(0, 0.02, 1.7), PI); await _wait(3)
	else: await _fresh(kind)
	match what:
		"idle", "sleep": pass
		"rise": e.rise()
		"alert": if e.D.clips.has("alert"): e.rig.play(StringName(e.D.clips.alert), 0.2); e._to(Enemy.A.ALERT)
		"circle": e._to(Enemy.A.CIRCLE)
		"guard": e._to(Enemy.A.CIRCLE); e.set_guard(true)
		"hurt": e._to(Enemy.A.HURT); e.rig.play(StringName(e.D.clips.hit), 0.07)
		"stagger": e._to(Enemy.A.HURT); e.rig.play(StringName(e.D.clips.stagger), 0.07)
		"parried": e.on_parried(p)
		"riposte": put_player(Vector3(0, 0.02, 1.35), PI); e.on_parried(p); await _wait(20); act("attack"); await frame()
		"backstab": put_player(Vector3(0, 0.02, -1.35), 0.0); await _wait(2); act("attack"); await frame()
		"blink": e.call("_blink")
		"dying": _strike(false)
		_: var a := e.attack_named(what).duplicate(true); a.erase("next"); a["hold"] = [9.0, 0.0, 0.0]; e._begin_attack(a)
	if what in ["riposte", "backstab"] and e.ai != Enemy.A.VICTIM: note("crit did not start", at + " st=%d clip=%s buf=%s eai=%d open=%.2f d=%.2f facing=%.2f stop=%.2f" % [p.st, p.rig.clip, p._buf, e.ai, e._open_t, e.dist(), p.global_basis.z.dot((e.global_position - p.global_position).normalized()), p.rig._stop])
	await _wait(maxi(1, int(x * 60.0))); var in_crit := e.ai == Enemy.A.VICTIM; var was_dead := e.dead; var a0: int = Game.progress.ash; p.hp = 100.0
	match act_:
		"light", "heavy": _strike(act_ == "heavy")
		"kill+reset": _strike(false); await _wait(25); e.reset(); put_player(Vector3(0, 0.02, 3.0), PI)
		"reset": e.reset(); put_player(Vector3(0, 0.02, 3.0), PI)
		"free":
			e.queue_free(); await _wait(6)
			for q: Variant in Enemy.tokens: if not is_instance_valid(q): note("dead token", at)
			return
	if act_ in ["light", "heavy"]:
		var immune := what == "sleep" or what == "rise" and x < 0.95 or what == "blink" and not e.dead or e.ai == Enemy.A.VICTIM or _res == HitInfo.Result.BLOCKED # a raised shield stops even this
		if (immune or in_crit) and not e.dead: e.queue_free(); await _wait(2); return
		var n := 0
		var full := not _seen.has(what + act_); _seen[what + act_] = true # the whole way to ash once per kind of moment, the rest is cut short by a reset
		while not e._gone and n < (1000 if full else 45): n += 1; await _wait(1)
		if full and not e._gone: note("never vanishes", at)
		if slain_n != 1 or died_n != 1: note("slain/died not once", at + " %d/%d" % [slain_n, died_n])
		if Enemy.tokens.has(e): note("token kept", at)
		if e.collision_layer != 0: note("corpse still solid", at)
		await _wait(60)
		if not was_dead and Game.progress.ash - a0 != e.ash: note("ash paid %d" % (Game.progress.ash - a0), at)
		e.reset(); put_player(Vector3(0, 0.02, 3.0), PI)
	await _wait(2)
	if e.dead or e.hp != e.max_hp or not e.visible or not e.rig.visible or not e.weapon_node.visible: note("not whole after reset", at)
	if e.rig.clip != &"" and not e.asleep: note("still in a clip after reset", at + " " + e.rig.clip)
	if e.trace.active or e.foot_trace.active or e._jobs.size() > 0 or e.guarding: note("dirty after reset", at)
	if e.global_position.distance_to(e.home.origin) > 0.5: note("not at home", at + " %.2f" % e.global_position.distance_to(e.home.origin))
	if not e.asleep and e.collision_layer != 4 or not e.asleep and e.invulnerable: note("untouchable after reset", at)
	if not e.asleep and (e.rig.bone_pos(&"Head").y < 1.0): note("not standing after reset", at + " %.2f" % e.rig.bone_pos(&"Head").y)
	e.queue_free(); await _wait(2)
