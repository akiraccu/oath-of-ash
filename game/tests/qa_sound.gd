extends Node
## Ears for people who cannot listen. Records the mix of the real game as separate buses (sample exact with --write-movie) together with a log of everything that
## should have sounded, and pipeline/qa_sound.py judges it: loudness per situation, masking, timing against the animation events, repeats, distance.
##   -- --host=res://tests/boss_film.tscn [args of that test]     wraps any other test scene      --rec=name (default qa) -> user://shots/snd_<name>_<bus>.f32, .jsonl
##   -- --part=...   own programmes, see below
var A := {}; var cap := {}; var files := {}; var log_: FileAccess; var n0 := -1; var frames_ := 0; var total := 0; var host: Node; var known := {}; var name_ := "qa"
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	if not A.has("see"): get_window().size = Vector2i(160, 90); get_viewport().disable_3d = true # only the ears are needed
	process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = 1000; name_ = A.get("rec", "qa"); DirAccess.make_dir_recursive_absolute("user://shots"); log_ = FileAccess.open("user://shots/snd_%s.jsonl" % name_, FileAccess.WRITE)
	if A.has("host"): host = (load(A.host) as PackedScene).instantiate(); get_parent().add_child.call_deferred(host)
	else: boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); get_parent().add_child.call_deferred(boot)
	await get_tree().process_frame; await get_tree().process_frame; _tap(); seed(int(A.get("seed", "3")))
	Sfx.played.connect(func(k: String, db: float, q: Node, file: String) -> void: note({"e": "sfx", "k": k, "db": snappedf(db, 0.1), "f": file, "p": _v(q.global_position) if q is Node3D else null, "d": snappedf(_dist(q.global_position), 0.1) if q is Node3D else -1.0, "pitch": snappedf(q.get("pitch_scale"), 0.001)}))
	Events.subtitle.connect(func(w: String, en: String, _j: String, d: float) -> void: note({"e": "sub", "who": w, "en": en, "d": d}))
	Events.state_changed.connect(func(s: int) -> void: note({"e": "state", "s": s})); Events.banner.connect(func(k: StringName) -> void: note({"e": "banner", "k": k})); Events.area_entered.connect(func(_j: String, en: String) -> void: note({"e": "area", "k": en}))
	if boot: _programme()
	Events.boss_hp_changed.connect(func(h: float, _m: float, _d: float) -> void: note({"e": "boss_hp", "k": h})); Events.player_damaged.connect(func(d: float) -> void: note({"e": "hurt", "k": d}))
func _v(p: Vector3) -> Array: return [snappedf(p.x, 0.01), snappedf(p.y, 0.01), snappedf(p.z, 0.01)]
func _dist(p: Vector3) -> float: var c := get_viewport().get_camera_3d(); return c.global_position.distance_to(p) if c else -1.0
func note(d: Dictionary) -> void: d["n"] = total; d["fr"] = Engine.get_process_frames(); log_.store_line(JSON.stringify(d))
func _tap() -> void:
	for b in AudioServer.bus_count:
		var e := AudioEffectCapture.new(); e.buffer_length = 1.0; AudioServer.add_bus_effect(b, e); var bn := AudioServer.get_bus_name(b); cap[bn] = e; files[bn] = FileAccess.open("user://shots/snd_%s_%s.f32" % [name_, bn], FileAccess.WRITE)
	print("window ", get_window().size, " ds ", DisplayServer.window_get_size(), " vp ", get_viewport().get_texture().get_size(), " ms ", Time.get_ticks_msec()); print("REC rate ", AudioServer.get_mix_rate(), " buses ", cap.keys())
