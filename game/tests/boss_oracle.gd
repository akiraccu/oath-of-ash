extends "res://tests/boss_stage.gd"
## Is every blow avoidable by a roll?  A crowd of ghosts stands exactly where the player stands; each rolls once, in one of 8 directions, at its own moment.
## For every blow of a move the tool prints how wide (ms) the safe timing window is per direction, and how long before impact it closes.
## --only=name,name   --verbose
class Ghost extends Combatant:
	var at := 0.0; var dir := Vector3.ZERO; var start := Vector3.ZERO; var clock := 0.0; var curve: PackedFloat32Array; var hits: Array = []; var tag := 0; var cap: Array[PackedVector3Array] = []
	func _ready() -> void: team = 0; collision_layer = 0; collision_mask = 0; body_radius = 0.34; hurt_radius = 1.15
	func step(d: float) -> void:
		clock += d; var u := clock - at; iframes = false # judged below, so a blow that meets i-frames is simply not recorded
		global_position = start + dir * (curve[clampi(int(u * 60.0), 0, curve.size() - 1)] if u > 0.0 else 0.0); var low := u > 0.08 and u < 0.62; cap = [PackedVector3Array([global_position + Vector3.UP * 0.26, global_position + Vector3.UP * (0.8 if low else 1.5), Vector3(0.24, 0, 0)])]
	func hurt_segments() -> Array[PackedVector3Array]: return cap
	func hurt_center() -> Vector3: return global_position + Vector3.UP * 0.9
	func receive_hit(_h: HitInfo) -> int:
		var u := clock - at
		if not (u >= 0.05 and u <= 0.42): hits.append(clock)
		return HitInfo.Result.DODGED
const CASES := {
	"combo_near": [1, ["a_sweep_r", "a_sweep_l", "a_slam"], 3.2], "combo_far": [1, ["a_sweep_r", "a_sweep_l", "a_slam"], 4.8], "sweep_slam": [1, ["a_sweep_r", "a_slam"], 3.4], "upper_slam": [1, ["a_upper", "a_slam"], 3.0],
	"thrust6": [1, ["a_thrust"], 6.0], "thrust9": [1, ["a_thrust", "a_sweep_l"], 9.0], "leap8": [1, ["a_leap"], 8.0], "leap13": [1, ["a_leap", "a_sweep_l"], 13.0], "spin": [1, ["a_spin"], 3.0], "wings3": [1, ["a_wings"], 3.0], "wings7": [1, ["a_wings"], 7.0], "back": [1, ["a_back"], 2.6], "back_thrust": [1, ["a_back", "a_thrust"], 3.0], "stomp": [1, ["a_stomp", "a_upper"], 1.9],
	"flurry": [2, ["b_flurry"], 3.4], "flurry_far": [2, ["b_flurry"], 5.4], "spin2": [2, ["b_spin2"], 4.0], "dash": [2, ["b_dash_1", "b_dash_2", "b_dash_3"], 8.0], "dash_far": [2, ["b_dash_1", "b_dash_3"], 15.0], "air": [2, ["AIR"], 7.0], "fissure3": [2, ["b_fissure"], 3.0], "fissure8": [2, ["b_fissure"], 8.0], "nova3": [2, ["b_nova"], 4.0], "nova9": [2, ["b_nova"], 9.0], "nova16": [2, ["b_nova"], 16.0],
	"slam2": [2, ["a_sweep_l", "a_slam"], 3.3], "upper2": [2, ["a_upper", "a_slam"], 3.2], "leap_wings2": [2, ["a_leap", "a_wings"], 9.0], "swords": [2, ["b_ring"], 8.0], "sweep_spin2": [2, ["a_sweep_r", "a_sweep_l", "a_spin"], 3.4]}
