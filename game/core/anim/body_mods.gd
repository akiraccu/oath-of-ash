class_name BodyMods extends SkeletonModifier3D
## Procedural layer after blending, in this order: upper-body layer held in MODEL space (the guard does not swing with the hips), hit flinch, lean and
## weight springs, look-at, legs (stride length, planted feet with real corrective steps, slopes and stairs), off hand on two-handed hilts, final pose capture.
var rig: ActorRig
var plant := false                 ## feet that touch the ground stay where they are (world space) and step after the body instead of sliding
var plant_max := 0.17              ## how far (m) the body may drift off a planted foot before it steps
var sway := 0.0                    ## 0..1 idle weight shift
var breath := 0.0                  ## 0..1 extra breathing (exhaustion)
var dip := 0.0; var _dipv := 0.0   ## crouch spring (m, positive = lower): landings, blocks, stops. Kick it with kick_dip().
var body_off := Vector3.ZERO       ## extra pelvis offset in actor space (m)
var up_keep := 0.85                ## how much of the upper layer's own chest orientation is kept while the hips turn
var look_at_point := Vector3.INF; var look_weight := 0.0; var _look := Vector2.ZERO
var thrust_at := Vector3.INF; var thrust_w := 0.0   ## world point the held blade must pass through (criticals), and how much
var pull := Vector3.ZERO           ## weapon hand displaced by so much (actor space, metres of a man): a blow that is held back is drawn further, the shoulder goes with it
var _pull := Vector3.ZERO; var _kick := Vector3.ZERO; var _kickv := Vector3.ZERO ## the same as a spring: a blade thrown back by a shield
var meet_at := Vector3.INF; var meet_w := 0.0; var meet_from := Vector3.ZERO ## world point the shield goes to (parry, block), how much, and its middle in the frame of its socket
var foot_ik := false; var _foot_w := 0.0; var _fo := [0.0, 0.0]; var _fnm: Array[Vector3] = [Vector3.UP, Vector3.UP]; var _drop := 0.0
var offhand := false; var offhand_y := -0.22; var _oh_t := 0.0; var _slide := 0.0; var _oh_w := 0.0
var lean := Vector2.ZERO           ## x = roll into turns, y = pitch with acceleration (radians)
var _fl := Vector3.ZERO; var _flv := Vector3.ZERO
var final_xf: Array[Transform3D] = []
var _b := {}
func idx(n: StringName) -> int:
	if not _b.has(n): _b[n] = get_skeleton().find_bone(n)
	return _b[n]
func flinch(axis_local: Vector3, strength: float) -> void: _flv += axis_local * strength
func kick_arm(v: Vector3) -> void: _kickv += v ## m/s
func _drawn(s: Skeleton3D, d: float, sc: float) -> void:
	if _kick.length_squared() + _kickv.length_squared() > 1e-7:
		var fd := minf(d, 0.05); var n := maxi(1, ceili(fd / 0.0084))
		for i in n: _kickv += (-_kick * 190.0 - _kickv * 20.0) * fd / n; _kick += _kickv * fd / n
	_pull = _pull.lerp(pull, 1.0 - exp(-20.0 * d)); var p := (_pull + _kick).limit_length(0.5)
	if p.length() > 0.002:
		for r: Array in [[&"spine_02", 0.4], [&"spine_03", 0.5]]: _rot_model(s, idx(r[0]), Quaternion(Vector3.UP, clampf(p.z * r[1], -0.24, 0.24)))
		var h := idx(&"hand_r"); _two_bone(s, idx(&"upperarm_r"), idx(&"lowerarm_r"), h, s.get_bone_global_pose(h).origin + p * sc * 0.8)
	if meet_w > 0.002 and meet_at != Vector3.INF and idx(&"shield_l") >= 0:
		var c := s.get_bone_global_pose(idx(&"shield_l")) * meet_from; var v := (s.global_transform.affine_inverse() * meet_at - c).limit_length(0.42); _arm(s, s.get_bone_global_pose(idx(&"hand_l")).origin + v * smoothstep(0.0, 1.0, meet_w))
