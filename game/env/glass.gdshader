shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Broken leaded glass. glow > 0 fakes light standing behind the panes (moon from outside, fire from inside).
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 glow_color : source_color = vec3(0.55, 0.68, 1.0);
uniform float glow : hint_range(0.0, 16.0) = 1.5;

void fragment() {
	vec4 c = texture(albedo_tex, UV);
	vec3 orm = texture(orm_tex, UV).rgb;
	ALBEDO = c.rgb * 0.8 * COLOR.rgb;
	ALPHA = c.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	NORMAL_MAP = texture(normal_tex, UV).xyz;
	ROUGHNESS = orm.g;
	METALLIC = orm.b;
	EMISSION = c.rgb * glow_color * glow * (1.0 - orm.b);
	BACKLIGHT = c.rgb * 0.6;
}
