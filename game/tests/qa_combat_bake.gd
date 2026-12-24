extends Node3D
## Bakes core/anim/arms.bin: in clips whose elbow, upper arm or forearm runs through the rib cage the elbow is swung round the line shoulder - hand until it is free. Shoulder,
## hand and weapon keep their place to the millimetre. The swing angle per frame is the cheapest smooth path (dynamic programming), half of the extra wrist twist goes into the forearm.
##   X="--headless" gd.sh run 100 res://tests/qa_combat_bake.tscn -- [--dry] [--only=kt_jog_f] [--v]       Run again whenever a clip library changes (a changed length is skipped at load).
const ST := 24; const SETS := [["player", ["loco", "ls", "gskt"]], ["bones", ["bones"]], ["vigil", ["vigil"]], ["cantor", ["cantor"]], ["boss", ["boss1", "boss2"]]]
var A := {}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	AnimDB.raw = true; var out := {}
	for q: Array in SETS:
		var r := ActorRig.new(); add_child(r); r.setup(q[0], q[1]); var caps := []
		for h: Dictionary in r.info.get("hurtboxes", []): if h.bone in ["spine_01", "spine_02", "spine_03"]: caps.append([h.bone, _v(h.a), _v(h.b), float(h.r)])
		if caps.is_empty(): caps = [["spine_03", Vector3(-0.06, -0.05, 0), Vector3(0.06, -0.05, 0), 0.13], ["spine_01", Vector3(-0.05, 0, 0), Vector3(0.05, 0, 0), 0.12]]
		for l: String in q[1]:
			for c: String in AnimDB.lib(l).get_animation_list():
				if A.has("only") and not c in String(A.only).split(","): continue
				for s: String in ["_r", "_l"]:
					var t := _solve(AnimDB.lib(l).get_animation(c), r, caps, s, c)
					if not t.is_empty(): (out.get_or_add(l, {}) as Dictionary).get_or_add(c, {}).merge(t)
		r.queue_free()
	if not A.has("dry") and not A.has("only"): var f := FileAccess.open("res://core/anim/arms.bin", FileAccess.WRITE); f.store_var(out); f.close(); print("saved arms.bin, clips: ", out.keys().map(func(k: String) -> String: return "%s %d" % [k, out[k].size()]))
	get_tree().quit()
static func _v(a: Array) -> Vector3: return Vector3(a[0], a[1], a[2])
static func _twist(q: Quaternion, ax: Vector3) -> float: var v := Vector3(q.x, q.y, q.z).dot(ax); return wrapf(2.0 * atan2(v, q.w), -PI, PI)
func _pen(U: Vector3, E: Vector3, H: Vector3, cs: Array) -> float: # deepest point of the arm inside the torso; near the wrist less matters
	var w := 0.0
	for k: Array in [[U.lerp(E, 0.55), 0.03], [U.lerp(E, 0.78), 0.045], [E, 0.05], [E.lerp(H, 0.25), 0.04], [E.lerp(H, 0.5), 0.025]]:
		for c: Array in cs: w = maxf(w, float(c[2]) + float(k[1]) - Geometry3D.get_closest_point_to_segment(k[0], c[0], c[1]).distance_to(k[0]))
	return w
