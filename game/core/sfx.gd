extends Node
## One-shots, loops, music and ambience. Keys come from audio/sfx/sfx.json and audio/music/music.json (levels live there, not in the calls). Unknown keys are silent (warned once).
## Buses made here: World (dry sounds in the scene, take the reverb of the place) and Hall (sounds that carry their own nave) and UI, all three into SFX. Low-pass and ducking see music, ambience and the scene, never the interface.
signal played(key: String, db: float, player: Node, file: String) ## every one-shot and loop as it starts (tests)
var table := {}; var music_table := {}; var amb_table := {}; var _pool2: Array[AudioStreamPlayer] = []; var _pool3: Array[AudioStreamPlayer3D] = []; var _last := {}; var _warned := {}; var _cache := {}
var _mus: Array[AudioStreamPlayer] = []; var _cur := 0; var music_name := ""; var _amb := {}; var clock := 0.0
const PRE_GAIN := 3.0 ## into the limiter of the master bus
const ROOMS := { ## room size, damping, wet, pre-delay (ms), low cut: what the place answers to a dry sound
	"hill": [0.35, 0.85, 0.035, 20.0, 0.25], "flame1": [0.35, 0.8, 0.045, 18.0, 0.25], "bridge": [0.55, 0.8, 0.09, 90.0, 0.3], "rampart": [0.45, 0.8, 0.045, 40.0, 0.3], "ward": [0.6, 0.55, 0.18, 24.0, 0.2],
	"steps": [0.66, 0.58, 0.15, 45.0, 0.2], "nave": [0.86, 0.42, 0.17, 38.0, 0.15], "arena": [0.86, 0.45, 0.13, 38.0, 0.15], "": [0.4, 0.8, 0.0, 20.0, 0.25]}
var _verb: AudioEffectReverb; var _vb := -1; var _gain := {}; var _lp := {}
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = 500 # after everybody who asks for sound in this frame
	table = _json("res://audio/sfx/sfx.json"); music_table = _json("res://audio/music/music.json"); amb_table = _json("res://audio/amb/amb.json"); _buses()
	for i in 14: var p := AudioStreamPlayer.new(); p.bus = "UI"; add_child(p); _pool2.append(p)
	for i in 48: var p := AudioStreamPlayer3D.new(); p.bus = "World"; p.attenuation_filter_cutoff_hz = 9000.0; p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE; add_child(p); _pool3.append(p)
	for i in 2: var p := AudioStreamPlayer.new(); p.bus = "Music"; add_child(p); _mus.append(p)
	var f: GDScript = load("res://audio/foley.gd") if ResourceLoader.exists("res://audio/foley.gd") else null
	if f: add_child(f.new())
func _buses() -> void:
	for b: String in ["World", "Hall", "UI"]:
		if AudioServer.get_bus_index(b) < 0: AudioServer.add_bus(); var i := AudioServer.bus_count - 1; AudioServer.set_bus_name(i, b); AudioServer.set_bus_send(i, "SFX")
	for b: String in ["Music", "Ambience", "World", "Hall"]: # duck and make-up gain, then the ears of the knight
		var i := AudioServer.get_bus_index(b); var a := AudioEffectAmplify.new(); AudioServer.add_bus_effect(i, a); _gain[b] = [a, 0.0]
		var l := AudioEffectLowPassFilter.new(); l.cutoff_hz = 20500.0; l.resonance = 0.5; l.db = AudioEffectFilter.FILTER_12DB; AudioServer.add_bus_effect(i, l); _lp[b] = [l, i, AudioServer.get_bus_effect_count(i) - 1]; AudioServer.set_bus_effect_enabled(i, _lp[b][2], false)
	_vb = AudioServer.get_bus_index("World"); _verb = AudioEffectReverb.new(); AudioServer.add_bus_effect(_vb, _verb); _verb.dry = 1.0; _verb.wet = 0.0; _verb.spread = 1.0
	for b: String in ["World", "Hall"]: var c := AudioEffectCompressor.new(); c.threshold = -12.5; c.ratio = 3.0; c.attack_us = 1500.0; c.release_ms = 110.0; c.gain = 0.0; AudioServer.add_bus_effect(AudioServer.get_bus_index(b), c) # ten things at once are one big thing, not a clipped one
	for i in AudioServer.get_bus_effect_count(0): var e := AudioServer.get_bus_effect(0, i); if e is AudioEffectHardLimiter: e.pre_gain_db = PRE_GAIN
