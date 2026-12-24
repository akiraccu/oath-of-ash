shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
// Light going home: a tall soft shaft without edges, streaks climbing in it. Stands upright and turns towards the lens. The foot of the quad is its origin.
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest;
uniform vec3 hue : source_color = vec3(1.0, 0.74, 0.40);
uniform float power = 1.0;
uniform vec3 disc = vec3(0.0); // where the black sun stands (zero = nowhere): the shaft passes behind it, or the disc turns brown
void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz; vec3 to = INV_VIEW_MATRIX[3].xyz - o; to.y = 0.0; vec3 r = normalize(cross(vec3(0.0, 1.0, 0.0), to));
	vec3 w = o + r * VERTEX.x + vec3(0.0, VERTEX.y, 0.0);
	MODELVIEW_MATRIX = VIEW_MATRIX; VERTEX = w;
}
void fragment() {
	float x = UV.x * 2.0 - 1.0; float y = 1.0 - UV.y; float n1 = texture(noise, vec2(UV.x * 0.55 + 0.1, y * 0.10 - TIME * 0.045)).r; float n2 = texture(noise, vec2(UV.x * 1.30 + 0.4, y * 0.07 - TIME * 0.08)).g;
	float body = exp(-x * x * 7.0) * smoothstep(1.0, 0.45, abs(x)); float core = exp(-x * x * 90.0);
	float streak = 0.50 + 1.6 * smoothstep(0.26, 0.84, n1) * smoothstep(0.18, 0.88, n2);
	float up = smoothstep(0.0, 0.05, y) * apow(1.0 - y, 1.3);
	float z = texture(depth_tex, SCREEN_UV).r; vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0); float soft = clamp((VERTEX.z - q.z / q.w) * 0.7 + 0.35, 0.0, 1.0);
	if (dot(disc, disc) > 0.1 && z < 1e-5) { vec3 v = normalize(mat3(INV_VIEW_MATRIX) * VERTEX); float a = acos(clamp(dot(v, normalize(disc)), -1.0, 1.0)); soft *= smoothstep(0.060, 0.125, a); }
	ALBEDO = mix(hue, vec3(1.0, 0.94, 0.84), core * 0.5) * (body * streak * 0.55 + core * 0.22) * up * soft * power; ALPHA = 1.0;
}
