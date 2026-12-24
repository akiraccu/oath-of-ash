// Screen effects that only paint over the picture: burnt veins (hurt / low health), white or coloured flash, faint speed lines.
shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
uniform sampler2D veins : repeat_disable, filter_linear; uniform sampler2D noise_tex : repeat_enable, filter_linear; uniform float now = 0.0; uniform float hurt = 0.0; uniform float low = 0.0; uniform float lines = 0.0; uniform vec4 flash : source_color = vec4(1.0, 0.96, 0.88, 0.0); uniform vec4 heal : source_color = vec4(1.0, 0.62, 0.25, 0.0);
void fragment() {
	vec2 uv = UV; float asp = SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x; vec3 v = texture(veins, uv).rgb; vec2 q = min(uv, 1.0 - uv) * vec2(asp, 1.0); float e = min(q.x, q.y); vec2 c = (uv - 0.5) * 2.0; float corner = apow(abs(c.x), 3.0) + apow(abs(c.y), 3.0); float n = texture(noise_tex, uv * vec2(asp, 1.0) * 0.6 + vec2(now * 0.012, -now * 0.02)).r;
	float beat = 0.5 + 0.5 * sin(now * 4.4); beat = beat * beat * 0.7 + 0.3 * (0.5 + 0.5 * sin(now * 4.4 + 1.1)); float a = clamp(hurt + low * (0.42 + 0.34 * beat), 0.0, 1.4); float reach = 0.16 + 0.24 * a; float ash = smoothstep(reach, -0.05, e - (n - 0.5) * 0.10 - corner * 0.050) * min(a, 1.0); ash = ash * ash * (1.6 - 0.6 * ash); float vein = v.r * smoothstep(reach * 0.9, 0.0, e) * ash * 0.30;
	vec3 o = vec3(0.0); float al = 0.0; float da = clamp(ash * (0.72 + 0.30 * n), 0.0, 0.92); o = mix(vec3(0.150, 0.007, 0.005), vec3(0.030, 0.002, 0.002), smoothstep(0.25, 0.9, ash)) * da; al = da; o += vec3(0.30, 0.016, 0.008) * vein * (0.40 + 0.6 * n) * (0.65 + 0.35 * beat);
	if (lines > 0.001) { float an = atan(c.y, c.x * asp * 0.6) * 0.1592; float s = texture(noise_tex, vec2(an * 5.0, floor(now * 24.0) * 0.137)).a; float r = length(c); float m = smoothstep(0.80, 1.0, s) * smoothstep(0.75, 1.35, r) * lines * 0.10; o += vec3(m); al += m * 0.2; }
	float h = smoothstep(0.55, 1.6, length(c * vec2(0.9, 1.0))) * heal.a * (0.55 + 0.6 * n); o += heal.rgb * h * 0.38; al = clamp(al + h * 0.10, 0.0, 1.0); o = mix(o, flash.rgb, flash.a); al = mix(al, 1.0, flash.a); COLOR = vec4(o, al);
}
