shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
// Ground of the level. COLOR = weights (r ash, g cobble, b wet mud, a flagstones), the rest is soil; steep parts turn to rock (triplanar).
// Heights interlock at the borders, layers without weight are never sampled, ash gathers in the joints.
uniform sampler2D soil_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D ash_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ash_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D cobble_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cobble_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cobble_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D mud_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mud_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D flag_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D flag_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D flag_h : filter_linear_mipmap, repeat_enable;
uniform sampler2D cliff_d : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D cliff_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform float blend_sharp : hint_range(0.02, 0.5) = 0.13;
uniform float macro_strength : hint_range(0.0, 1.0) = 0.7;
uniform float puddles : hint_range(0.0, 1.0) = 0.85;
uniform vec3 tint : source_color = vec3(0.92);
uniform vec3 ash_tint : source_color = vec3(0.80, 0.79, 0.78);
varying vec3 wpos;
varying vec4 wt;
varying vec3 wng;
void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wt = COLOR;
	wng = NORMAL;
}
vec3 un(vec3 t) { vec2 xy = t.xy * 2.0 - 1.0; return vec3(xy, sqrt(max(0.05, 1.0 - dot(xy, xy)))); }
void fragment() {
	vec2 p = wpos.xz;
	vec3 wg = normalize(wng);
	vec3 mac = texture(macro_tex, p * 0.027).rgb;
	vec3 mac2 = texture(macro_tex, p.yx * 0.15 + 0.4).rgb;
	vec3 mac3 = texture(macro_tex, p * 0.61 + 0.7).rgb;
	float rock = smoothstep(0.80, 0.62, wg.y + (mac2.r - 0.5) * 0.22);
	vec3 alb = vec3(0.0);
	vec3 nm = vec3(0.0);
	float rough = 0.0;
	float pud = 0.0;
	vec3 wn = wg;
	if (rock < 0.995) {
		vec4 c = wt;
		float soil = max(0.0, 1.0 - c.r - c.g - c.b - c.a);
		float w[5];
		w[0] = soil; w[1] = c.r; w[2] = c.g; w[3] = c.b; w[4] = c.a;
		float jit[5];
		jit[0] = mac2.r; jit[1] = mac2.g; jit[2] = mac2.b; jit[3] = mac.b; jit[4] = mac3.r;
		vec2 dx = dFdx(p); vec2 dy = dFdy(p);
		vec2 us = p / 3.0; vec2 ua = p / 2.0; vec2 uc = p / 2.4; vec2 um = p / 2.0; vec2 uf = p / 2.4 + 0.3;
		float h[5];
		float hh[5];
		hh[0] = w[0] > 0.004 ? textureGrad(soil_h, us, dx / 3.0, dy / 3.0).r : 0.0;
		hh[1] = w[1] > 0.004 ? textureGrad(ash_h, ua, dx / 2.0, dy / 2.0).r : 0.0;
		hh[2] = w[2] > 0.004 ? textureGrad(cobble_h, uc, dx / 2.4, dy / 2.4).r : 0.0;
		hh[3] = w[3] > 0.004 ? textureGrad(mud_h, um, dx / 2.0, dy / 2.0).r : 0.0;
		hh[4] = w[4] > 0.004 ? textureGrad(flag_h, uf, dx / 2.4, dy / 2.4).r : 0.0;
		float top = -9.0;
		for (int i = 0; i < 5; i++) {
			h[i] = w[i] > 0.004 ? hh[i] * 0.55 + (w[i] + (jit[i] - 0.5) * 0.4) * 1.35 : -10.0;
			top = max(top, h[i]);
		}
		float s = 0.0;
		for (int i = 0; i < 5; i++) { h[i] = max(h[i] - top + blend_sharp, 0.0); s += h[i]; }
		for (int i = 0; i < 5; i++) { h[i] /= s; }
		if (h[0] > 0.004) { alb += textureGrad(soil_d, us, dx / 3.0, dy / 3.0).rgb * h[0]; nm += un(textureGrad(soil_n, us, dx / 3.0, dy / 3.0).xyz) * h[0]; rough += 0.95 * h[0]; }
		if (h[1] > 0.004) { alb += textureGrad(ash_d, ua, dx / 2.0, dy / 2.0).rgb * ash_tint * h[1]; nm += un(textureGrad(ash_n, ua, dx / 2.0, dy / 2.0).xyz) * h[1]; rough += 0.98 * h[1]; }
		if (h[2] > 0.004) { alb += textureGrad(cobble_d, uc, dx / 2.4, dy / 2.4).rgb * h[2]; nm += un(textureGrad(cobble_n, uc, dx / 2.4, dy / 2.4).xyz) * h[2]; rough += 0.74 * h[2]; }
		if (h[3] > 0.004) { alb += textureGrad(mud_d, um, dx / 2.0, dy / 2.0).rgb * h[3]; nm += un(textureGrad(mud_n, um, dx / 2.0, dy / 2.0).xyz) * vec3(0.55, 0.55, 1.0) * h[3]; rough += 0.68 * h[3]; }
		if (h[4] > 0.004) { alb += textureGrad(flag_d, uf, dx / 2.4, dy / 2.4).rgb * h[4]; nm += un(textureGrad(flag_n, uf, dx / 2.4, dy / 2.4).xyz) * h[4]; rough += 0.70 * h[4]; }
		// ash dust in the joints of the paving
		float hp = hh[2] * h[2] + hh[4] * h[4];
		float pav = h[2] + h[4];
		float dust = pav * smoothstep(0.62, 0.25, hp / max(pav, 0.01)) * (0.35 + 0.65 * mac.g) * smoothstep(0.2, 0.7, mac2.g + mac3.g * 0.4);
		alb = mix(alb, vec3(0.34, 0.335, 0.33) * (0.7 + 0.5 * mac3.b), dust * 0.75);
		rough = mix(rough, 0.97, dust);
		pud = puddles * smoothstep(0.45, 0.85, h[3]) * smoothstep(0.60, 0.44, mac2.r * 0.7 + mac3.g * 0.3) * smoothstep(0.96, 0.995, wg.y);
		// damp stone around the puddles
		float damp = smoothstep(0.03, 0.25, wt.b) * pav * 0.7;
		alb *= mix(1.0, 0.55, damp); rough = mix(rough, 0.36, damp);
		vec3 t = normalize(vec3(1.0, 0.0, 0.0) - wg * wg.x);
		vec3 bt = normalize(cross(wg, t));
		wn = normalize(t * nm.x + bt * nm.y + wg * max(nm.z, 0.05));
	}
	if (rock > 0.005) {
		vec3 b = abs(wg); b = b * b * b; b /= dot(b, vec3(1.0));
		vec3 q = wpos / 6.4; q += (texture(macro_tex, wpos.xz * 0.013 + wpos.y * 0.017).rgb - 0.5) * 0.9;
		vec3 a = texture(cliff_d, q.zy * vec2(1.0, -1.0)).rgb * b.x + texture(cliff_d, q.xz).rgb * b.y + texture(cliff_d, q.xy * vec2(1.0, -1.0)).rgb * b.z;
		vec3 q2 = wpos.zyx / 17.0 + 0.37; a = a * 0.62 + 0.38 * a * (texture(cliff_d, q2.xy * vec2(1.0, -1.0)).rgb * b.x + texture(cliff_d, q2.zy * vec2(1.0, -1.0)).rgb * b.z + b.y * 0.3) * 4.5;
		vec3 nx = un(texture(cliff_n, q.zy * vec2(1.0, -1.0)).xyz); vec3 nz = un(texture(cliff_n, q.xy * vec2(1.0, -1.0)).xyz);
		vec3 rn = normalize(wg + vec3(0.0, nx.y, nx.x) * b.x * 0.9 + vec3(nz.x, nz.y, 0.0) * b.z * 0.9);
		float up = smoothstep(0.55, 0.95, rn.y + (mac3.r - 0.5) * 0.3) * 0.60;
		a = mix(a * 0.8, vec3(0.235, 0.232, 0.23), up);
		alb = mix(alb, a, rock); wn = normalize(mix(wn, rn, rock)); rough = mix(rough, 0.9, rock); pud *= 1.0 - rock;
	}
	float tone = mix(1.0, 0.50 + 1.0 * (mac.r * 0.55 + mac2.g * 0.45), macro_strength);
	// far slopes: ash and earth drift towards one value, otherwise the hill turns spotted
	float lum = dot(alb, vec3(0.3, 0.6, 0.1)); alb *= mix(1.0, apow(0.15 / max(lum, 0.02), 0.45), smoothstep(22.0, 75.0, length(VERTEX)));
	alb *= tint * tone * mix(1.0, 0.30, pud);
	ALBEDO = alb;
	NORMAL = normalize((VIEW_MATRIX * vec4(mix(wn, vec3(0.0, 1.0, 0.0), pud), 0.0)).xyz);
	ROUGHNESS = mix(rough, 0.21, pud);
	SPECULAR = mix(0.30, 0.10, pud); // water is 2 percent; a sharper film burned a white hole into the picture under the eclipse
}
