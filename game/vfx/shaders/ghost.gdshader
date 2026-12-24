// Ash afterimage of a pose: soot silhouette with a smouldering edge that crumbles and streams away.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, cull_back, depth_draw_always, shadows_disabled;
#include "fx.gdshaderinc"
uniform sampler3D vol : repeat_enable, filter_linear; instance uniform vec4 fx_t = vec4(0.0, 0.6, 0.0, 0.0); instance uniform vec4 fx_c : source_color = vec4(1.0, 0.35, 0.1, 1.0); instance uniform vec4 fx_p = vec4(0.0);  // drift xyz
varying vec3 wp;
void vertex() { float x = clamp((now - fx_t.x) / fx_t.y, 0.0, 1.0); vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float n = textureLod(vol, w * 0.8, 0.0).r; vec3 d = fx_p.xyz * x * (0.2 + n) + vec3(0.0, 0.35, 0.0) * x * x * n; VERTEX += (inverse(MODEL_MATRIX) * vec4(d, 0.0)).xyz; wp = w; }
void fragment() {
	float x = clamp((now - fx_t.x) / fx_t.y, 0.0, 1.0); float n = textureLod(vol, wp * 0.9 + vec3(0.0, -now * 0.12, 0.0), 0.0).r * 0.6 + textureLod(vol, wp * 2.9, 0.0).r * 0.4; float e = n + 0.12 - x * 1.15; if (e < 0.0) { discard; }
	float f = 1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0); float a = (0.30 + 0.62 * apow(f, 1.3)) * (1.0 - x * x) * smoothstep(0.0, 0.10, x + 0.02) * NEARFADE; float hot = smoothstep(0.09, 0.0, e) * (1.0 - x * 0.6); ALBEDO = vec3(0.010, 0.009, 0.010) * a + (fx_c.rgb * vec3(1.0, 0.72, 0.60) * (hot * 1.9 + apow(f, 4.0) * 0.40 * (1.0 - x))) * NEARFADE; ALPHA = a * 0.85;
}
