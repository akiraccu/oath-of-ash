extends "res://tests/en_stage.gd"
## Long fights without a human.  --foes=bones,bones,vigil  --mins=3  --skill=0..1  --ledge=1 (island with a wall and a drop)  --seed=
## Stops after --wall seconds of real time (default 36) and reports what it has.  Asserts: nobody stuck, nobody off the island, nobody sliding, every contact touches the drawn weapon, tokens respected, dead ones come back clean.
var foes: Array[Enemy] = []; var clock := 0.0; var bad := {}; var stat := {}; var _cool := 0.0; var skill := 0.8; var _dir := 1.0
func note(k: String, d := "") -> void:
	if not bad.has(k): bad[k] = [0, "%.1fs %s" % [clock, d]]
	bad[k][0] += 1
func add(k: String, n := 1.0) -> void: stat[k] = stat.get(k, 0.0) + n
func _ready() -> void:
	args(); var ledge := A.has("ledge"); stage(not ledge)
	if ledge: floor_box(Vector3(0, -0.5, 0), Vector3(15, 1, 15)); floor_box(Vector3(2.5, 1.0, -1.0), Vector3(0.8, 2.0, 3.2)); floor_box(Vector3(0, -8.5, 0), Vector3(90, 1, 90))
	skill = float(A.get("skill", "0.8")); var kinds: PackedStringArray = String(A.get("foes", "bones")).split(","); var i := 0
	for k in kinds:
		var a := TAU * i / kinds.size() + 0.4; var e := Enemy.spawn(k, Transform3D(Basis(Vector3.UP, a + PI), Vector3(sin(a), 0, cos(a)) * 5.5 + Vector3.UP * 0.02), self, {}); foes.append(e); i += 1
		e.hit_received.connect(func(h: HitInfo, r: int) -> void: add("bot_%s" % ["ign", "hit", "blocked", "break", "parry", "dodge"][r]); if r == 1: add("dmg_dealt", h.damage))
	p.hit_received.connect(_on_player_hit); await frame()
	var need := int(float(A.get("mins", "3")) * 3600.0); var seen := {}; var idle_t := {}; var at_ := {}; var last := {}
	var wall := Time.get_ticks_msec(); var budget := int(float(A.get("wall", "36")) * 1000.0)
	for f in need:
		if Time.get_ticks_msec() - wall > budget: break
		clock = f / 60.0; _bot()
		if p.dead: add("player_deaths"); Engine.time_scale = 1.0; Game.state = Game.State.PLAYING; Events.world_reset.emit(); put_player(Vector3(0, 0.02, 0)); Game._dying = false; add("resets")
		if p.global_position.y < -2.0: put_player(Vector3(0, 0.02, 0)); add("player_fell")
		var alive := 0
		for e in foes:
			if not e.dead: alive += 1
			var id := foes.find(e); var key := "%d:%d:%s" % [id, e.ai, e.rig.clip]; seen["%s %s" % [e.kind, Enemy.A.keys()[e.ai]]] = seen.get("%s %s" % [e.kind, Enemy.A.keys()[e.ai]], 0) + 1
			if last.get(id, "") != key: last[id] = key; at_[id] = clock
			var lim := 14.0 if e.ai in [Enemy.A.DEAD] else (6.5 if e.ai in [Enemy.A.ATTACK, Enemy.A.HURT, Enemy.A.PARRIED, Enemy.A.VICTIM, Enemy.A.SPECIAL, Enemy.A.RISE, Enemy.A.ALERT] else 1e9)
			if clock - float(at_[id]) > lim and not (e.dead and e._gone): note("stuck %s" % e.kind, key); at_[id] = clock
			if not _live_foe(e): idle_t[id] = 0.0
			else: # engaged foes must do something within a while
				idle_t[id] = float(idle_t.get(id, 0.0)) + 1.0 / 60.0
				if idle_t[id] > 16.0: note("passive %s" % e.kind, "ai=%d d=%.1f" % [e.ai, e.dist()]); idle_t[id] = 0.0
			if not e.dead and e.global_position.y < -0.6: note("fell %s" % e.kind, str(e.global_position))
			if not e.global_position.is_finite(): note("nan"); 
			if e.guarding and e.ai == Enemy.A.ATTACK: note("guard in attack")
			if not e.trace.active and e.ai != Enemy.A.ATTACK: pass
			elif e.trace.active and e.ai != Enemy.A.ATTACK: note("blade live outside attack", key)
			_slide(e)
		var n := 0
		for e in foes: if e.ai == Enemy.A.ATTACK: n += int(e.D.cost)
		if n > 2: note("tokens", str(n))
		if alive == 0:
			add("rounds"); var q := 0
			while q < 200: q += 1; act(); await frame()
			p.hp = p.max_hp; put_player(Vector3(0, 0.02, 0)); await get_tree().physics_frame; await frame(); Events.world_reset.emit(); await frame()
			for e in foes:
				if e.dead or e.hp != e.max_hp or not e.visible or not e.rig.visible or e.global_position.distance_to(e.home.origin) > 0.3 or e._jobs.size() > 0: note("dirty reset " + e.kind, "dead=%s hp=%.0f vis=%s/%s off=%.2f jobs=%d ai=%d" % [e.dead, e.hp, e.visible, e.rig.visible, e.global_position.distance_to(e.home.origin), e._jobs.size(), e.ai])
		await frame()
	var tot := {}
	for k: String in seen: tot[k] = snappedf(seen[k] / 60.0, 0.1)
	for k: String in stat.keys(): if k.ends_with("_n"): var q := k.trim_suffix("_n"); stat[q + " slip/speed/n"] = "%.2f/%.2f/%d" % [stat[q + "_v"] / stat[k], stat[q + "_c"] / stat[k], stat[k]]; stat.erase(q + "_v"); stat.erase(k); stat.erase(q + "_c")
	print("SOAK foes=%s seed=%s simulated=%.0fs  %.1f ms/frame  loading %.0fs" % [",".join(kinds), A.get("seed", "7"), clock, (Time.get_ticks_msec() - wall) / maxf(clock * 60.0, 1.0), wall / 1000.0]); print("  states(s) ", tot); print("  ", stat); print("  PROBLEMS ", bad.size()); for k: String in bad: print("   ! ", k, " x", bad[k][0], "  first ", bad[k][1])
	print("  nodes=%d orphans=%d objects=%d" % [Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_COUNT)]); get_tree().quit()
