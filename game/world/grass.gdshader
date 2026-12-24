shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_disabled;
// Dead grass of the level: bends in the wind and under the knight, ducks away from the lens (third person cameras live in the grass), lit like the ground it stands on. COLOR.rgb colour, COLOR.a bend weight.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(0.80, 0.84, 0.86);
uniform vec2 wind_dir = vec2(0.8, 0.45);
uniform float wind : hint_range(0.0, 2.0) = 0.7;
uniform float gust_scale = 0.045;
uniform vec4 pusher = vec4(0.0, -1000.0, 0.0, 0.9);            // xyz the knight, w radius
uniform float backlight_amount : hint_range(0.0, 1.0) = 0.42;
varying float tone;
void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz; vec3 eye = MAIN_CAM_INV_VIEW_MATRIX[3].xyz;
	float g = textureLod(noise_tex, w.xz * gust_scale - TIME * 0.05 * wind_dir, 0.0).r; float f = sin(TIME * 3.1 + o.x * 2.7 + o.z * 1.9 + VERTEX.x * 6.0) * 0.25;
	float b = COLOR.a * COLOR.a * wind; vec2 off = wind_dir * (g * 0.55 + f * 0.12) * b;
	vec2 d = w.xz - pusher.xz; float r = length(d); off += d / max(r, 0.05) * smoothstep(pusher.w, pusher.w * 0.25, r) * step(abs(o.y - pusher.y), 1.2) * COLOR.a * 0.45;
	w.xz += off; w.y -= dot(off, off) * 0.6;
	float lens = smoothstep(0.7, 2.6, length(o.xz - eye.xz)); w.y = o.y + (w.y - o.y) * mix(0.10, 1.0, lens); // blades in front of the lens lie down
	tone = 0.60 + 0.80 * textureLod(noise_tex, o.xz * 0.071, 0.0).g; VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}
void fragment() {
	vec3 up = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz); NORMAL = normalize(mix(FRONT_FACING ? NORMAL : -NORMAL, up, 0.55));
	float l = dot(COLOR.rgb, vec3(0.3, 0.6, 0.1)); vec3 c = mix(vec3(l), COLOR.rgb, 0.62) * tint * tone; float foot = smoothstep(0.0, 0.55, COLOR.a);
	ALBEDO = c * mix(0.30, 1.0, foot) * 0.62; AO = mix(0.35, 1.0, foot); ROUGHNESS = 0.95; BACKLIGHT = c * backlight_amount * foot;
}