func _rot_model(s: Skeleton3D, b: int, q: Quaternion) -> void: # rotate bone about its joint by q given in MODEL space
	var g := s.get_bone_global_pose(b).basis.get_rotation_quaternion(); var p := s.get_bone_parent(b); var pg := s.get_bone_global_pose(p).basis.get_rotation_quaternion() if p >= 0 else Quaternion.IDENTITY
	s.set_bone_pose_rotation(b, (pg.inverse() * q * g).normalized())
## Everything remembered in the actor's frame turns along when the actor snaps round and the body unwinds behind it.
func _turn_memory(a: float) -> void:
	var U := Vector3.UP; var b := rig.inert.yaw_snap # the blade's own limits count for its whole turn: only the snap is taken out
	if b != 0.0: _bo = _bo.rotated(U, b); _bv = _bv.rotated(U, b); _bt = _bt.rotated(U, b)
	_fl = _fl.rotated(U, a); _flv = _flv.rotated(U, a); _kick = _kick.rotated(U, a); _kickv = _kickv.rotated(U, a)
	for k in 2: _fg[k] = _fg[k].rotated(U, a); _fgo[k] = _fgo[k].rotated(U, a)
	var c := cos(a); var n := sin(a); var m := _wm; _wm = Vector3(c * c * m.x + 2.0 * c * n * m.y + n * n * m.z, -c * n * m.x + (c * c - n * n) * m.y + c * n * m.z, n * n * m.x - 2.0 * c * n * m.y + c * c * m.z)
func kick_dip(v: float) -> void: _dipv += v     ## metres per second downwards
var _life := 0.0; var _breath_t := 0.0
## Upper-body layer: the chest takes its orientation from the layer's own clip, not from the hips below it. Runs on the raw pose, before the inertializer, so that taking
## the guard up, dropping it or spinning out of it is blended like everything else.
func chest_layer(s: Skeleton3D) -> void:
	if rig == null or rig.up_clip == &"" or rig.clip != &"": return
	var c2 := idx(&"spine_02"); var cq := s.get_bone_global_pose(c2).basis.get_rotation_quaternion(); var q := AnimDB.fk(rig.tree.get_animation(rig._path(rig.up_clip)), s, ["root", "pelvis", "spine_01", "spine_02"], rig.up_time).basis.get_rotation_quaternion(); _rot_model(s, c2, Quaternion.IDENTITY.slerp((q * cq.inverse()).normalized(), up_keep))
