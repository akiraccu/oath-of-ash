extends Node
## QA: plays the real core/boot.tscn from the title to the ending with nothing but simulated key, mouse and pad events, and watches for soft locks all the way.
##   X="--headless" Q=400000 pipeline/gd.sh run 100 res://tests/qa_flow.tscn -- --part=hill --save=user://qa_a.json [--dev=pad] [--mul=60] [--watch] [--sheet=name] [--trace]
##   parts (each one starts where the save of the one before ends):  hill  title, menus, New Game, opening, graves, Oldren, Oathflame, level up, back to the title
##   ward  Continue, bridge, ward, claymore, rampart, katana, gate, rest     steps  Continue, the way up, elite, second flame     boss  mist, seraph, both phases, altar, ending, credits, title, Continue
##   --watch: the cutscenes run in full, otherwise they are skipped with the key    --mul: extra strength levels    attack parts live in qa_abuse.gd
class Errs extends Logger: ## every engine and script error of the run, once
	var seen := {}; var mx := Mutex.new()
	func _log_error(f: String, file: String, line: int, code: String, why: String, _n: bool, type: int, _bt: Array[ScriptBacktrace]) -> void:
		if type == ERROR_TYPE_WARNING: return
		var k := "%s:%d %s  %s %s" % [file.get_file(), line, f, code, why]; mx.lock(); seen[k] = int(seen.get(k, 0)) + 1; mx.unlock()
var A := {"part": "hill", "dev": "kb", "mul": "0", "cols": "4", "w": "640"}; var boot: Boot; var D: Director; var ui: GameUI; var pad := false; var bad := 0; var errs := Errs.new(); var imgs: Array[Image] = []
var down := {}; var T := 0.0; var fade_a := 0.0; var box := false; var rng := RandomNumberGenerator.new(); var _log_t := 0.0; var hush := false ## hush: the watchdog looks away (the bot does something odd on purpose)
func _ready() -> void:
	for a: String in OS.get_cmdline_user_args():
		if a.begins_with("--"): var i := a.find("="); A[a.substr(2, (i if i > 0 else a.length()) - 2)] = a.substr(i + 1) if i > 0 else "1"
	OS.add_logger(errs); process_mode = Node.PROCESS_MODE_ALWAYS; process_priority = -100; pad = A.dev == "pad"; rng.seed = int(A.get("seed", "1"))
	Events.fade.connect(func(al: float, _t: float, _c: Color) -> void: fade_a = al); Events.letterbox.connect(func(on: bool) -> void: box = on)
	boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); add_child(boot); D = boot.director; ui = boot.ui; await boot.at_title; say("title after %d ms" % Time.get_ticks_msec())
	for q: String in String(A.part).split(","): say("== " + q); await call(q)
	finish()
func finish() -> void:
	for k: String in errs.seen: print("  ERROR x%d  %s" % [errs.seen[k], k]); bad += 1
	print("QA %s dev=%s: %d bad, %.0f s of play, deaths %d" % [A.part, A.dev, bad, T, int(Game.progress.deaths)]); _sheet(); OS.remove_logger(errs); get_tree().quit()
func say(s: String) -> void: print("[%6.1f] %s" % [T, s])
func ok(c: bool, s: String) -> bool:
	print("[%6.1f]   %s %s" % [T, "ok  " if c else "FAIL", s])
	if not c: bad += 1
	return c
func f(n := 1) -> void: for i in n: await get_tree().process_frame
func secs(s: float) -> void:
	var e := T + s
	while T < e: await get_tree().process_frame
func until(c: Callable, lim: float, what: String, quiet := false) -> bool:
	var t0 := T
	while not c.call() and T - t0 < lim: await get_tree().process_frame
	var r := T - t0 < lim
	if not r or not quiet: ok(r, "%s (%.1f s)" % [what, T - t0])
	return r

# ---------------------------------------------------------------- watchdog
var _w := {}
func _bad_for(k: String, c: bool, d: float, lim: float, msg: String) -> void: ## something is allowed for a moment only
	if not c: _w[k] = 0.0; return
	var o := float(_w.get(k, 0.0)); _w[k] = o + d
	if o < lim and o + d >= lim and not hush: ok(false, "WATCH " + msg + "  state %d busy %s dbusy %s st %s clip %s" % [Game.state, boot.busy, D.busy, Player.S.keys()[Game.player.st] if is_instance_valid(Game.player) else "-", Game.player.rig.clip if is_instance_valid(Game.player) and Game.player.rig else &"-"])
