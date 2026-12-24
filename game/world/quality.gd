class_name WorldQuality extends Node
## Settings.v.quality (0 low, 1 medium, 2 high, 3 ultra) and Settings.v.render_scale turned into renderer switches (sharp: 0 = sharpest, 2 = off). FSR 2 does the anti-aliasing at every level;
## the inner picture has a budget in megapixels, so that High costs about the same on 1080p, 1440p and an ultrawide display.
const L := [
	{"mp": 0.95, "min": 0.50, "atlas": 2048, "filter": 1, "blend": false, "far": 70.0, "pos": 1024, "fog": Vector2i(64, 64), "ssao": false, "ssil": false, "rays": 14, "lod": 3.0, "grass": 0.55, "mirror": 0.25, "fires": 0, "sharp": 0.6},
	{"mp": 1.45, "min": 0.55, "atlas": 4096, "filter": 2, "blend": false, "far": 90.0, "pos": 2048, "fog": Vector2i(96, 96), "ssao": true, "ssil": false, "rays": 22, "lod": 1.5, "grass": 0.8, "mirror": 0.4, "fires": 2, "sharp": 0.8},
	{"mp": 3.30, "min": 0.58, "atlas": 4096, "filter": 3, "blend": false, "far": 120.0, "pos": 4096, "fog": Vector2i(128, 128), "ssao": true, "ssil": true, "rays": 32, "lod": 1.0, "grass": 1.0, "mirror": 0.5, "fires": 4, "sharp": 1.0},
	{"mp": 4.40, "min": 0.67, "atlas": 6144, "filter": 4, "blend": true, "far": 140.0, "pos": 8192, "fog": Vector2i(160, 128), "ssao": true, "ssil": true, "rays": 48, "lod": 0.7, "grass": 1.4, "mirror": 0.7, "fires": 8, "sharp": 1.3},
]
signal changed(level: Dictionary)
var foliage: Array = []                        ## [node, range at High]
var lamps: Array[OmniLight3D] = []             ## fires: the few next to the lens throw shadows
var _tick := 0.0; var _lit: Array[OmniLight3D] = []
var mood: WorldMood; var level := 2; var now: Dictionary = L[2]; var _want := 1.0; var _size := Vector2i.ZERO; var _last := -1
func _ready() -> void: process_mode = PROCESS_MODE_ALWAYS; Settings.changed.connect(apply); apply()
func apply() -> void:
	level = clampi(int(Settings.v.get("quality", 2)), 0, 3); now = L[level]; var vp := get_viewport(); _size = Vector2i.ZERO; _process(0.0)
	if level == _last: return
	_last = level; var q := now; var RS := RenderingServer; vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2; vp.fsr_sharpness = q.sharp; vp.msaa_3d = Viewport.MSAA_DISABLED; vp.use_taa = false; vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED; vp.use_debanding = true; vp.mesh_lod_threshold = q.lod; vp.positional_shadow_atlas_size = q.pos
	RS.directional_shadow_atlas_set_size(q.atlas, true); RS.directional_soft_shadow_filter_set_quality(q.filter); RS.positional_soft_shadow_filter_set_quality(mini(q.filter, 3)); RS.environment_set_volumetric_fog_volume_size(q.fog.x, q.fog.y)
	RS.environment_set_ssao_quality([0, 1, 2, 3][level], true, 0.5, 2, 45.0, 160.0); RS.environment_set_ssil_quality([0, 1, 1, 1][level], true, 0.5, 4, 35.0, 90.0)
	mood.env.ssao_enabled = q.ssao; mood.env.ssil_enabled = q.ssil; mood.sun.directional_shadow_max_distance = q.far; mood.sun.directional_shadow_blend_splits = q.blend; mood.sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS if level == 0 else DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; mood.air.rays_m.set_shader_parameter("steps", q.rays); settle(); changed.emit(now)
func settle() -> void: ## after the level was built and after every change of the level
	for f: Array in foliage: (f[0] as GeometryInstance3D).visibility_range_end = float(f[1]) * float(now.grass)
func _shade(d: float) -> void: # shadows of the nearest fires, faded in and out so that nobody sees the hand-over
	_tick -= d; var c := get_viewport().get_camera_3d()
	if _tick <= 0.0 and c:
		_tick = 0.2; var o := c.global_position - c.global_basis.z * 4.0; var r: Array = []
		for l in lamps: if is_instance_valid(l) and l.is_visible_in_tree(): var L := l.global_position.distance_to(o) - (2.5 if l in _lit else 0.0); if L < 24.0: r.append([L, l])
		r.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0]); _lit.clear()
		for i in mini(r.size(), int(now.fires)): _lit.append(r[i][1])
	for l in lamps:
		if not is_instance_valid(l): continue
		var on := l in _lit
		if not on and not l.shadow_enabled: continue
		if on and not l.shadow_enabled: l.shadow_enabled = true; l.shadow_opacity = 0.0; l.shadow_bias = 0.06; l.shadow_normal_bias = 1.5; l.shadow_blur = 1.6; l.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
		l.shadow_opacity = move_toward(l.shadow_opacity, 0.88 if on else 0.0, d * 2.0)
		if not on and l.shadow_opacity <= 0.0: l.shadow_enabled = false
func _process(d: float) -> void: # the interface writes the plain render scale into the viewport, a window may change its size: keep the budget
	var vp := get_viewport(); var s := Vector2i((vp as Window).size if vp is Window else Vector2i(vp.get_visible_rect().size))
	if s != _size: _size = s; _want = clampf(sqrt(float(now.mp) * 1.0e6 / maxf(1.0, float(s.x) * s.y)), now.min, 1.0) * clampf(float(Settings.v.get("render_scale", 1.0)), 0.5, 1.5); _want = clampf(_want, 0.4, 1.0)
	if absf(vp.scaling_3d_scale - _want) > 0.002: vp.scaling_3d_scale = _want
	_shade(d)
