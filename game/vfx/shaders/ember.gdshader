// Drifting embers. extra = turbulence amplitude.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "motes.gdshaderinc"
varying flat vec3 c; varying vec2 r;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; UV = VERTEX.xy;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		vec3 p = glide(P0, V0, t, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y) + wobble(SEED, t * 1.1 + SEED * 9.0) * INSTANCE_CUSTOM.z * min(t * 1.3, 1.0) - wobble(SEED, SEED * 9.0) * INSTANCE_CUSTOM.z * min(t * 1.3, 1.0);
		vec3 v = (VIEW_MATRIX * vec4(p, 1.0)).xyz; float px = -v.z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); float w0 = SIZE * mix(1.0, GROW, x) * smoothstep(0.0, 0.06, x); float w = max(w0 * 2.2, px * 1.1);
		float a = SEED * 40.0 + t * SPIN; float sq = 0.45 + 0.55 * abs(sin(t * (3.0 + SEED * 5.0) + SEED * 31.0)); vec2 q = vec2(UV.x * w, UV.y * w * mix(1.0, sq, step(px * 2.0, w))); q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * q; VERTEX = v + vec3(q, 0.0);
		float fl = 0.62 + 0.38 * sin(t * (14.0 + 9.0 * SEED) + SEED * 70.0); float fade = smoothstep(1.0, 0.45, x) * smoothstep(0.0, 0.04, x);
		vec3 warm = mix(vec3(1.0, 0.70, 0.42), vec3(1.0, 0.34, 0.14), smoothstep(0.1, 0.9, x)); c = COLOR.rgb * mix(mix(vec3(1.0), vec3(0.7), x), warm, step(COLOR.b, COLOR.r * 0.8)) * COLOR.a * fl * fade * clamp(w0 * w0 * 4.84 / (w * w), 0.10, 1.0) * exp(v.z * 0.015);
	}
}
void fragment() { float d = dot(UV, UV); float m = exp(-d * 8.0) * 1.15 + exp(-d * 2.6) * 0.12 * (1.0 - d); ALBEDO = c * max(m, 0.0); ALPHA = clamp(1.0 - d, 0.0, 1.0); }
