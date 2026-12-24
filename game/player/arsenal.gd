class_name Arsenal extends RefCounted
## Weapon data. mv = damage multiplier, p = poise damage, st = stamina cost, hy = hyper armour inside meta "hyper".
const W := {
	"ls": {"name": "Oathkeeper Longsword", "jp": "誓約の長剣", "desc": "Sword of a vow that outlived its king. Raise the shield, or turn a blade aside with a well-timed parry.", "mesh": "longsword", "shield": "kshield", "two": false,
		"dmg": 26.0, "block": 0.88, "block_st": 0.85, "whoosh": "whoosh_light", "trail": &"steel", "art": "Oathbrand", "art_cost": 20.0, "stop": 0.055,
		"light": ["ls_l1", "ls_l2", "ls_l3"], "run": "ls_run", "roll": "ls_roll", "charge": "ls_h_charge", "hold": "ls_h_hold", "rel": "ls_h_rel", "artc": "ls_art", "guard": "ls_guard", "guard_hit": "ls_guard_hit",
		"mv": {"ls_l1": [1.0, 24, 17], "ls_l2": [1.0, 24, 17], "ls_l3": [1.2, 32, 20], "ls_run": [1.15, 34, 22], "ls_roll": [0.95, 24, 16], "ls_h_rel": [1.75, 60, 30], "ls_art": [1.35, 42, 14]}},
	"gs": {"name": "Gravewarden Claymore", "jp": "墓守の大剣", "desc": "Forged to keep the dead beneath the earth. Its weight carries through any blow.", "mesh": "claymore", "shield": "", "two": true,
		"dmg": 41.0, "block": 0.62, "block_st": 0.75, "whoosh": "whoosh_heavy", "trail": &"great", "art": "Gravebreaker", "art_cost": 28.0, "stop": 0.1, "heft": 1.7,
		"light": ["gs_l1", "gs_l2"], "run": "gs_run", "roll": "gs_roll", "charge": "gs_h_charge", "hold": "gs_h_hold", "rel": "gs_h_rel", "artc": "gs_art", "guard": "gs_guard", "guard_hit": "gs_guard_hit",
		"mv": {"gs_l1": [1.0, 52, 27], "gs_l2": [1.08, 56, 27], "gs_run": [1.2, 64, 32], "gs_roll": [0.95, 48, 25], "gs_h_rel": [1.7, 95, 40], "gs_art": [2.15, 130, 20]}},
	"kt": {"name": "Yugiri, the Evening Mist", "jp": "妖刀・夕霧", "desc": "A blade from beyond the eastern sea. Guard at the last instant to deflect. It leaves a burning memory in the wound.", "mesh": "katana", "shield": "", "two": true,
		"dmg": 23.0, "block": 0.5, "block_st": 0.95, "whoosh": "whoosh_katana", "trail": &"katana", "art": "Moonless Draw", "art_cost": 22.0, "stop": 0.045, "heft": 1.2,
		"light": ["kt_l1", "kt_l2", "kt_l3"], "run": "kt_run", "roll": "kt_roll", "charge": "kt_h_charge", "hold": "kt_h_hold", "rel": "kt_h_rel", "artc": "kt_art", "guard": "kt_guard", "guard_hit": "kt_guard_hit",
		"mv": {"kt_l1": [1.0, 20, 14], "kt_l2": [1.0, 20, 14], "kt_l3": [1.25, 28, 17], "kt_run": [1.3, 30, 19], "kt_roll": [1.0, 20, 14], "kt_h_rel": [1.9, 52, 27], "kt_art": [2.9, 70, 12]}},
}
static var _json := {}
static func json(mesh: String) -> Dictionary:
	if _json.is_empty(): _json = Sfx._json("res://weapons/weapons.json")
	return _json.get(mesh, {})
static func make(mesh: String) -> Node3D:
	var p := "res://weapons/%s.glb" % mesh
	return (load(p) as PackedScene).instantiate() if ResourceLoader.exists(p) else Node3D.new()
static func loco(s: String) -> Dictionary:
	var d := {"idle": s + "_idle", "sprint": s + "_sprint"}
	for g: String in ["walk", "jog"]:
		for k: String in ["f", "b", "l", "r"]: d["%s_%s" % [g, k]] = "%s_%s_%s" % [s, g, k]
	return d
