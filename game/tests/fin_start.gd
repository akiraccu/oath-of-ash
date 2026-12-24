extends Node
## Starts the real game up to the title and leaves. Prints the time; the caller counts the starts that never get there.
func _ready() -> void:
	var t := Time.get_ticks_msec(); var b: Node = (load("res://core/boot.tscn") as PackedScene).instantiate(); b.connect("at_title", func() -> void: print("TITLE after %d ms" % (Time.get_ticks_msec() - t)); await get_tree().create_timer(0.3, true, false, true).timeout; get_tree().quit()); add_child(b)
