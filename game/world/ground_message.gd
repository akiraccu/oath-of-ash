class_name GroundMessage extends Interactable
## Words burned into the ground by those who came before. `body` may hold {action} tokens; "a||b" = keyboard text || gamepad text.
var body := ""; var _m: ShaderMaterial; var _n: MeshInstance3D
static var _sh: Shader
func _ready() -> void:
	text = "Read"; radius = 1.5
	if _sh == null: _sh = load("res://world/message.gdshader")
	_m = ShaderMaterial.new(); _m.shader = _sh; _m.set_shader_parameter("seed", fposmod(position.x * 0.37 + position.z * 0.11, 1.0)); _m.set_shader_parameter("noise", load("res://tex/noise_rgba.png")); _n = MeshInstance3D.new(); var b := BoxMesh.new(); b.size = Vector3(1.5, 0.5, 0.8); _n.mesh = b; _n.material_override = _m; _n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; _n.visibility_range_end = 45.0; add_child(_n)
	var l := OmniLight3D.new(); l.position.y = 0.25; l.light_color = Color(1.0, 0.52, 0.2); l.light_energy = 0.35; l.omni_range = 1.8; l.light_specular = 0.2; l.light_volumetric_fog_energy = 0.0; l.distance_fade_enabled = true; l.distance_fade_begin = 22.0; l.distance_fade_length = 8.0; add_child(l)
func interact(p: Player) -> void: super(p); var s := body.replace("{move_f}{move_l}{move_b}{move_r}", "{move}").replace("Hold {dodge} to run", "Hold {sprint} to run").replace("Mouse or right stick turns your gaze.", "{look}  Turn your gaze.").split("||"); Events.message.emit(s[mini(1 if Settings.using_pad else 0, s.size() - 1)])
