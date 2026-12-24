extends Node3D
## Scripted core test: player on a plane with a dummy, fixed 60 Hz stepping, saves a contact sheet of frames.
class Dummy extends Combatant:
	func _ready() -> void:
		team = 1; collision_layer = 4; collision_mask = 1; var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.35; c.height = 1.7; cs.shape = c; cs.position.y = 0.9; add_child(cs)
		rig = ActorRig.new(); add_child(rig); rig.setup("player", ["loco", "ls"]); rig.set_loco(Arsenal.loco("ls"), 0.0)
	func _process(d: float) -> void: rig.tick(d); move_actor(Vector3.ZERO, Vector3.ZERO, d)
	func on_hit(h: HitInfo, broke: bool) -> void:
		var ld := global_basis.inverse() * h.dir; rig.mods.flinch(Vector3(ld.z, 0, -ld.x).normalized(), 6.0); print("  dummy hit f=", Engine.get_process_frames(), " hp=", hp, " broke=", broke, " p=", h.point)
var p: Player; var f := 0; var shots: Array[Image] = []; var script_: Array = []; var tag := "core"
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--tag="): tag = a.substr(6)
	var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl)
	var mi := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(40, 40); mi.mesh = pm; var mat := StandardMaterial3D.new(); mat.albedo_color = Color(0.25, 0.25, 0.27); var ck := NoiseTexture2D.new(); ck.noise = FastNoiseLite.new(); mat.albedo_texture = ck; mat.uv1_scale = Vector3(8, 8, 8); mi.material_override = mat; add_child(mi)
	var l := DirectionalLight3D.new(); l.rotation_degrees = Vector3(-50, 40, 0); l.shadow_enabled = true; add_child(l); var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.4, 0.42, 0.46); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color.WHITE; e.ambient_light_energy = 0.5; we.environment = e; add_child(we)
	p = Player.new(); add_child(p); var c := SoulsCamera.new(); add_child(c); c.target = p; c.yaw = 0.6; p.auto = {"world": true}
	var d := Dummy.new(); d.position = Vector3(0, 0, 7.2); d.rotation.y = PI; add_child(d); d.max_hp = 500; d.hp = 500
	Game.state = Game.State.PLAYING
	# [from, to, move, hold, press-at-from]
	script_ = [[20, 70, Vector2(0, 1), {}, ""], [70, 110, Vector2(1, 1), {}, ""], [110, 130, Vector2(-1, 0.2), {}, ""], [131, 132, Vector2(0, 1), {}, "dodge"], [150, 215, Vector2(0, 0), {}, ""], [216, 217, Vector2.ZERO, {}, "attack"], [236, 237, Vector2.ZERO, {}, "attack"], [262, 263, Vector2.ZERO, {}, "attack"]]
func _physics_process(_d: float) -> void: pass
func _process(_d: float) -> void:
	f += 1; var a := {"world": true, "move": Vector2.ZERO, "press": {}, "hold": {}}
	for s: Array in script_:
		if f >= s[0] and f < s[1]: a.move = s[2]; a.hold = s[3]; if s[4] != "" and f == s[0]: a.press = {s[4]: true}
	p.auto = a
	if f % 20 == 0: print("f", f, " st=", p.st, " pos=", p.global_position.snapped(Vector3.ONE * 0.01), " v=", snappedf(p._speed, 0.01), " clip=", p.rig.clip, " t=", snappedf(p.rig.time, 0.01), " sp=", int(p.sp))
	if DisplayServer.get_name() != "headless" and f >= 24 and f % 8 == 0 and shots.size() < 36: await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(320, 180); shots.append(im)
	if f == 330: _save(); get_tree().quit()
func _save() -> void:
	if shots.is_empty(): return
	var W := Image.create(320 * 6, 180 * 6, false, shots[0].get_format())
	for i in shots.size(): W.blit_rect(shots[i], Rect2i(0, 0, 320, 180), Vector2i((i % 6) * 320, (i / 6) * 180))
	W.convert(Image.FORMAT_RGB8); DirAccess.make_dir_recursive_absolute("user://shots"); W.save_jpg("user://shots/%s.jpg" % tag); print("saved ", ProjectSettings.globalize_path("user://shots/%s.jpg" % tag))
