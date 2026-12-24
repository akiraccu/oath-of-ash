extends "res://tests/t_core.gd"
## Numeric blend test. "pop" = frame-to-frame jump in joint velocity (m/s per frame) in actor space, around every clip switch.
var bones := [&"hand_r", &"hand_l", &"foot_l", &"foot_r", &"Head", &"spine_03"]; var P := {}; var V := {}; var worst := {}; var last_clip := &""; var since := 99; var label := ""
var hits := 0
func _ready() -> void:
	super._ready(); p.global_position = Vector3(0, 0, 5.4)
	script_ = [[20, 21, Vector2.ZERO, {}, "attack"], [38, 39, Vector2.ZERO, {}, "attack"], [62, 63, Vector2.ZERO, {}, "attack"], [110, 150, Vector2(0, -1), {}, ""], [150, 151, Vector2(-1, 0), {}, "dodge"], [215, 260, Vector2(1, 0), {}, ""], [260, 261, Vector2(0, 0), {}, "attack"], [276, 277, Vector2(-1, 0), {}, "dodge"]]
	if "--noinert" in OS.get_cmdline_user_args(): p.rig.inert.active = false; tag = "noinert"
	p.rig.pose_ready.connect(_meas)
func _meas() -> void:
	var c := p.rig.clip
	if c != last_clip: label = "%s>%s" % [last_clip if last_clip else &"loco", c if c else &"loco"]; last_clip = c; since = 0
	since += 1; var inv := p.global_transform.affine_inverse()
	for b: StringName in bones:
		var x := p.rig.bone_pos(b) - p.global_position
		if P.has(b):
			var v: Vector3 = (x - P[b]) * 60.0
			if V.has(b):
				var j: float = (v - V[b]).length(); var L := label if since <= 10 else "(inside) " + String(c if c else &"loco"); if f > 12 and j > worst.get(L, [0.0, ""])[0]: worst[L] = [snappedf(j, 0.01), b, f]
			V[b] = v
		P[b] = x
func _save() -> void:
	super._save()
	for k: String in worst: print("POP ", tag, "  ", k, "  ", worst[k])
