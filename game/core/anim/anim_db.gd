class_name AnimDB extends RefCounted
## Loads clip libraries (GLB) + event sheets (JSON) once, normalised to the canonical body (pelvis 0.917 m).
const PELVIS := 0.917
static var _libs := {}      ## name -> AnimationLibrary
static var _meta := {}      ## name -> {clip: Dictionary}
static func lib(n: String) -> AnimationLibrary:
	if _libs.has(n): return _libs[n]
	var out := AnimationLibrary.new(); var path := "res://anim/%s.glb" % n
	if not ResourceLoader.exists(path): push_warning("AnimDB: missing " + path); _libs[n] = out; _meta[n] = {}; return out
	var sc: Node = (load(path) as PackedScene).instantiate(); var ap: AnimationPlayer = sc.find_children("*", "AnimationPlayer", true, false)[0]
	var sk: Skeleton3D = sc.find_children("*", "Skeleton3D", true, false)[0]; var k := sk.get_bone_global_rest(sk.find_bone("pelvis")).origin.y / PELVIS
	var js := {}; var jp := "res://anim/%s.json" % n
	if FileAccess.file_exists(jp): js = JSON.parse_string(FileAccess.get_file_as_string(jp))
	for c: StringName in ap.get_animation_list():
		if c == &"RESET": continue
		var a: Animation = ap.get_animation(c)
		if absf(k - 1.0) > 0.005:
			a = a.duplicate(true)
			for t in a.get_track_count():
				if a.track_get_type(t) == Animation.TYPE_POSITION_3D:
					for i in a.track_get_key_count(t): a.track_set_key_value(t, i, a.track_get_key_value(t, i) / k)
		var m: Dictionary = js.get(String(c), {}); m["scale"] = k
		if m.get("loop", false): a.loop_mode = Animation.LOOP_LINEAR
		m["loop"] = a.loop_mode != Animation.LOOP_NONE; m["len"] = a.length; m["root_track"] = a.find_track(^"Armature/Skeleton3D:root", Animation.TYPE_POSITION_3D)
		if m.has("speed"): m["speed"] = float(m.speed) / k
		js[String(c)] = m; out.add_animation(c, a)
	sc.free(); _libs[n] = out; _meta[n] = js; _arms(n, out)
	return out
## Clips whose elbow ran through the rib cage get the corrected arm of core/anim/arms.bin (baked by tests/qa_combat_bake.tscn; hand and weapon stay where the clip has them).
static var raw := false; static var _fix := {}
static func _arms(n: String, L: AnimationLibrary) -> void:
	if raw: return
	# the roll takes the weapon out to the side at once, along the axis he turns about: there the turn hardly moves the tip. (The clip first swung it down past the floor.)
	if n == "loco" and L.has_animation(&"roll"): _hold_arm(L.get_animation(&"roll"), 10)
	if _fix.is_empty(): _fix = FileAccess.open("res://core/anim/arms.bin", FileAccess.READ).get_var() if FileAccess.file_exists("res://core/anim/arms.bin") else {"none": {}}
	var F: Dictionary = _fix.get(n, {})
	for c: String in F:
		if not L.has_animation(c): continue
		var a := L.get_animation(c)
		for b: String in F[c]:
			var q: PackedFloat32Array = F[c][b]; var t := a.find_track(NodePath("Armature/Skeleton3D:" + b), Animation.TYPE_ROTATION_3D)
			if t < 0 or roundi(a.length * 60.0) + 1 != q.size() / 4: push_warning("arms.bin is older than clip " + c); break
			var same := a.track_get_key_count(t) * 4 == q.size() # a joint that never moves has a single key
			if not same: while a.track_get_key_count(t) > 0: a.track_remove_key(t, 0)
			for i in q.size() / 4:
				var v := Quaternion(q[i * 4], q[i * 4 + 1], q[i * 4 + 2], q[i * 4 + 3])
				if same: a.track_set_key_value(t, i, v)
				else: a.rotation_track_insert_key(t, minf(i / 60.0, a.length), v)
static func meta(n: String) -> Dictionary:
	if not _meta.has(n): lib(n)
	return _meta[n]
