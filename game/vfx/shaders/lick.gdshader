// Detached flame tongues (16 frame burn-out, 8 variants). COLOR = tint, energy. extra = how much the sprite follows its velocity.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "motes.gdshaderinc"
uniform sampler2D map_a : filter_linear_mipmap, repeat_disable; uniform float cover = 0.45;
varying flat vec4 c; varying vec4 fuv; varying flat float fr; varying flat float X;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; UV = VERTEX.xy;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		vec3 p = glide(P0, V0, t, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y); vec3 q = glide(P0, V0, t + 0.02, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y); float s = SIZE * mix(0.62, GROW, 1.0 - (1.0 - x) * (1.0 - x));
		vec3 v = (VIEW_MATRIX * vec4(p, 1.0)).xyz; vec3 vel = (mat3(VIEW_MATRIX) * (q - p)) / 0.02; vec3 up = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0); vec2 d = up.xy + vel.xy * INSTANCE_CUSTOM.z; float dl = length(d); d = dl > 0.001 ? d / dl : vec2(0.0, 1.0);
		float a = (SEED - 0.5) * SPIN; d = vec2(d.x * cos(a) - d.y * sin(a), d.x * sin(a) + d.y * cos(a)); float st = 1.0 + clamp(length(vel) * 0.07 * INSTANCE_CUSTOM.z * 4.0, 0.0, 0.9); vec2 e = vec2(d.y, -d.x);
		float f = apow(x, 0.85) * 14.5 + 0.4; UV *= vec2(mix(0.72, 0.56, smoothstep(5.0, 10.0, f)), UV.y < 0.0 ? 0.80 : 1.0);   // the drawing only fills this part of its cell: do not pay for the empty rest
		s *= smoothstep(0.25, 1.8, -v.z); VERTEX = v + vec3((e * UV.x / sqrt(st) + d * (UV.y * st + 0.25)) * s, 0.0);
		 float i = floor(f); fr = f - i; float row = floor(INSTANCE_CUSTOM.w); vec2 u = vec2(UV.x, -UV.y) * 0.5 + 0.5; u = clamp(u, 0.01, 0.99);
		fuv.xy = (vec2(i, row) + u) / vec2(16.0, 8.0); fuv.zw = (vec2(min(i + 1.0, 15.0), row) + u) / vec2(16.0, 8.0); c = vec4(COLOR.rgb, COLOR.a * smoothstep(1.0, 0.6, x) * smoothstep(0.0, 0.05, x) * exp(v.z * 0.01)); X = x;
	}
}
void fragment() {
	vec3 s = mix(texture(map_a, fuv.xy).rgb, texture(map_a, fuv.zw).rgb, fr); if (max(s.r, s.g) < 0.006) { discard; } vec4 _q = SCENE_Q; float sf = SOFT(0.18) * NEARFADE; float h = clamp(s.r * 0.75 + s.b * 0.75, 0.0, 1.0) * (1.0 - X * 0.45);
	ALBEDO = fire_ramp(h) * c.rgb * s.r * c.a * sf * (0.6 + 1.6 * s.b); ALPHA = clamp(s.g * cover * sf * min(c.a, 1.0), 0.0, 1.0);
}
