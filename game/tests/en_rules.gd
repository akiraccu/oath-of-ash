extends "res://tests/en_stage.gd"
## Fairness matrix.  --kind=bones|vigil|cantor : every attack from its own ranges against a player who stands, rolls in four directions at the right moment,
## holds the shield, or parries. Prints one line per attack and a list of broken rules.
const LEAD := 0.17 ## seconds before contact at which a good player presses roll
const R := ["IGN", "HIT", "BLOCK", "BREAK", "PARRY", "DODGE"]
var e: Enemy; var got: Array = []; var bad: Array = []
func _ready() -> void:
	stage(); e = Enemy.spawn(A.get("kind", "bones"), Transform3D(Basis(), Vector3(0, 0.02, 0)), self, {"puppet": true}); await frame()
	p.hit_received.connect(func(_h: HitInfo, r: int) -> void: got.append(r))
	for a: Dictionary in e.D.attacks:
		var lo: float = maxf(0.75, a.r[0]); var hi: float = minf(a.r[1], 9.0); var ds := [lerpf(lo, hi, 0.12), lerpf(lo, hi, 0.5), lerpf(lo, hi, 0.88)]; var out := {}
		for mode: String in ["stand", "roll_in", "roll_out", "roll_l", "roll_r", "block", "parry"]:
			var res := []
			for L: float in ds: res.append(await _try(a, L, mode))
			out[mode] = res
			for i in 3:
				var g: Array = res[i]; var hit := 1 in g or 3 in g
				if mode == "stand" and not hit and not a.get("ranged", false): bad.append("%s misses a standing player at %.1f" % [a.c, ds[i]])
				if mode.begins_with("roll") and hit: bad.append("%s hits through a timed %s at %.1f" % [a.c, mode, ds[i]])
				if mode == "block" and 1 in g: bad.append("%s goes through the shield at %.1f" % [a.c, ds[i]])
				if mode == "parry" and a.get("parry", false) and not 4 in g: bad.append("%s cannot be parried at %.1f" % [a.c, ds[i]])
				if mode == "parry" and not a.get("parry", false) and 4 in g: bad.append("%s should not be parried" % a.c)
		print("RULE %-9s %s" % [a.c, "  ".join(out.keys().map(func(m: String) -> String: return m + "=" + "/".join(out[m].map(func(g: Array) -> String: return "-" if g.is_empty() else "+".join(g.map(func(r: int) -> String: return R[r])))) ))])
	print("BROKEN RULES: ", bad.size()); for b: String in bad: print("  ! ", b)
	get_tree().quit()
func _try(a: Dictionary, L: float, mode: String) -> Array:
	get_tree().call_group("bolts", "queue_free"); e.reset(); put_player(Vector3(0, 0.02, L), PI); p.max_poise = 1e9; p.poise = 1e9; got.clear(); act(); await frame(); await frame()
	var b := a.duplicate(true); b.erase("next"); if mode == "stand": b.erase("launch")
	e._begin_attack(b); var n := 0; var used := {}; var hits: Array = e.rig.m.get("hit", []); var idle_n := 0
	while n < 420 and idle_n < 20:
		n += 1; p.hp = 100.0; p.sp = 100.0; p.poise = 1e9; act()
		var eta := INF; var id := -1
		if a.get("ranged", false):
			for q: Node in get_tree().get_nodes_in_group("bolts"): var bo := q as AshBolt; var x := (bo.global_position.distance_to(p.global_position + Vector3.UP) - 0.45) / maxf(bo.vel.length(), 1.0); if x < eta and bo.near > 0.5: eta = x; id = bo.get_instance_id()
			for m: Dictionary in e.get("_marks"): if m.pos != null and m.t < eta and p.global_position.distance_to(m.pos) < 1.9: eta = m.t; id = int((m.pos as Vector3).x * 1000.0) + 7 * int(m.i)
		elif e.ai == Enemy.A.ATTACK and e.rig.speed > 0.5:
			for i in hits.size(): var x := float(hits[i][0]) - e.rig.time; if x > -0.02 and x < eta: eta = x; id = i
		var lead := LEAD if mode.begins_with("roll") else 0.13
		if mode == "block": act("", Vector2.ZERO, "guard")
		elif mode != "stand" and (eta <= lead and p.st == Player.S.FREE or mode.begins_with("roll") and eta <= 0.3 and p.st == Player.S.ROLL and not used.is_empty()) and not used.has(id): # a second roll is buffered, like any player does
			used[id] = true
			if mode == "parry": act("parry")
			else:
				var f := (e.global_position - p.global_position).slide(Vector3.UP).normalized(); var s := f.cross(Vector3.UP); var v: Vector3 = {"roll_in": f, "roll_out": -f, "roll_l": -s, "roll_r": s}[mode]; act("dodge", Vector2(v.x, v.z))
		elif mode.begins_with("roll") and p.st == Player.S.ROLL: act("", Vector2(p.global_basis.z.x, p.global_basis.z.z))
		await frame()
		var over: bool = e.ai != Enemy.A.ATTACK and get_tree().get_nodes_in_group("bolts").is_empty() and (e.get("_marks") == null or (e.get("_marks") as Array).is_empty()); idle_n = idle_n + 1 if over else 0
	return got.duplicate()
