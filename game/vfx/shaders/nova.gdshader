// Pulse sphere: pressure front with fire crawling over it, brightest where it cuts the world.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
instance uniform vec4 fx_t = vec4(0.0, 0.6, 0.0, 0.0); instance uniform vec4 fx_c : source_color = vec4(1.0, 0.45, 0.12, 1.0); instance uniform vec4 fx_p = vec4(5.0, 3.0, 0.0, 0.0);
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear; uniform sampler3D vol : repeat_enable, filter_linear; varying vec3 np;
void vertex() { float x = clamp((now - fx_t.x) / fx_t.y, 0.0, 1.0); float r = fx_p.x * (1.0 - apow(1.0 - x, 2.4)); np = VERTEX; float n = texture(vol, VERTEX * 0.42 + vec3(0.0, now * 0.12, fx_t.z)).r; VERTEX *= max(r, 0.02) * (0.95 + 0.1 * n); }
void fragment() {
	float x = clamp((now - fx_t.x) / fx_t.y, 0.0, 1.0); if (now < fx_t.x) { discard; } vec3 nn = normalize(NORMAL); float f = 1.0 - abs(dot(nn, normalize(VIEW))); vec4 _q = SCENE_Q; float gap = VERTEX.z - _q.z / _q.w;
	vec3 u = normalize(np); float n = texture(vol, u * 0.62 + vec3(0.0, -now * 0.30, fx_t.z)).r; float m = texture(vol, u * 1.7 + vec3(n * 0.25, -now * 0.55 + n * 0.2, fx_t.z)).r; float m2 = texture(noise_tex, u.xz * 1.3 + vec2(u.y * 1.7 + fx_t.z, u.y * 0.8 - now * 0.7) + (n - 0.5) * 0.3).r; float den = n * 0.42 + m * 0.36 + m2 * 0.34;
	float thr = mix(0.30, 0.78, sqrt(x)); float w = smoothstep(thr, thr + 0.26, den); float vein = smoothstep(thr + 0.02, thr + 0.07, den) * smoothstep(thr + 0.16, thr + 0.07, den); float k = (1.0 - x) * NEARFADE * clamp(gap / 0.45, 0.0, 1.0) * mix(1.0, 0.55, smoothstep(0.2, 0.95, u.y)); float body = mix(0.30, 1.0, apow(f, 1.4)) * smoothstep(1.0, 0.86, f);   // the silhouette itself stays soft
	float h = clamp(w * (0.42 + 0.40 * f) + vein * 0.22, 0.0, 0.90); vec3 e = mix(fire_ramp(h), fx_c.rgb * h, 0.20) * h * body * fx_p.y * k * 1.15; float ra = clamp(apow(f, 1.6) * smoothstep(1.0, 0.8, f) * k * 1.2, 0.0, 1.0); float so = w * 0.35 * k * body; vec3 bg = textureLod(screen_tex, SCREEN_UV + nn.xy * vec2(-1.0, 1.0) * 0.030 * ra * k, 0.0).rgb; ALBEDO = bg * ra * (1.0 - so) + e; ALPHA = 1.0 - (1.0 - ra) * (1.0 - so);
}