# ---------- forward kinematics on clips (feet for phase matching, chest for the upper-body layer) ----------
const FEET_N := 48
static var _feet := {}; static var _trk := {}
static func _tracks(a: Animation, sk: Skeleton3D, bones: Array) -> Array: ## [[rotation track or -1, position track or -1, rest], ...]
	var key := [a, bones[-1]]
	if _trk.has(key): return _trk[key]
	var o: Array = []
	for b: String in bones: var np := NodePath("Armature/Skeleton3D:" + b); o.append([a.find_track(np, Animation.TYPE_ROTATION_3D), a.find_track(np, Animation.TYPE_POSITION_3D), sk.get_bone_rest(sk.find_bone(b))])
	_trk[key] = o; return o
static func fk(a: Animation, sk: Skeleton3D, bones: Array, t: float) -> Transform3D: ## model space, canonical body, without root motion
	var x := Transform3D()
	for q: Array in _tracks(a, sk, bones):
		var r: Transform3D = q[2]; var p := r.origin / sk.motion_scale
		if q[1] >= 0: p = a.position_track_interpolate(q[1], t)
		x = x * Transform3D(Basis(a.rotation_track_interpolate(q[0], t)) if q[0] >= 0 else r.basis.orthonormalized(), p)
	return x
## Balls of the feet relative to the pelvis' ground point at FEET_N phases: [l0, r0, l1, r1, ...] (canonical metres).
static func feet(n: StringName, a: Animation, sk: Skeleton3D) -> PackedVector3Array:
	if _feet.has(n): return _feet[n]
	var o := PackedVector3Array()
	for i in FEET_N:
		var t := a.length * i / FEET_N; var c := fk(a, sk, ["root", "pelvis"], t).origin * Vector3(1, 0, 1)
		for d: String in ["_l", "_r"]: o.append(fk(a, sk, ["root", "pelvis", "thigh" + d, "calf" + d, "foot" + d, "ball" + d], t).origin - c)
	_feet[n] = o; return o
static var _stepf := {}
## Which foot (0 left, 1 right) lands at each entry of a clip's `steps` list: the one that has just come down there.
static func step_feet(name: String, anim: Animation, skel: Skeleton3D, steps: Array) -> PackedInt32Array:
	var key := name + str(skel.get_bone_count())
	if _stepf.has(key): return _stepf[key]
	var out := PackedInt32Array()
	for t: Variant in steps:
		var s := [0.0, 0.0]
		for k in 2:
			var d := "_l" if k == 0 else "_r"; var B := ["root", "pelvis", "thigh" + d, "calf" + d, "foot" + d, "ball" + d]; var a := float(t) - 0.09
			if a < 0.0: a = a + anim.length if anim.loop_mode != Animation.LOOP_NONE else 0.0
			var y1 := fk(anim, skel, B, minf(float(t) + 0.015, anim.length)).origin.y; s[k] = fk(anim, skel, B, a).origin.y - y1 - y1 * 1.5 # came down most, stands lowest
		out.append(0 if s[0] >= s[1] else 1)
	_stepf[key] = out; return out
static var _contacts := {}
## When each foot stands on the ground in a gait loop: [left start, left share, right start, right share] of the cycle (start 0..1).
static func contacts(name: String, anim: Animation, skel: Skeleton3D) -> PackedFloat32Array:
	var key := name + str(skel.get_bone_count())
	if _contacts.has(key): return _contacts[key]
	const N := 48; var out := PackedFloat32Array()
	for d: String in ["_l", "_r"]:
		var h := PackedFloat32Array(); var lo := INF
		for i in N: var y := fk(anim, skel, ["root", "pelvis", "thigh" + d, "calf" + d, "foot" + d, "ball" + d], anim.length * i / N).origin.y; h.append(y); lo = minf(lo, y)
		var best := 0; var bl := 0 # longest run on the ground, wrapping
		for i in N:
			if h[i] < lo + 0.022 and h[posmod(i - 1, N)] >= lo + 0.022:
				var n := 0
				while n < N and h[(i + n) % N] < lo + 0.022: n += 1
				if n > bl: bl = n; best = i
		out.append(float(best) / N); out.append(float(bl) / N)
	_contacts[key] = out; return out
static func _hold_arm(a: Animation, f: int) -> void:
	for b: String in ["clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "weapon_r"]:
		var t := a.find_track(NodePath("Armature/Skeleton3D:" + b), Animation.TYPE_ROTATION_3D)
		if t >= 0 and a.track_get_key_count(t) > f: for i in f: a.track_set_key_value(t, i, a.track_get_key_value(t, f))
