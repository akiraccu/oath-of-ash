extends Node3D
## Valzein in the REAL nave (world.tscn, its light, water, HUD, camera). Two tools:
##   --do=strip --batch="name:a_sweep_r+a_sweep_l:dist:phase:step[:from:to]; ..."   what the player sees, one frame every `step` seconds, with the clip time printed on it   [--dbg live hit capsule] [--cols=8] [--at=x,z hero's place relative to the middle] [--eye=x,y,z,look height: a fixed camera in his own space] [--roll dodge bot]
##   --do=meter --batch="..."  numbers for every string: worst joint-velocity jump at a switch and inside clips, planted foot slide, lowest foot and blade, wings and body inside stone, lens distance to his body, head in the picture
const Bot := preload("res://tests/qa_boss_bot.gd")
var b: Boss; var p: Player; var c: SoulsCamera; var w: Node3D; var args := {"do": "strip", "batch": "sweep:a_sweep_r+a_sweep_l+a_slam:4.2:1:0.15", "cols": "8", "seed": "4", "at": "0,0", "w": "480"}; var ctr := Vector3.ZERO; var home := Transform3D(); var axis := Vector3.BACK
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func headless() -> bool: return DisplayServer.get_name() == "headless"
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): args[a.substr(2).get_slice("=", 0)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	if args.has("hp1"): Boss.HP1 = float(args.hp1)
	if args.has("hp2"): Boss.HP2 = float(args.hp2)
	if args.has("pow"): BossMoves.POWER = float(args.pow)
	seed(int(args.seed)); await build(); await call("do_" + String(args.do)); Engine.time_scale = 1.0; get_tree().quit()
func build() -> void:
	w = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = w; w.set("auto_area", false); add_child(w)
	while not w.get("ready_"): await get_tree().process_frame
	if not headless() and not args.has("nohud"): add_child((load("res://ui/ui.tscn") as PackedScene).instantiate())
	home = CineBoss.home(); ctr = (w.get("mark")["arena"] as Transform3D).origin; axis = home.basis.z
	b = Boss.new(); add_child(b); b.arena_center = ctr; b.arena_radius = float(w.get("arena_radius")); b.dormant(Transform3D(home.basis.rotated(Vector3.UP, PI), home.origin)); b.rng.seed = int(args.seed)
	p = Player.new(); add_child(p); Game.player = p; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; p.auto = {"world": true, "move": Vector2.ZERO}
	for q: Dictionary in Events.player_died.get_connections(): if (q.callable as Callable).get_object() == Game: Events.player_died.disconnect(q.callable)
	await fr(6); if not headless(): await Vfx.warmup(c.cam); Vfx.ash_fall(0.6, 0.2)
	w.call("set_mood", "arena1", 0.0)
var _ph := 0
func phase_(n: int) -> void:
	if n == _ph: return
	_ph = n; b.start_fight(); w.call("set_mood", "arena%d" % n, 0.0); w.call("fire_ring", n == 2)
	if n == 2: b.ignite(); b.begin_phase2()
	else: b.start_fight()
## He stands where `at` says (metres from the middle), looking down the nave or, away from the middle, at the wall; the hero `d` metres in front of him.
func place(d: float, at := Vector2.ZERO) -> void:
	b.magic.clear(); Vfx.clear(); b.force([], 0.0); b.rng.seed = int(args.seed); b._drift = Vector3.ZERO; b._van_side = 1.0; b._strafe = 1.0
	var side := axis.cross(Vector3.UP); var o := ctr + side * at.x + axis * at.y; var f := -axis if at.length() < 1.0 else (o - ctr).slide(Vector3.UP).normalized()
	b.global_transform = Transform3D(Basis(Vector3.UP, atan2(f.x, f.z)), o + Vector3.UP * 0.02); p.revive(Transform3D(Basis(Vector3.UP, atan2(-f.x, -f.z)), o + f * d + Vector3.UP * 0.02)); p.invulnerable = true; p.auto = {"world": true, "move": Vector2.ZERO}; p.sp = 100.0
	b.rig.reset_blend(); c.set_lock(null); c.snap(); await fr(2); c.set_lock(b); await fr(70)
func jobs() -> Array:
	var out := []
	for s: String in String(args.batch).split(";", false): var f := s.strip_edges().split(":"); out.append({"name": f[0], "seq": Array(f[1].split("+")), "d": float(f[2]) if f.size() > 2 else 4.2, "ph": int(f[3]) if f.size() > 3 else 1, "step": float(f[4]) if f.size() > 4 else 0.15, "from": float(f[5]) if f.size() > 5 else 0.0, "to": float(f[6]) if f.size() > 6 else 0.0})
	return out
func at_() -> Vector2: var q := String(args.at).split(","); return Vector2(float(q[0]), float(q[1]))
func go(j: Dictionary) -> void:
	match String(j.seq[0]):
		"CRIT": b._stagger()
		"BREAK": b.phase = 1; b._break_phase()
		"DIE": b.on_death(null)
		_: b.force((j.seq as Array).duplicate(), 0.0)
func do_strip() -> void:
	var im := ImmediateMesh.new(); var mi := MeshInstance3D.new(); mi.mesh = im; mi.top_level = true; add_child(mi); var dm := StandardMaterial3D.new(); dm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; dm.albedo_color = Color(0, 1, 0.3); dm.no_depth_test = true; mi.material_override = dm
	var W := int(args.w); var H := W * 9 / 16; var cl := CanvasLayer.new(); cl.layer = 120; add_child(cl); var lb := Label.new(); lb.add_theme_font_size_override("font_size", 26); lb.position = Vector2(14, 8); lb.add_theme_color_override("font_outline_color", Color.BLACK); lb.add_theme_constant_override("outline_size", 6); cl.add_child(lb)
	for j: Dictionary in jobs():
		phase_(j.ph); await place(j.d, at_()); var bot: Node = null
		if args.has("roll"): bot = Bot.new(p, b); add_child(bot); bot.set("skill", "expert"); bot.set("pacifist", true)
		var eye: Camera3D = null
		if args.has("eye"): var e := String(args.eye).split(","); eye = Camera3D.new(); eye.fov = 38.0; add_child(eye); eye.global_position = b.global_position + b.global_basis.orthonormalized() * Vector3(float(e[0]), float(e[1]), float(e[2])); eye.look_at(b.global_position + Vector3.UP * float(e[3])); eye.make_current()
		go(j); var t := 0.0; var next := float(j.from); var shots: Array[Image] = []; var g := 0; var idle := 0
		while g < 1500:
			await get_tree().process_frame; g += 1; t += 1.0 / 60.0; if bot: bot.call("step", 1.0 / 60.0)
			if args.has("dbg"):
				im.clear_surfaces()
				if b.trace.active:
					im.surface_begin(Mesh.PRIMITIVE_LINES); var x := b.sword.global_transform.orthonormalized(); var sc := b.sword.global_basis.get_scale().y; var a := x * (b.trace.a * sc); var z := x * (b.trace.b * sc); var u := (z - a).normalized(); var s1 := u.cross(Vector3.UP).normalized() * b.trace.r; var s2 := u.cross(s1).normalized() * b.trace.r
					for q in 8: var an := TAU * q / 8; var o := s1 * cos(an) + s2 * sin(an); im.surface_add_vertex(a + o); im.surface_add_vertex(z + o)
					im.surface_end()
			lb.text = "%.2f  %s %.2f%s" % [t, b.rig.clip, b.rig.time, "  HIT" if b.trace.active else ""]
			if t >= next:
				await RenderingServer.frame_post_draw; var a1 := get_viewport().get_texture().get_image(); a1.resize(W, H, Image.INTERPOLATE_LANCZOS); a1.convert(Image.FORMAT_RGB8); shots.append(a1); next += float(j.step)
			if float(j.to) > 0.0 and t > float(j.to): break
			if float(j.to) <= 0.0 and not b.ai in [Boss.A.ATTACK, Boss.A.AIR, Boss.A.STAGGER, Boss.A.VICTIM, Boss.A.CINE] and b.rig.clip == &"": idle += 1; if idle > 20: break
		var cols := int(args.cols); var sheet := Image.create(W * cols, H * ceili(float(shots.size()) / cols), false, Image.FORMAT_RGB8)
		for i in shots.size(): sheet.blit_rect(shots[i], Rect2i(0, 0, W, H), Vector2i(i % cols * W, i / cols * H))
		DirAccess.make_dir_recursive_absolute("user://shots"); sheet.save_jpg("user://shots/qb_%s.jpg" % j.name, 0.86); print("saved qb_", j.name, "  ", shots.size(), " frames, ", snappedf(t, 0.01), " s"); if bot: bot.queue_free()
		if eye: eye.queue_free(); c.cam.make_current()

# ---------------------------------------------------------------- numbers
const JOINTS: Array[StringName] = [&"pelvis", &"spine_03", &"Head", &"hand_r", &"hand_l", &"ball_l", &"ball_r", &"wing_l_2", &"wing_r_2", &"wing_l_3a_tip", &"wing_r_3a_tip"]
var P := {}; var V := {}; var lab := ""; var last := &""; var since := 99; var pops := {}; var R := {}; var fr_ := 0; var _fp := {}; var _fv := {}
func meas() -> void:
	fr_ += 1; var cn := b.rig.clip
	if cn != last: lab = "%s>%s" % [last if last else &"loco", cn if cn else &"loco"]; last = cn; since = 0
	since += 1
	for q: StringName in JOINTS:
		var x := b.rig.bone_pos(q) - b.global_position
		if P.has(q):
			var v: Vector3 = (x - P[q]) * 60.0
			if V.has(q) and b.rig.visible and fr_ > 4:
				var jmp: float = (v - V[q]).length(); var L := lab if since <= 14 else "(in) " + String(cn if cn else &"loco")
				if jmp > float(pops.get(L, [0.0])[0]): pops[L] = [snappedf(jmp, 0.1), q, snappedf(b.rig.time, 0.01)]
			V[q] = v
		P[q] = x
	if not b.rig.visible: return
	for q: StringName in [&"ball_l", &"ball_r"]: # planted foot: low and it was low the frame before
		var x := b.rig.bone_pos(q); var low := x.y - ctr.y
		R.foot = minf(R.get("foot", 9.0), low); if low < float(R.get("footl", 9.0)): R.footl = low; R.foott = "%s %.2f" % [cn, b.rig.time]
		if _fp.has(q) and low < 0.12 and (_fp[q] as Vector3).y - ctr.y < 0.12 and not b.airborne(): var s: float = (x - (_fp[q] as Vector3)).slide(Vector3.UP).length(); var k := String(cn if cn else &"loco") + ("*" if since <= 14 else ""); var sl: Dictionary = R.get_or_add("slide", {}); sl[k] = float(sl.get(k, 0.0)) + s
		_fp[q] = x
	var tip := b.trace.tip().y - ctr.y; if tip < float(R.get("tip", 9.0)): R.tip = tip; R.tipt = "%s %.2f" % [cn, b.rig.time]
	var sp := get_world_3d().direct_space_state; var chest := b.rig.bone_pos(&"spine_03")
	for q: StringName in [&"wing_l_2", &"wing_r_2", &"wing_l_3a_tip", &"wing_r_3a_tip", &"wing_l_3b_tip", &"wing_r_3b_tip", &"Head"]: # stone between his chest and the wing = the wing is inside it
		if b.rig.bone(q) < 0: continue
		var ry := sp.intersect_ray(PhysicsRayQueryParameters3D.create(chest, b.rig.bone_pos(q), 1))
		if ry: R.stone = int(R.get("stone", 0)) + 1; var dd := (ry.position as Vector3).distance_to(b.rig.bone_pos(q)); if dd > float(R.get("deep", 0.0)): R.deep = dd; R.deept = "%s %s %.2f" % [q, cn, b.rig.time]
	var cam := c.cam.global_position; var near := 99.0
	for s: PackedVector3Array in b.hurt_segments(): near = minf(near, Geometry3D.get_closest_point_to_segment(cam, s[0], s[1]).distance_to(cam) - s[2].x)
	for q: StringName in [&"wing_l_2", &"wing_r_2", &"wing_l_3a_tip", &"wing_r_3a_tip"]: near = minf(near, b.rig.bone_pos(q).distance_to(cam))
	if near < float(R.get("lens", 99.0)): R.lens = near; R.lenst = "%s %.2f" % [cn, b.rig.time]
	var y := c.cam.unproject_position(b.rig.bone_pos(&"Head")).y / get_viewport().get_visible_rect().size.y; if c.cam.is_position_behind(b.rig.bone_pos(&"Head")): y = -9.0
	if y < 0.0: R.headout = int(R.get("headout", 0)) + 1
func do_meter() -> void:
	b.rig.springs.active = false; b.rig.pose_ready.connect(meas); var all := {}
	for j: Dictionary in jobs():
		phase_(j.ph); await place(j.d, at_()); P.clear(); V.clear(); pops = {}; R = {}; _fp.clear(); last = b.rig.clip; since = 99; fr_ = 0; go(j); var g := 0; var idle := 0; var line := ""; var on := false
		while g < 1500 and idle < 30:
			await get_tree().process_frame; g += 1; if not b.ai in [Boss.A.ATTACK, Boss.A.AIR, Boss.A.STAGGER, Boss.A.CINE] and b.rig.clip == &"": idle += 1
			if b.trace.active and not on: line += " %.1fm/%.0f" % [b.dist(), rad_to_deg(b.angle_to_player())]
			on = b.trace.active
		var sl := {}; for k: String in R.get("slide", {}): if float(R.slide[k]) > 0.25: sl[k] = snappedf(R.slide[k], 0.01)
		print("== %s %s from %.1f p%d  blows at%s\n   foot low %.2f (%s)  blade low %.2f (%s)  slide %s\n   stone %d frames, deepest %.2f (%s)   lens %.2f (%s)  head out %d" % [j.name, "+".join(PackedStringArray(j.seq)), j.d, j.ph, line, R.get("footl", 9.0), R.get("foott", ""), R.get("tip", 9.0), R.get("tipt", ""), sl, R.get("stone", 0), R.get("deep", 0.0), R.get("deept", ""), R.get("lens", 99.0), R.get("lenst", ""), R.get("headout", 0)])
		for k: String in pops:
			if not all.has(k) or float(all[k][0]) < float(pops[k][0]): all[k] = pops[k]
	var ks := all.keys(); ks.sort_custom(func(x: String, y: String) -> bool: return all[x][0] > all[y][0]); print("POPS (m/s per frame)"); for k: String in ks: if float(all[k][0]) > 6.0: print("   %-28s %s" % [k, all[k]])

# ---------------------------------------------------------------- three people play
## --do=sim --skill=novice|good|expert|perfect --fights=20 --secs=50 (wall) --seed=1 --vigor=2 --strength=1 --endurance=0 --weapon=ls [--phase=2] [--pacifist] [--log]
var ft := 0.0; var pt := [0.0, 0.0]; var over := false; var src := {}; var openers := [{}, {}]; var per := [[], []]; var cur_open := [{}, {}]; var lull := 0.0; var worst := 0.0; var win_ := [[], []]; var _all := 0.0; var _squeezed := 0.0; var _rim := 0.0; var _blow := 0.0; var _mm := 0; var _had := false; var hits := 0; var rows: Array = []; var ptm := [[], []]; var dmg_log := []; var whys := {}; var cutsl := [0, 0.0]
func do_sim() -> void:
	b.rig.springs.active = false; p.rig.springs.active = false; Settings.v.shake = 0.0; var sk := String(args.get("skill", "good")); var bot := QaBossBot.new(p, b); add_child(bot); bot.skill = sk; bot.pacifist = args.has("pacifist"); bot.verbose = args.has("log"); bot.rng.seed = int(args.seed) * 31 + 7; b.rng.seed = int(args.seed) * 7 + 3
	var s: Dictionary = Game.progress.stats; for k: String in ["vigor", "strength", "endurance"]: s[k] = int(args.get(k, {"vigor": 2, "strength": 1}.get(k, 0)))
	if args.has("weapon") and args.weapon != "ls": p.give_weapon(args.weapon); p.equip(args.weapon, true)
	b.strings.connect(func(q: Array) -> void: var k := "+".join(PackedStringArray(q)); openers[b.phase - 1][k] = int(openers[b.phase - 1].get(k, 0)) + 1; cur_open[b.phase - 1][k] = 1)
	p.hit_received.connect(func(h: HitInfo, r: int) -> void:
		if r != HitInfo.Result.HIT: return
		hits += 1; var k: String = b.cur if b.trace.active else "magic/" + String(h.kind) + "/" + b.cur; var e: Array = src.get_or_add(k, [0, 0.0, 0]); e[0] += 1; e[1] += h.damage; if p.hp <= 0.0: e[2] += 1
		var y := bot.reason(); var yk := y.get_slice(" ", 0) if y.begins_with("mistake") or y.begins_with("busy") else y.get_slice(" ", 0) + " " + y.get_slice(" ", 1); whys[yk] = int(whys.get(yk, 0)) + 1
		if args.has("why") and not y.begins_with("mistake") or args.has("log"): print("  %6.1f hit %-22s %.0f  clip %.2f  hero %s %.2f sp %.0f  dist %.1f  haz %s  <- %s" % [ft, k, h.damage, b.rig.time, Player.S.keys()[p.st], p.rig.time, p.sp, b.dist(), str(b.magic.haz.map(func(z: BossMagic.Haz) -> String: return "%.2f" % z.eta(p))), y]))
	Events.enemy_damaged.connect(func(_e: Node, dm: float, _c: bool) -> void: cutsl[0] += 1; cutsl[1] += dm)
	Events.boss_defeated.connect(func(_x: Node) -> void: row("WIN")); if args.has("log"): b.moved.connect(func(q: StringName) -> void: print("%6.1f %-10s dist %.1f  boss %.0f  hero %.0f sp %.0f" % [ft, q, b.dist(), b.hp, p.hp, p.sp]))
	if args.has("log"): Events.enemy_damaged.connect(func(_e: Node, dm: float, cr: bool) -> void: print("  %6.1f    cut %.0f%s  (%s %.2f)" % [ft, dm, " CRIT" if cr else "", b.rig.clip, b.rig.time]))
	Vfx.set_process(false); var wall := Time.get_ticks_msec(); var n := 0; var gs := 0.0; var most := float(args.get("secs", "50")) * 1000.0
	while Time.get_ticks_msec() - wall < most and n < int(args.get("fights", "99")):
		n += 1; over = false; ft = 0.0; pt = [0.0, 0.0]; cur_open = [{}, {}]; lull = 0.0; Game.progress.flags.erase("boss_dead"); Engine.time_scale = 1.0; b.reset(); p.revive(Transform3D(Basis(Vector3.UP, atan2(axis.x, axis.z)), home.origin - axis * 8.0 + Vector3.UP * 0.02)); p.auto = {"world": true}; p.flasks = 4; bot.new_fight(); Combat.register(p); b.start_fight(); if args.get("phase", "1") == "2": b.ignite(); b.begin_phase2()
		while not over and Time.get_ticks_msec() - wall < most:
			await get_tree().process_frame; var d := get_process_delta_time(); gs += d; if not args.has("nolock") and c.lock == null and not p.dead: c.set_lock(b)
			bot.step(d); watch(d)
			if p.dead: row("dead")
			elif ft > 600.0: row("LONG")
	var wins := rows.filter(func(r: Array) -> bool: return r[0] == "WIN"); print("RESULT %s seed %s: %d fights %d wins, phase 2 reached %d | %.0f s played in %.0f s | hits %d rolls %d heals %d (%d of them worked) answers %s" % [sk, args.seed, rows.size(), wins.size(), rows.filter(func(r: Array) -> bool: return r[3] == 2).size(), gs, (Time.get_ticks_msec() - wall) / 1000.0, hits, bot.rolls, bot.heals, bot.drunk, str(bot.answers)])
	for i in 2: print("phase %d: length when finished %s | openings per phase %s of %d kinds | from his last blow to his next move %s" % [i + 1, qt(ptm[i]), qt(per[i]), openers[i].size(), qt(win_[i])]); print("   ", openers[i])
	var ks := src.keys(); ks.sort_custom(func(x: String, y: String) -> bool: return src[x][1] > src[y][1]); var o := ""; for k: String in ks: o += "%s %dx %.0f (%d kills), " % [k, src[k][0], src[k][1], src[k][2]]
	var sp_ := ""; for k: String in bot.spent: sp_ += "%s %.0f%%, " % [k, 100.0 * bot.spent[k] / maxf(gs, 1.0)]
	print("his cuts landed %d in %d openings (%.2f), %.1f damage a second | time: %s" % [cutsl[0], win_[0].size() + win_[1].size(), float(cutsl[0]) / maxf(win_[0].size() + win_[1].size(), 1), cutsl[1] / maxf(gs, 1.0), sp_])
	print("hurt by: ", o, "\nwhy ", whys, "  longest lull %.1f s" % worst, "  camera squeezed below 1.6 m %.1f %% of the time, hero within 3 m of the rim %.1f %%" % [100.0 * _squeezed / maxf(_all, 1.0), 100.0 * _rim / maxf(_all, 1.0)])
func qt(a: Array) -> String:
	if a.is_empty(): return "-"
	a = a.duplicate(); a.sort(); return "n %d: %.1f / %.1f / %.1f" % [a.size(), a[int(a.size() * 0.1)], a[a.size() / 2], a[int(a.size() * 0.9)]]
func watch(d: float) -> void:
	if args.has("pacifist"): p.hp = p.max_hp; b.hp = maxf(b.hp, b.max_hp * 0.4)
	if b.ai == Boss.A.CINE or b.dead or over: return
	ft += d; pt[b.phase - 1] += d; _all += d; if c._d < 1.6: _squeezed += d
	if (p.global_position - ctr).slide(Vector3.UP).length() > 18.0: _rim += d
	if b.ai == Boss.A.ATTACK and b.trace.active: _blow = ft; _had = b.seq.is_empty()
	if b.moves_made != _mm: _mm = b.moves_made; if _had and _blow > 0.0: win_[b.phase - 1].append(ft - _blow)
	if b.moves_made != _mm or b.ai in [Boss.A.ATTACK, Boss.A.AIR]: _had = _had and b.ai != Boss.A.AIR
	if b.ai in [Boss.A.ATTACK, Boss.A.AIR, Boss.A.STAGGER, Boss.A.VICTIM] or not b.magic.haz.is_empty(): lull = 0.0
	else: lull += d; worst = maxf(worst, lull)
func row(r: String) -> void:
	if over: return
	over = true; rows.append([r, ft, pt.duplicate(), b.phase]); if r == "WIN" or b.phase == 2: ptm[0].append(pt[0]); per[0].append(cur_open[0].size())
	if r == "WIN": ptm[1].append(pt[1]); per[1].append(cur_open[1].size())
	print("%-5s %4.0f s (%3.0f + %3.0f)  boss p%d %3.0f%%  hero %.0f hp %d flasks  openings %d + %d" % [r, ft, pt[0], pt[1], b.phase, 100.0 * b.hp / b.max_hp, p.hp, p.flasks, cur_open[0].size(), cur_open[1].size()])
## --do=reach   which of the hero's cuts reach a standing Valzein, from how far, out of a stand and out of a roll towards him
func do_reach() -> void:
	if args.has("br"): b.body_radius = float(args.br)
	b.rig.springs.active = false; phase_(1); var got := [0.0]; Events.enemy_damaged.connect(func(_e: Node, dm: float, _c: bool) -> void: got[0] += dm)
	for wp: String in ["ls", "gs", "kt"]:
		if wp != "ls": p.give_weapon(wp)
		p.equip(wp, true)
		for how: String in ["stand", "roll", "combo2", "side", "behind"]:
			var line := ""
			for L: float in [1.4, 1.7, 2.0, 2.3, 2.6, 2.9, 3.2]:
				await place(L); b.hp = b.max_hp; if how in ["side", "behind"]: var f := (p.global_position - b.global_position).slide(Vector3.UP).rotated(Vector3.UP, PI * (0.5 if how == "side" else 0.95)); p.global_position = b.global_position + f; b.set_process(false)
				got[0] = 0.0; p.auto = {"world": true, "move": Vector2.ZERO, "press": {}}
				if how == "roll": var t := b.to_player(); p.global_position += t * 4.2; await fr(2); p.auto = {"world": true, "move": Vector2(-t.x, -t.z), "press": {"dodge": true}}; await fr(1); p.auto = {"world": true, "move": Vector2.ZERO, "press": {}}; await fr(20)
				p.auto = {"world": true, "move": Vector2.ZERO, "press": {"attack": true}}; await fr(1); p.auto.press = {}; await fr(2); if how == "combo2": await fr(18); p.auto.press = {"attack": true}; await fr(1); p.auto.press = {}
				await fr(95); line += "  %.1f>%.1f: %3.0f" % [L, b.dist(), got[0]]; b.set_process(true)
			print(wp, " ", how, line)
## --do=rim   metres of free air from the middle to the first stone, every 15 degrees, at knee, chest and wing height; 0 = down the nave (where he looks when he waits)
func do_rim() -> void:
	var sp := get_world_3d().direct_space_state; var side := axis.cross(Vector3.UP); print("radius ", b.arena_radius, "  middle ", ctr, " home ", home.origin, " axis ", axis)
	for h: float in [0.6, 2.0, 4.5]:
		var o := "h %.1f " % h
		for i in 24: var u := axis.rotated(Vector3.UP, TAU * i / 24.0); var r := sp.intersect_ray(PhysicsRayQueryParameters3D.create(ctr + Vector3.UP * h, ctr + Vector3.UP * h + u * 40.0, 1)); o += " %d:%.1f" % [i * 15, (r.position as Vector3).distance_to(ctr + Vector3.UP * h) if r else 99.0]
		print(o)
	p.invulnerable = true; b.dormant(b.home); b.collision_layer = 0; var o2 := "hero walks as far as "
	for i in 24:
		var u := axis.rotated(Vector3.UP, TAU * i / 24.0); p.revive(Transform3D(Basis(), ctr + u * 14.0 + Vector3.UP * 0.05)); p.auto = {"world": true, "move": Vector2(u.x, u.z), "hold": {"sprint": true}}; await fr(260); o2 += " %d:%.1f" % [i * 15, (p.global_position - ctr).slide(Vector3.UP).length()]
	print(o2, "   side ", side)
## --do=touch --batch="n:a_thrust:6:1;..."   clip second at which the visible blade first enters a hero who stands still, for every blow (the truth behind BossMoves.TOUCH)
func do_touch() -> void:
	b.rig.springs.active = false
	for j: Dictionary in jobs():
		phase_(j.ph); await place(j.d, at_()); go(j); var g := 0; var got := {}; var inn := {}
		while g < 2400 and (g < 10 or b.ai in [Boss.A.ATTACK, Boss.A.AIR]):
			await get_tree().process_frame; g += 1
			if not b.trace.active: continue
			var x := b.sword.global_transform.orthonormalized(); var sc := b.sword.global_basis.get_scale().y; var q := Geometry3D.get_closest_points_between_segments(x * (b.trace.a * sc), x * (b.trace.b * sc), p.global_position + Vector3.UP * 0.35, p.global_position + Vector3.UP * 1.45)
			var hs: Array = b.rig.m.get("hit", []); var i := 0; while i < hs.size() - 1 and b.rig.time > float(hs[i][1]) + 0.01: i += 1
			var k := "%s:%d" % [b.rig.clip, i]
			if q[0].distance_to(q[1]) < b.trace.r + 0.36:
				if not got.has(k): got[k] = [snappedf(b.rig.time, 0.001), snappedf(b.dist(), 0.1), hs[i][0], hs[i][1]]
				inn[k] = snappedf(b.rig.time, 0.001)
		print(j.name, " from ", j.d, "  ", got, "  until ", inn)
## --do=camp --secs=6   is there a place or a trick where he cannot touch you? One lazy habit after the other, `secs` wall seconds each, both phases
func do_camp() -> void:
	b.rig.springs.active = false; p.rig.springs.active = false; Settings.v.shake = 0.0; Vfx.set_process(false); var got := [0, 0.0, 0.0]; b.hold_ai = false
	p.hit_received.connect(func(_h: HitInfo, r: int) -> void: if r == HitInfo.Result.HIT: got[0] += 1; got[2] = maxf(got[2], got[1]); got[1] = 0.0)
	for ph in [1, 2]:
		for how: String in ["hug his back", "run in circles", "walk away"] if args.has("lazy") else ["stand in the middle", "back to the gate", "niche 30", "niche 225", "wall 90", "behind the altar", "hug his back", "run in circles", "walk away"]:
			b.reset(); await fr(2); b.start_fight(); if ph == 2: b.ignite(); b.begin_phase2()
			b.hold_ai = false; var u := axis; var r := 0.0
			match how:
				"back to the gate": u = -axis; r = 22.0
				"niche 30": u = axis.rotated(Vector3.UP, deg_to_rad(30.0)); r = 20.5
				"niche 225": u = axis.rotated(Vector3.UP, deg_to_rad(225.0)); r = 20.5
				"wall 90": u = axis.rotated(Vector3.UP, PI * 0.5); r = 20.5
				"behind the altar": r = 19.6
				"run in circles", "walk away": r = 12.0
			var mm := b.moves_made; var spot := ctr + u * r + Vector3.UP * 0.05; p.revive(Transform3D(Basis(), spot)); p.rig.m = {}; p.invulnerable = false; got[0] = 0; got[1] = 0.0; got[2] = 0.0; var wall := Time.get_ticks_msec(); var gs := 0.0
			while Time.get_ticks_msec() - wall < float(args.get("secs", "6")) * 1000.0:
				await get_tree().process_frame; var d := get_process_delta_time(); gs += d; got[1] += d; p.hp = p.max_hp; b.hp = b.max_hp * 0.7; var mv := Vector3.ZERO; var hold := {}
				match how:
					"hug his back": mv = (b.global_position - b.global_basis.z * 1.3 - p.global_position).slide(Vector3.UP); mv = mv.limit_length(1.0)
					"run in circles": var o := (p.global_position - ctr).slide(Vector3.UP); mv = o.cross(Vector3.UP).normalized() + o.normalized() * clampf((15.0 - o.length()) * 0.5, -1.0, 1.0); hold = {"sprint": true}
					"walk away": mv = -b.to_player() * -1.0; if (p.global_position - ctr).slide(Vector3.UP).length() > 17.0: mv = mv.cross(Vector3.UP)
					_: if p.st == Player.S.FREE and p.global_position.distance_to(spot) > 0.5: mv = (spot - p.global_position).slide(Vector3.UP).limit_length(1.0)
				p.auto = {"world": true, "move": Vector2(mv.x, mv.z), "hold": hold}
			print("phase %d  %-20s %4.0f s, %3d hits, one every %.1f s, longest time untouched %.1f s   [he %s %s made %d moves, %.1f m away, hero %s]" % [ph, how, gs, got[0], gs / maxf(got[0], 1), maxf(got[1], got[2]), Boss.A.keys()[b.ai], b.cur, b.moves_made - mm, b.dist(), Player.S.keys()[p.st]])
## --do=hug   which of his moves reaches a hero who sticks to his back (he walks after it all the time)? Three tries each
func do_hug() -> void:
	b.rig.springs.active = false; p.rig.springs.active = false; Settings.v.shake = 0.0; Vfx.set_process(false); var got := [0]
	p.hit_received.connect(func(_h: HitInfo, r: int) -> void: if r == HitInfo.Result.HIT: got[0] += 1)
	for job: Array in [[1, ["a_spin"]], [1, ["a_stomp"]], [1, ["a_back"]], [1, ["a_back", "a_thrust"]], [1, ["a_wings"]], [1, ["a_sweep_r", "a_sweep_l"]], [1, ["a_stomp", "a_spin"]], [2, ["b_spin2"]], [2, ["a_wings"]], [2, ["a_stomp", "b_spin2"]], [2, ["a_back", "b_dash_3"]], [2, ["b_flurry"]]]:
		var hits := 0; var tries := 0; var far := 0.0
		for i in 3:
			b.reset(); await fr(2); b.start_fight(); if job[0] == 2: b.ignite(); b.begin_phase2()
			b.hold_ai = true; b.global_position = ctr + Vector3.UP * 0.02; await fr(20); p.revive(Transform3D(Basis(), b.global_position - b.global_basis.z * 1.3)); p.rig.m = {}; p.invulnerable = false; got[0] = 0; b.force((job[1] as Array).duplicate()); var s := 0
			while s < 330 and (b.ai == Boss.A.ATTACK or s < 30):
				await get_tree().process_frame; s += 1; p.hp = p.max_hp; var mv := (b.global_position - b.global_basis.z * 1.3 - p.global_position).slide(Vector3.UP).limit_length(1.0); p.auto = {"world": true, "move": Vector2(mv.x, mv.z)}; far = maxf(far, b.dist())
			tries += 1; hits += 1 if got[0] > 0 else 0
		print("phase %d  %-28s reached him in %d of %d, he got at most %.1f m away" % [job[0], str(job[1]), hits, tries, far])
## --do=span   how far his wing tips reach from his middle in every move, and at which height
func do_span() -> void:
	b.rig.springs.active = false; p.invulnerable = true; Vfx.set_process(false); Settings.v.shake = 0.0
	for job: Array in [[1, "a_wings"], [1, "a_spin"], [1, "a_sweep_r"], [1, "a_slam"], [1, "a_leap"], [1, "a_back"], [2, "b_spin2"], [2, "b_flurry"], [2, "b_ring"], [2, "b_fissure"], [2, "b_nova"], [2, "b_dash_1"], [2, "b_dash_3"]]:
		b.reset(); await fr(2); b.start_fight(); if job[0] == 2: b.ignite(); b.begin_phase2()
		b.hold_ai = true; b.global_position = ctr + Vector3.UP * 0.02; await fr(20); p.global_position = ctr - axis * 5.0; await fr(2); b.force([job[1]]); var s := 0; var m := 0.0; var h := 0.0; var over := 0
		while s < 330 and (b.ai == Boss.A.ATTACK or s < 30):
			await get_tree().process_frame; s += 1; var far := 0.0
			for w: String in ["wing_l_3a_tip", "wing_l_3b_tip", "wing_l_3c_tip", "wing_r_3a_tip", "wing_r_3b_tip", "wing_r_3c_tip"]:
				var q := b.rig.bone_pos(StringName(w)); var r := (q - b.global_position).slide(Vector3.UP).length(); far = maxf(far, r)
				if r > m: m = r; h = q.y - b.global_position.y
			over += 1 if far > 4.5 else 0
		print("span %-10s %.1f m at height %.1f, wider than 4.5 m in %d frames" % [job[1], m, h, over])