func _process_modification_with_delta(d: float) -> void:
	var s := get_skeleton()
	if s == null or rig == null: return
	var sc := rig.body_scale; var ys := rig.inert.yaw_step
	if ys != 0.0: _turn_memory(ys)
	# flinch: critically damped-ish spring on the spine
	if _fl.length_squared() + _flv.length_squared() > 1e-7:
		var fd := minf(d, 0.05); var fs := maxi(1, ceili(fd / 0.0084))
		for i in fs: _flv += (-_fl * 260.0 - _flv * 19.0) * fd / fs; _fl += _flv * fd / fs
		var l := _fl.length()
		if l > 1e-4:
			for n: StringName in [&"spine_01", &"spine_02", &"spine_03", &"neck_01"]: _rot_model(s, idx(n), Quaternion(_fl / l, minf(l, 0.9) * (0.3 if n != &"neck_01" else -0.22)))
	_life += d; _breath_t += d * lerpf(1.5, 4.4, breath); var br := sin(_breath_t) * breath
	var lx := lean.x + sin(_life * 0.71 + 1.0) * 0.012 * sway; var ly := lean.y + br * 0.028
	if absf(lx) + absf(ly) > 1e-4:
		for q: Array in [[&"spine_01", 0.55], [&"spine_03", 0.45]]: _rot_model(s, idx(q[0]), Quaternion(Vector3.RIGHT, ly * q[1]) * Quaternion(Vector3.BACK, lx * q[1]))
		if absf(ly) > 1e-3: _rot_model(s, idx(&"neck_01"), Quaternion(Vector3.RIGHT, -ly * 0.6))
	if absf(br) > 0.01:
		for n: StringName in [&"clavicle_l", &"clavicle_r"]: _rot_model(s, idx(n), Quaternion(Vector3.BACK, (0.05 if n == &"clavicle_l" else -0.05) * maxf(0.0, -br)))
	var hd := minf(d, 0.05); var sub := ceili(hd / 0.0084) # springs in fixed small steps: same motion at any frame rate
	for i in sub: _dipv += (-dip * 210.0 - _dipv * 19.0) * hd / maxi(sub, 1); dip += _dipv * hd / maxi(sub, 1)
	# look at
	var want := Vector2.ZERO
	if look_weight > 0.01 and look_at_point != Vector3.INF:
		var hp := s.get_bone_global_pose(idx(&"Head")).origin; var v := s.global_transform.affine_inverse() * look_at_point - hp
		if v.z > -0.3 * v.length(): want = Vector2(clampf(atan2(v.x, v.z), -1.15, 1.15), clampf(-atan2(v.y, Vector2(v.x, v.z).length()), -0.6, 0.6)) * look_weight
	_look = _look.lerp(want, 1.0 - exp(-7.0 * d))
	if _look.length_squared() > 1e-5:
		for p: Array in [[&"spine_03", 0.18], [&"neck_01", 0.32], [&"Head", 0.5]]: _rot_model(s, idx(p[0]), Quaternion(Vector3.UP, _look.x * p[1]) * Quaternion(Vector3.RIGHT, _look.y * p[1]))
	if thrust_w > 0.001 and thrust_at != Vector3.INF and idx(&"weapon_r") >= 0: # bend the thrust so that the blade really enters the body in front of it, whatever that body's size
		for r: Array in [[&"spine_03", 0.35], [&"upperarm_r", 1.0]]:
			var T := s.global_transform.affine_inverse() * thrust_at; var o := s.get_bone_global_pose(idx(r[0])).origin; var w := s.get_bone_global_pose(idx(&"weapon_r")); var ax := w.basis.y.normalized(); var P := w.origin + ax * clampf((T - w.origin).dot(ax), 0.1, 3.0); var q := _arc((P - o).normalized(), (T - o).normalized())
			var an := 2.0 * acos(clampf(absf(q.w), 0.0, 1.0)); if an > 0.001: _rot_model(s, idx(r[0]), Quaternion.IDENTITY.slerp(q, minf(1.0, 0.5 / an) * float(r[1]) * thrust_w))
	_legs(s, d, sc); _drawn(s, d, sc)
	_blade(s, d, sc)
	# off hand to hilt
	var hw := idx(&"weapon_r"); var hl := idx(&"hand_l")
	if offhand and hw >= 0:
		var w := s.get_bone_global_pose(hw); var sock := s.get_bone_rest(idx(&"weapon_l")); var handx := s.get_bone_global_pose(hl)
		# the CLIP decides whether the hand is on the hilt (blended poses lie during a transition); the hand then travels there, or stays there through any switch
		rig.inert.grip = [hw, hl, Vector3(0, offhand_y, 0)]; _oh_t = move_toward(_oh_t, clampf(1.0 - (rig.inert.raw_gap - 0.16 * sc) / (0.1 * sc), 0.0, 1.0), d * 6.0); _oh_w = smoothstep(0.0, 1.0, _oh_t)
		if _oh_w > 0.005:
			var sh := idx(&"upperarm_l"); var ln := s.get_bone_rest(idx(&"lowerarm_l")).origin.length() + s.get_bone_rest(hl).origin.length(); var y := offhand_y
			var over := (handx.origin + w * Vector3(0, y, 0) - (handx * sock).origin).distance_to(s.get_bone_global_pose(sh).origin) - ln * 0.955
			if over > 0.0: # too far for a relaxed elbow: the shoulder follows, then the hand chokes up on the grip
				var cl := idx(&"clavicle_l"); var c0 := s.get_bone_global_pose(cl).origin; var a := s.get_bone_global_pose(sh).origin - c0; var t := (w * Vector3(0, y, 0) - c0).normalized(); var ang := minf(over / maxf(a.length(), 0.05), 0.34) * _oh_w; var ax := a.normalized().cross(t)
				if ax.length() > 0.01: _rot_model(s, cl, Quaternion(ax.normalized(), ang)); handx = s.get_bone_global_pose(hl)
				over = (handx.origin + w * Vector3(0, y, 0) - (handx * sock).origin).distance_to(s.get_bone_global_pose(sh).origin) - ln * 0.965
			_slide = lerpf(_slide, clampf(over * 1.3, 0.0, 0.075 * sc), 1.0 - exp(-14.0 * d)); y = minf(y + _slide, -0.085 * sc)
			_arm(s, handx.origin + (w * Vector3(0, y, 0) - (handx * sock).origin) * _oh_w)
	else: _oh_w = 0.0; _oh_t = 0.0
	_helpers(s)
	final_xf.resize(s.get_bone_count())
	for i in rig.capture: final_xf[i] = s.get_bone_global_pose(i)
	rig._on_pose_ready.call_deferred()
