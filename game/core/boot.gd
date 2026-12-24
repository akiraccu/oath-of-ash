class_name Boot extends Node
## The flow of the whole game: black -> loading -> title -> opening -> play -> boss -> ending -> credits -> title. One world at a time; going back to the title
## throws the world, the knight and the camera away and builds them again, so nothing can leak from one journey into the next.
const WORLD := "res://world/world.tscn"
const PRELOAD := ["res://char/player.glb", "res://char/boss.glb", "res://char/bones.glb", "res://char/vigil.glb", "res://char/cantor.glb", "res://char/oldren.glb", "res://anim/loco.glb", "res://anim/ls.glb", "res://anim/gskt.glb", "res://anim/boss1.glb", "res://anim/boss2.glb", "res://anim/bones.glb", "res://anim/vigil.glb", "res://anim/cantor.glb",
	"res://weapons/longsword.glb", "res://weapons/claymore.glb", "res://weapons/katana.glb", "res://weapons/kshield.glb", "res://weapons/requiem.glb", "res://cutscene/crown.glb"]
const TRACKS := ["title", "opening", "explore", "oathflame", "boss_intro", "boss1", "phase2_intro", "boss2", "victory", "ending", "death"]
signal at_title
signal in_game
var ui: GameUI; var director: Director; var score: Score; var stage: Node ## everything that belongs to one journey
var opening: CineOpening; var bosses: CineBoss; var ending: CineEnding; var altar: Interactable
var busy := true; var _fresh := false; var _seen_boss := false; var world_path := WORLD; var _arena_in := false; var _fight := false; var _gate_ok := false; var _arg := {}
var _run := 0 ## number of the journey on the stage: whatever still waits in a coroutine when the stage is thrown away belongs to an older one and must stop
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--") and a.contains("="): _arg[a.get_slice("=", 0).substr(2)] = a.get_slice("=", 1)
	ui = (load("res://ui/ui.tscn") as PackedScene).instantiate(); add_child(ui); Events.fade.emit(1.0, 0.0, Color.BLACK)
	director = Director.new(); director.name = "Director"; director.ui = ui; add_child(director); score = Score.new(); score.name = "Score"; add_child(score); bosses = CineBoss.new(director)
	ui.new_game.connect(_on_new); ui.continue_game.connect(_on_continue); ui.quit_game.connect(quit); ui.quit_to_title.connect(to_title); ui.skip_requested.connect(director.skip); ui.locked = func() -> bool: return busy
	Events.boss_defeated.connect(_on_boss_dead); Events.player_respawned.connect(_on_respawn); Events.world_reset.connect(func() -> void: _fight = false; _arena_in = false)
	if not Game.test_mode or Game._own_save: Game.load_save()
	get_tree().auto_accept_quit = false; if not _arg.has("hold"): start.call_deferred()
func start() -> void:
	await _load(); await title()
func quit() -> void:
	if Game.state in [Game.State.PLAYING, Game.State.MENU]: Game.save()
	get_tree().quit()
func _notification(w: int) -> void:
	if w == NOTIFICATION_WM_CLOSE_REQUEST: quit()
	elif w == NOTIFICATION_APPLICATION_FOCUS_OUT and not Game.test_mode: focus(false)
	elif w == NOTIFICATION_APPLICATION_FOCUS_IN: focus(true)
func focus(on: bool) -> void: ## a cutscene waits while the player looks at another window (in play the pause menu opens instead, see ui.gd)
	if is_instance_valid(director): director.hold(not on)
func wait(s: float) -> void: await get_tree().create_timer(s, true, false, true).timeout
func frames(n: int) -> void: for i in n: await get_tree().process_frame

# ---------- loading ----------
func _load() -> void: ## first start only: everything heavy goes through the threaded loader while the loading screen lives
	ui.loading(0.0, true); await frames(2); var todo: Array[String] = []; if ResourceLoader.exists(world_path): todo.append(world_path)
	for p: String in PRELOAD: if ResourceLoader.exists(p): todo.append(p)
	var job := SafeLoad.new(); for p in todo: job.want(p)
	while not job.done():
		for q: Array in job.step(): _hold.append(q[1])
		ui.loading(0.70 * job.share(), true); await get_tree().process_frame
	for i in TRACKS.size(): Sfx.stream("res://audio/music/%s.ogg" % TRACKS[i]); ui.loading(0.70 + 0.06 * i / TRACKS.size(), true); await get_tree().process_frame
	if ResourceLoader.exists("res://enemies/enemy.gd"): Enemy.warm()
	await _build(0.76); ui.loading(0.94, true); await frames(2); await Vfx.warmup(Game.cam.cam); await _warm_sets(); ui.loading(1.0, true); await frames(4)
