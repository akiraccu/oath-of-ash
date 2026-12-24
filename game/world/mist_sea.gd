class_name MistSea extends Node3D
## What lies under the rampart: three drifting sheets of mist over the ravine and a torn bank at the feet of the hills. Only drawn while the lens is up there.
var mats: Array[ShaderMaterial] = []; var _k := 0.0
func _ready() -> void:
	name = "MistSea"; visible = false
	for q: Array in [[-5.5, 0.55, 0.13, Vector2(0.9, 0.35), 1.02], [-10.0, 0.60, 0.47, Vector2(-0.5, 0.6), 0.88], [-16.0, 0.75, 0.81, Vector2(0.35, -0.3), 0.74]]:
		var pm := PlaneMesh.new(); pm.size = Vector2(300, 460); _put(pm, Vector3(186, q[0], 26), {"up": 0.0, "dens": q[1], "seed": q[2], "wind": q[3], "tone": q[4]}, 0)
	var c := CylinderMesh.new(); c.top_radius = 215.0; c.bottom_radius = 215.0; c.height = 150.0; c.cap_top = false; c.cap_bottom = false; c.radial_segments = 64; c.rings = 1; _put(c, Vector3(24, -10, 26), {"up": 1.0, "dens": 0.92, "seed": 0.29, "tone": 1.0}, -1)
func _put(m: Mesh, at: Vector3, v: Dictionary, prio: int) -> void:
	var s := ShaderMaterial.new(); s.shader = load("res://world/mist_sea.gdshader"); s.render_priority = prio; s.set_shader_parameter("noise", load("res://tex/noise_rgba.png"))
	for k: String in v: s.set_shader_parameter(k, v[k])
	var n := MeshInstance3D.new(); n.mesh = m; n.material_override = s; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.layers = 1; n.position = at; add_child(n); mats.append(s)
func _process(d: float) -> void:
	var c := get_viewport().get_camera_3d(); if c == null: return
	var o := c.global_position; var w := 1.0 if o.x > 15.0 and o.x < 34.0 and o.y > 3.0 and o.y < 16.0 and o.z > -46.0 and o.z < 102.0 else 0.0
	_k = move_toward(_k, w, d * 0.7); visible = _k > 0.001; if not visible: return
	for m in mats: m.set_shader_parameter("k", _k * _k * (3.0 - 2.0 * _k))