## A held blade is heavy and never enters the floor. Its direction (actor space) follows the pose exactly as long as the pose moves within what a blade of that length can do;
## in tumbles and hard switches it takes the direct way at limited speed and acceleration instead of being flung round by the trunk, and close to the ground it skims along above it.
var blade_l := 0.0; var blade_w := 0.0   ## held blade length in m (0 = off), how strictly this holds
var _bo := Vector3.UP; var _bv := Vector3.ZERO; var _bt := Vector3.UP; var _bon := false; var _bneed := 0.0; var tumble := false
static func _dir(az: float, el: float) -> Vector3: return Vector3(sin(az) * cos(el), sin(el), cos(az) * cos(el))
static func _soft(k: float, m: float) -> float: return (k + sqrt(k * k + m)) * 0.5
func _blade(s: Skeleton3D, d: float, sc: float) -> void:
	if blade_l <= 0.0: _bon = false; return
	if d <= 0.0: return
	var L := blade_l * sc; var hw := idx(&"weapon_r"); var w := s.get_bone_global_pose(hw); var u := w.basis.y.normalized(); var need := _need(s, w.origin, _bo if _bon and blade_w > 0.0 else u, L, sc, d)
	var g := u.slerp(rig.inert.own_dir, rig.inert.left) if tumble and u.dot(rig.inert.own_dir) > -0.98 else u # a roll: the blade makes for the side at once and does not turn over with the trunk
	var T := _dir(atan2(g.x, g.z), need + _soft(asin(clampf(g.y, -1.0, 1.0)) - need, 0.02)) # soft contact: the tip slows down before it touches
	if not _bon: _bon = true; _bo = T; _bt = T; _bv = Vector3.ZERO; _bneed = need
	var am := 450.0 / blade_l; var vm := sqrt(480.0 / blade_l); var dn := clampf((need - _bneed) / d, -12.0, 12.0); _bneed = need
	if blade_w <= 0.0: # an attack owns the blade: it is only kept out of the ground (steps, slopes); its motion is remembered, so that taking over again is seamless
		var eu := asin(clampf(u.y, -1.0, 1.0)); var up := minf(need + _soft(eu - need, 0.003) - eu, 1.1); var o := u
		if up > 0.004 and need > -0.95 and Vector2(u.x, u.z).length() > 0.2: o = _dir(atan2(u.x, u.z), eu + up); _aim(s, hw, _arc(u, o))
		_bv = ((o - _bo) / d).limit_length(vm * 1.6); _bv -= o * _bv.dot(o); _bo = o; _bt = T; return
	var ff := (T - _bt) / d; _bt = T
	if ff.length() > vm * 1.6: ff = Vector3.ZERO # the target flipped round under the vertical
	var n := maxi(1, ceili(d / 0.0084)); var h := d / n
	for i in n:
		var ang := _bo.angle_to(T); var E := (T - _bo * _bo.dot(T)).normalized() * ang; var eo := asin(clampf(_bo.y, -1.0, 1.0))
		if ang > 0.15 and (asin(clampf((_bo + T).normalized().y, -1.0, 1.0)) < need or ang > 2.9): # the short way leads through the floor: go round
			var ao := atan2(_bo.x, _bo.z); var ta := Vector3(cos(ao), 0, -sin(ao)); var da := wrapf(atan2(T.x, T.z) - ao, -PI, PI)
			if absf(da) > 2.5 and _bv.dot(ta) * da < 0.0: da -= signf(da) * TAU
			E = ta * da * cos(eo) + ta.cross(_bo).normalized() * -(asin(T.y) - eo)
		var x := E.length(); var v := ff - _bo * ff.dot(_bo)
		if x > 1e-4: v += E / x * minf(vm, minf(18.0 * x, sqrt(1.6 * am * x)))
		_bv += (v.limit_length(vm * 1.2) - _bv).limit_length(am * h); var te := (Vector3.UP - _bo * _bo.y).normalized(); var sink := _bv.dot(te) - dn; var may := -sqrt(1.5 * am * maxf(eo - need, 0.0)) # brakes before it reaches the ground
		if sink < may: _bv += te * (may - sink)
		var o2 := (_bo + _bv * h).normalized(); _bv -= o2 * _bv.dot(o2); _bo = o2
	var el := asin(clampf(_bo.y, -1.0, 1.0)); var ao2 := atan2(_bo.x, _bo.z)
	if el < need - 0.05: _bo = _dir(ao2, need - 0.05); el = need - 0.05
	var q := _arc(u, _bo if el > need + 0.3 else _dir(ao2, need + _soft(el - need, 0.002)))
	if blade_w < 1.0: q = Quaternion.IDENTITY.slerp(q, blade_w)
	_aim(s, hw, q)
