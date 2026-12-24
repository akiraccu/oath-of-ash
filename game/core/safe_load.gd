class_name SafeLoad extends RefCounted
## Loads a list of resources behind a loading screen, a few at a time and without nested loader threads (twenty requests that all spread over the same pool can wait for each
## other for ever). A watchdog takes over when nothing has moved for a while: what is left is then read directly.
##   var l := SafeLoad.new(); l.want(path) ...   while not l.done(): for q in l.step(): q = [path, resource]; await a frame
const AT_ONCE := 3; const PATIENCE := 15000 ## ms
var _todo: Array[String] = []; var _open: Array[String] = []; var _all := 0; var _ready_n := 0; var _part := 0.0; var _last := -1.0; var _moved := 0; var patience := PATIENCE; var rescued := 0
func want(p: String) -> void: _todo.append(p); _all += 1
func done() -> bool: return _todo.is_empty() and _open.is_empty()
func share() -> float: return clampf((_ready_n + _part) / maxf(1.0, _all), 0.0, 1.0)
func step() -> Array:
	var out: Array = []; var now := Time.get_ticks_msec(); if _moved == 0: _moved = now
	while _open.size() < AT_ONCE and not _todo.is_empty():
		var p: String = _todo.pop_front()
		if ResourceLoader.load_threaded_request(p) == OK: _open.append(p)
		else: out.append([p, ResourceLoader.load(p)]); _ready_n += 1
	_part = 0.0
	for p: String in _open.duplicate():
		var pr: Array = []
		if ResourceLoader.load_threaded_get_status(p, pr) == ResourceLoader.THREAD_LOAD_IN_PROGRESS: _part += float(pr[0]) if not pr.is_empty() else 0.0
		else: out.append([p, ResourceLoader.load_threaded_get(p)]); _open.erase(p); _ready_n += 1
	if absf(_ready_n + _part - _last) > 0.0001: _last = _ready_n + _part; _moved = now
	elif now - _moved > patience: # stuck: read the rest without the pool
		_moved = now
		for p: String in _open + _todo: out.append([p, ResourceLoader.load(p, "", ResourceLoader.CACHE_MODE_REPLACE_DEEP)]); _ready_n += 1; rescued += 1
		_open.clear(); _todo.clear()
	return out
