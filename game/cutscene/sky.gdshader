shader_type sky;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
// The sky of the cutscenes: sun, the black disc that slides over it, corona, diamond ring, torn clouds lit from behind, stars, a horizon of ash, and the moment it all catches fire.
uniform vec3 sun_dir = vec3(0.0, 0.35, -0.94);
uniform float sun_r = 0.040;              // angular radius in radians (film size, not astronomy)
uniform vec2 moon = vec2(3.0, 1.0);       // disc centre in sun radii, right / up as seen from below
uniform float moon_r = 1.035;
uniform float vis : hint_range(0.0, 1.0) = 1.0; // visible share of the sun, set by the script
uniform vec3 sun_c : source_color = vec3(1.0, 0.86, 0.62);
uniform float sun_e = 14.0;
uniform vec3 zenith : source_color = vec3(0.10, 0.13, 0.20);
uniform vec3 horizon : source_color = vec3(0.45, 0.38, 0.30);
uniform float sky_e = 1.0;
uniform vec3 cloud_lit : source_color = vec3(1.0, 0.82, 0.60);
uniform vec3 cloud_dark : source_color = vec3(0.10, 0.10, 0.13);
uniform float cover : hint_range(0.0, 1.0) = 0.5;
uniform float wind = 0.006;
uniform float corona = 1.0;
uniform vec3 corona_c : source_color = vec3(1.0, 0.55, 0.26);
uniform float burn : hint_range(0.0, 1.0) = 0.0;
uniform float wave = -1.0;                // radius (radians) of the burning front that runs over the sky from the sun, < 0 off
uniform float stars = 0.0;
uniform float clear_sun : hint_range(0.0, 1.0) = 0.75; // how far the clouds keep away from the disc
uniform float t_off = 0.0;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;

