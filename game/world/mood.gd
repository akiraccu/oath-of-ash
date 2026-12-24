class_name WorldMood extends Node3D
## Light, air, sky and grade of the level as one table of numbers: BASE is the night of the eclipse, T holds what each place changes. to(name, seconds) blends from whatever is on screen.
##   sun sun_e sun_s    the key: cold light of the corona, a back light on the whole way to the altar; sun_s: size of its glints on steel and wet stone (1 burns out)
##   fill fill_e        weak light from the front, gives backs a shape          foe_e   soft light over the lens' shoulder that only foes and the seraph receive (render layer 15): a shape against black walls
##   amb amb_e amb_sky  ambient colour, energy, share taken from the sky picture                                sky_e         brightness of the sky picture
##   fog fog_d aerial   distance haze: colour, density, share of the sky colour behind it                       fog_y fog_yd  height fog of the abyss
##   creep creep_h      mist crawling over the ground: density, height      air air_h  thin air      ravine  filled abyss      mist  colour      mist_c mist_e  own light of the mist
##   vol_sun aniso      how much key light the air catches, how much of it goes forward                         rays          shafts round the disc on the picture
##   hor zen cor cold   sky: horizon, zenith, light near the disc, light on far cloud edges                      cor_e ring burn cover stars
##   ash ember          falling ash      expo glow con sat lo mi hi   picture: exposure, bloom, contrast, saturation, tint of shadows / middle / lights      vig grain
const BASE := {
	"sun": Color(0.80, 0.885, 1.0), "sun_e": 2.6, "sun_s": 0.55, "foe_e": 0.30, "fill": Color(0.46, 0.55, 0.74), "fill_e": 0.22, "amb": Color(0.36, 0.45, 0.58), "amb_e": 0.50, "amb_sky": 0.35, "sky_e": 1.0,
	"fog": Color(0.105, 0.130, 0.168), "fog_d": 0.0042, "aerial": 0.25, "fog_y": -9.0, "fog_yd": 0.030,
	"creep": 0.045, "creep_h": 0.8, "air": 0.0018, "air_h": 9.0, "ravine": 0.09, "mist": Color(0.84, 0.90, 0.94), "mist_c": Color(0.42, 0.52, 0.62), "mist_e": 0.010, "vol_sun": 0.60, "aniso": 0.35, "rays": 0.55,
	"hor": Color(0.215, 0.265, 0.330), "zen": Color(0.040, 0.060, 0.105), "cor": Color(1.0, 0.80, 0.56), "cold": Color(0.58, 0.70, 0.90), "cor_e": 1.0, "ring": 1.0, "burn": 0.0, "cover": 0.55, "stars": 0.7,
	"ash": 0.55, "ember": 0.08, "expo": 1.0, "glow": 0.42, "con": 1.06, "sat": 1.0, "lo": Vector3(0.000, 0.004, 0.012), "mi": Vector3(-0.004, 0.0, 0.004), "hi": Vector3(0.010, 0.002, -0.012), "vig": 0.34, "grain": 0.045,
}
const T := {
	"title": {"creep": 0.018, "creep_h": 0.7, "air": 0.0005, "fog_d": 0.0030, "con": 1.12, "rays": 0.75},
	"hill": {"creep": 0.038, "air": 0.0009, "fog_d": 0.0036, "con": 1.09},
	"bridge": {"foe_e": 0.50, "amb_e": 1.10, "fill_e": 0.50, "creep": 0.03, "air": 0.0022, "ravine": 0.11, "cor_e": 1.1},
	"rampart": {"foe_e": 0.50, "creep": 0.05, "creep_h": 0.55, "air": 0.0055, "air_h": 18.0, "ravine": 0.17, "mist_e": 0.7, "fog": Color(0.165, 0.212, 0.275), "fog_d": 0.0135, "aerial": 0.15, "sun_e": 2.4, "fill_e": 0.10, "amb_e": 0.44, "hor": Color(0.275, 0.340, 0.425), "ash": 0.9, "ember": 0.12, "con": 1.12},
	"ward": {"foe_e": 0.40, "creep": 0.06, "creep_h": 1.0, "air": 0.0026, "amb_e": 0.92, "fill_e": 0.42},
	"steps": {"foe_e": 0.95, "creep": 0.04, "air": 0.0026, "amb_e": 0.86, "fill_e": 0.46, "ash": 0.7},
	"nave": {"creep": 0.03, "air": 0.0010, "rays": 0.34, "amb_e": 0.44},
	"arena1": {"foe_e": 0.48, "creep": 0.028, "air": 0.0010, "fog_d": 0.0030, "rays": 0.34, "sun_e": 2.8, "fill_e": 0.50, "amb_e": 1.05, "ash": 0.5, "ember": 0.12},
	"arena2": {"burn": 1.0, "sun": Color(1.0, 0.58, 0.34), "sun_e": 1.7, "fill": Color(0.42, 0.52, 0.74), "fill_e": 0.70, "amb": Color(0.42, 0.39, 0.44), "amb_e": 1.20, "amb_sky": 0.25, "fog": Color(0.060, 0.034, 0.036), "fog_d": 0.0050, "creep": 0.05, "air": 0.0016, "mist": Color(0.90, 0.72, 0.64), "mist_c": Color(0.7, 0.26, 0.15), "mist_e": 0.006, "vol_sun": 0.32,
		"hor": Color(0.10, 0.04, 0.036), "zen": Color(0.016, 0.012, 0.018), "cor": Color(1.0, 0.46, 0.20), "cold": Color(0.9, 0.30, 0.14), "cor_e": 1.0, "glow": 0.32, "cover": 0.66, "stars": 0.0, "ash": 0.85, "ember": 0.55, "con": 1.10, "sat": 1.0, "lo": Vector3(0.014, 0.007, 0.010), "mi": Vector3(0.004, -0.002, -0.002), "hi": Vector3(0.010, 0.0, -0.010), "rays": 0.35},
	"ending": {"creep": 0.02, "air": 0.0008, "vol_sun": 0.28, "rays": 0.3, "sun": Color(1.0, 0.84, 0.62), "sun_e": 2.4, "fill": Color(0.60, 0.70, 0.90), "fill_e": 0.45, "amb": Color(0.62, 0.64, 0.70), "amb_e": 0.85, "fog": Color(0.36, 0.325, 0.315), "hor": Color(0.62, 0.51, 0.42), "zen": Color(0.16, 0.23, 0.36), "cor": Color(1.0, 0.84, 0.62), "cold": Color(0.95, 0.72, 0.60), "cover": 0.42, "stars": 0.0, "ash": 0.22, "ember": 0.0, "mist": Color(1.0, 0.94, 0.88), "mist_c": Color(0.7, 0.6, 0.55), "mist_e": 0.02, "lo": Vector3(0.010, 0.006, 0.010), "vig": 0.22},
}
const ECLIPSE := Vector3(0.0, 0.3173, -0.9483) ## 18.5 degrees: over the gable from the bridge, behind the rose window at the foot of the ward stairs, behind the angel from the nave door
const KEY_SIDE := -16.0 ## the key stands a little beside the disc: still back light, but the forms turn
var sea: MistSea ## the mist under the rampart, takes its colours from the same table
var env := Environment.new(); var we := WorldEnvironment.new(); var sun := DirectionalLight3D.new(); var fill := DirectionalLight3D.new(); var foe := DirectionalLight3D.new(); var _tagged: Node; var sky_mat := ShaderMaterial.new(); var far_mat := ShaderMaterial.new(); var attr := CameraAttributesPractical.new(); var air: WorldAir; var quality: WorldQuality
var cur := {}; var now := ""; var _from := {}; var _to := {}; var _k := 1.0; var _d := 0.0; var _ash := Vector2(-1, -1); var _grade := Gradient.new(); var _grade_t := GradientTexture1D.new(); var _g_last := []
func _init() -> void:
	name = "Mood"; sky_mat.shader = load("res://world/sky.gdshader"); sky_mat.set_shader_parameter("noise", load("res://tex/noise_rgba.png")); sky_mat.set_shader_parameter("clouds", load("res://world/clouds.png")); far_mat.shader = load("res://world/far.gdshader")
	for m: ShaderMaterial in [sky_mat, far_mat]: m.set_shader_parameter("sun_dir", ECLIPSE)
	var s := Sky.new(); s.sky_material = sky_mat; s.radiance_size = Sky.RADIANCE_SIZE_128; s.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	var e := env; e.background_mode = Environment.BG_SKY; e.sky = s; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY; e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.ssao_enabled = true; e.ssao_radius = 1.6; e.ssao_intensity = 2.4; e.ssao_power = 1.6; e.ssao_light_affect = 0.12; e.ssao_ao_channel_affect = 0.4; e.ssil_radius = 6.0; e.ssil_intensity = 1.0
	e.glow_enabled = true; e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN; e.glow_hdr_threshold = 1.15; e.glow_bloom = 0.0; e.glow_hdr_scale = 1.6; e.glow_hdr_luminance_cap = 6.0
	for i in 7: e.set_glow_level(i, [0.0, 0.9, 0.8, 0.45, 0.16, 0.05, 0.0][i])
	e.fog_enabled = true; e.fog_mode = Environment.FOG_MODE_EXPONENTIAL; e.fog_sky_affect = 0.0; e.volumetric_fog_enabled = true; e.volumetric_fog_density = 0.0; e.volumetric_fog_length = 96.0; e.volumetric_fog_detail_spread = 2.2; e.volumetric_fog_ambient_inject = 0.35; e.volumetric_fog_sky_affect = 0.7; e.volumetric_fog_temporal_reprojection_amount = 0.93
	e.adjustment_enabled = true; _grade_t.gradient = _grade; _grade_t.use_hdr = true; _grade_t.width = 256; e.adjustment_color_correction = _grade_t; we.environment = e; we.camera_attributes = attr; add_child(we)
	sun.shadow_enabled = true; sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; sun.directional_shadow_max_distance = 120.0; sun.directional_shadow_split_1 = 0.06; sun.directional_shadow_split_2 = 0.18; sun.directional_shadow_split_3 = 0.45; sun.directional_shadow_blend_splits = true; sun.directional_shadow_pancake_size = 150.0
	sun.shadow_bias = 0.05; sun.shadow_normal_bias = 1.4; sun.light_angular_distance = 0.4; sun.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; add_child(sun)
	fill.shadow_enabled = false; fill.light_specular = 0.3; fill.light_volumetric_fog_energy = 0.0; fill.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; add_child(fill)
	foe.shadow_enabled = false; foe.light_color = Color(0.62, 0.74, 0.95); foe.light_specular = 0.6; foe.light_volumetric_fog_energy = 0.0; foe.sky_mode = DirectionalLight3D.SKY_MODE_LIGHT_ONLY; foe.light_cull_mask = FOE; add_child(foe)
	sun.basis = Basis.looking_at(-(ECLIPSE.rotated(Vector3.UP, deg_to_rad(KEY_SIDE)) + Vector3.UP * 0.10).normalized()); fill.basis = Basis.looking_at(Vector3(0.45, -0.75, -0.62).normalized())
	air = WorldAir.new(); add_child(air); quality = WorldQuality.new(); quality.mood = self; add_child(quality)
	cur = table("title"); apply(cur)
