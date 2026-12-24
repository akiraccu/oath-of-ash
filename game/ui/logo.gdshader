shader_type canvas_item;
// Logotype: bevelled, ash-worn metal with burnt edges; ember sweep through the letters; reveal burns the letters into being. map = logo.png (R distance, G height, B coverage).
render_mode unshaded;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
uniform sampler2D map : filter_linear_mipmap, repeat_disable; uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform float reveal = 1.0; uniform float sweep = -1.0; uniform float t = 0.0; uniform float fade = 1.0; uniform vec2 tip = vec2(0.309, 0.862);
const vec2 RES = vec2(2560.0, 640.0);
void fragment() {
	vec2 q = UV * vec2(4.0, 1.0); vec3 n1 = texture(noise, q * 0.62).rgb; vec3 n2 = texture(noise, q * 2.3 + 0.17).rgb; vec3 n3 = texture(noise, q * 5.1).rgb;
	vec3 m = texture(map, UV).rgb; float sd = (m.r - 0.5) * 68.0; float aa = max(fwidth(sd), 0.35);
	// burnt edge: bites out of the outline where the noise is strong
	float bite = smoothstep(0.52, 0.95, n1.r * 0.55 + n2.r * 0.45); float er = bite * 5.5 + n3.b * bite * 2.0; float s2 = sd - er;
	// reveal: ember front running outward from the sword
	float dx = abs(UV.x - tip.x) * 1.35; float th = reveal * 2.05 - dx - n1.r * 0.45 - 0.05; float vis = smoothstep(0.0, 0.10, th); float rim = exp(-apow((th - 0.05) / 0.09, 2.0)) * step(reveal, 0.999);
	float cov = smoothstep(-aa, aa, s2) * vis;
	vec2 e = vec2(1.6) / RES; float hx = texture(map, UV + vec2(e.x, 0.0)).g - texture(map, UV - vec2(e.x, 0.0)).g; float hy = texture(map, UV + vec2(0.0, e.y)).g - texture(map, UV - vec2(0.0, e.y)).g;
	vec3 N = normalize(vec3(-hx * 5.5, -hy * 5.5, 1.0) + vec3((n3.r - 0.5) * 0.22, (n2.b - 0.5) * 0.22, 0.0));
	float v = clamp((UV.y - 0.23) / 0.38, 0.0, 1.0); vec3 L = normalize(vec3(-0.45, -0.75, 0.62)); float df = max(dot(N, L), 0.0); float sp = apow(max(dot(reflect(-L, N), vec3(0.0, 0.0, 1.0)), 0.0), 18.0);
	vec3 metal = mix(vec3(0.80, 0.735, 0.62), vec3(0.40, 0.335, 0.255), smoothstep(0.0, 1.0, v)); metal *= 0.62 + 0.55 * n1.r; metal *= 1.0 - 0.55 * n2.g;
	vec3 c = metal * (0.20 + 1.05 * df) + vec3(1.0, 0.92, 0.76) * sp * 0.55; c += vec3(0.95, 0.80, 0.55) * smoothstep(-0.2, -0.9, N.y) * 0.16;
	// char near the bitten outline, glowing at the very edge
	float ch = bite * (1.0 - smoothstep(0.0, 9.0, s2)); c = mix(c, vec3(0.028, 0.019, 0.015), ch * 0.88);
	float pul = 0.62 + 0.38 * sin(t * 1.7 + n1.r * 9.0 + UV.x * 14.0); float glow = bite * exp(-apow((s2 - 1.2) / 1.9, 2.0)) * pul; c += vec3(1.0, 0.33, 0.06) * glow * 1.15;
	// heat rising in the blade
	float bl = smoothstep(0.034, 0.0, abs(UV.x - tip.x)) * smoothstep(0.42, tip.y, UV.y) * reveal; c += vec3(1.0, 0.36, 0.07) * bl * (0.55 + 0.45 * n2.r) * (0.8 + 0.2 * sin(t * 2.3));
	// ember sweep
	float d = UV.x + (UV.y - 0.4) * 0.09 - sweep; float band = exp(-apow(d / 0.028, 2.0)); float trail = exp(-max(-d, 0.0) / 0.10) * step(d, 0.0); float sw = band + trail * 0.30 * n2.r;
	c += (vec3(1.0, 0.50, 0.14) * 0.75 + vec3(1.0, 0.85, 0.55) * apow(band, 3.0) * 0.6) * sw * (0.35 + 0.9 * df + 0.8 * n2.g);
	c = mix(c, vec3(1.0, 0.46, 0.10) * 1.5, clamp(rim * 1.2, 0.0, 1.0));
	// soft dark halo for legibility and warm bloom outside the letters
	float o = clamp(-sd, 0.0, 34.0); float edge = 1.0 - smoothstep(18.0, 33.0, o); float halo = exp(-o / 15.0) * 0.66 * vis * edge; float bloom = (exp(-o / 9.0) * (glow * 0.4 + sw * 0.42) + rim * exp(-o / 8.0) * 0.8) + bl * exp(-o / 11.0) * 0.55; bloom *= edge;
	vec3 oc = vec3(1.0, 0.40, 0.10) * bloom; float oa = clamp(halo + bloom * 0.7, 0.0, 1.0);
	vec3 col = mix(oc / max(oa, 0.001) * step(0.001, oa), c, cov); COLOR = vec4(col, max(cov, oa) * fade * COLOR.a);
}
