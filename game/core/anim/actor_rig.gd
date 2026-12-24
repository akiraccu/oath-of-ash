class_name ActorRig extends Node3D
## Character body + animation brain.
##   setup("player", ["loco", "ls"])  loads res://char/player.glb + json and the clip libraries.
##   set_loco({...})                  picks the locomotion set.   loco_vel (x = left, y = forward, m/s) drives it each frame.
##   play("ls_l1", 0.12)              full-body action (inertialized switch).  upper("ls_guard", 0.15) = upper-body layer.
##   tick(delta)                      call once per frame from the actor; returns root motion in ACTOR space (metres).
## Everything is explicitly timed (every clip is sought to our own clock), so gameplay windows can never drift from the picture.
signal event(kind: StringName, data: Variant)   ## &"swoosh" &"step" (foot int) &"fx" (Dictionary) &"hit_on" (Dictionary idx/src) &"hit_off" (idx)
signal finished(clip: StringName)
signal pose_ready                               ## after blending, IK, sockets - weapon traces go here
var skeleton: Skeleton3D; var body: Node3D; var info := {}; var body_scale := 1.0; var ready_ok := false
var inert: Inertializer; var mods: BodyMods; var springs: SpringBoneSimulator3D; var tree: AnimationTree
var clip: StringName = &""; var time := 0.0; var speed := 1.0; var length := 0.0; var m := {}; var scrub := -1.0
var up_clip: StringName = &""; var up_time := 0.0; var up_len := 0.0; var up_loop := false; var up_speed := 1.0; var up_m := {}
var time_scale := 1.0; var _stop := 0.0; var root_scale := 1.0; var capture: PackedInt32Array = []
var loco := {}; var loco_vel := Vector2.ZERO; var phase := 0.0; var _dir := 0.0; var _w := Vector3.ZERO; var idle_time := 0.0; var gait := 0.0
var loco_hint := Vector2.ZERO           ## optional: where the actor WANTS to go (actor space, 0 = stop). Lets starts, stops and reversals react before the speed does.
var loco_goal := 0.0                    ## optional: the speed he is heading for. The gait (and with it the way the weapon is carried) follows the intention, not every dip of the speed.
var heft := 1.0                         ## >1 = the weapon in hand is heavy: starts and stops take longer to settle
var moving := false; var stride := 1.0; var stride_dir := Vector2(0, 1); var ev_f := 0.0    ## stride = leg swing scale that makes feet match the ground; ev_f = part of the frame (0..1) at which the current hit event happens
var meta_all := {}; var meshes: Array[MeshInstance3D] = []; var sockets := {}
var _last_root := Vector3.ZERO; var _hurt: Array = []; var _nodes := {}; var _sp_vel := Vector3.ZERO; var _prev_pos := Vector3.ZERO
const UPPER := ["spine_02", "spine_03", "clavicle_", "upperarm_", "lowerarm_", "hand_", "thumb_", "index_", "middle_", "ring_", "pinky_", "neck_01", "Head", "weapon_", "shield_l", "wing_"]

## Woven cloth has no mirror-like edge: with the default specular a backlit cape turns white at grazing angles. Thin cloth lets some light through instead.
static func _fabric(q: MeshInstance3D) -> void:
	for i in q.mesh.get_surface_count():
		var m := q.mesh.surface_get_material(i) as BaseMaterial3D
		if m == null: continue
		var n := m.resource_name.to_lower()
		for k: String in ["cape", "cloth", "robe", "cowl", "tabard", "rag"]:
			if n.contains(k): m.metallic_specular = 0.12; m.backlight_enabled = true; m.backlight = Color(0.16, 0.14, 0.13); break
		if n.contains("wing"): m.metallic = 0.0; m.metallic_specular = 0.1; m.roughness = 1.0 # a thin skin at a grazing angle must not turn into a white sheet
func setup(char_name: String, libs: Array, tweak := 1.0) -> ActorRig:
	var p := "res://char/%s.glb" % char_name
	body = (load(p) as PackedScene).instantiate(); add_child(body); body.scale = Vector3.ONE * tweak
	var j := "res://char/%s.json" % char_name
	if FileAccess.file_exists(j): info = JSON.parse_string(FileAccess.get_file_as_string(j))
	skeleton = body.find_children("*", "Skeleton3D", true, false)[0]
	for a: Node in body.find_children("*", "AnimationPlayer", true, false): a.free()
	for q: Node in skeleton.find_children("*", "MeshInstance3D", true, false): meshes.append(q); _fabric(q)
	var ph := skeleton.get_bone_global_rest(skeleton.find_bone("pelvis")).origin.y; body_scale = ph / AnimDB.PELVIS; skeleton.motion_scale = body_scale
	skeleton.modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_MANUAL
	_build_tree(libs)
	inert = Inertializer.new(); skeleton.add_child(inert); mods = BodyMods.new(); mods.rig = self; skeleton.add_child(mods); inert.pre = mods.chest_layer
	_build_hurt(); _build_springs(); tick(0.0)
	return self
