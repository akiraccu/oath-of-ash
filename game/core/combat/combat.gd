class_name Combat extends RefCounted
## Analytic hit solver. No physics trigger boxes: blade capsules are swept between frames against bone-fitted hurt capsules.
static var actors: Array[Combatant] = []
static func register(c: Combatant) -> void:
	if not actors.has(c): actors.append(c)
static func unregister(c: Combatant) -> void: actors.erase(c)
static func hostile(a: Combatant, b: Combatant) -> bool: return a != b and is_instance_valid(b) and a.team != b.team and not b.dead

## Sweep segment (a0,b0)->(a1,b1), radius r, against every hostile. Calls on_hit(target, point, normal) once per target not in `done`.
static func sweep(from: Combatant, a0: Vector3, b0: Vector3, a1: Vector3, b1: Vector3, r: float, done: Dictionary, on_hit: Callable) -> void:
	var travel := maxf(a0.distance_to(a1), b0.distance_to(b1)); var n := clampi(ceili(travel / 0.12), 1, 14)
	var mid := (a1 + b1) * 0.5; var reach := a1.distance_to(b1) * 0.5 + travel + r
	for t: Combatant in actors.duplicate():
		if not hostile(from, t) or done.has(t): continue
		if t.hurt_center().distance_to(mid) > reach + t.hurt_radius: continue
		var segs := t.hurt_segments(); var best := INF; var bp := Vector3.ZERO; var bn := Vector3.UP
		for i in range(1, n + 1):
			var f := float(i) / n; var a := a0.lerp(a1, f); var b := b0.lerp(b1, f)
			for s: PackedVector3Array in segs: # [p, q, (radius,_,_)]
				var c := Geometry3D.get_closest_points_between_segments(a, b, s[0], s[1]); var d := c[0].distance_to(c[1]) - s[2].x - r
				if d < 0.0 and d < best: best = d; bn = (c[0] - c[1]).normalized(); bp = c[1] + bn * s[2].x
			if best < 0.0: break   # first substep that touches wins: contact point = where the blade really enters
		if best < 0.0: done[t] = true; on_hit.call(t, bp, bn)

## Vertical-cylinder blast. Returns targets hit.
static func blast(from: Combatant, center: Vector3, radius: float, height: float, info: HitInfo, inner := 0.0, done: Dictionary = {}) -> Array[Combatant]:
	var out: Array[Combatant] = []
	for t: Combatant in actors.duplicate():
		if not hostile(from, t) or done.has(t): continue
		var p := t.global_position; var d := Vector2(p.x - center.x, p.z - center.z).length()
		if d > radius + t.body_radius or d < inner - t.body_radius or absf(p.y - center.y) > height: continue
		var h := info.copy(); h.dir = (p - center).slide(Vector3.UP).normalized() if d > 0.05 else -t.global_basis.z; h.point = t.hurt_center() - h.dir * t.body_radius; h.normal = -h.dir
		done[t] = true; t.receive_hit(h); out.append(t)
	return out
## Moving sphere (projectiles). prev->pos swept.
static func bolt(from: Combatant, prev: Vector3, pos: Vector3, r: float, info: HitInfo, done: Dictionary) -> bool:
	var res := [false]
	sweep(from, prev, prev + Vector3.UP * 0.01, pos, pos + Vector3.UP * 0.01, r, done, func(t: Combatant, p: Vector3, n: Vector3) -> void:
		var h := info.copy(); h.point = p; h.normal = n; h.dir = (pos - prev).normalized(); var k := t.receive_hit(h)
		if k != HitInfo.Result.DODGED: res[0] = true
		else: done.erase(t))
	return res[0]
