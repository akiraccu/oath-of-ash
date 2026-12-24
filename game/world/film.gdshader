shader_type canvas_item;
render_mode blend_mul, unshaded;
// The last glass in front of the picture: corners fall off, a breath of grain. Multiplies, so it needs no copy of the screen.
uniform float vignette = 0.32;
uniform float grain = 0.045;
uniform vec3 edge_c : source_color = vec3(0.10, 0.13, 0.19);
float h(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
void fragment() {
	vec2 res = 1.0 / SCREEN_PIXEL_SIZE;
	vec2 c = (SCREEN_UV - 0.5) * vec2(mix(1.0, res.x / res.y / 1.7778, 0.35), 1.0); float r = dot(c, c) * 2.0; float v = smoothstep(0.12, 0.92, r) * vignette;
	vec2 px = floor(SCREEN_UV * res / max(1.0, res.y / 1080.0)); float t = floor(TIME * 24.0); float n = h(px + fract(t * 0.61803) * 317.0) * 0.5 + h(px * 0.5 + fract(t * 0.4142) * 211.0) * 0.5;
	COLOR = vec4(mix(vec3(1.0), edge_c, v) * (1.0 - grain * n), 1.0);
}
