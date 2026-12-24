class_name WorldAir extends Node3D
## What stands between the lens and the stone: mist that follows the ground, light shafts round the black sun (hidden from the mirror camera of the nave), corners and grain of the picture. Numbers come from WorldMood.
const RECT := Rect2(-64, -176, 128, 352) ## x, z of the height map under the mist
var fog := FogVolume.new(); var fog_m := ShaderMaterial.new(); var rays := MeshInstance3D.new(); var rays_m := ShaderMaterial.new(); var film := ColorRect.new(); var film_m := ShaderMaterial.new(); var _h := PackedFloat32Array(); var _w := 64; var _d := 176
func _init() -> void:
	name = "Air"; fog_m.shader = load("res://world/ground_fog.gdshader"); fog_m.set_shader_parameter("noise", load("res://tex/noise_rgba.png")); fog.shape = RenderingServer.FOG_VOLUME_SHAPE_WORLD; fog.material = fog_m; add_child(fog); _h.resize(_w * _d); _h.fill(-1000.0)
	rays_m.shader = load("res://world/rays.gdshader"); rays_m.render_priority = -100; rays_m.set_shader_parameter("sun_dir", WorldMood.ECLIPSE); var q := QuadMesh.new(); q.size = Vector2.ONE; rays.mesh = q; rays.layers = 1 << 11; rays.material_override = rays_m; rays.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; rays.custom_aabb = AABB(Vector3.ONE * -5000.0, Vector3.ONE * 10000.0); rays.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; add_child(rays)
	var cl := CanvasLayer.new(); cl.layer = -1; film_m.shader = load("res://world/film.gdshader"); film.material = film_m; film.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); film.mouse_filter = Control.MOUSE_FILTER_IGNORE; cl.add_child(film); add_child(cl)
## Vertices of the terrain, called for each tile while the level is built; then settle() turns them into the map.
func ground(v: PackedVector3Array) -> void:
	for p in v:
		var x := int((p.x - RECT.position.x) / RECT.size.x * _w); var z := int((p.z - RECT.position.y) / RECT.size.y * _d)
		if x >= 0 and z >= 0 and x < _w and z < _d: _h[z * _w + x] = maxf(_h[z * _w + x], p.y)
func floor_at(r: Rect2, y: float) -> void: ## halls whose floor is not terrain
	for z in _d: for x in _w: if r.has_point(RECT.position + Vector2((x + 0.5) / _w, (z + 0.5) / _d) * RECT.size): _h[z * _w + x] = y
func settle() -> void:
	for k in 24: # spread the known heights into the holes
		var n := _h.duplicate(); var holes := 0
		for z in _d: for x in _w:
			if _h[z * _w + x] > -999.0: continue
			var s := 0.0; var c := 0
			for o: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var a := x + o.x; var b := z + o.y
				if a >= 0 and b >= 0 and a < _w and b < _d and _h[b * _w + a] > -999.0: s += _h[b * _w + a]; c += 1
			if c: n[z * _w + x] = s / c
			else: holes += 1
		_h = n
		if holes == 0: break
	for i in _h.size(): if _h[i] < -999.0: _h[i] = 0.0
	fog_m.set_shader_parameter("ground", ImageTexture.create_from_image(Image.create_from_data(_w, _d, false, Image.FORMAT_RF, _h.to_byte_array()))); fog_m.set_shader_parameter("rect", Vector4(RECT.position.x, RECT.position.y, RECT.size.x, RECT.size.y)); _h.clear()
func _process(_d: float) -> void: rays_m.set_shader_parameter("frame", float(Engine.get_process_frames() % 1024))
func apply(c: Dictionary) -> void:
	for q: Array in [["tint", c.mist], ["glow", c.mist_c], ["glow_e", c.mist_e], ["creep", c.creep], ["creep_h", c.creep_h], ["air", c.air], ["air_h", c.air_h], ["ravine", c.ravine]]: fog_m.set_shader_parameter(q[0], q[1])
	for q: Array in [["corona_c", c.cor], ["cold_c", c.cold], ["corona", c.cor_e], ["burn", c.burn], ["power", c.rays]]: rays_m.set_shader_parameter(q[0], q[1])
	film_m.set_shader_parameter("vignette", c.vig); film_m.set_shader_parameter("grain", c.grain)
