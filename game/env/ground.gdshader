shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Terrain blend of four kit sets in world-planar UVs. COLOR.r = ash, COLOR.g = path (cobble), COLOR.b = wet mud, rest = soil.
// The height maps make the borders interlock instead of cross-fading.
uniform sampler2D soil_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D ash_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D path_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D path_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D path_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D mud_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform vec4 tile_m = vec4(3.0, 2.0, 2.4, 2.0);
uniform float blend_sharp : hint_range(0.02, 0.5) = 0.12;
uniform float normal_strength : hint_range(0.0, 2.0) = 1.0;
uniform float macro_strength : hint_range(0.0, 1.0) = 0.6;
uniform float puddles : hint_range(0.0, 1.0) = 0.6;
uniform vec3 tint : source_color = vec3(1.0);
varying vec3 wpos;
varying vec4 wt;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wt = vec4(max(0.0, 1.0 - COLOR.r - COLOR.g - COLOR.b), COLOR.rgb);
}

vec3 un(vec3 t) {
	vec2 xy = (t.xy * 2.0 - 1.0) * normal_strength;
	return vec3(xy, sqrt(max(0.05, 1.0 - dot(xy, xy))));
}

void fragment() {
	vec2 p = wpos.xz;
	vec3 mac = texture(macro_tex, p * 0.031).rgb;
	vec3 mac2 = texture(macro_tex, p * 0.17 + 0.4).rgb;
	vec2 u0 = p / tile_m.x;
	vec2 u1 = p / tile_m.y;
	vec2 u2 = p / tile_m.z;
	vec2 u3 = p / tile_m.w;
	vec4 w = wt + (vec4(mac2.r, mac2.g, mac2.b, mac.b) - 0.5) * 0.35 * step(0.02, wt);
	vec4 h = vec4(texture(soil_h, u0).r, texture(ash_h, u1).r, texture(path_h, u2).r, texture(mud_h, u3).r) * 0.5 + w * 1.4;
	h -= step(wt, vec4(0.004)) * 10.0;
	float top = max(max(h.x, h.y), max(h.z, h.w)) - blend_sharp;
	vec4 k = max(h - top, vec4(0.0));
	k /= dot(k, vec4(1.0));
	vec3 alb = texture(soil_d, u0).rgb * k.x + texture(ash_d, u1).rgb * k.y + texture(path_d, u2).rgb * k.z + texture(mud_d, u3).rgb * k.w;
	vec3 nm = un(texture(soil_n, u0).xyz) * k.x + un(texture(ash_n, u1).xyz) * k.y + un(texture(path_n, u2).xyz) * k.z + un(texture(mud_n, u3).xyz) * k.w;
	// world-planar tangent frame: U = +X, V = +Z (image down), OpenGL green = -Z
	vec3 wg = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 t = normalize(vec3(1.0, 0.0, 0.0) - wg * wg.x);
	vec3 bt = normalize(cross(wg, t));
	vec3 wn = normalize(t * nm.x + bt * nm.y + wg * nm.z);
	float tone = mix(1.0, 0.55 + 0.9 * (mac.r * 0.6 + mac2.g * 0.4), macro_strength);
	float pud = puddles * smoothstep(0.55, 0.9, k.w) * smoothstep(0.55, 0.42, mac2.r) * smoothstep(0.93, 0.99, wg.y);
	alb *= tint * tone * mix(1.0, 0.35, pud);
	ALBEDO = alb;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(wn, wg, pud), 0.0)).xyz);
	ROUGHNESS = mix(mix(0.95, 0.62, k.w), 0.06, pud);
	SPECULAR = 0.35;
}
