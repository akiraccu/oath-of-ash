extends "res://tests/pl_film.gd"
## Every weapon against every kind of foe in the real level, seen by the play camera, and watched by detectors that know nothing of the hit code:
## gap between blade and SKINNED MESH at every hit, blade inside a foe without a hit, how much of the locked foe is visible, camera in walls or in the hero, blades in the
## ground, height of standing feet over the real ground.
##   --fights=ls:bones,gs:vigil,...  (default all nine)  --at=via|stairs|ward|bridge|hill  --secs=12   headless for the numbers, --write-movie for the picture
const PLACE := {"via": [Vector3(0, 4.05, -52.0), Vector3(0, 4.05, -59.5), "steps"], "stairs": [Vector3(0, -3.9, -28.0), Vector3(0, -1.6, -34.5), "steps"], "ward": [Vector3(0, -3.95, 0), Vector3(0, -3.95, -8), "ward"], "up": [Vector3(19.95, -3.9, 13.0), Vector3(19.95, -2.0, 8.0), "ward"], "bridge": [Vector3(0, 0.05, 70), Vector3(0, 0.05, 62), "bridge"], "hill": [Vector3(0, 9.0, 131), Vector3(0, 7.5, 123), "hill"]}
var st := {}; var fight := ""; var _verts := {}; var _px := {}; var rows: Array[String] = []; var _swing := {}; var _deep := {}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): A[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	var cl := CanvasLayer.new(); cl.layer = 99; add_child(cl); veil = ColorRect.new(); veil.color = Color.BLACK; veil.set_anchors_preset(Control.PRESET_FULL_RECT); cl.add_child(veil); Game.progress = Game.fresh()
	W = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("with_foes", false); add_child(W)
	while not W.get("ready_"): await get_tree().process_frame
	add_child((load("res://ui/ui.tscn") as PackedScene).instantiate()); Enemy.warm()
	p = Player.new(); add_child(p); Game.player = p; p.auto = {"move": Vector2.ZERO}; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; p.owned = ["ls", "gs", "kt"]; await fr(8)
	_all(p.rig); print("FILM START frame ", Engine.get_process_frames())
	var L: Array = String(A.fights).split(",") if A.has("fights") else ["ls:bones", "ls:vigil", "ls:cantor", "gs:bones", "gs:vigil", "gs:cantor", "kt:bones", "kt:vigil", "kt:cantor"]
	for q: String in L:
		var w := q.get_slice(":", 0); var k := q.get_slice(":", 1); var pl: Array = PLACE[A.get("at", "via")]; fight = "%s %s %s" % [w, k, A.get("at", "via")]; st = {}; _swing = {}; _deep = {}
		pl = pl.duplicate(); for i in 2: var gr := _ground(pl[i], 3.0, 6.0); if gr: pl[i] = gr.position + Vector3.UP * 0.05
		await _open(w, pl[0], [[k, pl[1], 0.0, {}]] if not A.has("two") else [[k, pl[1], 0.0, {}], [k, pl[1] + Vector3(2.2, 0.3, -2), 0.0, {}]], pl[2])
		for e in foes: _all(e.rig)
		await fr(2); var ans: Array = {"ls": ["guard", "parry", "roll", "guard", "roll", "parry"], "gs": ["roll", "guard", "roll", "roll"], "kt": ["deflect", "roll", "deflect", "roll"]}[w]
		var mv: Array = {"ls": ["run", "chain3", "art", "chain2", "charge"], "gs": ["run", "chain2", "charge", "art", "chain2"], "kt": ["art", "chain3", "run", "chain3", "charge"]}[w]
		await _fight(ans, mv, float(A.get("secs", "12"))); _report()
	print("\n".join(rows)); print("FILM END frame ", Engine.get_process_frames(), "  t=%.1f" % T); get_tree().quit()
func _all(r: ActorRig) -> void: r.capture = PackedInt32Array(range(r.skeleton.get_bone_count()))
func _note(k: String, v: float, txt := "") -> void:
	if not st.has(k): st[k] = [0, 0.0, -INF, "", INF]
	var q: Array = st[k]; q[0] += 1; q[1] += v; q[4] = minf(q[4], v)
	if v > q[2]: q[2] = v; q[3] = "%s @%.2f" % [txt, T]
func _report() -> void:
	rows.append("== " + fight); var ks := st.keys(); ks.sort()
	for k: String in ks: var q: Array = st[k]; rows.append("  %-34s n %4d  mean %6.3f  max %6.3f  min %6.3f  %s" % [k, q[0], q[1] / q[0], q[2], q[4], q[3]])
func _bot(d: float, ans: Array) -> void:
	p.hp = maxf(p.hp, 60.0); p.sp = maxf(p.sp, 35.0); _probe(d); super(d, ans)
# ---------- skinned mesh on the CPU ----------
var _x0 := {} ## skeleton transforms at the end of the last pose, before a blow may turn the actor
func _skin(r: ActorRig, before := false) -> PackedVector3Array:
	if not _verts.has(r):
		var L: Array = []
		for m in r.meshes:
			if m.skin == null or not m.is_visible_in_tree(): continue
			var bn: Array = []; for i in m.skin.get_bind_count(): bn.append([r.skeleton.find_bone(m.skin.get_bind_name(i)) if m.skin.get_bind_name(i) != &"" else m.skin.get_bind_bone(i), m.skin.get_bind_pose(i)])
			for s in m.mesh.get_surface_count():
				var a := m.mesh.surface_get_arrays(s); if a.is_empty() or a[Mesh.ARRAY_BONES] == null: continue
				var V: PackedVector3Array = a[Mesh.ARRAY_VERTEX]; var B: PackedInt32Array = a[Mesh.ARRAY_BONES]; var G: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]; var n := B.size() / V.size(); var step := maxi(1, V.size() / 1400)
				for i in range(0, V.size(), step):
					var e: Array = []
					for j in n: if G[i * n + j] > 0.05: e.append([bn[B[i * n + j]][0], (bn[B[i * n + j]][1] as Transform3D) * V[i], G[i * n + j]])
					if not e.is_empty(): L.append(e)
		_verts[r] = L
	var o := PackedVector3Array(); var X: Transform3D = _x0.get(r, r.skeleton.global_transform) if before else r.skeleton.global_transform; var F := r.mods.final_xf
	for e: Array in _verts[r]:
		var q := Vector3.ZERO; var ws := 0.0
		for b: Array in e: q += (F[b[0]] * (b[1] as Vector3)) * float(b[2]); ws += b[2]
		o.append(X * (q / ws))
	return o
