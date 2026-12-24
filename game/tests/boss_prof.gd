extends "res://tests/boss_stage.gd"
func _ready() -> void:
	parse({}); ground(); await cast(4.0, 1); p.invulnerable = true; b.rig.springs.active = false; p.rig.springs.active = false; print("max_fps ", Engine.max_fps, " low ", OS.low_processor_usage_mode)
	await t("idle"); b.hold_ai = false; var bot := BossBot.new(p, b); add_child(bot); b.set_process(false); p.set_process(false); c.set_process(false); var sum := {"bot": 0, "boss": 0, "player": 0, "cam": 0}; var ev := []; b.rig.event.connect(func(k: StringName, dd: Variant) -> void: ev.append([k, dd if dd is int else (dd.get('id', dd.get('src', '')) if dd is Dictionary else ''), Time.get_ticks_msec()])); var a := Time.get_ticks_usec(); var worst := {"boss": 0}
	for i in 1800:
		await get_tree().process_frame
		var q := Time.get_ticks_usec(); bot.step(1 / 60.0); ev.clear(); var r := Time.get_ticks_usec(); sum.bot += r - q; b._process(1 / 60.0); q = Time.get_ticks_usec(); sum.boss += q - r; if q - r > 20000: print('slow boss frame ', (q - r) / 1000, ' ms  ai ', b.ai, ' ', b.cur, ' t ', b.rig.time, '  evt ', ev); ev.clear()
		p._process(1 / 60.0); r = Time.get_ticks_usec(); sum.player += r - q; c._process(1 / 60.0); sum.cam += Time.get_ticks_usec() - r
	print("fight ", (Time.get_ticks_usec() - a) / 1800000.0, " ms/frame  parts: "); for k: String in sum: print("  ", k, " ", sum[k] / 1800000.0)
	print(worst, " nodes ", Performance.get_monitor(Performance.OBJECT_NODE_COUNT), " vfx kids ", Vfx.get_child_count(), " sfx ", Sfx.get_child_count()); b.set_process(true); p.set_process(true); c.set_process(true)
	Vfx.set_process(false); await t("fight, no Vfx"); Sfx.set_process(false); await t("no Sfx"); get_tree().quit()
func t(n: String) -> void:
	var a := Time.get_ticks_usec()
	for i in 200: await get_tree().process_frame
	print("%-16s %.2f ms/frame" % [n, (Time.get_ticks_usec() - a) / 200000.0])
