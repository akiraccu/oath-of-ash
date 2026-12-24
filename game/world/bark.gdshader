shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Bark for the great tree of the ward: projected from the sides in the tree's own space (about a metre a tile, its scanned skin looked knitted), deep cracks that run up the trunk, moss and ash at the foot. COLOR.rgb = baked AO.
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D ash_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 ash_color : source_color = vec3(0.47, 0.465, 0.46);
uniform float tile = 1.15;
const mat2 TURN = mat2(vec2(0.843, 0.538), vec2(-0.538, 0.843)); // the picture's grain leans by 32 degrees: stand it up
varying vec3 op; varying vec3 on; varying vec3 wpos;
void vertex() { vec3 s = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz)); op = VERTEX * s; on = NORMAL; wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
float crack(vec2 p) { // 0 = deep in a furrow, 1 = on the ridge
	vec2 w = (texture(noise, p * vec2(0.16, 0.10)).rg - 0.5) * vec2(0.34, 0.5); vec2 q = p + w; float a = abs(texture(noise, q * vec2(0.62, 0.070)).r - 0.5) * 2.0; float b = abs(texture(noise, q * vec2(1.35, 0.17) + 0.37).g - 0.5) * 2.0;
	return smoothstep(0.0, 0.26, a) * mix(0.62, 1.0, smoothstep(0.0, 0.24, b));
}
void side(vec2 p, inout vec3 alb, inout vec3 orm, inout vec2 bump, inout float deep, float w) {
	if (w < 0.01) { return; }
	vec2 uv = TURN * p / tile; alb += texture(albedo_tex, uv).rgb * w; orm += texture(orm_tex, uv).rgb * w; vec2 n = texture(normal_tex, uv).xy * 2.0 - 1.0; n = n * TURN;
	float c = crack(p); float e = 0.018; vec2 g = vec2(crack(p + vec2(e, 0.0)) - c, crack(p + vec2(0.0, e)) - c) / e * 0.055; bump += (n * 0.85 - g) * w; deep += c * w;
}
void fragment() {
	vec3 N = normalize(on); vec3 b = abs(N); b = b * b * b * b; b /= b.x + b.y + b.z; float far = smoothstep(5.0, 26.0, -VERTEX.z);
	vec3 alb = vec3(0.0); vec3 orm = vec3(0.0); float deep = 0.0; vec2 bx = vec2(0.0); vec2 by = vec2(0.0); vec2 bz = vec2(0.0);
	side(vec2(op.z, op.y), alb, orm, bx, deep, b.x); side(vec2(op.x, op.z), alb, orm, by, deep, b.y); side(vec2(op.x, op.y), alb, orm, bz, deep, b.z);
	float flat_ = mix(1.0, 0.35, far); vec3 no = normalize(N + (vec3(0.0, bx.y, bx.x) + vec3(by.x, 0.0, by.y) + vec3(bz.x, bz.y, 0.0)) * flat_);
	vec3 mac = texture(macro_tex, vec2(op.x + op.z, op.y) * 0.11).rgb; vec3 mac2 = texture(macro_tex, vec2(op.x - op.z, op.y) * 0.37 + 0.4).rgb;
	alb *= vec3(1.55, 1.42, 1.30) * (0.70 + 0.65 * mac.r) * mix(0.30, 1.0, deep); alb *= COLOR.rgb;
	float foot = smoothstep(1.7, 0.1, op.y + (mac2.g - 0.5) * 1.6); float moss = foot * smoothstep(0.42, 0.62, mac2.r * 0.6 + mac.b * 0.4) * mix(0.35, 1.0, deep); alb = mix(alb, vec3(0.040, 0.046, 0.026) * (0.6 + 0.9 * mac2.b), moss * 0.65);
	vec3 n = normalize((VIEW_MATRIX * vec4(normalize((MODEL_MATRIX * vec4(no, 0.0)).xyz), 0.0)).xyz); vec3 wn = normalize((MODEL_MATRIX * vec4(no, 0.0)).xyz);
	float m = texture(ash_tex, wpos.xz * 0.35).r * 0.6 + texture(ash_tex, wpos.xz * 0.08).r * 0.4; float a = 0.5 * smoothstep(0.62, 1.05, wn.y * 0.72 + m * 0.42) * smoothstep(0.15, 0.55, wn.y); alb = mix(alb, ash_color * 0.8, a);
	ALBEDO = alb; NORMAL = n; ROUGHNESS = clamp(mix(0.82, 0.97, 1.0 - deep) + moss * 0.1, 0.0, 1.0); METALLIC = 0.0; SPECULAR = 0.28; AO = mix(0.45, 1.0, deep) * orm.r; AO_LIGHT_AFFECT = 0.45;
}
