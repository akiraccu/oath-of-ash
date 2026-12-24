shader_type canvas_item;
// Brightness: gamma over the finished image (2D and 3D below this layer), with a one-bit dither against banding.
render_mode unshaded, blend_disabled;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_nearest; uniform float gamma = 1.0;
void fragment() {
	// exp(log) per channel instead of the power function: the shader lint rewrites that one to a float-only helper, which does not compile here
	vec3 c = exp(log(max(texture(scr, SCREEN_UV).rgb, vec3(0.00001))) * gamma);
	float n = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
	COLOR = vec4(c + n / 255.0, 1.0);
}