const FOE := 1 << 14 ## the layer of Enemy.RIM
func _lead_foe_light() -> void: # it stands beside the lens, wherever that looks
	var c := get_viewport().get_camera_3d()
	if c: foe.global_basis = Basis.looking_at((-c.global_basis.z - c.global_basis.x * 0.55 - Vector3.UP * 0.55).normalized())
	if Game.boss != _tagged:
		_tagged = Game.boss
		if is_instance_valid(_tagged): for q: Node in _tagged.find_children("*", "MeshInstance3D", true, false): (q as MeshInstance3D).layers |= FOE
static func table(n: String) -> Dictionary: var d := BASE.duplicate(); d.merge(T.get(n, {}), true); return d
func to(n: String, t := 2.0) -> void:
	if not T.has(n): push_warning("no mood " + n); return
	now = n; _from = cur.duplicate(); _to = table(n); _k = 0.0; _d = t
	if t <= 0.0: _k = 1.0; cur = _to.duplicate(); apply(cur)
func _process(d: float) -> void:
	_lead_foe_light()
	if _k >= 1.0: return
	_k = minf(1.0, _k + d / maxf(_d, 0.01)); var s := _k * _k * (3.0 - 2.0 * _k)
	for q: String in _to: cur[q] = lerp(_from[q], _to[q], s)
	apply(cur)
