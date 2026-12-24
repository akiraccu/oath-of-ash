extends Node3D
## Where may the Cantor blink to, and can a man walk there?  Flood fill over the real level from the ward floor and from the steps; prints a map (# reachable, x landing spot nobody can walk to, . no floor).
var hit := {}
func ray(a: Vector3, b: Vector3) -> Dictionary: return get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a, b, 1))
func _ready() -> void:
	Game.progress = Game.fresh(); var W: Node3D = (load("res://world/world.tscn") as PackedScene).instantiate(); Game.world = W; W.set("auto_area", false); add_child(W)
	while not W.get("ready_"): await get_tree().process_frame
	await get_tree().physics_frame; var c: Enemy
	for e: Enemy in W.get("enemies"): if e.kind == "cantor": c = e
	var h := c.home.origin; var G := 0.6; var open: Array = []; var seen := {}
	for m: String in ["ward", "ward_low", "steps"]: var o: Vector3 = (W.get("mark")[m] as Transform3D).origin; open.append(Vector3(roundf(o.x / G) * G, o.y, roundf(o.z / G) * G))
	while open.size() > 0:
		var p: Vector3 = open.pop_back(); var k := Vector3i(roundi(p.x / G), roundi(p.y / 1.5), roundi(p.z / G))
		if seen.has(k): continue
		seen[k] = p.y
		if Vector2(p.x - h.x, p.z - h.z).length() > 34.0: continue
		for d: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.FORWARD, Vector3.BACK]:
			var q := p + d * G; var f := ray(q + Vector3.UP * 1.0, q + Vector3.DOWN * 3.2) # a man may drop three metres
			if f.is_empty() or (f.position as Vector3).y > p.y + 0.55 or (f.normal as Vector3).y < 0.55: continue
			if ray(p + Vector3.UP * 0.75, q + Vector3.UP * 0.75) or ray(p + Vector3.UP * 1.5, q + Vector3.UP * 1.5): continue
			open.append(Vector3(q.x, (f.position as Vector3).y, q.z))
	var bad := 0; var n := 0
	for zi in range(-36, 37):
		var row := ""
		for xi in range(-36, 37):
			var x := roundf(h.x / G) * G + xi * G; var z := roundf(h.z / G) * G + zi * G; var ch := " "
			if Vector2(x - h.x, z - h.z).length() < 21.0:
				var f := ray(Vector3(x, h.y + 5.0, z), Vector3(x, h.y - 8.0, z)); ch = "."
				if f:
					var y: float = (f.position as Vector3).y; var ok := false
					for dy in [-1, 0, 1]: var k := Vector3i(roundi(x / G), roundi(y / 1.5) + dy, roundi(z / G)); ok = ok or seen.has(k) and absf(float(seen[k]) - y) < 0.7
					n += 1; ch = "#" if ok else "x"; if not ok and (f.normal as Vector3).y > 0.75: bad += 1
				if xi == 0 and zi == 0: ch = "C"
			row += ch
		if row.strip_edges() != "": print(row)
	print("cells ", n, " unreachable tops ", bad); get_tree().quit()
