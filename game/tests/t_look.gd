extends Node3D
## In-engine film strip. args: --char=player --libs=loco,ls --clips=ls_l1,roll --n=8 --weapon=longsword --shield=kshield --view=back|front|side|q --w=480 --h=540 --out=name --offhand --dark
var A := {"char": "player", "libs": "loco,ls", "clips": "ls_l1", "n": "8", "weapon": "longsword", "shield": "", "view": "q", "w": "420", "h": "480", "out": "look", "dist": "3.4"}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--"): var kv := a.substr(2).split("="); A[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var vp := SubViewport.new(); vp.size = Vector2i(int(A.w), int(A.h)); vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS; vp.msaa_3d = Viewport.MSAA_4X; add_child(vp)
	var root := Node3D.new(); vp.add_child(root); var we := WorldEnvironment.new(); var e := Environment.new(); e.background_mode = Environment.BG_COLOR; e.background_color = Color(0.05, 0.055, 0.07); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color(0.55, 0.62, 0.8); e.ambient_light_energy = 0.35 if A.has("dark") else 0.9; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ssao_enabled = true; e.glow_enabled = true; we.environment = e; root.add_child(we)
	var k := DirectionalLight3D.new(); k.rotation_degrees = Vector3(-42, 35, 0); k.light_color = Color(1.0, 0.86, 0.72); k.light_energy = 1.6; k.shadow_enabled = true; root.add_child(k); var r := DirectionalLight3D.new(); r.rotation_degrees = Vector3(-20, 200, 0); r.light_color = Color(0.5, 0.65, 1.0); r.light_energy = 1.3; root.add_child(r)
	var fl := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(60, 60); fl.mesh = pm; var fm := StandardMaterial3D.new(); fm.albedo_color = Color(0.12, 0.12, 0.13); fm.roughness = 0.8; fl.material_override = fm; root.add_child(fl)
	var rig := ActorRig.new(); root.add_child(rig); rig.setup(A.char, A.libs.split(",")); var h := rig.body_scale
	if A.weapon != "": rig.attach(Arsenal.make(A.weapon), &"weapon_r"); if A.has("offhand"): rig.mods.offhand = true; rig.mods.offhand_y = float(Arsenal.json(A.weapon).get("offhand_y", -0.2))
	if A.shield != "":
		var sh := Arsenal.make(A.shield); rig.attach(sh, &"shield_l"); var sa: Dictionary = rig.info.get("shield_arm", {})
		if sa.has("p"): sh.position = Vector3(sa.p[0], sa.p[1], sa.p[2]); sh.quaternion = Quaternion(sa.q[0], sa.q[1], sa.q[2], sa.q[3]).normalized()
	var cam := Camera3D.new(); cam.fov = 40; root.add_child(cam); var clips: PackedStringArray = A.clips.split(","); var n := int(A.n); var W := int(A.w); var H := int(A.h); var sheet := Image.create(W * n, H * clips.size(), false, Image.FORMAT_RGB8)
	var off: Vector3 = {"back": Vector3(0.6, 0.5, -1), "front": Vector3(0.3, 0.3, 1), "side": Vector3(-1, 0.25, 0.1), "side_l": Vector3(1, 0.25, 0.1), "q": Vector3(-0.8, 0.35, 0.8)}[A.view].normalized() * float(A.dist) * h
	for c in clips.size():
		if not rig.has(clips[c]): print("no clip ", clips[c]); continue
		rig.play(clips[c], 0.0); rig.reset_blend(); var pos := Vector3.ZERO; rig.position = pos; var L := rig.length; var i := 0; var frames := maxi(2, int(L * 60)); var want := {}
		for q in n: want[int(round(float(q) / (n - 1) * (frames - 1)))] = q
		for f in frames:
			pos += rig.tick(1.0 / 60.0); rig.position = pos
			var ctr := pos + Vector3.UP * 0.95 * h; cam.position = ctr + off; cam.look_at(ctr)
			await RenderingServer.frame_post_draw
			if want.has(f): var im := vp.get_texture().get_image(); im.convert(Image.FORMAT_RGB8); sheet.blit_rect(im, Rect2i(0, 0, W, H), Vector2i(int(want[f]) * W, c * H)); i += 1
	DirAccess.make_dir_recursive_absolute("user://shots"); sheet.save_jpg("user://shots/%s.jpg" % A.out, 0.9); print("saved ", A.out); get_tree().quit()
