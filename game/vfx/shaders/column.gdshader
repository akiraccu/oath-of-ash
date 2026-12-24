// Rising light (open cylinder). fx_p = (energy, scroll, streak scale, mode 0 streaks / 1 wisps)
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
instance uniform vec4 fx_t = vec4(0.0, 0.0, 0.0, 0.0); instance uniform vec4 fx_c : source_color = vec4(1.0, 0.7, 0.35, 1.0); instance uniform vec4 fx_p = vec4(1.0, 1.0, 1.0, 0.0);
void fragment() {
	float x = fx_t.y > 0.0 ? clamp((now - fx_t.x) / fx_t.y, 0.0, 1.0) : 0.3; float env = fx_t.y > 0.0 ? smoothstep(0.0, 0.12, x) * smoothstep(1.0, 0.45, x) : 1.0; float v = UV.y; float f = abs(dot(normalize(NORMAL), normalize(VIEW))); float s = texture(noise_tex, vec2(UV.x * 2.0 * fx_p.z + fx_t.z, v * 0.18 - now * 0.42 * fx_p.y)).a; float s2 = texture(noise_tex, vec2(UV.x * 5.0 * fx_p.z, v * 0.30 - now * 0.75 * fx_p.y)).a; float w = texture(noise_tex, vec2(UV.x * 1.0 + sin(v * 3.0 + now * 0.7) * 0.05 + fx_t.z, v * 0.35 - now * 0.16 * fx_p.y)).r; float a = mix(apow(s, 2.2) * 0.75 + apow(s * s2, 1.6) * 1.1, smoothstep(0.25, 0.85, w) * (0.35 + 0.5 * s), fx_p.w); a *= 0.35 + 0.9 * smoothstep(0.25, 0.7, w); float top = 0.45 + 0.55 * texture(noise_tex, vec2(UV.x * 3.0 + fx_t.z * 3.0, now * 0.05)).r + 0.12 * s; float rise = fx_t.y > 0.0 ? smoothstep(v - 0.25, v + 0.05, x * 5.0) : 1.0;
	vec4 _q = SCENE_Q; float m = a * (FRONT_FACING ? 0.30 : 1.0) * apow(clamp(1.0 - v / top, 0.0, 1.0), 1.7) * smoothstep(0.0, 0.16 + 0.10 * s, v) * apow(f, 1.2) * rise * env * SOFT(0.3) * NEARFADE; ALBEDO = mix(fx_c.rgb, vec3(1.0, 0.94, 0.82), clamp(m * 0.8, 0.0, 0.7)) * m * fx_p.x; ALPHA = 1.0;
}
