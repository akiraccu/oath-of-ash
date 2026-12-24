shader_type canvas_item;
// Status bar: blade-like tips cut parallel to the gilt frame, damage that glows like a struck coal and cools before it falls, heal preview, molten cracks in phase 2.
render_mode unshaded;
uniform vec2 px = vec2(300.0, 14.0); // size in canvas units
uniform float pre = 0.0;             // leading part hidden under the crest, always full
uniform float fill = 1.0; uniform float chunk = 1.0; uniform float ghost = 0.0;
uniform float cool = 0.0;            // 0 the blow has just landed .. 1 burnt out
uniform vec3 lo : source_color = vec3(0.25, 0.02, 0.02); uniform vec3 hi : source_color = vec3(0.62, 0.07, 0.05);
uniform vec3 loss_hot : source_color = vec3(1.0, 0.90, 0.72); uniform vec3 loss_cold : source_color = vec3(0.80, 0.42, 0.17);
uniform float tip_l = 0.0; uniform float tip_r = 0.62; uniform float flash = 0.0; uniform float heat = 0.0; uniform float front = 0.0; uniform float t = 0.0;
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
float bell(float x) { return exp(-x * x); }
void fragment() {
	vec2 p = UV * px; float hv = abs(UV.y - 0.5) * 2.0; float lr = hv * px.y * tip_r; float ll = hv * px.y * tip_l;
	float body = clamp(px.x - lr - p.x + 0.5, 0.0, 1.0) * clamp(p.x - ll + 0.5, 0.0, 1.0);
	float len = px.x - pre; vec3 n = texture(noise, vec2(p.x / 300.0 - t * 0.010, p.y / 70.0 + t * 0.003)).rgb; float fine = texture(noise, vec2(p.x / 90.0, p.y / 34.0) + 0.21).g;
	// every edge keeps the angle of the tip
	float fw = (fill > 0.0004 ? pre + fill * len : -8.0) - lr; float cw = pre + chunk * len - lr; float gw = pre + ghost * len - lr;
	float mf = clamp(fw - p.x + 0.5, 0.0, 1.0); float mc = clamp(cw - p.x + 0.5, 0.0, 1.0) * step(0.0005, chunk - fill); float mg = clamp(gw - p.x + 0.5, 0.0, 1.0);
	// trough: dark iron, shadowed under the upper rim, a thread of light on the lower one
	float ytop = p.y; float ybot = px.y - p.y;
	vec3 c = vec3(0.040, 0.033, 0.030) * (0.65 + 0.7 * n.r) * mix(0.35, 1.0, smoothstep(0.0, px.y * 0.55, ytop)) + vec3(0.055, 0.045, 0.036) * exp(-ybot / 1.1); float al = 0.86;
	// heal preview
	c = mix(c, hi * (0.46 + 0.14 * sin(t * 7.0)) + 0.03, mg * (1.0 - mf)); al = mix(al, 0.94, mg);
	// lost part
	float vs = mix(1.0, 0.45, smoothstep(0.15, 1.0, UV.y)); float k = cool; float grain = (0.70 + 0.44 * n.r) * (1.0 + 0.5 * fine);
	vec3 lc = mix(loss_hot * (0.62 + 0.38 * vs) * mix(1.0, grain, 0.45), loss_cold * vs * grain, smoothstep(0.0, 0.42, k)); lc *= 1.0 - 0.45 * smoothstep(0.55, 1.0, k); lc += loss_hot * 0.55 * exp(-abs(cw - p.x) / 5.0) * (1.0 - 0.6 * k);
	c = mix(c, lc, mc * (1.0 - mf)); al = mix(al, 1.0, mc);
	// living part: deep body, one soft light along the upper third, a bright living edge
	float shade = mix(1.0, 0.30, smoothstep(0.24, 1.0, UV.y)) * mix(0.50, 1.0, smoothstep(0.0, 0.20, UV.y));
	vec3 f = mix(lo, hi, shade) * (0.82 + 0.36 * n.r); f += hi * 0.34 * bell((UV.y - 0.27) / 0.10); f += (hi * 0.55 + 0.05) * exp(-max(fw - p.x, 0.0) / 3.2) * 0.8;
	if (heat > 0.0) {
		float on = heat * smoothstep(0.0, 40.0, front * px.x - p.x + 1.0); float cr = texture(noise, p / 430.0 + vec2(0.0, 0.47)).g; float zone = smoothstep(0.30, 0.66, texture(noise, vec2(p.x / 760.0 + t * 0.006, 0.4)).r); float pul = 0.78 + 0.22 * sin(t * 2.2 + p.x * 0.010 + n.r * 6.0);
		float m = smoothstep(0.16, 0.72, cr) * on * pul * (0.35 + 0.65 * zone); // one layer of long cracks: the length of the bar has to stay readable
		f = mix(f, f * 0.58 + vec3(0.050, 0.004, 0.0) + vec3(0.30, 0.050, 0.004) * zone * (0.55 + 0.45 * n.r) * smoothstep(0.0, 0.9, UV.y), on); f += vec3(1.0, 0.27, 0.04) * m * 0.95 + vec3(1.0, 0.70, 0.30) * m * m * m * 0.75; f += vec3(1.0, 0.45, 0.12) * exp(-max(fw - p.x, 0.0) / 9.0) * on * 0.8;
		f += vec3(1.0, 0.55, 0.16) * exp(-abs(front * px.x - p.x) / 26.0) * heat * step(front, 0.999) * 1.6;
	}
	c = mix(c, f, mf); al = mix(al, 1.0, mf);
	c = mix(c, vec3(0.95, 0.86, 0.66), clamp(flash, 0.0, 1.0) * 0.75);
	COLOR = vec4(c, al * body * COLOR.a);
}