func _process(d: float) -> void:
	T += d / maxf(Engine.time_scale, 0.01); var rd := d / maxf(Engine.time_scale, 0.01)
	if boot == null or D == null: return
	var s := Game.state; var play := s == Game.State.PLAYING; var p := Game.player
	_bad_for("fade", play and fade_a > 0.5 and not boot.busy and not Game.resting, rd, 3.0, "black picture in play")
	_bad_for("cine", play and is_instance_valid(Game.cam) and Game.cam.cine and not boot.busy, rd, 0.3, "camera not given back")
	_bad_for("box", play and box, rd, 0.5, "letterbox in play")
	_bad_for("slow", absf(Engine.time_scale - 1.0) > 0.01, rd, 4.0, "time scale %.2f stays" % Engine.time_scale)
	_bad_for("paused", get_tree().paused and s != Game.State.MENU and not D._held, rd, 0.3, "tree paused outside the menu")
	_bad_for("menu", s == Game.State.MENU and ui.stack.is_empty(), rd, 1.5, "menu state without a menu")
	_bad_for("rest", Game.resting and not ui._rest_open, rd, 6.0, "resting without a rest menu")
	_bad_for("busy", boot.busy and not D.busy and not s in [Game.State.BOOT, Game.State.DEAD] and ui.credits == null, rd, 12.0, "boot stays busy")
	_bad_for("boot", s == Game.State.BOOT and T > 5.0, rd, 400.0, "loading never ends")
	_bad_for("dead", s == Game.State.DEAD, rd, 12.0, "death never ends")
	_bad_for("rctl", Game.resting and Game.can_control(), rd, 0.01, "control while resting")
	if play and is_instance_valid(p):
		_bad_for("vis", not p.visible or not p.can_process(), rd, 0.5, "knight missing"); _bad_for("auto", not p.auto.is_empty() and not boot.busy, rd, 0.3, "knight still on strings"); _bad_for("script", p.st == Player.S.SCRIPT and not Game.resting, rd, 11.0, "knight stuck in a scripted clip"); _bad_for("fall", p.st == Player.S.FALL, rd, 8.0, "falls for ever")
		_bad_for("hud", ui.hud.vis < 0.5 and not Game.resting and not boot.busy and (p.hp < p.max_hp * 0.5 or p.sp < p.max_st * 0.5), rd, 1.0, "no HUD in need"); _bad_for("inv", p.invulnerable and p.st == Player.S.FREE and not boot.busy and not Game.resting and not A.has("god"), rd, 1.0, "invulnerable for free")
		if A.has("god"): p.invulnerable = true
	if A.has("trace") and is_instance_valid(p): _log_t -= rd; if _log_t <= 0.0: _log_t = float(A.trace) if float(A.trace) > 0.1 else 2.0; print("    .. %.1f state %d st %s clip %s hp %.0f sp %.0f at %s lock %s ash %d music %s yaw %.2f keys %s" % [T, s, Player.S.keys()[p.st], p.rig.clip, p.hp, p.sp, p.global_position.snapped(Vector3.ONE * 0.1), Game.cam.lock, Game.progress.ash, Sfx.music_name, Game.cam.yaw, down.keys().filter(func(k: String) -> bool: return down[k])])

# ---------------------------------------------------------------- hands
func _send(e: InputEvent) -> void: Input.parse_input_event(e); Input.flush_buffered_events()
func _ev(a: String) -> InputEvent: ## what the player would press for it on this device
	for e: InputEvent in InputMap.action_get_events(a): if (e is InputEventJoypadButton or e is InputEventJoypadMotion) == pad: return e
	return null
func press(a: String, on: bool) -> void:
	if a == "sprint" and pad: a = "dodge"
	if bool(down.get(a, false)) == on: return
	down[a] = on; var q := _ev(a)
	if q == null: ok(false, "no %s input for %s" % [A.dev, a]); return
	var e: InputEvent = q.duplicate()
	if e is InputEventKey: (e as InputEventKey).pressed = on; (e as InputEventKey).keycode = (e as InputEventKey).physical_keycode
	elif e is InputEventMouseButton: (e as InputEventMouseButton).pressed = on; (e as InputEventMouseButton).position = Vector2(20, 20)
	elif e is InputEventJoypadButton: (e as InputEventJoypadButton).pressed = on; e.device = 0
	elif e is InputEventJoypadMotion: e.device = 0; if not on: (e as InputEventJoypadMotion).axis_value = 0.0
	_send(e)
