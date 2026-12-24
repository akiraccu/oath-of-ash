class_name BossMagic extends Node3D
## Every hazard that is not the blade itself. Each one is a small object with its own clock, ticked here in order: hit-stop, slow motion, pause, death and reset
## need no special cases, clear() really ends everything, and each hazard can say when it will reach you (eta), which keeps his attacks from overlapping unfairly.
var boss: Boss; var haz: Array[Haz] = []

class Haz extends RefCounted:
	var M: BossMagic; var t := 0.0; var done := {}
	func tick(_d: float) -> bool: return false                ## false = finished
	func end() -> void: pass                                  ## remove visuals
	func eta(_c: Combatant) -> float: return INF              ## seconds until it reaches c if both keep going
	func grace(_c: Combatant) -> bool: return false

func _process(delta: float) -> void:
	var d := minf(delta, 0.05)
	if d <= 0.0: return
	for h: Haz in haz.duplicate():
		if not haz.has(h): continue
		h.t += d
		if not h.tick(d): h.end(); haz.erase(h)
func add(h: Haz) -> Haz: h.M = self; haz.append(h); return h
func clear() -> void:
	var old := haz; haz = []
	for h: Haz in old: h.end()
	for c: Node in get_children(): c.queue_free()
func eta(c: Combatant) -> float:
	var e := INF
	for h: Haz in haz: e = minf(e, h.eta(c))
	return e
func foes() -> Array: return Combat.actors.filter(func(c: Combatant) -> bool: return Combat.hostile(boss, c))
## The one door through which magic hurts anybody.
func touch(c: Combatant, info: HitInfo, dir: Vector3, point := Vector3.INF, normal := Vector3.UP) -> int:
	if boss.mercy(c): return HitInfo.Result.IGNORED
	var h := info.copy(); h.dir = dir.normalized(); h.point = point if point != Vector3.INF else c.hurt_center() - h.dir * c.body_radius; h.normal = normal if point != Vector3.INF else -h.dir; return c.receive_hit(h)
## Instant blast (one frame, one roll clears it).
func burst(center: Vector3, radius: float, info: HitInfo, height := 1.7, done := {}) -> void:
	for c: Combatant in foes():
		var v := (c.global_position - center).slide(Vector3.UP)
		if done.has(c) or v.length() > radius + c.body_radius or absf(c.global_position.y - center.y) > height: continue
		done[c] = true; touch(c, info, v if v.length() > 0.1 else -c.global_basis.z)

# ------------------------------------------------------------------ hazards
class Later extends Haz:
	var at := 0.0; var f: Callable
	func tick(_d: float) -> bool:
		if t < at: return true
		if f.is_valid(): f.call()
		return false
func after(s: float, f: Callable) -> void: var h := Later.new(); h.at = s; h.f = f; add(h)

## Expanding wall of fire. It has thickness: rolling TOWARDS him passes it in a blink, running away with it only prolongs the burn.
## `inner` = safe eye around its centre, `near` = whoever stands this close to him is in the lee of his own body.
class Wave extends Haz:
	const BACK := 0.7
	var c := Vector3.ZERO; var r1 := 10.0; var v := 11.0; var info: HitInfo; var inner := 0.0; var near := 0.0; var r := 0.8; var seen := {}; var hold := 0.0; var color := Color.WHITE; var lit := false
	func tick(d: float) -> bool:
		if t < hold: return true
		if not lit: lit = true; Vfx.shockwave(c, r1, r1 / v, color); Sfx.play_at("fire_whoosh", c, -2.0, 0.85)
		r += v * d
		for q: Combatant in M.foes():
			if done.has(q): continue
			var o := (q.global_position - c).slide(Vector3.UP); var L := o.length()
			if (lee(q) or L < inner) and r > L - q.body_radius: done[q] = true; continue # it went past you, it will not turn round
			if L < inner or L > r + q.body_radius or L < r - BACK - q.body_radius or absf(q.global_position.y - c.y) > 1.2: continue
			if q.iframes:
				if not seen.has(q): seen[q] = true; q.hit_received.emit(info, HitInfo.Result.DODGED)
				continue
			if M.touch(q, info, o) != HitInfo.Result.IGNORED: done[q] = true
		return r < r1
	func lee(q: Combatant) -> bool: return near > 0.0 and (q.global_position - M.boss.global_position).slide(Vector3.UP).length() < near
	func eta(q: Combatant) -> float:
		var L := (q.global_position - c).slide(Vector3.UP).length()
		return INF if done.has(q) or lee(q) or L < inner or L > r1 or L < r - BACK - q.body_radius else maxf(0.0, (L - r - q.body_radius) / v) + maxf(0.0, hold - t)
