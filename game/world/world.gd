class_name World extends Node3D
## The level (contract: docs/CODE.md, details: docs/WORLD.md). Data come from layout.json + world.bin, both written by pipeline/world_build.py with fixed seeds; this script turns them
## into meshes, colliders, lights and gameplay objects in small slices, so that the loading screen keeps moving. Wait for `built` (or `if not w.ready_: await w.built`).
signal built
signal area(id: StringName)                    ## hill flame1 bridge rampart ward steps nave arena: the player has entered
signal kindled(id: String)                     ## an Oathflame was lit for the first time
signal fog_entered                             ## the player has touched the fog gate, he walks through it by himself for 2.4 s
signal fog_passed                              ## he stands inside the arena and the fog is closed behind him: start the boss scene now
signal talked(line: int)                       ## Oldren has spoken his line 1..5
var spawn := Transform3D(); var checkpoints := {}; var mark := {}; var arena_radius := 21.0; var arena_center := Vector3.ZERO; var progress := 0.0; var ready_ := false
var mood: WorldMood; var fog_gate: FogGate; var gate: ShortcutGate; var flames := {}; var oldren: Oldren; var water: BlackWater; var pickups := {}; var stain: Node3D; var enemies: Array[Enemy] = []
var angel: Array[MeshInstance3D] = []           ## the stone angel behind the altar: hidden while a lens would grow her wings on the seraph's back
var with_foes := true                          ## false: no enemies are spawned (tests)
var auto_area := true                          ## false: the director drives moods, ambience, music and titles himself through `area`
var D: Dictionary; var _bin: PackedByteArray; var _tpl := {}; var _shp := {}; var _mats := {}; var _slice := 0; var _ring: Node; var _fires := {}; var _here := &""; var _seen := {}; var _solid: Node3D; var _look: Node3D; var stats := {}
const TITLES := {"hill": ["名もなき墓の丘", "Hillside of Unmarked Graves"], "bridge": ["誓願の橋", "Bridge of Vows"], "ward": ["沈める外郭", "Sunken Ward"], "steps": ["大聖堂の階", "Cathedral Steps"], "arena": ["イルヴァレスの身廊", "Nave of Ilvareth"]}
const MOODS := {"hill": "hill", "flame1": "hill", "bridge": "bridge", "rampart": "rampart", "ward": "ward", "steps": "steps", "nave": "nave", "arena": "arena1"}
const AMB := {"hill": {"wind_night": -2.0}, "flame1": {"wind_night": -7.0, "ember_crackle": -6.0}, "bridge": {"ravine_wind": -2.0, "wind_night": -10.0}, "rampart": {"ravine_wind": -4.0, "wind_night": -6.0}, "ward": {"wind_night": -9.0, "water_drip": -4.0}, "steps": {"wind_night": -6.0, "cathedral_hum": -8.0}, "nave": {"cathedral_hum": -2.0, "water_drip": -6.0}, "arena": {"cathedral_hum": -3.0, "wind_night": -12.0}}
const FLAMES := {"candles": [Vector3(0.003, 0.33, 0), Vector3(0.123, 0.23, -0.05), Vector3(-0.107, 0.27, -0.07), Vector3(0.053, 0.16, 0.12), Vector3(-0.087, 0.12, 0.10)], "candle_stand": [Vector3(0.24, 1.459, 0), Vector3(0.12, 1.44, -0.208), Vector3(-0.12, 1.434, -0.208), Vector3(-0.24, 1.488, 0), Vector3(-0.12, 1.386, 0.208), Vector3(0.12, 1.511, 0.208), Vector3(0, 1.501, 0)]}
const WOOD := ["cart", "coffin", "pew", "pew_b", "log_a", "pillory", "stump_a", "tree_hanged", "tree_gnarl_a", "tree_gnarl_b", "tree_gnarl_c", "tree_dead_a"]
func _ready() -> void:
	Game.world = self; Events.ash_dropped.connect(_on_ash); Events.world_reset.connect(_on_reset); Events.boss_defeated.connect(func(_b: Node) -> void: Game.set_flag("boss_dead"); fire_ring(false); fog_gate.open_for_good()); build()

