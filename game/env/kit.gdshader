shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// World-kit surface. COLOR.rgb = baked AO * grime, COLOR.a = edge wear (see docs/ENVKIT.md).
// Ash settles on up-facing parts in WORLD space, so rotated or fallen pieces stay correct.
group_uniforms base;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform vec3 tint : source_color = vec3(1.0);
uniform float uv_scale = 1.0;
uniform float normal_strength : hint_range(0.0, 2.0) = 1.0;
uniform float rough_mul : hint_range(0.0, 2.0) = 1.0;
uniform float metal_mul : hint_range(0.0, 1.0) = 1.0;
uniform float specular_level : hint_range(0.0, 1.0) = 0.4;
group_uniforms weathering;
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform sampler2D ash_tex : filter_linear_mipmap, repeat_enable, hint_default_black;
uniform float macro_strength : hint_range(0.0, 1.0) = 0.45;
uniform float ash : hint_range(0.0, 1.0) = 0.55;
uniform vec3 ash_color : source_color = vec3(0.47, 0.465, 0.46);
uniform float ash_scale = 0.35;
uniform float wear : hint_range(0.0, 1.0) = 0.35;
uniform float wet : hint_range(0.0, 1.0) = 0.0;

varying vec3 wpos;

void vertex() {
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = UV * uv_scale;
	vec3 alb = texture(albedo_tex, uv).rgb * tint;
	vec3 orm = texture(orm_tex, uv).rgb;
	vec3 nm = texture(normal_tex, uv).xyz * 2.0 - 1.0;
	nm.xy *= normal_strength;
	nm.z = sqrt(max(0.05, 1.0 - dot(nm.xy, nm.xy)));
	vec3 geo = normalize(NORMAL);
	vec3 n = normalize(TANGENT * nm.x + BINORMAL * nm.y + geo * nm.z);
	vec3 wn = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 wg = normalize((INV_VIEW_MATRIX * vec4(geo, 0.0)).xyz);
	// large-scale tone variation hides the texture repeat (planar on the dominant axis)
	vec3 b = abs(wg);
	vec2 mp = b.y > max(b.x, b.z) ? wpos.xz : (b.x > b.z ? wpos.zy : wpos.xy);
	vec3 mac = texture(macro_tex, mp * 0.045).rgb;
	vec3 mac2 = texture(macro_tex, mp * 0.21 + 0.37).rgb;
	float tone = mix(1.0, 0.62 + 0.76 * (mac.r * 0.6 + mac2.g * 0.4), macro_strength);
	alb *= COLOR.rgb * tone;
	float e = COLOR.a * wear * smoothstep(0.25, 0.7, mac2.b);
	alb = mix(alb, alb * 1.7 + 0.015, e);
	float rough = clamp(orm.g * rough_mul, 0.04, 1.0);
	float metal = orm.b * metal_mul;
	// wetness: darker, glossier, strongest in low macro areas and on flat ground
	float w = wet * smoothstep(0.75, 0.35, mac.g * 0.7 + mac2.r * 0.3) * mix(0.55, 1.0, clamp(wn.y, 0.0, 1.0));
	alb *= mix(1.0, 0.52, w);
	rough = mix(rough, 0.18, w * 0.85);
	// ash fall
	float m = texture(ash_tex, wpos.xz * ash_scale).r * 0.6 + texture(ash_tex, wpos.xz * ash_scale * 0.23).r * 0.4;
	float a = ash * smoothstep(0.62, 1.05, wn.y * 0.72 + m * 0.42) * smoothstep(0.15, 0.55, wg.y) * (1.0 - w * 0.8);
	alb = mix(alb, ash_color * (0.55 + 0.45 * COLOR.g), a);
	rough = mix(rough, 0.97, a);
	metal *= 1.0 - a;
	NORMAL = normalize(mix(n, geo, a * 0.55));
	ALBEDO = alb;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = specular_level;
	AO = orm.r;
	AO_LIGHT_AFFECT = 0.35;
}
