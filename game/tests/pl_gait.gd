extends Node3D
## Prints how the balls of the feet travel in each directional loop: ground speed while planted, planted share of the cycle.  --lib=loco --char=player --sets=ls
func _ready() -> void:
	var A := {"char": "player", "libs": "loco", "clips": "ls_walk_f,ls_walk_l,ls_walk_b,ls_walk_r,ls_jog_f,ls_jog_l,ls_jog_b,ls_jog_r,ls_sprint", "v": ""}
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--") and a.contains("="): var kv := a.substr(2).split("=", true, 1); A[kv[0]] = kv[1]
	var rig := ActorRig.new(); add_child(rig); rig.setup(A.char, A.libs.split(",")); var sk := rig.skeleton; var N := 60
	for c: String in A.clips.split(","):
		if not rig.has(StringName(c)): continue
		var an := rig.tree.get_animation(rig._path(StringName(c))); var o := "%-10s speed %.2f len %.2f" % [c, float(rig.meta(StringName(c)).get("speed", 0)), an.length]
		for d: String in ["_l", "_r"]:
			var P: Array[Vector3] = []; var lo := 9.0
			for i in N + 1: var x := AnimDB.fk(an, sk, ["root", "pelvis", "thigh" + d, "calf" + d, "foot" + d, "ball" + d], an.length * i / N); P.append(x.origin); lo = minf(lo, x.origin.y)
			var n := 0; var v := Vector3.ZERO; var txt := ""; var dt := an.length / N; var first := -1; var last := -1; var sp: Array = []
			for i in N: if P[i].y < lo + 0.02 and P[i + 1].y < lo + 0.02: n += 1; v += (P[i + 1] - P[i]) / dt; sp.append(snappedf(((P[i + 1] - P[i]) / dt).slide(Vector3.UP).length(), 0.1)); if first < 0: first = i
			o += " | %s low %.3f planted %2d%% v (%.2f, %.2f) |v| %s" % [d, lo, n * 100 / N, v.x / maxi(n, 1), v.z / maxi(n, 1), str(sp) if A.v else ""]
			var ps := ""
			for i in N: ps += "#" if P[i].y < lo + 0.02 and P[i + 1].y < lo + 0.02 else "."
			o += "\n   " + d + " " + ps
		print(o)
	if A.has("sweep"): # blended loops: velocity of the standing foot against what the ground needs, for any travel direction
		rig.set_loco(Arsenal.loco(A.get("w", "ls")), 0.0); rig.mods.plant = true; rig.mods.plant_max = 0.0 if A.has("nolock") else 0.17
		for sp: float in [1.2, 2.0, 2.5, 3.4]:
			for deg in range(0, 360, 45):
				var dir := Vector2(sin(deg_to_rad(deg)), cos(deg_to_rad(deg))); rig.loco_vel = dir * sp; rig.loco_hint = dir; var n := 0; var v := Vector3.ZERO; var pb := [Vector3.ZERO, Vector3.ZERO]; var ps := [false, false]; var worst := 0.0; var ymax := 0.0; var ymin := 1.0
				for i in 150:
					rig.position += Vector3(dir.x, 0, dir.y) * sp / 60.0; rig.tick(1.0 / 60.0); await get_tree().process_frame
					for k in 2:
						var x := rig.bone_pos([&"ball_l", &"ball_r"][k]); var on := rig.stance(k)
						if i > 60 and on and ps[k]: var u: Vector3 = (x - pb[k]) * 60.0 - Vector3(dir.x, 0, dir.y) * sp; v += u; n += 1; worst = maxf(worst, (u + Vector3(dir.x, 0, dir.y) * sp).slide(Vector3.UP).length()); ymax = maxf(ymax, x.y); ymin = minf(ymin, x.y)
						pb[k] = x; ps[k] = on
				v /= maxi(n, 1); print("sp %.1f dir %3d need (%.2f %.2f) got (%.2f %.2f) worst err %.2f  ball y %.3f..%.3f  w %s stride %.2f" % [sp, deg, -dir.x * sp, -dir.y * sp, v.x, v.z, worst, ymin, ymax, rig._w.snapped(Vector3.ONE * 0.01), rig.stride])
	get_tree().quit()