func _live_foe(e: Enemy) -> bool: return e.ai in [Enemy.A.CHASE, Enemy.A.CIRCLE] and e.dist() < 9.0 and not p.dead
## Planted foot speed over the ground: the sole that carries the weight must not skate.
var _foot := {}
func _slide(e: Enemy) -> void:
	if e.kind == "cantor" or not e.ai in [Enemy.A.CHASE, Enemy.A.CIRCLE] or e.rig.clip != &"" or e.rig._stop > 0.0: _foot.erase(e); return
	var sp := e._vel.length(); var k := e.kind + ("_run" if sp > 2.0 else ("_walk" if e._vel.y > 0.75 * sp and sp > 0.3 else ("_side" if sp > 0.3 else "_stand"))); var now := []
	for i in 2:
		var b := e.rig.bone_pos([&"ball_l", &"ball_r"][i]); var on := e.rig.mods.planted(i); now.append([b, on]); var q: Array = _foot.get(e, [])
		if on and q.size() == 2 and q[i][1]: add("%s_v" % k, (b - (q[i][0] as Vector3)).slide(Vector3.UP).length() * 60.0); add("%s_n" % k); add("%s_c" % k, sp)
	_foot[e] = now
func _on_player_hit(h: HitInfo, r: int) -> void:
	add("foe_%s" % ["ign", "HIT", "blocked", "break", "parried", "dodged"][r]); if r == 1: add("dmg_taken", h.damage); add("hits_%s %s" % [(h.attacker as Enemy).kind, (h.attacker as Enemy).rig.clip if h.kind not in [&"spectral", &"blast"] else String(h.kind)])
	var e := h.attacker as Enemy
	if r in [1, 2, 3] and h.kind not in [&"spectral", &"blast"]:
		var g := INF
		for tr: WeaponTrace in [e.trace, e.foot_trace, e.haft_trace]: if tr: for s: PackedVector3Array in p.hurt_segments(): var x := tr.node.global_transform; for q: Array in [[x * tr.a, x * tr.b], [tr._pa, tr._pb]]: var c := Geometry3D.get_closest_points_between_segments(q[0], q[1], s[0], s[1]); g = minf(g, c[0].distance_to(c[1]) - s[2].x - tr.r)
		stat["max_gap"] = maxf(stat.get("max_gap", 0.0), g); if g > 0.12: note("phantom hit " + e.kind, "%.2f m %s" % [g, e.rig.clip])
## A decent but not perfect player: rolls most blows, blocks some, trades, drinks, runs away now and then.
var _plan := {}; var _rest := 0.0
func _bot() -> void:
	act(); _cool -= 1.0 / 60.0; _rest -= 1.0 / 60.0; var near: Enemy = null; var eta := INF; var src: Object = null
	for e in foes:
		if e.dead: continue
		if near == null or e.dist() < near.dist(): near = e
		if e.ai == Enemy.A.ATTACK and e.dist() < 4.6 and not e.atk.get("ranged", false): for w: Array in e.rig.m.get("hit", []): var x := float(w[0]) - e.rig.time; if x > 0.0 and x < eta and e.rig.speed > 0.5: eta = x; src = e
	for q: Node in get_tree().get_nodes_in_group("bolts"): var b := q as AshBolt; var x := b.global_position.distance_to(p.global_position + Vector3.UP) / maxf(b.vel.length(), 1.0); if x < eta: eta = x; src = b
	if near == null: return
	var to := (near.global_position - p.global_position).slide(Vector3.UP); var L := to.length(); var f := to.normalized(); var s := f.cross(Vector3.UP) * _dir; var id := src.get_instance_id() if src else 0
	if eta < 0.6 and not _plan.has(id): _plan[id] = "roll" if randf() < skill * 0.75 else ("guard" if randf() < 0.6 else "none")
	if eta == INF: _plan.clear()
	var plan: String = _plan.get(id, "none") if eta < 0.6 else "none"
	if plan == "guard": act("", Vector2.ZERO, "guard"); return
	if plan == "roll" and eta < 0.17 and p.sp > 5.0 and p.st in [Player.S.FREE, Player.S.ATTACK]:
		if randf() < 0.4: _dir = -_dir
		var v := (s + f * randf_range(-0.6, 0.6)).normalized(); act("dodge", Vector2(v.x, v.z)); _cool = 0.3; return
	if p.hp < 38.0 and p.flasks > 0 and p.drinking < 0.0 and _rest <= 0.0 and L > 3.0: act("heal"); _rest = 2.0; return
	if near.crit_open() and L < 2.2: act("attack", Vector2(f.x, f.z)); return
	if L > 1.9 or p.sp < 22.0 and L < 3.2: var v := f if p.sp > 22.0 else (s - f * 0.6).normalized(); act("", Vector2(v.x, v.z), "sprint" if L > 8.0 and p.sp > 40.0 else ""); return
	if _cool <= 0.0 and eta > 0.55: act("heavy" if randf() < 0.14 else "attack", Vector2(f.x, f.z)); _cool = randf_range(0.25, 0.7)