func tap(a: String, n := 3) -> void: press(a, true); await f(n); press(a, false); await f(1)
func key(k: Key, n := 2) -> void: ## a raw key, whatever it is bound to
	for on: bool in [true, false]: var e := InputEventKey.new(); e.keycode = k; e.physical_keycode = k; e.pressed = on; _send(e); await f(n)
func btn(b: JoyButton, n := 2) -> void:
	for on: bool in [true, false]: var e := InputEventJoypadButton.new(); e.button_index = b; e.pressed = on; _send(e); await f(n)
func nav(d: String) -> void: ## menus
	if pad: await btn({"up": JOY_BUTTON_DPAD_UP, "down": JOY_BUTTON_DPAD_DOWN, "left": JOY_BUTTON_DPAD_LEFT, "right": JOY_BUTTON_DPAD_RIGHT, "ok": JOY_BUTTON_A, "back": JOY_BUTTON_B, "tab": JOY_BUTTON_RIGHT_SHOULDER}[d])
	else: await key({"up": KEY_UP, "down": KEY_DOWN, "left": KEY_LEFT, "right": KEY_RIGHT, "ok": KEY_ENTER, "back": KEY_ESCAPE, "tab": KEY_E}[d])
	await f(2)
func _axis(ax: JoyAxis, v: float) -> void: var e := InputEventJoypadMotion.new(); e.axis = ax; e.axis_value = v; _send(e)
func release_all() -> void:
	for a: String in down.keys(): press(a, false)
	if pad: for ax: JoyAxis in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y, JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y]: _axis(ax, 0.0)
## Walk towards a world direction, whatever the lens does.
func steer(dir: Vector3, run := false) -> void:
	var v := Vector2.ZERO
	if dir.length() > 0.01: var q := Basis(Vector3.UP, -Game.cam.move_yaw()) * dir.normalized(); v = Vector2(q.x, q.z)
	if pad: _axis(JOY_AXIS_LEFT_X, v.x); _axis(JOY_AXIS_LEFT_Y, v.y)
	else: press("move_r", v.x > 0.38); press("move_l", v.x < -0.38); press("move_b", v.y > 0.38); press("move_f", v.y < -0.38)
	if pad: if not _dodging: press("dodge", run and dir.length() > 0.01)
	else: press("sprint", run and dir.length() > 0.01)
var _dodging := false
func look(dir: Vector3) -> void: ## turn the lens with mouse or stick
	if dir.length() < 0.01 or Game.cam.lock: if pad: _axis(JOY_AXIS_RIGHT_X, 0.0); return
	if dir.length() < 0.01 or Game.cam.lock: return
	var dy := wrapf(atan2(-dir.x, -dir.z) - Game.cam.yaw, -PI, PI)
	if pad: _axis(JOY_AXIS_RIGHT_X, clampf(-dy * 1.6, -1.0, 1.0) if absf(dy) > 0.06 else 0.0)
	elif absf(dy) > 0.01: var e := InputEventMouseMotion.new(); var px := Vector2(clampf(-dy * 0.12 / 0.0022, -70.0, 70.0), 0); e.relative = px * get_window().get_final_transform().get_scale().x; e.screen_relative = px; e.position = Vector2(20, 20); _send(e) # the stretch of the window scales what the camera reads

# ---------------------------------------------------------------- legs
func pos() -> Vector2: var g := Game.player.global_position; return Vector2(g.x, g.z)
var fights := true; var died := false; var flee := false
## Goes to a point on foot, fights whoever comes. false = dead or stuck.
func go(t: Vector2, run := false, tol := 0.6, lim := 40.0) -> bool:
	var t0 := T; var best := INF; var still := 0.0; var jig := 0.0
	while T - t0 < lim:
		if not is_instance_valid(Game.player) or Game.state != Game.State.PLAYING: release_all(); died = Game.state == Game.State.DEAD; return false
		var v := t - pos(); var L := v.length()
		if L < tol: release_all(); return true
		if fights:
			var e := foe()
			if e: release_all(); if not await fight(e): return false
			if e: t0 = T; best = INF; continue
		still = 0.0 if L < best - 0.04 else still + get_process_delta_time(); best = minf(best, L)
		if still > 1.2 and jig <= 0.0: jig = 0.7; still = 0.4 # round whatever stands there
		var dir := Vector3(v.x, 0, v.y).normalized()
		if jig > 0.0: jig -= get_process_delta_time(); dir = dir.rotated(Vector3.UP, 1.15 if fposmod(T, 2.8) < 1.4 else -1.15)
		steer(dir, run); look(dir); await f(1)
	release_all(); ok(false, "STUCK at %s on the way to %s" % [Game.player.global_position, t]); return false