float fbm(vec2 p, float lod) {
	float a = 0.0;
	a += textureLod(noise, p, lod).r * 0.50;
	a += textureLod(noise, p * 2.13 + 0.31, lod).g * 0.26;
	a += textureLod(noise, p * 4.37 + 0.77, lod).b * 0.15;
	a += textureLod(noise, p * 9.10 + 0.13, lod).r * 0.09;
	return a;
}
float dens(vec2 p, float lod) {
	float w = textureLod(noise, p * 0.31 + 0.5, lod).b;
	return smoothstep(0.62 - cover * 0.34, 0.80 - cover * 0.20, fbm(p, lod) * 0.80 + w * 0.28);
}
void sky() {
	vec3 d = normalize(EYEDIR);
	vec3 s = normalize(sun_dir);
	vec3 r = normalize(cross(s, vec3(0.0, 1.0, 0.0)));
	vec3 u = cross(r, s);
	float fr = dot(d, s);
	vec2 p = vec2(dot(d, r), dot(d, u)) / (sun_r * max(fr, 0.05));
	float q = fr > 0.0 ? length(p) : 99.0;
	float ang = acos(clamp(fr, -1.0, 1.0));
	float y = max(d.y, 0.0);
	float T = TIME + t_off;
	float dark = 1.0 - vis;                 // how far night has fallen
	// air
	vec3 col = mix(horizon, zenith, apow(smoothstep(0.0, 0.75, y), 0.55)) * sky_e;
	float halo = exp(-ang * 3.2) * 0.55 + exp(-ang * 11.0) * 0.9;
	col += sun_c * halo * (0.10 + 0.9 * vis) * sky_e;
	vec3 red = vec3(0.62, 0.085, 0.018);
	float fire = burn;
	if (wave >= 0.0) { fire = max(fire * 0.35, burn * smoothstep(wave, wave - 0.55, ang)); }
	col = mix(col, vec3(0.030, 0.006, 0.004) + red * (exp(-ang * 1.5) * 0.75 + exp(-y * 5.5) * 0.45), fire);
	col *= mix(1.0, 0.20 + 0.80 * vis, 1.0 - fire);
	// stars wake when the light goes
	if (!AT_CUBEMAP_PASS && stars > 0.0 && d.y > 0.02) {
		vec3 g = d * 210.0; vec3 c = floor(g); vec3 f = fract(g) - 0.5;
		float h = fract(sin(dot(c, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		float st = step(0.9965, h) * smoothstep(0.32, 0.0, length(f)) * (0.5 + 0.5 * sin(T * (1.0 + h * 40.0) + h * 900.0));
		col += vec3(0.9, 0.94, 1.0) * st * stars * smoothstep(0.03, 0.30, d.y) * 1.6;
	}
	float blk = 0.0; vec3 rimc = vec3(0.0);
	// sun, black disc, corona
	if (!AT_CUBEMAP_PASS && fr > 0.0) {
		float aa = 0.022;
		vec2 m = p - moon;
		float lm = length(m);
		float disc = smoothstep(1.0 + aa, 1.0 - aa, q);
		float black = smoothstep(moon_r + aa, moon_r - aa, lm);
		float an = atan(m.y, m.x);
		vec2 dir = m / max(lm, 0.001);
		// streamers: angular noise sampled on a circle so that there is no seam
		float n1 = textureLod(noise, dir * 0.115 + vec2(0.21, T * 0.0011), 0.0).r;
		float n2 = textureLod(noise, dir * 0.34 + vec2(T * 0.0017, 0.63) + lm * 0.006, 0.0).g;
		float n3 = textureLod(noise, dir * 0.90 + vec2(0.4, -T * 0.0023) + lm * 0.012, 0.0).b;
		float rays = 0.35 + 1.5 * smoothstep(0.30, 0.78, n1) * (0.55 + 0.75 * n2) + 0.45 * (n3 - 0.5);
		float x = max(lm / moon_r, 1.0);
		float cor = (apow(1.0 / x, 9.0) * 3.2 + apow(1.0 / x, 3.4 - 1.3 * smoothstep(0.4, 0.8, n1)) * 0.95 * rays) * (1.0 - black);
		float show = smoothstep(0.30, 0.0, vis) * corona;
		vec3 cc = mix(corona_c, vec3(1.0, 0.93, 0.84), apow(1.0 / x, 6.0));
		cc = mix(cc, mix(vec3(1.0, 0.20, 0.03), vec3(1.0, 0.72, 0.38), apow(1.0 / x, 5.0)), burn);
		blk = black;
		col += cc * cor * show * 1.5;
		// chromosphere: a hair of red gold
		float ring = smoothstep(0.050, 0.0, abs(lm - moon_r * 1.012)) * show;
		rimc = mix(vec3(1.0, 0.30, 0.12), vec3(1.0, 0.55, 0.18), n3) * ring * (2.2 + 5.0 * burn) * (0.55 + 0.9 * n2);
		// photosphere
		float limb = sqrt(max(0.0, 1.0 - q * q));
		col = mix(col, sun_c * sun_e * (0.55 + 0.45 * limb), disc * (1.0 - black));
		// diamond: the last bead of light flares
		float bead = smoothstep(0.0, 0.004, vis) * smoothstep(0.16, 0.012, vis);
		vec2 bp = -normalize(moon + vec2(1e-4, 0.0)) * 1.0;
		float bd = length(p - bp);
		rimc += vec3(1.0, 0.93, 0.80) * bead * (exp(-bd * bd * 9.0) * 20.0 * (1.0 - 0.75 * black) + exp(-bd * 1.5) * 2.0 * (1.0 - 0.97 * black) + exp(-abs(p.y - bp.y) * 16.0 - abs(p.x - bp.x) * 0.42) * 1.0);
	}
	// clouds: one torn sheet, lit through its edges
	if (d.y > -0.02) {
		float lod = AT_CUBEMAP_PASS ? 3.0 : 0.0;
		vec2 cp = d.xz / (y + 0.16) * 0.155 + vec2(T * wind, T * wind * 0.35);
		vec2 sp = s.xz / (max(s.y, 0.0) + 0.16) * 0.155 + vec2(T * wind, T * wind * 0.35);
		float a = dens(cp, lod);
		vec2 to = normalize(sp - cp + vec2(1e-4)) * 0.022;
		float b = dens(cp + to, lod) * 0.6 + dens(cp + to * 2.4, lod) * 0.4;
		float lit = clamp(1.0 - b * 0.95, 0.0, 1.0);
		float near = exp(-ang * 2.6);
		float edge = a * (1.0 - a) * 4.0;
		vec3 c = cloud_dark * sky_e * (0.55 + 0.45 * vis);
		c += cloud_lit * (lit * (0.20 + 1.3 * near) + edge * near * 1.6) * (0.045 + 0.955 * vis) * sky_e;
		c += corona_c * (edge * 0.9 + lit * 0.35) * near * dark * corona * 0.30;
		float veins = smoothstep(0.50, 0.68, textureLod(noise, cp * 2.7 + vec2(0.0, T * 0.004), lod).g);
		float under = (0.25 + 0.75 * exp(-ang * 1.1)) * (lit * 0.55 + edge * 0.7 + veins * 0.75);
		c = mix(c, vec3(0.018, 0.007, 0.006) + vec3(1.0, 0.17, 0.028) * under * 0.95 + vec3(1.0, 0.62, 0.22) * veins * edge * near * 2.0, fire);
		if (wave >= 0.0) { c += vec3(1.0, 0.45, 0.12) * exp(-abs(ang - wave) * 13.0) * (0.3 + lit) * 2.4 * burn; }
		float keep = mix(1.0, smoothstep(sun_r * 1.25, sun_r * 6.0, ang), clear_sun) * smoothstep(sun_r * 1.04, sun_r * 1.5, ang);
		col = mix(col, c, a * 0.94 * keep * smoothstep(-0.01, 0.10, d.y));
	}
	// ash haze on the horizon
	vec3 hz = mix(horizon * (0.30 + 0.70 * vis) * sky_e, vec3(0.34, 0.055, 0.016), fire);
	col = mix(col, hz, exp(-max(d.y, 0.0) * 9.0) * 0.85 * smoothstep(sun_r * 0.98, sun_r * 1.3, ang));
	col = mix(col, vec3(0.0030, 0.0022, 0.0020), blk * mix(1.0, smoothstep(1.022, 0.978, q), smoothstep(0.30, 0.92, vis))) + rimc; // by daylight a new moon is only seen where it covers the sun
	COLOR = max(col, vec3(0.0));
}
