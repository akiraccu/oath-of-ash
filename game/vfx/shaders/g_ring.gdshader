// Shock front: refracting ring with a thin hot rim. fx_p = (radius m, energy, refraction, front width m)
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;
#include "ground.gdshaderinc"
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear;
void fragment() {
	GROUND(l, up) float x = clamp((now - fx_t.x) / fx_t.y, 0.0, 1.0); if (now < fx_t.x) { discard; }
	float R = fx_p.x; float r = length(rel.xz); float front = fx_t.w > 0.5 ? 0.8 + R * x : R * (1.0 - apow(1.0 - x, 2.6)); vec2 dir = normalize(rel.xz + vec2(1e-4)); float n = texture(noise_tex, dir * 0.35 + fx_t.z + r * 0.05).r; float n2 = texture(noise_tex, rel.xz * 0.22 + fx_t.z).g;
	front *= fx_t.w > 0.5 ? 0.985 + 0.03 * n : 0.93 + 0.14 * n; float d = (r - front) / (fx_p.w * mix(0.6, 1.5, x)); float fade = apow(1.0 - x, 1.4) * up * smoothstep(0.5, 0.2, abs(l.y)); float wave = exp(-d * d * 1.6); float slope = -d * wave * 2.0;
	vec3 cv = mat3(VIEW_MATRIX) * vec3(dir.x, 0.0, dir.y); vec2 off = cv.xy * vec2(1.0, -1.0) * slope * fx_p.z * fade / max(1.0, -vpos.z * 0.22); float ra = clamp(wave * fade * 1.6, 0.0, 1.0); vec3 bg = textureLod(screen_tex, SCREEN_UV + off, 0.0).rgb;
	float rim = exp(-abs(d - 0.12) * 5.5) * (0.35 + 1.0 * n2) + exp(-max(-d, 0.0) * 0.8) * step(d, 0.0) * 0.10 * n2; vec3 glow = fx_c.rgb * rim * fx_p.y * fade * fade * mix(smoothstep(0.0, 0.30, x) * smoothstep(0.25, 0.75, n), 1.0, step(0.5, fx_t.w)); float dk = 0.0;
	if (fx_t.w > 0.5) {   // the floor behind a fire ring: scorched, embers still breathing in the joints; warm light ahead of the front
		float b = front - r; float late = up * smoothstep(1.0, 0.7, x); float wake = smoothstep(-0.05, 0.25, b) * exp(-max(b, 0.0) * 0.55) * late; float c = texture(noise_tex, rel.xz * 0.75 + fx_t.z).g; float c2 = texture(noise_tex, rel.xz * 0.35 - vec2(now * 0.03, 0.0)).r; float hot = smoothstep(0.45, 0.95, c * 0.7 + c2 * 0.5) * exp(-max(b, 0.0) * 1.3);
		glow += fire_ramp(clamp(hot * 0.9, 0.0, 0.8)) * hot * 1.6 * wake + vec3(1.0, 0.30, 0.06) * exp(-abs(b) * 1.4) * (0.4 + n2) * late * dot(bg, vec3(0.33)) * 3.0; dk = clamp(wake * (0.35 + 0.65 * c2) * 0.75, 0.0, 0.8);
	}
	ALBEDO = bg * ra * (1.0 - dk) + glow; ALPHA = 1.0 - (1.0 - ra) * (1.0 - dk);
}
