// Flying crescent of flame (curved strip: UV.x along the arc, UV.y 0 trailing .. 1 cutting edge).
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform float energy = 5.0; uniform float power = 1.0; uniform float seed = 0.0;
void vertex() { float n = texture(noise_tex, vec2(UV.x * 1.3 + seed, UV.y * 0.4 + now * 1.4)).r; VERTEX.y += (n - 0.45) * 0.42 * (1.0 - UV.y); VERTEX.z -= (1.0 - UV.y) * (1.0 - UV.y) * n * 0.9 * power; }
void fragment() {
	float a = 1.0 - abs(UV.x * 2.0 - 1.0); float tip = smoothstep(0.0, 0.35, a); float s = texture(noise_tex, vec2(UV.x * 2.6 + seed, UV.y * 0.42 + now * 1.9)).a; float n = texture(noise_tex, vec2(UV.x * 1.5 + seed, UV.y * 0.5 + now * 1.3)).r; float b = texture(noise_tex, vec2(UV.x * 3.5, UV.y * 0.9 + now * 2.1)).b;
	float v = UV.y; float f = clamp((n * 0.7 + s * 0.35 + b * 0.35) * 1.15 - (1.0 - v) * 1.05 + apow(v, 6.0) * 0.55, 0.0, 1.0); float edge = exp(-(1.0 - v) * 22.0) * smoothstep(1.0, 0.985, v); float h = clamp(f * 0.82 + edge * 0.38, 0.0, 0.96) * tip; vec4 _q = SCENE_Q; float k = SOFT(0.12) * NEARFADE * power; float body = smoothstep(0.03, 0.3, f * tip); ALBEDO = (fire_ramp(h) * h * body + vec3(1.35, 0.60, 0.18) * edge * tip * 0.55) * energy * k; ALPHA = clamp(body * 0.5 * k, 0.0, 1.0);
}