func path(a: Array, run := false) -> bool: ## after a death he starts again from the flame, like anybody else
	var i := 0; var tries := 0
	while i < a.size():
		if await go(a[i], run): i += 1; continue
		if not died or tries > 6: return false
		died = false; tries += 1; say("  died near %s (%d)" % [a[i], int(Game.progress.deaths)]); if not await until(func() -> bool: return Game.state == Game.State.PLAYING and Game.player.st == Player.S.FREE, 16.0, "back on his feet"): return false
		i = 0; var here := pos(); while i < a.size() - 1 and here.distance_to(a[i + 1]) < here.distance_to(a[i]): i += 1
	return true
func face(dir: Vector3) -> void: for i in 14: steer(dir); look(dir); await f(1)
	
# ---------------------------------------------------------------- sword arm
const HOT := [2, 3, 4, 5, 6, 7, 13] ## Enemy.A: alert chase circle attack hurt parried rise
func foe(r := 9.0) -> Combatant:
	var b: Combatant = null; var bd := r
	for c: Combatant in Combat.actors:
		if not is_instance_valid(c) or c.team == 0 or c.dead or c is Boss or not int(c.get("ai")) in HOT: continue
		var v := c.global_position - Game.player.global_position
		if absf(v.y) > 2.0: continue
		if v.length() < bd: bd = v.length(); b = c
	return b
func eta(c: Combatant) -> float: ## seconds until his next blow lands
	if c is Boss: return (c as Boss).next_blow()
	if int(c.get("ai")) != Enemy.A.ATTACK: return INF
	for h: Array in c.rig.m.get("hit", []): if float(h[0]) > c.rig.time: return float(h[0]) - c.rig.time
	return INF
var rolls := 0; var kills := 0
func fight(e: Combatant, lim := 75.0) -> bool:
	var t0 := T; var p := Game.player; var wait := 0.0; var who := String(e.get("kind")) if e.get("kind") else "boss"; var hp0 := p.hp; if who != "boss": say("fight: %s at %.1f m, hp %.0f" % [who, e.global_position.distance_to(p.global_position), p.hp])
	while T - t0 < lim:
		if Game.state != Game.State.PLAYING: release_all(); died = Game.state == Game.State.DEAD; return Game.state != Game.State.DEAD
		if not is_instance_valid(e) or e.dead: break
		var L := e.global_position.distance_to(p.global_position); if L > 16.0 or who != "boss" and not int(e.get("ai")) in HOT: break
		var to := (e.global_position - p.global_position).slide(Vector3.UP).normalized(); wait -= get_process_delta_time()
		if Game.cam.lock == null and L < 14.0 and wait <= 0.0: await tap("lock"); wait = 0.25; continue
		var soon := INF; for c: Combatant in Combat.actors: if is_instance_valid(c) and c.team != 0 and not c.dead and c.global_position.distance_to(p.global_position) < 5.0 + c.body_radius * 2.0: soon = minf(soon, eta(c))
		if soon < 0.24 and p.sp > 5.0 and p.st in [Player.S.FREE, Player.S.ATTACK]:
			rolls += 1; _dodging = true; press("dodge", false); steer(to if rng.randf() < 0.6 else to.cross(Vector3.UP)); await tap("dodge", 4); _dodging = false; await f(14); continue
		if p.hp < p.max_hp * 0.5 and p.flasks > 0 and p.drinking < 0.0 and soon > 1.0 and p.st == Player.S.FREE: await tap("heal"); steer(-to); await f(40); continue
		if L > 2.0 + e.body_radius * 0.6: steer(to, L > 7.0)
		else:
			steer(Vector3.ZERO)
			if wait <= 0.0 and p.sp > 22.0 and soon > 0.5: wait = 0.22; await tap("attack", 2); continue
		await f(1)
	release_all(); var won := not is_instance_valid(e) or e.dead
	if won: kills += 1; say("  won, hp %.0f -> %.0f, flasks %d" % [hp0, p.hp, p.flasks])
	elif T - t0 >= lim and who != "boss": ok(false, "fight with %s takes for ever, his hp %.0f, ai %s, %.1f m" % [who, e.hp, e.get("ai"), e.global_position.distance_to(p.global_position)])
	if Game.cam.lock: await tap("lock")
	return true

