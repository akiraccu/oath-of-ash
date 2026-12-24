// Billboard light for items, stains, projectiles: soft core + slow turning wisps. fx_p = (energy, wisp, core size, rays)
shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
instance uniform vec4 fx_c : source_color = vec4(1.0, 0.7, 0.35, 1.0); instance uniform vec4 fx_p = vec4(1.0, 0.6, 1.0, 0.0);
void vertex() { float s = length(MODEL_MATRIX[0].xyz); vec3 v = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz; UV = VERTEX.xy * 2.0; VERTEX = v + vec3(VERTEX.xy * s, 0.0) + normalize(-v) * 0.08; }
void fragment() {
	float d = length(UV); float a = atan(UV.y, UV.x); vec2 p = vec2(a * 0.3183, d * 0.45 - now * 0.11); float n = texture(noise_tex, p * vec2(1.0, 0.7) + vec2(d * 0.25 + now * 0.02, 0.0)).r; float n2 = texture(noise_tex, vec2(a * 0.3183 * 2.0 - now * 0.03, d * 0.7 - now * 0.2)).r; float br = 0.88 + 0.12 * sin(now * 2.3); float core = exp(-d * d * 60.0 / fx_p.z) * 2.6 + exp(-d * 9.0 / fx_p.z) * 0.9; float halo = exp(-d * 4.2) * 0.22; float wisp = smoothstep(0.42, 0.95, n * 0.65 + n2 * 0.45) * apow(clamp(1.0 - d, 0.0, 1.0), 1.6) * smoothstep(0.0, 0.18, d) * fx_p.y * 0.42; float ray = apow(abs(cos(a)), 160.0) * exp(-d * 4.5) * fx_p.w;
	vec4 _q = SCENE_Q; float m = (core * br + halo + wisp + ray) * smoothstep(1.0, 0.65, d) * SOFT(0.25) * NEARFADE; ALBEDO = mix(fx_c.rgb, vec3(1.0, 0.95, 0.86), clamp(core * 0.45, 0.0, 0.85)) * m * fx_p.x; ALPHA = 1.0;
}
