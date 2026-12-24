extends Node
## Session state, references, progress, hit-stop / slow motion, death & rest flow.
enum State { BOOT, TITLE, CUTSCENE, PLAYING, MENU, DEAD, VICTORY }
var state := State.BOOT
var player: Player; var cam: SoulsCamera; var boss: Combatant; var world: Node3D
var progress := fresh()
var SAVE := "user://save.json" ## test runs never touch it; --save=user://name.json gives a test run a file of its own
var _slow_t := 0.0; var test_mode := "--test" in OS.get_cmdline_user_args(); var _own_save := false
static func fresh() -> Dictionary:
	return {"started": false, "ash": 0, "lost_ash": 0, "lost_pos": null, "weapons": ["ls"], "equipped": "ls", "level": 1,
		"stats": {"vigor": 0, "endurance": 0, "strength": 0, "focus": 0}, "flasks_max": 4, "checkpoint": "", "flags": {}, "deaths": 0, "time": 0.0}
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if test_mode: for a: String in OS.get_cmdline_user_args(): if a.begins_with("--save="): SAVE = a.substr(7); _own_save = true
func _process(d: float) -> void:
	if state == State.PLAYING: progress.time += d
	if _slow_t > 0.0:
		_slow_t -= d / maxf(Engine.time_scale, 0.01)
		if _slow_t <= 0.0: Engine.time_scale = 1.0
func set_state(s: State) -> void:
	if s == state: return
	state = s
	get_tree().paused = s == State.MENU
	var free := s in [State.TITLE, State.MENU, State.BOOT] or (s == State.VICTORY)
	if not test_mode: Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if free else Input.MOUSE_MODE_CAPTURED
	Events.state_changed.emit(s)
func can_control() -> bool: return state == State.PLAYING and not resting
func flag(k: String) -> bool: return progress.flags.get(k, false)
func set_flag(k: String, on := true) -> void: progress.flags[k] = on; save()
## Brief freeze of the two fighters only (camera, particles and world keep moving).
func hitstop(a: Combatant, b: Combatant, t: float) -> void:
	for c: Combatant in [a, b]:
		if is_instance_valid(c) and c.rig: c.rig.hitstop(t)
func slowmo(scale: float, real_seconds: float) -> void: Engine.time_scale = scale; _slow_t = real_seconds
func shake(trauma: float, origin := Vector3.INF) -> void: Events.shake.emit(trauma, origin)
func add_ash(n: int) -> void: progress.ash += n; Events.ash_changed.emit(progress.ash, n)
func rumble(weak: float, strong: float, t: float) -> void:
	if Settings.using_pad and Settings.v.vibration: Input.start_joy_vibration(0, weak, strong, t)
func save() -> void:
	if test_mode and not _own_save: return
	var f := FileAccess.open(SAVE, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(progress))
func has_save() -> bool: return FileAccess.file_exists(SAVE)
func load_save() -> bool:
	if not has_save(): return false
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(SAVE))
	if not j is Dictionary: return false
	progress = fresh(); progress.merge(j, true); return true
func reset_progress() -> void: progress = fresh(); save()
func level_cost() -> int: return int(180.0 * pow(1.28, progress.level - 1))

# ---------- death, respawn, rest (world must provide: checkpoints {id: Transform3D}, spawn: Transform3D) ----------
var _dying := false; var _death := 0 ## counts up whenever a running death or rest is called off
func call_off() -> void: _death += 1; _dying = false; resting = false ## the scene changed under a death or a rest (back to the title, the seraph fell with him): what still waits must not wake up later
func _enter_tree() -> void:
	(func() -> void: Events.player_died.connect(_on_player_died)).call_deferred()
func checkpoint_xf() -> Transform3D:
	if world and world.get("checkpoints") and world.checkpoints.has(progress.checkpoint): return world.checkpoints[progress.checkpoint]
	return world.spawn if world and world.get("spawn") else Transform3D()
func _on_player_died() -> void:
	if _dying or state == State.VICTORY: return
	_dying = true; progress.deaths += 1; set_state(State.DEAD); cam.set_lock(null); Sfx.music("", 2.5); Voice.stop()
	var p := player.global_position; if p.y < -20.0: p = last_ground
	if progress.ash > 0: progress.lost_ash = progress.ash; progress.lost_pos = [p.x, p.y, p.z]; progress.ash = 0; Events.ash_changed.emit(0, 0)
	else: progress.lost_ash = 0; progress.lost_pos = null
	save(); var n := _death # whoever pulls the plug now has died all the same
	await get_tree().create_timer(1.3, true, false, true).timeout
	if n != _death: return
	Events.banner.emit(&"died"); await get_tree().create_timer(4.4, true, false, true).timeout
	if n != _death: return
	Events.fade.emit(1.0, 0.8, Color.BLACK); await get_tree().create_timer(1.0, true, false, true).timeout
	if n != _death: return
	Events.world_reset.emit(); player.revive(checkpoint_xf()); cam.snap()
	if progress.lost_ash > 0: Events.ash_dropped.emit(Vector3(progress.lost_pos[0], progress.lost_pos[1], progress.lost_pos[2]))
	save(); await get_tree().create_timer(0.5, true, false, true).timeout
	if n != _death: return
	Events.fade.emit(0.0, 1.2, Color.BLACK); _dying = false; set_state(State.PLAYING); Events.player_respawned.emit()
	player.script_clip(&"rest_stand", 0.0)
var last_ground := Vector3.ZERO
func _physics_process(_d: float) -> void:
	if state == State.PLAYING and is_instance_valid(player) and player.is_on_floor(): last_ground = player.global_position
## Rest at an Oathflame. The flame node calls this from interact(); UI opens the rest menu on Events.oathflame_rested and calls stop_rest() when closed.
var resting := false
func rest(flame: Node3D, id: String, xf: Transform3D) -> void:
	if resting or state != State.PLAYING: return
	resting = true; player.invulnerable = true; var n := _death; progress.checkpoint = id; Events.checkpoint_set.emit(xf); player.apply_stats(true)
	player.script_clip(&"rest_sit", 0.25, true); await get_tree().create_timer(1.4, false).timeout
	if n != _death: return
	Events.world_reset.emit(); player.apply_stats(true)
	if player.rig.has(&"rest_idle"): player.rig.play(&"rest_idle", 0.3)
	save(); Events.oathflame_rested.emit(flame)
func stop_rest() -> void:
	if not resting: return
	var n := _death; player.apply_stats(true); save(); await player.script_clip(&"rest_stand", 0.25)
	if n == _death: resting = false; player.invulnerable = false
