extends Node
## Does a banner stumble when it is shown for the first time? Real game, title -> grave; prints the longest script frame of every banner.
var boot: Boot
func _ready() -> void:
	boot = (load("res://core/boot.tscn") as PackedScene).instantiate(); add_child(boot); var ui: GameUI = null
	for n: Node in get_tree().root.find_children("*", "", true, false): if n is GameUI: ui = n; break
	print("letters to make: %d" % ui._abc.size()); if "--none" in OS.get_cmdline_user_args(): ui._abc = []
	await boot.at_title; for i in 150: await get_tree().process_frame
	print("left at the title after 150 frames: %d" % ui._abc.size())
	for e: Array in [["died", ""], ["victory", ""], ["oathflame", ""], ["", "ward"], ["", "bridge"]]:
		await RenderingServer.frame_post_draw; var w := 0.0; var t := Time.get_ticks_usec()
		if e[0] != "": Events.banner.emit(StringName(e[0]))
		else: Events.area_entered.emit(World.TITLES[e[1]][0], World.TITLES[e[1]][1])
		for i in 90:
			await RenderingServer.frame_pre_draw; var q := Time.get_ticks_usec(); w = maxf(w, (q - t) / 1000.0); await RenderingServer.frame_post_draw; t = Time.get_ticks_usec()
		print("  %s%s: longest frame before drawing %.1f ms" % [e[0], e[1], w])
		for i in 260: await get_tree().process_frame
	get_tree().quit()