# ---------------------------------------------------------------- pictures
func snap() -> void:
	if not A.has("sheet") or DisplayServer.get_name() == "headless": return
	await RenderingServer.frame_post_draw; var im := get_viewport().get_texture().get_image(); im.resize(int(A.w), int(A.w) * 9 / 16, Image.INTERPOLATE_LANCZOS); im.convert(Image.FORMAT_RGB8); imgs.append(im); await f(1)
func _sheet() -> void:
	if imgs.is_empty(): return
	var W := int(A.w); var H := W * 9 / 16; var c := int(A.cols); var sh := Image.create(W * c, H * ceili(float(imgs.size()) / c), false, Image.FORMAT_RGB8)
	for i in imgs.size(): sh.blit_rect(imgs[i], Rect2i(0, 0, W, H), Vector2i(i % c * W, i / c * H))
	DirAccess.make_dir_recursive_absolute("user://shots"); sh.save_jpg("user://shots/%s.jpg" % A.sheet, 0.9)

# ================================================================ the journey
func strong() -> void: if float(A.mul) > 0.0: Game.progress.stats.strength = maxi(int(Game.progress.stats.strength), int(A.mul)); Game.progress.stats.vigor = maxi(int(Game.progress.stats.vigor), int(A.mul)); Game.player.apply_stats(true)
func use(what: String) -> bool: ## the prompt must be there and the key must work
	await f(3); var p := Game.player; var i := p.interactable as Interactable
	if not ok(is_instance_valid(i) and i.text.contains(what) and ui.notes.prompt_s == i.text, "prompt '%s' (want '%s', shown '%s')" % [i.text if is_instance_valid(i) else "none", what, ui.notes.prompt_s]): return false
	await tap("interact"); return true
func cur() -> String: return String(ui.top().cur().get("id", "?")) if ui.top() else "-"
func pick(id: String) -> bool: ## moves the highlight to an entry and presses it
	for i in 14:
		if cur() == id: break
		await nav("down")
	if not ok(cur() == id, "menu entry " + id + " (stands on " + cur() + ")"): return false
	await nav("ok"); return true
func skip_scene(after := 1.0) -> void: ## holds the key as the hint says
	await secs(after); await tap("skip", 2); await f(4); await snap(); press("skip", true); await until(func() -> bool: return not D.busy or D._skipping, 2.5, "holding the key skips", true); press("skip", false)
func scene(name_: String, lim: float, watch := A.has("watch")) -> void:
	if not await until(func() -> bool: return D.busy, 12.0, "scene %s starts" % name_, true): return
	var n := D.cur.name; var L := D.cur.length; var can := D.cur.skippable
	if not watch and can: await skip_scene()
	await until(func() -> bool: return not D.busy and not boot.busy, lim, "scene %s over (%s, %.1f s long, %s)" % [name_, n, L, "watched" if watch or not can else "skipped"])
func open_title() -> void:
	await secs(1.6); ok(ui.title != null and ui.title.stage == 0, "press any button"); await snap(); await nav("ok"); await secs(0.9); ok(ui.title != null and ui.title.stage == 1, "menu open on " + cur()); await snap()
func controls_live(tag: String) -> void: ## does he walk with the real keys at once?
	var o := pos(); var g := Game.player.global_basis.z; if Game.player.is_inside_tree() and Game.player.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Game.player.global_position + Vector3.UP, Game.player.global_position + Vector3.UP + g * 3.0, 5)): g = -g
	steer(g); await secs(1.0); release_all(); await f(2); ok(o.distance_to(pos()) > 1.2, "%s: he walks %.1f m in 1 s" % [tag, o.distance_to(pos())])
func quit_title() -> void:
	await until(func() -> bool: return not Game.resting and Game.player.st == Player.S.FREE, 6.0, "free", true); await tap("pause"); await secs(0.5); ok(get_tree().paused and ui.top() is UiPause, "pause menu"); await snap(); await pick("title"); await secs(0.4); await nav("right"); ok(cur() == "yes", "confirm"); await nav("ok"); await boot.at_title; ok(Game.state == Game.State.TITLE and not get_tree().paused, "back at the title"); await secs(0.5)
