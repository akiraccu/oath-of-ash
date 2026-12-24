// Molten light inside fractured ground. fx_p = (energy, grow time, hold, telegraph 0..1). kind: 0/1 texture variant.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;
#include "ground.gdshaderinc"
uniform sampler2D crack0 : filter_linear_mipmap_anisotropic, repeat_disable; uniform sampler2D crack1 : filter_linear_mipmap_anisotropic, repeat_disable;
void fragment() {
	GROUND(l, up) float t = now - fx_t.x; if (t < 0.0 || t > fx_t.y) { discard; }
	vec2 uv = l.xz + 0.5; vec2 dx = dFdx(uv); vec2 dy = dFdy(uv); float jump = max(length(dx), length(dy)); if (jump > 0.08) { dx = vec2(0.002); dy = vec2(0.002); } vec4 c = fx_t.w < 0.5 ? textureGrad(crack0, uv, dx, dy) : textureGrad(crack1, uv, dx, dy);
	float g = clamp(t / fx_p.y, 0.0, 1.0); g = 1.0 - (1.0 - g) * (1.0 - g); float open = smoothstep(c.g - 0.02, c.g + 0.10, g * 1.12); float front = exp(-abs(c.g - g * 1.12) * 16.0) * (1.0 - g);
	float cool = clamp((t - fx_p.z) / max(fx_t.y - fx_p.z, 0.01), 0.0, 1.0); float n = texture(noise_tex, rel.xz * 0.45 + vec2(now * 0.05, -now * 0.035) + fx_t.z).r; float n2 = texture(noise_tex, rel.xz * 1.3 - vec2(now * 0.07, 0.0)).g; float heat = clamp((1.0 - cool) * 1.25 - c.g * cool * 1.2 - (n - 0.4) * cool * 1.1, 0.0, 1.0);
	float tele = mix(1.0, 0.55 + 0.45 * sin(now * 5.0 + n * 6.0), fx_p.w); float patch_ = smoothstep(0.30, 0.62, n * 0.75 + n2 * 0.35 - c.g * 0.12); float core = c.r * (0.30 + 0.70 * c.b) * (0.45 + 0.8 * n2) * mix(1.0, 0.30, smoothstep(0.05, 0.75, c.g)) * mix(0.10, 1.0, patch_); vec3 col = mix(fire_ramp(clamp(core * heat * 1.30, 0.0, 0.92)), fx_c.rgb * core, fx_c.a); float side = smoothstep(0.5, 0.25, abs(l.y)) * mix(0.35, 1.0, up);
	float shine = exp(-dot(l.xz, l.xz) * 9.0) * smoothstep(0.5, 0.36, length(l.xz)); vec3 e = (col * core * heat + vec3(0.85, 0.16, 0.022) * (c.a * 0.16 * mix(0.3, 1.0, patch_) + shine * 0.045) * heat * heat * (0.4 + n + 0.5 * n2)) * open * tele + vec3(1.1, 0.36, 0.06) * front * c.r * 0.8; ALBEDO = e * fx_p.x * side * exp(vpos.z * 0.01); ALPHA = clamp(dot(ALBEDO, vec3(0.75, 0.35, 0.1)) * 0.85, 0.0, 0.85);   // covers the blue stone a little: orange stays orange
}
