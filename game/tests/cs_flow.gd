extends Node
## Flow under abuse, headless.  -- --part=skip|boss|leak|death|score|objs [--n=20] [--seed=3] [--real] [--fight: the seraph is not held while the walk is measured]   Every scene is cut off at random moments; afterwards the player must stand, see, hear and walk.
var A := {"part": "skip", "n": "20", "seed": "3"}; var boot: Boot; var bad := 0; var rng := RandomNumberGenerator.new(); var fade_a := 0.0; var box := false
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.contains("="): A[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	rng.seed = int(A.seed); Events.fade.connect(func(al: float, _t: float, _c: Color) -> void: fade_a = al); Events.letterbox.connect(func(on: bool) -> void: box = on)
	boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); if not "--real" in OS.get_cmdline_user_args(): boot.world_path = "res://tests/cs_world.tscn"
	add_child(boot); await boot.at_title; print("title after ", Time.get_ticks_msec(), " ms"); await call(String(A.part)); print("FLOW ", A.part, " bad: ", bad); get_tree().quit()
func fail(s: String) -> void: bad += 1; print("  FAIL ", s)
func secs(s: float) -> void: await get_tree().create_timer(s, true, false, true).timeout
func _walks() -> float: ## does the knight answer? metres in 0.7 s
	var p := Game.player; var b := Game.boss as Boss; var o := p.global_position; var f := p.global_basis.z; var hold := not "--fight" in OS.get_cmdline_user_args() and is_instance_valid(b) and not b.dead
	if hold: b.process_mode = Node.PROCESS_MODE_DISABLED; f = -f # the seraph waits and the knight walks away from him: only the controls are measured, not the fight
	var d0 := b.global_position.distance_to(o) if is_instance_valid(b) else -1.0; var st0 := p.st; p.auto = {"world": true, "move": Vector2(f.x, f.z)}; await secs(0.7); p.auto = {}
	if is_instance_valid(b) and d0 < 40.0: print("      seraph %.1f m -> %.1f m, knight st %d -> %d, hp %.0f" % [d0, b.global_position.distance_to(p.global_position), st0, p.st, p.hp])
	if hold: b.process_mode = Node.PROCESS_MODE_INHERIT
	return o.distance_to(p.global_position)
func check(tag: String, at: float) -> void:
	await secs(1.3); var p := Game.player; var D := boot.director; var e: Array[String] = []
	if Game.state != Game.State.PLAYING: e.append("state %d" % Game.state)
	if Game.cam.cine or D.busy: e.append("camera kept")
	if not p.visible or not p.can_process() or p.st != Player.S.FREE: e.append("player st %d vis %s" % [p.st, p.visible])
	if p.invulnerable or not p.auto.is_empty(): e.append("player flags")
	if fade_a > 0.01: e.append("fade %.2f" % fade_a)
	if box: e.append("letterbox")
	if absf(Engine.time_scale - 1.0) > 0.01: e.append("time_scale %.2f" % Engine.time_scale)
	if not Game.world.visible: e.append("world hidden")
	if Voice.speaking() and tag == "opening": e.append("voice")
	if D._xr.visible: e.append("crossfade left over")
	if not D.camera().current or D.camera().environment != null: e.append("camera env")
	var w := await _walks(); if w < 0.8 and tag != "death": e.append("walked only %.2f m" % w)
	print("  %-8s cut at %6.2f  walk %.2f  %s" % [tag, at, w, "ok" if e.is_empty() else ", ".join(e)]); for x in e: fail(x)
func _cut(at: float) -> void:
	var D := boot.director; D.speed = 10.0 if at > 3.0 else 1.0
	while not D.busy: await get_tree().process_frame
	while D.busy and D.T < at: 
		if D.T > at - 1.5: D.speed = 1.0
		await get_tree().process_frame
	D.speed = 1.0; D.skip()
	while D.busy or boot.busy: await get_tree().process_frame
func skip() -> void:
	for i in int(A.n):
		if i > 0:
			boot.score.stop(); boot.opening = CineOpening.new(); await boot.opening.build(boot.director); Game.player.visible = false; Game.player.process_mode = Node.PROCESS_MODE_DISABLED; Game.set_state(Game.State.TITLE); Game.progress = Game.fresh(); boot.director.title_start()
		var at := rng.randf_range(0.3, 77.5); boot._on_new(); await _cut(at); await check("opening", at)
		if boot.director.sets.get_child_count() > 0: fail("%d sets left" % boot.director.sets.get_child_count())
