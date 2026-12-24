class_name WeaponPickup extends Interactable
## A weapon left on a body, with the glow of a found thing.
signal taken
var id := "gs"; var title := ""; var mesh: Node3D; var glow: Node3D
func _ready() -> void:
	text = "Take up the " + title; radius = 1.7
	if Game.progress.weapons.has(id): queue_free(); return
	mesh = Arsenal.make(Arsenal.W[id].mesh); add_child(mesh); mesh.position = Vector3(-0.42, 0.075, 0.10); mesh.rotation = Vector3(deg_to_rad(88), deg_to_rad(68), 0)
	glow = Vfx.item_glow(Color(1.0, 0.78, 0.46)); add_child(glow); glow.position.y = 0.1
func interact(p: Player) -> void:
	super(p); enabled = false; var to := (global_position - p.global_position).slide(Vector3.UP)
	if to.length() > 0.2: p.rotation.y = atan2(to.x, to.z)
	get_tree().create_timer(0.66, false).timeout.connect(func() -> void: mesh.visible = false; glow.call("collect", p); Sfx.play("item_get"); p.give_weapon(id); Game.save(); taken.emit())
	await p.script_clip(&"pickup"); queue_free()
