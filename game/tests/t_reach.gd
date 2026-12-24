extends Node3D
## Does each swing connect? Real player + weapon against a passive target at measured distances. Prints hits per swing.  --set=ls|gs|kt
var log_: Array = []
class Post extends Combatant:
	var owner_: Node
	func _ready() -> void:
		team = 1; collision_layer = 4; collision_mask = 1; var cs := CollisionShape3D.new(); var c := CapsuleShape3D.new(); c.radius = 0.35; c.height = 1.7; cs.shape = c; cs.position.y = 0.9; add_child(cs); max_hp = 99999; hp = 99999; max_poise = 1e9; poise = 1e9
		rig = ActorRig.new(); add_child(rig); rig.setup("bones", ["ls", "bones"]); rig.set_loco({"idle": "idle", "walk_f": "walk", "jog_f": "run", "sprint": "run"}, 0.0)
	func _process(d: float) -> void: rig.tick(d); velocity = Vector3.ZERO
	func on_hit(h: HitInfo, _b: bool) -> void: owner_.log_.append([Engine.get_process_frames(), h.damage, h.point])
func _ready() -> void:
	var st := "ls"
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--set="): st = a.substr(6)
	var fl := StaticBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = WorldBoundaryShape3D.new(); fl.add_child(cs); add_child(fl)
	var p := Player.new(); add_child(p); Game.player = p; p.auto = {"world": true}; Game.state = Game.State.PLAYING; var c := SoulsCamera.new(); add_child(c); c.target = p
	if st != "ls" and p.has_method("give_weapon"): p.give_weapon({"gs": "claymore", "kt": "katana"}[st])
	var e := Post.new(); e.owner_ = self; add_child(e); await get_tree().process_frame; print("weapon set wanted ", st, " have ", p.get("W"))
	for L: float in [1.0, 1.4, 1.8, 2.2, 2.6, 3.0]:
		for lock: bool in [false, true]:
			p.global_position = Vector3(0, 0.02, 0); p.velocity = Vector3.ZERO; p.rotation.y = 0.0; e.global_position = Vector3(0, 0.02, L); e.rotation.y = PI; p.sp = 999; Game.cam.set("lock", e if lock else null); log_.clear(); var clips := []
			for f in 210:
				var pr := {}
				if f in [20, 40, 64]: pr = {"attack": true}
				p.auto = {"world": true, "move": Vector2.ZERO, "press": pr, "hold": {}}; e.global_position = Vector3(0, 0.02, L); p.sp = 100
				if p.st == Player.S.ATTACK and (clips.is_empty() or clips[-1][0] != p.rig.clip): clips.append([p.rig.clip, Engine.get_process_frames(), 0, 9.0])
				await get_tree().process_frame
				if not clips.is_empty():
					clips[-1][3] = minf(clips[-1][3], p.global_position.distance_to(e.global_position))
			for i in clips.size():
				var a: int = clips[i][1]; var b: int = clips[i + 1][1] if i + 1 < clips.size() else 1 << 30
				for h: Array in log_: if h[0] >= a and h[0] < b: clips[i][2] += 1
			print("L=%.1f lock=%s  " % [L, lock], "  ".join(clips.map(func(q: Array) -> String: return "%s hits=%d minD=%.2f" % [q[0], q[2], q[3]])))
	get_tree().quit()
