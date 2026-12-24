extends Node3D
## Lens tests: one actor, one clip time, a grid of camera offsets.  -- --char=boss --libs=loco,ls,boss1,boss2 --clip=cin_kneel --t=0.5 --at=spine_03 --cams="x,y,z,fov;..." --weapon=requiem --out=name   (offsets in ACTOR space from the bone, +Z = his front)
var A := {"char": "boss", "libs": "loco,ls,boss1,boss2", "clip": "cin_kneel", "t": "0.5", "at": "spine_03", "cams": "0,0,3,35", "weapon": "requiem", "out": "cs_pose", "dy": "0", "cols": "4", "yaw": "0"}
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.contains("="): A[a.get_slice("=", 0).trim_prefix("--")] = a.substr(a.find("=") + 1)
	var k := CineSets.sky(self, {"fog": 0.004, "ambient": 0.6, "exposure": 1.2}); k.aim(30, 160, Vector2(35, 150)); var we := WorldEnvironment.new(); we.environment = k.env; add_child(we); CineSets.spot(self, Vector3(-4, 4, 5), Vector3(0, 1.5, 0), Color(1, 0.8, 0.6), 12.0, 20.0, 40.0)
	var fl := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(30, 30); fl.mesh = pm; add_child(fl); var m := StandardMaterial3D.new(); m.albedo_color = Color(0.1, 0.1, 0.11); m.roughness = 0.4; fl.material_override = m
	var b := CineSets.Body.new(); add_child(b); b.make(A.char, A.libs.split(","), A.weapon); if A.char == "boss": CineSets.boss_grip(b)
	b.rotation.y = deg_to_rad(float(A.yaw)); b.halt = true; b.rooted = false; var c := Camera3D.new(); add_child(c); c.near = 0.03; c.current = true; var im: Array[Image] = []; var ts := String(A.t).split(",")
	for t: String in ts:
		b.settle(StringName(A.clip), float(t), 60)
		for q: String in String(A.cams).split(";"):
			var v := q.split_floats(","); var o := b.rig.bone_pos(StringName(A.at)) + Vector3.UP * float(A.dy); c.fov = v[3]; c.global_position = o + b.basis * Vector3(v[0], v[1], v[2]); c.look_at(o)
			for i in 3: await get_tree().process_frame
			await RenderingServer.frame_post_draw; var g := get_viewport().get_texture().get_image(); g.resize(480, 270); g.convert(Image.FORMAT_RGB8); im.append(g)
		print(A.clip, " ", t, " head ", b.to_local(b.rig.bone_pos(&"Head")).snappedf(0.01), " spine ", b.to_local(b.rig.bone_pos(&"spine_03")).snappedf(0.01), " hand ", b.to_local(b.rig.bone_pos(&"hand_r")).snappedf(0.01))
	var n := int(A.cols); var sh := Image.create(480 * n, 270 * ceili(float(im.size()) / n), false, Image.FORMAT_RGB8)
	for i in im.size(): sh.blit_rect(im[i], Rect2i(0, 0, 480, 270), Vector2i(i % n * 480, i / n * 270))
	sh.save_jpg("user://shots/%s.jpg" % A.out, 0.9); get_tree().quit()
