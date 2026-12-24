class_name ShortcutGate extends Interactable
## Two iron leaves that can only be pushed open from the yard (their +Z faces the hill, the yard lies at -Z). Stays open for good (flag "gate").
var world: World; var leaf: Array[Node3D] = []; var body: StaticBody3D; var open := false
class Refusal extends Interactable:
	func interact(p: Player) -> void: super(p); Sfx.play_at("lever", global_position, -6.0, 0.8); Events.message.emit("It does not open from this side.")
var _no := Refusal.new()
func _ready() -> void:
	text = "Push the gate open"; radius = 1.9
	for m in world.piece_nodes("gate_iron"): add_child(m); leaf.append(m)
	body = StaticBody3D.new(); body.collision_layer = 1 | 8; body.collision_mask = 0; body.set_meta("surface", &"stone"); var s := BoxShape3D.new(); s.size = Vector3(3.0, 3.6, 0.16); var o := body.create_shape_owner(body); body.shape_owner_set_transform(o, Transform3D(Basis(), Vector3(0, 1.8, 0))); body.shape_owner_add_shape(o, s); add_child(body)
	_no.text = "Try the gate"; _no.radius = 1.9; add_child(_no)
	if Game.flag("gate"): _set_open()
func _process(d: float) -> void:
	super(d); if _pushed: _swing(d)
	if open or not is_instance_valid(Game.player): return
	var z := to_local(Game.player.global_position).z; enabled = z < 0.0; _no.enabled = z > 0.0 # one node per side
func _angle(k: float) -> void: for m in leaf: m.rotation.y = (1.0 if m.name == "gate_iron_r" else -1.0) * k # both leaves swing away from the yard
func _set_open() -> void: open = true; enabled = false; _no.enabled = false; body.collision_layer = 0; _angle(1.72)
func interact(p: Player) -> void:
	super(p); open = true; enabled = false; _no.enabled = false
	var at := to_global(Vector3(0, 0, START)); var f := global_basis.z; var tw := create_tween().set_parallel(); tw.tween_property(p, "global_position", Vector3(at.x, p.global_position.y, at.z), 0.3); tw.tween_property(p, "rotation:y", p.rotation.y + wrapf(atan2(f.x, f.z) - p.rotation.y, -PI, PI), 0.26); await tw.finished
	_hands = p; _th = 0.0; _w = 0.0; body.collision_layer = 0; p.script_clip(&"push_gate", 0.15); _pushed = true; Game.set_flag("gate")
	await get_tree().create_timer(3.4, false).timeout; Events.message.emit("A way back to the Oathflame.")
## The leaves go where his hands push them (they touch the iron at 0.56 s of the clip and lean into it from 0.98 s), then their own weight carries them on until the hinge ends.
const START := -0.86; const OPEN := 1.72
var _pushed := false; var _hands: Player; var _th := 0.0; var _w := 0.0; var _groaned := false
func _swing(d: float) -> void:
	var was := _th
	if is_instance_valid(_hands) and _hands.rig.clip == &"push_gate":
		var z := -9.0; for n: StringName in [&"hand_l", &"hand_r"]: z = maxf(z, to_local(_hands.rig.bone_pos(n)).z)
		if _hands.rig.time > 0.5: _th = maxf(_th, asin(clampf((z + 0.10) / 1.2, 0.0, 0.97)))
	if d > 0.0: _w = maxf(_w, (_th - was) / d) if _th > was else _w
	_w = minf(_w, 1.5) * exp(-0.55 * d); _th = maxf(_th, minf(OPEN, was + maxf(_w, 0.32 if _th > 0.55 else 0.0) * d)); _angle(_th)
	if _th > 0.02 and not _groaned: _groaned = true; Sfx.play_at("gate_open", global_position)
	if _th >= OPEN - 0.001: _pushed = false; Sfx.play_at("gate_close", global_position, -7.0, 0.92); Game.shake(0.22, global_position); Vfx.dust(to_global(Vector3(1.4, 0.1, 1.4)), 0.7, Vector3.ZERO); Vfx.dust(to_global(Vector3(-1.4, 0.1, 1.4)), 0.7, Vector3.ZERO)
