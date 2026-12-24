extends Node3D
## Shared stage for the enemy tests: floor, light, real player + camera, helpers. Not a test itself.
var p: Player; var cam: SoulsCamera; var A := {}
func args() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): var kv := a.substr(2).split("="); A[kv[0]] = kv[1] if kv.size() > 1 else "1"
	seed(int(A.get("seed", "7")))
func floor_box(pos: Vector3, size: Vector3) -> StaticBody3D:
	var b := StaticBody3D.new(); var cs := CollisionShape3D.new(); var s := BoxShape3D.new(); s.size = size; cs.shape = s; b.add_child(cs); add_child(b); b.position = pos; b.set_meta("surface", "stone")
	var mi := MeshInstance3D.new(); var bm := BoxMesh.new(); bm.size = size; mi.mesh = bm; var m := StandardMaterial3D.new(); m.albedo_color = Color(0.16, 0.16, 0.17); m.roughness = 0.85; mi.material_override = m; b.add_child(mi); return b
func stage(ground := true) -> void:
	args(); if ground: floor_box(Vector3(0, -0.5, 0), Vector3(80, 1, 80))
	if DisplayServer.get_name() != "headless":
		var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.05, 0.055, 0.07); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.55, 0.62, 0.8); e.ambient_light_energy = 0.8; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.glow_enabled = true; e.ssao_enabled = true; we.environment = e; add_child(we)
		var k := DirectionalLight3D.new(); k.rotation_degrees = Vector3(-42, 35, 0); k.light_color = Color(1.0, 0.86, 0.72); k.light_energy = 1.7; k.shadow_enabled = true; add_child(k); var r := DirectionalLight3D.new(); r.rotation_degrees = Vector3(-20, 200, 0); r.light_color = Color(0.5, 0.65, 1.0); r.light_energy = 1.2; add_child(r)
	p = Player.new(); add_child(p); p.global_position = Vector3(0, 0.02, 0); Game.player = p; cam = SoulsCamera.new(); add_child(cam); cam.target = p; p.auto = idle(); Game.state = Game.State.PLAYING
static func idle() -> Dictionary: return {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}}
func act(press := "", move := Vector2.ZERO, hold := "") -> void: p.auto = {"world": true, "move": move, "press": {press: true} if press != "" else {}, "hold": {hold: true} if hold != "" else {}}
func put_player(pos: Vector3, yaw := 0.0) -> void: p.revive(Transform3D(Basis(Vector3.UP, yaw), pos)); p.rig.m = {}; p._recover = 0.0; p.iframes = false # revive() keeps the window of the last clip
func frame() -> void: await get_tree().process_frame
