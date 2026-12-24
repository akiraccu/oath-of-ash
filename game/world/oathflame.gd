class_name Oathflame extends Interactable
## Checkpoint: a sword in a ring of stones. First use kindles it, afterwards the player rests here. State lives in the Game flags ("flame1", "flame2").
var id := "flame1"; var world: World; var seat := Transform3D(); var fire: Node3D; var embers: Node3D; var lit := false; var glow: OmniLight3D; var _loop: AudioStreamPlayer3D
func _ready() -> void:
	radius = 2.7; var b := StaticBody3D.new(); b.collision_layer = 4; b.collision_mask = 0; b.set_meta("surface", &"stone")
	for m in world.piece_nodes("oathflame"): add_child(m)
	for c: Array in world.shapes_of("oathflame"): var o := b.create_shape_owner(b); b.shape_owner_set_transform(o, c[1]); b.shape_owner_add_shape(o, c[0])
	add_child(b); fire = Vfx.fire(0.95, true, true); fire.position.y = 0.2; add_child(fire); (fire.get("l") as OmniLight3D).light_color = World.FIRELIGHT; embers = Vfx.ember_field(Vector3(3.4, 2.2, 3.4), 7.0, Color(1.0, 0.5, 0.16)); embers.position.y = 0.4; add_child(embers)
	glow = OmniLight3D.new(); glow.position = Vector3(0, 1.5, 0); glow.light_color = Color(1.0, 0.68, 0.35); glow.omni_range = 13.0; glow.omni_attenuation = 1.5; glow.shadow_enabled = true; glow.light_volumetric_fog_energy = 1.2; glow.distance_fade_enabled = true; glow.distance_fade_begin = 45.0; glow.distance_fade_shadow = 30.0; add_child(glow)
	lit = Game.flag(id); _show(0.0)
func _show(t: float) -> void:
	text = "Rest at the Oathflame" if lit else "Kindle the Oathflame"; fire.call("set_power", 1.0 if lit else 0.12, t); embers.visible = lit; var tw := create_tween(); tw.tween_property(glow, "light_energy", 4.2 if lit else 0.3, maxf(t, 0.01))
	if lit and _loop == null: _loop = Sfx.loop_on("oath_loop", self, -2.0)
func light_up(t := 0.8) -> void: ## also used by cutscenes
	if lit: return
	lit = true; _show(t); Game.set_flag(id); world.kindled.emit(id)
func interact(p: Player) -> void:
	super(p); var to := (global_position - p.global_position).slide(Vector3.UP).normalized(); p.rotation.y = atan2(to.x, to.z)
	if lit: _rest(p); return
	enabled = false; get_tree().create_timer(1.42, false).timeout.connect(func() -> void:
		Sfx.play_at("oath_ignite", global_position); Vfx.embers(global_position + Vector3.UP * 0.6, 90, 1.4, Color(1.0, 0.55, 0.2)); Vfx.shockwave(global_position, 4.0, 0.45, Color(1.0, 0.6, 0.28)); Vfx.flash(global_position + Vector3.UP, Color(1.0, 0.6, 0.25), 9.0, 11.0, 0.7); light_up(0.5); Game.shake(0.18); Events.banner.emit(&"oathflame"))
	Game.progress.checkpoint = id; Events.checkpoint_set.emit(seat); await p.script_clip(&"touch"); enabled = true; Game.save()
func _rest(_p: Player) -> void: Sfx.play_at("oath_rest", global_position); Game.rest(self, id, seat)