func _gap(tr: WeaponTrace, r: ActorRig, sub: int, before := false) -> float: # smallest distance between the blade's middle line on its way through this frame and the skin
	var x1 := tr.node.global_transform.orthonormalized(); var x0: Transform3D = _px.get(tr, x1); var V := _skin(r, before); var m := INF; var sc := tr.node.global_basis.get_scale().y
	for i in sub + 1:
		var x := x0.interpolate_with(x1, float(i) / maxi(sub, 1)); var a := x * (tr.a * sc); var b := x * (tr.b * sc); var ab := b - a; var l2 := ab.length_squared()
		for v in V: var t := clampf((v - a).dot(ab) / l2, 0.0, 1.0); m = minf(m, (a + ab * t).distance_squared_to(v))
	return sqrt(m)
var _hits_now: Array = []
func _open(w: String, at: Vector3, list: Array, mood: String) -> void:
	_verts.clear(); _px.clear(); _x0.clear(); await super(w, at, list, mood); _skin(p.rig)
	for r: ActorRig in [p.rig] + foes.map(func(e: Enemy) -> ActorRig: return e.rig): r.skeleton.skeleton_updated.connect(func() -> void: _x0[r] = r.skeleton.global_transform)
	for e in foes: _skin(e.rig); e.hit_received.connect(func(h: HitInfo, r: int) -> void: if h.attacker == p and p.st == Player.S.ATTACK: _hits_now.append([p.trace, e, "%s>%s %s" % [p.rig.clip, e.kind, HitInfo.Result.keys()[r]], r, h.point]); _swing["%d %s" % [p.rig.plays if "plays" in p.rig else 0, e]] = true)
	if not has_meta("p_on"): set_meta("p_on", true); p.hit_received.connect(func(h: HitInfo, r: int) -> void: if is_instance_valid(h.attacker) and h.attacker is Enemy and (h.attacker as Enemy).kind != "cantor" and (h.attacker as Enemy).ai == Enemy.A.ATTACK: _hits_now.append([(h.attacker as Enemy).trace, p, "%s:%s>hero %s" % [(h.attacker as Enemy).kind, (h.attacker as Enemy).rig.clip, HitInfo.Result.keys()[r]], r, h.point]))
