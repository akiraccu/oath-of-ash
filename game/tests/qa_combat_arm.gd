extends Node3D
## Arms that run through the chest: for every clip of every library, how deep and how long elbow or forearm sit inside the rib cage (ellipse 0.15 x 0.11 m, chest space).
func _ready() -> void:
	for q: Array in [["player", ["loco", "ls", "gskt"]], ["bones", ["bones"]], ["vigil", ["vigil"]], ["cantor", ["cantor"]], ["boss", ["boss1", "boss2"]]]:
		var r := ActorRig.new(); add_child(r); r.setup(q[0], q[1]); var sk := r.skeleton
		for c: StringName in r.meta_all:
			var t := r.tree.get_animation(r._path(c)); var o := ""
			for s: String in ["_r", "_l"]:
				var S := ["root", "pelvis", "spine_01", "spine_02", "spine_03"]; var N := maxi(8, int(t.length * 20)); var worst := 9.0; var n := 0; var at := 0.0; var wp := Vector3.ZERO
				for i in N:
					var tt := t.length * i / N; var ch := AnimDB.fk(t, sk, S, tt).affine_inverse(); var e := ch * AnimDB.fk(t, sk, S + ["clavicle" + s, "upperarm" + s, "lowerarm" + s], tt).origin; var u := ch * AnimDB.fk(t, sk, S + ["clavicle" + s, "upperarm" + s], tt).origin; var h := ch * AnimDB.fk(t, sk, S + ["clavicle" + s, "upperarm" + s, "lowerarm" + s, "hand" + s], tt).origin; var w := 9.0
					for p: Vector3 in [e, e.lerp(h, 0.35), u.lerp(e, 0.7)]: if p.y > -0.4 and p.y < 0.12: var k := Vector2(p.x / 0.15, (p.z + 0.0) / 0.11).length(); w = minf(w, k)
					if w < 1.0: n += 1
					if w < worst: worst = w; at = tt; wp = e
				if worst < 0.9: o += "  %s inside %3d%% of the clip, worst %.2f at %.2f elbow %s" % [s, n * 100 / N, worst, at, wp.snapped(Vector3.ONE * 0.01)]
			if o != "": print("%-8s %-14s" % [q[0], c], o)
		r.queue_free()
	get_tree().quit()