## The place the camera is in; the reverb glides there.
func room(id: String, t := 1.5) -> void:
	var r: Array = ROOMS.get(id, ROOMS[""]); var tw := create_tween().set_parallel()
	for q: Array in [["room_size", r[0]], ["damping", r[1]], ["wet", r[2]], ["hipass", r[4]]]: tw.tween_property(_verb, q[0], q[1], t)
	_verb.predelay_msec = r[3]
## What the knight hears of the world: 20500 = everything. `sfx` = cutoff for the sounds of the scene.
func muffle(hz: float, sfx: float) -> void:
	for b: String in _lp: var h := (20500.0 if music_name == "death" else hz) if b == "Music" else (hz if b == "Ambience" else sfx); (_lp[b][0] as AudioEffectLowPassFilter).cutoff_hz = clampf(h, 200.0, 20500.0); AudioServer.set_bus_effect_enabled(_lp[b][1], _lp[b][2], h < 19500.0)

# ---------- making room: a voice, or a blow that must be felt, pushes the others down for a moment ----------
var _hits: Array = [] ## [depth of the music (dB), seconds left, length]
func duck(db := -6.0, _t := 0.05, hold := 0.6) -> void: _hits.append([db, hold, hold])
func _process(dd: float) -> void:
	var d := minf(dd / maxf(Engine.time_scale, 0.01), 0.1); clock += d; var h := 0.0
	for q: Array in _hits: q[1] -= d; h = minf(h, float(q[0]) * clampf(float(q[1]) / float(q[2]) * 1.6, 0.0, 1.0))
	_hits = _hits.filter(func(q: Array) -> bool: return q[1] > 0.0); var v: Vector3 = Voice.room_for() ## dB for music, ambience, scene
	var film: bool = Game.state == Game.State.CUTSCENE # in a scene the music bows to the words instead of dropping: about 0.3 s down, 0.8 s back
	for b: String in _gain:
		var want := minf(v.x, h) if b == "Music" else (v.y if b == "Ambience" else v.z); var c: float = _gain[b][1]; c = lerpf(c, want, 1.0 - exp(-((8.0 if film else 16.0) if want < c else (2.3 if film else 3.2)) * d)); _gain[b][1] = c; (_gain[b][0] as AudioEffectAmplify).volume_db = c
	var n: Variant = music_table.get(music_name, {}).get("next") if music_name != "" else null # an intro hands over to its loop on the bar, whoever is watching
	if n is String and _mus[_cur].playing and not _mus[_cur].stream_paused:
		var at := cue(music_name, "handover"); if at > 0.0 and _mus[_cur].get_playback_position() + AudioServer.get_time_since_last_mix() >= at - 0.008: handover(n)

# ---------- tables ----------
static func _json(p: String) -> Dictionary:
	if not FileAccess.file_exists(p): return {}
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string(p)); return j if j is Dictionary else {}
func has(key: String) -> bool: return table.has(key)
func stream(path: String) -> AudioStream:
	if not path.begins_with("res://"): path = "res://audio/sfx/" + path
	if not _cache.has(path): _cache[path] = load(path) if ResourceLoader.exists(path) else null
	return _cache[path]
func _pick(key: String) -> AudioStream: ## never one of the last two takes
	if not table.has(key):
		if not _warned.has(key): _warned[key] = true; push_warning("Sfx: no key '%s'" % key)
		return null
	var f: Array = table[key].files; var n := f.size(); var l: Array = _last.get(key, []); var i := randi() % n
	for k in n: if l.has(i): i = (i + 1) % n
	if n > 1: l.push_back(i); while l.size() > (2 if n > 3 else 1): l.pop_front()
	_last[key] = l; return stream(f[i])

# ---------- one mouth speaks one thing ----------
const MOUTH := {"boss_effort": 1, "boss_growl": 1, "boss_hurt": 2, "boss_roar": 4, "boss_roar2": 4, "boss_death": 5, "player_roll": 1, "player_attack": 1, "player_hurt": 2, "player_death": 3, "vigil_attack": 2, "vigil_alert": 2, "vigil_hurt": 1, "necro_voice": 1, "necro_hurt": 2, "necro_death": 3}
var _mouths := {} ## who -> [player, rank, end of the voiced part, position]
func _mouth(key: String, pos: Vector3) -> bool:
	var who := key.get_slice("_", 0); var r: int = MOUTH[key]
	if who == "boss" and Voice.by_boss():
		if r < 4: return false
		Voice.stop()
	var m: Array = _mouths.get(who, [])
	if not m.is_empty() and clock < m[2] and (who in ["boss", "player"] or (m[3] as Vector3).distance_to(pos) < 3.0):
		if m[1] >= r: return false
		_hush(m)
	return true
