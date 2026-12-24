extends Node3D
## The player in the real level: movement on the bridge, then longsword, claymore and katana against the real foes. A scripted pad plays; nothing is staged but the start positions (and the Vigilant enters with 300 of 360 health, to fit the clock).
##   --part=0123   --draft (flat floors instead of the level, for timing)   Record: X="--write-movie out.avi" RES=1920x1080 gd.sh run ...
var p: Player; var c: SoulsCamera; var A := {}; var veil: ColorRect; var T := 0.0; var foes: Array[Enemy] = []; var W: Node3D
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	var cl := CanvasLayer.new(); cl.layer = 99; add_child(cl); veil = ColorRect.new(); veil.color = Color.BLACK; veil.set_anchors_preset(Control.PRESET_FULL_RECT); cl.add_child(veil); Game.progress = Game.fresh()
	if A.has("draft"):
		for q: Array in [[Vector3(0, -0.5, 60), Vector3(60, 1, 90)], [Vector3(0, 3.5, -70), Vector3(60, 1, 50)]]: var b := StaticBody3D.new(); var cs := CollisionShape3D.new(); var s := BoxShape3D.new(); s.size = q[1]; cs.shape = s; b.add_child(cs); add_child(b); b.position = q[0]
	else:
		W = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("with_foes", false); add_child(W)
		while not W.get("ready_"): await get_tree().process_frame
	add_child((load("res://ui/ui.tscn") as PackedScene).instantiate()); Enemy.warm()
	p = Player.new(); add_child(p); Game.player = p; p.auto = {"move": Vector2.ZERO}; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; p.owned = ["ls", "gs", "kt"]; await fr(8)
	print("FILM START frame ", Engine.get_process_frames()); var parts: String = A.get("part", "0123")
	if "0" in parts: await _open("ls", Vector3(0, 0.05, 74), [], "bridge"); await _run()
	if "1" in parts: await _open("ls", Vector3(-1.5, 4.05, -52.5), [["bones", Vector3(-1.2, 4.05, -58.6), 0.0, {}], ["bones", Vector3(1.4, 4.05, -61.5), 0.0, {}]], "steps"); await _fight(["guard", "guard", "parry", "roll", "guard", "parry"], ["chain2", "chain3", "art", "chain2"], 15.0, true)
	if "2" in parts: await _open("gs", Vector3(1.5, 4.05, -52.0), [["bones", Vector3(1.9, 4.05, -59.4), 0.0, {}], ["bones", Vector3(-1.0, 4.05, -61.5), 0.0, {}]], "steps"); await _fight(["roll", "roll", "roll"], ["run", "chain2", "charge", "art", "chain2"], 12.0)
	if "3" in parts: await _open("kt", Vector3(0, 4.05, -52.0), [["vigil", Vector3(0, 4.05, -60.4), 0.0, {}]], "steps"); foes[0].hp = 300.0; await _fight(["deflect", "roll", "deflect", "roll", "deflect"], ["art", "chain3", "chain2", "chain3"], 17.0)
	await fr(8); print("FILM END frame ", Engine.get_process_frames(), "  t=%.1f" % T); get_tree().quit()
func _open(w: String, at: Vector3, list: Array, mood: String) -> void:
	for e in foes: if is_instance_valid(e): e.queue_free()
	foes.clear(); await fr(2); Vfx.clear(); c.set_lock(null); p.revive(Transform3D(Basis(Vector3.UP, PI), at)); p.equip(w, true); p.hp = p.max_hp
	if W: W.call("set_mood", mood, 0.0)
	for q: Array in list: foes.append(Enemy.spawn(q[0], Transform3D(Basis(Vector3.UP, q[2]), q[1]), self, q[3])); var k: String = q[0]; foes[-1].hit_received.connect(func(h: HitInfo, r: int) -> void: print("%6.2f   %s %s %.0f" % [T, k, HitInfo.Result.keys()[r], h.damage]))
	if not p.hit_received.is_connected(_hurt): p.hit_received.connect(_hurt)
	seed(int({"ls": "20", "gs": "5", "kt": "5"}[w] if not A.has("seed") else A.seed)); if W and w != "ls" or W and not list.is_empty(): for t: StringName in [&"steps", &"nave", &"ward"]: W.get("_seen")[t] = true # no banner over a fight
	print("PART ", w, " frame ", Engine.get_process_frames()); p.auto = {"move": Vector2.ZERO}; await fr(26); c.snap(); await fr(3); create_tween().tween_property(veil, "color:a", 0.0, 0.4)
