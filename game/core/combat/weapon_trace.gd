class_name WeaponTrace extends RefCounted
## Blade capsule fixed to a weapon node (WEAPON FRAME). Owner calls step() once per frame after the final pose.
var owner: Combatant; var node: Node3D; var a := Vector3.ZERO; var b := Vector3(0, 1, 0); var r := 0.06
var active := false; var info: HitInfo; var done := {}; var _pa := Vector3.ZERO; var _pb := Vector3.ZERO; var _has := false
var on_result: Callable ## (target, result, info)
var clash := true; var _clashed := false
func _init(o: Combatant, n: Node3D, hit: Dictionary) -> void:
	owner = o; node = n
	if hit: a = _v(hit.a); b = _v(hit.b); r = hit.r
static func _v(x: Variant) -> Vector3: return x if x is Vector3 else Vector3(x[0], x[1], x[2])
## begin() / end() called from a rig hit event cut the frame at the exact moment of the event (rig.ev_f); called from anywhere else they act at once.
var _f0 := 0.0; var _f1 := 1.0; var _closing := false
func begin(h: HitInfo) -> void: info = h; done.clear(); active = true; _clashed = false; _closing = false; _f0 = owner.rig.ev_f if owner.rig else 0.0; _f1 = 1.0
func end() -> void:
	var f := owner.rig.ev_f if owner.rig else 0.0
	if active and f > 0.0: _closing = true; _f1 = f
	else: active = false; _closing = false
func tip() -> Vector3: return node.global_transform * b
var _px := Transform3D()
func step() -> void:
	if not is_instance_valid(node) or not node.is_inside_tree(): return
	var x := node.global_transform.orthonormalized(); var sc := node.global_basis.get_scale().y; var na := x * (a * sc); var nb := x * (b * sc)
	if active and _has and nb.distance_to(_pb) < 6.0: # not after a teleport
		# the blade turns between two frames: follow the arc (hilt on a line, rotation slerped), not the chord, so 30 fps and 165 fps cut the same air
		var q0 := _px.basis.get_rotation_quaternion(); var q1 := x.basis.get_rotation_quaternion(); var n := clampi(ceili(q0.angle_to(q1) * absf(_f1 - _f0) / 0.14), 1, 10); var la := _at(q0, q1, x, _f0, a * sc); var lb := _at(q0, q1, x, _f0, b * sc)
		for i in range(1, n + 1):
			var f := lerpf(_f0, _f1, float(i) / n); var ca := _at(q0, q1, x, f, a * sc); var cb := _at(q0, q1, x, f, b * sc); _cut(la, lb, ca, cb); la = ca; lb = cb
			if not active: break
	if _closing: active = false; _closing = false
	_f0 = 0.0; _f1 = 1.0; _pa = na; _pb = nb; _px = x; _has = true
func _at(q0: Quaternion, q1: Quaternion, x: Transform3D, f: float, p: Vector3) -> Vector3: return _px.origin.lerp(x.origin, f) + q0.slerp(q1, f) * p
func _cut(a0: Vector3, b0: Vector3, a1: Vector3, b1: Vector3) -> void:
	var v := b1 - b0
	Combat.sweep(owner, a0, b0, a1, b1, r, done, func(t: Combatant, p: Vector3, n: Vector3) -> void:
		var h := info.copy(); h.point = p; h.normal = n; h.dir = v.normalized() if v.length() > 0.001 else owner.global_basis.z
		var res := t.receive_hit(h)
		if res == HitInfo.Result.DODGED: done.erase(t) # still able to connect when i-frames end inside the swing
		if on_result.is_valid(): on_result.call(t, res, h))
	if clash and not _clashed and v.length() > 0.01:
		var c := owner.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a1, b1, 1))
		if c: _clashed = true; Vfx.world_clash(c.position, c.normal, v.normalized(), info.heavy); Sfx.play_at("hit_stone", c.position)