func _solve(a: Animation, r: ActorRig, caps: Array, s: String, name_: String) -> Dictionary:
	var sk := r.skeleton; var ti := {}; var B := ["root", "pelvis", "spine_01", "spine_02", "spine_03", "clavicle" + s, "upperarm" + s, "lowerarm" + s, "hand" + s]
	for b: String in B.slice(6): ti[b] = a.find_track(NodePath("Armature/Skeleton3D:" + b), Animation.TYPE_ROTATION_3D); if ti[b] < 0: return {}
	var N := a.track_get_key_count(ti["upperarm" + s]); if N < 3: return {}
	var loop := a.loop_mode != Animation.LOOP_NONE; var ms := sk.motion_scale; var fr: Array = []; var worst := 0.0; var bad := 0
	for i in N:
		var t := a.track_get_key_time(ti["upperarm" + s], i); var cs: Array = []
		for c: Array in caps: var g := AnimDB.fk(a, sk, B.slice(0, B.find(c[0]) + 1), t); cs.append([g * (c[1] / ms), g * (c[2] / ms), float(c[3]) / ms])
		var P := AnimDB.fk(a, sk, B.slice(0, 6), t); var U := AnimDB.fk(a, sk, B.slice(0, 7), t); var E := AnimDB.fk(a, sk, B.slice(0, 8), t); var H := AnimDB.fk(a, sk, B, t); var ch := AnimDB.fk(a, sk, B.slice(0, 5), t).basis
		fr.append({"P": P.basis.get_rotation_quaternion(), "U": U, "E": E, "H": H, "cs": cs, "up": ch.y, "n": (H.origin - U.origin).normalized()}); var p := _pen(U.origin, E.origin, H.origin, cs); worst = maxf(worst, p); if p > 0.06: bad += 1
	if worst < 0.12 or bad < 3: return {}
	# dynamic programming over the swing angle
	var rh := sk.get_bone_rest(sk.find_bone("hand" + s)).basis.get_rotation_quaternion(); var cost: Array[PackedFloat32Array] = []; var tw0: PackedFloat32Array = []
	for f: Dictionary in fr:
		var row := PackedFloat32Array(); var U: Vector3 = f.U.origin; var E: Vector3 = f.E.origin; var H: Vector3 = f.H.origin; var off := (E - U).slide(f.n).length(); var qe: Quaternion = f.E.basis.get_rotation_quaternion(); var qh: Quaternion = f.H.basis.get_rotation_quaternion()
		tw0.append(_twist(rh.inverse() * qe.inverse() * qh, Vector3.UP))
		for j in ST:
			var ph := _ph(j); var R := Quaternion(f.n, ph); var e := U + R * (E - U); var tw := _twist(rh.inverse() * (R * qe).inverse() * qh, Vector3.UP); var hi := maxf(0.0, (e - U).dot(f.up) - maxf(0.0, (E - U).dot(f.up)))
			row.append(pow(maxf(0.0, _pen(U, e, H, f.cs) - 0.055) / 0.03, 2.0) + 0.45 * pow(ph / 1.05, 2.0) * smoothstep(0.02, 0.08, off) + pow(maxf(0.0, absf(tw) - maxf(1.15, absf(tw0[-1]))) / 0.3, 2.0) * 1.2 + pow(hi / 0.06, 2.0) * 0.5 + (1e4 if absf(ph) > 2.2 else 0.0))
		cost.append(row)
	var M := N * (3 if loop else 1) - (2 if loop else 0); var acc: Array[PackedFloat32Array] = [cost[0].duplicate()]; var from: Array[PackedInt32Array] = [PackedInt32Array()]
	for i in range(1, M):
		var row := PackedFloat32Array(); var fm := PackedInt32Array(); var c := cost[i % (N - 1)] if loop else cost[i]
		for j in ST:
			var b := INF; var bk := 0
			for k in ST:
				var dj := absi(j - k); dj = mini(dj, ST - dj)
				if dj > 3: continue
				var x := acc[-1][k] + 0.55 * dj * dj
				if x < b: b = x; bk = k
			row.append(b + c[j]); fm.append(bk)
		acc.append(row); from.append(fm)
	var j0 := 0
	for j in ST: if acc[-1][j] < acc[-1][j0]: j0 = j
	var path: Array[float] = []; path.resize(M)
	for i in range(M - 1, -1, -1): path[i] = _ph(j0); if i > 0: j0 = from[i][j0]
	for i in range(1, M): path[i] = path[i - 1] + wrapf(path[i] - path[i - 1], -PI, PI)
	for it in 3: # smooth, two frames either way
		var q := path.duplicate()
		for i in M: var w := 0.0; var v := 0.0; for o in range(-3, 4): var g := exp(-o * o / 4.5); v += q[clampi(i + o, 0, M - 1)] * g; w += g; if o == 3: path[i] = v / w
	var o0 := N - 1 if loop else 0; var qu := PackedFloat32Array(); var ql := PackedFloat32Array(); var qh2 := PackedFloat32Array(); var after := 0.0; var most := 0.0; var twm := 0.0
	for i in N:
		var f: Dictionary = fr[i]; var ph := path[o0 + i]; if loop and i == N - 1: ph = path[o0]
		var R := Quaternion(f.n, ph); var U: Vector3 = f.U.origin; var E: Vector3 = U + R * (f.E.origin - U); var H: Vector3 = f.H.origin; after = maxf(after, _pen(U, E, H, f.cs)); most = maxf(most, absf(wrapf(ph, -PI, PI)))
		var gu: Quaternion = R * f.U.basis.get_rotation_quaternion(); var gl: Quaternion = R * f.E.basis.get_rotation_quaternion(); var gh: Quaternion = f.H.basis.get_rotation_quaternion(); var tw := _twist(rh.inverse() * gl.inverse() * gh, Vector3.UP); twm = maxf(twm, absf(tw))
		gl = Quaternion((H - E).normalized(), wrapf(tw - tw0[i], -PI, PI) * 0.5) * gl
		for z: Array in [[qu, (f.P as Quaternion).inverse() * gu], [ql, gu.inverse() * gl], [qh2, gl.inverse() * gh]]: var x: Quaternion = (z[1] as Quaternion).normalized(); z[0].append_array([x.x, x.y, x.z, x.w])
	if after > worst * 0.78: print("%-14s%s  left alone: %.3f -> %.3f" % [name_, s, worst, after]); return {}
	print("%-14s%s  deepest %.3f (%d of %d frames) -> %.3f   swing up to %3.0f deg   wrist twist %.0f -> %.0f" % [name_, s, worst, bad, N, after, rad_to_deg(most), rad_to_deg(Array(tw0).map(func(x: float) -> float: return absf(x)).max()), rad_to_deg(twm)])
	if A.has("v"): print("   swing ", path.slice(o0, o0 + N).map(func(x: float) -> int: return int(rad_to_deg(x))))
	return {"upperarm" + s: qu, "lowerarm" + s: ql, "hand" + s: qh2}
static func _ph(j: int) -> float: return wrapf(TAU * j / ST, -PI, PI)
