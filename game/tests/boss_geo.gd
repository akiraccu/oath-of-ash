extends Node3D
## Attack geometry, measured on the real rig: when and where the blade capsule touches a standing player capsule.  --clips=a,b  --rs=1.0 (root scale)
const DIST := [1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0]
const ANG := [0, 25, -25, 50, -50, 90, -90, 135, -135, 180]
func _ready() -> void:
	var clips: PackedStringArray = "a_sweep_r,a_sweep_l,a_slam,a_thrust,a_spin,a_upper,a_leap,a_back,b_flurry,b_spin2,b_dash_1,b_dash_2,b_dash_3,b_dive,b_fissure".split(","); var rs := 1.0; var curve := false
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--clips="): clips = a.substr(8).split(",")
		elif a.begins_with("--rs="): rs = float(a.substr(5))
		elif a == "--curve": curve = true
	var rig := ActorRig.new(); add_child(rig); rig.setup("boss", ["boss1", "boss2"]); var sword := Arsenal.make("requiem"); rig.attach(sword, &"weapon_r"); var j := Arsenal.json("requiem"); rig.mods.offhand_y = float(j.offhand_y)
	var a := WeaponTrace._v(j.hit.a); var b := WeaponTrace._v(j.hit.b); var r := float(j.hit.r); if rig.springs: rig.springs.active = false
	for c: String in clips:
		if not rig.has(StringName(c)): print("no clip ", c); continue
		rig.position = Vector3.ZERO; rig.rotation.y = 0.0; rig.mods.offhand = c.begins_with("a_"); rig.play(StringName(c), 0.0); rig.reset_blend(); rig.root_scale = rs; var pos := Vector3.ZERO; var hits: Array = rig.m.get("hit", []); var first := {}; var pa := Vector3.ZERO; var pb := Vector3.ZERO; var has_ := false; var lowest := 99.0; var lowt := 0.0; var wl := 99.0; var out := []; var spd := 0.0; var low_all := 99.0; var foot := 99.0
		while not rig.done():
			pos += rig.tick(1.0 / 60.0); rig.position = pos; await get_tree().process_frame
			var x := sword.global_transform; var na := x * a; var nb := x * b; var t := rig.time; var act := -1
			for i in hits.size(): if t >= hits[i][0] and t <= hits[i][1]: act = i
			var ly := minf(na.y, nb.y); if ly < low_all: low_all = ly; lowt = t
			foot = minf(foot, minf(rig.bone_pos(&"ball_l").y, rig.bone_pos(&"ball_r").y))
			for w: String in ["wing_l_3a_tip", "wing_r_3a_tip", "wing_l_3c_tip", "wing_r_3c_tip", "wing_l_2", "wing_r_2"]: if rig.bone(w) >= 0: wl = minf(wl, rig.skeleton.global_transform.origin.y + (rig.skeleton.global_transform.basis * rig.skeleton.get_bone_global_pose(rig.bone(w)).origin).y)
			if act >= 0 and has_:
				lowest = minf(lowest, ly); spd = maxf(spd, nb.distance_to(pb) * 60.0)
				for di in DIST.size():
					for an: int in ANG:
						var key := "%d_%d_%d" % [act, di, an]
						if first.has(key): continue
						var p := Vector3(sin(deg_to_rad(an)), 0, cos(deg_to_rad(an))) * float(DIST[di]); var hit := false
						for q in range(1, 9):
							var f := q / 8.0; var g := Geometry3D.get_closest_points_between_segments(pa.lerp(na, f), pb.lerp(nb, f), p + Vector3.UP * 0.25, p + Vector3.UP * 1.55)
							if g[0].distance_to(g[1]) < r + 0.24: hit = true; break
						if hit: first[key] = t
			pa = na; pb = nb; has_ = true
			if curve and int(t * 60) % 6 == 0: out.append("%.2f:z%.2f/tip(%.1f %.1f %.1f)" % [t, pos.z, nb.x - pos.x, nb.y, nb.z - pos.z])
		print("== ", c, " len ", snappedf(rig.length, 0.01), " hits ", hits, " tip speed ", snappedf(spd, 0.1), " blade low in hit ", snappedf(lowest, 0.01), " low overall ", snappedf(low_all, 0.01), "@", snappedf(lowt, 0.01), " wing low ", snappedf(wl, 0.01), " ball low ", snappedf(foot, 0.01), " root end ", pos.snapped(Vector3.ONE * 0.01))
		if curve: print("   ", " ".join(out))
		for i in hits.size():
			for an: int in ANG:
				var s := ""
				for di in DIST.size():
					var key := "%d_%d_%d" % [i, di, an]; s += "%5s" % (("%.2f" % first[key]).trim_prefix("0") if first.has(key) else "-")
				if s.strip_edges().replace("-", "").strip_edges() != "": print("   h%d %5d deg |%s" % [i, an, s])
	print("dist        ", " ".join(DIST.map(func(q: float) -> String: return "%4.1f" % q))); get_tree().quit()
