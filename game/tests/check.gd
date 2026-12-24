extends SceneTree
func _init() -> void: _go.call_deferred()
func _go() -> void:
	var bad := 0; var n := 0
	for f: String in _all("res://"):
		n += 1; var s: Variant = ResourceLoader.load(f, "", ResourceLoader.CACHE_MODE_REUSE)
		if s == null or (s is GDScript and not s.can_instantiate()): bad += 1; print("BAD ", f)
	print("checked ", n, " scripts, bad: ", bad); quit(1 if bad else 0)
func _all(d: String) -> PackedStringArray:
	var out := PackedStringArray()
	for x: String in DirAccess.get_directories_at(d):
		if not x.begins_with("."): out.append_array(_all(d.path_join(x)))
	for x: String in DirAccess.get_files_at(d):
		if x.get_extension() == "gd" and x != "check.gd": out.append(d.path_join(x))
	return out