func bone(n: StringName) -> int: return skeleton.find_bone(n)
## Final (post-IK) world transform of a bone.
func bone_xf(n: StringName) -> Transform3D:
	var i := bone(n)
	return skeleton.global_transform * (mods.final_xf[i] if ready_ok and i < mods.final_xf.size() and capture.has(i) else skeleton.get_bone_global_pose(i))
func bone_pos(n: StringName) -> Vector3: return bone_xf(n).origin
## Attach a prop to a socket bone (weapon_r, weapon_l, shield_l ...).
func attach(node: Node3D, socket: StringName) -> void:
	if not sockets.has(socket):
		var b := BoneAttachment3D.new(); b.bone_name = socket; skeleton.add_child(b); sockets[socket] = b
	if node.get_parent(): node.get_parent().remove_child(node)
	sockets[socket].add_child(node)

# ---------- building ----------
func _build_tree(libs: Array) -> void:
	tree = AnimationTree.new(); tree.name = "Tree"
	for l: String in libs:
		tree.add_animation_library(l, AnimDB.lib(l)); var mm := AnimDB.meta(l)
		for c: String in mm: meta_all[StringName(c)] = {"lib": l, "m": mm[c], "path": StringName(l + "/" + c)}
	var bt := AnimationNodeBlendTree.new()
	for n: String in ["idle", "sprint", "act", "up"]: _nodes[n] = AnimationNodeAnimation.new(); bt.add_node(n, _nodes[n])
	for g: String in ["walk", "jog"]: # four directions, each sought on its own clock (sets may have different cycle lengths), then f+l+b+r by weight
		for k: String in ["f", "l", "b", "r"]: _nodes[g + "_" + k] = AnimationNodeAnimation.new(); bt.add_node(g + "_" + k, _nodes[g + "_" + k]); bt.add_node(g + "_" + k + "_t", AnimationNodeTimeSeek.new()); bt.connect_node(g + "_" + k + "_t", 0, g + "_" + k)
		var prev := g + "_f_t"
		for k: String in ["l", "b", "r"]: var b2 := AnimationNodeBlend2.new(); var bn := g + "_x" + k if k != "r" else g + "_t"; bt.add_node(bn, b2); bt.connect_node(bn, 0, prev); bt.connect_node(bn, 1, g + "_" + k + "_t"); prev = bn
	for n: String in ["idle", "sprint", "act", "up"]:
		bt.add_node(n + "_t", AnimationNodeTimeSeek.new()); bt.connect_node(n + "_t", 0, n)
	for n: String in ["b_walk", "b_jog", "b_sprint", "b_up", "b_act"]: var b := AnimationNodeBlend2.new(); b.sync = true; _nodes[n] = b; bt.add_node(n, b)
	bt.connect_node("b_walk", 0, "idle_t"); bt.connect_node("b_walk", 1, "walk_t"); bt.connect_node("b_jog", 0, "b_walk"); bt.connect_node("b_jog", 1, "jog_t"); bt.connect_node("b_sprint", 0, "b_jog"); bt.connect_node("b_sprint", 1, "sprint_t")
	bt.connect_node("b_act", 0, "b_sprint"); bt.connect_node("b_act", 1, "act_t"); bt.connect_node("b_up", 0, "b_act"); bt.connect_node("b_up", 1, "up_t"); bt.connect_node("output", 0, "b_up")
	var up: AnimationNodeBlend2 = _nodes.b_up; up.filter_enabled = true
	for i in skeleton.get_bone_count():
		var bn := skeleton.get_bone_name(i)
		for u: String in UPPER:
			if bn.begins_with(u): up.set_filter_path(NodePath("Armature/Skeleton3D:" + bn), true); break
	tree.tree_root = bt; tree.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL; tree.root_motion_track = ^"Armature/Skeleton3D:root"
	body.add_child(tree); tree.root_node = tree.get_path_to(body); tree.active = true
