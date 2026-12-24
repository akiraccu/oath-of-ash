// Ghost steel: fresnel shell, flowing runes of light, grows in along the blade and tears apart.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_always, cull_back, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform vec4 col_a : source_color = vec4(0.52, 0.30, 0.95, 1.0); uniform vec4 col_b : source_color = vec4(1.0, 0.74, 0.36, 1.0); uniform float energy = 1.5; uniform float len = 1.2;
instance uniform vec4 fx_p = vec4(1.0, 0.0, 0.0, 0.0);   // grown 0..1, aim heat 0..1, shatter 0..1, seed
varying vec3 lp;
void vertex() { lp = VERTEX; VERTEX += NORMAL * (0.002 + 0.02 * fx_p.z); }
void fragment() {
	float y = lp.y / len + 0.15; float n = texture(noise_tex, vec2(lp.x * 2.0 + lp.z * 2.0 + fx_p.w, lp.y * 0.9 - now * 0.55)).r; float m = texture(noise_tex, vec2(lp.x * 5.0 + fx_p.w, lp.y * 2.2 - now * 0.8)).g; float g = fx_p.x * 1.35 - y - (n - 0.5) * 0.35; if (g < 0.0 || n < fx_p.z * 1.05) { discard; }
	float f = 1.0 - clamp(abs(dot(normalize(NORMAL), normalize(VIEW))), 0.0, 1.0); float edge = exp(-g * 14.0) * step(fx_p.x, 0.995) + smoothstep(0.10, 0.0, n - fx_p.z * 1.05) * step(0.001, fx_p.z); vec3 c = mix(col_a.rgb, col_b.rgb, clamp(0.08 + fx_p.y * 0.34 + m * 0.35 + edge, 0.0, 1.0)); float e = 0.16 + apow(f, 1.8) * 1.15 + apow(m, 5.0) * 1.2 + edge * 2.5 + fx_p.y * 0.5;
	ALBEDO = c * e * energy * NEARFADE; ALPHA = 0.55 * NEARFADE;
}
