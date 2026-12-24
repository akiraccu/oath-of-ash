// Weapon ribbon. The CPU only uploads the sampled blade poses; the arc is rebuilt here with a time-parametrised Catmull-Rom,
// interpolating guard point and blade direction separately so the blade never shortens on fast arcs.
#include "res://vfx/shaders/fx.gdshaderinc"
uniform vec4 pa[48]; uniform vec4 pb[48]; uniform float ps[48]; uniform int n = 0;     // pa = base, time | pb = tip, strength | ps = way of the tip in blade lengths ; index 0 = the blade right now
uniform float life = 0.26; uniform vec4 hot : source_color = vec4(1.0); uniform vec4 mid : source_color = vec4(0.6, 0.7, 0.8, 1.0); uniform vec4 dark : source_color = vec4(0.0);
uniform float energy = 0.6; uniform float lead = 9.0; uniform float inner = 0.35; uniform float erode = 0.7; uniform float streak = 0.6; uniform float rise = 0.0; uniform float flame = 0.0; uniform float refr = 0.0; uniform float shrink = 0.45; uniform float seed = 0.0; uniform float tip_line = 0.5; uniform float lead_k = 0.8; uniform float focus = 1.0; uniform float tip_w = 26.0; uniform float body_e = 1.0; uniform float molten = 0.0;
varying float ag_; varying float st_; varying float vv_; varying float sd; varying vec3 vdir;
vec3 cr(vec3 a, vec3 b, vec3 c, vec3 d, float ta, float tb, float tc, float td, float t) {
	vec3 A = mix(a, b, (t - ta) / (tb - ta)); vec3 B = mix(b, c, (t - tb) / (tc - tb)); vec3 C = mix(c, d, (t - tc) / (td - tc)); vec3 D = mix(A, B, (t - ta) / (tc - ta)); vec3 EE = mix(B, C, (t - tb) / (td - tb)); return mix(D, EE, (t - tb) / (tc - tb));
}
void vertex() {
	float f = UV.x * float(n - 1); int i = clamp(int(f), 0, max(n - 2, 0)); float u = f - float(i); vv_ = UV.y; VERTEX = vec3(0.0); st_ = 0.0; ag_ = 1.0; float ag = 1.0;
	if (n > 2) {
		vec4 b1 = pa[i]; vec4 c1 = pa[i + 1]; vec4 b2 = pb[i]; vec4 c2 = pb[i + 1]; vec4 a1 = i > 0 ? pa[i - 1] : 2.0 * b1 - c1; vec4 a2 = i > 0 ? pb[i - 1] : 2.0 * b2 - c2; vec4 d1 = i + 2 < n ? pa[i + 2] : 2.0 * c1 - b1; vec4 d2 = i + 2 < n ? pb[i + 2] : 2.0 * c2 - b2;
		float t = mix(b1.w, c1.w, u); vec3 base = cr(a1.xyz, b1.xyz, c1.xyz, d1.xyz, -a1.w, -b1.w, -c1.w, -d1.w, -t); vec3 dir = cr(a2.xyz - a1.xyz, b2.xyz - b1.xyz, c2.xyz - c1.xyz, d2.xyz - d1.xyz, -a1.w, -b1.w, -c1.w, -d1.w, -t);
		float L = mix(length(b2.xyz - b1.xyz), length(c2.xyz - c1.xyz), u); dir = normalize(dir) * L; ag = clamp((now - t) / life, 0.0, 1.0); sd = mix(ps[i], ps[i + 1], u); st_ = mix(b2.w, c2.w, u); ag_ = ag;
		float v = mix(shrink * ag, 1.0 + 0.02 * flame, UV.y); vec3 p = base + dir * v; p.y += rise * ag * ag * (0.35 + v); vec3 q = textureLod(noise_tex, p.xz * 0.22 + vec2(p.y * 0.17, now * 0.12), 4.5).rgb - 0.5; p += q * vec3(1.0, 0.7, 1.0) * max(flame, dark.a * 0.7) * ag * L * 0.55;
		VERTEX = (VIEW_MATRIX * vec4(p, 1.0)).xyz; vdir = mat3(VIEW_MATRIX) * normalize(dir);
	}
}
#ifdef REFRACT
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear;
#endif
// All patterns live in arc length (sd), not in time: they stay put in the world while the blade races on, and never smear into wires on fast swings.
void fragment() {
	// MSAA extrapolates varyings outside the triangle: clamp, or pow(negative) = NaN and the glow pass smears it into a white blob
	float vv = clamp(vv_, 0.0, 1.0); float ag = clamp(ag_, 0.0, 1.0); float st = clamp(st_, 0.0, 1.0); float old = 1.0 - ag; float d1 = 1.0 - vv;
	vec4 _q = SCENE_Q; float sf = SOFT(0.04) * NEARFADE; float s1 = texture(noise_tex, vec2(vv * 0.85 + seed, sd * 0.060 + seed)).a; vec2 s23 = texture(noise_tex, vec2(vv * 0.50 + seed * 3.0 + sd * 0.03, sd * 0.15 - ag * 0.12)).rb; float s2 = s23.x;
	st = smoothstep(s1 * 0.60, s1 * 0.60 + 0.40, st);   // the ribbon frays in and out along its fibres, no straight radial cut
	float grain = mix(1.0, 0.22 + 1.40 * s1, streak); float edge = smoothstep(0.0, inner, vv) * smoothstep(1.0, 0.955, vv); float body = edge * mix(0.30, 1.0, apow(vv, 1.0 + 2.0 * focus));
	float er = ag * erode; float keep = smoothstep(er - 0.10, er + 0.22, mix(s2, s1, 0.55) + old * 0.35); float fade = old * old * st * sf; float ld = exp(-ag * lead); vec3 e = vec3(0.0); float al = 0.0; vec3 o = vec3(0.0);
	if (molten > 0.5) {   // scorched air: charcoal streaks behind a thin, broken seam of molten metal that cools and snaps
		float wn = texture(noise_tex, vec2(sd * 0.23 + seed, 0.37 + seed)).r; float wob = (texture(noise_tex, vec2(sd * 0.61 + seed, 0.71)).r - 0.5) * (0.015 + 0.075 * ag); float w = mix(0.005, 0.026, wn * wn) * (1.0 + 0.9 * ag); float q = abs(d1 - 0.024 - wob);
		float gaps = smoothstep(ag * 1.20 - 0.12, ag * 1.20 + 0.14, wn * 0.80 + s1 * 0.30); float seam = exp(-q / w) * gaps; float fil = smoothstep(0.60, 0.92, s1) * smoothstep(0.20, 0.95, vv) * smoothstep(1.0, 0.97, vv) * exp(-ag * 5.0) * smoothstep(0.30, 0.72, s2) * 1.5; float haze = exp(-d1 * 5.0) * smoothstep(1.0, 0.95, vv) * old * old * (0.3 + 0.9 * s1);
		e = (fire_ramp(clamp(seam * mix(0.98, 0.42, ag), 0.0, 1.0)) * seam * 2.1 + fire_ramp(clamp(0.30 + 0.42 * exp(-ag * 9.0) * s1, 0.0, 1.0)) * fil * 0.50 + vec3(0.55, 0.045, 0.008) * haze * 0.16) * energy * st * sf * sqrt(old);
		float sm = smoothstep(ag * 0.85 - 0.05, ag * 0.85 + 0.40, s23.y * 0.55 + s1 * 0.60); al = clamp(dark.a * smoothstep(0.05, inner + 0.25, vv) * smoothstep(1.0, 0.94, vv) * sm * (0.30 + 0.70 * s1) * st * sf * old, 0.0, 1.0); o = e + dark.rgb * al * (0.4 + 1.6 * s1 * s1);
	} else if (flame > 0.5) {   // a sheet of fire torn into tongues: dense at the blade, eaten from the guard side and from behind
		vec2 wp = texture(noise_tex, vec2(vv * 0.42 + seed, sd * 0.13 - ag * 0.25)).rg - 0.45; vec2 fu = vec2(vv * 0.42 + seed, sd * 0.135 - ag * 0.18) + wp * (0.06 + 0.16 * ag); float f = texture(noise_tex, fu).r; float g = texture(noise_tex, fu * 2.7 + 0.37).g; float den = f * 0.66 + g * 0.26 + s1 * 0.22;
		float rag = d1 + (g - 0.4) * 0.10; float pr = smoothstep(0.0, 0.05 + 0.10 * ag, rag); float thr = mix(0.18, 0.86, apow(ag, 0.62)) + apow(d1, 1.4) * mix(0.42, 0.18, ag); float h = clamp((den - thr) * 2.3, 0.0, 1.0) * pr; float ed = exp(-abs(rag - 0.05) * 22.0) * exp(-ag * 9.0) * smoothstep(0.30 + 0.5 * ag, 0.62 + 0.5 * ag, f) * (0.25 + 1.0 * s1);
		float born = mix(0.35, 1.0, smoothstep(0.0, 0.07, ag)); vec3 fl = fire_ramp(clamp(h * mix(0.86, 0.62, ag) + 0.10 * ld, 0.0, 0.90)) * h * (0.35 + 1.05 * h) + fire_ramp(clamp(0.80 - 1.6 * ag, 0.0, 1.0)) * ed * 0.7; e = fl * hot.rgb * energy * born * st * sf * smoothstep(1.0, 0.70, ag); al = clamp(smoothstep(0.02, 0.45, h) * 0.42 * st * sf + dark.a * smoothstep(0.15, 0.6, f) * edge * st * sf * smoothstep(0.10, 0.35, ag) * old * 0.55, 0.0, 1.0); o = e + dark.rgb * al;
	} else {   // steel: a cut of moving light, brightest on the last hand's breadth of the blade
		float a = body * grain * keep * fade; float tl = exp(-d1 * tip_w) * smoothstep(1.0, 0.985, vv) * tip_line * old * smoothstep(ag * 0.9 - 0.10, ag * 0.9 + 0.25, mix(s2, s1, 0.5) + 0.15); vec3 col = mix(mid.rgb, hot.rgb, clamp(ld + tl * 0.6, 0.0, 1.0));
		e = col * energy * (a * body_e * (0.35 + lead_k * ld) + tl * st * sf * (0.30 + 0.80 * s1)); al = clamp(dark.a * edge * st * sf * smoothstep(er * 0.9 - 0.05, er * 0.9 + 0.30, s2 * 0.8 + s23.y * 0.35) * old * (1.0 - 0.75 * ld), 0.0, 1.0); o = e + dark.rgb * al * (0.5 + 1.1 * s2 * s2);
	}
#ifdef REFRACT
	float ra = clamp(edge * st * sf * old * 1.4, 0.0, 1.0); vec2 off = (vec2(s1, s2) - 0.45) * refr * ra / max(1.0, -VERTEX.z * 0.35); vec3 bg = textureLod(screen_tex, SCREEN_UV + off + vdir.xy * refr * 0.35 * ra * (s2 - 0.4), 0.0).rgb; float k = ra * (1.0 - al); o += bg * k; al = al + k;
#endif
	ALBEDO = o; ALPHA = clamp(al, 0.0, 1.0);
}
