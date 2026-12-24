extends "res://tests/en_stage.gd"
## Do the feet stay on the ground?  Steady movement in every direction, slip of the standing foot in m/s, for each foe with legs.
func _ready() -> void:
	stage(); put_player(Vector3(0, 0.02, 30)); Game.state = Game.State.CUTSCENE
	for k: String in ["bones", "vigil"]:
		var e := Enemy.spawn(k, Transform3D(Basis(), Vector3(0, 0.02, 0)), self, {"puppet": true}); await frame()
		print("FEET %s natural f %.2f l %.2f b %.2f r %.2f  lens %s" % [k, e.rig.loco._v_walk[0], e.rig.loco._v_walk[1], e.rig.loco._v_walk[2], e.rig.loco._v_walk[3], e.rig.loco._n_walk])
		for q: Array in [["stand", Vector3.ZERO, 0.0], ["fwd", Vector3(0, 0, 1), e.D.walk], ["back", Vector3(0, 0, -1), e.D.back], ["left", Vector3(1, 0, 0), e.D.strafe], ["left slow", Vector3(1, 0, 0), e.D.strafe * 0.6], ["right", Vector3(-1, 0, 0), e.D.strafe], ["diag fl", Vector3(1, 0, 1), e.D.strafe], ["diag br", Vector3(-1, 0, -1), e.D.strafe], ["run", Vector3(0, 0, 1), e.D.run]]:
			e.global_transform = e.home; e._vel = Vector2.ZERO; e.rig.reset_blend(); var last := []; var s := [0.0, 0.0]; var n := [0, 0]; var sw := 0.0; var yaw := 0.0
			for f in 200:
				e.set_meta("go", [q[1], q[2]]); await frame()
				if f < 50: last.clear(); continue
				var now := []
				for i in 2:
					var b := e.rig.bone_pos([&"ball_l", &"ball_r"][i]); var on := e.rig.stance(i) if e.rig.moving else e.rig.mods.planted(i); now.append([b, on])
					if last.size() == 2 and on and last[i][1]: s[i] += (b - (last[i][0] as Vector3)).slide(Vector3.UP).length() * 60.0; n[i] += 1
				last = now
			print("  %-10s speed %.2f/%.2f  slip L %.3f R %.3f  stance %d/%d of 150  stride %.2f" % [q[0], e._vel.length(), q[2], s[0] / maxi(n[0], 1), s[1] / maxi(n[1], 1), n[0], n[1], e.rig.stride])
		e.queue_free(); await frame()
	get_tree().quit()
