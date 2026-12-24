class_name CsWorld extends Node3D
## Stand-in world for the cutscene tests while (or whenever) the real one is not wanted: the marks of docs/CODE.md on a plain stage. Grave hill at z 0, nave at z -120.
signal area(name: String)
var spawn := Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0, 0)); var checkpoints := {}; var mark := {}; var arena_radius := 21.0; var fog_gate: Node3D; var ring: Node3D; var we := WorldEnvironment.new(); var sun: DirectionalLight3D; var sky: CineSets.Sky2; var moods: Array = []
func _ready() -> void:
	name = "World"; sky = CineSets.sky(self, {"fog": 0.012, "fog_len": 80.0, "exposure": 1.2, "ambient": 0.7}); we.environment = sky.env; add_child(we); sun = sky.sun; sky.aim(26.0, 0.0, Vector2(42, 30)); sky.eclipse(Vector2(0.012, 0.004)); sky.cor_e = 1.0; sun.light_energy = 1.0; sky.p("burn", 0.35)
	var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl); fl.set_meta("surface", "dirt"); fl.position.y = 0.0
	var F := func(p: Vector3, yaw: float) -> Transform3D: return Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), p)
	mark = {"grave": F.call(Vector3.ZERO, 180), "flame1": F.call(Vector3(3, 0, -22), 180), "oldren": F.call(Vector3(5.5, 0, -23), -60), "bridge": F.call(Vector3(0, 0, -40), 180), "vista": F.call(Vector3(0, 2, -45), 180), "ward": F.call(Vector3(0, 0, -60), 180), "steps": F.call(Vector3(0, 0, -80), 180), "flame2": F.call(Vector3(3, 0, -90), 180), "fog": F.call(Vector3(0, 0, -98), 180), "arena": F.call(Vector3(0, 0, -120), 0), "altar": F.call(Vector3(0, 0.0, -132.0), 180), "title_a": F.call(Vector3(-7, 1.4, -84), 172), "title_b": F.call(Vector3(-2, 5.5, -90), 176)}
	spawn = mark.grave; checkpoints = {"flame1": F.call(Vector3(1.6, 0, -21), 90), "flame2": F.call(Vector3(1.6, 0, -89), 90)}
	var g := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(120, 100); pm.subdivide_width = 40; pm.subdivide_depth = 40; g.mesh = pm; g.material_override = load("res://env/mat/ground.tres"); add_child(g); g.position = Vector3(0, -0.02, -38)
	for q: Array in [["cross_b", -3.2, -3.5, 10], ["cross_b", 3.4, -5.0, -20], ["cross_wood", -2.4, 2.8, 30], ["cross_wood", 2.7, 1.2, 80], ["tree_gnarl_a", -7.5, -9.0, 40], ["tree_dead_a", 8.0, -11.0, 0], ["st_angel", 6.5, -24.5, -40], ["oathflame", 3.0, -22.0, 0], ["cross_wood", -4.8, -8.0, 200], ["cross_b", 5.6, -13.0, 30], ["banner_stand", -5.0, -16.0, 160]]: CineSets.kit(q[0], self, Vector3(q[1], 0, q[2]), q[3])
	var N := Node3D.new(); add_child(N); N.position = Vector3(0, 0, -114.0); var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://cutscene/nave.json"))
	for p: Array in d.place:
		if String(p[0]).contains("@"): continue
		CineSets.kit(p[0], N, Vector3(p[1], p[2], p[3]), p[4], p[5], Vector2(p[6], p[7]))
	CineSets.water(N, Vector2(32, 60), Vector3(0, 0.03, 0))
	for l: Array in d.lights: CineSets.omni(N, Vector3(l[0], l[1], l[2]), Color(l[4][0], l[4][1], l[4][2]), l[3] * 0.5, l[5])
	fog_gate = Vfx.fog_wall(Vector2(6, 6)); add_child(fog_gate); fog_gate.position = Vector3(0, 0, -99)
func set_mood(n: String, t: float) -> void:
	moods.append([n, t]); var b: float = {"arena1": 0.45, "arena2": 1.0, "ending": 0.0}.get(n, 0.3); create_tween().tween_method(func(x: float) -> void: sky.p("burn", x), 0.35, b, maxf(0.01, t))
	if n == "ending": create_tween().tween_method(func(x: float) -> void: sky.eclipse(Vector2(0.012, 0.004).lerp(Vector2(3.2, 1.4), x * x * (3 - 2 * x))), 0.0, 1.0, maxf(0.01, t * 0.8))
func fire_ring(on: bool) -> void:
	if on and ring == null: ring = Vfx.fire_ring(20.0); add_child(ring); ring.position = (mark.arena as Transform3D).origin
	elif not on and ring: ring.queue_free(); ring = null
