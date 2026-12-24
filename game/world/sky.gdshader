shader_type sky;
render_mode use_half_res_pass;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
#include "res://world/haze.gdshaderinc"
// The dead sky over Ilvareth: a black sun in a burning corona, a thin red-gold ring, torn clouds lit from behind, few stars, ash haze on the horizon.
uniform float sun_r = 0.062;
uniform float cover : hint_range(0.0, 1.0) = 0.55;
uniform float stars = 0.6;
uniform float wind = 0.0035;
uniform float ring = 1.0;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform sampler2D clouds : filter_linear_mipmap, repeat_enable;   // pipeline/world_sky.py: sheets, billows, broad cover, wisps
float dens(vec2 p, float l) { // torn sheets: broad cover decides where, billows eat into the edges, wisps trail along the wind
	vec4 a = textureLod(clouds, p * vec2(0.62, 0.80), l); vec4 b = textureLod(clouds, p * vec2(1.9, 2.4) + 0.37, l); float c = textureLod(clouds, p * 6.3 + 0.11, l).g; float big = textureLod(clouds, p * 0.27 + 0.6, l).b;
	float f = a.r * 0.52 + big * 0.42 + b.r * 0.15 + (b.g - 0.5) * 0.13 + (c - 0.5) * 0.07 + (a.a - 0.5) * 0.05;
	return smoothstep(0.815 - cover * 0.58, 0.965 - cover * 0.42, f);
}
vec2 plane(vec3 d) { return d.xz / (max(d.y, 0.0) + 0.17) * 0.155; }
void sky() {
	vec3 d = normalize(EYEDIR); vec3 s = normalize(sun_dir); float fr = dot(d, s); float ang = acos(clamp(fr, -1.0, 1.0)); float y = max(d.y, 0.0);
	if (AT_HALF_RES_PASS || AT_CUBEMAP_PASS) {
		float l = AT_CUBEMAP_PASS ? 3.0 : 0.0; vec2 T = vec2(TIME * wind, TIME * wind * 0.35); vec2 cp = plane(d) + T; vec2 sp = plane(s) + T;
		vec3 hz = haze(d, ang);
		vec3 col = mix(hz, zenith, apow(smoothstep(-0.02, 0.62, y), 0.50));
		// the glow around the disc, cut into shafts by the clouds between the eye and the light
		float occ = 0.0; for (int i = 1; i <= 5; i++) { occ += dens(mix(cp, sp, float(i) / 6.0), max(l, 1.5)); } occ /= 5.0;
		float shaft = mix(1.25, 0.35, occ);
		vec3 glow = mix(cold_c * 0.75, corona_c, exp(-ang * 4.2)) * (exp(-ang * 2.4) * 0.040 + exp(-ang * 8.0) * 0.26) * corona * shaft;
		glow *= 1.0 + 0.35 * smoothstep(0.016, 0.0, abs(ang - 0.385)) * smoothstep(0.05, 0.25, y); // a pale halo, 22 degrees around the disc
		vec3 fire = vec3(1.0, 0.20, 0.035);
		col += mix(glow, fire * (exp(-ang * 2.6) * 0.024 + exp(-ang * 8.5) * 0.20) * corona * shaft, burn);
		if (d.y > -0.03) {
			float a = dens(cp, l); vec2 to = sp - cp; float L = length(to); to /= max(L, 1e-3); float st = min(L, 0.075) / 4.0;
			float od = 0.0; for (int i = 1; i <= 4; i++) { od += dens(cp + to * st * float(i), l + float(i) * 0.4); }
			float thru = exp(-od * 0.85); float edge = a * (1.0 - a) * 4.0; float near = exp(-ang * 4.4); float mid = exp(-ang * 1.7);
			float hg = 0.62 * near + 0.10 * mid;
			vec3 lit = mix(cold_c, corona_c, exp(-ang * 5.0));
			vec3 body = zenith * 0.30 + hz * 0.09;                                        // the unlit belly
			vec3 c = body + lit * corona * hg * (thru * 0.62 + edge * thru * 1.25 + 0.03) + cold_c * (edge * thru * 0.085 + thru * a * 0.010) * (1.0 - burn);
			float veins = smoothstep(0.52, 0.70, textureLod(clouds, cp * 2.9 + vec2(0.0, T.x * 2.0), l).a) * smoothstep(0.35, 0.75, textureLod(clouds, cp * 0.9 + 0.3, l).r);
			vec3 cb = vec3(0.0085, 0.0058, 0.0068) + fire * (near * 0.80 + mid * 0.10) * (thru * 0.20 + edge * thru * 1.45) + vec3(1.0, 0.13, 0.02) * veins * edge * (0.06 + 0.55 * mid);
			c = mix(c, cb, burn);
			float show = a * 0.96 * smoothstep(-0.02, 0.09, d.y) * mix(1.0, smoothstep(sun_r * 1.02, sun_r * 4.2, ang), 0.62);
			col = mix(col, c, show); ALPHA = show;
		}
		col = mix(col, hz, exp(-max(d.y, 0.0) * 13.0) * 0.75);
		COLOR = max(col, vec3(0.0)) * sky_e;
	} else {
		vec4 q = HALF_RES_COLOR; vec3 col = q.rgb; float open_ = 1.0 - clamp(q.a, 0.0, 1.0);
		if (stars > 0.0 && d.y > 0.03) {
			vec3 g = d * 210.0; vec3 id = floor(g); vec3 f = fract(g) - 0.5; float h = fract(sin(dot(id, vec3(12.9898, 78.233, 37.719))) * 43758.5453); float h2 = fract(h * 977.0);
			vec3 off = (vec3(h2, fract(h2 * 71.0), fract(h2 * 131.0)) - 0.5) * 0.5;
			col += mix(vec3(0.70, 0.82, 1.0), vec3(1.0, 0.88, 0.72), step(0.8, h2)) * step(0.9972, h) * smoothstep(0.20, 0.0, length(f - off)) * (0.35 + 1.1 * h2 * h2) * (0.75 + 0.25 * sin(TIME * (0.6 + h2 * 2.0) + h * 900.0)) * stars * open_ * open_ * smoothstep(0.08, 0.42, d.y) * smoothstep(0.16, 0.45, ang) * (1.0 - burn);
		}
		if (fr > 0.55) {
			vec3 r = normalize(cross(s, vec3(0.0, 1.0, 0.0))); vec3 u = cross(r, s);
			vec2 p = vec2(dot(d, r), dot(d, u)) / (sun_r * fr); float lm = length(p); float x = max(lm, 1.0); float aa = 0.010 + fwidth(lm) * 0.9; float black = smoothstep(1.0 + aa, 1.0 - aa, lm);
			float an = atan(p.y, p.x) / TAU; float t = TIME; float h = x - 1.0;
			// streamers: a few long ones, many fine ones, slowly breathing
			float n1 = textureLod(noise, vec2(an * 2.0, 0.21 + t * 0.0016), 1.0).r; float n2 = textureLod(noise, vec2(an * 5.0, 0.63 - t * 0.0021 + h * 0.012), 1.0).g; float n3 = textureLod(noise, vec2(an * 13.0, 0.4 + t * 0.003 + h * 0.03), 0.0).b;
			float ray = smoothstep(0.34, 0.72, n1) * 1.15 + smoothstep(0.38, 0.75, n2) * 0.55; float fine = 0.62 + 0.76 * n3;
			float cor = exp(-h * 9.0) * 1.15 + apow(1.0 / x, 4.6 - 2.0 * clamp(ray, 0.0, 1.0)) * (0.16 + 0.62 * ray) * fine;
			// the burning edge: tongues that climb out of the ring
			float f1 = textureLod(noise, vec2(an * 6.0 + h * 0.10, h * 0.55 - t * 0.030), 0.0).r; float f2 = textureLod(noise, vec2(an * 17.0 - h * 0.2, h * 1.1 - t * 0.055 + 0.4), 0.0).g; float reach = 0.045 + 0.30 * smoothstep(0.50, 0.80, n1) + 0.30 * burn;
			float tongue = smoothstep(0.42, 0.72, f1 * 0.62 + f2 * 0.42 + 0.20 - h / reach * 0.42) * smoothstep(reach * 1.5, 0.0, h);
			vec3 pearl = mix(corona_c, vec3(1.0, 0.95, 0.88), exp(-h * 5.0) * 0.75); pearl = mix(pearl, mix(corona_c, cold_c, 0.55), smoothstep(0.6, 4.0, h));
			vec3 molten = mix(vec3(1.0, 0.17, 0.025), vec3(1.0, 0.62, 0.24), exp(-h * 6.0));
			vec3 cc = mix(pearl * 0.95, molten * 1.25, burn) * cor * corona;
			cc += mix(vec3(1.0, 0.24, 0.045), vec3(1.0, 0.60, 0.22), tongue * exp(-h * 9.0)) * tongue * (0.85 + 1.6 * burn) * ring;
			cc *= mix(0.45, 1.0, open_);
			col += cc * (1.0 - black);
			col = mix(col, vec3(0.0), black);
			float rim = smoothstep(0.030 + aa, 0.0, abs(lm - 1.012)); col += mix(vec3(1.0, 0.27, 0.055), vec3(1.0, 0.56, 0.20), smoothstep(0.35, 0.7, f2)) * rim * (1.7 + 0.9 * n3 + 0.7 * burn) * ring * mix(0.65, 1.0, open_);
		}
		COLOR = max(col, vec3(0.0));
	}
}
