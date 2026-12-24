extends Node3D
## The real fight in the real nave with the real camera, HUD and music: a very good player against a chosen order of moves.
##   --part=1|2|12   --free (no order, his own mind decides, with --secs=)   --seed=4   Record: X="--write-movie out.avi" RES=1920x1080 gd.sh run ...
var b: Boss; var p: Player; var c: SoulsCamera; var w: Node3D; var bot: BossBot; var args := {}; var veil: ColorRect; var T := 0.0; var home := Transform3D()
const ACT1 := [["a_thrust"], ["a_sweep_r", "a_sweep_l", "a_slam"], ["CRIT"]]
const ACT2 := [["b_dash_1", "b_dash_2", "b_dash_3"], ["AIR"], ["b_ring"], ["b_spin2"], ["b_nova"]]
func fr(n: int) -> void: for i in n: await get_tree().process_frame
func fade(to: float, s: float) -> void: await create_tween().tween_property(veil, "color:a", to, s).finished
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args(): if a.begins_with("--"): args[a.substr(2).get_slice("=", 0)] = a.get_slice("=", 1) if a.contains("=") else "1"
	var cl := CanvasLayer.new(); cl.layer = 99; add_child(cl); veil = ColorRect.new(); veil.color = Color.BLACK; veil.set_anchors_preset(Control.PRESET_FULL_RECT); cl.add_child(veil); seed(int(args.get("seed", "4")))
	w = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = w; w.set("auto_area", false); add_child(w)
	while not w.get("ready_"): await get_tree().process_frame
	add_child((load("res://ui/ui.tscn") as PackedScene).instantiate()); var cb: GDScript = load("res://cutscene/boss_scenes.gd"); home = cb.call("home"); var mk: Dictionary = w.get("mark")
	b = Boss.new(); add_child(b); b.arena_center = (mk["arena"] as Transform3D).origin; b.arena_radius = float(w.get("arena_radius")); b.dormant(Transform3D(home.basis.rotated(Vector3.UP, PI), home.origin)); b.rng.seed = int(args.get("seed", "4"))
	p = Player.new(); add_child(p); Game.player = p; c = SoulsCamera.new(); add_child(c); c.target = p; Game.state = Game.State.PLAYING; bot = BossBot.new(p, b); add_child(bot); bot.perfect = true; bot.rng.seed = 9
	p.hit_received.connect(func(h: HitInfo, r: int) -> void: if r == HitInfo.Result.HIT: print("%6.2f   HIT %.0f during %s at %.2f, %s, dist %.1f, swing %s" % [T, h.damage, b.cur, b.rig.time, Player.S.keys()[p.st], b.dist(), b.trace.active]))
	await fr(6); await Vfx.warmup(c.cam); Vfx.ash_fall(0.6, 0.2); print("FILM START frame ", Engine.get_process_frames()); var part := String(args.get("part", "12"))
	if part.contains("1"): await stage(1, 8.5); await act(ACT1); await fade(1.0, 0.3)
	if part.contains("2"): await stage(2, 9.0); await act(ACT2); await fade(1.0, 0.7)
	await fr(6); print("FILM END frame ", Engine.get_process_frames(), "  t=%.1f" % T); get_tree().quit()
## Both on their marks, music and light of the phase.
func stage(ph: int, gap: float) -> void:
	Vfx.clear(); var f := -home.basis.z; w.call("set_mood", "arena%d" % ph, 0.0); w.call("fire_ring", ph == 2); b.global_transform = Transform3D(home.basis.rotated(Vector3.UP, PI), home.origin); p.revive(Transform3D(Basis(Vector3.UP, atan2(-f.x, -f.z)), home.origin + f * gap + Vector3.UP * 0.04)); p.auto = {"world": true}; p.sp = 100.0; bot.forget_fight()
	if ph == 1: b.start_fight()
	else: b.ignite(); b.begin_phase2(); Sfx.music("boss2", 0.1)
	b.hold_ai = not args.has("free"); c.set_lock(null); c.snap(); await fr(2); c.set_lock(b); await fr(40 if ph == 1 else 70); fade(0.0, 0.35); await run(0.45)
func act(list: Array) -> void:
	if args.has("free"): await mind(float(args.get("secs", "20"))); return
	for m: Array in list:
		print("%6.2f %s   player %.0f hp, boss %.0f" % [T, str(m), p.hp, b.hp])
		if m[0] == "CRIT": b.poise = 1.0; await settle(10.0); continue
		var t0 := T
		while T - t0 < (0.9 if m[0] != "b_nova" else 2.6) and (T - t0 < 0.35 or not b.magic.haz.is_empty() or p.sp < 60.0): await run(0.0)
		b.force(m.duplicate(), 0.0); await run(0.2); await settle(12.0)
func mind(secs: float) -> void:
	b.moved.connect(func(q: StringName) -> void: print("%6.2f %s   player %.0f hp, boss %.0f" % [T, q, p.hp, b.hp])); await run(secs)
## Play on until he stands and thinks again.
func settle(most: float) -> void:
	var t0 := T; var seen := false
	while T - t0 < most:
		await run(0.0); seen = seen or b.ai in [Boss.A.STAGGER, Boss.A.VICTIM, Boss.A.ATTACK, Boss.A.AIR]
		if seen and b.ai == Boss.A.THINK: return
func run(s: float) -> void:
	var t0 := T
	while true:
		await get_tree().process_frame; T += 1.0 / 60.0; bot.step(get_process_delta_time())
		if args.has("frame") and (b.ai == Boss.A.AIR or b.cur == "b_nova") and int(T * 60.0) % 12 == 0: # where head, feet and hero stand in the picture (0 top, 1 bottom)
			var y := func(v: Vector3) -> float: return c.cam.unproject_position(v).y / get_viewport().get_visible_rect().size.y
			print("%6.2f %-9s %.2f  head %.2f  foot %.2f  hero %.2f..%.2f   dist %.1f  head y %.1f  pitch %.2f" % [T, b.cur, b.rig.time, y.call(b.rig.bone_pos(&"Head")), y.call(b.rig.bone_pos(&"ball_l")), y.call(p.rig.bone_pos(&"Head")), y.call(p.global_position), b.dist(), b.rig.bone_pos(&"Head").y - p.global_position.y, c.pitch])
		if T - t0 >= s: return