func _hush(m: Array) -> void:
	var p: AudioStreamPlayer3D = m[0]; if is_instance_valid(p) and p.playing: var tw := create_tween(); tw.tween_property(p, "volume_db", -50.0, 0.09); tw.tween_callback(p.stop)
	m[2] = 0.0
func hush(who: String) -> void: if _mouths.has(who) and clock < _mouths[who][2]: _hush(_mouths[who])

# ---------- one-shots ----------
var _when := {} ## key -> times and places of the last starts
func _crowd(key: String, pos: Vector3) -> bool: ## the same sound twice at once is only louder and hollow
	var l: Array = _when.get(key, []); l = l.filter(func(q: Array) -> bool: return clock - q[0] < 0.045); _when[key] = l
	if l.size() >= 3 or l.any(func(q: Array) -> bool: return (q[1] as Vector3).distance_squared_to(pos) < 2.2): return true
	l.append([clock, pos]); return false
func play(key: String, db := 0.0, pitch := 1.0) -> AudioStreamPlayer:
	var s := _pick(key)
	if s == null: return null
	var e: Dictionary = table[key]; var p := _free2(); p.stream = s; p.volume_db = float(e.get("db", 0.0)) + db; p.pitch_scale = maxf(0.05, pitch * (1.0 + randf_range(-1, 1) * float(e.get("pitch_var", 0.03)))); p.play(float(e.get("from", 0.0))); _felt(e); played.emit(key, db, p, s.resource_path.get_file()); return p
func play_at(key: String, pos: Vector3, db := 0.0, pitch := 1.0) -> AudioStreamPlayer3D:
	if key == "step_dirt" and Game.world is World and (Game.world as World).in_grass(pos): key = "step_grass"
	if MOUTH.has(key) and not _mouth(key, pos) or _crowd(key, pos): return null
	var s := _pick(key)
	if s == null: return null
	var e: Dictionary = table[key]; var p := _free3(); p.stream = s; p.bus = StringName(e.get("bus", "World")); p.volume_db = float(e.get("db", 0.0)) + db; p.pitch_scale = maxf(0.05, pitch * (1.0 + randf_range(-1, 1) * float(e.get("pitch_var", 0.05))))
	p.max_distance = float(e.get("max_dist", 45.0)); p.unit_size = maxf(4.0, p.max_distance * 0.14); p.global_position = pos; p.play(float(e.get("from", 0.0))); _felt(e)
	if MOUTH.has(key): _mouths[key.get_slice("_", 0)] = [p, MOUTH[key], clock + float(e.get("voc", 0.6)), pos]
	played.emit(key, db, p, s.resource_path.get_file()); return p
func _felt(e: Dictionary) -> void:
	if e.has("duck"): duck(float(e.duck[0]), 0.05, float(e.duck[1]))
func _free2() -> AudioStreamPlayer:
	for p in _pool2:
		if not p.playing: return p
	return _pool2[randi() % _pool2.size()]
func _free3() -> AudioStreamPlayer3D: ## all busy: the one that is nearly over or far away gives way
	var best: AudioStreamPlayer3D = null; var bs := -INF; var c := get_viewport().get_camera_3d(); var o := c.global_position if c else Vector3.ZERO
	for p in _pool3:
		if not p.playing: return p
		var s := p.get_playback_position() / maxf(0.1, p.stream.get_length()) + p.global_position.distance_to(o) / maxf(1.0, p.max_distance)
		if s > bs: bs = s; best = p
	return best
## Looping 3D emitter parented to `node`; free it (or fade_out) to stop. Several of one kind start apart, or they would sing as one.
func loop_on(key: String, node: Node3D, db := 0.0) -> AudioStreamPlayer3D:
	var s := _pick(key); var p := AudioStreamPlayer3D.new(); p.bus = "World"; node.add_child(p)
	if s:
		s = s.duplicate(); if s is AudioStreamOggVorbis: s.loop = true
		var e: Dictionary = table[key]; p.bus = StringName(e.get("bus", "World")); p.stream = s; p.volume_db = float(e.get("db", 0.0)) + db; p.pitch_scale = 1.0 + randf_range(-0.012, 0.012); p.max_distance = float(e.get("max_dist", 30.0)); p.unit_size = maxf(3.0, p.max_distance * 0.14); p.play(randf() * s.get_length()); played.emit(key, db, p, String(e.files[0]))
	return p