func _aim(s: Skeleton3D, hw: int, q: Quaternion) -> void: # the wrist takes what a wrist can take, the rest turns in the fist
	var an := 2.0 * acos(clampf(absf(q.w), 0.0, 1.0))
	if an > 0.002: var h1 := Quaternion.IDENTITY.slerp(q, minf(0.45, 0.75 / an)); _rot_model(s, idx(&"hand_r"), h1); _rot_model(s, hw, q * h1.inverse())
var _gh := [0.0, 0.0]
## Lowest elevation at which the blade clears the real ground below its tip and its middle.
func _need(s: Skeleton3D, at: Vector3, dir: Vector3, L: float, sc: float, d: float) -> float:
	var X := s.global_transform; var m := -0.99; var us := X.basis.get_scale().y; var sp := s.get_world_3d().direct_space_state
	for k in 2:
		var q: float = [1.0, 0.6][k]; var v := X * (at + dir * L * q); var h := 0.0; var o := X.origin.y
		if v.y - o < 0.9 * sc:
			var r := sp.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(v.x, o + 0.95 * sc, v.z), Vector3(v.x, o - 0.9 * sc, v.z), 1))
			if r and r.normal.y > 0.6: h = (r.position.y - o) / us
			elif r.is_empty(): h = -0.9
		_gh[k] = move_toward(_gh[k], h, (8.0 if blade_w > 0.0 else 18.0) * d) # edges of steps and stones lift the blade quickly, not at once
		m = maxf(m, (_gh[k] + 0.035 * sc - at.y) / (L * q))
	return asin(clampf(m, -0.99, 0.75))
## Rigid plates that follow half of their joint (char json `drivers`) and a fixed fist around thick hilts (`grip.rotations`).
var _drv: Array = []; var _grip: Array = []; var _hl := false; var grip_l := false
func _helpers(s: Skeleton3D) -> void:
	if not _hl:
		_hl = true
		for q: Dictionary in rig.info.get("drivers", []):
			var bi := s.find_bone(q.bone); var di := s.find_bone(q.driver)
			if bi >= 0 and di >= 0: _drv.append([bi, di, s.get_bone_rest(di).basis.get_rotation_quaternion(), s.get_bone_rest(bi).basis.get_rotation_quaternion(), float(q.amount)])
		var gr: Dictionary = (rig.info.get("grip", {}) as Dictionary).get("rotations", {})
		for n: String in gr: if s.find_bone(n) >= 0: _grip.append([s.find_bone(n), Quaternion(gr[n][0], gr[n][1], gr[n][2], gr[n][3]).normalized(), n.ends_with("_l")])
	for q: Array in _drv: s.set_bone_pose_rotation(q[0], q[3] * Quaternion.IDENTITY.slerp((q[2] as Quaternion).inverse() * s.get_bone_pose_rotation(q[1]), q[4]))
	for q: Array in _grip: if not q[2] or grip_l or (offhand and _oh_w > 0.5): s.set_bone_pose_rotation(q[0], q[1])
