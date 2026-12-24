// Screen effects that need the picture: radial blur, chroma split, heat haze, drained colour. Hidden (zero cost) when idle.
shader_type canvas_item;
render_mode unshaded, blend_disabled;
uniform sampler2D scr : hint_screen_texture, repeat_disable, filter_linear; uniform sampler2D noise_tex : repeat_enable, filter_linear; uniform float now = 0.0;
uniform float radial = 0.0; uniform float chroma = 0.0; uniform float haze = 0.0; uniform float desat = 0.0; uniform float dark = 0.0; uniform vec2 centre = vec2(0.5, 0.5);
void fragment() {
	vec2 uv = SCREEN_UV; float asp = SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x; vec2 d = uv - centre; float r = length(d * vec2(asp, 1.0) / max(asp * 0.5, 0.5)); float edge = smoothstep(0.12, 1.0, r);
	if (haze > 0.001) { vec2 n = texture(noise_tex, uv * vec2(asp, 1.0) * 0.55 + vec2(0.0, now * 0.24)).rb + texture(noise_tex, uv * vec2(asp, 1.0) * 1.35 + vec2(0.13, now * 0.41)).rb - 0.95; uv += n * 0.0055 * haze * smoothstep(-0.2, 0.8, uv.y); }
	float ig = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715)))); vec3 c = vec3(0.0); float amt = radial * 0.115 * edge; float ca = (chroma * 0.0125 + radial * 0.0035) * edge;
	if (amt > 0.0004) { vec3 wt = vec3(0.0); const int N = 8; for (int i = 0; i < N; i++) { float t = (float(i) + ig) / float(N); vec3 w = (1.0 - 0.55 * t) * (vec3(0.35) + max(vec3(1.0 - 2.4 * t, 1.0 - 2.4 * abs(t - 0.5), 2.4 * t - 1.4), vec3(0.0)) * min(ca * 160.0, 1.0)); c += texture(scr, uv + d * mix(ca, -amt - ca, t)).rgb * w; wt += w; } c /= wt; }   // one fetch per tap: colour channels weigh different taps
	else if (ca > 0.0004) { c = vec3(texture(scr, uv + d * ca).r, texture(scr, uv).g, texture(scr, uv - d * ca).b); } else { c = texture(scr, uv).rgb; }
	float l = dot(c, vec3(0.2126, 0.7152, 0.0722)); c = mix(c, vec3(l) * vec3(0.94, 0.97, 1.04), desat); float v = smoothstep(0.25, 1.15, r); c *= 1.0 - dark * (0.45 + 0.55 * v); c = mix(c, c * c * (3.0 - 2.0 * c), dark * 0.35); COLOR = vec4(c, 1.0);
}
