extends Node
## What the boss bar costs on the processor, frame by frame, from its first frame on.  -- [--shot]
class Probe extends UiBossBar:
	var us := []
	func _process(d: float) -> void: var a := Time.get_ticks_usec(); super(d); _add(Time.get_ticks_usec() - a)
	func _draw() -> void: var a := Time.get_ticks_usec(); super(); _add(Time.get_ticks_usec() - a)
	func _add(v: int) -> void: if us: us[-1] += v
func _ready() -> void:
	UiKit.font("czM"); UiKit.tw("jp", 19, UiBossBar.JP, 6) # the game has loaded its letters at the title
	var pr := UiBossBar.new(); pr.W = 998.4; var t0 := Time.get_ticks_usec(); UiKit.bake("test_rim", pr._rim); var t1 := Time.get_ticks_usec(); UiKit.bake("test_l", pr._wing.bind(-1.0)); UiKit.bake("test_r", pr._wing.bind(1.0)); print("bake: rim %.2f ms, both wings %.2f ms" % [(t1 - t0) / 1000.0, (Time.get_ticks_usec() - t1) / 1000.0]); pr.free()
	var bg := ColorRect.new(); bg.color = Color(0.05, 0.06, 0.08); bg.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); add_child(bg); var layer := Control.new(); layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT); add_child(layer); var b := Probe.new(); layer.add_child(b)
	Game.state = Game.State.TITLE; for i in 40: await get_tree().process_frame
	var shot := "--shot" in OS.get_cmdline_user_args(); var imgs: Array[Image] = []; Game.state = Game.State.PLAYING; b._start(null)
	for i in 240:
		b.us.append(0); await get_tree().process_frame
		if shot and i in [6, 12, 20, 30, 45, 70, 110, 200]: await RenderingServer.frame_post_draw; imgs.append(get_viewport().get_texture().get_image())
	var e: Array = b.us.slice(0, 160); var l: Array = b.us.slice(170); var srt := func(q: Array) -> Array: var c := q.duplicate(); c.sort(); return c
	for i in e.size(): if e[i] > 1500: print("  frame %d: %.2f ms" % [i, e[i] / 1000.0])
	e = srt.call(e); l = srt.call(l); print("entrance ms: median %.2f  p95 %.2f  worst %.2f   later: median %.2f worst %.2f" % [e[80] / 1000.0, e[152] / 1000.0, e[-1] / 1000.0, l[l.size() / 2] / 1000.0, l[-1] / 1000.0])
	if imgs: var w := imgs[0].get_width(); var h := 190; var o := Image.create(w * 2, h * 4, false, imgs[0].get_format()); for i in imgs.size(): o.blit_rect(imgs[i], Rect2i(0, imgs[i].get_height() - h, w, h), Vector2i(w * (i % 2), h * (i / 2))); o.convert(Image.FORMAT_RGB8); DirAccess.make_dir_recursive_absolute("user://shots"); o.save_jpg("user://shots/qa_flow_bar.jpg", 0.93)
	get_tree().quit()
