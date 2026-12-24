extends Node3D
## Blade path of every attack in the actor's frame at the start (x left, y up, z forward), root motion included, during each hit window.
func _ready() -> void:
	for k: String in ["bones", "vigil", "cantor"]:
		var e := Enemy.spawn(k, Transform3D(Basis(), Vector3.ZERO), self, {"puppet": true}); e.set_process(false); await get_tree().process_frame
		for a: Dictionary in e.D.attacks:
			var pts := {}; var pos := Vector3.ZERO; e.rig.play(StringName(a.c), 0.0); e.rig.reset_blend(); var root_at := {}
			var h: Array = e.rig.m.get("hit", [])
			while not e.rig.done():
				pos += e.rig.tick(1.0 / 60.0)
				for i in h.size():
					if e.rig.time >= float(h[i][0]) - 0.02 and e.rig.time <= float(h[i][1]) + 0.02:
						var tr := e.foot_trace if String(h[i][2]).begins_with("foot") else e.trace; var x := tr.node.global_transform; if not pts.has(i): pts[i] = []; root_at[i] = pos.z
						pts[i].append([snappedf(e.rig.time, 0.01), ((x * tr.a) + pos).snapped(Vector3.ONE * 0.01), ((x * tr.b) + pos).snapped(Vector3.ONE * 0.01)])
				await get_tree().process_frame
			for i: int in pts: print("TIP ", k, " ", a.c, " #", i, " root=%.2f " % root_at[i], "  ".join((pts[i] as Array).filter(func(q: Array) -> bool: return (pts[i] as Array).find(q) % 2 == 0).map(func(q: Array) -> String: return "%.2f a%s b%s" % [q[0], q[1], q[2]])))
		e.queue_free()
	get_tree().quit()
