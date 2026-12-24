shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
// Black water over old slabs. planar = 1: mirror picture from water.gd, 0: sky and SSR through the normal pipeline.
uniform sampler2D mirror : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D slab_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slab_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D slab_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D ash_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 centre = vec3(0.0);
uniform float planar = 0.0;
uniform float now = 0.0;
uniform float gain = 1.0;
uniform float fire = 0.0;      // the ring of fire burns (water.gd): its light on the slabs, four directions towards the ring, no light nodes needed
uniform float ring_r = 21.25;
uniform vec3 water_c : source_color = vec3(0.012, 0.014, 0.017);
uniform vec4 rip[24];
varying vec3 wpos;
void vertex() { wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = wpos.xz; vec2 c = p - centre.xz; float r = length(c); float dist = length(wpos - CAMERA_POSITION_WORLD);
	vec3 mac = texture(macro_tex, p * 0.045).rgb; vec3 mac2 = texture(macro_tex, p.yx * 0.19 + 0.3).rgb;
	vec2 uv = p / 4.0 + 0.11; float h = texture(slab_h, uv).r;
	// how much the floor stands above the water: slabs near the walls, never in the fighting circle
	float rim = smoothstep(17.0, 23.5, r + (mac.r - 0.5) * 7.0) * 1.05;
	float dry = smoothstep(0.42, 0.60, rim * 0.55 + h * 0.30 * rim + (mac2.g - 0.5) * 0.35 * rim);
	// surface: breath of wind, rings
	vec2 n = (texture(noise, p * 0.11 + vec2(now * 0.010, now * 0.006)).rg - 0.5) * 0.020 + (texture(noise, p * 0.43 - vec2(now * 0.016, -now * 0.011)).gb - 0.5) * 0.012;
	vec2 nb = n; // the part of the slope that light and brightness follow. Steps only bend the picture in the water, a slam throws real crests
	for (int i = 0; i < 24; i++) {
		float t = now - rip[i].z; float k = rip[i].w; float slam = smoothstep(1.25, 2.1, k); if (t > mix(1.0, 5.0, slam)) { continue; }
		vec2 q = p - rip[i].xy; float L = length(q); float front = 0.12 + t * 1.55; if (L > front + 0.9) { continue; }
		vec4 z = textureLod(noise, p * 0.21 + vec2(float(i) * 0.37, 0.0), 1.0); L += (z.r - 0.5) * mix(0.42, 0.16, slam) * smoothstep(0.1, 0.9, L); // never a compass circle
		float fade = mix(exp(-t * 3.4) * smoothstep(1.0, 0.55, t), exp(-t * (1.7 / (0.6 + 0.5 * k))), slam) / (1.0 + L * 0.55) * k * mix(smoothstep(0.30, 0.62, z.g), 0.75 + 0.5 * z.g, slam); float fr = mix(24.0, 13.0, clamp(k * 0.4, 0.0, 1.0));
		float w = cos((L - front) * fr) * exp(-abs(L - front + 0.16) * mix(4.6, 3.4, slam)) * fade; vec2 g = q / max(length(q), 0.05) * w * 0.115; n += g * mix(0.80, 1.0, slam); nb += g * mix(0.16, 0.85, slam);
	}
	nb *= 1.0 - dry;
	n *= 1.0 - dry;
	vec3 wn = normalize(vec3(-n.x, 1.0, -n.y)); vec3 wb = normalize(vec3(-nb.x, 1.0, -nb.y)); vec3 V = normalize(CAMERA_POSITION_WORLD - wpos); float cs = clamp(dot(wb, V), 0.0, 1.0);
	float F = 0.045 + 0.90 * apow(1.0 - cs, 3.0);
	vec3 slab = texture(slab_d, uv + n * 0.35).rgb; float tone = 0.55 + 0.9 * (mac.g * 0.6 + mac2.r * 0.4);
	vec3 ash = texture(ash_d, p / 2.0).rgb * 0.75;
	float silt = smoothstep(0.55, 0.85, mac2.b * 0.7 + mac.b * 0.5) * 0.35;
	vec3 under = mix(slab * vec3(0.26, 0.29, 0.31), ash * 0.22, silt) * tone * mix(0.35, 1.0, cs) + water_c * 0.5;
	// ash flakes that float and gather along the rim
	vec2 fw = p + (texture(noise, p * 0.037 + 0.2).rg - 0.5) * 1.4; float patch_ = texture(macro_tex, p * 0.061 + 0.6).b * 0.55 + texture(macro_tex, p.yx * 0.023).r * 0.6;
	float fl = texture(noise, fw * 2.3 + vec2(now * 0.002, 0.0) + n * 0.6).r * 0.35 + texture(noise, p.yx * 7.1 + n).g * 0.35 + texture(noise, p * 15.0 + n).b * 0.30; float flakes = smoothstep(0.75 - 0.07 * smoothstep(12.0, 22.0, r) - 0.13 * smoothstep(0.55, 0.80, patch_), 0.82, fl) * (1.0 - dry) * smoothstep(30.0, 8.0, dist);
	vec3 dryc = mix(slab * tone * 0.75, ash, smoothstep(0.75, 1.15, rim + mac2.r * 0.4)); float edge = smoothstep(0.0, 0.5, dry) * smoothstep(1.0, 0.5, dry);
	vec3 alb = mix(under, dryc * mix(0.55, 1.0, dry), dry); alb = mix(alb, vec3(0.17, 0.168, 0.165), flakes * 0.36);
	float wet = (1.0 - dry) * (1.0 - flakes);
	vec2 suv = vec2(SCREEN_UV.x, 1.0 - SCREEN_UV.y); vec3 vn = (VIEW_MATRIX * vec4(wn - vec3(0.0, 1.0, 0.0), 0.0)).xyz; suv += vec2(vn.x, -vn.y) * vec2(0.55, 1.1) * clamp(5.0 / dist, 0.12, 1.0);
	vec3 refl = texture(mirror, clamp(suv, vec2(0.002), vec2(0.998))).rgb;
	ALBEDO = alb * (1.0 - F * wet * 0.9);
	EMISSION = refl * F * wet * planar * gain;
	vec3 sn = texture(slab_n, uv).xyz * 2.0 - 1.0; vec3 fn = normalize(vec3(sn.x, 1.0, -sn.y)); NORMAL = normalize((VIEW_MATRIX * vec4(normalize(mix(wb, fn, dry)), 0.0)).xyz);
	if (fire > 0.001) {
		vec3 rel = normalize(mix(vec3(0.0, 1.0, 0.0), fn, mix(0.75, 1.0, dry)) - vec3(n.x, 0.0, n.y) * 3.0); float lit = 0.22; vec2 dir = r > 0.05 ? c / r : vec2(1.0, 0.0); float in2 = max(ring_r * ring_r - r * r, 0.0);
		for (int i = 0; i < 4; i++) { float b = dot(c, dir); float t = max(sqrt(in2 + b * b) - b, 0.3); lit += max(dot(rel, normalize(vec3(dir.x * t, 1.4 + 0.10 * t, dir.y * t))), 0.0) * 5.0 / (2.0 + t); dir = vec2(-dir.y, dir.x); }
		float flick = 0.86 + 0.28 * texture(noise, vec2(atan(c.y, c.x) * 0.6, now * 0.35)).r;
		EMISSION += (alb + 0.012) * vec3(1.75, 0.76, 0.31) * lit * flick * fire * (1.0 - F * wet);
	}
	ROUGHNESS = mix(mix(0.05, 0.5, planar), mix(0.45, 0.92, dry), clamp(dry + flakes * 0.5, 0.0, 1.0)); SPECULAR = mix(0.5 * (1.0 - planar), 0.4, dry); METALLIC = 0.0;
}
