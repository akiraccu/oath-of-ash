// Velocity stretched sparks / droplets. extra = floor height (<-9000 none).
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "motes.gdshaderinc"
uniform float opaque = 0.0;      // 0 additive hot metal, 1 dark liquid
uniform float restitution = 0.42;
varying flat vec4 c; varying flat float fd;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; UV = VERTEX.xy;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		vec3 a = bounce(P0, V0, t, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, INSTANCE_CUSTOM.z, restitution);
		vec3 b = bounce(P0, V0, max(t - SPIN * (1.0 - 0.6 * x), 0.0), INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, INSTANCE_CUSTOM.z, restitution);
		vec3 va = (VIEW_MATRIX * vec4(a, 1.0)).xyz; vec3 vb = (VIEW_MATRIX * vec4(b, 1.0)).xyz; float px = -va.z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y);
		float w0 = SIZE * mix(1.0, GROW, x) * (1.0 - 0.7 * opaque * x); float wm = px * 1.35; float w = max(w0, wm);   // at least 2.7 px wide: thinner streaks break up into dots without MSAA
		 vec3 d = va - vb; float L = length(d); float near = max(-va.z, 0.05); w = min(w, max(near * 0.0030, wm)); d = L > 1e-4 ? d / L : vec3(0.0, 1.0, 0.0); L = clamp(L, w * 1.5, max(near * 0.16, w * 1.5)); vec3 s = normalize(cross(d, va) + vec3(1e-5)) * w;
		VERTEX = va - d * L * (0.5 - 0.5 * UV.y) + s * UV.x + d * w * step(0.0, UV.y);
		float fl = mix(0.75 + 0.25 * sin(now * 61.0 + SEED * 90.0), 1.0, opaque); float hot = smoothstep(0.24, 0.0, x);
		vec4 o; o.rgb = mix(COLOR.rgb * mix(1.0, 0.22, x) * vec3(1.0, mix(1.0, 0.55, x), mix(1.0, 0.3, x)), vec3(1.0, 0.76, 0.44) * max(max(COLOR.r, COLOR.g), COLOR.b), hot * 0.60) * fl;
		if (opaque > 0.5) { o.rgb = COLOR.rgb; }
		o.a = COLOR.a * smoothstep(1.0, 0.7, x) * clamp(w0 / w, 0.12, 1.0) * smoothstep(0.35, 1.3, near); fd = exp(va.z * 0.012); c = o;
	}
}
void fragment() {
	vec4 _q = SCENE_Q; float e = max(1.0 - UV.x * UV.x, 0.0); float head = 0.5 + 0.5 * UV.y; float m = e * e * smoothstep(0.0, 0.85, head) * smoothstep(1.0, 0.55, UV.y) * SOFT(0.06);
	if (opaque > 0.5) { float a = clamp(m * 2.2, 0.0, 1.0) * c.a; ALBEDO = c.rgb * a * fd; ALPHA = a; }
	else { ALBEDO = c.rgb * c.a * m * (0.35 + 0.9 * head * head) * fd; ALPHA = 0.0; }
}