const SKY := {"horizon": "hor", "zenith": "zen", "corona_c": "cor", "cold_c": "cold", "corona": "cor_e", "burn": "burn", "cover": "cover", "stars": "stars", "sky_e": "sky_e", "ring": "ring"}
func apply(c: Dictionary) -> void:
	var e := env; sun.light_color = c.sun; sun.light_energy = c.sun_e; sun.light_specular = c.sun_s; foe.light_energy = c.foe_e; foe.visible = c.foe_e > 0.0; sun.light_volumetric_fog_energy = c.vol_sun; fill.light_color = c.fill; fill.light_energy = c.fill_e; e.ambient_light_color = c.amb; e.ambient_light_energy = c.amb_e; e.ambient_light_sky_contribution = c.amb_sky
	e.fog_light_color = c.fog; e.fog_density = c.fog_d; e.fog_height = c.fog_y; e.fog_height_density = c.fog_yd; e.fog_aerial_perspective = c.aerial; e.volumetric_fog_anisotropy = c.aniso
	e.glow_intensity = c.glow; e.adjustment_contrast = c.con; e.adjustment_saturation = c.sat; attr.exposure_multiplier = c.expo
	for q: String in SKY: sky_mat.set_shader_parameter(q, c[SKY[q]]); far_mat.set_shader_parameter(q, c[SKY[q]])
	if sea: for m in sea.mats: for q: String in SKY: m.set_shader_parameter(q, c[SKY[q]])
	var g := [c.lo, c.mi, c.hi]
	if g != _g_last: # the colour script: a curve per channel, soft toe
		_g_last = g; var o := PackedFloat32Array(); var k := PackedColorArray()
		for i in 17: var x := i / 16.0; var v: Vector3 = Vector3.ONE * x + (c.lo as Vector3) * pow(1.0 - x, 4.0) + (c.mi as Vector3) * 4.0 * x * (1.0 - x) + (c.hi as Vector3) * x * x; o.append(x); k.append(Color(maxf(v.x, 0.0), maxf(v.y, 0.0), maxf(v.z, 0.0)))
		_grade.offsets = o; _grade.colors = k
	air.apply(c)
	var a := Vector2(c.ash, c.ember)
	if is_inside_tree() and a.distance_to(_ash) > 0.04: _ash = a; Vfx.ash_fall(a.x, a.y)