var curve := PackedFloat32Array(); var ghosts: Array[Ghost] = []
func _ready() -> void:
	parse({}); ground(); await cast(5.0, 1); p.invulnerable = true; b.rig.springs.active = false; Settings.v.shake = 0.0
	var an := p.rig.tree.get_animation(p.rig._path(&"roll")); var tr := an.find_track(^"Armature/Skeleton3D:root", Animation.TYPE_POSITION_3D)
	for i in int(an.length * 60) + 1: curve.append((an.position_track_interpolate(tr, i / 60.0) - an.position_track_interpolate(tr, 0.0)).length() * p.rig.body_scale)
	print("roll travels ", snappedf(curve[-1], 0.01)); var only: PackedStringArray = String(args.get("only", "")).split(",", false); var worst := []; var ph := 1; var t0 := Time.get_ticks_msec(); var frames := 0
	for k: String in CASES:
		if not only.is_empty() and not only.has(k): continue
		var cs: Array = CASES[k]
		if cs[0] != ph and cs[0] == 2: ph = 2; b.ignite(); b.begin_phase2()
		elif cs[0] != ph: continue
		var hits := await run(cs, [[0.0, Vector3.ZERO]]); var blows: Array = []
		for h: float in hits[0].hits:
			if blows.is_empty() or h - blows[-1][1] > 0.3: blows.append([h, h])
			else: blows[-1][1] = h
		print("\n## %s  phase %d  dist %.1f  %s   blows on a standing target: %s" % [k, cs[0], cs[2], str(cs[1]), str(blows.map(func(q: Array) -> String: return "%.2f-%.2f" % q))])
		for bi in blows.size():
			var plan := []; var c0: float = blows[bi][0]; var c1: float = blows[bi][1]
			for a in 8:
				for q in 54: plan.append([c0 - 0.8 + q / 60.0, Vector3(sin(PI + a * PI / 4), 0, cos(PI + a * PI / 4))])
			var res := await run(cs, plan, c1 + 0.55); var line := []; var bw := 0.0; var bl := ""; var names := ["TOWARD", "tow-L", "left", "away-L", "AWAY", "away-R", "right", "tow-R"]
			for a in 8:
				var best := 0; var cur := 0; var endq := 0
				for q in 54:
					var g: Dictionary = res[a * 54 + q]; var ok := true
					for h: float in g.hits: if h > c0 - 0.35 and h < c1 + 0.3: ok = false
					cur = cur + 1 if ok else 0
					if cur > best: best = cur; endq = q
				var ms := best * 1000.0 / 60.0; line.append("%s %d(-%d)" % [names[a], int(ms), int((0.8 - endq / 60.0) * 1000)])
				if ms > bw: bw = ms; bl = names[a]
			print("   blow %d  t=%.2f  best %s %d ms   | %s" % [bi + 1, c0, bl, int(bw), "  ".join(line)]); worst.append([bw, k, bi + 1, bl])
	worst.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0]); print("\nTIGHTEST: ", worst.slice(0, 12).map(func(w: Array) -> String: return "%s#%d %dms %s" % [w[1], w[2], int(w[0]), w[3]])); print("wall s ", (Time.get_ticks_msec() - t0) / 1000.0); get_tree().quit()
func run(cs: Array, plan: Array, until := 0.0) -> Array:
	b.magic.clear(); b.hp = b.max_hp * 0.95; b.force([], 0.0); b.global_position = Vector3(0, 0.02, 0); b.rotation.y = 0.0; b._van_side = 1.0; b._strafe = 1.0; b._drift = Vector3.ZERO; p.revive(Transform3D(Basis(Vector3.UP, PI), Vector3(0, 0.02, cs[2]))); p.invulnerable = true; p.auto = {"world": true, "move": Vector2.ZERO}
	for i in 20: await get_tree().process_frame
	b.global_position = Vector3(0, 0.02, 0); b.rotation.y = 0.0; b._yv = 0.0; b.rng.seed = 5; p.global_position = Vector3(0, 0.02, cs[2]); p.velocity = Vector3.ZERO
	while ghosts.size() < plan.size(): var g := Ghost.new(); g.curve = curve; add_child(g); ghosts.append(g)
	for i in ghosts.size():
		var g := ghosts[i]; g.hits.clear(); g.clock = 0.0
		if i < plan.size(): g.at = plan[i][0]; g.dir = plan[i][1]; g.start = p.global_position; g.step(0.0); Combat.register(g)
		else: Combat.unregister(g)
	b.force((cs[1] as Array).duplicate(), 0.0); var T := 0.0; var stop := until if until > 0.0 else b.sequence_length(cs[1]) + (9.0 if cs[1] == ["b_ring"] else 1.2)
	while T < stop:
		await get_tree().process_frame; T += 1.0 / 60.0
		if absf(get_process_delta_time() - 1.0 / 60.0) > 0.001: printerr("the oracle counts in 60ths of a second: run it with --fixed-fps 60"); get_tree().quit(1); return []
		for i in plan.size(): ghosts[i].step(1.0 / 60.0)
	var out := []
	for i in plan.size(): out.append({"hits": ghosts[i].hits.duplicate()}); Combat.unregister(ghosts[i])
	return out