func _build_hurt() -> void:
	var hb: Array = info.get("hurtboxes", [])
	if hb.is_empty(): # sane humanoid fallback
		for r: Array in [["Head", 0.0, 0.16, 0.12], ["spine_03", -0.05, 0.16, 0.17], ["pelvis", -0.04, 0.12, 0.16], ["upperarm_l", 0, 0.26, 0.07], ["upperarm_r", 0, 0.26, 0.07], ["lowerarm_l", 0, 0.24, 0.06], ["lowerarm_r", 0, 0.24, 0.06], ["thigh_l", 0, 0.42, 0.1], ["thigh_r", 0, 0.42, 0.1], ["calf_l", 0, 0.42, 0.08], ["calf_r", 0, 0.42, 0.08]]:
			hb.append({"bone": r[0], "a": [0, r[1], 0], "b": [0, r[2], 0], "r": r[3]})
	var cap := {}
	for h: Dictionary in hb:
		var i := skeleton.find_bone(h.bone)
		if i < 0: continue
		_hurt.append([i, Vector3(h.a[0], h.a[1], h.a[2]), Vector3(h.b[0], h.b[1], h.b[2]), float(h.r)]); cap[i] = 1
	for i in skeleton.get_bone_count():
		var n := skeleton.get_bone_name(i)
		if not (n.begins_with("cape") or n.begins_with("cloth") or n.contains("thumb") or n.contains("index") or n.contains("middle") or n.contains("ring_") or n.contains("pinky")): cap[i] = 1
	capture = PackedInt32Array(cap.keys())
func hurt_segments() -> Array[PackedVector3Array]:
	var out: Array[PackedVector3Array] = []; var X := skeleton.global_transform; var s := X.basis.get_scale().y
	for h: Array in _hurt:
		var g: Transform3D = X * mods.final_xf[h[0]]; out.append(PackedVector3Array([g * h[1], g * h[2], Vector3(h[3] * s, 0, 0)]))
	return out
var _chains: Array = []; var _wind := Vector3.ZERO; var _wt := 0.0; var _sdt := 1.0 / 60.0; var _sset := -1.0; var cloth_live := false
## The engine's spring solver damps per FRAME, so the same cape is limp at 30 fps and a board at 165. Drag and forces are rescaled so that 60 Hz is the truth.
## With cloth_live the chains also get travelling gusts: rows lag behind each other and columns are out of step, which reads as heavy fabric.
func _drive_cloth(d: float) -> void:
	if springs == null or d <= 0.0: return
	_carry_cloth(d)
	_sdt = lerpf(_sdt, clampf(d, 1.0 / 240.0, 0.05), 0.2); _wt += d; var retune := absf(_sdt / _sset - 1.0) > 0.04 if _sset > 0.0 else true
	if retune: _sset = _sdt
	if not retune and not cloth_live: return
	var sp := _wind.length()
	for c: Dictionary in _chains:
		var dr := 1.0 - pow(1.0 - float(c.d), _sset * 60.0); var r := dr / float(c.d); var i: int = c.i
		if retune: springs.set_drag(i, dr); springs.set_stiffness(i, float(c.k) * r)
		var f := Vector3.DOWN * float(c.g)
		if cloth_live:
			var ph := i * 1.35; var a := (0.35 + sp * 0.42) * float(c.wave); var side := skeleton.global_basis.x.normalized(); var back := skeleton.global_basis.z.normalized()
			f += _wind + side * sin(_wt * (2.1 + sp * 0.75) + ph) * a * 0.55 + back * sin(_wt * (2.9 + sp * 1.05) - ph * 1.7) * a * 0.6
		var L := f.length(); springs.set_gravity(i, L * r); springs.set_gravity_direction(i, f / maxf(L, 0.001))
## Cloth feels the world, but not all of it: what an actor turns faster than 230 degrees/s or runs backwards faster than 1 m/s (and any teleport) carries the
## cloth along. Otherwise a backstep or a quick turn throws the cape through the legs to the front.
var _frame: Node3D; var _cx := Transform3D(); var _cx_ok := false; var _cv := Vector3.ZERO
func _carry_cloth(d: float) -> void:
	var X := skeleton.global_transform.orthonormalized()
	if not _cx_ok or not _frame.is_inside_tree(): _cx = X; _cx_ok = _frame.is_inside_tree(); return
	var mv := X.origin - _cx.origin; var yaw := wrapf(atan2(X.basis.z.x, X.basis.z.z) - atan2(_cx.basis.z.x, _cx.basis.z.z), -PI, PI); var lim := deg_to_rad(230.0) * d; var cy := yaw - clampf(yaw, -lim, lim)
	var f := X.basis.z.normalized() if X.basis.z.y < 0.7 else Vector3.ZERO; var v := mv / d; v += f * maxf(-v.dot(f) - 1.0, 0.0)
	_cv = _cv.move_toward(v, 30.0 * d); _cv += f * maxf(-_cv.dot(f) - 1.0, 0.0); var cm := mv - _cv * d # what the cloth does not feel; sudden stops reach it within 0.2 s
	if mv.length() > 0.9 + 14.0 * d: cm = mv; cy = yaw; _cv = Vector3.ZERO
	if absf(cy) > 1e-5 or cm.length_squared() > 1e-10:
		var B := Basis(Vector3.UP, cy); _frame.global_transform = Transform3D(B, X.origin - B * (X.origin - cm)) * _frame.global_transform
	_cx = X
