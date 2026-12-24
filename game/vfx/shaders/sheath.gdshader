// Fire clinging to a blade: camera-facing strip around the segment pa..pb (local), tongues crawl outwards and up.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform vec3 pa = vec3(0.0); uniform vec3 pb = vec3(0.0, 1.0, 0.0); uniform float width = 0.13; uniform float energy = 3.0; uniform float power = 1.0;
varying vec2 q; varying float upx; varying float L;
void vertex() {
	vec3 a = (MODELVIEW_MATRIX * vec4(pa, 1.0)).xyz; vec3 b = (MODELVIEW_MATRIX * vec4(pb, 1.0)).xyz; vec3 ax = b - a; L = length(ax); ax /= max(L, 1e-4); float v = VERTEX.y * 1.10 - 0.04; vec3 c = a + ax * L * v; vec3 side = normalize(cross(ax, c) + vec3(1e-5)); vec3 up = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0); upx = dot(side, up); q = vec2(VERTEX.x, v); float w = width * (1.0 + 0.7 * max(VERTEX.x * upx, 0.0)) * mix(1.1, 0.75, v); VERTEX = c + side * VERTEX.x * w + up * width * 0.25 * abs(VERTEX.x) + normalize(-c) * 0.03;
}
void fragment() {
	float x = abs(q.x); float d = now * 1.5; float s = q.x * upx; float n = texture(noise_tex, vec2(q.y * L * 1.1 + sign(q.x) * 0.31, x * 0.42 - d)).r; float m = texture(noise_tex, vec2(q.y * L * 2.6 + sign(q.x) * 0.17, x * 0.7 - d * 1.5)).b; float f = clamp(n * 0.7 + m * 0.5 - x * (1.25 - 0.45 * max(s, 0.0)) + 0.10, 0.0, 1.0); f *= smoothstep(-0.03, 0.05, q.y) * smoothstep(1.06, 0.92, q.y + (1.0 - n) * 0.08); float core = exp(-x * x * 26.0) * smoothstep(-0.03, 0.04, q.y) * smoothstep(1.04, 0.95, q.y);
	float h = clamp(f * 1.1 + core * 0.42, 0.0, 1.0); vec4 _q = SCENE_Q; float k = power * SOFT(0.10) * NEARFADE; float body = smoothstep(0.04, 0.30, f) * smoothstep(1.0, 0.8, x); ALBEDO = (fire_ramp(h) * h * body + fire_ramp(0.62) * core * 0.28) * energy * k; ALPHA = clamp(body * 0.4 * k, 0.0, 1.0);
}
