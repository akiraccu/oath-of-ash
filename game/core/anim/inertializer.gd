class_name Inertializer extends SkeletonModifier3D
## Inertialized blending. On a hard clip switch the old clip stops being evaluated at once; what remains is the per-joint OFFSET (rotation vector) and
## its full angular VELOCITY relative to the new clip, which decay along quintic Hermite curves (zero acceleration at both ends). Pose, velocity and
## acceleration stay continuous for every joint, so any action can interrupt any other at any frame: no pops, no foot mush, no double-weighted poses.
var request := 0.0                ## settle time in seconds; set by ActorRig on every switch
var pre: Callable                 ## (skeleton) shapes the raw incoming pose before anything is measured on it (upper-body layer)
var pre_yaw := 0.0                ## actor node was rotated by -pre_yaw this frame: keep the body where it was and unwind
var yaw_snap := 0.0                ## the snap alone
var yaw_step := 0.0                ## how far the whole body was turned in the actor's frame since the last frame (snap turn and its unwinding): model-space memories turn along
var grip: Array = []; var raw_gap := 9.0 ## [weapon_r, hand_l, grip point on the hilt]: how far the clip itself holds the off hand from the hilt
var feet := PackedInt32Array(); var raw: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO, Vector3.ZERO] ## [ball_l, ball_r, pelvis] of the incoming pose before any smoothing
var _n := 0; var _on := false; var _t := 0.0; var _T := 0.2; var _Tv := 0.12; var _yaw := 0.0; var _yaw_t := 0.0; var _yaw_T := 0.2; var _pelvis := -1; var _valid := false
var _out: Array[Quaternion] = []; var _vel := PackedVector3Array(); var _o := PackedVector3Array(); var _w := PackedVector3Array(); var _use := PackedInt32Array()
var _pp := Vector3.ZERO; var _pv := Vector3.ZERO; var _po := Vector3.ZERO; var _pw := Vector3.ZERO
## The arms that carry the weapon get the time its tip needs: legs and trunk switch as fast as asked, a long blade that has to come round from behind takes a little longer.
var reach := 0.0                  ## blade length in m (0 = nothing in the hand)
var tip_acc := 260.0              ## tip acceleration (m/s2) the settle time of the arms is laid out for
var own_dir := Vector3.UP; var left := 0.0 ## where the incoming clip itself points the weapon (actor space) and how much of the arms' old pose is still to be given back
var _Ta := 0.2; var _arm := PackedByteArray(); var _chain := PackedInt32Array()
func _tip_way(s: Skeleton3D) -> float: # arc the blade tip has to travel from the pose shown last to the new one, in the actor's frame
	var g := Transform3D()
	for b in _chain: g *= Transform3D(Basis(_out[b] if _use.has(b) else s.get_bone_pose_rotation(b)), _pp if b == _pelvis else s.get_bone_pose_position(b))
	var n := s.get_bone_global_pose(_chain[-1]); return g.basis.y.angle_to(n.basis.y) * reach + g.origin.distance_to(n.origin)
var _ahead: Array[Quaternion] = []; var _ahead_p := Vector3.ZERO; var _ahead_dt := 0.0
func _setup(s: Skeleton3D) -> void:
	_n = s.get_bone_count(); _out.resize(_n); _vel.resize(_n); _o.resize(_n); _w.resize(_n); _ahead.resize(_n); _pelvis = s.find_bone("pelvis"); _valid = false; _use.clear(); _arm.clear(); _chain.clear()
	var wb := s.find_bone("weapon_r"); while wb >= 0: _chain.insert(0, wb); wb = s.get_bone_parent(wb)
	for i in _n:
		var b := s.get_bone_name(i)
		_arm.append(1 if b.begins_with("clavicle") or b.begins_with("upperarm") or b.begins_with("lowerarm") or b.begins_with("hand") or b.begins_with("weapon") else 0)
		if not (b.begins_with("cape") or b.begins_with("cloth") or b == "root" or b == "shield_l"): _use.append(i)
static func _rv(q: Quaternion) -> Vector3: # rotation vector, shortest way
	if q.w < 0.0: q = -q
	var v := Vector3(q.x, q.y, q.z); var l := v.length()
	return v * (2.0 * atan2(l, q.w) / l) if l > 1e-6 else v * 2.0
static func _qv(v: Vector3) -> Quaternion:
	var a := v.length()
	if a < 1e-6: return Quaternion.IDENTITY
	var k := sin(a * 0.5) / a; return Quaternion(v.x * k, v.y * k, v.z * k, cos(a * 0.5))
static func _h00(x: float) -> float:
	if x >= 1.0: return 0.0
	return 1.0 - x * x * x * (10.0 - x * (15.0 - 6.0 * x))
static func _h10(x: float) -> float:
	if x >= 1.0: return 0.0
	var x3 := x * x * x; return x - x3 * (6.0 - x * (8.0 - 3.0 * x))
