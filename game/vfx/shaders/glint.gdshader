// Flash shapes. variant: 0 soft glow, 1 star burst, 2 thin ring, 3 anamorphic streak, 4 radial needles.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "motes.gdshaderinc"
varying flat vec4 c; varying flat vec3 k; varying flat float sz;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; vec2 q = VERTEX.xy; UV = q;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		float s = SIZE * mix(1.0, GROW, 1.0 - apow(1.0 - x, 3.0)); vec3 v = (VIEW_MATRIX * vec4(P0 + V0 * t, 1.0)).xyz; float a = INSTANCE_CUSTOM.w > 2.5 && INSTANCE_CUSTOM.w < 3.5 ? SPIN : SEED * 6.283; vec2 e = vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a)); VERTEX = v + vec3(e * s, 0.0) + normalize(-v) * min(0.25, -v.z * 0.2);
		sz = s; c = vec4(COLOR.rgb, COLOR.a * apow(1.0 - x, 1.7)) * vec4(vec3(1.0), exp(v.z * 0.012)); k = vec3(x, INSTANCE_CUSTOM.w, SEED);
	}
}
void fragment() {
	float d = length(UV); float m = 0.0; float a = atan(UV.y, UV.x);
	if (k.y < 0.5) { m = exp(-d * d * 7.0) * 0.7 + exp(-d * 3.6) * 0.35; }
	else if (k.y < 1.5) { float id = (a / 6.2832 + 0.5) * 23.0; float n = h1(floor(id) + k.z * 50.0); float n2 = h1(floor(id) + k.z * 31.0 + 7.0); float off = (fract(id) - 0.5 - (n2 - 0.5) * 0.6) * d; float sp = exp(-off * off * 900.0) * step(0.45, n) * smoothstep(0.02, 0.10, d) * exp(-d * mix(13.0, 4.2, n * n)); m = exp(-d * 15.0) * 3.0 + exp(-d * 5.0) * 0.22 + sp * 0.9 + apow(abs(cos(a)), 260.0) * exp(-d * 4.2) * 0.7; }
	else if (k.y < 2.5) { float r = 0.86; float w = mix(0.045, 0.010, k.x); float n = texture(noise_tex, vec2(a * 0.15915, k.z)).r; m = exp(-apow((d - r + (n - 0.5) * 0.05) / w, 2.0)) * smoothstep(0.25, 0.80, n) * 1.1 + smoothstep(0.45, r, d) * step(d, r) * 0.05 * n; }
	else if (k.y < 3.5) { m = exp(-abs(UV.y) * 42.0) * exp(-UV.x * UV.x * 5.0) + exp(-abs(UV.y) * 160.0) * exp(-abs(UV.x) * 2.0); }
	else { float id = (a / 6.2832 + 0.5) * 84.0; float n = h1(floor(id) + k.z * 91.0); float w = abs(fract(id) - 0.5) * 2.0; float L = 0.18 + 0.82 * n * n; m = smoothstep(0.75, 0.0, w) * smoothstep(L, L * 0.45, d) * smoothstep(k.x * L * 0.9 - 0.05, k.x * L * 0.9 + 0.12, d) * step(0.55, n) * (1.0 - 0.6 * d); }
	vec4 _q = SCENE_Q; m *= smoothstep(1.0, 0.72, d) * SOFT(0.20 + 0.85 * sz); ALBEDO = c.rgb * m * c.a; ALPHA = 1.0;
}
