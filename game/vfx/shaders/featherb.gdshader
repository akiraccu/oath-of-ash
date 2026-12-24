// Seraph feather: charred vane, molten shaft, embers eating it from the tip.
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform sampler2D map_a : filter_linear_mipmap, repeat_disable; uniform float energy = 4.0; instance uniform vec4 fx_p = vec4(1.0, 0.0, 0.0, 0.0);  // visible, burn, -, seed
void fragment() { vec3 s = texture(map_a, vec2(UV.x, 1.0 - UV.y)).rgb; float n = texture(noise_tex, UV * vec2(0.4, 1.4) + fx_p.w).r; float n2 = texture(noise_tex, UV * vec2(0.5, 2.0) + vec2(0.0, now * 0.9)).b; float e = s.b * 0.6 + n * 0.55 - fx_p.y * 1.25; float a = s.r * smoothstep(0.0, 0.06, e) * fx_p.x; float hot = smoothstep(0.35, 0.0, e) * a; float h = clamp(s.g * 1.1 + hot * 0.9 + (n2 - 0.55) * 0.9 * a, 0.0, 1.0); ALBEDO = (fire_ramp(h) * h * energy * max(a, s.g * fx_p.x) + vec3(0.012, 0.009, 0.008) * a) * NEARFADE; ALPHA = a * 0.92 * NEARFADE; }
