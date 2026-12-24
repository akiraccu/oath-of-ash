extends RefCounted
## Usage: const EmberBlade := preload("res://weapons/ember_blade.gd"); var m := EmberBlade.apply(sword); m.set_shader_parameter(&"power", 1.0)
## Swaps the imported StandardMaterial3D of Requiem for requiem.gdshader, keeping its textures. Returns null when the node has no emissive mask.
static func apply(root: Node, power := 0.35) -> ShaderMaterial:
	var out: ShaderMaterial = null
	for n: Node in [root] + root.find_children("*", "MeshInstance3D", true, false):
		var mi := n as MeshInstance3D
		if mi == null or mi.mesh == null: continue
		for i: int in mi.mesh.get_surface_count():
			var s := mi.get_active_material(i) as StandardMaterial3D
			if s == null or s.emission_texture == null: continue
			if out == null:
				out = ShaderMaterial.new(); out.shader = preload("res://weapons/requiem.gdshader")
				out.set_shader_parameter(&"t_albedo", s.albedo_texture); out.set_shader_parameter(&"t_orm", s.roughness_texture); out.set_shader_parameter(&"t_normal", s.normal_texture); out.set_shader_parameter(&"t_mask", s.emission_texture); out.set_shader_parameter(&"power", power)
			mi.set_surface_override_material(i, out)
	return out
