// Fissure racing along the box's Z axis: glowing telegraph first, white-hot at eruption, then cooling to dark stone. The fracture follows Voronoi plate borders:
// wide next to the main path, thinning out sideways. fx_p = (energy, sweep time, length m, width m), fx_t.w = time of eruption after birth
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;
#include "ground.gdshaderinc"
vec2 h2(vec2 p) { p = vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3))); return fract(sin(p) * 43758.5453); }
float border(vec2 p) { // distance to the nearest plate border
	vec2 n = floor(p); vec2 f = p - n; vec2 mr = vec2(0.0); float md = 9.0; vec2 mg = vec2(0.0);
	for (int j = -1; j <= 1; j++) { for (int i = -1; i <= 1; i++) { vec2 g = vec2(float(i), float(j)); vec2 r = g + h2(n + g) * 0.86 - f; float d = dot(r, r); if (d < md) { md = d; mr = r; mg = g; } } }
	md = 9.0; for (int j = -2; j <= 2; j++) { for (int i = -2; i <= 2; i++) { vec2 g = mg + vec2(float(i), float(j)); vec2 r = g + h2(n + g) * 0.86 - f; vec2 e = r - mr; if (dot(e, e) > 0.0001) { md = min(md, dot(0.5 * (mr + r), normalize(e))); } } }
	return md;
}
void fragment() {
	GROUND(l, up) float t = now - fx_t.x; if (t < 0.0 || t > fx_t.y) { discard; }
	float z = l.z + 0.5; float m = z * fx_p.z; float x = l.x * fx_p.w; float s = fx_t.z * 17.0; float path = (texture(noise_tex, vec2(m * 0.05 + s, s)).r - 0.5) * 1.0; float ax = abs(x - path); vec3 nz = texture(noise_tex, rel.xz * 0.45 + s).rgb;
	float bd = border(vec2(x / 0.36, m / 0.62) + s * 3.0 + (nz.rg - 0.5) * 0.45) * 0.42; float te = fx_t.w + z * fx_p.y * 0.6; float er = t - te; float open = smoothstep(0.0, 0.12, er);
	float end = smoothstep(0.0, 0.05, z) * smoothstep(1.0, 0.86, z); float reach = clamp(t / fx_p.y, 0.0, 1.0); float here = smoothstep(z + ax * 0.12 - 0.01, z + ax * 0.12 + 0.03, reach); float spread = mix(0.34, 0.62, open) * (0.45 + 1.1 * nz.r); float w = mix(0.022, 0.050, open) * (1.0 - smoothstep(0.0, spread, ax)) * (0.55 + nz.b) * end;
	float core = w > 0.001 ? smoothstep(w, w * 0.30, bd) : 0.0; float burst = er > 0.0 ? exp(-er * 1.5) : 0.0; float pre = er < 0.0 ? smoothstep(-0.9, 0.0, er) * 0.42 + 0.16 : 0.0; float heat = max(pre, burst) * end * here; float side = exp(-ax * mix(5.0, 3.0, open));
	float glow = exp(-ax * 4.2) * 0.10 + exp(-bd * 22.0) * exp(-ax * 4.0) * 0.22; float n = texture(noise_tex, rel.xz * 0.9 + now * 0.06).r; vec3 e = fire_ramp(clamp(heat * (0.50 + n) * (0.30 + 0.85 * side), 0.0, 0.92)) * core * heat + vec3(0.95, 0.20, 0.03) * glow * heat * (0.3 + n);
	ALBEDO = e * fx_p.x * mix(0.3, 1.0, up) * smoothstep(0.5, 0.25, abs(l.y)); ALPHA = max(clamp(core * here * end * 0.85 * smoothstep(fx_t.y, fx_t.y - 1.5, t), 0.0, 1.0) * up, clamp(dot(ALBEDO, vec3(0.75, 0.35, 0.1)) * 0.85, 0.0, 0.85));
}