func _hurt(h: HitInfo, r: int) -> void: print("%6.2f       PLAYER %s %.0f by %s  hp %.0f" % [T, HitInfo.Result.keys()[r], h.damage, (h.attacker as Enemy).rig.clip, p.hp])
func _close() -> void: await create_tween().tween_property(veil, "color:a", 1.0, 0.35).finished; p.auto = {"move": Vector2.ZERO}

# ---------- part 0: movement ----------
func _hold(s: float, mv: Vector2, yaw: float, press := "", hold := "") -> void: # stick in world directions, the lens glides to `yaw`; the first frame carries the press
	var t := 0.0; var first := true
	while t < s:
		p.auto = {"world": true, "move": mv, "press": {press: true} if first and press != "" else {}, "hold": {hold: true} if hold != "" else {}}; first = false; await get_tree().process_frame; var d := get_process_delta_time(); t += d; T += d; c.yaw = lerpf(c.yaw, yaw, 1.0 - exp(-1.5 * d))
func _run() -> void:
	c.yaw = 0.45; var f := Vector2(0, -1)
	await _hold(0.7, Vector2.ZERO, 0.35); await _hold(0.95, f * 0.45, 0.3); await _hold(1.0, f, 0.1); await _hold(1.1, f, -0.35, "", "sprint"); await _hold(0.75, f, -0.4, "dodge"); await _hold(0.8, f, -0.3, "", "sprint"); await _hold(0.95, f, -0.2, "attack")
	await _hold(0.5, Vector2(-0.6, -0.8), 0.2); await _hold(0.55, Vector2(0.95, -0.3), 0.5); await _hold(0.65, Vector2(0.1, 1), 0.7); await _hold(0.8, Vector2.ZERO, 0.7); await _close()

# ---------- fights ----------
var _plan := {}; var _dir := 1.0; var _flip := 0.0; var _roll := Vector2.ZERO; var _cool := 0.0; var _seq: Array = []; var _hold_t := 0.0; var _n := 0; var _g := 0.0
func act(press := "", mv := Vector3.ZERO, hold := "") -> void: p.auto = {"world": true, "move": Vector2(mv.x, mv.z), "press": {press: true} if press != "" else {}, "hold": {hold: true} if hold != "" else {}}
func _fight(answers: Array, moves: Array, most: float, drink := false) -> void:
	var t0 := T; var end := -1.0; _plan.clear(); _cool = 0.5; _seq = moves.duplicate(); _hold_t = 0.0; _n = 0; _g = 0.0; var ans := answers.duplicate(); var drank := not drink
	while T - t0 < most:
		await get_tree().process_frame; var d := get_process_delta_time(); T += d; _bot(d, ans)
		if p.dead: print("PLAYER DIED"); break
		if end < 0.0 and foes.all(func(e: Enemy) -> bool: return e.dead): end = T + (3.0 if drink else 1.6)
		if end > 0.0 and T > end: break
		if end > 0.0 and not drank and T > end - 2.4: # a sip after the fight, once he is free to
			if p.drinking >= 0.0: drank = true; end = T + 1.9
			elif p.st == Player.S.FREE: p.hp = minf(p.hp, p.max_hp * 0.6); act("heal"); end = maxf(end, T + 0.5)
	await _close()
