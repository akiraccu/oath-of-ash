class_name BlackWater extends Node3D
## Three centimetres of black water in the nave. Planar mirror: a second camera below the floor renders the hall upside down at reduced size, only while the player is near.
## Rings on the surface come from Vfx.rippled (steps, rolls, drops) and from every shake that has a place (slams). splash(pos, strength) adds one by hand.
const LAYER := 1 << 10                         ## render layer of the surface itself: the mirror camera does not see it
const SUN_MAIN := 1 << 11; const SUN_MIRROR := 1 << 12
const N := 24; const WAVE := 1.55
var world: World; var mesh := MeshInstance3D.new(); var mat := ShaderMaterial.new(); var vp := SubViewport.new(); var cam := Camera3D.new(); var env := Environment.new(); var on := false; var scale_ := 0.5; var _r := PackedVector4Array(); var _i := 0; var _t := 0.0; var _twin: DirectionalLight3D; var _fire := 0.0
func _ready() -> void:
	process_priority = 70; name = "BlackWater"; mat.shader = load("res://world/mirror.gdshader")
	for q: String in ["d", "n", "h"]: mat.set_shader_parameter("slab_" + q, load("res://tex/slab_%s.jpg" % q))
	mat.set_shader_parameter("macro_tex", load("res://tex/macro.jpg")); mat.set_shader_parameter("noise", load("res://tex/noise_rgba.png")); mat.set_shader_parameter("ash_d", load("res://tex/ash_d.jpg")); mat.set_shader_parameter("centre", global_position)
	var pm := PlaneMesh.new(); pm.size = Vector2(45.4, 47.8); pm.center_offset = Vector3(0, 0, -2.7); mesh.mesh = pm; mesh.material_override = mat; mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; mesh.layers = LAYER; mesh.position.y = 0.02; add_child(mesh)
	var b := StaticBody3D.new(); b.collision_layer = 1; b.collision_mask = 0; b.set_meta("surface", &"water"); var s := BoxShape3D.new(); s.size = Vector3(47, 1.0, 48.0); var o := b.create_shape_owner(b); b.shape_owner_set_transform(o, Transform3D(Basis(), Vector3(0, -0.5, -3.2))); b.shape_owner_add_shape(o, s); add_child(b)
	vp.size = Vector2i(16, 16); vp.use_hdr_2d = true; vp.msaa_3d = Viewport.MSAA_DISABLED; vp.render_target_update_mode = SubViewport.UPDATE_DISABLED; vp.positional_shadow_atlas_size = 0; vp.use_occlusion_culling = false; vp.mesh_lod_threshold = 4.0; add_child(vp); vp.add_child(cam); cam.cull_mask = 0xFFFFF & ~(LAYER | SUN_MAIN); cam.environment = env; cam.far = 260.0; cam.near = 0.1
	var e := world.mood.env; env.background_mode = Environment.BG_SKY; env.sky = e.sky; env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED; env.tonemap_mode = Environment.TONE_MAPPER_LINEAR; env.fog_enabled = true; env.fog_sky_affect = 0.0
	mat.set_shader_parameter("mirror", vp.get_texture())
	# the mirror picture gets its own key light without shadows: drawing the shadow maps twice would cost more than the picture
	_twin = DirectionalLight3D.new(); _twin.layers = SUN_MIRROR; _twin.shadow_enabled = false; _twin.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; _twin.light_volumetric_fog_energy = 0.0; _twin.visible = false; add_child(_twin)
	_r.resize(N); _r.fill(Vector4(0, 0, -100, 0)); Vfx.rippled.connect(splash); Events.shake.connect(func(k: float, p: Vector3) -> void: if p != Vector3.INF and k > 0.3: splash(p, 0.8 + k * 2.2))
func covers(p: Vector3) -> bool: return absf(p.y - global_position.y) <= 1.5 and absf(p.x) <= 24.0 and absf(p.z - global_position.z + 2.7) <= 25.0
func splash(p: Vector3, k: float) -> void:
	if not covers(p): return
	_r[_i] = Vector4(p.x, p.z, _t, clampf(k, 0.1, 3.0)); _i = (_i + 1) % N
func set_active(v: bool) -> void:
	on = v; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if v else SubViewport.UPDATE_DISABLED; mat.set_shader_parameter("planar", 1.0 if v else 0.0); _twin.visible = v; world.mood.sun.layers = SUN_MAIN if v else 1
func _process(d: float) -> void:
	_t += d; mat.set_shader_parameter("rip", _r); mat.set_shader_parameter("now", _t); _fire = move_toward(_fire, 1.0 if is_instance_valid(world._ring) else 0.0, d * 0.9); mat.set_shader_parameter("fire", _fire); var c := get_viewport().get_camera_3d()
	if c == null: return
	var o := c.global_position; scale_ = float(world.mood.quality.now.mirror); var want := scale_ > 0.0 and o.y > global_position.y + 0.05 and o.y < global_position.y + 60.0 and absf(o.x) < 40.0 and o.z < -86.0 and o.z > -190.0 and is_visible_in_tree()
	if want != on: set_active(want)
	if not on: return
	var full := get_viewport().get_visible_rect().size; if get_viewport() is Window: full = Vector2((get_viewport() as Window).size)
	var sz := Vector2i(full * scale_).max(Vector2i(16, 16)); if vp.size != sz: vp.size = sz
	var h := mesh.global_position.y; var b := c.global_basis; var m := func(v: Vector3) -> Vector3: return Vector3(v.x, -v.y, v.z)
	cam.global_transform = Transform3D(Basis(m.call(b.x), -(m.call(b.y) as Vector3), m.call(b.z)), Vector3(o.x, 2.0 * h - o.y, o.z)); cam.fov = c.fov; cam.keep_aspect = c.keep_aspect; cam.h_offset = c.h_offset; cam.v_offset = -c.v_offset
	var e: Environment = c.environment if c.environment else world.mood.env; var sun := world.mood.sun; _twin.global_basis = sun.global_basis; _twin.light_color = sun.light_color; _twin.light_energy = sun.light_energy * 0.35
	env.ambient_light_color = e.ambient_light_color; env.ambient_light_energy = e.ambient_light_energy; env.fog_light_color = e.fog_light_color; env.fog_density = e.fog_density; env.sky = e.sky if e.sky else env.sky; env.background_energy_multiplier = e.background_energy_multiplier