var _hold: Array = [] ## keeps the preloaded scenes in the cache for the whole session
func _build(from := 0.0) -> void: ## a new journey: world, knight, camera, seraph, film sets
	_tear_down(); await frames(2); stage = Node.new(); stage.name = "Stage"; stage.process_mode = Node.PROCESS_MODE_PAUSABLE; add_child(stage); move_child(stage, 0)
	var w: Node3D = (load(world_path) as PackedScene).instantiate() if ResourceLoader.exists(world_path) else Node3D.new(); Game.world = w; w.set("auto_area", false); stage.add_child(w); await frames(2)
	if w.has_signal("built"): while not w.get("ready_"): ui.loading(lerpf(from, 1.0, 0.55 * float(w.get("progress"))), true); await get_tree().process_frame
	if w.has_signal("area"): w.connect("area", _on_area)
	var p := Player.new(); p.name = "Player"; stage.add_child(p); p.global_transform = Game.checkpoint_xf().orthonormalized(); var c := SoulsCamera.new(); c.target = p; stage.add_child(c); c.snap(); ui.loading(lerpf(from, 1.0, 0.6), true); await frames(1)
	if not is_instance_valid(Game.boss): var b := Boss.new(); stage.add_child(b)
	_seat_boss(); opening = CineOpening.new(); await opening.build(director); ui.loading(lerpf(from, 1.0, 0.8), true); _hook_gate(); _seen_boss = Game.flag("boss_met"); _fight = false; _arena_in = false; _fresh = true
func _seat_boss() -> void:
	var b := Game.boss as Boss
	if b == null: return
	b.directed = true; var m := CineBoss.mark("arena", Transform3D()); b.arena_center = m.origin; b.arena_radius = float(Game.world.get("arena_radius")) if Game.world.get("arena_radius") != null else 21.0
	if not b.phase_break.is_connected(_on_phase_break): b.phase_break.connect(_on_phase_break)
	if Game.flag("boss_dead"): b.dead = true; b.visible = false; b.process_mode = Node.PROCESS_MODE_DISABLED; b.collision_layer = 0; Combat.actors.erase(b); _open_altar()
	else: b.dormant(CineBoss.home())
func _warm_sets() -> void: ## one look at every film set so that the first cut never stutters
	if DisplayServer.get_name() == "headless" or not CineOpening.ready_(opening): return
	var c := Game.cam.cam; var was := Game.cam.cine; Game.cam.cine = true; var wv := Game.world.visible; Game.world.visible = false
	for q: Array in [[opening.S, opening.kS, Vector3(1, 2, 10), Vector3(0, 3, 0)], [opening.N, opening.kN, Vector3(-3, 1.6, 4), Vector3(0, 2, -11)], [opening.F, opening.kF, Vector3(0, 1.2, 12), Vector3(0, 1, -10)], [opening.C, opening.kC, Vector3(1.5, 1.5, 3.6), Vector3(0, 1.4, 0)]]:
		var s: Node3D = q[0]; s.visible = true; c.environment = (q[1] as CineSets.Sky2).env; c.global_position = s.position + q[2]; c.look_at(s.position + q[3]); await frames(3); s.visible = false
	c.environment = null; Game.world.visible = wv; Game.cam.cine = was
func _tear_down() -> void:
	_run += 1; director.abort(); score.stop(); Vfx.clear(); Voice.stop(); Engine.time_scale = 1.0; Game._slow_t = 0.0; Game.call_off(); altar = null; ending = null
	if opening: opening.free_sets(); opening = null
	if is_instance_valid(stage): stage.process_mode = Node.PROCESS_MODE_DISABLED; stage.queue_free()
	stage = null; Game.player = null; Game.cam = null; Game.boss = null; Game.world = null; Combat.actors.clear(); Events.lock_on_changed.emit(null)

# ---------- title ----------
func title() -> void: ## expects: built stage, black screen
	busy = true; score.stop(); var p := Game.player; p.visible = false; p.process_mode = Node.PROCESS_MODE_DISABLED; Game.cam.set_lock(null)
	var a := CineBoss.mark("title_a", Transform3D(Basis(), Vector3(0, 3, 0))); var b := CineBoss.mark("vista", a); b.origin += Vector3.UP * 2.3; director.title_a = a; director.title_b = b
	if Game.world.has_method("set_mood"): Game.world.set_mood("title", 0.0)
	Vfx.ash_fall(0.55, 0.12); director.title_start(); Sfx.ambience({"wind_night": -9.0}, 2.0); Sfx.music("title", 0.6); await frames(6); ui.loading(1.0, false); await wait(0.35); Game.set_state(Game.State.TITLE); Events.fade.emit(0.0, 2.6, Color.BLACK); busy = false; at_title.emit()
