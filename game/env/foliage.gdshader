shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_disabled;
// Dead grass (grass_a..d). COLOR.rgb = colour, COLOR.a = bend weight. Works on MultiMesh; INSTANCE_CUSTOM.x = brightness variation if used.
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec2 wind_dir = vec2(0.8, 0.45);
uniform float wind : hint_range(0.0, 2.0) = 0.6;
uniform float gust_scale = 0.045;
uniform vec4 pusher = vec4(0.0, -1000.0, 0.0, 0.9); // xyz world position of the player, w radius
uniform float backlight_amount : hint_range(0.0, 1.0) = 0.25;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float g = textureLod(noise_tex, w.xz * gust_scale - TIME * 0.05 * wind_dir, 0.0).r;
	float f = sin(TIME * 3.1 + o.x * 2.7 + o.z * 1.9 + VERTEX.x * 6.0) * 0.25;
	float b = COLOR.a * COLOR.a * wind;
	vec2 off = wind_dir * (g * 0.55 + f * 0.12) * b;
	vec2 d = w.xz - pusher.xz;
	float r = length(d);
	float push = smoothstep(pusher.w, pusher.w * 0.25, r) * step(abs(o.y - pusher.y), 1.2) * COLOR.a;
	off += d / max(r, 0.05) * push * 0.45;
	w.xz += off;
	w.y -= dot(off, off) * 0.6;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}

void fragment() {
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	ALBEDO = COLOR.rgb * tint;
	ROUGHNESS = 0.95;
	BACKLIGHT = COLOR.rgb * backlight_amount;
}
