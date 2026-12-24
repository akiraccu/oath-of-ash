class_name Shards extends Node3D
## A rigid skeleton comes apart for real: its own bones, helmet and rags become physics pieces that keep the speed they had, then crumble to ash.
## Shards.prepare(char) cuts the mesh once (cached); Shards.burst(...) makes a pile; free it (or fade()) to clean up.
const CUT := [ # piece, anchor bone, bones that belong to it (prefix match), mass
	["skull", "Head", ["Head", "neck"], 1.1], ["chest", "spine_03", ["spine_03", "spine_02", "clavicle"], 3.0], ["hips", "pelvis", ["pelvis", "spine_01", "cloth", "root"], 2.2],
	["arm_l", "upperarm_l", ["upperarm_l"], 0.7], ["arm_r", "upperarm_r", ["upperarm_r"], 0.7], ["fore_l", "lowerarm_l", ["lowerarm_l"], 0.6], ["fore_r", "lowerarm_r", ["lowerarm_r"], 0.6],
	["hand_l", "hand_l", ["hand_l"], 0.3], ["hand_r", "hand_r", ["hand_r"], 0.3], ["thigh_l", "thigh_l", ["thigh_l"], 1.1], ["thigh_r", "thigh_r", ["thigh_r"], 1.1],
	["calf_l", "calf_l", ["calf_l"], 0.9], ["calf_r", "calf_r", ["calf_r"], 0.9], ["foot_l", "foot_l", ["foot_l", "ball_l"], 0.4], ["foot_r", "foot_r", ["foot_r", "ball_r"], 0.4]]
static var cache := {} ## char -> [{name, bone, mass, mesh, src: [[mesh index, surface]], shape, at}]
var pieces: Array[RigidBody3D] = []; var _t := 0.0; var life := 7.0; var _fading := false

static func prepare(ch: String) -> void:
	if cache.has(ch): return
	var b: Node = (load("res://char/%s.glb" % ch) as PackedScene).instantiate(); var sk: Skeleton3D = b.find_children("*", "Skeleton3D", true, false)[0]; _cut(ch, sk); b.free()
static func _piece_of(bone: String, helm: bool) -> int:
	if helm: return CUT.size()
	for i in CUT.size():
		for p: String in CUT[i][2]: if bone.begins_with(p): return i
	return (7 if bone.ends_with("_l") else 8) if bone.ends_with("_l") or bone.ends_with("_r") else 2 # fingers, sockets : everything else hangs on the hips