func to_title() -> void: ## from the pause menu, from the credits
	if busy: return
	busy = true; if Game.state != Game.State.VICTORY: Game.save()
	Events.fade.emit(1.0, 0.7, Color.BLACK); Sfx.music("", 0.9); Sfx.ambience({}, 0.9); await wait(0.85); Game.set_state(Game.State.BOOT); ui.loading(0.0, true); await _build(); await title()
func _leave_title() -> void:
	Events.fade.emit(1.0, 0.9, Color.BLACK); await wait(1.0); director.title_stop(); director._give()
func wake() -> void: var p := Game.player; p.visible = true; p.process_mode = Node.PROCESS_MODE_INHERIT ## the knight exists again (title and the film part of the opening run without him)

# ---------- journeys ----------
func _on_new() -> void:
	if busy: return
	busy = true; var dirty: bool = Game.progress.started or not CineOpening.ready_(opening); await _leave_title(); Sfx.music("", 1.2)
	if dirty: Game.reset_progress(); ui.loading(0.0, true); await _build(); await frames(6); ui.loading(1.0, false); await wait(0.3)
	else: Game.reset_progress(); Game.player.owned = Game.progress.weapons; Game.player.equip("ls", true)
	await director.play(opening.cine()); opening = null; score.start(true); busy = false; in_game.emit()
func _on_continue() -> void:
	if busy: return
	busy = true; if not Game.progress.started: Game.progress.started = true
	await _leave_title(); if opening: opening.free_sets(); opening = null
	var p := Game.player; wake(); p.owned = Game.progress.weapons; p.equip(String(Game.progress.equipped), true); p.revive(Game.checkpoint_xf()); Game.cam.snap(); score.area = ""; _area_here()
	if Game.progress.lost_ash > 0 and Game.progress.lost_pos is Array: var l: Array = Game.progress.lost_pos; Events.ash_dropped.emit(Vector3(l[0], l[1], l[2]))
	Sfx.music("", 1.0); Vfx.ash_fall(0.6, 0.08); await wait(0.5); Game.set_state(Game.State.PLAYING); p.script_clip(&"rest_stand", 0.0); Events.fade.emit(0.0, 1.6, Color.BLACK); score.start(); busy = false; in_game.emit()
func _on_respawn() -> void: Voice.stop(); _area_here() # his word over the dead does not follow the knight home
func _on_area(id: StringName) -> void: # walking over a border: light, beds and title follow
	if _fight: return
	_mood(String(id), 4.0); score.enter(String(id))
func _mood(id: String, t: float) -> void:
	var m: Dictionary = Game.world.get("MOODS") if Game.world.get("MOODS") is Dictionary else {}
	if Game.world.has_method("set_mood"): Game.world.set_mood(m.get(id, {"flame1": "hill", "flame2": "steps", "rampart": "bridge", "arena": "arena1"}.get(id, id)), t)
func _area_here() -> void: ## mood and beds of the place the knight stands in, for spawns that never walk through an area border
	var best := String(Game.world.area_at(Game.player.global_position)) if Game.world.has_method("area_at") else ""
	if best == "":
		var bd := INF
		for k: String in ["grave", "flame1", "bridge", "ward", "steps", "flame2", "arena"]:
			var d := CineBoss.mark(k, Transform3D(Basis(), Vector3.INF)).origin.distance_to(Game.player.global_position)
			if d < bd: bd = d; best = {"grave": "hill", "flame2": "steps"}.get(k, k)
	Game.world.set("_here", StringName(best)); _mood(best, 0.0); score.area = ""; score.enabled = true; score.enter(best)

# ---------- the seraph ----------
func _hook_gate() -> void:
	var g: Variant = Game.world.get("fog_gate"); _gate_ok = false
	for o: Object in [g if g is Object and is_instance_valid(g) else null, Game.world]:
		if o == null: continue
		for s: String in ["traversed", "passed", "entered", "crossed", "fog_passed", "fog_entered", "gate_passed"]:
			if o.has_signal(s): var n := _argc(o, s); o.connect(s, _on_gate.unbind(n) if n > 0 else _on_gate); _gate_ok = true; return
static func _argc(o: Object, s: String) -> int:
	for q: Dictionary in o.get_signal_list(): if q.name == s: return (q.args as Array).size()
	return 0
