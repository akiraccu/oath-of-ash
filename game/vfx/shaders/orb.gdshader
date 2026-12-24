// Souls of ash: threads that burst out, hang, then are drawn into the taker. UV2.x = id, UV.y along the thread. fx_t = birth, life ; from/to in world space
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
instance uniform vec4 fx_t = vec4(0.0, 1.2, 0.0, 8.0); instance uniform vec4 fx_c : source_color = vec4(1.0, 0.72, 0.38, 1.0); instance uniform vec4 fx_a = vec4(0.0); instance uniform vec4 fx_b = vec4(0.0);
varying flat float k; varying flat float al;
vec3 path(float id, float t) {
	vec3 r = h3(id + fx_t.z) - 0.5; float d = h1(id + 0.21 + fx_t.z) * 0.28; float x = clamp((t - d) / (1.0 - 0.28), 0.0, 1.0); vec3 out1 = fx_a.xyz + r * vec3(2.2, 1.0, 2.2) + vec3(0.0, 0.55 + r.y, 0.0); vec3 side = cross(normalize(fx_b.xyz - fx_a.xyz + vec3(0.001, 0.0, 0.0)), vec3(0.0, 1.0, 0.0)); vec3 c2 = mix(fx_a.xyz, fx_b.xyz, 0.55) + side * r.x * 3.2 + vec3(0.0, 0.7 + r.z * 1.4, 0.0);
	float s = x * x * (1.9 - 0.9 * x); vec3 a = mix(fx_a.xyz, out1, smoothstep(0.0, 0.35, x)); vec3 p = mix(mix(a, c2, s), mix(c2, fx_b.xyz, s), s); return p + wobble(h1(id), t * 4.0) * 0.07 * (1.0 - s);
}
void vertex() {
	float id = UV2.x; float t = (now - fx_t.x) / fx_t.y; UV = VERTEX.xy; if (t < 0.0 || t > 1.0 || id > fx_t.w) { VERTEX = vec3(0.0); } else {
		vec3 a = path(id, t); vec3 b = path(id, max(t - 0.12, 0.0)); vec3 va = (VIEW_MATRIX * vec4(a, 1.0)).xyz; vec3 vb = (VIEW_MATRIX * vec4(b, 1.0)).xyz; float d = h1(id + 0.21 + fx_t.z) * 0.28; float x = clamp((t - d) / 0.72, 0.0, 1.0); float px = -va.z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); float w = max(mix(0.030, 0.018, x) * (0.6 + 0.8 * h1(id + 0.33)), px * 1.3); vec3 dir = va - vb; float L = length(dir); dir = L > 1e-4 ? dir / L : vec3(0.0, 1.0, 0.0); vec3 s = normalize(cross(dir, va) + vec3(1e-5)); VERTEX = va - dir * max(L, w) * (0.5 - 0.5 * UV.y) + s * UV.x * w + dir * w * step(0.0, UV.y);
		al = smoothstep(0.0, 0.05, t) * (1.0 - step(0.999, x)) * (0.7 + 0.3 * sin(now * 23.0 + id * 40.0)); k = h1(id + 0.7); }
}
void fragment() { float e = max(1.0 - abs(UV.x), 0.0); float head = 0.5 + 0.5 * UV.y; float hd = exp(-(UV.x * UV.x * 2.2 + apow((0.94 - head) * 14.0, 2.0)) * 2.4); float br = texture(noise_tex, vec2(k * 7.0 + UV.x * 0.08, head * 0.6 - now * 0.5)).r; float thin = apow(clamp(1.0 - abs(UV.x) * mix(2.6, 1.3, head), 0.0, 1.0), 2.0); float m = thin * apow(head, 2.6) * (0.25 + 1.1 * smoothstep(0.3, 0.8, br)) * 0.7 + hd * 1.2; vec4 _q = SCENE_Q; ALBEDO = mix(fx_c.rgb, vec3(1.0, 0.92, 0.78), hd * 0.6) * m * al * 3.2 * SOFT(0.05) * smoothstep(1.0, 0.8, abs(UV.y)); ALPHA = 1.0; }
