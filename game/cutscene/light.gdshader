shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
// The Primal Light: a small sun that breathes. Camera-facing quad.
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 hue : source_color = vec3(1.0, 0.70, 0.36);
uniform float power = 1.0;
uniform float pull = 0.0;   // stretched along the way it is being drawn
uniform float wild = 0.3;   // how much the corona tears
void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	float s = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = MODELVIEW_MATRIX * mat4(vec4(s, 0.0, 0.0, 0.0), vec4(0.0, s, 0.0, 0.0), vec4(0.0, 0.0, s, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0; float r = length(p); vec2 d = p / max(r, 0.001);
	float a = texture(noise, d * 0.17 + vec2(TIME * 0.013, r * 0.10 - TIME * 0.05)).r;
	float b = texture(noise, d * 0.42 + vec2(-TIME * 0.021, r * 0.22 - TIME * 0.09)).g;
	float br = 0.92 + 0.08 * sin(TIME * 1.7) + 0.03 * sin(TIME * 5.3);
	float core = exp(-apow(r * 7.5, 2.0)) * 9.0;
	float skin = exp(-abs(r - 0.135 - (a - 0.5) * 0.05 * (1.0 + wild)) * 30.0) * 1.8;
	float rays = apow(clamp(a * 0.75 + b * 0.55, 0.0, 1.4), 4.0) * exp(-r * (5.2 - 2.0 * wild)) * 3.4;
	float halo = exp(-r * 4.4) * 0.38;
	float edge = smoothstep(1.0, 0.55, r);
	vec3 c = mix(hue, vec3(1.0, 0.95, 0.86), clamp(core * 0.3 + skin * 0.35, 0.0, 1.0));
	ALBEDO = c * (core + skin + rays + halo) * br * edge * power; ALPHA = 1.0;
}