static func _cut(ch: String, sk: Skeleton3D) -> void:
	var n := CUT.size() + 1; var buckets: Array = []; buckets.resize(n)
	for i in n: buckets[i] = [] # surfaces of piece i: [src, SurfaceArrays]
	var meshes := sk.find_children("*", "MeshInstance3D", true, false)
	for mi in meshes.size():
		var q: MeshInstance3D = meshes[mi]; var skin := q.skin; var helm := String(q.name).contains("helm")
		if skin == null: continue
		var owner_ := PackedInt32Array(); var bind_of := {}
		for b in skin.get_bind_count():
			var nm := String(skin.get_bind_name(b)); if nm == "": nm = sk.get_bone_name(skin.get_bind_bone(b))
			owner_.append(_piece_of(nm, helm)); bind_of[nm] = skin.get_bind_pose(b)
		for s in q.mesh.get_surface_count():
			var a := q.mesh.surface_get_arrays(s); var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var N: PackedVector3Array = a[Mesh.ARRAY_NORMAL]; var T: PackedFloat32Array = a[Mesh.ARRAY_TANGENT] if a[Mesh.ARRAY_TANGENT] != null else PackedFloat32Array(); var U: PackedVector2Array = a[Mesh.ARRAY_TEX_UV] if a[Mesh.ARRAY_TEX_UV] != null else PackedVector2Array()
			var B: PackedInt32Array = a[Mesh.ARRAY_BONES]; var W: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]; var I: PackedInt32Array = a[Mesh.ARRAY_INDEX]; var k := B.size() / V.size(); var piece := PackedInt32Array(); piece.resize(V.size())
			for v in V.size():
				var bw := -1.0; var bb := 0
				for c in k: if W[v * k + c] > bw: bw = W[v * k + c]; bb = B[v * k + c]
				piece[v] = owner_[bb]
			var idx: Array = []; idx.resize(n); for i in n: idx[i] = PackedInt32Array()
			for f in range(0, I.size(), 3): var g := piece[I[f]]; var arr: PackedInt32Array = idx[g]; arr.append(I[f]); arr.append(I[f + 1]); arr.append(I[f + 2]); idx[g] = arr
			for g in n:
				var src: PackedInt32Array = idx[g]
				if src.is_empty(): continue
				var x: Transform3D = _bind(sk, bind_of, "Head" if g == CUT.size() else String(CUT[g][1])); var map := {}; var v2 := PackedVector3Array(); var n2 := PackedVector3Array(); var t2 := PackedFloat32Array(); var u2 := PackedVector2Array(); var i2 := PackedInt32Array()
				for o in src:
					if not map.has(o):
						map[o] = v2.size(); v2.append(x * V[o]); n2.append((x.basis * N[o]).normalized()); if U.size() > 0: u2.append(U[o])
						if T.size() > 0: var td := (x.basis * Vector3(T[o * 4], T[o * 4 + 1], T[o * 4 + 2])).normalized(); t2.append_array([td.x, td.y, td.z, T[o * 4 + 3]])
					i2.append(map[o])
				var out := []; out.resize(Mesh.ARRAY_MAX); out[Mesh.ARRAY_VERTEX] = v2; out[Mesh.ARRAY_NORMAL] = n2; out[Mesh.ARRAY_INDEX] = i2
				if u2.size() > 0: out[Mesh.ARRAY_TEX_UV] = u2
				if t2.size() > 0: out[Mesh.ARRAY_TANGENT] = t2
				buckets[g].append([[mi, s], out])
	var list: Array = []
	for g in n:
		if buckets[g].is_empty(): continue
		var m := ArrayMesh.new(); var srcs := []
		for e: Array in buckets[g]: m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, e[1]); srcs.append(e[0])
		var hull := AABB(); var first := true
		for e: Array in buckets[g]: # the solid part only: rags must not blow up the collider
			if not first and not String((meshes[e[0][0]] as Node).name) in ["body", "helm"]: continue
			for v: Vector3 in e[1][Mesh.ARRAY_VERTEX]:
				hull = AABB(v, Vector3.ZERO) if first else hull.expand(v); first = false
		var helm := g == CUT.size(); var box := BoxShape3D.new(); box.size = (hull.size * 0.82).max(Vector3.ONE * 0.05)
		list.append({"name": "helm" if helm else CUT[g][0], "bone": StringName("Head" if helm else CUT[g][1]), "mass": 1.4 if helm else CUT[g][3], "mesh": m, "src": srcs, "shape": box, "at": hull.get_center()})
	cache[ch] = list
static func _bind(sk: Skeleton3D, bind_of: Dictionary, bone: String) -> Transform3D: return bind_of[bone] if bind_of.has(bone) else sk.get_bone_global_rest(sk.find_bone(bone)).affine_inverse()

## rig: posed skeleton to take apart. dir/power: the last blow. drift: its velocity. props: loose nodes that fall with it (weapon, shield). skip: mesh names that were not worn.
static func burst(ch: String, rig: ActorRig, parent: Node, dir: Vector3, power: float, drift := Vector3.ZERO, props: Array = [], skip: Array = []) -> Shards:
	prepare(ch); var s := Shards.new(); s.top_level = true; parent.add_child(s); s.global_transform = Transform3D(); var mid := rig.bone_pos(&"spine_02")
	for e: Dictionary in cache[ch]:
		if e.name in skip: continue
		var mi := MeshInstance3D.new(); mi.mesh = e.mesh
		for i in (e.src as Array).size(): var q: MeshInstance3D = rig.meshes[e.src[i][0]]; mi.set_surface_override_material(i, q.get_active_material(e.src[i][1]))
		s._add(mi, e.shape, e.at, e.mass, rig.bone_xf(e.bone), dir, power, drift, mid)
	for p: Node3D in props: s.drop(p, dir, power, drift, mid)
	return s
