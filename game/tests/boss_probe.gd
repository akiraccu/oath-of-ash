extends "res://tests/boss_stage.gd"
## Numbers behind the pictures.  --what=gaps  distance to a standing player at every contact   |  death  height of blade and hands while he dies   |  floor  lowest point of the blade and the feet per move   |  turn  which clip he turns with, how long it takes, how far the planted foot slides
func _ready() -> void:
	parse({"what": "gaps"}); ground(); await cast(4.0, 1); p.invulnerable = true; b.rig.springs.active = false; Settings.v.shake = 0.0
	match String(args.what):
		"gaps": await gaps()
		"death": await death()
		"floor": await floor_()
		"turn": await turn()
	get_tree().quit()
func place(d: float) -> void:
	b.magic.clear(); b.force([], 0.0); p.revive(Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.02, d))); p.invulnerable = true; p.auto = {"world": true, "move": Vector2.ZERO}
	for i in 25: await get_tree().process_frame
	b.global_position = Vector3(0, 0.02, 0); b.rotation.y = 0.0; b._yv = 0.0; p.global_position = Vector3(0, 0.02, d); p.velocity = Vector3.ZERO
func gaps() -> void:
	for ph: int in [1, 2]:
		if ph == 2: b.ignite(); b.begin_phase2()
		for s: Array in ([["a_sweep_r", "a_sweep_l", "a_slam"], ["a_upper", "a_slam"], ["a_spin"], ["a_thrust"], ["a_leap"], ["a_stomp", "a_upper"], ["a_back"]] if ph == 1 else [["b_flurry"], ["b_spin2"], ["b_dash_1", "b_dash_2", "b_dash_3"], ["AIR"], ["a_sweep_r", "a_sweep_l", "a_spin"]]):
			for d: float in ([2.0, 3.4, 5.0] if s[0] not in ["a_thrust", "a_leap", "b_dash_1", "AIR"] else [4.0, 7.0, 10.0]):
				await place(d); var line := ""; var low := 99.0; var last := false; b.force(s.duplicate(), 0.0); var g := 0
				while b.ai in [Boss.A.ATTACK, Boss.A.AIR] and g < 900:
					await get_tree().process_frame; g += 1; if b.ai != Boss.A.AIR and b._van < 0.0: low = minf(low, b.dist())
					if b.trace.active and not last: line += "  %s %.1f m %3.0f deg" % [b.cur, b.dist(), rad_to_deg(b.angle_to_player())]
					last = b.trace.active
				print("p%d %-34s from %.1f: %s   closest %.2f  end %.2f" % [ph, str(s).replace("\"", ""), d, line, low, b.dist()])
func death() -> void:
	b.ignite(); b.begin_phase2(); await place(4.0); b.auto_dissolve = false; b.on_death(null); var n := 0
	while b.rig.time < 9.0 and n < 4000:
		await get_tree().process_frame; n += 1
		if n % 45 == 0: var x := b.sword.global_transform; print("t %.2f  grip y %.2f  tip y %.2f  guard-edge y %.2f / %.2f  hand_r y %.2f  pelvis y %.2f  yaw-dist %.1f" % [b.rig.time, x.origin.y, (x * Vector3(0, 2.4, 0)).y, (x * Vector3(0.25, 0.3, 0)).y, (x * Vector3(-0.25, 0.3, 0)).y, b.rig.bone_pos(&"hand_r").y, b.rig.bone_pos(&"pelvis").y, x.origin.distance_to(b.rig.bone_pos(&"hand_r"))])
func floor_() -> void:
	b.ignite(); b.begin_phase2()
	for c: String in BossMoves.M:
		await place(5.0); b.force([c], 0.0) if c != "b_dive" else b.force(["AIR"], 0.0); var tip := 99.0; var tt := 0.0; var ball := 99.0; var bt := 0.0; var g := 0
		while b.ai in [Boss.A.ATTACK, Boss.A.AIR] and g < 900:
			await get_tree().process_frame; g += 1; var y := (b.sword.global_transform * Vector3(0, 2.45, 0)).y
			if y < tip: tip = y; tt = b.rig.time
			for f: StringName in [&"ball_l", &"ball_r"]: var z := b.rig.bone_pos(f).y; if z < ball: ball = z; bt = b.rig.time
		print("%-10s tip lowest %.2f at %.2f   ball of foot lowest %.2f at %.2f" % [c, tip, tt, ball, bt])
func turn() -> void:
	b.hold_ai = true
	for deg: float in [60.0, 100.0, 170.0, -60.0, -100.0, -170.0]:
		await place(6.0)
		for i in 150: await get_tree().process_frame # no turn left over from the last case
		b.global_position = Vector3(0, 0.02, 0); b.rotation.y = 0.0; var a := deg_to_rad(deg); p.global_position = Vector3(sin(a) * 6.0, 0.02, cos(a) * 6.0); var used := {}; var f := 0; var done := -1; var slide := 0.0; var last := [b.rig.bone_pos(&"ball_l"), b.rig.bone_pos(&"ball_r")]
		while f < 240:
			await get_tree().process_frame; f += 1; used[String(b.rig.clip) if b.rig.clip != &"" else "stance"] = int(used.get(String(b.rig.clip) if b.rig.clip != &"" else "stance", 0)) + 1
			var now := [b.rig.bone_pos(&"ball_l"), b.rig.bone_pos(&"ball_r")]; var low := 0 if now[0].y < now[1].y else 1
			if done < 0: slide += (now[low] - last[low]).slide(Vector3.UP).length()
			last = now
			if done < 0 and absf(b.angle_to_player()) < 0.17: done = f
		print("player at %4.0f deg: faces him after %.2f s, lower foot slid %.2f m, frames per clip %s" % [deg, done / 60.0, slide, str(used)])
