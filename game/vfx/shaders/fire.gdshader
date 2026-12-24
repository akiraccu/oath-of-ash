// Standing flames from the looping fluid simulation, axis-aligned billboards. INSTANCE_CUSTOM = (phase, speed, energy, lean) ; COLOR = tint, opacity
shader_type spatial;
render_mode blend_premul_alpha, unshaded, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, fog_disabled;
#include "fx.gdshaderinc"
uniform sampler2D map_a : filter_linear_mipmap, repeat_disable; instance uniform float power = 1.0; uniform vec3 wind = vec3(0.35, 0.0, 0.2); uniform float cover = 0.55; uniform float softness = 0.25;
varying vec4 fuv; varying flat float fr; varying flat vec4 c; varying flat float en; varying vec2 lp;
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; float w = length(MODEL_MATRIX[0].xyz); float h = length(MODEL_MATRIX[1].xyz); vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), (INV_VIEW_MATRIX[3].xyz - o) * vec3(1.0, 0.0, 1.0) + vec3(1e-4))); float tilt = clamp((INV_VIEW_MATRIX[3].y - o.y) / max(length(INV_VIEW_MATRIX[3].xyz - o), 0.1), -1.0, 1.0); vec3 up = normalize(mix(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[1].xyz, clamp(abs(tilt) - 0.25, 0.0, 0.7))); float v = VERTEX.y + 0.5; float k = clamp(power, 0.0, 1.0);
	vec3 p = o + side * VERTEX.x * w * (0.55 + 0.45 * k) + up * (v - 0.10) * h * (0.25 + 0.75 * k) + wind * v * v * 0.35 * h * INSTANCE_CUSTOM.w; VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz; lp = vec2(VERTEX.x, v);
	float f = fract(now * 0.52 * INSTANCE_CUSTOM.y + INSTANCE_CUSTOM.x) * 64.0; float i = floor(f); fr = f - i; float j = mod(i + 1.0, 64.0); vec2 u = vec2(INSTANCE_CUSTOM.x * 97.0 - floor(INSTANCE_CUSTOM.x * 97.0) > 0.5 ? 1.0 - UV.x : UV.x, UV.y); u.x = 0.5 + (u.x - 0.5) * 0.62; u = clamp(u, 0.006, 0.994);
	fuv.xy = (vec2(mod(i, 8.0), floor(i * 0.125)) + u) * 0.125; fuv.zw = (vec2(mod(j, 8.0), floor(j * 0.125)) + u) * 0.125; c = COLOR; en = INSTANCE_CUSTOM.z;
}
void fragment() {
	vec3 s = mix(texture(map_a, fuv.xy).rgb, texture(map_a, fuv.zw).rgb, fr); vec4 _q = SCENE_Q; float sf = SOFT(softness) * NEARFADE; float h = clamp(s.r * 0.72 + s.b * 0.62, 0.0, 1.0); float v = 1.0 - fract(fuv.y * 8.0); h *= mix(1.05, 0.72, smoothstep(0.15, 0.9, v)); float g = s.r * smoothstep(0.02, 0.12, s.r + s.g * 0.2);
	ALBEDO = fire_ramp(h) * g * c.rgb * en * (0.55 + 1.3 * s.b) * sf * c.a * power; ALPHA = clamp(s.g * cover * sf * c.a * power, 0.0, 1.0);
}
