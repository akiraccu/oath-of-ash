extends "res://tests/qa_combat_film.gd"
## How far does the visible body stick out of its hit capsules? Per bone: share of skin outside, 90 % and largest distance (m).
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	for k: String in String(A.get("chars", "bones,vigil,cantor,knight,boss")).split(","):
		var r := ActorRig.new(); add_child(r); r.setup(k, ["loco"] if k != "boss" else ["boss1"]); _all(r); await fr(6)
		var V := _skin(r); var H := r.hurt_segments(); var by := {}
		for i in V.size():
			var b := String(r.skeleton.get_bone_name(_verts[r][i][0][0])); var d := INF
			if b.begins_with("cape") or b.begins_with("cloth"): continue
			for s: PackedVector3Array in H: d = minf(d, Geometry3D.get_closest_point_to_segment(V[i], s[0], s[1]).distance_to(V[i]) - s[2].x)
			if not by.has(b): by[b] = []
			by[b].append(d)
		print("FIT ", k, " capsules ", H.size(), " bones ", r._hurt.map(func(h: Array) -> String: return "%s %.2f" % [r.skeleton.get_bone_name(h[0]), h[3]]))
		for b: String in by:
			var L: Array = by[b]; L.sort(); var q: float = L[int(L.size() * 0.9)]
			if q > 0.03: print("  FIT %-7s %-14s n %4d  90%% %.3f  most %.3f" % [k, b, L.size(), q, L[-1]])
		r.queue_free(); await fr(2)
	get_tree().quit()
