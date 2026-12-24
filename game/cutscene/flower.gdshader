shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// The one flower. Everything is built here from flat strips: COLOR.r = part (0 petal, .33 stem, .66 leaf, 1 stamen), COLOR.g = angle / turn, COLOR.b = ring; UV.x across, UV.y along.
uniform float grow : hint_range(0.0, 1.0) = 1.0;   // stem out of the ash
uniform float bloom : hint_range(0.0, 1.0) = 1.0;  // bud to open
uniform float height = 0.17;
uniform vec3 petal_a : source_color = vec3(0.96, 0.95, 0.92);
uniform vec3 petal_b : source_color = vec3(1.0, 0.72, 0.42);
uniform vec3 green : source_color = vec3(0.075, 0.13, 0.055);
uniform float glow = 0.35;
varying float part; varying vec2 uvp;
const float TAU2 = 6.2831853;
vec3 stem_at(float s) { // gentle curve, nods a little in the wind
	float w = sin(TIME * 0.9) * 0.010 + sin(TIME * 2.3 + 1.0) * 0.004;
	return vec3(0.022 * s * s + w * s * s, height * grow * s, 0.012 * sin(s * 2.2) - w * 0.5 * s * s);
}
vec3 petal(vec2 q, float a, float ring) {
	float v = q.y; float u = q.x * 2.0 - 1.0;
	float L = mix(0.052, 0.040, ring) * (0.35 + 0.65 * smoothstep(0.0, 0.5, bloom + grow * 0.2));
	float W = mix(0.0165, 0.0130, ring) * sin(3.14159 * clamp(0.06 + v * 0.93, 0.0, 1.0)) * (1.0 - 0.35 * v) * (0.55 + 0.45 * bloom);
	float b = clamp(bloom * 1.25 - ring * 0.25, 0.0, 1.0);
	float base = mix(0.10, mix(1.02, 0.62, ring), b);          // opening angle at the root
	float curl = mix(-0.55, mix(0.62, 0.30, ring), b);         // tips close over the bud, later fall outwards
	float th = base + curl * v;
	float r = 0.003 + L * (sin(base) * v + 0.5 * curl * cos(base) * v * v);
	float z = L * (cos(base) * v - 0.5 * curl * sin(base) * v * v);
	float cup = (1.0 - b * 0.75) * 0.9;
	float x = W * u;
	r -= abs(u) * abs(u) * W * cup; z += u * u * W * 0.35 * b + sin(v * 9.0 + u * 3.0 + a * 5.0) * 0.0006 * b;
	float an = a * TAU2 + (1.0 - b) * v * 0.9;                 // the bud is wound
	return vec3(cos(an) * r - sin(an) * x, z, sin(an) * r + cos(an) * x) + vec3(th * 0.0);
}
vec3 place(vec2 q, vec3 c) {
	if (c.r < 0.2) { vec3 p = petal(q, c.g, c.b); float tilt = 0.42 * bloom; p = vec3(p.x, p.y * cos(tilt) - p.z * sin(tilt), p.y * sin(tilt) + p.z * cos(tilt)); return stem_at(1.0) + p; }
	if (c.r < 0.5) { float a = q.x * TAU2; float r = mix(0.0024, 0.0016, q.y) * (0.4 + 0.6 * grow); return stem_at(q.y) + vec3(cos(a) * r, 0.0, sin(a) * r); }
	if (c.r < 0.8) { float a = c.g * TAU2; float L = 0.085 * smoothstep(0.15, 0.9, grow); float x = (q.x * 2.0 - 1.0) * 0.0075 * sin(3.14159 * clamp(q.y * 0.97 + 0.03, 0.0, 1.0)); float o = L * q.y; vec3 p = vec3(o * (0.55 + 0.35 * q.y), L * (0.95 * q.y - 0.75 * q.y * q.y) + abs(x) * 0.5, x); return stem_at(0.12 + c.b * 0.25) + vec3(cos(a) * p.x - sin(a) * p.z, p.y, sin(a) * p.x + cos(a) * p.z); }
	float a2 = c.g * TAU2; float l = 0.017 * smoothstep(0.3, 0.9, bloom); vec3 g = vec3(cos(a2) * l * (0.25 + 0.4 * q.y) * q.y, l * q.y, sin(a2) * l * (0.25 + 0.4 * q.y) * q.y) + vec3((q.x - 0.5) * 0.0011 * (1.0 + 1.6 * smoothstep(0.8, 1.0, q.y)), 0.0, 0.0);
	float tl = 0.42 * bloom; g = vec3(g.x, g.y * cos(tl) - g.z * sin(tl), g.y * sin(tl) + g.z * cos(tl)); return stem_at(1.0) + g;
}
void vertex() {
	vec3 p = place(UV, COLOR.rgb); float e = 0.02;
	vec3 du = place(vec2(UV.x + (UV.x > 0.5 ? -e : e), UV.y), COLOR.rgb) - p; if (UV.x > 0.5) { du = -du; }
	vec3 dv = place(vec2(UV.x, UV.y + (UV.y > 0.5 ? -e : e)), COLOR.rgb) - p; if (UV.y > 0.5) { dv = -dv; }
	vec3 n = cross(dv, du); VERTEX = p; NORMAL = length(n) > 1e-12 ? normalize(n) : vec3(0.0, 1.0, 0.0);
	part = COLOR.r; uvp = UV;
}
void fragment() {
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	if (part < 0.2) {
		float vein = 0.5 + 0.5 * sin((uvp.x - 0.5) * 46.0 * (1.2 - uvp.y * 0.5)); float mid = smoothstep(0.09, 0.0, abs(uvp.x - 0.5));
		vec3 c = mix(petal_b, petal_a, smoothstep(0.0, 0.55, uvp.y)) * (0.90 + 0.10 * vein) * (1.0 - 0.12 * mid);
		ALBEDO = c; ROUGHNESS = 0.62; SPECULAR = 0.25; BACKLIGHT = c * 0.30; EMISSION = c * petal_b * glow * (0.35 + 0.65 * smoothstep(0.5, 0.0, uvp.y));
	} else if (part < 0.8) { ALBEDO = green * (part > 0.5 ? 1.0 + 0.5 * smoothstep(0.1, 0.0, abs(uvp.x - 0.5)) : 0.85); ROUGHNESS = 0.55; SPECULAR = 0.3; BACKLIGHT = green * 1.2; }
	else { ALBEDO = mix(vec3(0.7, 0.5, 0.2), vec3(1.0, 0.72, 0.18), uvp.y); ROUGHNESS = 0.8; EMISSION = vec3(1.0, 0.6, 0.15) * glow * smoothstep(0.75, 1.0, uvp.y) * 1.5; }
}