func _arm(s: Skeleton3D, target: Vector3) -> void: _two_bone(s, idx(&"upperarm_l"), idx(&"lowerarm_l"), idx(&"hand_l"), target)
func _two_bone(s: Skeleton3D, a: int, b: int, c: int, target: Vector3) -> void: # keeps the animated bend plane and the end bone's orientation
	var A := s.get_bone_global_pose(a); var B := s.get_bone_global_pose(b); var C := s.get_bone_global_pose(c); var cq := C.basis.get_rotation_quaternion()
	var l1 := A.origin.distance_to(B.origin); var l2 := B.origin.distance_to(C.origin); var v := target - A.origin; var L := clampf(v.length(), absf(l1 - l2) + 0.001, (l1 + l2) * 0.999); var u := v.normalized()
	var bend := (B.origin - A.origin); bend = bend - u * bend.dot(u)
	if bend.length() < 0.001: bend = A.basis.z
	bend = bend.normalized(); var ca := clampf((l1 * l1 + L * L - l2 * l2) / (2.0 * l1 * L), -1.0, 1.0); var e := A.origin + u * l1 * ca + bend * l1 * sqrt(1.0 - ca * ca)
	_rot_model(s, a, _arc((B.origin - A.origin).normalized(), (e - A.origin).normalized()))
	B = s.get_bone_global_pose(b); C = s.get_bone_global_pose(c); _rot_model(s, b, _arc((C.origin - B.origin).normalized(), (A.origin + u * L - B.origin).normalized()))
	s.set_bone_pose_rotation(c, (s.get_bone_global_pose(b).basis.get_rotation_quaternion().inverse() * cq).normalized())
static func _arc(f: Vector3, t: Vector3) -> Quaternion: return Quaternion(f, t) if f.dot(t) > -0.9999 else Quaternion(Vector3.UP, PI)

# ---------- legs ----------
class Foot:
	var held := false; var at := Vector3.ZERO; var yaw := 0.0      ## planted: ball position (world) and actor yaw when it landed
	var off := Vector3.ZERO; var hy := 0.0; var tw := 0.0                         ## world offset / twist still to be given back after a release
	var step := -1.0; var step_len := 0.0; var step_from := Vector3.ZERO; var step_tw := 0.0; var valid := false; var last := Vector3.ZERO; var pace := 0.0
var _f: Array[Foot] = [Foot.new(), Foot.new()]; var _pw := 0.0; var _actor_yaw := 0.0; var _rest_ball := -1.0; var _pel := 0.0; var _last_o := Vector3.INF
const LEG := [[&"thigh_l", &"calf_l", &"foot_l", &"ball_l"], [&"thigh_r", &"calf_r", &"foot_r", &"ball_r"]]
func feet_reset() -> void:
	for f in _f: f.held = false; f.valid = false; f.off = Vector3.ZERO; f.tw = 0.0; f.step = -1.0