# ---------- construction ----------
func build() -> void:
	var t0 := Time.get_ticks_msec(); var j: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://world/layout.json")); D = j; _bin = FileAccess.get_file_as_bytes("res://world/world.bin")
	_old_candles()
	mood = WorldMood.new(); add_child(mood); mood.sea = MistSea.new(); add_child(mood.sea); _solid = Node3D.new(); _solid.name = "Solid"; add_child(_solid); _look = Node3D.new(); _look.name = "Look"; add_child(_look); _marks(); _slice = Time.get_ticks_msec()
	# every piece once, on the loader threads
	var names := {"gate_iron": 1, "portcullis": 1, "oathflame": 1, "stones_s": 1, "grass_a": 1, "grass_b": 1, "grass_c": 1, "grass_d": 1}
	for p: Dictionary in D.pieces: names[p.n] = 1
	var load_ := SafeLoad.new(); for n: String in names: load_.want("res://env/%s.glb" % n)
	while not load_.done():
		for q: Array in load_.step(): _tpl[String(q[0]).get_file().get_basename()] = _template(q[1]); await _breathe()
		progress = 0.55 * load_.share(); await get_tree().process_frame
	stats["load_ms"] = Time.get_ticks_msec() - t0
	for i in D.geo.size(): _geo(D.geo[i]); await _breathe()
	mood.air.floor_at(Rect2(-23, -161, 46, 52), 8.0); mood.air.settle(); await _breathe()
	stats["geo_ms"] = Time.get_ticks_msec() - t0; progress = 0.65; await _colliders(); progress = 0.72; stats["col_ms"] = Time.get_ticks_msec() - t0
	for i in D.pieces.size():
		_piece(D.pieces[i])
		if i % 16 == 0: progress = 0.72 + 0.16 * i / D.pieces.size(); await _breathe()
	stats["pieces_ms"] = Time.get_ticks_msec() - t0
	for m: Dictionary in D.mm: _multi(m)
	await _breathe(); _lights(); progress = 0.90; await _breathe(); await _gameplay(); progress = 0.97; stats["game_ms"] = Time.get_ticks_msec() - t0; await _spawns()
	_bin = PackedByteArray(); _shp.clear(); mood.quality.settle(); stats["build_ms"] = Time.get_ticks_msec() - t0; progress = 1.0; ready_ = true
	if Game.progress.lost_ash > 0 and Game.progress.lost_pos != null: _on_ash(Vector3(Game.progress.lost_pos[0], Game.progress.lost_pos[1], Game.progress.lost_pos[2]))
	built.emit()
func _breathe() -> void:
	if Time.get_ticks_msec() - _slice > 24: await get_tree().process_frame; _slice = Time.get_ticks_msec()
func _template(ps: PackedScene) -> Dictionary: var r := ps.instantiate(); var t := {"m": [], "c": []}; _walk(r, Transform3D(), t); r.free(); return t
func _walk(n: Node, x: Transform3D, t: Dictionary) -> void:
	if n is Node3D: x = x * (n as Node3D).transform
	if n is MeshInstance3D: t.m.append([(n as MeshInstance3D).mesh, x, String(n.name)])
	elif n is CollisionShape3D: t.c.append([(n as CollisionShape3D).shape, x])
	for k in n.get_children(): _walk(k, x, t)
func f32(r: Array) -> PackedFloat32Array: return _bin.slice(int(r[0]), int(r[0]) + int(r[1])).to_float32_array()
func v3(r: Array) -> PackedVector3Array: return _bin.slice(int(r[0]), int(r[0]) + int(r[1])).to_vector3_array()
func material(n: String) -> Material:
	if _mats.has(n): return _mats[n]
	var m: Material
	if n == "terrain":
		var s := ShaderMaterial.new(); s.shader = load("res://world/terrain.gdshader"); s.set_shader_parameter("macro_tex", load("res://tex/macro.jpg"))
		for k: String in ["soil", "ash", "cobble", "mud", "flag", "cliff"]:
			for q: String in ["d", "n", "h"]: if k != "cliff" or q != "h": s.set_shader_parameter("%s_%s" % [k, q], load("res://tex/%s_%s.jpg" % [k, q]))
		m = s
	elif n == "far": m = mood.far_mat
	elif n == "grass": var s := ShaderMaterial.new(); s.shader = load("res://world/grass.gdshader"); s.set_shader_parameter("noise_tex", load("res://tex/noise_rgba.png")); m = s
	elif n == "cliff_shut":
		var o: ShaderMaterial = load("res://env/mat/cliff_d.tres"); var s := o.duplicate() as ShaderMaterial; var c := Shader.new(); c.code = o.shader.code.replace("cull_back", "cull_disabled").replace("	NORMAL = normalize(mix(n, geo, a * 0.55));", "	if (!FRONT_FACING) { alb *= 0.9; }\n	NORMAL = normalize(mix(n, geo, a * 0.55));"); s.shader = c; m = s
	elif n == "bark_great":
		var s := ShaderMaterial.new(); s.shader = load("res://world/bark.gdshader"); m = s
		for q: Array in [["albedo_tex", "bark_d.jpg"], ["normal_tex", "bark_n.jpg"], ["orm_tex", "bark_orm.jpg"], ["macro_tex", "macro.jpg"], ["ash_tex", "ash_mask.jpg"], ["noise", "noise_rgba.png"]]: s.set_shader_parameter(q[0], load("res://tex/" + q[1]))
	elif n == "window":
		var s := ShaderMaterial.new(); s.shader = load("res://world/window.gdshader"); s.set_shader_parameter("noise", load("res://tex/noise_rgba.png")); var o: ShaderMaterial = load("res://env/mat/glass.tres")
		for q: String in ["albedo_tex", "normal_tex", "orm_tex"]: s.set_shader_parameter(q, o.get_shader_parameter(q))
		m = s
	else: m = load("res://env/mat/%s.tres" % n)
	_mats[n] = m; return m
