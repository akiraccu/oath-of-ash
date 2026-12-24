extends "res://tests/en_soak.gd"
## The shipped level with its shipped foes: the bot walks up to every spawn and fights for --secs simulated seconds (default 40), then leaves; the foe has to find home.
## Asserts on real geometry: nobody stuck, passive, fallen, inside a wall, or lost. Headless is enough.  --only=index
var W: Node3D
func _floor_y(x: Vector3) -> float: var r := get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(x + Vector3.UP * 1.2, x + Vector3.DOWN * 3.0, 1)); return (r.position as Vector3).y if r else -INF
func _in_wall(e: Enemy) -> bool:
	var q := PhysicsShapeQueryParameters3D.new(); var s := SphereShape3D.new(); s.radius = 0.12; q.shape = s; q.transform = Transform3D(Basis(), e.global_position + Vector3.UP * 1.1); q.collision_mask = 1; return not get_world_3d().direct_space_state.intersect_shape(q, 1).is_empty()
func _spot(e: Enemy) -> Vector3: ## 4..7 m in front of him, on his floor or below his ledge, in sight
	for r: float in [6.0, 4.5, 7.5, 3.2]:
		for i in 12:
			var a := e.home.basis.get_euler().y + TAU * (i / 12.0) * (1 if i % 2 else -1); var x := e.home.origin + Vector3(sin(a), 0, cos(a)) * r; var y := _floor_y(x)
			if y > -900.0 and absf(y - e.home.origin.y) < 1.0 and e._ray(e.home.origin + Vector3.UP * 1.5, Vector3(x.x, y + 1.0, x.z)).is_empty(): return Vector3(x.x, y + 0.03, x.z)
	return Vector3.INF
func _ready() -> void:
	args(); Game.progress = Game.fresh(); W = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("auto_area", false); add_child(W)
	while not W.get("ready_"): await get_tree().process_frame
	p = Player.new(); add_child(p); Game.player = p; cam = SoulsCamera.new(); add_child(cam); cam.target = p; p.auto = idle(); Game.state = Game.State.PLAYING; await frame()
	var all: Array = W.get("enemies"); var secs := float(A.get("secs", "40")); print("LEVEL foes ", all.size())
	for i in all.size():
		if A.has("only") and int(A.only) != i: continue
		var e: Enemy = all[i]; bad = {}; stat = {}; for o: Enemy in all: o.persistent_dead = false
		foes.assign(all.filter(func(o: Enemy) -> bool: return o.home.origin.distance_to(e.home.origin) < 9.0)); Events.world_reset.emit(); await frame()
		var at := _spot(e)
		if at == Vector3.INF: print("  foe %d %s at %s: no fair spot near him" % [i, e.kind, e.home.origin]); continue
		put_player(at, atan2(e.home.origin.x - at.x, e.home.origin.z - at.z)); if e.ai == Enemy.A.SLEEP: e.rise()
		var idle_t := {}; var wall_t := {}; var at_ := {}; var last := {}; var states := {}; var kills := 0; var far := 0.0; var most := int(secs * 60.0)
		for f in most:
			clock = f / 60.0; _bot(); p.hp = maxf(p.hp, 60.0); p.sp = maxf(p.sp, 40.0)
			if p.global_position.y < e.home.origin.y - 9.0: note("player fell"); put_player(at)
			for o: Enemy in foes:
				var id := foes.find(o); if o.dead: at_[id] = clock; continue
				var key := "%d:%s" % [o.ai, o.rig.clip]; states[Enemy.A.keys()[o.ai]] = states.get(Enemy.A.keys()[o.ai], 0) + 1; if last.get(id, "") != key: last[id] = key; at_[id] = clock
				if clock - float(at_.get(id, clock)) > 7.0 and not o.ai in [Enemy.A.IDLE, Enemy.A.PATROL, Enemy.A.SLEEP, Enemy.A.CIRCLE, Enemy.A.CHASE, Enemy.A.RETURN]: note("stuck %s" % o.kind, key); at_[id] = clock
				idle_t[id] = float(idle_t.get(id, 0.0)) + 1.0 / 60.0 if _live_foe(o) and o.can_reach() else 0.0
				if idle_t[id] > 14.0: note("passive %s" % o.kind, "ai=%d d=%.1f at %s player %s los=%s stuck=%.1f" % [o.ai, o.dist(), o.global_position, p.global_position, o._los, o._stuck]); idle_t[id] = 0.0
				wall_t[id] = float(wall_t.get(id, 0.0)) + 1.0 / 60.0 if o.rig.visible and _in_wall(o) else 0.0
				if wall_t[id] > 0.4: note("in a wall %s" % o.kind, str(o.global_position)); wall_t[id] = -5.0
				if o.global_position.y < o.home.origin.y - (5.5 if o.kind == "cantor" else 3.0): note("fell %s" % o.kind, str(o.global_position))
				far = maxf(far, o.global_position.distance_to(o.home.origin))
			if foes.all(func(o: Enemy) -> bool: return o.dead):
				kills += 1; for q in 150: act(); await frame()
				put_player(at); Events.world_reset.emit(); await frame()
			await frame()
		# leave: he gives up and walks home
		p.revive(Transform3D(Basis(), W.get("spawn").origin if e.home.origin.z < 60.0 else (W.get("mark").altar as Transform3D).origin)); var n := 0
		while n < 60 * 45 and foes.any(func(o: Enemy) -> bool: return not o.dead and not o.ai in [Enemy.A.IDLE, Enemy.A.PATROL, Enemy.A.SLEEP]):
			act(); n += 1
			if A.has("trace") and n % 90 == 0: print("   t=%.1f " % (n / 60.0), foes.map(func(o: Enemy) -> String: return "%s %s home %.2f unseen %.1f lost %.1f stuck %.1f los %s vel %.2f yaw %.2f" % [Enemy.A.keys()[o.ai], o.global_position.snappedf(0.01), o.global_position.distance_to(o.home.origin), o._unseen, o._lost, o._stuck, o._los, o._vel.length(), wrapf(o.home.basis.get_euler().y - o.rotation.y, -PI, PI)]))
			await frame()
		for o: Enemy in foes: if not o.dead and not o.ai in [Enemy.A.IDLE, Enemy.A.PATROL, Enemy.A.SLEEP]: note("lost %s" % o.kind, "ai=%d %.1f m from home at %s stuck=%.1f" % [o.ai, o.global_position.distance_to(o.home.origin), o.global_position, o._stuck])
		for k: String in states: states[k] = snappedf(states[k] / 60.0, 0.1)
		print("  foe %d %-6s at %s  group %d  cleared %d  farthest %.1f m  home after %.0f s  PROBLEMS %d\n     %s" % [i, e.kind, e.home.origin, foes.size(), kills, far, n / 60.0, bad.size(), states]); for k: String in bad: print("     ! ", k, " x", bad[k][0], "  first ", bad[k][1])
	print("LEVEL END"); get_tree().quit()
