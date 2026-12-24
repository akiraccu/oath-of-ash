// Thrown blood: films, threads and beads. Aligned to velocity (variants 0..7), bursts (8..11), clots (12..15). COLOR.a opacity. extra: 1 = align to velocity.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled;
#include "motes.gdshaderinc"
uniform sampler2D map_a : filter_linear_mipmap, repeat_disable;
varying flat vec4 c; varying flat vec2 cell; varying flat float X; varying float GL;
void vertex() {
	float t = now - BIRTH; float x = t / LIFE; vec2 q = VERTEX.xy; UV = q;
	if (x < 0.0 || x >= 1.0) { VERTEX = vec3(0.0); } else {
		vec3 p = glide(P0, V0, t, INSTANCE_CUSTOM.x, INSTANCE_CUSTOM.y); vec3 v = (VIEW_MATRIX * vec4(p, 1.0)).xyz; vec3 vel = mat3(VIEW_MATRIX) * V0; float a = SEED * 6.283 + SPIN * t; vec2 d = vec2(cos(a), sin(a));
		if (INSTANCE_CUSTOM.z > 0.5) { d = length(vel.xy) > 0.001 ? normalize(vel.xy) : vec2(1.0, 0.0); float ja = (SEED - 0.5) * SPIN; d = vec2(d.x * cos(ja) - d.y * sin(ja), d.x * sin(ja) + d.y * cos(ja)); q.x += 0.8; }
		float s = SIZE * mix(0.28, GROW, 1.0 - apow(1.0 - x, 3.6)); vec2 e = vec2(-d.y, d.x) * (h1(SEED) > 0.5 ? 1.0 : -1.0); float sh = INSTANCE_CUSTOM.z > 0.5 ? clamp(length(vel.xy) / (length(vel) + 0.001), 0.45, 1.0) : 1.0; VERTEX = v + vec3((d * q.x * sh + e * q.y) * s, 0.0); NORMAL = vec3(0.0, 0.0, 1.0); c = COLOR; X = x; float k = INSTANCE_CUSTOM.w; cell = vec2(mod(k, 4.0), floor(k * 0.25));
	}
}
void fragment() {   // R mask  G glint  B thickness : films tear first, then threads, the beads fly on
	vec3 s = texture(map_a, (cell + clamp(vec2(UV.x, -UV.y) * 0.5 + 0.5, 0.008, 0.992)) * 0.25).rgb; float er = smoothstep(0.12, 1.0, X); er *= er * 0.80; float nz = texture(noise_tex, UV * 0.6 + cell * 0.23).r; float a = s.r * smoothstep(er * 1.15, er * 1.15 + 0.12, s.b + (nz - 0.5) * 0.25 * er + 0.02 * (1.0 - er)); vec4 _q = SCENE_Q;
	ALPHA = a * c.a * mix(0.78, 1.0, smoothstep(0.05, 0.4, s.b)) * SOFT(0.05) * NEARFADE * smoothstep(1.0, 0.85, X); ALBEDO = c.rgb * mix(1.7, 0.75, smoothstep(0.05, 0.7, s.b)); GL = s.g * (1.0 - 0.6 * X); EMISSION = c.rgb * (0.10 + 0.5 * s.g); ROUGHNESS = 1.0; NORMAL = vec3(0.0, 0.0, 1.0);
}
void light() { float w = (0.45 + 0.55 * clamp(LIGHT.z, 0.0, 1.0)) * ATTENUATION / (1.0 + 0.45 * ATTENUATION); DIFFUSE_LIGHT += w * LIGHT_COLOR / PI; SPECULAR_LIGHT += GL * w * LIGHT_COLOR * 0.055; }
