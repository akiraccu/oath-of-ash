extends "res://tests/en_stage.gd"
## Where does each blow land?  --kind=bones|vigil|cantor   For start distances 0.8 .. 5.6 m: damage dealt per attack against a player who stands still,
## and the closest distance between the visible blade and his body at every contact (must be ~0).
func _ready() -> void:
	stage(); var k: String = A.get("kind", "bones"); var e := Enemy.spawn(k, Transform3D(Basis(), Vector3(0, 0.02, 0)), self, {"puppet": true}); await frame()
	var got: Array = []; p.hit_received.connect(func(h: HitInfo, r: int) -> void: got.append([r, h.damage, snappedf(e.rig.time, 0.01), snappedf(p.global_position.distance_to(e.global_position), 0.01), _gap(e, h)]))
	for a: Dictionary in e.D.attacks:
		if a.get("ranged", false): continue
		var line := ""; var worst := 0.0
		for L: float in [0.8, 1.1, 1.4, 1.7, 2.0, 2.3, 2.6, 2.9, 3.2, 3.6, 4.0, 4.4, 4.8, 5.4]:
			e.reset(); put_player(Vector3(0, 0.02, L), PI); p.max_poise = 1e9; p.poise = 1e9; got.clear(); await frame(); await frame()
			var b := a.duplicate(); b["hold"] = [9.0, 0.0, 0.0]; b.erase("next"); b.erase("launch"); e._begin_attack(b); var n := 0
			while e.ai == Enemy.A.ATTACK and n < 260: n += 1; p.hp = 100.0; p.poise = 1e9; await frame()
			line += "%s%.1f:%s " % ["*" if L >= float(a.r[0]) and L <= float(a.r[1]) else "", L, "-" if got.is_empty() else "+".join(got.map(func(g: Array) -> String: return "%d" % g[1]))]
			for g: Array in got: worst = maxf(worst, g[4])
		print("REACH %-8s r=%s  %s  max blade gap %.3f" % [a.c, a.r, line, worst])
	get_tree().quit()
## Distance from the drawn blade (this frame or the one before) to the nearest hurt capsule surface of the player.
func _gap(e: Enemy, _h: HitInfo) -> float:
	var tr := e.trace if e.trace.active else e.foot_trace; var x := tr.node.global_transform; var best := INF
	var hy: float = e.haft_trace.a.y if e.haft_trace and e.trace.active else tr.a.y
	for q: Array in [[x * Vector3(tr.a.x, hy, tr.a.z), x * tr.b], [tr._pa, tr._pb]]:
		for s: PackedVector3Array in p.hurt_segments(): var c := Geometry3D.get_closest_points_between_segments(q[0], q[1], s[0], s[1]); best = minf(best, c[0].distance_to(c[1]) - s[2].x - tr.r)
	return maxf(0.0, best)
