extends Node
## Sounds nobody has to call: the warning that belongs to each move of the boss, and the armour over the knight's hurried steps. Child of Sfx.
## Times are clip times, so a warning keeps its distance to the blow at any pace of attack.
const TELL := { ## clip: [key, clip time of the onset (s), dB, pitch]; the first blow lands at the time in the comment
	"a_sweep_r": ["tell_sweep", 0.50, 0.0, 1.0], "a_sweep_l": ["tell_sweep", 0.24, 0.0, 1.26], # 1.10, 0.80
	"a_slam": ["tell_over", 0.95, 0.0, 1.0], "a_thrust": ["tell_thrust", 0.58, 0.0, 1.0], "a_spin": ["tell_spin", 0.46, 0.0, 1.0], # 1.83, 1.20, 1.10
	"a_leap": ["tell_leap", 0.12, 0.0, 1.0], "a_wings": ["tell_wings", 0.92, 0.0, 1.0], "a_back": ["tell_quick", 0.04, 0.0, 1.0], "a_stomp": ["tell_stomp", 0.05, 0.0, 1.0], # 1.75, 1.74, 0.53, 0.58
	"b_flurry": ["tell_flurry", 0.16, 0.0, 1.0], "b_spin2": ["tell_spin", 0.22, 0.0, 1.18], "b_takeoff": ["tell_leap", 0.05, 0.0, 0.9], "b_feather": ["tell_wings", 0.34, 0.0, 1.22], # 0.85, 0.92, -, 1.02
	"b_fissure": ["tell_fissure", 0.42, 0.0, 1.0], "b_nova": ["tell_nova", 0.88, 0.0, 1.0]} # 1.31, 2.03. a_upper scrapes the floor, b_ring calls its blades, b_dive screams: they had a voice already
var _seen := {} ## boss -> [clip, clip time, warned]
var _boss: Node3D
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE; process_priority = 400; get_tree().node_added.connect(func(n: Node) -> void: if n is Boss: _boss = n); Sfx.played.connect(_layer)
func _process(_d: float) -> void:
	if not is_instance_valid(_boss) or not _boss.is_inside_tree(): return
	var r: ActorRig = _boss.get("rig"); if r == null or _boss.get("dead"): return
	var c := String(r.clip); var s: Array = _seen.get(_boss.get_instance_id(), ["", 0.0, false])
	if c != s[0] or r.time < float(s[1]) - 0.05: s = [c, 0.0, false]
	s[1] = r.time; _seen[_boss.get_instance_id()] = s
	if s[2]: return
	if TELL.has(c):
		var w: Array = TELL[c]; if r.time >= float(w[1]): s[2] = true; Sfx.play_at(w[0], r.bone_pos(&"spine_03"), w[2], w[3])
	elif c.begins_with("b_dash"): # he is ash: the place where he will stand gives him away
		var v: float = _boss.get("_van"); if v > 0.0 and v < 0.13: s[2] = true; Sfx.play_at("tell_appear", _boss.get("_spot"))
func _layer(key: String, _db: float, _p: Node, _f: String) -> void:
	var k := Game.player; if not is_instance_valid(k) or not _p is AudioStreamPlayer3D: return
	var at: Vector3 = _p.global_position
	if key.begins_with("step_") and key != "step_bone" and at.distance_squared_to(k.global_position) < 0.05: # walking is quiet, running is not
		var v := k.velocity.slide(Vector3.UP).length(); if v > 2.6: Sfx.play_at.call_deferred("mail", at + Vector3.UP * 0.9, clampf(remap(v, 2.6, 6.5, -7.0, 1.0), -7.0, 1.0))
	elif key == "hit_flesh" and at.distance_squared_to(k.global_position + Vector3.UP) < 2.0: Sfx.play_at.call_deferred("hit_armour", at, -7.0, 0.92) # the knight wears plate: a blow is heard on the steel first