func _geo(g: Dictionary) -> void:
	var a := []; a.resize(Mesh.ARRAY_MAX); a[Mesh.ARRAY_VERTEX] = v3(g.v); a[Mesh.ARRAY_NORMAL] = v3(g.n); a[Mesh.ARRAY_COLOR] = _bin.slice(int(g.c[0]), int(g.c[0]) + int(g.c[1])).to_color_array(); a[Mesh.ARRAY_INDEX] = _bin.slice(int(g.i[0]), int(g.i[0]) + int(g.i[1])).to_int32_array()
	if g.has("u"): a[Mesh.ARRAY_TEX_UV] = _bin.slice(int(g.u[0]), int(g.u[0]) + int(g.u[1])).to_vector2_array(); a[Mesh.ARRAY_TANGENT] = f32(g.t)
	if g.mat == "terrain": mood.air.ground(a[Mesh.ARRAY_VERTEX])
	var m := ArrayMesh.new(); m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a); m.surface_set_material(0, material(g.mat)); var n := MeshInstance3D.new(); n.mesh = m; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if g.sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _look.add_child(n)
func _body(layer: int, surf: String) -> StaticBody3D: var b := StaticBody3D.new(); b.collision_layer = layer; b.collision_mask = 0; b.set_meta("surface", StringName(surf)); return b
func _add(b: StaticBody3D, s: Shape3D, x := Transform3D()) -> void: var o := b.create_shape_owner(b); b.shape_owner_set_transform(o, x); b.shape_owner_add_shape(o, s)
func _hull(p: PackedVector3Array) -> ConvexPolygonShape3D:
	var s := ConvexPolygonShape3D.new(); var q := PackedVector3Array() # centimetre grid, no near duplicates: the hull builder of Jolt trips over them
	for v in p:
		var w := v.snapped(Vector3.ONE * 0.01); var dup := false
		for u in q: if u.distance_squared_to(w) < 0.0036: dup = true; break
		if not dup or p.size() < 14: q.append(w)
	s.points = q; return s
func _colliders() -> void:
	for c: Dictionary in D.col: var s := ConcavePolygonShape3D.new(); s.set_faces(v3(c.f)); var b := _body(1, c.m); _add(b, s); _solid.add_child(b); await _breathe()
	var by := {}
	for q: Dictionary in D.boxes:
		var k := "%d%s" % [int(q.l), q.m]
		if not by.has(k): by[k] = _body(int(q.l), q.m)
		var s := BoxShape3D.new(); s.size = Vector3(q.s[0], q.s[1], q.s[2]); _add(by[k], s, Transform3D(Basis(Vector3.UP, deg_to_rad(q.r)), Vector3(q.c[0], q.c[1], q.c[2])))
	for q: Dictionary in D.ramps:
		var k := "%d%s" % [int(q.l), q.get("m", "stone")]
		if not by.has(k): by[k] = _body(int(q.l), q.get("m", "stone"))
		var p := PackedVector3Array()
		for x: float in q.x: for i in 2: p.append(Vector3(x, q.b, q.z[i])); p.append(Vector3(x, q.y[i], q.z[i]))
		_add(by[k], _hull(p))
	var w := _body(4, "stone"); by["walls"] = w; w.set_meta("invisible", true)
	for q: Dictionary in D.walls:
		var pts: Array = q.get("p", []); var y0: float = q.y[0]; var y1: float = q.y[1]
		if q.has("ring"):
			for i in 49: var a := lerpf(0.155, TAU - 0.155, i / 48.0); pts.append([q.ring[0] + sin(a) * q.ring[2], q.ring[1] + cos(a) * q.ring[2]])
		for i in pts.size() - 1:
			var a := Vector3(pts[i][0], 0, pts[i][1]); var b := Vector3(pts[i + 1][0], 0, pts[i + 1][1]); var L := a.distance_to(b); var s := BoxShape3D.new(); s.size = Vector3(0.3, y1 - y0, L + 0.25)
			_add(w, s, Transform3D(Basis.looking_at((b - a) / L), (a + b) * 0.5 + Vector3.UP * (y0 + y1) * 0.5))
	for b: Node in by.values(): _solid.add_child(b)
