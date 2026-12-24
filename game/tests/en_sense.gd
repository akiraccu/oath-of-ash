extends "res://tests/en_stage.gd"
## Eyes, ears and manners of the foes, one PASS / FAIL line each.
var good := 0; var bad := 0
func ok(b: bool, what: String) -> void:
	if b: good += 1
	else: bad += 1
	print("PASS " if b else "FAIL ", what)
func foe(k: String, pos: Vector3, yaw := 0.0, o := {}) -> Enemy: return Enemy.spawn(k, Transform3D(Basis(Vector3.UP, yaw), pos), self, o)
func walk(to: Vector3, hold: String, amt: float, most: float, until: Callable) -> void: ## walks the player with the real controls
	var t := 0.0
	while t < most and not until.call():
		var v := (to - p.global_position).slide(Vector3.UP); if v.length() < 0.2: break
		v = v.normalized() * amt; act("", Vector2(v.x, v.z), hold); await frame(); t += 1.0 / 60.0
	act()
func wait(s: float) -> void: for i in int(s * 60.0): act(); await frame()
func calm(e: Enemy) -> bool: return e.ai in [Enemy.A.IDLE, Enemy.A.PATROL]
func _ready() -> void:
	stage(); await frame(); var no := func() -> bool: return false
	for k: String in ["bones", "vigil"]: # creep up from behind, run him through
		put_player(Vector3(0, 0.02, -8)); var e := foe(k, Vector3(0, 0.02, 0)); await frame(); await walk(Vector3(0, 0, -1.3), "walk", 0.5, 8.0, no); ok(calm(e), k + " does not hear a slow walk from behind"); act("attack"); await frame(); await wait(0.1); ok(e.ai == Enemy.A.VICTIM and p.st == Player.S.CRIT, k + " can be backstabbed out of the dark"); await wait(2.4); e.queue_free(); await frame()
		put_player(Vector3(0, 0.02, -9)); e = foe(k, Vector3(0, 0.02, 0)); await frame(); var at := [0.0]; await walk(Vector3(0, 0, -1.3), "sprint", 1.0, 6.0, func() -> bool: at[0] = e.dist(); return not calm(e)); ok(not calm(e) and at[0] > 1.5 and at[0] < 7.5, k + " hears a sprint from behind at %.1f m" % at[0]); e.queue_free(); await frame()
		put_player(Vector3(0, 0.02, 9), PI); e = foe(k, Vector3(0, 0.02, 0)); await wait(1.6); ok(not calm(e), k + " sees a man 9 m in front"); e.queue_free(); await frame()
	var wall := floor_box(Vector3(0, 1.5, 3), Vector3(6, 3, 0.4)); await get_tree().physics_frame; await get_tree().physics_frame
	put_player(Vector3(0, 0.02, 7), PI); var b := foe("bones", Vector3(0, 0.02, 0)); await wait(3.0); ok(calm(b), "a wall hides the player"); b.queue_free(); wall.queue_free(); await wait(0.1)
	# ambush distance
	put_player(Vector3(0, 0.02, 8), PI); b = foe("bones", Vector3(0, 0.02, 0), 0.0, {"asleep": true, "wake_r": 5.0}); await wait(1.0); ok(b.ai == Enemy.A.SLEEP and cam.find_target(0) != b, "a heap of bones sleeps and cannot be locked on"); await walk(Vector3(0, 0, 3.0), "", 1.0, 5.0, func() -> bool: return b.ai != Enemy.A.SLEEP); ok(b.ai == Enemy.A.RISE and absf(b.dist() - 5.0) < 0.6, "it rises at %.1f m" % b.dist()); await wait(3.2); ok(b.ai in [Enemy.A.CHASE, Enemy.A.CIRCLE, Enemy.A.ATTACK, Enemy.A.ALERT], "and fights"); b.queue_free(); await frame()
	# statue
	put_player(Vector3(0, 0.02, 9), PI); var v := foe("vigil", Vector3(0, 0.02, 0), 0.0, {"statue": true, "wake_r": 6.0}); await wait(2.0); ok(v.ai == Enemy.A.IDLE and v._eye < 0.05, "a dead-eyed Vigilant ignores a man at 9 m"); await walk(Vector3(0, 0, 4.0), "", 1.0, 4.0, func() -> bool: return v.ai != Enemy.A.IDLE); ok(v.ai != Enemy.A.IDLE, "and wakes at %.1f m" % v.dist()); v.queue_free(); await frame()
	# leash: he gives up, walks home, heals
	put_player(Vector3(0, 0.02, 6), PI); b = foe("bones", Vector3(0, 0.02, 0), 0.0, {"leash": 10.0}); await wait(2.0); b.hp = 30.0; put_player(Vector3(0, 0.02, 36), PI); var t := 0.0; var far := 0.0
	while t < 40.0 and not (calm(b) and t > 6.0): p.hp = 100.0; act(); await frame(); t += 1.0 / 60.0; far = maxf(far, b.global_position.length())
	ok(calm(b) and b.global_position.length() < 0.7 and b.hp == b.max_hp, "leash: ran %.1f m, home again after %.0f s, healed" % [far, t]); b.queue_free(); await frame()
	# a ledge: knocked, staggered, attacking towards it
	var isle := floor_box(Vector3(30, 3.5, 0), Vector3(4, 1, 4)); await get_tree().physics_frame; await get_tree().physics_frame
	for k: String in ["bones", "vigil", "cantor"]:
		b = foe(k, Vector3(30, 4.02, 1.2)); b.puppet = true; put_player(Vector3(30, 0.02, 9), PI); await wait(0.2); var low := 9.0
		for i in 5: b.receive_hit(HitInfo.make(p, {"damage": 1.0, "poise": 200.0, "heavy": true, "knockback": 2.5, "dir": Vector3(0, 0, 1), "point": b.global_position + Vector3.UP})); await wait(0.8); low = minf(low, b.global_position.y)
		for a: Dictionary in b.D.attacks: b._begin_attack(a); await wait(1.7); low = minf(low, b.global_position.y)
		ok(low > 3.5, k + " is neither knocked off a ledge nor jumps off it (lowest %.2f)" % low); b.queue_free(); await frame()
	isle.queue_free()
	# patrol
	put_player(Vector3(0, 0.02, 40)); var pts: Array[Vector3] = [Vector3(0, 0, 0), Vector3(4, 0, 0)]; b = foe("bones", Vector3(0, 0.02, 0), 0.0, {"patrol": pts}); var hi := 0.0
	for i in 60 * 16: act(); await frame(); hi = maxf(hi, b.global_position.x)
	ok(hi > 3.2, "a patrol walks its round (%.1f of 4 m)" % hi)
	print("SENSE %d passed, %d failed" % [good, bad]); get_tree().quit(1 if bad else 0)