## Per-character feel: {"cape": {"k": stiffness, "d": drag, "g": gravity, "wave": 0..1, "tip": stiffness left at the hem}} matched by chain name prefix.
func tune_cloth(t: Dictionary) -> void:
	for c: Dictionary in _chains:
		for pre: String in t:
			if not String(springs.get_root_bone_name(c.i)).begins_with(pre): continue
			c.merge(t[pre], true)
			if c.has("tip"): var cu := Curve.new(); cu.add_point(Vector2(0, 1)); cu.add_point(Vector2(1, float(c.tip))); springs.set_stiffness_damping_curve(c.i, cu)
	_sset = -1.0
## Air speed on the cloth in m/s, world space (minus the body's own velocity plus the wind).
func air(v: Vector3) -> void:
	var f := skeleton.global_basis.z.normalized(); var k := v.dot(f)
	cloth_live = true; _wind = v - f * maxf(k - 0.35, 0.0) if f.y < 0.7 else v # wind from behind never blows it through the legs
func _build_springs() -> void:
	var ch: Array = info.get("chains", [])
	if ch.is_empty(): return
	springs = SpringBoneSimulator3D.new(); springs.setting_count = ch.size(); var gen: Dictionary = info.get("springs", {}); var per: Array = info.get("chain_params", [])
	for i in ch.size():
		var c: Array = ch[i]; springs.set_root_bone_name(i, c[0]); springs.set_end_bone_name(i, c[-1]); springs.set_extend_end_bone(i, true); springs.set_end_bone_length(i, 0.12 * body_scale)
		var q: Dictionary = per[i] if i < per.size() else gen; var cp: Dictionary = {"k": float(q.get("stiffness", 0.55)), "d": float(q.get("drag", 0.32)), "g": float(q.get("gravity", 5.5)), "n": c.size(), "i": i, "wave": 1.0 if String(c[0]).begins_with("cape") else 0.5}
		springs.set_stiffness(i, cp.k); springs.set_drag(i, cp.d); springs.set_gravity(i, cp.g); springs.set_gravity_direction(i, Vector3.DOWN); springs.set_radius(i, float(q.get("radius", 0.035)) * (body_scale if per.is_empty() else 1.0)); springs.set_enable_all_child_collisions(i, true); _chains.append(cp)
	skeleton.add_child(springs); _frame = Node3D.new(); _frame.name = "cloth_frame"; _frame.top_level = true; skeleton.add_child(_frame)
	for i in ch.size(): springs.set_center_from(i, SpringBoneSimulator3D.CENTER_FROM_NODE); springs.set_center_node(i, springs.get_path_to(_frame))
	for h: Dictionary in info.get("hurtboxes", []):
		if not (h.bone in ["thigh_l", "thigh_r", "calf_l", "calf_r", "pelvis", "spine_01", "spine_02", "spine_03"]): continue
		var a := Vector3(h.a[0], h.a[1], h.a[2]); var b := Vector3(h.b[0], h.b[1], h.b[2]); var c := SpringBoneCollisionCapsule3D.new(); c.bone_name = h.bone
		c.radius = float(h.r) * float(gen.get("collider_scale", 0.92)); c.height = a.distance_to(b) + 2.0 * c.radius; c.position_offset = (a + b) * 0.5
		var d := (b - a).normalized() if a.distance_to(b) > 0.001 else Vector3.UP; c.rotation_offset = BodyMods._arc(Vector3.UP, d); springs.add_child(c)

# ---------- control ----------
func has(c: StringName) -> bool: return meta_all.has(c)
func meta(c: StringName) -> Dictionary: return meta_all[c].m if meta_all.has(c) else {}
func _path(c: StringName) -> StringName: return meta_all[c].path if meta_all.has(c) else &""
func _first(a: Array) -> StringName:
	for c: Variant in a:
		if c and has(c): return c
	return &""
