shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;
// Ember handwriting projected on the ground inside a box (follows every bump of the terrain).
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform float seed = 0.0;
float hash(float n) { return fract(sin(n * 91.345 + seed * 57.0) * 47453.5453); }
float seg(vec2 p, vec2 a, vec2 b) { vec2 q = p - a; vec2 d = b - a; return length(q - d * clamp(dot(q, d) / max(dot(d, d), 1e-5), 0.0, 1.0)); }
void fragment() {
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	vec3 w = (INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz;
	vec3 o = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
	if (abs(o.x) > 0.74 || abs(o.y) > 0.24 || abs(o.z) > 0.39) { discard; }
	vec2 p = o.xz;
	p += (texture(noise, p * 0.9 + seed).rg - 0.5) * 0.035;
	float d = 9.0;
	for (int r = 0; r < 3; r++) {
		float y = -0.23 + float(r) * 0.21;
		float n = 6.0 - float(r == 2 ? 2 : 0);
		float cx = floor((p.x + 0.66) / 0.20);
		if (abs(p.y - y) > 0.13) { continue; }
		for (int k = -1; k <= 1; k++) {
			float i = cx + float(k);
			if (i < 0.0 || i > n) { continue; }
			float s = i + float(r) * 13.0;
			vec2 c = vec2(-0.56 + i * 0.20, y);
			vec2 q = p - c;
			// a stem and two or three strokes, like broken runes
			d = min(d, seg(q, vec2(-0.03, -0.075), vec2(-0.03 + 0.03 * hash(s), 0.075)));
			d = min(d, seg(q, vec2(-0.03, mix(-0.07, 0.04, hash(s + 1.0))), vec2(0.055, mix(-0.06, 0.07, hash(s + 2.0)))));
			if (hash(s + 3.0) > 0.35) { d = min(d, seg(q, vec2(0.055, mix(-0.07, 0.0, hash(s + 4.0))), vec2(-0.01, mix(0.0, 0.075, hash(s + 5.0))))); }
			if (hash(s + 6.0) > 0.6) { d = min(d, seg(q, vec2(0.05, -0.07), vec2(0.05, 0.05))); }
		}
	}
	float br = texture(noise, p * 1.7 + vec2(seed, TIME * 0.04)).r;
	float line = smoothstep(0.013, 0.004, d) * (0.45 + 1.1 * br);
	float glow = exp(-d * 26.0) * 0.30 * (0.7 + 0.6 * br);
	float pulse = 0.80 + 0.20 * sin(TIME * 1.6 + seed * 20.0);
	float edge = smoothstep(0.74, 0.6, abs(o.x)) * smoothstep(0.39, 0.30, abs(o.z));
	ALBEDO = (vec3(1.0, 0.62, 0.26) * line * 2.6 + vec3(1.0, 0.30, 0.06) * glow) * pulse * edge;
}
