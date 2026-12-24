shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Hanging cloth: UV.y = 0 at the pole (fixed), 1 at the hem (free).
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float wind : hint_range(0.0, 2.0) = 0.5;
uniform float speed = 1.0;
uniform float cutoff : hint_range(0.0, 1.0) = 0.45;
uniform float backlight_amount : hint_range(0.0, 1.0) = 0.35;

void vertex() {
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float v = UV.y;
	float ph = o.x * 0.7 + o.z * 1.3;
	float t = TIME * speed;
	float g = textureLod(noise_tex, vec2(t * 0.035 + ph, ph * 0.3), 0.0).r;
	float k = wind * (0.35 + 1.1 * g);
	float a = sin(v * 5.5 - t * 2.3 + UV.x * 1.7 + ph);
	float b = sin(v * 11.0 - t * 3.7 + UV.x * 5.0 + ph * 2.0);
	float amp = v * (0.35 + 0.65 * v);
	VERTEX.z += amp * k * (0.22 * a + 0.07 * b + 0.30 * g);
	VERTEX.x += amp * k * 0.05 * b;
	VERTEX.y += amp * amp * k * 0.10;
	NORMAL = normalize(NORMAL + vec3(-cos(v * 11.0 - t * 3.7 + UV.x * 5.0 + ph * 2.0) * 0.12 * k * v, cos(v * 5.5 - t * 2.3 + UV.x * 1.7 + ph) * 0.35 * k * v, 0.0));
}

void fragment() {
	vec4 c = texture(albedo_tex, UV);
	ALBEDO = c.rgb * tint * mix(vec3(1.0), COLOR.rgb, 0.7);
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = cutoff;
	NORMAL_MAP = texture(normal_tex, UV).xyz;
	ROUGHNESS = 0.9;
	SPECULAR = 0.25;
	BACKLIGHT = c.rgb * backlight_amount;
}