func fade_out(p: Node, t := 0.5) -> void:
	if not is_instance_valid(p): return
	var tw := create_tween(); tw.tween_property(p, "volume_db", -60.0, t); tw.tween_callback(p.queue_free)

# ---------- music ----------
func _load_music(n: String) -> AudioStream:
	var e: Dictionary = music_table.get(n, {}); var path: String = e.get("file", n + ".ogg"); var s := stream(path if path.begins_with("res://") else "res://audio/music/" + path.get_file())
	if s is AudioStreamOggVorbis: s.loop = bool(e.get("loop", false)); s.loop_offset = float(e.get("loop_start", 0.0) if e.get("loop_start") != null else 0.0)
	return s
func _level(n: String) -> float: return float(music_table.get(n, {}).get("gain", 0.0)) ## make-up of the piece in the game mix
var _tw: Array = [null, null] ## a fade belongs to its player: a new piece on it ends the old fade
func _fade(i: int, to: float, t: float, stop := false) -> void:
	if _tw[i] and (_tw[i] as Tween).is_valid(): (_tw[i] as Tween).kill()
	var p := _mus[i]
	if t <= 0.05:
		if stop: p.stop()
		else: p.volume_db = to
		return
	var tw := create_tween().set_ignore_time_scale(true); _tw[i] = tw; tw.tween_property(p, "volume_db", to, t).set_ease(Tween.EASE_IN if stop else Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD if stop else Tween.TRANS_CUBIC)
	if stop: tw.tween_callback(p.stop)
## Cross-fades music. "" stops. Loop points come from music.json.
func music(n: String, fade := 2.0, db := 0.0) -> void:
	if n == music_name: return
	music_name = n
	for i in 2: if _mus[i].playing: _fade(i, -60.0, maxf(0.02, fade) if i == _cur or n != "" else maxf(1.5, fade), true) # an intro that still rings goes too
	if n == "": return
	var s := _load_music(n)
	if s == null: return
	if _mus[_cur].playing: _cur = 1 - _cur
	var p := _mus[_cur]; _fade(_cur, 0.0, 0.0, true); p.stream = s; p.volume_db = -50.0 if fade > 0.05 else db + _level(n); p.play(); _fade(_cur, db + _level(n), fade)
## Intro -> loop without a cut: the next piece starts at full level on the other player while the intro rings out by itself.
func handover(n: String, db := 0.0) -> void:
	var s := _load_music(n)
	if s == null or n == music_name: return
	if music_table.get(music_name, {}).get("next") == n and _mus[_cur].playing: # asked a little early: the bar decides, see _process
		var w := cue(music_name, "handover") - _mus[_cur].get_playback_position() - AudioServer.get_time_since_last_mix(); if w > 0.012 and w < 0.7: return
	_cur = 1 - _cur; var p := _mus[_cur]; _fade(_cur, 0.0, 0.0, true); p.stream = s; p.volume_db = db + _level(n); p.play(); music_name = n
func cue(n: String, key: String) -> float: # handover / hit times written in music.json (s), -1 when absent
	var e: Dictionary = music_table.get(n, {}); var c: Variant = e.get("cues", {}); return float((c as Dictionary).get(key, -1.0)) if c is Dictionary and (c as Dictionary).get(key) is float else -1.0
func music_pos() -> float: return _mus[_cur].get_playback_position() if _mus[_cur].playing else 0.0
## Set of simultaneous 2D ambience beds: {"wind_night": -6.0, ...}; missing ones fade out.
func ambience(want: Dictionary, fade := 3.0) -> void:
	for k: String in _amb.keys():
		if not want.has(k): fade_out(_amb[k], fade); _amb.erase(k)
	for k: String in want:
		if not _amb.has(k):
			var s := stream("res://audio/amb/%s.ogg" % k)
			if s == null: continue
			if s is AudioStreamOggVorbis: s.loop = true
			var p := AudioStreamPlayer.new(); p.bus = "Ambience"; p.stream = s; p.volume_db = -50.0; add_child(p); p.play(randf() * s.get_length()); _amb[k] = p
		create_tween().tween_property(_amb[k], "volume_db", float(want[k]) + float(amb_table.get(k, {}).get("gain", 0.0)), fade).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
