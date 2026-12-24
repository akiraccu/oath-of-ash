extends Node3D
## Real gameplay against the real foes in the real level: a skilled bot holds the pad, foes think for themselves. Record with --write-movie.
##   --part=123 (1 bones that rise in the Sunken Ward, 2 the Ash Cantor, 3 the Cursed Vigilant on the Cathedral Steps)   --seed=   --draft (flat floor instead of the level, for timing runs)
var p: Player; var c: SoulsCamera; var A := {}; var veil: ColorRect; var T := 0.0; var foes: Array[Enemy] = []; var W: Node3D; var _snap: Array = []
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	var cl := CanvasLayer.new(); cl.layer = 99; add_child(cl); veil = ColorRect.new(); veil.color = Color.BLACK; veil.set_anchors_preset(Control.PRESET_FULL_RECT); cl.add_child(veil); seed(int(A.get("seed", "4"))); if A.has("snap"): _snap = Array(String(A.snap).split(","))
	Game.progress = Game.fresh(); Game.progress.ash = 380
	if A.has("draft"):
		for q: Array in [[Vector3(0, -4.45, -10), Vector3(60, 1, 60)], [Vector3(0, 3.5, -70), Vector3(60, 1, 50)]]: var b := StaticBody3D.new(); var cs := CollisionShape3D.new(); var s := BoxShape3D.new(); s.size = q[1]; cs.shape = s; b.add_child(cs); add_child(b); b.position = q[0]
	else:
		W = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("with_foes", false); W.set("auto_area", false); add_child(W)
		while not W.get("ready_"): await get_tree().process_frame
	var ui: Node = (load("res://ui/ui.tscn") as PackedScene).instantiate(); add_child(ui); Enemy.warm()
	p = Player.new(); add_child(p); Game.player = p; p.auto = {"world": true}; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; await fr(10)
	print("FILM START frame ", Engine.get_process_frames())
	var parts: String = A.get("part", "123")
	if "1" in parts:
		await _open(Vector3(0.4, -3.9, -2.6), PI, [["bones", Vector3(1.5, -3.95, -9.4), 0.4, {"asleep": true, "wake_r": 5.6}], ["bones", Vector3(-1.6, -3.95, -11.2), 0.1, {"asleep": true, "wake_r": 6.4, "variant": "bare"}]], "ward"); await _fight(13.0)
	if "2" in parts: await _open(Vector3(-1.2, -3.9, -14.5), PI, [["cantor", Vector3(-1.4, -3.94, -24.6), 0.0, {}]], "ward"); await _fight(17.0)
	if "3" in parts: await _open(Vector3(0, 4.1, -54.6), PI, [["vigil", Vector3(0, 4.05, -61.8), 0.0, {}]], "steps"); await _fight(26.0)
	await fr(10); print("FILM END frame ", Engine.get_process_frames(), "  t=%.1f" % T); get_tree().quit()
func _open(at: Vector3, yaw: float, list: Array, mood: String) -> void:
	for e in foes: if is_instance_valid(e): e.queue_free()
	foes.clear(); await fr(2); Vfx.clear(); c.set_lock(null); p.revive(Transform3D(Basis(Vector3.UP, yaw), at)); p.rig.m = {}; if W:
		W.call("set_mood", mood, 0.0); var beds := {}; var am: Dictionary = World.AMB[mood]
		for k: String in am: if Sfx.has(k): beds[k] = am[k]
		Sfx.ambience(beds, 0.6)
	for q: Array in list: foes.append(Enemy.spawn(q[0], Transform3D(Basis(Vector3.UP, q[2]), q[1]), self, q[3])); var k: String = q[0]; foes[-1].hit_received.connect(func(h: HitInfo, r: int) -> void: print("%6.2f   %s %s %.0f" % [T, k, HitInfo.Result.keys()[r], h.damage]))
	if not p.hit_received.is_connected(_hurt): p.hit_received.connect(_hurt)
	var sd: PackedStringArray = String(A.get("seeds", "4,4,4")).split(","); seed(int(sd[{"bones": 0, "cantor": 1, "vigil": 2}[list[0][0]]])); _plan.clear(); _swings = 0; _cool = 0.0; _flip = 0.0; print("PART ", list[0][0], " frame ", Engine.get_process_frames())
	_go = false; await fr(24); c.snap(); await fr(3); create_tween().tween_property(veil, "color:a", 0.0, 0.45)