func _loc(s: Skeleton3D, yaw: float) -> Quaternion: # yaw about the actor's up axis, expressed in the pelvis' parent space
	var pp := s.get_bone_parent(_pelvis); var pq := s.get_bone_global_pose(pp).basis.get_rotation_quaternion() if pp >= 0 else Quaternion.IDENTITY; return (pq.inverse() * Quaternion(Vector3.UP, yaw) * pq).normalized()
## Called by the rig with the skeleton holding the NEW clip `dt` ahead of the switch: gives the incoming velocity.
func look_ahead(dt: float) -> void:
	var s := get_skeleton()
	if s == null: return
	if _n != s.get_bone_count(): _setup(s)
	if pre.is_valid(): pre.call(s)
	for i in _use: _ahead[i] = s.get_bone_pose_rotation(i)
	_ahead_p = s.get_bone_pose_position(_pelvis); _ahead_dt = dt
func _process_modification_with_delta(d: float) -> void:
	var s := get_skeleton()
	if s == null: return
	if _n != s.get_bone_count(): _setup(s)
	if pre.is_valid(): pre.call(s)
	var pel := s.get_bone_pose_position(_pelvis)
	if feet.size() == 3: for i in 3: raw[i] = s.get_bone_global_pose(feet[i]).origin
	if grip.size() == 3: raw_gap = (s.get_bone_global_pose(grip[0]) * (grip[2] as Vector3)).distance_to((s.get_bone_global_pose(grip[1]) * s.get_bone_rest(s.find_bone("weapon_l"))).origin)
	var y0 := _yaw * _h00(_yaw_t / _yaw_T); yaw_snap = pre_yaw if _valid else 0.0
	if pre_yaw != 0.0 and _valid: # express last frame's pose in the rotated actor frame
		var cur := _yaw * _h00(_yaw_t / _yaw_T); _yaw = wrapf(cur + pre_yaw, -PI, PI); _yaw_t = 0.0; _yaw_T = lerpf(0.13, 0.25, absf(_yaw) / PI)
		var lc := _loc(s, pre_yaw); _out[_pelvis] = lc * _out[_pelvis]; _pp = lc * _pp; _vel[_pelvis] = lc * _vel[_pelvis]; _pv = lc * _pv
	pre_yaw = 0.0
	if _yaw != 0.0: # eased unwinding of a snap turn
		_yaw_t += d
		if _yaw_t >= _yaw_T: _yaw = 0.0
		else: var lc := _loc(s, _yaw * _h00(_yaw_t / _yaw_T)); s.set_bone_pose_rotation(_pelvis, lc * s.get_bone_pose_rotation(_pelvis)); pel = lc * pel; s.set_bone_pose_position(_pelvis, pel); _ahead[_pelvis] = lc * _ahead[_pelvis]; _ahead_p = lc * _ahead_p
	yaw_step = wrapf(_yaw * _h00(_yaw_t / _yaw_T) - y0, -PI, PI)
	if reach > 0.0 and not _chain.is_empty(): own_dir = s.get_bone_global_pose(_chain[-1]).basis.y.normalized()
	if request > 0.0 and _valid:
		_on = true; _t = 0.0; _T = request * 1.35; _Tv = minf(_T, 0.15); _Ta = _T if reach <= 0.0 or _chain.is_empty() else clampf(sqrt(5.77 * _tip_way(s) / tip_acc), _T, maxf(_T, 0.42))
		var k := 1.0 / _ahead_dt if _ahead_dt > 0.0 else 0.0
		for i in _use:
			var q := s.get_bone_pose_rotation(i); var vt := _rv(_ahead[i] * q.inverse()) * k if k > 0.0 else Vector3.ZERO
			_o[i] = _rv(_out[i] * q.inverse()) + vt * d; _w[i] = (_vel[i] - vt).limit_length(28.0)
		var pt := (_ahead_p - pel) * k if k > 0.0 else Vector3.ZERO; _po = _pp - pel + pt * d; _pw = (_pv - pt).limit_length(6.0)
	request = 0.0; _ahead_dt = 0.0
	if _on:
		_t += d; var ka := _h00(_t / _T); var kb := _Tv * _h10(_t / _Tv); pel += _po * ka + _pw * kb; s.set_bone_pose_position(_pelvis, pel)
		var kaa := _h00(_t / _Ta); left = kaa
		for i in _use:
			var o := _o[i] * (kaa if _arm[i] else ka) + _w[i] * kb
			if o.length_squared() > 1e-8: s.set_bone_pose_rotation(i, _qv(o) * s.get_bone_pose_rotation(i))
		if _t >= maxf(_T, _Ta): _on = false; left = 0.0
	if _valid and d > 1e-5:
		for i in _use: var q := s.get_bone_pose_rotation(i); _vel[i] = _rv(q * _out[i].inverse()) / d; _out[i] = q
		_pv = (pel - _pp) / d
	elif not _valid:
		for i in _use: _out[i] = s.get_bone_pose_rotation(i); _vel[i] = Vector3.ZERO
		_pv = Vector3.ZERO
	_pp = pel; _valid = true
func reset() -> void: _valid = false; _on = false; request = 0.0; pre_yaw = 0.0; _yaw = 0.0
