// Stand-in for a character material while it burns away. The same 32^3 noise is sampled on the CPU to release ash exactly where the edge passes.
shader_type spatial;
render_mode cull_disabled, depth_draw_opaque;
#include "fx.gdshaderinc"
uniform sampler3D vol : repeat_enable, filter_linear; uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white; uniform sampler2D normal_tex : hint_roughness_normal, filter_linear_mipmap_anisotropic, repeat_enable; uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable; uniform sampler2D emis_tex : source_color, hint_default_black, filter_linear_mipmap, repeat_enable;
uniform vec4 albedo : source_color = vec4(1.0); uniform float rough = 1.0; uniform float metal = 0.0; uniform float spec = 0.5; uniform float nscale = 1.0; uniform vec4 emis : source_color = vec4(0.0); uniform vec4 ch_r = vec4(0.0, 1.0, 0.0, 0.0); uniform vec4 ch_m = vec4(0.0, 0.0, 1.0, 0.0);
uniform float cut = 0.0;                 // 0 intact .. 1 gone
uniform vec4 edge_c : source_color = vec4(1.0, 0.45, 0.12, 1.0); uniform vec3 centre = vec3(0.0, 1.0, 0.0); uniform float extent = 1.2; uniform float cell = 1.1; uniform mat4 to_actor = mat4(1.0); uniform float bias = 0.55; uniform vec3 wind = vec3(0.4, 0.3, 0.1);
varying vec3 ap;
float thr(vec3 p) { float n = textureLod(vol, p * cell, 0.0).r * 0.62 + textureLod(vol, p * cell * 2.7 + 0.31, 0.0).r * 0.38; vec3 d = p - centre; float g = clamp(0.5 - 0.5 * d.y / extent, 0.0, 1.0); return clamp(mix(n, g, bias), 0.0, 1.0); }
void vertex() {
	ap = (to_actor * MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float e = thr(ap) - cut * 1.12 + 0.06; float k = smoothstep(0.055, 0.0, e); vec3 w = (inverse(MODEL_MATRIX) * vec4(wind, 0.0)).xyz; VERTEX += (w * 0.05 + NORMAL * 0.012 * (textureLod(vol, ap * 6.0, 0.0).r - 0.2)) * k;
}
void fragment() {
	float e = thr(ap) - cut * 1.12 + 0.06; float fine = textureLod(vol, ap * cell * 9.0, 0.0).r; e += (fine - 0.5) * 0.035; if (e < 0.0) { discard; }
	vec4 a = texture(albedo_tex, UV) * albedo; vec4 o = texture(orm_tex, UV); float ch = smoothstep(0.30, 0.06, e); float hot = smoothstep(0.022, 0.0, e); float vn = textureLod(vol, ap * cell * 6.0 + 0.5, 0.0).r; float vein = smoothstep(0.13, 0.01, e) * smoothstep(0.10, 0.0, abs(vn - 0.5)) * 0.55;
	ALBEDO = mix(a.rgb, vec3(0.012, 0.010, 0.010), ch * 0.94); ROUGHNESS = mix(clamp(dot(o, ch_r) * rough, 0.0, 1.0), 0.95, ch); METALLIC = dot(o, ch_m) * metal * (1.0 - ch); SPECULAR = spec * (1.0 - ch * 0.8); NORMAL_MAP = texture(normal_tex, UV).rgb; NORMAL_MAP_DEPTH = nscale;
	vec3 hue = edge_c.rgb / max(max(edge_c.r, edge_c.g), max(edge_c.b, 0.001)); float x = clamp(hot * 0.80 + vein, 0.0, 0.85); EMISSION = texture(emis_tex, UV).rgb * emis.rgb * emis.a * (1.0 - ch) + mix(fire_ramp(x), hue * x, 0.25) * x * 3.0; if (!FRONT_FACING) { NORMAL = -NORMAL; ALBEDO *= 0.25; }
}