var _mus := ""; var _vo := ""; var _vols := {}
func _process(_d: float) -> void:
	if cap.is_empty(): return
	var got := 0
	for b: String in cap:
		var e: AudioEffectCapture = cap[b]; var n := e.get_frames_available(); if n > 0: (files[b] as FileAccess).store_buffer(e.get_buffer(n).to_byte_array())
		if b == "Master": got = n
	total += got; frames_ += 1
	if frames_ % 300 == 0: print("ms ", Time.get_ticks_msec(), " frames ", frames_)
	if Sfx.music_name != _mus: _mus = Sfx.music_name; note({"e": "music", "k": _mus})
	if Voice.current != _vo: _vo = Voice.current; note({"e": "voice", "k": _vo})
	for b: String in cap:
		var v := AudioServer.get_bus_volume_db(AudioServer.get_bus_index(b)); if absf(float(_vols.get(b, 99.0)) - v) > 0.05: _vols[b] = v; note({"e": "vol", "k": b, "db": snappedf(v, 0.01)})
	for g: Node in [Game.player, Game.boss] + get_tree().get_nodes_in_group("enemies"):
		if is_instance_valid(g) and g.get("rig") and not known.has(g.get_instance_id()): _watch(g)
func _watch(a: Node) -> void:
	known[a.get_instance_id()] = true; var nm := String(a.get("kind")) if a.get("kind") else ("player" if a is Player else "boss"); var rig: ActorRig = a.get("rig")
	rig.event.connect(func(k: StringName, data: Variant) -> void: note({"e": "anim", "a": nm, "k": k, "x": (data.get("id", "") if data is Dictionary else (data if data is int else null)), "clip": rig.clip, "t": snappedf(rig.time, 0.001), "d": snappedf(_dist((a as Node3D).global_position), 0.1)}))
	if a.has_signal("hit_received"): a.connect("hit_received", func(h: HitInfo, r: int) -> void: note({"e": "hit", "a": nm, "r": r, "dmg": h.damage, "kind": h.kind, "heavy": h.heavy}))
	if a.has_signal("moved"): a.connect("moved", func(c: StringName) -> void: note({"e": "move", "k": c}))
	if a is Enemy: var id := a.get_instance_id(); Events.enemy_alerted.connect(func(e: Node) -> void: if e.get_instance_id() == id: note({"e": "alert", "a": nm}))

# ---------- programmes: the real game through core/boot.tscn ----------
var boot: Boot; var p: Player; var c: SoulsCamera; var F: Object
const HILL := [Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-7.5, 131), Vector2(-4, 122), Vector2(3.5, 115), Vector2(4, 108), Vector2(1, 101)]
const BRIDGE := [Vector2(0, 87), Vector2(0, 78), Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22)]
const WARD := [Vector2(0, 13), Vector2(0, 2), Vector2(0.4, -8), Vector2(0, -18.5)]
const STEPS := [Vector2(0, -27), Vector2(0, -38.5), Vector2(0, -51), Vector2(1.5, -60), Vector2(0, -69), Vector2(0, -77), Vector2(-9, -78.4)]
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func secs(t: float) -> void: await get_tree().create_timer(t, true, false, true).timeout
func mark(k: String) -> void: note({"e": "mark", "k": k}); print("MARK ", k, " ", snappedf(total / 48000.0, 0.1))
func key(k: Key) -> void:
	for d: bool in [true, false]: var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = d; Input.parse_input_event(e); await get_tree().process_frame; await get_tree().process_frame
func _programme() -> void:
	if not boot.busy or Game.state != Game.State.TITLE: await boot.at_title
	await call("_" + String(A.get("part", "title"))); await fr(4); print("END"); get_tree().quit()
func _title() -> void:
	mark("title"); await secs(float(A.get("t", "12"))); await key(KEY_ENTER); await secs(1.5); mark("menu"); for k: Key in [KEY_DOWN, KEY_DOWN, KEY_DOWN, KEY_UP, KEY_UP, KEY_UP]: await key(k); await secs(0.25)
	await secs(0.5); boot._on_new(); mark("new"); await until(func() -> bool: return boot.director.busy, 20.0); mark("opening")
	if A.has("skip"): await secs(2.0); boot.ui.skip_requested.emit()
	await until(func() -> bool: return not boot.busy, 90.0); mark("play"); _grab(); await walk(HILL.slice(0, 2), 20.0); await secs(float(A.get("after", "20")))