## d = {idle, walk_f/b/l/r, jog_f/b/l/r, sprint}. Missing entries fall back sensibly. Change is inertialized.
func set_loco(d: Dictionary, blend := 0.25) -> void:
	if d == loco: return
	loco = d
	for g: String in ["walk", "jog"]:
		for k: String in ["f", "b", "l", "r"]: d[g + "_" + k] = _first([d.get(g + "_" + k), d.get("walk_" + k), d.get(g + "_f"), d.get("jog_f"), d.get("walk_f"), d.get("idle")])
	d["sprint"] = _first([d.get("sprint"), d.jog_f])
	for n: String in ["idle", "sprint", "walk_f", "walk_b", "walk_l", "walk_r", "jog_f", "jog_b", "jog_l", "jog_r"]: _nodes[n].animation = _path(d[n])
	var sw := float(meta(d.walk_f).get("speed", 1.6)); var sj := float(meta(d.jog_f).get("speed", 4.2)); var ss := float(meta(d.sprint).get("speed", 6.5))
	d["_s"] = [maxf(sw, 0.1) * body_scale, maxf(sj, sw + 0.1) * body_scale, maxf(ss, sj + 0.1) * body_scale]; d["_l"] = [float(meta(d.walk_f).get("len", 1.0)), float(meta(d.jog_f).get("len", 0.7)), float(meta(d.sprint).get("len", 0.6))]
	for g: String in ["walk", "jog"]: # per direction (f l b r): natural speed and cycle length
		var v: Array = []; var ln: Array = []
		for k: String in ["f", "l", "b", "r"]: var q := meta(d[g + "_" + k]); v.append(maxf(float(q.get("speed", d._s[0 if g == "walk" else 1] / body_scale)), 0.1) * body_scale); ln.append(maxf(float(q.get("len", 1.0)), 0.05))
		d["_v_" + g] = v; d["_n_" + g] = ln
	for c: String in ["walk_f", "walk_l", "walk_b", "walk_r", "jog_f", "jog_l", "jog_b", "jog_r", "sprint"]: d["_c_" + c] = AnimDB.contacts(String(d[c]), tree.get_animation(_path(d[c])), skeleton)
	inert.request = blend
func play(c: StringName, blend := 0.15, spd := 1.0, from := 0.0) -> bool:
	if not has(c): push_warning("rig: no clip " + c); return false
	if clip != &"": _close_windows()
	clip = c; m = meta(c); length = m.len; time = from; speed = spd; scrub = -1.0; _nodes.act.animation = _path(c); _last_root = _root_at(from); _open.clear(); _prev_t = from - 0.0001
	if blend > 0.0: inert.request = blend
	return true
func stop(blend := 0.22) -> void:
	if clip == &"": return
	_close_windows(); clip = &""; m = {}; inert.request = blend
func upper(c: StringName, blend := 0.16, spd := 1.0) -> void:
	if up_clip == c: up_speed = spd; return
	up_clip = c
	if c != &"": up_m = meta(c); up_len = up_m.get("len", 1.0); up_loop = up_m.get("loop", false); up_time = 0.0; up_speed = spd; _nodes.up.animation = _path(c)
	inert.request = maxf(inert.request, blend)
func replay_upper(c: StringName, blend := 0.06) -> void: up_clip = &""; upper(c, blend)
func hitstop(t: float) -> void: _stop = maxf(_stop, t)
func busy() -> bool: return clip != &""
func done() -> bool: return clip == &"" or (not m.get("loop", false) and time >= length - 0.0005)
func win(k: String) -> bool: ## is `time` inside meta window k ("combo","iframes","hyper")
	var w: Variant = m.get(k); return w is Array and w.size() >= 2 and time >= float(w[0]) and time <= float(w[1])
func past(k: String, def := 999.0) -> bool: return time >= float(m.get(k, def) if m.get(k) != null else def)
func track_speed(def := 0.0) -> float:
	for w: Array in m.get("track", []):
		if time >= float(w[0]) and time <= float(w[1]): return float(w[2])
	return def
func _root_at(t: float) -> Vector3:
	if clip == &"" or int(m.get("root_track", -1)) < 0: return Vector3.ZERO
	var a := tree.get_animation(_path(clip)); return a.position_track_interpolate(m.root_track, clampf(t, 0.0, length)) * body_scale * body.scale.x
func _step_foot(c: StringName, i: int) -> int:
	var st: Array = meta(c).get("steps", [])
	return AnimDB.step_feet(String(c), tree.get_animation(_path(c)), skeleton, st)[i] if i < st.size() else i % 2
var _open := {}; var _prev_t := 0.0
func _close_windows() -> void:
	for i: int in _open: event.emit(&"hit_off", i)
	_open.clear()