## A weapon, shield or staff leaves the hand as a rigid body (the original is hidden).
func drop(p: Node3D, dir: Vector3, power: float, drift := Vector3.ZERO, mid := Vector3.INF, clang := "") -> void:
	var src: Array = p.find_children("*", "MeshInstance3D", true, false); if p is MeshInstance3D: src.append(p)
	var hull := AABB(); var root := Node3D.new(); var n := 0
	for q: MeshInstance3D in src:
		if q.has_meta("vfx") or q.mesh == null or not q.is_visible_in_tree(): continue
		var c := MeshInstance3D.new(); c.mesh = q.mesh; c.transform = p.global_transform.affine_inverse() * q.global_transform; root.add_child(c); var bx: AABB = c.transform * q.mesh.get_aabb(); hull = bx if n == 0 else hull.merge(bx); n += 1
		for k in q.mesh.get_surface_count(): c.set_surface_override_material(k, q.get_active_material(k))
	if n == 0: root.free(); return
	var box := BoxShape3D.new(); box.size = (hull.size * Vector3(0.6, 0.96, 0.6)).max(Vector3.ONE * 0.035); _add(root, box, hull.get_center(), clampf(hull.size.length() * 1.3, 0.8, 4.0), p.global_transform, dir, power * 0.7, drift, mid if mid != Vector3.INF else p.global_position); p.visible = false
	if clang != "": var b: RigidBody3D = pieces[-1]; b.contact_monitor = true; b.max_contacts_reported = 2; var last := [-1.0]; b.body_entered.connect(func(_o: Node) -> void: var v := b.linear_velocity.length() + b.angular_velocity.length() * 0.5; if v > 0.8 and _t - float(last[0]) > 0.16: last[0] = _t; Sfx.play_at(clang, b.global_transform * b.center_of_mass, clampf(v * 2.0 - 14.0, -16.0, -3.0), 0.85))
func _add(vis: Node3D, shape: Shape3D, at: Vector3, mass: float, xf: Transform3D, dir: Vector3, power: float, drift: Vector3, mid: Vector3) -> void:
	var b := RigidBody3D.new(); var cs := CollisionShape3D.new(); cs.shape = shape; cs.position = at; b.add_child(cs); b.add_child(vis); b.mass = mass; b.collision_layer = 32; b.collision_mask = 1; b.gravity_scale = 1.35; b.angular_damp = 1.2; b.linear_damp = 0.1; var pm := PhysicsMaterial.new(); pm.friction = 0.8; pm.bounce = 0.18; b.physics_material_override = pm
	b.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; b.center_of_mass = at; add_child(b); b.global_transform = xf.orthonormalized(); pieces.append(b)
	var c := xf * at; var out := (c - mid).normalized() if c.distance_to(mid) > 0.02 else Vector3.UP; var hgt := clampf((c.y - mid.y) * 0.8 + 0.7, 0.2, 1.4)
	b.linear_velocity = drift + dir * power * randf_range(0.55, 1.15) * hgt + out * randf_range(0.3, 0.9) * (0.6 + power * 0.18) + Vector3.UP * randf_range(0.2, 0.8) * (0.5 + power * 0.25)
	b.angular_velocity = Vector3(randfn(0, 1), randfn(0, 1), randfn(0, 1)) * (1.5 + power * 1.1)
func _process(d: float) -> void:
	_t += d; var p := Game.player
	if is_instance_valid(p) and _t > 0.6 and not _fading and p.velocity.length() > 1.5: # bones scatter when someone walks through them
		for b in pieces:
			var v := (b.global_position - p.global_position); if absf(v.y) < 0.5 and v.slide(Vector3.UP).length() < 0.42: b.apply_central_impulse((p.velocity.slide(Vector3.UP) * 0.10 + v.slide(Vector3.UP).normalized() * 0.3 + Vector3.UP * 0.25) * b.mass)
	if _t > life and not _fading: fade()
func fade(time := 1.6) -> void:
	if _fading: return
	_fading = true
	for b in pieces:
		var wait := randf() * 0.9; var tw := create_tween(); tw.tween_interval(wait); tw.tween_callback(func() -> void: Vfx.embers(b.global_position, 5, 0.22, Color(1.0, 0.5, 0.18)))
		for q: Node in b.find_children("*", "MeshInstance3D", true, false): var t2 := create_tween(); t2.tween_interval(wait); t2.tween_property(q, "transparency", 1.0, time)
	var e := create_tween(); e.tween_interval(time + 1.0); e.tween_callback(queue_free)
