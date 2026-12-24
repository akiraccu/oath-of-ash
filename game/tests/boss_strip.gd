extends "res://tests/boss_stage.gd"
## Film strips of boss moves: upper row = the player's own camera, lower row = side view.   --moves=a_sweep_r+a_sweep_l,a_slam --n=10 --dist=5 --phase=1 --out=name --dbg (draw live hit capsule)   special moves: CRIT stagger + riposte, KNEEL + RISE, BREAK phase change, DIE --from= --to=
const W := 480; const H := 300
func _ready() -> void:
	parse({"moves": "a_sweep_r+a_sweep_l+a_slam", "n": "10", "dist": "4.2", "phase": "1", "out": "boss_strip", "from": "0", "to": "0", "cols": "6", "batch": ""}); ground(); await cast(float(args.dist), int(args.phase)); p.invulnerable = true; Settings.v.shake = 0.3
	var main := get_viewport(); main.msaa_3d = Viewport.MSAA_2X; var vp := SubViewport.new(); vp.size = Vector2i(W, H); vp.world_3d = get_viewport().find_world_3d(); vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; vp.msaa_3d = Viewport.MSAA_2X; add_child(vp); var sc := Camera3D.new(); sc.fov = 48; vp.add_child(sc)
	for job: String in (String(args.batch).split(";", false) if args.batch != "" else PackedStringArray(["%s:%s:%s:%s:%s" % [args.out, args.moves, args.dist, args.phase, args.n]])):
		var f := job.split(":"); args.out = f[0]; args.moves = f[1]; args.dist = f[2]; args.n = f[4]
		if int(f[3]) == 2 and b.phase == 1: b.ignite(); b.begin_phase2()
		await sheet_(main, vp, sc)
	get_tree().quit()
func sheet_(main: Viewport, vp: SubViewport, sc: Camera3D) -> void:
	var n := int(args.n); var moves: PackedStringArray = String(args.moves).split(","); var cols := mini(n, int(args.cols)); var bands := ceili(float(n) / cols); var sheet := Image.create(W * cols, H * 2 * moves.size() * bands, false, Image.FORMAT_RGB8)
	var im := ImmediateMesh.new(); var mi := MeshInstance3D.new(); mi.mesh = im; mi.top_level = true; add_child(mi); var dm := StandardMaterial3D.new(); dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; dm.albedo_color = Color(0, 1, 0.3); dm.no_depth_test = true; mi.material_override = dm
	for r in moves.size():
		b.global_position = Vector3(0, 0.02, 0); b.rotation.y = 0.0; p.revive(Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.02, float(args.dist)))); p.invulnerable = true; b.magic.clear(); Vfx.undissolve(b.rig); b.rig.visible = true; b.dead = false; b.force([], 0.0); c.snap() # a death on an earlier sheet must not go on here
		for i in 50: await get_tree().process_frame
		var seq := Array(moves[r].split("+")); var T0 := float(args["from"]); var T1 := float(args["to"]); if T1 <= 0.0: T1 = float({"CRIT": 5.6, "RISE": 11.0, "BREAK": 11.0, "DIE": 9.4}.get(seq[0], b.sequence_length(seq) + 0.3))
		var sp := ""
		match String(seq[0]):
			"CRIT": sp = "c"; b._stagger()
			"RISE": b.dormant(Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.02, 0))); b.rig.reset_blend(); b.rise()
			"BREAK": b.phase = 1; b._break_phase()
			"DIE": b.on_death(null)
			_: b.force(seq.duplicate(), 0.0)
		var t := 0.0; var k := 0; var guard := 0
		while k < n and guard < 1500:
			guard += 1; await get_tree().process_frame; t += 1.0 / 60.0 * Engine.time_scale
			if sp == "c" and b.crit_open(): sp = ""; p.global_position = b.global_position + b.global_basis.z * 2.3; p._begin_crit(b, "riposte")
			var mid := (b.global_position + p.global_position) * 0.5; sc.global_position = mid + Vector3(9.5, 2.6, 0); sc.look_at(mid + Vector3.UP * 2.0)
			if args.has("dbg"):
				im.clear_surfaces()
				if b.trace.active:
					im.surface_begin(Mesh.PRIMITIVE_LINES); var a := b.trace._pa; var z := b.trace._pb; var u := (z - a).normalized(); var s1 := u.cross(Vector3.UP).normalized() * b.trace.r; var s2 := u.cross(s1).normalized() * b.trace.r
					for q in 8: var an := TAU * q / 8; var o := s1 * cos(an) + s2 * sin(an); im.surface_add_vertex(a + o); im.surface_add_vertex(z + o)
					im.surface_end()
			var want := T0 + (T1 - T0) * k / float(n - 1)
			if t >= want:
				await RenderingServer.frame_post_draw; var a1 := main.get_texture().get_image(); a1.resize(W, H, Image.INTERPOLATE_BILINEAR); a1.convert(Image.FORMAT_RGB8); var a2 := vp.get_texture().get_image(); a2.convert(Image.FORMAT_RGB8)
				sheet.blit_rect(a1, Rect2i(0, 0, W, H), Vector2i(k % cols * W, (r * bands + k / cols) * 2 * H)); sheet.blit_rect(a2, Rect2i(0, 0, W, H), Vector2i(k % cols * W, ((r * bands + k / cols) * 2 + 1) * H)); k += 1
	shot(args.out, sheet); mi.queue_free()