func _arena() -> void:
	var a := CineBoss.mark("arena", Transform3D()); var g := CineBoss.mark("fog", a.translated_local(Vector3(0, 0, -20))); Game.player.revive(CineBoss.facing(CineBoss._floor(a.origin.lerp(g.origin, 0.65)), CineBoss.flat(a.origin - g.origin)))
func boss() -> void:
	boot._on_continue(); await boot.in_game; await secs(0.6); var b := Game.boss as Boss; var n := int(A.n)
	for i in n:
		Game.progress.flags = {}; Events.world_reset.emit(); b.set("visible", true); _arena(); await secs(0.2); var at := rng.randf_range(0.2, 29.0); if not boot._fight: boot._meet()
		await _cut(at); await check("intro", at); if b.ai == Boss.A.DORMANT or b.ai == Boss.A.CINE or b.invulnerable: fail("boss asleep")
		_arena(); at = rng.randf_range(0.2, 16.0); b._break_phase(); await _cut(at); await check("phase2", at); if b.phase != 2 or b.invulnerable: fail("no phase 2")
		if b.global_position.distance_to(CineBoss.mark("arena", Transform3D()).origin) > b.arena_radius: fail("boss outside")
func death() -> void:
	boot._on_continue(); await boot.in_game; await secs(0.6); var b := Game.boss as Boss
	for i in int(A.n):
		Game.progress.flags = {"boss_met": true}; Events.world_reset.emit(); if is_instance_valid(boot.altar): boot.altar.free()
		b.dead = false; b.reset(); _arena(); await secs(0.2); if not boot._fight: boot._meet()
		while boot.busy: await get_tree().process_frame
		b.begin_phase2(); await secs(0.4); _arena(); Game.player.hp = 9999.0; var at := rng.randf_range(0.3, 24.0); b.dead = true; b.hp = 0.0; b.on_death(null); await _cut(at); await check("death", at); if b.visible or not is_instance_valid(boot.altar): fail("altar or body")
	var D := boot.director; var at := rng.randf_range(2.0, 70.0); boot.altar.interact(Game.player)
	while not D.busy: await get_tree().process_frame
	D.speed = 10.0
	while D.T < at: await get_tree().process_frame
	D.speed = 1.0; D.skip(); await secs(3.0); print("  ending   cut at %6.2f  credits %s" % [at, boot.ui.credits != null])
	if boot.ui.credits == null: fail("no credits")
	else: boot.ui.credits.skip()
	await boot.at_title; print("  credits led to the title, state ", Game.state); if Game.state != Game.State.TITLE: fail("not title")
func _census() -> Dictionary: ## how many nodes of which class hang under which branch
	var r := {}; var todo: Array[Node] = [get_tree().root]
	while todo:
		var n: Node = todo.pop_back(); var pa := n.get_parent(); var k := "%s in %s" % [n.get_class(), String(pa.name).rstrip("0123456789") if pa else "-"]; r[k] = int(r.get(k, 0)) + 1; todo.append_array(n.get_children(true))
	return r
func leak() -> void:
	var base := {}; var last := {}
	for i in int(A.n):
		boot._on_new(); await _cut(rng.randf_range(1.0, 40.0)); await secs(1.0); boot.to_title(); await boot.at_title; await secs(0.6)
		if DisplayServer.get_name() == "headless": # nothing is drawn, and trails free themselves while drawing
			for t: Variant in Vfx.trails: if is_instance_valid(t) and not is_instance_valid((t as Node).get("node")): (t as Node).queue_free()
			await secs(0.1)
		var m := {"objects": Performance.get_monitor(Performance.OBJECT_COUNT), "nodes": Performance.get_monitor(Performance.OBJECT_NODE_COUNT), "orphans": Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT), "res": Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT), "mem": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1)}
		print("  round ", i, " ", m)
		var now := _census()
		for k: String in now: if i > 0 and now[k] > int(last.get(k, 0)): print("    + ", now[k] - int(last.get(k, 0)), " ", k)
		last = now
		if i == 1: base = m # known: the world leaves about 230 tiny RefCounted per build and a round about 420 in all (part objs), under 1 MB; anything above that is new
		elif i > 1 and (m.nodes > base.nodes + 20 or m.orphans > base.orphans + 5 or m.objects > base.objects + 520 * (i - 1)): fail("growing: %s" % m)