func _grab() -> void: p = Game.player; c = Game.cam; F = (load("res://tests/pl_film.gd") as GDScript).new(); F.set("p", p); F.set("c", c)
func until(f: Callable, lim: float) -> void:
	var t := 0.0
	while not f.call() and t < lim: await get_tree().process_frame; t += get_process_delta_time() / maxf(Engine.time_scale, 0.01)
	if t >= lim: print("TIMEOUT ", t)
func play(at: Vector3, yaw := 180.0) -> void: ## control at any place of the level, as if he had walked there
	Game.progress.started = true; if boot.busy or Game.state == Game.State.TITLE: boot._on_continue(); await boot.in_game
	_grab(); p.owned = ["ls", "gs", "kt"]; p.equip(String(A.get("weapon", "ls")), true); p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), at + Vector3.UP * 0.05)); c.snap(); p.auto = {"world": true}; Game.world._here = &""; await fr(3)
func walk(pts: Array, lim := 60.0, sprint := false) -> void: ## along the way, fighting whoever is awake
	var t := 0.0; var k := 0; var clock := 0.0
	while t < lim and k < pts.size():
		var foes: Array[Enemy] = []; for e in (Game.world as World).enemies: if is_instance_valid(e) and not e.dead and not e.asleep and e.dist() < 9.0 and absf(e.global_position.y - p.global_position.y) < 2.5 and e.ai != Enemy.A.IDLE: foes.append(e)
		var d := get_process_delta_time(); clock += d; p.hp = maxf(p.hp, p.max_hp * 0.45)
		if not foes.is_empty(): F.set("foes", foes); F.set("T", clock); F.call("_bot", d, []); t += d * 0.3
		else:
			var to: Vector2 = pts[k] - Vector2(p.global_position.x, p.global_position.z); if to.length() < 1.2: k += 1; continue
			c.set_lock(null); p.auto = {"world": true, "move": to.normalized(), "hold": {"sprint": sprint}}; c.yaw = lerp_angle(c.yaw, atan2(-to.x, -to.y), 0.05); t += d
		await get_tree().process_frame
	p.auto = {"world": true}
func use(s := 0.0) -> void: await fr(20); print("  prompt: ", p.interactable.text if is_instance_valid(p.interactable) else "-"); p.auto = {"world": true, "press": {"interact": true}}; await fr(1); p.auto = {"world": true}; await secs(s)
func _hill() -> void: await play((Game.world as World).spawn.origin); mark("hill"); await secs(4.0); await walk(HILL, 50.0); mark("flame1"); await secs(4.0)
func _flame() -> void:
	await play(Vector3(-1.0, 1.0, 97.8), 240.0); mark("arrive"); await secs(6.0); await use(); mark("kindle"); await secs(8.0); p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(216.0)), Vector3(-5.4, 1.05, 95.9))); c.snap(); mark("oldren")
	for i in 5: await use(); await until(func() -> bool: return not Game.world.oldren._busy, 14.0); await secs(0.6)
	mark("rest"); p.revive(Transform3D(Basis(Vector3.UP, deg_to_rad(240.0)), Vector3(-1.0, 1.05, 97.8))); c.snap(); await use(); await secs(12.0)
func _bridge() -> void: await play(Vector3(0, 0, 86)); mark("bridge"); await walk(BRIDGE, 40.0)
func _ward() -> void: await play(Vector3(0, 0, 18)); mark("ward"); await walk(WARD, 60.0); mark("done"); await secs(6.0)
func _steps() -> void: await play(Vector3(0, 0, -24)); mark("steps"); await walk(STEPS, 70.0); mark("flame2"); await secs(4.0)
func _boss() -> void: ## through the mist, the whole first meeting, the fight with an able player
	boot.score._shown = {"arena": true}; var g: Node3D = Game.world.get("fog_gate"); await play(g.global_position - g.global_basis.z * 2.6); mark("mist"); await secs(3.0); if A.has("short"): Game.set_flag("boss_met")
	await use(); await until(func() -> bool: return boot.director.busy, 9.0); mark("intro"); await until(func() -> bool: return not boot.busy, 40.0); mark("phase1"); await _duel(float(A.get("t", "40"))); if A.has("only1"): return
	(Game.boss as Boss)._break_phase(); await fr(2); mark("break"); await until(func() -> bool: return not boot.busy, 25.0); mark("phase2"); await _duel(float(A.get("t", "40")))
	if A.has("end"): await _last()