var _glass: Material = load("res://env/mat/glass.tres")
const PLUMB := ["brazier_stone", "post_lantern", "cross_a"]
const BOULDERS := ["rock_a", "rock_b", "rock_c", "rock_d"]
## One mesh node per part (Forward+ batches equal ones by itself) and one body per piece; scale is baked into the shapes, bodies stay rigid.
func _piece(p: Dictionary) -> void:
	var a: Array = p.t; var x := Transform3D(Vector3(a[0], a[1], a[2]), Vector3(a[3], a[4], a[5]), Vector3(a[6], a[7], a[8]), Vector3(a[9], a[10], a[11])); var t: Dictionary = _tpl[p.n]
	if p.n == "cliff_d" and x.origin.distance_squared_to(Vector3(12, -25, 17.2)) < 1.0: x.origin += Vector3(0, -1.9, 1.3) # its peaks came through the paving at the foot of the side stair
	if p.n == "tree_gnarl_b" and x.origin.distance_squared_to(Vector3(13, -4.1, 10.6)) < 1.0: x.origin += Vector3(-3.4, 0, 3.6) # its branches swept over the lens on the way to the side stair
	var look: Array[MeshInstance3D] = []
	for m: Array in t.m:
		var n := MeshInstance3D.new(); n.mesh = m[0]; n.transform = x * (m[1] as Transform3D); look.append(n)
		if p.has("s") or String(m[2]) == "glass": n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if String(p.n).begins_with("sky_"): n.material_override = material("far")
		elif x.origin.z < -90.0: # the cathedral: candles behind the glass, seen from outside
			for i in n.mesh.get_surface_count(): if n.mesh.surface_get_material(i) == _glass: n.set_surface_override_material(i, material("window"))
		if p.n == "st_angel": angel.append(n)
		if p.n == "cliff_d": n.material_override = material("cliff_shut"); n.lod_bias = 6.0 # an open shell: from the rampart one looked into its torn back
		if p.n == "tree_dead_a" and x.origin.z < 90.0: n.material_override = material("bark_great"); n.lod_bias = 2.5
		if p.has("v"): n.visibility_range_end = p.v; n.visibility_range_end_margin = 4.0
		_look.add_child(n)
	var layer := int(p.get("c", 1))
	if (layer == 4 or t.c.is_empty()) and not look.is_empty():
		if String(p.n).begins_with("banner"): for q in look: var sm := q.mesh.surface_get_material(0) as ShaderMaterial; if sm and sm.shader.code.contains("ALPHA_SCISSOR"): q.set_meta(&"cut", true) # cut-out cloth knows no half tones: only its shadow stays
		var bb := look[0].transform * look[0].mesh.get_aabb()
		for q in look: bb = bb.merge(q.transform * q.mesh.get_aabb())
		if String(p.n).begins_with("tree_"): _veil.append([look, x * Vector3(0, 1.6, 0), 0.5 * x.basis.get_scale().x * (2.1 if p.n == "tree_dead_a" and x.origin.z < 90.0 else 1.0), 2.6, 0.0]) # only the trunk counts; the great tree of the ward is two metres thick
		elif bb.size.y > 0.8 and maxf(bb.size.x, bb.size.z) < 3.4: _veil.append([look, bb.get_center(), maxf(bb.size.x, bb.size.z) * 0.5, bb.size.y * 0.5, 0.0])
	if layer == 0 or t.c.is_empty(): return
	var sc := x.basis.get_scale(); var key := "%s %.3f %.3f %.3f" % [p.n, sc.x, sc.y, sc.z]
	if not _shp.has(key): _shp[key] = t.c.map(func(c: Array) -> Shape3D: return _bake(c[0], Transform3D(Basis.from_scale(sc), Vector3.ZERO) * (c[1] as Transform3D)))
	if p.n in BOULDERS and not _shp.has(key + "+"): # their hollow tops could be climbed and not be left again
		_shp[key + "+"] = true
		for i in _shp[key].size(): if _shp[key][i] is ConcavePolygonShape3D: _shp[key][i] = _round((_shp[key][i] as ConcavePolygonShape3D).get_faces())
	if p.n in PLUMB and not _shp.has(key + "+"): # nothing to wedge a head under: overhanging bowls and arms reach down to the floor
		_shp[key + "+"] = true
		for i in _shp[key].size():
			var q: PackedVector3Array = (_shp[key][i] as ConvexPolygonShape3D).points; var n := q.size()
			for j in n: q.append(Vector3(q[j].x, 0.0, q[j].z))
			_shp[key][i] = _hull(q)
	var b := _body(layer, "wood" if p.n in WOOD else "stone"); b.transform = Transform3D(x.basis.orthonormalized(), x.origin)
	for s: Shape3D in _shp[key]: _add(b, s)
	if layer == 1 and (p.n in BOULDERS or String(p.n).begins_with("rubble_") or String(p.n).begins_with("rock_set_")): # a heap of stones does not stop the lens either: it passes and they turn to glass
		var bb := look[0].transform * look[0].mesh.get_aabb(); for q in look: bb = bb.merge(q.transform * q.mesh.get_aabb())
		if maxf(bb.size.x, bb.size.z) < 6.5 and bb.size.y < 4.0: stones.append(b.get_rid()); _veil.append([look, bb.get_center(), maxf(bb.size.x, bb.size.z) * 0.5, bb.size.y * 0.5, 0.0])
	_solid.add_child(b)
