shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Breathing coals. heat 0 = dead ash, 1 = burning (drive it when a fire is lit).
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D emit_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float heat : hint_range(0.0, 1.0) = 1.0;
uniform float energy : hint_range(0.0, 32.0) = 5.0;

void fragment() {
	float n = texture(noise_tex, UV * 0.35 + vec2(TIME * 0.021, -TIME * 0.013)).r;
	float m = texture(noise_tex, UV * 0.8 - vec2(TIME * 0.05, TIME * 0.031)).g;
	float p = smoothstep(0.25, 0.75, n * 0.65 + m * 0.35);
	vec3 e = texture(emit_tex, UV).rgb;
	ALBEDO = texture(albedo_tex, UV).rgb * COLOR.rgb;
	NORMAL_MAP = texture(normal_tex, UV).xyz;
	ROUGHNESS = 0.95;
	EMISSION = e * energy * heat * mix(0.25, 1.25, p);
}