func cont() -> void:
	await open_title(); ok(cur() == "continue", "Continue is offered"); await nav("ok"); await until(func() -> bool: return Game.state == Game.State.PLAYING and not boot.busy, 25.0, "Continue"); await until(func() -> bool: return Game.player.st == Player.S.FREE, 8.0, "on his feet", true)
	ok(Game.player.global_position.distance_to(Game.checkpoint_xf().origin) < 1.5, "stands at '%s', weapons %s, level %d, ash %d" % [Game.progress.checkpoint, Game.progress.weapons, int(Game.progress.level), int(Game.progress.ash)]); strong(); await controls_live("after Continue"); await snap()
func rest_at(id: String) -> void:
	var fl: Oathflame = Game.world.flames[id]; var g := fl.global_position; var seat: Vector3 = Game.world.checkpoints[id].origin; await go(Vector2(seat.x, seat.z), false, 0.5); await face(g - Game.player.global_position); release_all(); await secs(0.3)
	if not fl.lit: await use("Kindle"); await until(func() -> bool: return fl.lit and Game.player.st == Player.S.FREE, 9.0, "kindled"); await secs(0.4); await snap(); await secs(1.0)
	await use("Rest"); await f(4); ok(Game.resting and not Game.can_control(), "no control while he sits down"); await until(func() -> bool: return ui.top() is UiRest, 5.0, "rest menu"); await secs(0.6); await snap()
	var yaw := Game.cam.yaw; var w := Game.player.weapon; var o := pos(); press("attack", true); await secs(0.4); press("attack", false); await tap("weapon_next"); await tap("weapon_2" if not pad else "weapon_prev"); look(Vector3(1, 0, 0)); await secs(0.5); ok(o.distance_to(pos()) < 0.05 and Game.player.weapon == w and absf(Game.cam.yaw - yaw) < 0.01 and ui.top() is UiRest, "keys, clicks and mouse do not reach him at rest")
func leave_rest() -> void:
	if ui.top() is UiRest: await pick("leave")
	await until(func() -> bool: return not Game.resting and Game.player.st == Player.S.FREE, 6.0, "stands up again"); await controls_live("after rest")

func hill() -> void:
	ok(Game.progress.flags.is_empty() or A.has("again"), "clean slate"); await open_title(); ok(cur() == ("new" if not Game.has_save() else "continue"), "first entry " + cur())
	await pick("settings"); await secs(0.4); for i in 4: await nav("tab"); await secs(0.2)
	await snap(); await nav("back"); await secs(0.5); await pick("controls"); await secs(0.5); await snap(); await nav("back"); await secs(0.5); await pick("credits"); await secs(1.5); await snap(); await nav("back")
	await until(func() -> bool: return ui.credits == null, 6.0, "credits close"); await secs(0.4); await pick("new"); if ui.top() is UiConfirm: await secs(0.3); await nav("right"); await nav("ok")
	await scene("opening", 90.0); ok(Game.state == Game.State.PLAYING, "he stands at his grave, music '%s'" % Sfx.music_name); await secs(0.6); await snap(); strong(); await controls_live("after the opening")
	if not await go(Vector2(2.5, 151.2), false, 0.5): return
	await use("Read"); await secs(0.7); ok(ui.notes.msg != "" and ui.notes.ma > 0.9, "message is open"); await snap(); await tap("interact"); await secs(0.5); ok(ui.notes.msg == "", "and closes")
	await path([Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-6.6, 134.2)]); say("kills %d" % kills); await go(Vector2(-7.0, 130)); await snap(); await path([Vector2(-4, 122), Vector2(3.5, 115), Vector2(4, 108), Vector2(1, 101)]); say("kills %d, hp %.0f, ash %d" % [kills, Game.player.hp, int(Game.progress.ash)])
	var fk := Game.player.flasks; await tap("heal"); await secs(2.0); ok(Game.player.flasks == fk - 1 and Game.player.st == Player.S.FREE, "flask %d -> %d" % [fk, Game.player.flasks]); await go(Vector2(-5.6, 95.9), false, 0.5)
	for i in 6:
		var od: Oldren = Game.world.oldren; await face(od.global_position - Game.player.global_position); release_all(); await use("Speak"); await f(5); ok(Voice.speaking() and Voice.current == "s0%d" % mini(i + 1, 5), "Oldren speaks " + Voice.current); if i == 0: await secs(1.0); await snap()
		await until(func() -> bool: return not od._busy, 14.0, "he has finished", true)
	await path([Vector2(-5.2, 99.4), Vector2(-1.6, 99.4)]); await rest_at("flame1"); var need := Game.level_cost(); await pick("level"); await secs(0.4); await nav("right"); ok(ui.top() is UiLevel and (ui.top() as UiLevel).count() == (1 if int(Game.progress.ash) >= need else 0), "ash %d, costs %d: refused or taken" % [int(Game.progress.ash), need]); Game.add_ash(700); await nav("right"); await nav("down"); await nav("right"); await secs(0.3); await snap(); var lv := int(Game.progress.level); await nav("ok"); await nav("ok"); await secs(0.3); ok(int(Game.progress.level) > lv, "level %d -> %d, max hp %.0f" % [lv, int(Game.progress.level), Game.player.max_hp]); await nav("back"); await secs(0.5)
	await pick("until"); await secs(0.4); await pick("bell"); await until(func() -> bool: return ui.top() is UiRest, 9.0, "rested until the bell"); await secs(0.4); await leave_rest(); await quit_title(); ok(Game.has_save(), "save written")