func _ground(q: Vector3, up := 1.2, dn := 1.2) -> Dictionary: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(q + Vector3.UP * up, q + Vector3.DOWN * dn, 1))
var _inside := {}
func _probe(_d: float) -> void:
	for h: Array in _hits_now:
		if not is_instance_valid(h[1]) or not is_instance_valid((h[0] as WeaponTrace).node): continue
		var g := _gap(h[0], (h[1] as Combatant).rig, 8, true); if h[1] == p and h[0].owner.haft_trace: g = minf(g, minf(_gap(h[0].owner.haft_trace, p.rig, 8, true), _gap(h[0].owner.foot_trace, p.rig, 8, true)))
		_note("hit: line to skin (m) " + ("hero's" if h[1] != p else "foe's"), g, h[2])
		if g > 0.2:
			var V := _skin((h[1] as Combatant).rig); var m := INF; for v in V: m = minf(m, v.distance_to(h[4]))
			var r2: ActorRig = (h[1] as Combatant).rig; var cap := ""; var cm := INF; for q: Array in r2._hurt: var X: Transform3D = r2.skeleton.global_transform * r2.mods.final_xf[q[0]]; var dd := Geometry3D.get_closest_point_to_segment(h[4], X * q[1], X * q[2]).distance_to(h[4]) - float(q[3]); if dd < cm: cm = dd; cap = r2.skeleton.get_bone_name(q[0])
			_note("HIT WITHOUT CONTACT > 0.20", g, h[2]); print("   GAP ", h[2], " point to skin %.3f, to capsule %.3f of %s, verts %d, foe at %s, blade %s..%s, point %s" % [m, cm, cap, V.size(), (h[1] as Node3D).global_position, h[0].node.global_transform * h[0].a, h[0].node.global_transform * h[0].b, h[4]])
	_hits_now.clear()
	# inside a foe without a hit
	if p.trace.active:
		for e in foes:
			if e.dead or p.trace.done.has(e) or e.global_position.distance_to(p.global_position) > 3.5: continue
			var g := _gap(p.trace, e.rig, 3)
			if g < 0.02: var k := "%s %d" % [e, p.rig.jumps]; _inside[k] = int(_inside.get(k, 0)) + 1; if _inside[k] == 2: _note("CONTACT WITHOUT HIT", g, p.rig.clip)
	_px[p.trace] = p.trace.node.global_transform.orthonormalized()
	for e in foes: for tr: WeaponTrace in [e.trace, e.haft_trace, e.foot_trace]: if tr: _px[tr] = tr.node.global_transform.orthonormalized()
	# camera
	var ss := get_world_3d().direct_space_state; var q := PhysicsShapeQueryParameters3D.new(); var ball := SphereShape3D.new(); ball.radius = 0.08; q.shape = ball; q.collision_mask = 1; q.transform.origin = c.cam.global_position
	if not ss.intersect_shape(q, 1).is_empty(): _note("CAMERA IN A WALL", 1.0)
	var hd := c.cam.global_position.distance_to(p.rig.bone_pos(&"Head")); _note("camera to head (m)", hd)
	if hd < 0.6: _note("CAMERA IN THE HERO", hd)
	if c.lock and not c.lock.dead:
		var e := c.lock as Enemy; var L := e.dist(); var see := 0; var n := 0; var bd: Array = []; var off := false
		for b: StringName in [&"Head", &"spine_03", &"spine_01", &"hand_r", &"hand_l", &"lowerarm_r", &"lowerarm_l", &"calf_l", &"calf_r", &"upperarm_l", &"upperarm_r"]:
			var v := e.rig.bone_pos(b); n += 1
			if not c.cam.is_position_in_frustum(v): off = off or b == &"Head" or b == &"spine_03"; continue
			if not _hidden(v): see += 1
		var s := float(see) / n; var band := "0-2.5" if L < 2.5 else ("2.5-5" if L < 5.0 else "5+"); _note("locked foe visible share, %s m" % band, s); _note("locked foe hidden (1-share), %s m" % band, 1.0 - s, "%.1f m %s" % [L, p.rig.clip])
		if s < 0.35: _note("FOE MOSTLY HIDDEN, %s m" % band, 1.0 - s, "%.1f m" % L)
		if off: _note("LOCKED FOE OFF SCREEN", L, "")
	# blades in the ground
	for z: Array in [[p, p.trace, "hero"]] + foes.filter(func(e: Enemy) -> bool: return not e.dead).map(func(e: Enemy) -> Array: return [e, e.trace, e.kind]):
		var tr: WeaponTrace = z[1]; var x := tr.node.global_transform
		for v: Vector3 in [x * tr.b, x * tr.a.lerp(tr.b, 0.6)]:
			var g := _ground(v, 0.9, 0.0)
			if g and g.normal.y > 0.55 and g.position.y - v.y > 0.05: _note(("BLADE IN GROUND " if g.position.y - (z[0] as Node3D).global_position.y < 0.9 else "blade in a low wall ") + z[2], g.position.y - v.y, "%s %.2f" % [z[0].rig.clip, z[0].rig.time]); break
		for k in 2:
			var r: ActorRig = z[0].rig
			if not r.mods.planted(k) or not (z[0] as Combatant).is_on_floor(): continue
			var bp := r.bone_pos([&"ball_l", &"ball_r"][k]); var g := _ground(bp, 0.6, 0.6)
			if g: _note("standing foot over ground (m) " + z[2], bp.y - g.position.y - r.mods._rest_ball * r.body_scale, "%s %.2f" % [r.clip, r.time])