func _events() -> void:
	var a := _prev_t; var b := time; _prev_t = b
	for t: Variant in m.get("swoosh", []):
		if a < float(t) and float(t) <= b: event.emit(&"swoosh", null)
	var st: Array = m.get("steps", [])
	for i in st.size():
		if a < float(st[i]) and float(st[i]) <= b: event.emit(&"step", _step_foot(clip, i))
	for f: Dictionary in m.get("fx", []):
		if a < float(f.t) and float(f.t) <= b: event.emit(&"fx", f)
	var hs: Array = m.get("hit", [])
	for i in hs.size():
		var h: Array = hs[i]
		var span := maxf(b - a, 0.00001)
		if not _open.has(i) and b >= float(h[0]) and a < float(h[1]) and b < float(h[1]) + 0.07: _open[i] = true; ev_f = clampf((float(h[0]) - a) / span, 0.0, 0.999); event.emit(&"hit_on", {"i": i, "src": h[2] if h.size() > 2 else "weapon"}); ev_f = 0.0
		if _open.has(i) and b >= float(h[1]): _open.erase(i); ev_f = clampf((float(h[1]) - a) / span, 0.001, 1.0); event.emit(&"hit_off", i); ev_f = 0.0

## Actor time inside a frame of `d` seconds: hit-stop eats exactly its own length, whatever the frame rate.
func stopped(d: float) -> float: real_d = d; var s := minf(_stop, d); return s * 0.03 + (d - s)
var real_d := 0.0
func tick(d: float) -> Vector3:
	d = stopped(d); _stop = maxf(0.0, _stop - real_d)
	d *= time_scale; var move := Vector3.ZERO; var P := "parameters/"
	# action
	if clip != &"":
		var was := time
		if scrub >= 0.0: time = scrub
		else: time += d * speed
		if m.get("loop", false): time = fposmod(time, length)
		else: time = minf(time, length)
		var r := _root_at(time); move = (r - _last_root) * root_scale if time >= was else Vector3.ZERO; _last_root = r; _events()
		tree.set(P + "act_t/seek_request", time)
	tree.set(P + "b_act/blend_amount", 1.0 if clip != &"" else 0.0)
	_loco(d, P)
	if up_clip != &"":
		up_time += d * up_speed; up_time = fposmod(up_time, up_len) if up_loop else minf(up_time, up_len); tree.set(P + "up_t/seek_request", up_time)
	tree.set(P + "b_up/blend_amount", 1.0 if up_clip != &"" else 0.0)
	if inert.request > 0.0 and inert.active and d > 0.0: # sample the incoming pose slightly ahead -> its velocity
		var h := 1.0 / 120.0
		if clip != &"": tree.set(P + "act_t/seek_request", minf(time + h * maxf(speed, 0.1), length) if scrub < 0.0 else scrub)
		if up_clip != &"": tree.set(P + "up_t/seek_request", minf(up_time + h * up_speed, up_len))
		_seek_loco(P, _rate * h); tree.advance(0.0); inert.look_ahead(h)
		if clip != &"": tree.set(P + "act_t/seek_request", time)
		if up_clip != &"": tree.set(P + "up_t/seek_request", up_time)
		_seek_loco(P, 0.0)
	_drive_cloth(d); tree.advance(d); skeleton.advance(d)
	if clip != &"" and not m.get("loop", false) and time >= length - 0.0005 and scrub < 0.0:
		var c := clip; finished.emit(c)
	return move