func _hurt(h: HitInfo, r: int) -> void: print("%6.2f       PLAYER %s %.0f by %s  hp %.0f" % [T, HitInfo.Result.keys()[r], h.damage, (h.attacker as Enemy).rig.clip, p.hp])
func _fight(most: float) -> void:
	var t0 := T; var end := -1.0; var st := {}
	while T - t0 < most:
		await get_tree().process_frame; var d := get_process_delta_time(); T += d; _bot(d)
		if end > 0.0 and foes[0].kind == "vigil" and T < end - 3.9 and T > end - 5.2: var u := (foes[0].global_position - p.global_position).slide(Vector3.UP).normalized(); var w := (u.cross(Vector3.UP) * _dir - u * 0.55).normalized() * 0.5; act("", Vector2(w.x, w.z)) # steps aside and lets him kneel
		for e in foes: var k := "%d %s" % [e.ai, e.rig.clip]; if st.get(e, "") != k: st[e] = k; if e.ai in [Enemy.A.ATTACK, Enemy.A.PARRIED, Enemy.A.VICTIM, Enemy.A.SPECIAL, Enemy.A.DEAD, Enemy.A.RISE]: print("%6.2f %s%d %s %s  d=%.1f" % [T, e.kind, foes.find(e), Enemy.A.keys()[e.ai], e.rig.clip, e.dist()])
		if p.dead: print("PLAYER DIED"); break
		if _snap.size() > 0 and T >= float(_snap[0]): await RenderingServer.frame_post_draw; get_viewport().get_texture().get_image().save_jpg("user://shots/%s_%s.jpg" % [A.get("out", "en_snap"), _snap[0]], 0.92); _snap.remove_at(0); if _snap.is_empty(): get_tree().quit()
		if end < 0.0 and foes.all(func(e: Enemy) -> bool: return e.dead): end = T + {"bones": 1.5, "cantor": 2.4, "vigil": 5.6}[foes[0].kind]
		if end > 0.0 and T > end: break
	await create_tween().tween_property(veil, "color:a", 1.0, 0.4).finished; p.auto = {"world": true}

