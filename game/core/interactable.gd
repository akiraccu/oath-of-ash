class_name Interactable extends Node3D
## Anything the player can use. Set `text`, `radius`; override interact(p) or connect `used`. The nearest one in front of the player gets the prompt.
signal used(player: Player)
var text := "Examine"; var radius := 1.9; var enabled := true; var one_shot := false
static var _all: Array[Interactable] = []; static var _shown: Interactable; static var _said := ""
func _enter_tree() -> void: _all.append(self)
func _exit_tree() -> void:
	_all.erase(self)
	if _shown == self: _shown = null; _said = ""; Events.prompt.emit("")
func interact(p: Player) -> void:
	if one_shot: enabled = false
	used.emit(p)
## Called once per frame by the first live interactable.
func _process(_d: float) -> void:
	if _all.is_empty() or _all[0] != self: return
	var p := Game.player; var best: Interactable = null; var bd := INF
	if is_instance_valid(p) and Game.can_control() and p.st == Player.S.FREE and not Game.resting:
		for i in _all:
			if not i.enabled or not i.is_visible_in_tree(): continue
			var v := i.global_position - p.global_position; var L := v.slide(Vector3.UP).length()
			if L > i.radius or absf(v.y) > 2.2: continue
			var s := L - p.global_basis.z.dot(v.normalized()) * 0.5
			if s < bd: bd = s; best = i
	if is_instance_valid(p): p.interactable = best
	var say := best.text if best else ""
	if best != _shown or say != _said: _shown = best; _said = say; Events.prompt.emit(say) # the words may change while he stands there (kindled -> rest)