func ward() -> void:
	await cont(); if not await path([Vector2(0, 94), Vector2(0, 87), Vector2(0, 78)], true): return
	await snap(); await path([Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22), Vector2(0, 13), Vector2(0, 2)], true); await snap(); await path([Vector2(-2.5, -4), Vector2(-5.2, -7.0)]); await face(Vector3(-0.6, 0, -1.1)); release_all(); await secs(0.2)
	if not Game.progress.weapons.has("gs"): await use("Claymore"); await until(func() -> bool: return Game.player.owned.has("gs") and Game.player.st == Player.S.FREE, 6.0, "claymore taken"); await secs(0.3); await snap()
	await tap("weapon_next"); await secs(1.2); ok(Game.player.weapon == "gs", "in hand: " + Game.player.weapon)
	await secs(2.0); var e := foe(14.0); if e: await fight(e)
	await path([Vector2(0, -4), Vector2(0, 0.5), Vector2(9, 1.5), Vector2(15.6, 8), Vector2(16, 13.7), Vector2(19.95, 13.7), Vector2(19.95, 2.5), Vector2(19.95, -9), Vector2(23.8, -9.4), Vector2(24, 8), Vector2(24, 14.5)]); await secs(1.0); e = foe(12.0); if e: await fight(e); e = foe(12.0); if e: await fight(e)
	await go(Vector2(26.2, 20.3)); await face(Vector3(0.8, 0, 0.9)); release_all(); await secs(0.2); await use("Yugiri"); await until(func() -> bool: return Game.player.owned.has("kt") and Game.player.st == Player.S.FREE, 6.0, "katana taken"); await secs(0.4); await snap()
	for i in 3: await tap("weapon_next"); await secs(1.0); say("  in hand " + Game.player.weapon)
	ok(Game.player.weapon == "gs", "three swaps go round"); await tap("weapon_prev"); await secs(1.0); ok(Game.player.weapon == "ls", "and one back")
	await path([Vector2(24, 25.2), Vector2(24, 28), Vector2(24, 60), Vector2(24, 88), Vector2(24.2, 96), Vector2(18, 94.4), Vector2(14.4, 94.2)], true); await face(Vector3(-1, 0, 0)); release_all(); await use("gate"); await until(func() -> bool: return Game.world.gate.open and Game.world.gate.body.collision_layer == 0 and Game.player.st == Player.S.FREE, 8.0, "gate open"); await secs(2.0); await snap(); await path([Vector2(8, 94.6), Vector2(0, 95)]); await rest_at("flame1"); await leave_rest(); await quit_title()
func steps() -> void:
	await cont(); await path([Vector2(0, 94), Vector2(0, 87), Vector2(0, 78), Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22), Vector2(0, 13), Vector2(0, 2), Vector2(0.4, -8)], true); await path([Vector2(0, -18.5), Vector2(0, -27), Vector2(0, -38.5), Vector2(0, -51), Vector2(1.0, -57)])
	var v: Enemy = null; for e: Enemy in Game.world.enemies: if e.kind == "vigil": v = e
	await secs(1.0); if v and not v.dead and Game.state == Game.State.PLAYING: ok(await fight(v, 150.0), "the elite falls"); ok(v.dead, "he is dead, music '%s'" % Sfx.music_name)
	await path([Vector2(0, -69), Vector2(0, -77), Vector2(-7, -78.4)]); await rest_at("flame2"); await leave_rest(); await quit_title(); await cont(); v = null; for e: Enemy in Game.world.enemies: if e.kind == "vigil": v = e
	ok(v == null or v.dead, "the elite stays dead after Continue"); await quit_title()