func _round(f: PackedVector3Array) -> ConvexPolygonShape3D: ## convex body from the outermost points in 60 directions
	var q := PackedVector3Array()
	for i in 60:
		var y := 1.0 - (i + 0.5) / 30.0; var r := sqrt(1.0 - y * y); var d := Vector3(cos(i * 2.39996) * r, y, sin(i * 2.39996) * r); var b := f[0]
		for v in f: if v.dot(d) > b.dot(d): b = v
		if q.find(b) < 0: q.append(b)
	return _hull(q)
func _bake(s: Shape3D, x: Transform3D) -> Shape3D:
	if s is ConvexPolygonShape3D: return s if x.is_equal_approx(Transform3D()) and (s as ConvexPolygonShape3D).points.size() < 20 else _hull(x * (s as ConvexPolygonShape3D).points)
	if s is ConcavePolygonShape3D: var c := ConcavePolygonShape3D.new(); c.set_faces(x * (s as ConcavePolygonShape3D).get_faces()); return c
	push_warning("unexpected shape " + s.get_class()); return s
var _tuft := {} ## 60 cm cells of the ground with grass in them: steps rustle there
func in_grass(p: Vector3) -> bool: return _tuft.has(Vector2i(floori(p.x / 0.6), floori(p.z / 0.6)))
func _multi(q: Dictionary) -> void:
	var n: String = q.mesh; var src: Mesh
	for m: Array in _tpl["stones_s" if n.begins_with("stone_") else n].m: if String(m[2]) == n: src = m[0]
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = src; mm.instance_count = int(q.k); var buf := f32(q.b); mm.buffer = buf; var i := MultiMeshInstance3D.new(); i.multimesh = mm; i.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if q.sh else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; i.visibility_range_end = float(q.far) + 12.0; i.visibility_range_end_margin = 5.0; _look.add_child(i)
	if n.begins_with("grass"): for k in mm.instance_count: var o := k * 12; _tuft[Vector2i(floori(buf[o + 3] / 0.6), floori(buf[o + 11] / 0.6))] = true
	if n.begins_with("grass"): i.material_override = material("grass"); mood.quality.foliage.append([i, i.visibility_range_end])