func objs() -> void: ## which piece of a journey leaves objects behind? builds and frees each one alone, three times
	boot._tear_down(); await secs(0.5)
	for k: String in String(A.get("only", "world,knight,seraph,vigil,bones,cantor,opening,cine")).split(","):
		var n: Array[int] = []
		for i in 3:
			var got: Array = await _make(k); for x: Node in got: x.queue_free()
			got.clear(); await secs(0.3); for t: Variant in Vfx.trails: if is_instance_valid(t): (t as Node).queue_free()
			Vfx.trails.clear(); Combat.actors.clear(); Vfx.clear(); Game.world = null; Game.player = null; Game.boss = null; await secs(0.3); n.append(int(Performance.get_monitor(Performance.OBJECT_COUNT)))
		print("  %-14s leaves %d objects each time" % [k, n[2] - n[1]])
func _one() -> void: await get_tree().process_frame
func _make(k: String) -> Array:
	var o: Array = []
	match k:
		"world":
			var w: Node3D = (load(boot.world_path) as PackedScene).instantiate(); Game.world = w; w.set("auto_area", false); add_child(w); o = [w]
			while not w.get("ready_"): await get_tree().process_frame
		"knight": var p := Player.new(); add_child(p); o = [p]
		"frames": for i in 300: await get_tree().process_frame
		"nested": for i in 300: await _one()
		"seraph": var b := Boss.new(); add_child(b); o = [b]
		"vigil", "bones", "cantor": var e := Enemy.new(); e.kind = k; add_child(e); o = [e]
		"opening": var q := CineOpening.new(); await q.build(boot.director); q.free_sets()
		"cine": Game.player = Player.new(); add_child(Game.player); o = [Game.player]; var q := CineOpening.new(); await q.build(boot.director); q.cine(); q.free_sets()
	await secs(0.2); return o
class Foe extends Node3D: var kind := "vigil"
## What plays, when, how loud, how dull. Uses game time, so it runs as fast as the machine allows.
func _bus(n: String) -> String: ## cut-off of the low-pass that Score put on a bus
	var b := AudioServer.get_bus_index(n)
	for i in AudioServer.get_bus_effect_count(b): var f := AudioServer.get_bus_effect(b, i); if f is AudioEffectLowPassFilter: return "%d%s" % [f.cutoff_hz, "" if AudioServer.is_bus_effect_enabled(b, i) else " off"]
	return "none"
func _say(t: String) -> void: print("  %-34s music=%-10s beds=%s  lp music %s  sfx %s" % [t, Sfx.music_name, Sfx._amb.keys(), _bus("Music"), _bus("SFX")])
func score() -> void:
	_say("title"); boot._on_new(); await _cut(5.0); await secs(1.0); _say("after the opening"); var p := Game.player; p.invulnerable = true; await secs(20.0); _say("20 s on the hill")
	var w := Game.world
	for id: String in ["bridge", "ward", "steps", "nave", "arena", "hill"]: boot._on_area(StringName(id)); await secs(5.0); _say("area " + id)
	p.process_mode = Node.PROCESS_MODE_DISABLED
	if w.get("checkpoints") is Dictionary and not (w.checkpoints as Dictionary).is_empty():
		var x: Transform3D = (w.checkpoints as Dictionary).values()[0]; var o := p.global_position; p.global_position = x.origin + Vector3(2, 0, 0); await secs(5.0); _say("beside an oathflame")
		if Sfx.music_name != "oathflame": fail("no oathflame music")
		p.global_position = o + Vector3(0, 60, 0); await secs(3.0); _say("away again"); await secs(14.0); _say("14 s later"); p.global_position = o
	var foe := Foe.new(); add_child(foe); Events.enemy_alerted.emit(foe); await secs(3.0); _say("a Vigil has seen him"); if Sfx.music_name != "elite": fail("no elite music")
	await secs(14.0); _say("he gave up"); if Sfx.music_name == "elite": fail("elite music stays")
	p.process_mode = Node.PROCESS_MODE_INHERIT; var hp := p.hp; p.hp = p.max_hp * 0.1; await secs(1.5); _say("nearly dead"); p.hp = hp; await secs(2.0); _say("healed")
	boot.ui.open_pause(); await secs(1.0); _say("paused, tree paused=%s" % get_tree().paused); if Game.state != Game.State.MENU: fail("pause state")
	for m: Node in boot.ui.stack.duplicate(): m.call("close")
	await secs(2.0); _say("resumed, state %d" % Game.state)
	if Game.state != Game.State.PLAYING or get_tree().paused: fail("not resumed")
