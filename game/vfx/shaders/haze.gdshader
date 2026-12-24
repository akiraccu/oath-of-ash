// Rising heat shimmer (billboard).
shader_type spatial;
render_mode blend_mix, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear; uniform float amount = 0.012; uniform float power = 1.0;
void vertex() { vec3 v = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz; vec3 u = mat3(VIEW_MATRIX) * vec3(0.0, 1.0, 0.0); VERTEX = v + vec3(VERTEX.x * length(MODEL_MATRIX[0].xyz), 0.0, 0.0) + u * VERTEX.y * length(MODEL_MATRIX[1].xyz); }
void fragment() { vec2 q = UV * 2.0 - 1.0; float m = smoothstep(1.0, 0.25, length(q * vec2(1.15, 1.0))); vec4 _q = SCENE_Q; m *= SOFT(0.6) * NEARFADE * power; vec2 n = texture(noise_tex, UV * vec2(0.8, 0.55) + vec2(0.0, now * 0.42)).rb + texture(noise_tex, UV * vec2(1.7, 1.1) + vec2(0.2, now * 0.75)).rb - 0.95; ALBEDO = textureLod(screen_tex, SCREEN_UV + n * amount * m / max(1.0, -VERTEX.z * 0.12), 0.0).rgb; ALPHA = smoothstep(0.0, 0.2, m); }