func wave(center: Vector3, r1: float, speed: float, info: HitInfo, color := Color(1.0, 0.5, 0.18), inner := 0.0, near := 0.0, hold := 0.0) -> void: ## hold = the ground glows this long before it erupts: the second beat after a slam
	var h := Wave.new(); h.hold = hold; h.color = color; h.c = center; h.r1 = r1; h.v = speed; h.info = info; h.inner = inner; h.near = near; add(h)
	if hold > 0.0: Vfx.telegraph(center, 3.2, hold, color)

## Flame crescent: a wide arc skimming the ground.
class Arc extends Haz:
	var n: Node3D; var dir := Vector3.FORWARD; var v := 15.0; var w := 4.0; var info: HitInfo; var life := 1.6
	func tick(d: float) -> bool:
		var side := dir.cross(Vector3.UP).normalized() * w * 0.46; var a := n.global_position; var b := a + dir * v * d
		Combat.sweep(M.boss, a - side, a + side, b - side, b + side, 0.38, done, func(q: Combatant, p: Vector3, nn: Vector3) -> void:
			if M.touch(q, info, dir, p, nn) == HitInfo.Result.IGNORED: done.erase(q))
		n.global_position = b
		return t < life and not M.wall(b - dir * 0.5, b + dir * 0.8)
	func end() -> void:
		if is_instance_valid(n): n.call("stop")
	func eta(q: Combatant) -> float:
		var o := q.global_position - n.global_position; var along := o.dot(dir); return maxf(0.0, along - 0.6) / v if along > -0.6 and absf(o.dot(dir.cross(Vector3.UP))) < w * 0.5 + 0.6 and not done.has(q) else INF
func crescent(from: Vector3, dir: Vector3, speed: float, width: float, info: HitInfo) -> void:
	var h := Arc.new(); h.dir = dir.slide(Vector3.UP).normalized(); h.v = speed; h.w = width; h.info = info; h.n = Vfx.crescent(width); add_child(h.n); h.n.global_position = from; h.n.look_at(from + h.dir, Vector3.UP, true); add(h); Sfx.play_at("fire_whoosh", from, 2.0)
func wall(a: Vector3, b: Vector3) -> Dictionary: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1))

## A blade that hangs in the crown behind his shoulders (tip outwards), turns on you, commits to a straight line. The turn is the tell: dodge the launch, not the aim. `gate` may hold the launch back while he himself is about to strike.
class Blade extends Haz:
	var tell := 0.42 ## seconds between the cue and the launch
	var n: Node3D; var hub: Callable; var from: Callable; var wait := 1.0; var v := 25.0; var info: HitInfo; var gate: Callable; var goal := Vector3.INF; var lead := 0.0; var st := 0; var dir := Vector3.DOWN; var ts := 0.0; var hum: Node; var stuck := false; var quiet := false
	func tick(d: float) -> bool:
		if not is_instance_valid(n): return false
		var q: Player = Game.player; ts += d
		match st:
			0: # hanging in the halo
				if from.is_valid(): n.global_position = n.global_position.lerp(from.call(t), 1.0 - exp(-14.0 * d))
				if hub.is_valid() and ts < wait - 0.45: _point((n.global_position - (hub.call() as Vector3)).normalized(), 1.0 - exp(-9.0 * d))
				else: _aim(q, 1.0 - exp(-11.0 * d))
				if ts >= wait and (not gate.is_valid() or gate.call(_flight(q) + tell) or ts > wait + 9.0): st = 1; ts = 0.0; _cue()
			1: # drawn back: the tell
				n.global_position -= dir * d * (1.1 if ts < tell - 0.08 else 0.0); _aim(q, 1.0 - exp(-12.0 * d))
				if ts >= tell: st = 2; ts = 0.0; if n.has_method("launch"): n.call("launch")
			2:
				var a := n.global_position; var b := a + dir * v * d
				if Combat.bolt(M.boss, a, b + dir * 0.55, 0.13, _soft(), done): return false
				var w := M.wall(a, b + dir * 0.45); n.global_position = b
				if w: _land(w)
				return stuck if w else ts < 2.4
			3: return ts < 1.1
		return true
	func _soft() -> HitInfo:
		if M.boss.mercy(Game.player): done[Game.player] = true
		return info
	func _cue() -> void: if not quiet: Sfx.play_at("sword_launch", n.global_position, -2.0)
	func _flight(q: Combatant) -> float: return n.global_position.distance_to(q.hurt_center()) / v
	func _aim(q: Player, k: float) -> void:
		var to := (goal if goal != Vector3.INF else q.global_position + Vector3.UP * 0.95 + Vector3(q.velocity.x, 0, q.velocity.z) * lead) - n.global_position; dir = to.normalized(); _point(dir, k)
	func _point(v: Vector3, k: float) -> void:
		var z := n.global_basis.z.normalized().slerp(v, k).normalized() if n.global_basis.z.normalized().dot(v) > -0.99 else v; n.look_at(n.global_position + z, Vector3.UP if absf(z.y) < 0.98 else Vector3.RIGHT, true)
	func _land(w: Dictionary) -> void: Vfx.sparks(w.position, w.normal, 14, 6.0, 0.6); Vfx.crack(w.position, 0.45, 0.8, 3.0); Sfx.play_at("sword_impact", w.position, -4.0 if quiet else 0.0); st = 3; ts = 0.0
	func end() -> void:
		if is_instance_valid(hum): hum.queue_free()
		if is_instance_valid(n):
			if n.has_method("shatter"): n.call("shatter")
			else: n.call("stop")
	func eta(q: Combatant) -> float: return INF if st in [0, 3] or done.has(q) else _flight(q) + (tell - ts if st == 1 else 0.0)
