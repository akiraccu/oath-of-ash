shader_type fog;
// All the mist of the level in one volume: a creeping layer that follows the ground, the filled ravine, thin air above. Numbers come from mood.gd.
uniform sampler2D ground : filter_linear, repeat_disable;      // height of the terrain, metres
uniform vec4 rect = vec4(-60.0, -170.0, 120.0, 350.0);         // x, z, width, depth of that map
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(0.80, 0.86, 0.95);
uniform vec3 glow : source_color = vec3(0.0);                  // the mist gives off a little light of its own, so that it never turns black
uniform float glow_e = 0.0;
uniform float creep = 0.10;                                    // density of the layer on the ground
uniform float creep_h = 0.9;                                   // its height, metres
uniform float air = 0.004;                                     // density of the air at ground level
uniform float air_h = 14.0;
uniform float ravine = 0.09;
uniform float ravine_y = -9.0;
uniform vec4 calm = vec4(0.0, -132.0, 19.0, 0.0);              // x, z, radius, share of the mist left inside: the fighting circle stays clear
void fog() {
	vec3 p = WORLD_POSITION; vec2 uv = (p.xz - rect.xy) / rect.zw; float g = texture(ground, clamp(uv, vec2(0.002), vec2(0.998))).r;
	float t = TIME; float h = p.y - g;
	vec2 w = p.xz * 0.041 + vec2(t * 0.0060, t * 0.0035);
	float n = textureLod(noise, w + p.y * 0.012, 0.0).r * 0.55 + textureLod(noise, w * 2.7 - vec2(t * 0.009, 0.0) + p.y * 0.045, 0.0).g * 0.30 + textureLod(noise, w * 6.1 + vec2(0.0, t * 0.02) + p.y * 0.10, 0.0).b * 0.15;
	float big = textureLod(noise, p.xz * 0.0093 + vec2(t * 0.0012, 0.0), 0.0).a;
	float tall = creep_h * (0.45 + 1.5 * smoothstep(0.36, 0.70, n)) * (0.6 + 0.8 * big);
	float low = creep * exp(-max(h, 0.0) / max(tall, 0.05)) * smoothstep(0.30, 0.66, n * 0.75 + big * 0.35) * smoothstep(-3.0, -0.4, h);
	float r = length(p.xz - calm.xy); low *= mix(calm.w, 1.0, smoothstep(calm.z - 3.0, calm.z + 3.0, r));
	float rav = ravine * smoothstep(ravine_y + 7.0 * n, ravine_y - 9.0, p.y) * (0.45 + 1.1 * n);
	float thin = air * exp(-max(h, 0.0) / air_h) * (0.60 + 0.80 * n);
	DENSITY = low + rav + thin; ALBEDO = tint * mix(1.0, 0.30, rav / max(low + rav + thin, 1e-5)); // the abyss stays dark: it must not glow like snow
	EMISSION = glow * glow_e * (0.35 + low * 6.0 + rav * 1.6);
}
