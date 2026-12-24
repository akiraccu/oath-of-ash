class_name FogGate extends Interactable
## The mist before the nave. Its +Z is the walking direction. Passing is one way while the boss lives; dying outside or inside puts it back, victory dissolves it for good (flag "boss_dead").
var world: World; var fog: Node3D; var body: StaticBody3D; var busy := false; var inside := false; var _thin := false; const SIZE := Vector2(5.6, 9.6); var _loop: Node
func _ready() -> void:
	text = "Traverse the mist"; radius = 3.0; fog = Vfx.fog_wall(SIZE + Vector2(1.7, 2.2)); add_child(fog)
	body = StaticBody3D.new(); body.collision_layer = 4; body.collision_mask = 0; var s := BoxShape3D.new(); s.size = Vector3(SIZE.x + 0.6, 6.0, 0.5); var o := body.create_shape_owner(body); body.shape_owner_set_transform(o, Transform3D(Basis(), Vector3(0, 3.0, 0))); body.shape_owner_add_shape(o, s); add_child(body)
	_loop = Sfx.loop_on("fog_loop", self, -4.0); Events.world_reset.connect(reset); reset(); if Game.flag("boss_dead"): open_for_good()
func reset() -> void:
	inside = false; busy = false
	if Game.flag("boss_dead"): return
	enabled = true; _thin = false; body.collision_layer = 4; fog.call("close", 0.1)
func _process(d: float) -> void:
	super(d)
	if not is_instance_valid(Game.player) or Game.flag("boss_dead"): return
	var z := to_local(Game.player.global_position).z
	if not busy: enabled = z < 0.0
	var c := get_viewport().get_camera_3d(); var veil := z > 0.35 and c != null and to_local(c.global_position).z < 0.3 # never hide him from his own camera: the mist thins while it stands between the two
	if veil != _thin: _thin = veil; fog.set("op_to", 0.86 if veil else 0.0); fog.set("op_t", 0.45 if veil else 0.9)
func open_for_good() -> void: enabled = false; body.collision_layer = 0; fog.call("open", 3.0); if _loop: Sfx.fade_out(_loop, 2.0); _loop = null
func interact(p: Player) -> void:
	super(p); busy = true; enabled = false; p.invulnerable = true; Game.cam.set_lock(null); world.fog_entered.emit(); var q := to_local(p.global_position); var x := clampf(q.x, -SIZE.x * 0.5 + 0.8, SIZE.x * 0.5 - 0.8); var a := to_global(Vector3(x, q.y, -1.15)); var f := global_basis.z
	var t := clampf(p.global_position.distance_to(a) / 5.0, 0.18, 0.45); var tw := create_tween().set_parallel(); tw.tween_property(p, "global_position", a, t); tw.tween_property(p, "rotation:y", p.rotation.y + wrapf(atan2(f.x, f.z) - p.rotation.y, -PI, PI), 0.22); await tw.finished
	body.collision_layer = 0; Sfx.play_at("fog_traverse", global_position); get_tree().create_timer(0.5, false).timeout.connect(func() -> void: fog.call("touch", to_global(Vector3(x, 1.25, 0))))
	await p.script_clip(&"fog_walk", 0.2); body.collision_layer = 4; p.invulnerable = false; busy = false; inside = true; enabled = false; world.fog_passed.emit()
