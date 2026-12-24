// Tumbling ash flakes, lit. extra = turbulence. COLOR.a = ember glow while young. variant = cell 0..7
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, specular_disabled;
#include "motes.gdshaderinc"
uniform sampler2D bits_tex : filter_linear_mipmap, repeat_disable; uniform float glow_energy = 5.0;
varying flat vec4 c; varying flat vec2 cell; varying flat float X;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; vec2 q = VERTEX.xy; UV = q;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		vec3 p = glide(P0, V0, t, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y) + (wobble(SEED, t * 0.9 + SEED * 9.0) - wobble(SEED, SEED * 9.0)) * INSTANCE_CUSTOM.z * min(t, 1.0);
		vec3 ax = normalize(h3(SEED) - 0.5 + vec3(0.001)); float a = SEED * 50.0 + t * SPIN; float s = SIZE * mix(1.0, GROW, x) * smoothstep(0.0, 0.05, x) * smoothstep(1.0, 0.7, x);
		vec3 u = normalize(cross(ax, vec3(0.31, 0.9, 0.2))); vec3 w = cross(ax, u); vec3 e = u * cos(a) + ax * sin(a); vec3 wp = p + (e * q.x + w * q.y) * s; VERTEX = (VIEW_MATRIX * vec4(wp, 1.0)).xyz;
		vec3 n = mat3(VIEW_MATRIX) * cross(e, w); NORMAL = n * (n.z < 0.0 ? -1.0 : 1.0); c = COLOR; X = x; float v = mod(INSTANCE_CUSTOM.w, 8.0); cell = vec2(mod(v, 4.0), floor(v * 0.25));
	}
}
void fragment() {
	vec4 b = texture(bits_tex, (cell + clamp(UV * 0.5 + 0.5, 0.01, 0.99)) * 0.25); vec4 _q = SCENE_Q; ALPHA = b.r * SOFT(0.05) * NEARFADE; ALBEDO = c.rgb * (0.55 + 0.7 * b.a); ROUGHNESS = 1.0;
	float edge = smoothstep(1.0, 0.35, b.r * 0.5 + b.a * 0.8 + X * 1.6); EMISSION = fire_ramp(clamp(edge * 1.3 - X * 1.2, 0.0, 1.0)) * edge * c.a * glow_energy * smoothstep(0.6, 0.1, X) + c.rgb * vec3(0.018, 0.020, 0.026);
}
void light() { DIFFUSE_LIGHT += (0.35 + 0.65 * clamp(dot(NORMAL, LIGHT) * 0.5 + 0.5, 0.0, 1.0)) * ATTENUATION / (1.0 + 0.45 * ATTENUATION) * LIGHT_COLOR / PI; }