func _hidden(v: Vector3) -> bool: # behind the hero's body or shield as seen from the lens
	var o := c.cam.global_position; var X := p.rig.skeleton.global_transform
	for h: Array in p.rig._hurt:
		var g: Transform3D = X * p.rig.mods.final_xf[h[0]]; var s := Geometry3D.get_closest_points_between_segments(o, v, g * h[1], g * h[2])
		if s[0].distance_to(s[1]) < float(h[3]) + 0.02 and s[0].distance_to(v) > 0.3: return true
	if p.shield.is_inside_tree():
		var pl := Plane(p.shield.global_basis.z.normalized(), p.shield.global_position); var i: Variant = pl.intersects_segment(o, v)
		if i: var l: Vector3 = p.shield.global_transform.affine_inverse() * (i as Vector3); if absf(l.x) < 0.24 and l.y > -0.48 and l.y < 0.36: return true
	# cape: from the neck down to the calves, as wide as the shoulders
	var a := p.rig.bone_pos(&"spine_03"); var b := p.rig.bone_pos(&"pelvis") + Vector3.DOWN * 0.35; var s2 := Geometry3D.get_closest_points_between_segments(o, v, a, b); return s2[0].distance_to(s2[1]) < 0.24 and s2[0].distance_to(v) > 0.3