func _omni(p: Vector3, c: Color, e: float, r: float, fade: float) -> OmniLight3D: var l := OmniLight3D.new(); l.position = p; l.light_color = c; l.light_energy = e; l.omni_range = r; l.omni_attenuation = 1.3; l.light_specular = 0.5; l.light_volumetric_fog_energy = 0.4; l.distance_fade_enabled = true; l.distance_fade_begin = fade; l.distance_fade_length = 10.0; _look.add_child(l); return l
const FIRELIGHT := Color(1.0, 0.75, 0.41)
func _lights() -> void:
	for f: Array in D.fires:
		var small: bool = f[3] < 0.3; var n: Node3D = Vfx.fire(f[3], f[4] > 0, f[5] > 0); n.position = Vector3(f[0], f[1] - (0.0 if not small else 0.02), f[2]); add_child(n)
		if n.get("l") is OmniLight3D: (n.get("l") as OmniLight3D).light_color = FIRELIGHT; mood.quality.lamps.append(n.get("l")); var torch: bool = f[3] > 0.3 and f[3] < 0.55; n.set("l0", float(n.get("l0")) * (2.3 if torch else 1.5)); (n.get("l") as OmniLight3D).omni_range *= 1.5 if torch else 1.2 # yellower than the flame itself: red light over the blue ambient turns stone mauve
		if f.size() > 6: _fires[f[6]] = n
	var xf: Array[Transform3D] = []
	for c: Array in D.candles:
		var b := Transform3D(Basis(Vector3.UP, deg_to_rad(c[3])) * float(c[4]), Vector3(c[0], c[1], c[2])); var big: bool = c[6] == "candle_stand"
		for v: Vector3 in FLAMES[c[6]]: xf.append(Transform3D(Basis(), b * (v + Vector3.UP * 0.012)))
		if c[5] > 0: _omni(b * Vector3(0, 1.62 if big else 0.42, 0), Color(1.0, 0.73, 0.41), 0.95 if big else 0.65, 4.8 if big else 3.2, 34.0)
		else: _omni(b * Vector3(0, 1.62 if big else 0.36, 0), Color(1.0, 0.70, 0.38), 0.5 if big else 0.34, 3.4 if big else 1.7, 20.0)
	for p: Vector3 in [Vector3(-13.5, 13.0, -89.5), Vector3(13.5, 13.0, -89.5), Vector3(0, 21.0, -88.0)]: var l := _omni(p, Color(1.0, 0.66, 0.33), 1.5, 21.0, 90.0); l.omni_attenuation = 0.9; l.light_specular = 1.0 # what the windows of the front throw on the stairs
	var q := QuadMesh.new(); q.size = Vector2(0.030, 0.075); q.center_offset = Vector3(0, 0.035, 0); var mt := ShaderMaterial.new(); mt.shader = load("res://world/flame.gdshader"); q.material = mt
	var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = q; mm.instance_count = xf.size(); var rnd := RandomNumberGenerator.new(); rnd.seed = 5
	for i in xf.size(): mm.set_instance_transform(i, xf[i]); mm.set_instance_custom_data(i, Color(rnd.randf(), 0, 0, 0))
	var mi := MultiMeshInstance3D.new(); mi.multimesh = mm; mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; add_child(mi)

# ---------- gameplay objects ----------
func _xf(a: Array) -> Transform3D: return Transform3D(Basis(Vector3.UP, deg_to_rad(a[3])), Vector3(a[0], a[1], a[2]))
func _marks() -> void:
	for n: String in D.marks: mark[n] = _xf(D.marks[n])
	spawn = _xf(D.props.spawn); arena_center = Vector3(D.props.arena[0], D.props.arena[1], D.props.arena[2]); arena_radius = D.props.arena[3]; checkpoints = {"flame1": mark.flame1, "flame2": mark.flame2}
func piece_nodes(n: String) -> Array[MeshInstance3D]: ## fresh nodes of a kit piece, for things that move
	var r: Array[MeshInstance3D] = []
	for m: Array in _tpl[n].m: var i := MeshInstance3D.new(); i.mesh = m[0]; i.transform = m[1]; i.name = m[2]; r.append(i)
	return r
func shapes_of(n: String) -> Array: return _tpl[n].c
func _gameplay() -> void:
	var pc: Array = D.props.port; for m in piece_nodes("portcullis"): m.position = Vector3(pc[0], pc[1], pc[2]); add_child(m)
	for id: String in ["flame1", "flame2"]:
		var o := Oathflame.new(); o.id = id; o.world = self; o.seat = checkpoints[id]; o.transform = _xf(D.props[id]); add_child(o); flames[id] = o
	await _breathe()
	gate = ShortcutGate.new(); gate.world = self; gate.transform = _xf(D.props.gate); add_child(gate)
	fog_gate = FogGate.new(); fog_gate.world = self; fog_gate.transform = _xf(D.props.fog); add_child(fog_gate); await _breathe()
	oldren = Oldren.new(); oldren.world = self; oldren.transform = _xf(D.props.oldren); add_child(oldren); await _breathe()
	for q: Array in [["gs", "claymore", "Gravewarden Claymore"], ["kt", "katana", "Yugiri"]]:
		if Game.progress.weapons.has(q[0]): continue # taken on an earlier visit
		var p := WeaponPickup.new(); p.id = q[0]; p.title = q[2]; p.transform = _xf(D.props[q[1]]); add_child(p); pickups[q[0]] = p
	for m: Dictionary in D.messages: var g := GroundMessage.new(); g.body = m.t; g.transform = _xf([m.p[0], m.p[1], m.p[2], m.r]); add_child(g)
	if ResourceLoader.exists("res://world/water.gd"): water = BlackWater.new(); water.world = self; water.position = arena_center; add_child(water)
