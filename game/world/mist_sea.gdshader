shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://world/haze.gdshaderinc"
// Banks of mist under the rampart. up = 0: a drifting sheet seen from above; up = 1: the far bank that carries the hills out of the haze, its crest torn by the wind.
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform float k = 0.0;       // 0 = not seen from here (mist_sea.gd)
uniform float up = 0.0;
uniform float seed = 0.0;
uniform float dens = 0.5;
uniform float tone = 1.0;
uniform vec2 wind = vec2(0.6, 0.25);
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 v = wp - CAMERA_POSITION_WORLD; float L = length(v); vec3 d = v / L; float ang = acos(clamp(dot(d, normalize(sun_dir)), -1.0, 1.0)); vec3 hz = haze(vec3(d.x, 0.0, d.z), ang);
	float a; float light;
	if (up < 0.5) {
		vec2 p = wp.xz + wind * TIME; float n1 = texture(noise, p * 0.0052 + seed).r; float n2 = texture(noise, p * 0.0131 - seed + n1 * 0.10).g; float n3 = texture(noise, p * 0.037 + seed * 2.0 + n2 * 0.06).b; float n = n1 * 0.52 + n2 * 0.33 + n3 * 0.15;
		a = smoothstep(0.40, 0.68, n) * dens * smoothstep(12.0, 34.0, L) * smoothstep(250.0, 120.0, L); light = mix(0.80, 1.22, smoothstep(0.45, 0.70, n));
		a *= smoothstep(0.0, 0.05, abs(d.y)); // never a line where a sheet is seen edge on
	} else {
		float az = atan(v.z, v.x); float e = v.y / L; vec2 q = vec2(az * 1.9 + TIME * 0.0011 + seed, e * 2.4 + seed); float n = texture(noise, q * vec2(0.55, 0.5)).r * 0.6 + texture(noise, q * vec2(1.6, 1.3) + 0.3).g * 0.28 + texture(noise, q * vec2(4.2, 3.1)).b * 0.12;
		float crest = 0.012 + (n - 0.5) * 0.30; a = smoothstep(crest + 0.085, crest - 0.075, e) * dens; light = mix(1.10, 0.92, smoothstep(-0.10, 0.10, e)) * mix(0.90, 1.10, n);
	}
	float z = textureLod(depth_tex, SCREEN_UV, 0.0).r; vec4 q2 = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0); float behind = -q2.z / q2.w + VERTEX.z; a *= smoothstep(0.0, up < 0.5 ? 7.0 : 25.0, behind);
	ALBEDO = hz * light * tone * sky_e; ALPHA = clamp(a * k, 0.0, 1.0);
}
