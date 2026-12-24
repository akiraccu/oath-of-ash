// Six-way lit smoke flipbook (own fluid simulation). COLOR = tint, opacity. extra = heat (emissive fire inside). variant = first frame + 100 * last frame.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, specular_disabled, ambient_light_disabled;
#include "motes.gdshaderinc"
uniform sampler2D map_a : filter_linear_mipmap, repeat_disable; uniform sampler2D map_b : filter_linear_mipmap, repeat_disable;
uniform vec3 ambient : source_color = vec3(0.05, 0.06, 0.085); uniform float heat_energy = 5.0; uniform float scatter = 1.35; uniform float dusty = 0.0;
varying flat vec4 tint; varying flat vec4 k; varying flat vec2 rot; varying vec4 fuv; varying flat float fr;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; UV = VERTEX.xy;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		vec3 p = glide(P0, V0, t, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y); float s = SIZE * mix(1.0, GROW, 1.0 - apow(1.0 - x, 2.2)); float a = (SEED - 0.5) * 2.4 * step(0.001, abs(SPIN)) + SPIN * t; rot = vec2(cos(a), sin(a)); float fx = SEED * 91.0; fx = fract(fx) > 0.5 ? -1.0 : 1.0;
		vec2 q = vec2(rot.x * UV.x - rot.y * UV.y, rot.y * UV.x + rot.x * UV.y) * s; vec3 v = (VIEW_MATRIX * vec4(p, 1.0)).xyz; VERTEX = v + vec3(q, 0.0); NORMAL = vec3(0.0, 0.0, 1.0);
		float f0 = mod(INSTANCE_CUSTOM.w, 100.0); float f1 = floor(INSTANCE_CUSTOM.w * 0.01); float f = mix(f0, f1, 1.0 - apow(1.0 - x, 1.35)); float i = floor(f); fr = f - i; float j = min(i + 1.0, 63.0); vec2 u = vec2(UV.x * fx, -UV.y) * 0.5 + 0.5;
		fuv.xy = (vec2(mod(i, 8.0), floor(i * 0.125)) + clamp(u, 0.004, 0.996)) * 0.125; fuv.zw = (vec2(mod(j, 8.0), floor(j * 0.125)) + clamp(u, 0.004, 0.996)) * 0.125;
		tint = vec4(COLOR.rgb, COLOR.a * smoothstep(0.0, 0.035, x) * smoothstep(1.0, 0.35, x)); k = vec4(x, INSTANCE_CUSTOM.z * exp(-x * 4.5), fx, SEED);
	}
}
varying vec3 LA; varying vec3 LB;
void fragment() {
	vec4 a = mix(texture(map_a, fuv.xy), texture(map_a, fuv.zw), fr); if (a.a <= k.x * 0.147 + 0.004) { discard; }   // empty corner of the sprite: no lighting
	vec4 b = mix(texture(map_b, fuv.xy), texture(map_b, fuv.zw), fr); if (k.z < 0.0) { a.rg = a.gr; }
	float n = texture(noise_tex, UV * 0.33 + vec2(k.w * 7.0, k.w * 3.0 - now * 0.04)).r; float n2 = texture(noise_tex, UV * 0.85 + vec2(k.w * 3.0, k.w * 11.0)).r; float er = k.x * mix(0.42, 0.62, dusty) * (0.25 + 0.7 * n + 0.6 * n2); float al = clamp((a.a - er) / max(1.0 - er, 0.2), 0.0, 1.0); al = mix(al, al * al * (1.35 - 0.35 * al), 0.35 + 0.20 * dusty); al *= mix(1.0, 1.0 - 0.65 * smoothstep(0.35, 1.0, length(UV)), dusty);
	if (al < 0.004) { discard; }
	vec4 _q = SCENE_Q; al *= tint.a * SOFT(0.55) * NEARFADE; if (al < 0.003) { discard; } LA = a.rgb; LB = b.rgb; ALBEDO = tint.rgb; ALPHA = al;
	float amb = dot(vec2(a.b * 0.6 + b.r * 0.12, b.b * 0.28), vec2(1.0)); float h = clamp(b.a * 1.35 - (1.0 - clamp(k.y, 0.0, 1.0)) * 0.55, 0.0, 1.0);
	EMISSION = tint.rgb * ambient * amb * 1.6 + fire_ramp(h) * h * k.y * heat_energy;
}
void light() {
	vec3 l = LIGHT; l.xy = vec2(rot.x * l.x + rot.y * l.y, -rot.y * l.x + rot.x * l.y); vec3 w = l * l; float L = (l.x > 0.0 ? LA.r : LA.g) * w.x + (l.y > 0.0 ? LA.b : LB.r) * w.y + (l.z > 0.0 ? LB.b : LB.g) * w.z; L = mix(L, 0.20 + 0.45 * L, dusty * 0.75);
	vec3 lc = LIGHT_COLOR; lc.g = max(lc.g, lc.r * 0.49); lc = mix(lc, vec3(dot(lc, vec3(0.30, 0.59, 0.11))), 0.22);   // smoke scatters: warm light turns amber, not pink
	DIFFUSE_LIGHT += L * scatter * ATTENUATION / (1.0 + 0.45 * ATTENUATION) * lc / PI;   // a light inside the cloud must not burn a white dot into it
}
