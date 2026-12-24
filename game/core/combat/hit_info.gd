class_name HitInfo extends RefCounted
## One damaging contact. Results of Combatant.receive_hit():
enum Result { IGNORED, HIT, BLOCKED, GUARD_BROKEN, PARRIED, DODGED }
var attacker: Combatant
var damage := 10.0
var poise := 20.0               ## poise damage
var stamina := 20.0             ## stamina drain when blocked
var kind: StringName = &"slash" ## slash heavy thrust blunt fire blast spectral
var knockback := 0.0            ## metres
var heavy := false              ## staggers through light poise, big hit-stop
var launch := false             ## knocks down
var blockable := true
var parryable := false
var crit := false
var point := Vector3.ZERO
var normal := Vector3.UP
var dir := Vector3.FORWARD      ## travel direction of the blow (world)
var burn := 0.0
func copy() -> HitInfo:
	var h := HitInfo.new()
	for k: String in ["attacker", "damage", "poise", "stamina", "kind", "knockback", "heavy", "launch", "blockable", "parryable", "crit", "point", "normal", "dir", "burn"]: h.set(k, get(k))
	return h
static func make(from: Combatant, d: Dictionary) -> HitInfo:
	var h := HitInfo.new(); h.attacker = from
	for k: String in d:
		if k in h: h.set(k, d[k])
	return h