func _duel(t: float) -> void:
	var b := Game.boss as Boss; var bot := BossBot.new(p, b); add_child(bot); bot.perfect = false; bot.skill = float(A.get("skill", "0.8")); bot.rng.seed = int(A.get("seed", "3")); c.set_lock(b); var k := 0.0
	while k < t and not p.dead:
		bot.step(get_process_delta_time()); p.hp = maxf(p.hp, p.max_hp * 0.4); b.hp = maxf(b.hp, b.max_hp * 0.3); p.flasks = 4; k += get_process_delta_time() / maxf(Engine.time_scale, 0.01); 
		if c.lock == null: c.set_lock(b)
		await get_tree().process_frame
	bot.queue_free(); p.auto = {"world": true}
func _last() -> void:
	var b := Game.boss as Boss; mark("blow"); p.invulnerable = true; b.dead = true; b.hp = 0.0; b.on_death(null); await until(func() -> bool: return boot.director.busy, 6.0); await until(func() -> bool: return not boot.busy, 40.0); mark("victory over"); await secs(4.0)
	var al := boot.altar.global_transform; p.revive(CineBoss.facing(CineBoss._floor(al.origin + al.basis.z * 2.4), CineBoss.flat(-al.basis.z))); c.snap(); await use(); await until(func() -> bool: return boot.director.busy, 6.0); mark("ending"); await until(func() -> bool: return is_instance_valid(boot.ui.credits), 90.0); mark("credits"); await secs(12.0)
func _end() -> void: Game.set_flag("boss_met"); Game.set_flag("boss_burned"); A["short"] = "1"; A["t"] = "3"; A["end"] = "1"; await _boss()
func _die() -> void:
	await play(Vector3(0, 0, 60)); mark("walk"); await secs(5.0); p.hp = p.max_hp * 0.2; mark("weak"); await secs(4.0); mark("dies"); p.hp = 1.0; p._die(null); await until(func() -> bool: return Game.state == Game.State.DEAD, 4.0); await until(func() -> bool: return Game.state == Game.State.PLAYING, 14.0); mark("back"); await secs(10.0)
func _props() -> void: ## things to touch: pickup, own ash, flask, a refused oath, the gate
	await play(Vector3(0, 0, 18)); var L: Array = []; for q: Node in Game.world.find_children("*", "Node3D", true, false): if q is Interactable: L.append(q)
	for q: Node in L:
		if q is ShortcutGate and not q.open: mark("gate"); p.global_position = q.to_global(Vector3(0, 0.1, -1.6)); c.snap(); await secs(0.6); q._no.interact(p); await secs(1.6); q.interact(p); await secs(6.5)
	for q: Node in L:
		if is_instance_valid(q) and q.get_script().resource_path.ends_with("pickup.gd"): mark("pickup"); p.global_position = q.global_position + Vector3(0, 0.1, 1.2); c.snap(); await secs(0.5); q.interact(p); await secs(4.5)
	mark("ash"); Game.progress.lost_ash = 120; var o := p.global_position + Vector3(0, 0, 3.0); Game.progress.lost_pos = [o.x, o.y, o.z]; Events.ash_dropped.emit(o); await secs(1.0); p.global_position = o; await secs(4.0)
	mark("flask"); p.hp = p.max_hp * 0.5; p.auto = {"press": {"heal": true}}; await get_tree().process_frame; p.auto = {"move": Vector2.ZERO}; await secs(2.5)
	mark("low"); p.hp = p.max_hp * 0.12; await secs(4.0); p.hp = p.max_hp; mark("ui"); for k: String in ["ui_deny", "level_up", "menu_move", "menu_confirm", "menu_back"]: Sfx.play(k); await secs(2.2)
