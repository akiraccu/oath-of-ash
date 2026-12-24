class_name CinePose extends SkeletonModifier3D
## A film pose on top of a clip: turns bones by degrees round axes of the actor (x = his left, y = up, z = his front), all scaled by `k`. Hands keep their direction when the arm is listed with a counter turn.
## `turns` = [[bone, axis, degrees], ...] in the order parent before child. Remove the node (or set k = 0) and the clip is untouched.
## `reach` = {"l": [wrist, finger direction, palm normal], "r": [...]} in actor space, scaled by `kr`: the arms bring both hands there (two bone solve, elbows down and out) and the fingers open to a shallow bowl.
var k := 0.0; var turns: Array = []; var kr := 0.0; var reach := {}
static func on(rig: ActorRig, t: Array) -> CinePose:
	var m := CinePose.new(); m.turns = t; rig.skeleton.add_child(m); rig.skeleton.move_child(m, rig.mods.get_index() + 1); return m
func _process_modification_with_delta(_d: float) -> void:
	var s := get_skeleton()
	if s == null: return
	if k > 0.001: _turn(s)
	if kr > 0.001: for h: String in reach: _reach(s, h, reach[h])
func _turn(s: Skeleton3D) -> void:
	for q: Array in turns:
		var b := s.find_bone(q[0])
		if b < 0: continue
		var g := s.get_bone_global_pose(b).basis.get_rotation_quaternion(); var p := s.get_bone_parent(b); var pg := s.get_bone_global_pose(p).basis.get_rotation_quaternion() if p >= 0 else Quaternion.IDENTITY
		s.set_bone_pose_rotation(b, (pg.inverse() * Quaternion(q[1] as Vector3, deg_to_rad(float(q[2]) * k)) * g).normalized())

static func _pos(s: Skeleton3D, n: String) -> Vector3: return s.get_bone_global_pose(s.find_bone(n)).origin
## Turns a bone by `r` (actor space) on top of what it does now, by the share w.
static func _spin(s: Skeleton3D, n: String, r: Quaternion, w: float) -> void:
	var b := s.find_bone(n); var g := s.get_bone_global_pose(b).basis.get_rotation_quaternion(); var pg := s.get_bone_global_pose(s.get_bone_parent(b)).basis.get_rotation_quaternion(); s.set_bone_pose_rotation(b, (pg.inverse() * Quaternion.IDENTITY.slerp(r, w) * g).normalized())
static func _arc(a: Vector3, b: Vector3) -> Quaternion: var u := a.normalized(); var v := b.normalized(); return Quaternion(u, v) if u.dot(v) > -0.999 else Quaternion(Vector3.UP, PI)
func _reach(s: Skeleton3D, h: String, q: Array) -> void:
	var U := "upperarm_" + h; var L := "lowerarm_" + h; var H := "hand_" + h; var a := _pos(s, U); var e := _pos(s, L); var w := _pos(s, H); var la := a.distance_to(e); var lb := e.distance_to(w); var side := 1.0 if h == "l" else -1.0
	var t: Vector3 = w.lerp(q[0], kr); var d := t - a; var D := clampf(d.length(), 0.05, (la + lb) * 0.995); d = d.normalized(); var x := (la * la - lb * lb + D * D) / (2.0 * D); var pole := Vector3(side * 0.55, -1.0, -0.25); pole = (pole - d * pole.dot(d)).normalized(); var elbow := a + d * x + pole * sqrt(maxf(la * la - x * x, 0.0))
	_spin(s, U, _arc(e - a, elbow - a), 1.0 if kr >= 1.0 else kr); e = _pos(s, L); w = _pos(s, H); _spin(s, L, _arc(w - e, a + d * D - e), 1.0 if kr >= 1.0 else kr); w = _pos(s, H)
	var f := (_pos(s, "middle_01_" + h) - w).normalized(); var ip := (_pos(s, "pinky_01_" + h) - _pos(s, "index_01_" + h)).normalized(); var n0 := f.cross(ip).normalized() * -side; var B0 := Basis(f, n0, f.cross(n0)); var f1 := (q[1] as Vector3).normalized(); var n1 := (q[2] as Vector3); n1 = (n1 - f1 * n1.dot(f1)).normalized(); _spin(s, H, (Basis(f1, n1, f1.cross(n1)) * B0.transposed()).get_rotation_quaternion(), kr)
	for c: String in ["index", "middle", "ring", "pinky"]:
		for i in 3:
			var b := "%s_0%d_%s" % [c, i + 1, h]; var nx := ("%s_0%d_%s" % [c, i + 2, h]) if i < 2 else "%s_04_leaf_%s" % [c, h]; var to: Vector3 = (f1 + n1 * float([0.12, 0.42, 0.75][i])).normalized(); _spin(s, b, _arc(_pos(s, nx) - _pos(s, b), to), kr)
