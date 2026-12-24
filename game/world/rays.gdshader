shader_type spatial;
render_mode unshaded, blend_add, depth_test_disabled, depth_draw_never, cull_disabled, fog_disabled, shadows_disabled;
#include "res://world/haze.gdshaderinc"
// Light shafts of the eclipse: one triangle over the picture, every pixel looks along the line to the disc and counts how much of the corona is not covered by something solid.
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform float power = 1.0;
uniform float reach = 0.62;     // longest shaft, share of the picture height
uniform float sun_r = 0.062;
uniform int steps = 20;
uniform float frame = 0.0;      // from air.gd: the noise walks, FSR 2 averages it away
uniform float air = 34.0;       // metres of air that fill a shaft: figures close to the lens stay clear of it
uniform float on_sky = 0.10;    // the sky picture has its own shafts
varying flat vec3 sc;           // place of the disc on the picture, z = visible
varying flat float asp;
varying flat float px;          // radius of the disc on the picture
void vertex() {
	POSITION = vec4(VERTEX.xy * 2.0, 1.0, 1.0);
	vec4 c = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(normalize(sun_dir) * 100.0, 1.0) - vec4((VIEW_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz, 0.0));
	vec2 n = c.xy / max(c.w, 0.001); sc = vec3(n * 0.5 + 0.5, step(0.001, c.w) * smoothstep(1.75, 1.0, max(abs(n.x), abs(n.y))));
	asp = VIEWPORT_SIZE.x / VIEWPORT_SIZE.y; px = sun_r * abs(PROJECTION_MATRIX[1][1]) * 0.5;
}
void fragment() {
	if (sc.z < 0.004 || power < 0.004) { discard; }
	vec2 a = vec2(asp, 1.0); vec2 to = (sc.xy - SCREEN_UV) * a; float L = length(to); vec2 dir = to / max(L, 1e-4);
	float len = min(L, reach); float jit = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))) + frame * 0.61803399);
	float s = 0.0; float w = 0.0;
	for (int i = 0; i < steps; i++) {
		float k = (float(i) + jit) / float(steps); vec2 q = SCREEN_UV + dir * len * k / a; float d = distance(q * a, sc.xy * a);
		float src = exp(-d * 5.5) + 1.1 * exp(-d * d / (px * px * 5.0)); float weight = 1.0 - 0.75 * k;
		if (q.x > 0.0 && q.x < 1.0 && q.y > 0.0 && q.y < 1.0) { s += step(textureLod(depth_tex, q, 0.0).r, 1e-7) * src * weight; }
		w += weight;
	}
	float z = textureLod(depth_tex, SCREEN_UV, 0.0).r; vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0); float dist = length(v.xyz) / max(abs(v.w), 1e-9);
	s *= z <= 1e-7 ? on_sky : 1.0 - exp(-max(dist - 3.0, 0.0) / air);
	s = s / w * exp(-L * 1.9) * smoothstep(px * 1.02, px * 2.6, L);
	vec3 c = mix(mix(cold_c, corona_c, exp(-L * 4.0)), vec3(1.0, 0.27, 0.06), burn);
	ALBEDO = c * s * power * corona * sc.z;
}
