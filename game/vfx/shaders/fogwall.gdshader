// Fog gate: a cool grey-white veil hanging in the arch. Two slow layers of fine mist drift at different speeds, the hall and its lights shimmer through, only the rim keeps a breath of gold. Opens around a touch point.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform sampler2D flow_tex : repeat_enable, filter_linear_mipmap; uniform vec4 tint : source_color = vec4(0.74, 0.80, 0.90, 1.0); uniform vec4 deep : source_color = vec4(0.30, 0.36, 0.46, 1.0); uniform vec4 gold : source_color = vec4(1.0, 0.80, 0.50, 1.0); uniform float energy = 1.0; uniform float density = 1.0; uniform vec2 size = vec2(4.0, 5.0); uniform vec4 touch = vec4(0.0, 0.0, -100.0, 0.0); uniform float open = 0.0;
varying vec3 lp; varying vec3 lv;
void vertex() { lp = VERTEX; lv = VERTEX - (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz; }
float mist(vec2 p, float s, vec2 drift, float seed) {   // round soft banks, warped twice, no direction in the grain
	vec2 f = textureLod(flow_tex, p * 0.030 + drift * 0.4 + seed, 3.0).rg - 0.5; vec2 q = p * s + drift + f * 0.05 + seed;
	float a = texture(noise_tex, q).r; float b = texture(noise_tex, q * 2.7 - drift * 1.7 + 0.37).r; float c = texture(noise_tex, q * 6.1 + drift * 2.3 + 0.71).r; return a * 0.62 + b * 0.27 + c * 0.11;
}
void fragment() {
	vec3 v = normalize(lv); vec2 par = v.xy / max(abs(v.z), 0.35); vec2 p0 = lp.xy; float tt = now - touch.z; float td = length(p0 - touch.xy); td += (texture(noise_tex, p0 * 0.16 + vec2(now * 0.03, -now * 0.05)).r - 0.5) * 0.75 * smoothstep(0.0, 0.8, td); float rip = exp(-apow((td - tt * 2.6) * 1.9, 2.0)) * exp(-tt * 1.0) * step(0.0, tt); float hole = smoothstep(0.10, 1.05, td + 1.0 - 1.55 * smoothstep(0.0, 0.5, tt) * exp(-max(tt - 1.6, 0.0) * 1.5) * touch.w);
	vec4 _q = SCENE_Q; float gap = max(VERTEX.z - _q.z / _q.w, 0.0); float hy = clamp(p0.y / size.y + 0.5, 0.0, 1.0); vec2 push = normalize(p0 - touch.xy + 1e-3) * rip * 0.35; float gone = open * 1.25;
	float side = size.x * 0.5 - abs(p0.x); float ragged = texture(noise_tex, vec2(p0.y * 0.11 + now * 0.012, p0.x * 0.05)).r; float em = smoothstep(0.0, 1.1, side + 0.35 - ragged * 0.6) * smoothstep(0.0, 0.9, size.y * 0.5 - p0.y);
	float n1 = mist(p0 + push, 0.085, vec2(now * 0.0045, -now * 0.0070), 0.0); float n2 = mist(p0 + par * 0.55 + push, 0.140, vec2(-now * 0.0085, -now * 0.0125), 0.43);
	float d1 = smoothstep(0.24, 0.80, n1); float d2 = smoothstep(0.24, 0.80, n2); float low = exp(-hy * 7.0);   // thicker where it touches the floor
	float a = (0.42 + 0.16 * d1 + 0.12 * d2 + 0.20 * low) * density * em * hole * smoothstep(gone - 0.25, gone, (n1 + n2) * 0.62 + 0.02) * smoothstep(0.0, 0.9, gap + 0.12); a = clamp(a, 0.0, 0.82);
	float lum = 0.16 + 0.30 * d1 * (0.45 + 0.55 * d2) + 0.12 * d2 + 0.10 * low; vec3 col = mix(deep.rgb, tint.rgb, clamp(lum * 1.7, 0.0, 1.0)) * lum * 1.55;
	float brim = (1.0 - smoothstep(0.0, 1.5, side)) + 0.5 * (1.0 - smoothstep(0.0, 2.4, size.y * 0.5 - p0.y)); col += gold.rgb * vec3(1.0, 0.88, 0.70) * brim * 0.13 * (0.4 + d2); col += tint.rgb * rip * 0.45;
	vec3 acc = col * a; float al = a;
	float rim = exp(-apow((hole - 0.5) * 5.0, 2.0)) * touch.w * exp(-max(tt, 0.0) * 0.8) * step(0.0, tt); acc += gold.rgb * vec3(1.0, 0.86, 0.62) * rim * 0.45 * em * (1.0 - open); al = max(al, rim * 0.25 * em * (1.0 - open)); ALBEDO = acc * energy * NEARFADE; ALPHA = al * NEARFADE;
}