## Locomotion. Idle <-> moving is an inertialized SWITCH (no half-lifted feet); while moving, walk/jog/sprint share one phase, and whatever speed or
## direction the actor has, cadence and stride length are solved so that the planted foot moves exactly with the ground.
func _loco(d: float, P: String) -> void:
	if loco.is_empty(): return
	var sp := loco_vel.length(); var S: Array = loco._s; var L: Array = loco._l; var hint := loco_hint.length_squared() > 0.0025; var was := moving; idle_time += d
	if moving: moving = hint or sp > S[0] * 0.7 or (sp >= _sp0 - 0.0001 and sp > S[0] * 0.08)
	else: moving = sp > S[0] * 0.06 and (hint or sp > _sp0 + 0.0001 or sp > S[0] * 0.75)
	_sp0 = sp; var snap := moving and not was
	if moving:
		var v := loco_hint if hint else loco_vel; var df := wrapf(atan2(v.x, v.y) - _dir, -PI, PI)
		if snap or absf(df) > 1.75: _dir += df; _dirv = 0.0; snap = true
		else: # critically damped: the hips swing into the new direction without a jolt
			var n := maxi(1, ceili(d / 0.0084)); var goal := _dir + df
			for i in n: _dirv += ((goal - _dir) * 440.0 - _dirv * 42.0) * d / n; _dir += _dirv * d / n
	if clip == &"" and moving != was: inert.request = maxf(inert.request, (0.2 if moving else 0.26) * heft)
	elif clip == &"" and snap: inert.request = maxf(inert.request, 0.17)
	var ww := _dirw(loco._v_walk); var wj := _dirw(loco._v_jog); var s0 := _ell(loco._v_walk); var s1 := maxf(_ell(loco._v_jog), s0 + 0.05); var w := Vector3.ZERO; var rate := 0.0; stride_dir = Vector2(sin(_dir), cos(_dir))
	var run := hint and loco_goal > lerpf(s0, s1, 0.36)
	if snap: phase = _match_phase(wj if run else ww, "jog_" if run else "walk_"); jumps += 1
	if moving:
		if hint: sp = maxf(loco_vel.dot(stride_dir), S[0] * 0.3) # momentum still going the old way must not drive the new steps
		w = Vector3(1.0, 1.0 if run else clampf((sp - lerpf(s0, s1, 0.06)) / ((s1 - s0) * 0.3), 0.0, 1.0), clampf((sp - S[1]) / (S[2] - S[1]), 0.0, 1.0) if cos(_dir) > 0.6 else 0.0)
		if not snap: w = Vector3(1.0, lerpf(_w.y, w.y, 1.0 - exp(-15.0 * d)), lerpf(_w.z, w.z, 1.0 - exp(-12.0 * d)))
		var lw := _dot4(ww, loco._n_walk); var lj := _dot4(wj, loco._n_jog); var per := lerpf(lerpf(lw, lj, w.y), L[2], w.z); var dist := lerpf(lerpf(ww[4] * lw, wj[4] * lj, w.y), S[2] * L[2], w.z)
		var k := sp * per / maxf(dist, 0.01); var cad := clampf(pow(maxf(k, 0.01), 0.4), 0.72, 1.5); rate = cad / per; stride = clampf(k / cad, 0.25, 1.8)
	_w = w; gait = w.x + w.y + w.z; var pp := phase; phase = fposmod(phase + rate * d, 1.0)
	if clip == &"" and moving and sp > S[0] * 0.4:
		var gc: StringName = loco.sprint if w.z > 0.5 else (loco.jog_f if w.y > 0.5 else loco.walk_f); var st: Array = meta(gc).get("steps", []); var ln: float = L[2] if w.z > 0.5 else (L[1] if w.y > 0.5 else L[0])
		if st.is_empty(): st = [0.0, ln * 0.5]
		for i in st.size():
			var f := fposmod(float(st[i]) / ln, 1.0)
			if (pp < f and f <= phase) or (phase < pp and (f > pp or f <= phase)): event.emit(&"step", _step_foot(gc, i))
	for g: Array in [["walk", ww], ["jog", wj]]:
		var acc: float = g[1][0]
		for i: int in [1, 2, 3]: acc += float(g[1][i]); tree.set(P + g[0] + ["", "_xl", "_xb", "_t"][i] + "/blend_amount", float(g[1][i]) / acc if acc > 0.0001 else 0.0)
	tree.set(P + "b_walk/blend_amount", w.x); tree.set(P + "b_jog/blend_amount", w.y); tree.set(P + "b_sprint/blend_amount", w.z)
	_rate = rate; _seek_loco(P, 0.0)
var jumps := 0; var _dirv := 0.0; var _rate := 0.0; var _sp0 := 0.0
## Weights f l b r for travel direction _dir such that the blended feet really travel along _dir although the clips have different speeds.
func _dirw(v: Array) -> Array:
	var c := cos(_dir); var q := sin(_dir); var o := [maxf(c, 0.0) / v[0], maxf(q, 0.0) / v[1], maxf(-c, 0.0) / v[2], maxf(-q, 0.0) / v[3]]; var t: float = o[0] + o[1] + o[2] + o[3]
	for i in 4: o[i] /= t
	o.append(1.0 / t); return o # [4] = speed of the blended feet: averaging two perpendicular strides shortens the step (0.71 on the diagonal), stride warping gives it back
func _dot4(a: Array, b: Array) -> float: return a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
func _ell(v: Array) -> float: # natural top speed of a gait in direction _dir
	var c := cos(_dir); var q := sin(_dir); return 1.0 / sqrt(pow(c / (v[0] if c > 0.0 else v[2]), 2.0) + pow(q / (v[1] if q > 0.0 else v[3]), 2.0))
func natural_speed(g: String, dir: Vector2) -> float: ## speed (m/s) at which gait "walk" / "jog" needs no correction towards dir (x = left, y = forward)
	var was := _dir; _dir = atan2(dir.x, dir.y); var v := _ell(loco["_v_" + g]); _dir = was; return v
