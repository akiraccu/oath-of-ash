// Travelling wall on a ring wave (unit cylinder strip, UV.x round, UV.y 0 floor .. 1 top). The crest sits exactly on the gameplay radius.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
instance uniform vec4 fx_t = vec4(0.0, 1.0, 0.0, 0.0); instance uniform vec4 fx_c : source_color = vec4(1.0, 0.5, 0.2, 1.0); instance uniform vec4 fx_p = vec4(6.0, 0.8, 0.7, 1.0);  // end radius, start radius, height, energy
varying vec2 q; varying flat float X; varying float R;
void vertex() {
	float x = (now - fx_t.x) / fx_t.y; X = x; vec3 o = MODEL_MATRIX[3].xyz; R = min(fx_p.y + fx_p.x * x, fx_p.x); q = UV; if (x < 0.0 || x > 1.0) { VERTEX = vec3(0.0); } else {
		float n = texture(noise_tex, vec2(UV.x * 3.0 + fx_t.z, now * 0.35)).r; float big = texture(noise_tex, vec2(UV.x * 1.0 + fx_t.z * 0.7, now * 0.10)).r; float h = fx_p.z * (0.25 + 0.75 * n + 0.75 * smoothstep(0.35, 0.8, big)) * smoothstep(0.0, 0.12, x); vec3 d = vec3(VERTEX.x, 0.0, VERTEX.z); vec3 p = o + d * (R - 0.55 * UV.y * UV.y * h - 0.16 * (n - 0.4)) + vec3(0.0, UV.y * h, 0.0); VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz; }
}
void fragment() {
	float u = q.x * max(floor(R * 1.1), 3.0); float n = texture(noise_tex, vec2(q.x * 9.0 + fx_t.z, q.y * 0.35 - now * 0.9)).r; float m = texture(noise_tex, vec2(q.x * 26.0, q.y * 0.5 - now * 1.5)).b; float s = texture(noise_tex, vec2(q.x * 14.0 + 0.3, q.y * 0.22 - now * 1.1)).a;
	float gap = texture(noise_tex, vec2(q.x * 5.0 + fx_t.z * 1.7, now * 0.22)).r; float foot = smoothstep(0.0, 0.10 + 0.16 * m, q.y + 0.02); float f = clamp((n * 0.80 + m * 0.42 + s * 0.22) * 1.25 - q.y * 1.10 - smoothstep(0.62, 0.25, gap) * 0.42 - 0.06, 0.0, 1.0); float body = smoothstep(0.02, 0.40, f) * smoothstep(1.0, 0.70, q.y) * mix(0.25, 1.0, foot); vec4 _q = SCENE_Q; float k = smoothstep(1.0, 0.72, X) * mix(1.0, 0.62, X) * SOFT(0.15) * NEARFADE; float h = clamp(f * 0.98 * (1.05 - q.y * 0.35), 0.0, 0.92); vec3 hue = fx_c.rgb / max(max(fx_c.r, fx_c.g), max(fx_c.b, 0.001));
	ALBEDO = mix(fire_ramp(h), hue * h, 0.20) * body * h * fx_p.w * k; ALPHA = clamp(body * 0.45 * k, 0.0, 1.0);
}