func _on_gate() -> void: _meet()
func _process(_d: float) -> void: # safety net: whoever stands deep in the nave has met him, whatever the gate said
	if busy or _fight or Game.state != Game.State.PLAYING or not is_instance_valid(Game.boss) or not is_instance_valid(Game.player) or Game.flag("boss_dead") or Game.player.dead: return
	var c := CineBoss.mark("arena", Transform3D(Basis(), Vector3.INF)).origin
	if c.is_finite() and Game.player.global_position.distance_to(c) < (Game.boss as Boss).arena_radius - 4.0: _meet()
func _meet() -> void:
	if _fight or Game.flag("boss_dead") or not is_instance_valid(Game.boss) or Game.boss.dead: return
	_fight = true; busy = true; Game.player.invulnerable = true; if Game.world.has_method("set_mood"): Game.world.set_mood("arena1", 1.5)
	score.boss_on = true; var first := not Game.flag("boss_met"); var r := _run
	if first: Events.fade.emit(1.0, 0.45, Color.BLACK); Sfx.music("", 0.6); await wait(0.5); (func() -> void: Events.fade.emit(0.0, 1.4, Color.BLACK)).call_deferred()
	if r != _run: return
	await director.play(bosses.intro(first)); if r == _run: busy = false
func _on_phase_break() -> void:
	if busy or Game.player.dead: (Game.boss as Boss).ignite(); (Game.boss as Boss).begin_phase2(); return
	busy = true; var r := _run; var b := Game.boss as Boss; b.ai = Boss.A.CINE; await director.play(bosses.phase2(not Game.flag("boss_burned"))); if r == _run: busy = false
func _on_boss_dead(_b: Node) -> void:
	busy = true; _fight = false; Game.player.invulnerable = true; var r := _run; var both := Game.player.dead # they fell together: the oath is kept all the same
	if both: Game.call_off(); Game.progress.ash += int(Game.progress.lost_ash); Game.progress.lost_ash = 0; Game.progress.lost_pos = null; Game.save(); Events.ash_changed.emit(int(Game.progress.ash), 0)
	await wait(1.05); Engine.time_scale = 1.0; Game._slow_t = 0.0
	if r != _run: return
	if both: Game.player.revive(Game.player.global_transform); Game.player.invulnerable = true
	await director.play(bosses.death())
	if r != _run: return
	score.area = ""; score.ending = true; score.enter("arena"); _open_altar(); busy = false
	if ending == null: ending = CineEnding.new(director); ending.build()
func _open_altar() -> void:
	if is_instance_valid(altar): return
	var al := CineBoss.mark("altar", Transform3D()); altar = Interactable.new(); altar.text = "Return the light"; altar.radius = 3.0; altar.one_shot = true; stage.add_child(altar); altar.global_position = al.origin + al.basis.z * 0.5
	var g := CineSets.quad(altar, "light", Vector2(1.5, 1.5), {"power": 0.55, "wild": 0.15}); g.top_level = true; g.global_position = CineEnding.light_pos(); var l := CineSets.omni(altar, Vector3.ZERO, Color(1.0, 0.72, 0.40), 1.3, 11.0, true, 1.4); l.top_level = true; l.global_position = g.global_position; Sfx.loop_on("oath_loop", altar, -4.0); altar.used.connect(_on_altar)
func _on_altar(_p: Player) -> void:
	if busy: return
	busy = true; var r := _run; score.stop(); Events.fade.emit(1.0, 0.6, Color.BLACK); Sfx.music("", 0.8); await wait(0.75)
	if r != _run: return
	if ending == null: ending = CineEnding.new(director); ending.build(); await frames(8)
	if is_instance_valid(altar): altar.queue_free()
	altar = null; Game.set_flag("light_returned"); (func() -> void: Events.fade.emit(0.0, 1.6, Color.BLACK)).call_deferred(); await director.play(ending.cine()); await credits()
func credits() -> void:
	Events.fade.emit(1.0, 0.05, Color.BLACK); director._take(); Sfx.ambience({}, 1.0); await wait(0.6); Sfx.music("title", 2.0); ui.credits_roll(true); await ui.credits_finished; _next_oath(); busy = false; await to_title()
func _next_oath() -> void: ## who has seen the end begins again at the grave, but keeps what he became: level, arms, ash
	var o: Dictionary = Game.progress; var n := Game.fresh(); for k: String in ["level", "stats", "weapons", "equipped", "ash", "time", "deaths", "flasks_max"]: n[k] = o[k]
	n.started = true; n.flags["finished"] = true; Game.progress = n; Game.save()