func _spawns() -> void:
	if not with_foes: return
	Enemy.warm(); await _breathe()
	for s: Dictionary in D.spawns:
		var o: Dictionary = s.o; var opt := {}; var x := _xf([s.p[0], s.p[1], s.p[2], s.r])
		if o.has("rise"): opt["asleep"] = true; opt["wake_r"] = float(o.r)
		if o.has("patrol"): var pts: Array[Vector3] = []; for q: Array in o.patrol: pts.append(Vector3(q[0], s.p[1], q[1])); opt["patrol"] = pts
		if s.k == "vigil":
			if Game.flag("elite_dead"): continue # he falls once
			opt["persistent_dead"] = true
		if o.has("trig") and not pickups.has("gs"): opt["wake_r"] = 5.0 # the blade he guarded is gone: now he waits for footsteps
		if s.k == "cantor": opt["leash"] = 14.0
		if s.k == "bones" and x.origin.z > 105.0: # the first two teach: a bare one in the moonlight whom every blow reaches, then the shield, beside the words about it. Together they pay for the first level
			opt["ash"] = 90; if x.origin.z > 120.0: opt["variant"] = "bare"; opt["wake_r"] = 5.0
		var e := Enemy.spawn(s.k, x, self, opt); enemies.append(e)
		if s.k == "vigil": e.slain.connect(func(_e: Enemy) -> void: Game.set_flag("elite_dead"))
		if o.has("trig") and pickups.has("gs"): pickups.gs.taken.connect(func() -> void: await get_tree().create_timer(0.5, false).timeout; if is_instance_valid(e): e.rise())
		await get_tree().process_frame; _slice = Time.get_ticks_msec()

## Crosses, tombs, banners and lanterns do not stop the camera. While one stands between the lens and the knight it turns to glass, its shadow stays.
var stones: Array[RID] = [] ## what the camera may pass through
var _veil: Array = [] ## [meshes, centre, half width, half height, transparency now]
func _process(d: float) -> void:
	if not ready_ or not is_instance_valid(Game.player) or not is_instance_valid(Game.cam): return
	if Game.cam.ghosts.size() != stones.size(): Game.cam.ghosts = stones
	var a := Game.cam.cam.global_position; var b := Game.player.global_position + Vector3.UP * 1.25; var s := Vector2(b.x - a.x, b.z - a.z); var L := maxf(s.length_squared(), 0.01); var on: bool = Game.state == Game.State.PLAYING and not Game.cam.cine
	for v: Array in _veil:
		var c: Vector3 = v[1]; var want := 0.0; var dx := c.x - a.x; var dz := c.z - a.z
		if absf(dx) > 5.5 or absf(dz) > 5.5 or not on:
			if v[4] == 0.0: continue
		else:
			var t := clampf((dx * s.x + dz * s.y) / L, 0.0, 0.85); var y := lerpf(a.y, b.y, t)
			if Vector2(dx - s.x * t, dz - s.y * t).length() < float(v[2]) * 0.8 + 0.22 and absf(y - c.y) < float(v[3]) + 0.25: want = 0.84
		if v[4] == want: continue
		v[4] = move_toward(v[4], want, d * (8.4 if want > 0.0 else 4.0)) # gone in a tenth of a second, back without a flicker
		for m: MeshInstance3D in v[0]:
			m.transparency = v[4]
			if m.has_meta(&"cut"): m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if float(v[4]) > 0.35 else GeometryInstance3D.SHADOW_CASTING_SETTING_ON

