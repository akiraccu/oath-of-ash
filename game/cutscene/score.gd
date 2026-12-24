class_name Score extends Node
## Music and sound direction while the player is in control: what plays where, when it is allowed to be quiet, lone sounds in the distance, and what the knight can still hear (pause, near death, death). Making room for voices is done in core/sfx.gd.
const AREAS := { ## beds in dB, distant one-shots, music gain
	"hill": {"beds": {"wind_night": 0.0}, "far": ["bell_far", "crow", "wood_creak", "wind_gust", "crow"], "db": 0.0},
	"bridge": {"beds": {"ravine_wind": -1.0, "wind_night": -9.0}, "far": ["chain_sway", "wind_gust", "crow", "pebbles"], "db": -2.0},
	"ward": {"beds": {"wind_night": -7.0, "water_drip": -8.0}, "far": ["chain_sway", "pebbles", "wood_creak", "bell_far"], "db": -1.5},
	"flame1": {"beds": {"wind_night": -5.0, "ember_crackle": -9.0}, "far": ["crow", "bell_far", "wood_creak"], "db": -1.0},
	"rampart": {"beds": {"ravine_wind": -4.0, "wind_night": -6.0}, "far": ["crow", "wind_gust", "chain_sway"], "db": -1.0},
	"nave": {"beds": {"cathedral_hum": -2.0, "wind_night": -9.0}, "far": ["chain_sway", "pebbles"], "db": -60.0},
	"steps": {"beds": {"wind_night": -3.0, "cathedral_hum": -10.0}, "far": ["bell_far", "wind_gust", "pebbles"], "db": -3.0},
	"arena": {"beds": {"cathedral_hum": -1.0, "water_drip": -4.0}, "far": ["pebbles", "chain_sway"], "db": -60.0}}
var area := ""; var boss_on := false; var enabled := false; var _quiet := 0.0; var _play := 0.0; var _far := 20.0; var _near_flame := false; var _elite := 0.0; var _want := ""; var _cut := 20500.0; var _shown := {}; var ending := false; var _gain := 0.0
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if not Sfx.music_table.has("elite"): var e: Dictionary = Sfx._json("res://cutscene/elite.json"); if not e.is_empty(): e["file"] = "res://cutscene/elite.ogg"; Sfx.music_table["elite"] = e
	Events.banner.connect(func(k: StringName) -> void: if k == &"died": Sfx.music("death", 0.0)) # the last cadence belongs to the words YOU DIED; before them there is silence
	Events.boss_started.connect(func(_b: Node) -> void: boss_on = true); Events.boss_defeated.connect(func(_b: Node) -> void: boss_on = false); Events.player_respawned.connect(func() -> void: boss_on = false; _reset_music()); Events.enemy_alerted.connect(func(e: Node) -> void: if e.get("kind") == "vigil": _elite = 14.0)
func _reset_music() -> void: _want = ""; _quiet = 6.0; _play = 0.0
func enter(a: String) -> void:
	if a.begins_with("arena") or a in ["cathedral", "fog"]: a = "arena"
	if a == area or not AREAS.has(a): return
	area = a; Sfx.room(a)
	if enabled:
		Sfx.ambience(AREAS[a].beds, 4.0); _far = randf_range(9.0, 22.0)
		var T: Dictionary = Game.world.get("TITLES") if is_instance_valid(Game.world) and Game.world.get("TITLES") is Dictionary else {}
		if T.has(a) and a != "arena" and not _shown.has(a) and Game.state == Game.State.PLAYING and not boss_on: _shown[a] = true; Events.area_entered.emit(T[a][0], T[a][1])
func start(first := false) -> void: ## control has just been given to the player
	enabled = true; ending = false; var a := area if area != "" else "hill"; area = ""; if first: _shown = {}
	enter(a); _reset_music(); _quiet = 14.0 if first else 2.0
func stop() -> void: enabled = false; boss_on = false; _elite = 0.0; area = ""; _shown = {}
func _process(dd: float) -> void:
	var d := minf(dd / maxf(Engine.time_scale, 0.01), 0.1); var p := Game.player; var st := Game.state
	# the ears: under water when paused, dying or dead
	var want := 20500.0
	if st == Game.State.MENU: want = 750.0
	elif st == Game.State.DEAD: want = 420.0
	elif st == Game.State.PLAYING and is_instance_valid(p) and p.hp > 0.0 and p.hp < p.max_hp * 0.25: want = 1500.0 + 9000.0 * p.hp / p.max_hp
	_cut = exp(lerpf(log(_cut), log(want), 1.0 - exp(-(7.0 if want < _cut else 3.0) * d)))
	Sfx.muffle(_cut, 20500.0 if st == Game.State.MENU else minf(20500.0, _cut * 2.4))
	if not enabled or st != Game.State.PLAYING or not is_instance_valid(p): return
	_music(d, p); _distance(d, p)
func _flame_dist(p: Node3D) -> float:
	var best := INF; var w := Game.world
	if is_instance_valid(w) and w.get("checkpoints") is Dictionary: for x: Transform3D in (w.checkpoints as Dictionary).values(): best = minf(best, x.origin.distance_to(p.global_position))
	return best
func _music(d: float, p: Player) -> void:
	if boss_on or ending: return
	_elite = maxf(0.0, _elite - d); var fd := _flame_dist(p); _near_flame = fd < (13.0 if _near_flame else 8.5) and _elite <= 0.0
	var fight := false
	for e: Node in get_tree().get_nodes_in_group("enemies"): if e.get("kind") == "vigil" and not e.get("dead") and e.get("ai") != null and int(e.ai) in [2, 3, 4, 5] and (e as Node3D).global_position.distance_to(p.global_position) < 22.0: fight = true; break
	if fight: _elite = 5.0
	var w := ""
	if _elite > 0.0 and Sfx.music_table.has("elite"): w = "elite"
	elif area in ["arena", "nave"]: w = ""
	elif _near_flame: w = "oathflame"
	elif _quiet > 0.0: _quiet -= d; w = "" if _want != "oathflame" else ""
	elif _want == "oathflame" or _want == "elite": _quiet = randf_range(9.0, 16.0); w = "" # after rest and after blood: only the wind for a while
	else:
		w = "explore"; _play += d
		if _play > 205.0: _play = 0.0; _quiet = randf_range(45.0, 80.0); w = ""
	if w != _want:
		_want = w; Sfx.music(w, 3.5 if w != "elite" else 0.8, clampf(float(AREAS.get(area, {}).get("db", 0.0)), -8.0, 0.0) if w == "explore" else 0.0)
func _distance(d: float, p: Player) -> void: ## one lonely sound now and then, never during a fight
	_far -= d
	if _far > 0.0 or boss_on or _elite > 0.0 or Voice.speaking(): return
	_far = randf_range(24.0, 85.0); var l: Array = AREAS.get(area, AREAS.hill).far; var a := randf() * TAU; Sfx.play_at(l[randi() % l.size()], p.global_position + Vector3(cos(a), 0.25, sin(a)) * randf_range(14.0, 38.0), 2.0)