# ---------- the bot: reads tells like a good player, keeps his distance, takes what is offered ----------
var _go := false; var _cool := 0.0; var _dir := 1.0; var _plan := {}; var _swings := 0; var _flip := 0.0; var _roll_v := Vector2.ZERO; var _wait_ := 0.0
func act(press := "", mv := Vector2.ZERO, hold := "") -> void: p.auto = {"world": true, "move": mv, "press": {press: true} if press != "" else {}, "hold": {hold: true} if hold != "" else {}}
func _bot(d: float) -> void:
	act(); _cool -= d; _flip -= d; _wait_ -= d; var foe: Enemy = null; var eta := INF; var src: Object = null; var busy := false
	for e in foes:
		if e.dead or e.ai == Enemy.A.SLEEP: continue
		if foe == null or e.dist() < foe.dist() - 0.5: foe = e
		if e.ai == Enemy.A.ATTACK and not e.atk.get("ranged", false):
			for w: Array in e.rig.m.get("hit", []):
				var x := float(w[0]) - e.rig.time
				if x > 0.0 and x < eta and e.dist() < 4.4: eta = x if e.rig.speed > 0.5 else maxf(x, 0.3); src = e
				if e.rig.time < float(w[1]) + 0.05 and x < 0.75: busy = true
	for q: Node in get_tree().get_nodes_in_group("bolts"): var b := q as AshBolt; var x := (b.global_position.distance_to(p.global_position + Vector3.UP) - 0.4) / maxf(b.vel.length(), 1.0); if x < eta and b.near > 0.6: eta = x; src = b
	for e in foes: if e.kind == "cantor" and not e.dead: for m: Dictionary in e.get("_marks"): if m.pos != null and m.t < 0.45 and p.global_position.distance_to(m.pos) < 1.8 and m.t < eta: eta = m.t; src = e
	if foe == null: # walk on
		if foes.any(func(e: Enemy) -> bool: return not e.dead): act("", Vector2(0, -0.5 if foes[0].kind == "bones" else -1))
		return
	if c.lock == null and foe.dist() < 11.0 and not foe.invulnerable and foe.ai != Enemy.A.RISE: c.set_lock(foe)
	elif c.lock and c.lock != foe and foe.dist() < 2.2 and not foe.invulnerable and (c.lock as Enemy).dist() > 3.4: c.set_lock(foe)
	var to := (foe.global_position - p.global_position).slide(Vector3.UP); var L := to.length(); var f := to.normalized(); var s := f.cross(Vector3.UP) * _dir; var id := (src.get_instance_id() * 7 + (int((src as Enemy).rig.time > 0.8) if src is Enemy else 0)) if src else 0
	if _flip <= 0.0: _flip = randf_range(1.4, 2.8); if randf() < 0.5: _dir = -_dir
	if eta < 0.5 and not _plan.has(id): var pa: bool = src is Enemy and (src as Enemy).atk.get("parry", false) and foes.filter(func(e: Enemy) -> bool: return not e.dead).size() < 3; _plan[id] = "parry" if pa and randf() < (0.6 if foe.kind == "vigil" else 0.3) else ("guard" if src is AshBolt and randf() < 0.3 else "roll")
	if eta < 0.5 and p.sp > 0.0:
		match _plan[id]:
			"guard": act("", Vector2.ZERO, "guard"); return
			"parry": if eta < 0.13 and p.st in [Player.S.FREE, Player.S.ATTACK, Player.S.ROLL]: act("parry"); return
			"roll": if eta < 0.17 and p.st in [Player.S.FREE, Player.S.ATTACK, Player.S.CHARGE]: var v := (s + f * (0.7 if foe.kind == "vigil" else 0.3)).normalized(); _roll_v = Vector2(v.x, v.z); act("dodge", _roll_v); _cool = 0.1; _swings = 0; return
	if p.st == Player.S.ROLL: act("", _roll_v); return
	if foe.crit_open(): act("attack" if L < 1.9 and p.st == Player.S.FREE else "", Vector2(f.x, f.z)); return
	var open := foe.ai in [Enemy.A.HURT, Enemy.A.PARRIED, Enemy.A.ALERT] or foe.ai == Enemy.A.ATTACK and not busy or foe.kind == "cantor"
	var want := 1.75 if open or _cool < -1.2 else (3.0 if foe.kind == "vigil" else 2.7)
	if foe.ai == Enemy.A.RISE: want = 3.2
	if L > want + 0.25: act("", Vector2(f.x, f.z) * (1.0 if L > 4.5 or open else 0.5), "sprint" if L > 6.0 and foe.kind != "vigil" and _go else ""); _go = true; return
	if L < 2.1 and _cool <= 0.0 and not busy and p.sp > 24.0 and (open or _cool < -1.0) and p.st in [Player.S.FREE, Player.S.ATTACK] and not foe.invulnerable:
		_swings += 1; act("heavy" if foe.guarding else "attack", Vector2(f.x, f.z)); _cool = 0.3
		if _swings >= (3 if foe.kind == "vigil" else 4): _swings = 0; _cool = 1.1
		return
	if p.st == Player.S.FREE: var v := (s - f * clampf((want - L) * 0.8, -0.3, 1.0)).normalized() * 0.5; act("", Vector2(v.x, v.z))
