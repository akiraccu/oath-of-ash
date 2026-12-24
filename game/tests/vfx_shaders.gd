extends SceneTree
## headless: compiles every VFX shader.  godot --headless --path <proj> -s res://tests/vfx_shaders.gd
func _init() -> void:
	for f in DirAccess.get_files_at("res://vfx/shaders"):
		if f.ends_with(".gdshader"): var m := ShaderMaterial.new(); m.shader = load("res://vfx/shaders/" + f); var q := QuadMesh.new(); q.material = m; print("ok " if m.shader.get_mode() >= 0 and m.shader.get_shader_uniform_list().size() > 0 else "?? ", f)
	quit()
