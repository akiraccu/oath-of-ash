shader_type spatial;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
// Requiem: PBR maps of the GLB + a grey emissive mask driven by `power` (0 = dead glass, 0.35 = phase 1 embers, 1 = lit, 2+ = blade aflame).
uniform sampler2D t_albedo : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D t_orm : hint_default_white, filter_linear_mipmap_anisotropic;
uniform sampler2D t_normal : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D t_mask : hint_default_black, filter_linear_mipmap_anisotropic;
uniform float power = 0.35;
uniform float energy = 3.2;
uniform float flow = 1.0;
uniform vec3 deep : source_color = vec3(0.72, 0.06, 0.012);
uniform vec3 ember : source_color = vec3(1.0, 0.36, 0.07);
uniform vec3 hot : source_color = vec3(1.0, 0.83, 0.55);
varying float along;
void vertex() { along = VERTEX.y; }
void fragment() {
	vec3 orm = texture(t_orm, UV).rgb;
	ALBEDO = texture(t_albedo, UV).rgb; AO = orm.r; ROUGHNESS = orm.g; METALLIC = orm.b; NORMAL_MAP = texture(t_normal, UV).rgb;
	float m = texture(t_mask, UV).r;
	float t = TIME * flow;
	float beat = 0.86 + 0.14 * sin(t * 1.7 - along * 3.1) + 0.10 * sin(t * 4.3 - along * 9.7 + UV.x * 23.0);
	float w = apow(m, mix(1.7, 0.75, clamp(power * 0.5, 0.0, 1.0)));   // the halo round each fissure opens up with power
	float h = w * power * beat;
	vec3 c = mix(deep, ember, smoothstep(0.02, 0.45, h));
	c = mix(c, hot, smoothstep(0.75, 2.4, h));
	EMISSION = c * h * energy;
}