## Start the cycle at the phase whose feet are closest to where the feet are now.
func _match_phase(w: Array, g := "walk_") -> float:
	if mods.final_xf.is_empty() or not ready_ok: return 0.0
	var X := Transform3D(Basis(), mods.final_xf[bone(&"pelvis")].origin * Vector3(1, 0, 1)).affine_inverse(); var fl := X * mods.final_xf[bone(&"ball_l")].origin; var fr := X * mods.final_xf[bone(&"ball_r")].origin; var best := 0.0; var bc := INF; const K: Array[String] = ["f", "l", "b", "r"]
	for i in range(0, AnimDB.FEET_N, 2):
		var a := Vector3.ZERO; var b := Vector3.ZERO
		for q in 4: if w[q] > 0.01: var t: PackedVector3Array = AnimDB.feet(loco[g + K[q]], tree.get_animation(_path(loco[g + K[q]])), skeleton); a += t[i * 2] * body_scale * float(w[q]); b += t[i * 2 + 1] * body_scale * float(w[q])
		var c := (a - fl).length_squared() + (b - fr).length_squared()
		if c < bc: bc = c; best = float(i) / AnimDB.FEET_N
	return best
## Where the ball of foot k has to be for the current mix of gaits and directions, relative to the ground point under the pelvis (model space). Averaging
## positions keeps the standing foot at the exact ground speed; averaging joint angles does not (diagonals came out 30 % too long forwards, 50 % too short backwards).
func foot_goal(k: int) -> Vector3:
	const K: Array[String] = ["walk_f", "walk_l", "walk_b", "walk_r", "jog_f", "jog_l", "jog_b", "jog_r"]; var ww := _dirw(loco._v_walk); var wj := _dirw(loco._v_jog); var o := Vector3.ZERO; var x := phase * AnimDB.FEET_N; var i := int(x) % AnimDB.FEET_N; var j := (i + 1) % AnimDB.FEET_N; var f := x - floorf(x)
	for q in 9:
		var w: float = _w.z if q == 8 else (1.0 - _w.z) * (float(ww[q]) * (1.0 - _w.y) if q < 4 else float(wj[q - 4]) * _w.y)
		if w < 0.001: continue
		var c: String = "sprint" if q == 8 else K[q]; var t := AnimDB.feet(loco[c], tree.get_animation(_path(loco[c])), skeleton); o += t[i * 2 + k].lerp(t[j * 2 + k], f) * w
	return o * body_scale
## Is foot k (0 left, 1 right) in its stance right now, according to the clips that are playing (not to a height guess on a blended pose)?
func stance(k: int) -> bool:
	const K: Array[String] = ["f", "l", "b", "r"]; var ww := _dirw(loco._v_walk); var wj := _dirw(loco._v_jog); var a0 := 0.0; var ln := 0.0; var ref := -1.0
	for q: Array in [["walk_", ww, (1.0 - _w.y) * (1.0 - _w.z)], ["jog_", wj, _w.y * (1.0 - _w.z)], ["sprint", null, _w.z]]:
		for i in 4 if q[1] else 1:
			var w: float = q[2] * (float(q[1][i]) if q[1] else 1.0)
			if w < 0.001: continue
			var c: PackedFloat32Array = loco["_c_" + q[0] + (K[i] if q[1] else "")]
			if ref < 0.0: ref = c[k * 2]
			a0 += wrapf(c[k * 2] - ref, -0.5, 0.5) * w; ln += c[k * 2 + 1] * w
	return fposmod(phase - ref - a0, 1.0) < ln
func _seek_loco(P: String, ahead: float) -> void:
	if loco.is_empty(): return
	var ph := fposmod(phase + ahead, 1.0); const K: Array[String] = ["f", "l", "b", "r"]
	tree.set(P + "idle_t/seek_request", fposmod(idle_time, maxf(0.1, float(meta(loco.idle).get("len", 1.0))))); tree.set(P + "sprint_t/seek_request", ph * loco._l[2])
	for i in 4: tree.set(P + "walk_" + K[i] + "_t/seek_request", ph * loco._n_walk[i]); tree.set(P + "jog_" + K[i] + "_t/seek_request", ph * loco._n_jog[i])
func _on_pose_ready() -> void: ready_ok = true; pose_ready.emit()
## Wind / motion on cloth (call with world-space force)
func cloth_force(f: Vector3) -> void:
	if springs: springs.external_force = f
func reset_blend() -> void:
	inert.reset(); mods.feet_reset()
	if springs: springs.reset()
