// Bone / stone fragments: opaque, normal mapped, bouncing, settling. extra = floor height. variant 8..11 bone, 12..15 stone.
shader_type spatial;
render_mode blend_mix, cull_disabled, skip_vertex_transform, shadows_disabled;
#include "motes.gdshaderinc"
uniform sampler2D bits_tex : filter_linear_mipmap, repeat_disable;
varying flat vec4 c; varying flat vec2 cell; varying flat vec2 rot;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; vec2 q = VERTEX.xy; UV = q;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		vec3 p = bounce(P0, V0, t, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y, INSTANCE_CUSTOM.z + SIZE * 0.25, 0.34); float sp = (1.0 - exp(-1.6 * t)) / 1.6; float a = SEED * 50.0 + sp * SPIN; float s = SIZE * smoothstep(1.0, 0.86, x); rot = vec2(cos(a), sin(a));
		float sq = 0.55 + 0.45 * abs(sin(sp * SPIN * 0.7 + SEED * 20.0)); vec2 e = vec2(q.x * rot.x - q.y * sq * rot.y, q.x * rot.y + q.y * sq * rot.x) * s; VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz + vec3(e, 0.0); NORMAL = vec3(0.0, 0.0, 1.0); c = COLOR; float v = INSTANCE_CUSTOM.w; cell = vec2(mod(v, 4.0), floor(v * 0.25));
	}
}
void fragment() {
	vec4 b = texture(bits_tex, (cell + clamp(UV * 0.5 + 0.5, 0.01, 0.99)) * 0.25); vec2 n = (b.gb - 0.5) * 2.0; n = vec2(n.x * rot.x - n.y * rot.y, n.x * rot.y + n.y * rot.x); NORMAL = normalize(vec3(n, 0.65)); ALBEDO = c.rgb * (0.65 + 0.5 * b.a); ROUGHNESS = 0.82; EMISSION = c.rgb * 0.012; ALPHA = b.r; ALPHA_SCISSOR_THRESHOLD = 0.5;
}
