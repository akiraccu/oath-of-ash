shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// One candle flame on an upright quad that turns round Y with the camera. life 1 = burning, 0 = out; it shrinks, gutters and leaves a red wick.
uniform sampler2D noise : filter_linear, repeat_enable;
instance uniform float life = 1.0;
instance uniform float seed = 0.0;
instance uniform float draught = 0.0;
varying float flick;
void vertex() {
	float t = TIME + seed * 17.0;
	flick = 0.90 + 0.07 * sin(t * 9.0 + seed * 40.0) + 0.06 * sin(t * 23.0 + seed * 9.0);
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 to = CAMERA_POSITION_WORLD - o; to.y = 0.0; to = normalize(to + vec3(1e-5));
	vec3 r = normalize(cross(vec3(0.0, 1.0, 0.0), to));
	float h = UV.y < 0.5 ? 1.0 : 0.0;
	float k = clamp(life, 0.0, 1.0);
	vec2 p = VERTEX.xy * vec2(mix(0.5, 1.0, k), mix(0.28, 1.0, k) * flick);
	p.x += (0.10 * sin(t * 2.3 + seed * 8.0) + 0.06 * sin(t * 5.9) + draught * 0.55) * h * 0.030;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(o + r * p.x + vec3(0.0, p.y, 0.0), 1.0)).xyz;
}
void fragment() {
	vec2 uv = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float t = TIME + seed * 17.0;
	uv.x += (texture(noise, vec2(seed, uv.y * 0.22 - t * 0.55)).r - 0.5) * 0.30 * uv.y;
	float y = uv.y;
	float w = 0.40 * sqrt(max(0.0, y * 1.25)) * (1.0 - smoothstep(0.10, 1.0, y)) * 1.75 + 0.015;
	float x = abs(uv.x) / max(w, 0.001);
	float body = smoothstep(1.0, 0.30, x) * smoothstep(0.0, 0.07, y) * smoothstep(1.0, 0.86, y);
	float core = smoothstep(0.62, 0.0, x) * smoothstep(0.16, 0.36, y) * smoothstep(0.92, 0.50, y);
	float blue = smoothstep(1.15, 0.45, x) * smoothstep(0.24, 0.02, y) * smoothstep(-0.01, 0.05, y);
	vec3 c = mix(vec3(1.0, 0.30, 0.045), vec3(1.0, 0.66, 0.24), body) * body * 2.6 + vec3(1.0, 0.86, 0.56) * core * 5.5 + vec3(0.10, 0.24, 1.0) * blue * 0.55;
	float gone = smoothstep(0.02, 0.16, life);
	ALBEDO = c * gone * flick + vec3(1.0, 0.10, 0.01) * exp(-dot(uv * vec2(9.0, 16.0) - vec2(0.0, 0.7), uv * vec2(9.0, 16.0) - vec2(0.0, 0.7))) * (1.0 - gone) * smoothstep(-0.9, 0.0, life) * 2.2;
	ALPHA = 1.0;
}
