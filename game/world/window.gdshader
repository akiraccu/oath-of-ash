shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Leaded glass of the cathedral: from outside a thousand candles burn behind it, from the nave the black sun stands in it.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec4 hall = vec4(-23.4, -160.0, 23.4, -96.0);          // x0 z0 x1 z1 of the nave
uniform vec3 candle : source_color = vec3(1.0, 0.56, 0.22);
uniform float candle_e = 44.0;
uniform vec3 moon : source_color = vec3(0.55, 0.68, 1.0);
uniform float moon_e = 6.0;
uniform float pane = 0.42;                                     // size of the panes: they have to read from the foot of the stairs
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 uv = UV * pane; vec4 c = texture(albedo_tex, uv); vec3 orm = texture(orm_tex, uv).rgb; vec3 eye = CAMERA_POSITION_WORLD;
	float inside = step(hall.x, eye.x) * step(eye.x, hall.z) * step(hall.y, eye.z) * step(eye.z, hall.w);
	float fl = textureLod(noise, vec2(TIME * 0.11, floor(wpos.x * 0.12) * 0.37 + 0.2), 0.0).r; float low = smoothstep(30.0, 9.0, wpos.y); // brighter towards the foot, where the candles stand
	float blot = textureLod(noise, wpos.xy * 0.09 + wpos.zz * 0.09, 0.0).g;
	vec3 lamp = mix(candle * candle_e * (0.55 + 0.7 * fl) * (0.35 + 0.85 * low) * (0.45 + 1.1 * blot), moon * moon_e, inside);
	float lead = smoothstep(0.012, 0.050, max(c.r, max(c.g, c.b))); vec3 gem = c.rgb / max(0.02, max(c.r, max(c.g, c.b))); vec3 pic = mix(c.rgb + 0.012, mix(vec3(0.030), gem * gem * 0.085, 0.72) * lead + 0.0015, 1.0 - inside);
	ALBEDO = c.rgb * 0.7 * COLOR.rgb; ALPHA = max(c.a, 1.0 - inside); ALPHA_SCISSOR_THRESHOLD = 0.5; NORMAL_MAP = texture(normal_tex, uv).xyz; ROUGHNESS = orm.g; METALLIC = orm.b;
	EMISSION = mix(vec3(0.10), pic, c.a) * lamp * (1.0 - orm.b); BACKLIGHT = c.rgb * 0.6;
}