func _bot(d: float, ans: Array) -> void:
	act(); _cool -= d; _flip -= d; _g -= d; var foe: Enemy = null; var eta := INF; var src: Enemy = null; var busy := false
	for e in foes:
		if e.dead: continue
		if foe == null or e.dist() < foe.dist() - 0.6: foe = e
		if e.ai == Enemy.A.ATTACK:
			for w: Array in e.rig.m.get("hit", []):
				var x := float(w[0]) - e.rig.time
				if x > 0.0 and x < eta and e.dist() < 4.2: eta = x; src = e
				if e.rig.time < float(w[1]) + 0.05 and x < 0.8 and e.dist() < 4.2: busy = true
	if foe == null: return
	if c.lock == null and foe.dist() < 12.0 or c.lock and c.lock != foe and (c.lock as Enemy).dead: c.set_lock(foe)
	var to := (foe.global_position - p.global_position).slide(Vector3.UP); var L := to.length(); var f := to.normalized(); var s := f.cross(Vector3.UP) * _dir
	if _flip <= 0.0: _flip = randf_range(1.2, 2.2); _dir = -_dir
	if _hold_t > 0.0: # winding up a charged blow
		_hold_t -= d; act("", f, "heavy"); return
	if src and eta < 0.55:
		var id: int = src.get_instance_id() * 9 + hash(src.rig.clip) + src.rig.m.get("hit", []).filter(func(w: Array) -> bool: return float(w[0]) < src.rig.time).size()
		if not _plan.has(id) or _plan[id][1] < T - 2.0: _plan[id] = [ans.pop_front() if not ans.is_empty() else ("deflect" if p.weapon == "kt" and randf() < 0.5 else "roll"), T]; print("%6.2f %s: %s -> %s" % [T, src.kind, src.rig.clip, _plan[id][0]])
		match _plan[id][0]:
			"guard": _g = 0.25
			"parry": if eta < 0.15 and p.st in [Player.S.FREE, Player.S.ATTACK]: act("parry"); return
			"deflect": if eta < 0.12: _g = 0.3
			"roll": if eta < 0.17 and p.st in [Player.S.FREE, Player.S.ATTACK]: var v := (s + f * 0.4).normalized(); _roll = Vector2(v.x, v.z); act("dodge", v); _n = 0; _cool = 0.05; return
	if _g > 0.0: act("", Vector3.ZERO, "guard"); return
	if p.st == Player.S.ROLL: act("", Vector3(_roll.x, 0, _roll.y)); return
	if foe.crit_open(): act("attack" if L < 1.9 and p.st == Player.S.FREE else "", f); return
	if _n > 0: # the rest of a chain
		if p.st == Player.S.ATTACK or p.st == Player.S.FREE: if _cool <= 0.0 and not busy: _n -= 1; _cool = 0.34; act("attack", f); return
		act("", f); return
	var open := foe.ai in [Enemy.A.HURT, Enemy.A.PARRIED, Enemy.A.ALERT] or foe.ai == Enemy.A.ATTACK and not busy
	var next: String = _seq[0] if not _seq.is_empty() else "chain3"; var reach: float = {"charge": 3.0, "run": 4.4, "art": 4.6 if p.weapon == "kt" else 2.6}.get(next, 1.9)
	var go := open or _cool < -1.1 or next == "run"
	if next == "charge": # a full charge needs room: the foe is open and nobody else is near
		go = open and foe.ai != Enemy.A.ATTACK and foes.all(func(e: Enemy) -> bool: return e == foe or e.dead or e.dist() > 4.5)
		if not go and _cool < -2.5: _seq.pop_front(); return
	var want := reach if go else 2.9
	if L > want + 0.2: act("", f * (1.0 if L > 4.0 or go else 0.5), "sprint" if L > 6.5 or next == "run" else ""); return
	if go and (not busy or next == "run") and _cool <= 0.0 and p.st == Player.S.FREE and p.sp > 30.0 and foe.ai != Enemy.A.RISE:
		if not _seq.is_empty(): _seq.pop_front()
		print("%6.2f %s" % [T, next]); _cool = 0.36
		match next:
			"charge": _hold_t = 0.95; act("heavy", f, "heavy"); _cool = 0.6
			"art": act("art", f); _cool = 0.8
			"run": act("attack", f, "sprint"); _cool = 0.9
			_: _n = int(next.right(1)) - 1; act("attack", f)
		return
	if p.st == Player.S.FREE: act("", (s - f * clampf((want - L) * 0.8, -0.3, 1.0)).normalized() * 0.9)