func _space() -> void: ## the same blow at five distances, then in every room
	await play(Vector3(0, 0, 60)); boot.get("score").set_process(false); boot.get("score").set("enabled", false); Sfx.music("", 0.1); Sfx.ambience({}, 0.1); await secs(2.0); var q := get_viewport().get_camera_3d(); var o := q.global_position; var f := -q.global_basis.z
	for d: float in [2.5, 5.0, 10.0, 20.0, 35.0]: Sfx.room("", 0.05); await secs(0.3); mark("dist%.1f" % d); Sfx.play_at("hit_armour", o + f * d); await secs(1.4)
	for r: String in ["hill", "bridge", "ward", "steps", "arena"]: Sfx.room(r, 0.05); await secs(0.6); mark("room_" + r); Sfx.play_at("hit_armour", o + f * 5.0); await secs(3.0)
func _rules() -> void: ## one mouth, one voice, no crowd: prints what was allowed
	await play(Vector3(0, 0, 60)); var o := p.global_position; var ok := func(x: Variant) -> String: return "plays" if x else "silent"
	print("RULE cry b12 ", ok.call(Voice.say("b12", p) > 0.0), " | cry b13 over it ", ok.call(Voice.say("b13", p) > 0.0)); print("RULE grunt over his words ", ok.call(Sfx.play_at("boss_effort", o))); await secs(6.0)
	print("RULE cry b12 after 6 s ", ok.call(Voice.say("b12", p) > 0.0), " | cry b13 ", ok.call(Voice.say("b13", p) > 0.0)); await secs(5.0)
	print("RULE grunt ", ok.call(Sfx.play_at("boss_effort", o)), " | second grunt ", ok.call(Sfx.play_at("boss_effort", o)), " | pain over the grunt ", ok.call(Sfx.play_at("boss_hurt", o))); await secs(31.0)
	print("RULE cry b12 after 42 s ", ok.call(Voice.say("b12", p) > 0.0)); var n := 0; for i in 6: n += 1 if Sfx.play_at("hit_stone", o) else 0
	print("RULE six equal blows on one spot: ", n, " heard")
	var last := ""; var same := 0; var third := 0; var hist: Array = []; var f := func(k: String, _d: float, _p: Node, w: String) -> void: if k == "step_stone": hist.append(w)
	Sfx.played.connect(f); for i in 300: Sfx.play_at("step_stone", o); await get_tree().create_timer(0.05, true, false, true).timeout
	for w: String in hist: same += 1 if w == last else 0; last = w
	for i in range(2, hist.size()): third += 1 if hist[i] == hist[i - 2] else 0
	print("RULE ", hist.size(), " steps: same take twice in a row ", same, ", again after one other ", third)
func _menus() -> void:
	await play(Vector3(0, 0, 60)); mark("play"); await secs(4.0); await key(KEY_ESCAPE); mark("pause"); await secs(4.0); for k: Key in [KEY_DOWN, KEY_DOWN, KEY_UP]: await key(k); await secs(0.4)
	await key(KEY_ESCAPE); mark("resume"); await secs(4.0)
	for q: Array in [["music", 0.0], ["ambience", 0.0], ["sfx", 0.0], ["master", 0.0], ["master", 0.9], ["music", 0.75], ["ambience", 0.8], ["sfx", 0.9]]: Settings.v[q[0]] = q[1]; Settings.apply(); mark("%s=%s" % q); Sfx.play("menu_confirm"); Sfx.play_at("hit_armour", p.global_position + Vector3.UP); await secs(1.2)
	for x: float in [0.0, 0.5, 1.0]: Settings.v["voice"] = x; Settings.apply(); mark("voice=%s" % x); Voice.say("n02"); await secs(3.0)
