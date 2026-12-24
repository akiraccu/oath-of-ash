class_name AshStain extends Node3D
## Where the player fell: touching it gives the lost ash back.
var _n: Node3D; var _done := false
func _ready() -> void: _n = Vfx.ash_stain(Color(1.0, 0.5, 0.18)); add_child(_n); Sfx.loop_on("oath_loop", self, -12.0)
func _physics_process(_d: float) -> void:
	var p := Game.player
	if _done or not is_instance_valid(p) or p.dead or Game.state != Game.State.PLAYING or p.global_position.distance_to(global_position) > 1.25: return
	_done = true; var n := int(Game.progress.lost_ash); Game.progress.lost_ash = 0; Game.progress.lost_pos = null; Sfx.play_at("ash_retrieve", global_position); _n.call("collect", p); Game.add_ash(n); Events.banner.emit(&"ash"); Game.save(); Game.rumble(0.4, 0.2, 0.3)
	await get_tree().create_timer(2.5, false).timeout; queue_free()