func sword(start: Vector3, wait: float, speed: float, info: HitInfo, from := Callable(), gate := Callable(), hub := Callable(), lead := 0.1, size := 1.0) -> void:
	var h := Blade.new(); h.wait = wait; h.v = speed; h.info = info; h.from = from; h.gate = gate; h.hub = hub; h.lead = lead; h.tell = 0.6; h.n = Vfx.spectral_sword(2.3); add_child(h.n); h.n.scale = Vector3.ONE * size; h.n.global_position = start; add(h); h.hum = Sfx.loop_on("sword_hum", h.n, -4.0)
## Ember feather: same rules, shorter hang, sticks in the floor and burns out.
func feather(start: Vector3, wait: float, speed: float, info: HitInfo, goal: Vector3, quiet: bool) -> void:
	var h := Blade.new(); h.wait = wait; h.v = speed; h.info = info; h.goal = goal; h.stuck = true; h.quiet = quiet; h.n = Vfx.feather(1.25); add_child(h.n); h.n.global_position = start; add(h)

## Line of eruptions: glowing cracks race out first, then fire marches along them.
class Fissure extends Haz:
	var from := Vector3.ZERO; var dir := Vector3.FORWARD; var n := 8; var delay := 0.8; var gap := 2.0; var step := 0.055; var info: HitInfo; var i := 0
	func tick(_d: float) -> bool:
		while i < n and t >= delay + i * step:
			var p := from + dir * (1.6 + i * gap); Vfx.eruption(p, 1.25); M.burst(p, 1.15, info, 2.6, done); if i % 2 == 0: Sfx.play_at("fissure_erupt", p, -4.0); Game.shake(0.1, p)
			i += 1
		return i < n
	func eta(q: Combatant) -> float:
		var o := q.global_position - from; var al := o.dot(dir); return maxf(0.0, delay + maxf(0.0, al - 1.6) / gap * step - t) if not done.has(q) and al > 0.0 and al < n * gap + 1.6 and absf(o.dot(dir.cross(Vector3.UP))) < 1.6 else INF
func fissure(from: Vector3, dir: Vector3, count: int, info: HitInfo, delay := 0.8, done := {}) -> void:
	var h := Fissure.new(); h.from = from; h.dir = dir.slide(Vector3.UP).normalized(); h.n = count; h.info = info; h.delay = delay; h.done = done; add(h); Vfx.fissure_line(from, h.dir, 1.6 + count * h.gap, delay)

## Greatsword or body meets the floor.
func slam(center: Vector3, radius: float, info: HitInfo, big := false) -> void:
	Vfx.crack(center, radius * 0.8, 1.2 if big else 0.7, 7.0); Vfx.shockwave(center, radius * 1.25, 0.4, Color(1.0, 0.6, 0.3)); Vfx.dust(center, 3.0 if big else 1.8, Vector3.ZERO); Vfx.ripple(center, radius * 2.0, 1.0); Game.shake(0.85 if big else 0.55, center); Sfx.play_at("boss_slam", center, 2.0 if big else 0.0); Game.rumble(0.5, 1.0, 0.35); burst(center, radius, info)
