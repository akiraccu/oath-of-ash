// Overlay for whole characters: hit flash, rim light, emissive ember fissures (mask or procedural), heat shimmer. Drawn only while something is active.
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_back, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform vec4 flash_c : source_color = vec4(1.0, 0.35, 0.2, 0.0);
uniform vec4 rim_c : source_color = vec4(1.0, 0.5, 0.2, 0.0); uniform float rim_pow = 4.6;
uniform sampler2D mask_tex : source_color, filter_linear_mipmap, repeat_enable, hint_default_black; uniform float has_mask = 0.0;
uniform vec4 glow_c : source_color = vec4(1.0, 0.42, 0.12, 1.0); uniform float glow = 0.0; uniform float pulse = 0.35;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float f = 1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0); vec3 e = flash_c.rgb * vec3(1.0, 0.86, 0.74) * flash_c.a * (0.010 + 0.60 * apow(f, 2.8)) + rim_c.rgb * rim_c.a * apow(f, rim_pow) * (0.45 + 1.1 * texture(noise_tex, vec2(wp.x + wp.z, wp.y * 0.6 - now * 0.35) * 0.5).r);
	if (glow > 0.001) {
		float m; float n = texture(noise_tex, UV * 2.3 + vec2(0.0, -now * 0.045)).r; float n2 = texture(noise_tex, UV * 5.1 + vec2(now * 0.03, -now * 0.07)).b;
		if (has_mask > 0.5) { vec3 k = texture(mask_tex, UV).rgb; m = max(k.r, max(k.g, k.b)); } else { float v = texture(noise_tex, UV * 1.7 + (n - 0.5) * 0.06).g; float w = texture(noise_tex, UV * 0.6 + 0.37).r; m = smoothstep(0.86, 0.99, v) * smoothstep(0.35, 0.65, w); }
		float beat = 1.0 + pulse * (sin(now * 2.1 + n * 5.0) * 0.6 + sin(now * 5.3 + wp.y * 1.5) * 0.25); float crawl = smoothstep(0.15, 0.75, n * 0.7 + n2 * 0.55 + (glow - 1.0) * 0.12); float x = clamp(m * (0.35 + 0.9 * crawl) * min(0.55 + glow * 0.22, 1.3), 0.0, 1.0);
		vec3 hue = glow_c.rgb / max(max(glow_c.r, glow_c.g), max(glow_c.b, 0.001)); vec3 col = mix(fire_ramp(x), hue * x * 1.4, 0.35); e += col * m * crawl * glow * beat * 1.5 + hue * vec3(1.0, 0.45, 0.25) * apow(f, 3.5) * glow * 0.035;
	}
	ALBEDO = e; ALPHA = 1.0;
}