# ---------- services ----------
## Under the loading screen: one look at every place, so that no shader, texture, shadow map or mirror is met for the first time in play. [lens, looks at, mood]
const TOUR := [[Vector3(4, 17, 157), Vector3(0, 10, 120), "hill"], [Vector3(0, 3, 101), Vector3(0, 2, 70), "hill"], [Vector3(0, 3, 82), Vector3(0, 1, 40), "bridge"], [Vector3(24, 6.5, 12), Vector3(24, 5, 60), "rampart"], [Vector3(24, 6.5, 40), Vector3(0, 0, 40), "rampart"], [Vector3(0, -1.5, 12), Vector3(0, -3, -20), "ward"], [Vector3(-14, 0, -4), Vector3(14, -4, -10), "ward"], [Vector3(0, 6, -48), Vector3(0, 7, -90), "steps"], [Vector3(2, 9, -74), Vector3(-14, 6, -84), "steps"], [Vector3(0, 10, -103), Vector3(0, 9, -132), "nave"], [Vector3(0, 10, -116), Vector3(0, 10, -150), "arena1"], [Vector3(0, 10.5, -146), Vector3(0, 9, -110), "arena1"], [Vector3(6, 9.5, -122), Vector3(-8, 10, -150), "arena2"], [Vector3(-6, 10.5, -140), Vector3(8, 9, -112), "arena2"]]
func tour(c: Camera3D) -> void:
	if DisplayServer.get_name() == "headless" or not is_instance_valid(Game.cam): return
	var was := Game.cam.cine; var at := c.global_transform; var m := mood.now; Game.cam.cine = true
	for q: Array in TOUR:
		fire_ring(q[2] == "arena2"); mood.to(q[2], 0.0); c.global_position = q[0]; c.look_at(q[1])
		for i in 3: await get_tree().process_frame
		if not is_instance_valid(c) or not is_inside_tree(): return
	fire_ring(false); if m != "": mood.to(m, 0.0)
	c.global_transform = at; Game.cam.cine = was
func _old_candles() -> void: ## three clusters at the old man's feet: he is lit from the front long before the flame beside him burns
	var o := _xf(D.props.oldren)
	for q: Array in [[0.95, 0.75, 1.15, 40.0, 1], [0.62, 1.12, 0.8, 200.0, 0], [-0.98, 0.55, 0.9, 110.0, 0]]:
		var a: Vector3 = o * Vector3(q[0], -0.01, q[1]); var b := Basis(Vector3.UP, deg_to_rad(q[3])) * float(q[2]); D.pieces.append({"n": "candles", "t": [b.x.x, b.x.y, b.x.z, b.y.x, b.y.y, b.y.z, b.z.x, b.z.y, b.z.z, a.x, a.y, a.z]}); D.candles.append([a.x, a.y, a.z, q[3], q[2], q[4], "candles"])
func show_angel(k: float) -> void: for q in angel: if is_instance_valid(q): q.visible = k > 0.0; q.transparency = 1.0 - clampf(k, 0.0, 1.0)
func set_mood(n: String, t := 2.0) -> void: mood.to(n, t)
func fire_ring(on: bool) -> void:
	if on and not is_instance_valid(_ring): var r: Node3D = Vfx.fire_ring(arena_radius + 0.25, 1.7); r.position = arena_center + Vector3.UP * 0.02; add_child(r); _ring = r
	elif not on and is_instance_valid(_ring): _ring.call("stop"); _ring = null
func area_at(p: Vector3) -> StringName:
	for a: Dictionary in D.areas:
		if p.x > a.x[0] and p.x < a.x[1] and p.y > a.y[0] and p.y < a.y[1] and p.z > a.z[0] and p.z < a.z[1]: return StringName(a.id)
	return &""
var _hold := &""; var _hold_t := 0.0; var _push_mat: ShaderMaterial
func _physics_process(d: float) -> void:
	if not ready_ or not is_instance_valid(Game.player): return
	var p := Game.player.global_position
	if _push_mat == null: _push_mat = material("grass")
	_push_mat.set_shader_parameter("pusher", Vector4(p.x, p.y, p.z, 0.8))
	if Game.state != Game.State.PLAYING: return
	var a := area_at(p)
	if a != _hold: _hold = a; _hold_t = 0.0
	_hold_t += d
	if a != &"" and a != _here and _hold_t > 0.25: _enter(a)
func _enter(a: StringName) -> void:
	_here = a; area.emit(a)
	if not auto_area: return
	mood.to(MOODS[a], 4.0 if a != &"nave" else 2.0); Sfx.ambience(AMB[a])
	if TITLES.has(a) and not _seen.has(a) and a != &"arena": _seen[a] = true; Events.area_entered.emit(TITLES[a][0], TITLES[a][1])
func _on_reset() -> void:
	_here = &""; fire_ring(false)
	if is_instance_valid(stain) and int(Game.progress.lost_ash) <= 0: stain.queue_free() # he died again before he came back for it: it is gone
func _on_ash(p: Vector3) -> void:
	if is_instance_valid(stain): stain.queue_free()
	var s := AshStain.new(); s.position = p; add_child(s); stain = s
