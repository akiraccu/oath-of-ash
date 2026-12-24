shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// All candle flames of the level in one MultiMesh of quads. INSTANCE_CUSTOM.x = seed.
uniform float power = 1.0;
varying float flick;
varying float sd;
void vertex() {
	sd = INSTANCE_CUSTOM.x;
	float t = TIME + sd * 47.0;
	flick = 0.88 + 0.08 * sin(t * 9.0 + sd * 40.0) + 0.06 * sin(t * 23.0 + sd * 9.0);
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - o;
	float far = length(to);
	to.y = 0.0; to = normalize(to + vec3(1e-5));
	vec3 r = normalize(cross(vec3(0.0, 1.0, 0.0), to));
	float h = 1.0 - UV.y;
	vec2 p = VERTEX.xy * vec2(1.0, flick) * (1.0 + far * 0.018);
	p.x += (0.10 * sin(t * 2.3 + sd * 8.0) + 0.06 * sin(t * 5.9)) * h * 0.030;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(o + r * p.x + vec3(0.0, p.y, 0.0), 1.0)).xyz;
}
void fragment() {
	vec2 uv = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float y = uv.y;
	float w = 0.62 * sqrt(max(0.0, y)) * (1.0 - smoothstep(0.10, 1.0, y)) + 0.015;
	float x = abs(uv.x) / max(w, 0.001);
	float body = smoothstep(1.0, 0.25, x) * smoothstep(0.0, 0.07, y) * smoothstep(1.0, 0.82, y);
	float core = smoothstep(0.62, 0.0, x) * smoothstep(0.14, 0.34, y) * smoothstep(0.92, 0.50, y);
	ALBEDO = (mix(vec3(1.0, 0.30, 0.045), vec3(1.0, 0.62, 0.22), body) * body * 2.4 + vec3(1.0, 0.84, 0.54) * core * 4.5) * flick * power;
}