const UP: Array = [Vector2(0, 94), Vector2(0, 87), Vector2(0, 78), Vector2(0.6, 60), Vector2(-0.4, 40), Vector2(0, 22), Vector2(0, 13), Vector2(0, 2), Vector2(0.4, -8), Vector2(0, -18.5), Vector2(0, -27), Vector2(0, -38.5), Vector2(0, -51), Vector2(1.0, -57), Vector2(0, -69), Vector2(0, -77), Vector2(-7, -78.4)]
func honest() -> void: ## no extra damage: from New Game to the mist on his own strength
	await open_title(); if cur() == "continue": await nav("down")
	await nav("ok"); if ui.top() is UiConfirm: await secs(0.3); await nav("right"); await nav("ok")
	await scene("opening", 90.0); await path([Vector2(2.2, 149), Vector2(-3.5, 140), Vector2(-6.6, 134.2), Vector2(-7.0, 130), Vector2(-4, 122), Vector2(3.5, 115), Vector2(4, 108), Vector2(1, 101)]); say("hill done, hp %.0f, ash %d, deaths %d" % [Game.player.hp, int(Game.progress.ash), int(Game.progress.deaths)]); await rest_at("flame1"); await leave_rest()
	await path(UP, A.has("run")); say("up there, hp %.0f, ash %d, lost %d, deaths %d, kills %d" % [Game.player.hp, int(Game.progress.ash), int(Game.progress.lost_ash), int(Game.progress.deaths), kills]); await rest_at("flame2"); await leave_rest(); await to_mist(); await scene("meeting", 45.0); ok(Game.state == Game.State.PLAYING and boot._fight, "the seraph is reached")
func to_mist() -> void: await path([Vector2(-3, -82), Vector2(0, -85), Vector2(0, -92), Vector2(0, -106.6)], true); await face(Vector3(0, 0, -1)); release_all(); await use("mist")
func boss() -> void:
	await cont(); await path([Vector2(-3, -82), Vector2(0, -85), Vector2(0, -92), Vector2(0, -106.6)], true); await face(Vector3(0, 0, -1)); release_all(); await use("mist"); await snap(); await scene("meeting", 45.0); await secs(0.5); var b := Game.boss as Boss; ok(ui.boss_bar.visible and b.ai != Boss.A.DORMANT, "bar and seraph awake, music '%s'" % Sfx.music_name); await controls_live("after the meeting"); await snap()
	fights = false; var t0 := T
	while b.phase == 1 and Game.state != Game.State.DEAD and T - t0 < 150.0 and not D.busy: await fight(b, 5.0); await f(1)
	ok(D.busy or b.phase == 2, "first bar empty after %.0f s, hp %.0f" % [T - t0, Game.player.hp]); await scene("burning", 30.0); await secs(0.4); ok(b.phase == 2 and Sfx.music_name == "boss2", "phase %d, music '%s'" % [b.phase, Sfx.music_name]); await controls_live("after the burning"); await snap(); t0 = T
	while not b.dead and Game.state != Game.State.DEAD and T - t0 < 150.0: await fight(b, 5.0); await f(1)
	ok(b.dead, "seraph felled after %.0f s, hp %.0f" % [T - t0, Game.player.hp]); await scene("victory", 40.0); await secs(1.0); await snap(); await controls_live("after victory"); var al := boot.altar.global_position; await go(Vector2(al.x, al.z + 1.9), false, 0.6); await face(Vector3(0, 0, -1)); release_all(); await snap(); await use("light")
	await until(func() -> bool: return D.busy, 6.0, "ending starts"); if not A.has("watch"): await skip_scene()
	await until(func() -> bool: return is_instance_valid(ui.credits), 90.0, "credits"); await secs(3.0); await snap(); await nav("back"); await boot.at_title; ok(Game.state == Game.State.TITLE, "title again"); await cont(); say("after the ending: checkpoint '%s' level %d weapons %s flags %s" % [Game.progress.checkpoint, int(Game.progress.level), Game.progress.weapons, Game.progress.flags.keys()])
