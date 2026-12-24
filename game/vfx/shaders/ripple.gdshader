// Water ripples: real lit normals so they catch moon, embers and flames. Two or three soft uneven rings with gaps, never a target painted on the floor. fx_t = birth, life ; fx_p.x = strength
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
#include "fx.gdshaderinc"
instance uniform vec4 fx_t = vec4(0.0, 1.0, 0.0, 0.0); instance uniform vec4 fx_p = vec4(1.0);
void fragment() {
	vec2 q = UV * 2.0 - 1.0; float r = length(q); float jag = texture(noise_tex, q * 0.31 + fract(fx_t.x * 0.37)).r; r += (jag - 0.5) * 0.16 * smoothstep(0.05, 0.4, r); float gap = smoothstep(0.32, 0.62, texture(noise_tex, q * 0.55 + fract(fx_t.x * 0.71) + 0.4).r); float x = clamp((now - fx_t.x) / fx_t.y, 0.0, 1.0); float front = 0.08 + 0.9 * (1.0 - apow(1.0 - x, 1.8)); float env = smoothstep(front + 0.03, front - 0.03, r) * smoothstep(front - 0.30, front - 0.05, r) * mix(0.25, 1.0, gap) * apow(1.0 - x, 1.5) * smoothstep(1.0, 0.8, r) * fx_p.x;
	float ph = (r - front) * 30.0; float s = cos(ph) * env; NORMAL_MAP = vec3(clamp(vec2(q.x, -q.y) / max(r, 0.01) * s * 0.30, -0.5, 0.5) + 0.5, 1.0); NORMAL_MAP_DEPTH = 1.0; ALBEDO = vec3(0.012, 0.014, 0.018); ROUGHNESS = mix(0.24, 0.55, x); METALLIC = 0.0; SPECULAR = 0.22 * (1.0 - x); ALPHA = clamp(abs(s) * 0.9 + env * 0.20, 0.0, 0.55);
}
