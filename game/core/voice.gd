extends Node
## Voiced lines with subtitles. say() returns the duration so cutscenes can await it. One line at a time, and nobody repeats a cry within REPEAT seconds.
const REPEAT := 40.0; const ROOM := Vector3(-6.5, -5.0, -3.0) ## how far music (an `under` of the line in voice.json or of the piece in music.json comes first), ambience and scene step back while words are spoken (dB)
var lines := {}; var _p2: AudioStreamPlayer; var _p3: AudioStreamPlayer3D; var _follow: Node3D; var current := ""; var _left := 0.0; var _t := 0.0; var _clock := 0.0; var _heard := {}
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS; _p2 = AudioStreamPlayer.new(); _p2.bus = "Voice"; add_child(_p2); _p3 = AudioStreamPlayer3D.new(); _p3.bus = "Voice"; _p3.unit_size = 14.0; _p3.max_distance = 90.0; add_child(_p3)
	lines = Sfx._json("res://audio/voice/voice.json")
func _process(dd: float) -> void:
	var d := minf(dd / maxf(Engine.time_scale, 0.01), 0.1); _clock += d # words do not slow down with the world
	if is_instance_valid(_follow) and _p3.playing: _p3.global_position = _follow.global_position + Vector3.UP * 1.6
	if _left > 0.0:
		_left -= d; _t += d
		if _left <= 0.0: current = ""; Events.subtitle.emit("", "", "", 0.0)
func dur(id: String) -> float: return float(lines.get(id, {}).get("dur", 2.5))
func say(id: String, from: Node3D = null, tail := 0.5) -> float:
	var l: Dictionary = lines.get(id, {})
	if l.is_empty(): push_warning("Voice: no line " + id); return 0.0
	if bark(id):
		if speaking() or _clock - float(_heard.get(id, -99.0)) < REPEAT: return 0.0 # a cry never cuts a sentence
		_heard[id] = _clock
	stop(); current = id; _t = 0.0; var s := Sfx.stream("res://audio/voice/" + String(l.get("file", id + ".ogg")).get_file())
	if id.begins_with("b"): Sfx.hush("boss")
	if s:
		if from: _follow = from; _p3.global_position = from.global_position + Vector3.UP * 1.6; _p3.stream = s; _p3.volume_db = float(l.get("gain", 0.0)); _p3.max_db = 3.0 + _p3.volume_db; _p3.play()
		else: _p2.stream = s; _p2.volume_db = float(l.get("gain", 0.0)); _p2.play()
	_left = dur(id) + tail; Events.subtitle.emit(String(l.get("speaker", "")), String(l.get("en", "")), String(l.get("jp", "")), minf(_left, float((l.speech as Array)[-1]) + 1.1) if l.get("speech") is Array and tail >= 0.0 else _left) # the files carry seconds of reverb after the last word
	return dur(id)
func stop() -> void:
	_p2.stop(); _p3.stop(); _follow = null
	if current != "": current = ""; _left = 0.0; Events.subtitle.emit("", "", "", 0.0)
func speaking() -> bool: return _left > 0.0
## The short cries of the fight, as against the lines that are staged.
func bark(id: String) -> bool: return id.length() == 3 and id >= "b10" and id <= "b15"
func by_boss() -> bool: return current.begins_with("b") and talking(9.0, 0.25)
## True from `pre` before the first word until `post` after the last one.
func talking(pre := 0.25, post := 0.35) -> bool:
	if current == "" or _left <= 0.0: return false
	var q: Variant = lines.get(current, {}).get("speech"); return not q is Array or _t >= float(q[0]) - pre and _t <= float(q[-1]) + post
func room_for() -> Vector3:
	if not talking() or float(Settings.v.voice) < 0.01: return Vector3.ZERO # a muted voice needs no room
	var r := ROOM; r.x = float(lines.get(current, {}).get("under", Sfx.music_table.get(Sfx.music_name, {}).get("under", ROOM.x))); return r
