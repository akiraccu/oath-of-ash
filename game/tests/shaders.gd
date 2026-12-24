extends SceneTree
## Compiles every shader of the game without a window: gd.sh check runs it. Errors are printed by the engine, the last line counts them.
func _init() -> void:
	var n := 0; var bad := 0
	for f: String in _all("res://"):
		var s := load(f) as Shader; n += 1
		if s == null: bad += 1; print("BAD SHADER ", f); continue
		var m := ShaderMaterial.new(); m.shader = s; var used := s.code.contains("uniform ")
		if used and s.get_shader_uniform_list().is_empty() and not s.code.contains("global uniform") and not s.code.contains("instance uniform"): bad += 1; print("BAD SHADER ", f)
	print("compiled ", n, " shaders, bad: ", bad); quit()
func _all(d: String) -> PackedStringArray:
	var out := PackedStringArray()
	for x: String in DirAccess.get_directories_at(d):
		if not x.begins_with("."): out.append_array(_all(d.path_join(x)))
	for x: String in DirAccess.get_files_at(d):
		if x.get_extension() == "gdshader": out.append(d.path_join(x))
	return out
