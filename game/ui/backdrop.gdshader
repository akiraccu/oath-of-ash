shader_type canvas_item;
// Menu backdrop: the running world, blurred, desaturated and darkened, with vignette and film grain.
render_mode unshaded;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear_mipmap; uniform sampler2D noise : repeat_enable, filter_linear;
uniform float k = 0.0; uniform float dark = 0.52; uniform float blur = 1.0; uniform float t = 0.0; uniform vec2 aspect = vec2(1.78, 1.0);
void fragment() {
	vec2 px = SCREEN_PIXEL_SIZE; float l = 3.6 * k * blur; vec3 c = vec3(0.0); float w = 0.0;
	for (int i = 0; i < 12; i++) { float a = float(i) * 2.39996; float r = sqrt((float(i) + 0.5) / 12.0) * 20.0 * k * blur; c += textureLod(scr, SCREEN_UV + vec2(cos(a), sin(a)) * r * px, l).rgb; w += 1.0; }
	c /= w; float g = dot(c, vec3(0.3, 0.59, 0.11)); c = mix(c, vec3(g) * vec3(1.04, 1.0, 0.94), 0.45 * k);
	vec2 q = (UV - 0.5) * aspect; float vg = smoothstep(0.25, 1.15, length(q)); c *= mix(1.0, 1.0 - dark, k); c *= 1.0 - vg * 0.55 * k;
	float gr = texture(noise, UV * aspect * 2.6 + vec2(fract(t * 7.13), fract(t * 3.71))).b - 0.5; c += gr * 0.020 * k + vec3(0.006, 0.0055, 0.006) * k;
	COLOR = vec4(max(c, 0.0), smoothstep(0.0, 0.25, k));
}