func planted(k: int) -> bool: return _f[k].held
func _legs(s: Skeleton3D, d: float, sc: float) -> void:
	_foot_w = move_toward(_foot_w, 1.0 if foot_ik else 0.0, d * 6.0); _pw = move_toward(_pw, 1.0 if plant else 0.0, d * 7.0)
	var X := s.global_transform; var o := X.origin; var k1 := rig.stride - 1.0 if rig.clip == &"" and rig.moving else 0.0; var sd := rig.stride_dir
	_wm = _wm.lerp(Vector3(sd.x * sd.x, sd.x * sd.y, sd.y * sd.y) * k1, 1.0 - exp(-13.0 * d)); var warp := _wm.length_squared() > 1e-4 # stretch along the travel direction, kept as a matrix so that a change of direction stays smooth
	if _last_o == Vector3.INF or o.distance_to(_last_o) > 1.0: feet_reset()
	_last_o = o
	if _rest_ball < 0.0: _rest_ball = s.get_bone_global_rest(idx(&"ball_l")).origin.y
	var idle := rig.clip == &"" and not rig.moving; var loco := rig.clip == &"" and rig.moving and not rig.loco.is_empty(); var sw := sway * (1.0 if idle else 0.0); _sw = lerpf(_sw, sw, 1.0 - exp(-3.0 * d))
	var po := body_off + Vector3(sin(_life * 0.71) * 0.013 + sin(_life * 0.33 + 2.0) * 0.009, -absf(sin(_life * 0.71)) * 0.004, sin(_life * 0.47) * 0.006) * _sw * sc; po.y -= clampf(dip, -0.02, 0.16) * sc
	if _foot_w <= 0.0 and _pw <= 0.0 and not warp and po.length_squared() < 1e-7: feet_reset(); return
	var inv := X.affine_inverse(); var us := X.basis.get_scale().y; var pel := idx(&"pelvis"); var pg := s.get_bone_global_pose(pel); var yaw := X.basis.get_euler().y; var tg: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]; var tw := [0.0, 0.0]; var lift := [0.0, 0.0]
	var L: Array = [idx(LEG[0][2]), idx(LEG[1][2])]
	if rig.inert.feet.is_empty(): rig.inert.feet = PackedInt32Array([idx(LEG[0][3]), idx(LEG[1][3]), pel])
	var jump := rig.jumps != _jmp or loco != _was_loco; _jmp = rig.jumps; _was_loco = loco
	for k in 2: # animated ankle and ball -> stride -> plant
		var f := _f[k]; var a := s.get_bone_global_pose(L[k]).origin; var ball := s.get_bone_global_pose(idx(LEG[k][3])).origin
		var want := rig.foot_goal(k) - (rig.inert.raw[k] - rig.inert.raw[2] * Vector3(1, 0, 1)) if loco and plant else Vector3.ZERO
		if jump: _fgo[k] = _fg[k] - want # the correction itself never jumps
		_fgo[k] *= exp(-13.0 * d); _fg[k] = want + _fgo[k]; a += _fg[k]; ball += _fg[k]
		if loco and rig.stride < 1.0: var dn := maxf(0.0, ball.y - _rest_ball * 1.3) * (1.0 - rig.stride) * 0.75; a.y -= dn; ball.y -= dn # short steps are also low steps
		if warp: var c := a - pg.origin; var mv := Vector3(c.x * _wm.x + c.z * _wm.y, 0, c.x * _wm.y + c.z * _wm.z); a += mv; ball += mv
		var on := loco and rig.stance(k); var hy := (_rest_ball - ball.y if on and f.held else maxf(0.0, _rest_ball * 0.8 - ball.y)) if plant else 0.0 # blended joints put the sole a little too high or low: standing feet touch, no foot dives
		f.hy = lerpf(f.hy, hy, 1.0 - exp(-24.0 * d)); a.y += f.hy; ball.y += f.hy
		lift[k] = clampf((ball.y - _rest_ball) / (0.12 * sc), 0.0, 1.0); var bw := X * ball; var g := bw; g.y = 0.0
		f.pace = lerpf(f.pace, g.distance_to(f.last) / maxf(d, 0.001), 1.0 - exp(-45.0 * d)) if f.valid else 0.0; f.last = g # a foot that skims over the floor in a dash is not standing
		if _pw > 0.0:
			var down := (on and (f.held or ball.y - _rest_ball < 0.06 * sc)) if loco else ball.y - _rest_ball < (0.05 if f.held else 0.028) * sc and (idle or f.pace < (1.7 if f.held else 0.9) * sc); var err := 0.0; var turn := 0.0
			if f.held:
				var df := f.at - g; turn = wrapf(f.yaw - yaw, -PI, PI); err = df.length() / us
				if not down: f.held = false; f.off = df; f.tw = turn
				else:
					var lim := (0.34 if loco else plant_max) * sc * (1.5 if _f[1 - k].step >= 0.0 else 1.0)
					if err > lim or absf(turn) > 0.62: # the body has left this foot behind: take a real step
						f.held = false; f.step = 0.0; f.step_from = df; f.step_tw = turn; f.step_len = 0.24 if idle else 0.16
					else: f.off = df; f.tw = turn
			elif f.step >= 0.0:
				f.step += d / f.step_len; var e := smoothstep(0.0, 1.0, minf(f.step, 1.0)); f.off = f.step_from * (1.0 - e); f.tw = f.step_tw * (1.0 - e)
				if f.step >= 1.0: f.step = -1.0; f.off = Vector3.ZERO; f.tw = 0.0
			else:
				if down and f.valid: f.held = true; f.at = g + f.off; f.yaw = yaw + f.tw
				else: var q := exp(-13.0 * d); f.off *= q; f.tw *= q
			f.valid = true
		else: f.held = false; f.off = Vector3.ZERO; f.tw = 0.0; f.step = -1.0; f.valid = false
		var up := sin(PI * f.step) * clampf(f.step_from.length() * 0.35 + absf(f.step_tw) * 0.07, 0.025, 0.09) if f.step >= 0.0 else 0.0
		tg[k] = a + inv.basis * (f.off * _pw) + Vector3.UP * up * sc; tw[k] = f.tw * _pw
	# ground height under each foot
	var low := 0.0
	if _foot_w > 0.0:
		var sp := s.get_world_3d().direct_space_state
		for k in 2:
			var w := X * tg[k]; var q := PhysicsRayQueryParameters3D.create(Vector3(w.x, o.y + 0.55 * sc, w.z), Vector3(w.x, o.y - 0.5 * sc, w.z), 1); var h := sp.intersect_ray(q); var off := 0.0; var nm := Vector3.UP
			if h and h.normal.y > 0.6: off = clampf(h.position.y - o.y, -0.38 * sc, 0.42 * sc); nm = h.normal
			_fo[k] = lerpf(_fo[k], off, 1.0 - exp(-18.0 * d)); _fnm[k] = _fnm[k].lerp(nm, 1.0 - exp(-12.0 * d)).normalized(); low = minf(low, _fo[k]); tg[k].y += _fo[k] * _foot_w / us
	else: _fo = [0.0, 0.0]
	_drop = lerpf(_drop, low, 1.0 - exp(-14.0 * d))
	# hips: spring, sway, slope, and low enough for both legs to reach
	pg.origin += po + Vector3.UP * (_drop * _foot_w / us); var need := 0.0
	for k in 2:
		var hip := pg * s.get_bone_rest(idx(LEG[k][0])).origin; var l := _leg_len(s, k); var h := tg[k] - hip; var r2 := h.x * h.x + h.z * h.z; var mx := l * 0.992
		if h.length() > mx: need = maxf(need, -h.y - sqrt(maxf(mx * mx - r2, 0.04)))
	_pel = need if need > _pel else lerpf(_pel, need, 1.0 - exp(-16.0 * d)); pg.origin.y -= minf(_pel, 0.22 * sc)
	s.set_bone_global_pose(pel, pg)
	for k in 2:
		_two_bone(s, idx(LEG[k][0]), idx(LEG[k][1]), L[k], tg[k])
		if absf(tw[k]) > 0.002: _rot_model(s, L[k], Quaternion(Vector3.UP, tw[k]))
		var nl := (X.basis.inverse() * _fnm[k]).normalized()
		if nl.y < 0.999 and _foot_w > 0.0: _rot_model(s, L[k], Quaternion.IDENTITY.slerp(_arc(Vector3.UP, nl), _foot_w * (1.0 - lift[k]) * 0.85)) # a swinging foot ignores the slope
var _fg: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]; var _fgo: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]; var _jmp := 0; var _was_loco := false
var _wm := Vector3.ZERO; var _sw := 0.0; var _ll := [0.0, 0.0]
func _leg_len(s: Skeleton3D, k: int) -> float:
	if _ll[k] == 0.0: _ll[k] = s.get_bone_rest(idx(LEG[k][1])).origin.length() + s.get_bone_rest(idx(LEG[k][2])).origin.length()
	return _ll[k]
