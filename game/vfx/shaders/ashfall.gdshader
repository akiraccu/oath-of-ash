// Endless ash fall: quads wrapped in a box that travels with the camera. No CPU work, no emission state.
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, skip_vertex_transform, shadows_disabled, specular_disabled;
#include "fx.gdshaderinc"
uniform sampler2D bits_tex : filter_linear_mipmap, repeat_disable; uniform vec3 box = vec3(26.0, 14.0, 26.0); uniform vec3 wind = vec3(0.55, 0.0, 0.3); uniform float fall = 0.75; uniform float amount = 1.0; uniform float ember = 0.05; uniform vec4 tint : source_color = vec4(0.52, 0.50, 0.50, 1.0); uniform float ember_energy = 5.0;
varying flat vec4 c; varying flat vec2 cell; varying flat float em;
void vertex() {
	float id = UV2.x; vec3 r = h3(id); float s2 = h1(id + 0.37); vec2 q = VERTEX.xy; UV = q; float sp = 0.6 + 0.8 * s2; vec3 cam = INV_VIEW_MATRIX[3].xyz; vec3 p = r * box + (vec3(0.0, -fall, 0.0) + wind) * sp * now + wobble(s2, now * 0.7 + s2 * 30.0) * 0.28; vec3 rel = mod(p - cam + box * 0.5, box) - box * 0.5; vec3 wp = cam + rel; float dist = length(rel); float vis = smoothstep(0.5, 0.40, max(abs(rel.x) / box.x, max(abs(rel.y) / box.y, abs(rel.z) / box.z))) * smoothstep(0.55, 1.5, dist) * step(h1(id + 0.71), amount);
	em = step(1.0 - ember, h1(id + 0.13)); float size = mix(0.010, 0.027, s2 * s2) * mix(1.0, 0.34, em); vec3 v = (VIEW_MATRIX * vec4(wp, 1.0)).xyz; float px = -v.z * 2.0 / (abs(PROJECTION_MATRIX[1][1]) * VIEWPORT_SIZE.y); float w = max(size, px * 0.9);
	if (vis <= 0.001) { VERTEX = vec3(0.0); } else { vec3 ax = normalize(h3(id + 0.9) - 0.5); float a = now * (1.0 + 3.0 * r.x) + id * 9.0; vec3 u = normalize(cross(ax, vec3(0.3, 0.9, 0.2))); vec3 k = cross(ax, u); vec3 e = u * cos(a) + ax * sin(a); float far = smoothstep(7.0, 12.0, dist); vec3 oo = mix(mat3(VIEW_MATRIX) * (e * q.x + k * q.y), vec3(q, 0.0), max(far, em)); VERTEX = v + oo * w; }
	NORMAL = vec3(0.0, 0.0, 1.0); c = vec4(tint.rgb, vis * clamp(size * size / (w * w), 0.08, 1.0)); float fl = 0.55 + 0.45 * sin(now * (6.0 + 9.0 * r.y) + id * 80.0); em *= fl; float vv = floor(r.z * 7.99); cell = vec2(mod(vv, 4.0), floor(vv * 0.25));
}
void fragment() {
	vec4 b = texture(bits_tex, (cell + clamp(UV * 0.5 + 0.5, 0.01, 0.99)) * 0.25); vec4 _q = SCENE_Q; float d = dot(UV, UV); float a = mix(b.r, exp(-d * 5.0), step(0.001, em)); ALPHA = a * c.a * SOFT(0.05); ALBEDO = c.rgb * (0.6 + 0.6 * b.a) * (1.0 - step(0.001, em)); EMISSION = vec3(1.0, 0.36, 0.08) * em * ember_energy + c.rgb * vec3(0.012, 0.014, 0.020); ROUGHNESS = 1.0;
}
void light() { DIFFUSE_LIGHT += 0.75 * ATTENUATION * LIGHT_COLOR / PI; }
