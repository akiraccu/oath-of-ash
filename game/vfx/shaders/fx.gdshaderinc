// Shared VFX helpers. `now` is the game clock pushed by Vfx (slows with Engine.time_scale, stops with the pause menu).
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
uniform float now = 0.0;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;   // R fbm  G ridges  B cells  A streaks along v
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
float h1(float n) { return fract(sin(n * 127.1 + 3.7) * 43758.5453); }
vec3 h3(float n) { return fract(sin(vec3(n * 127.1 + 1.0, n * 311.7 + 1.3, n * 74.7 + 5.1)) * 43758.5453); }
vec3 fire_ramp(float x) {   // black-body-ish: deep red -> orange -> pale gold (scaled by emission energy outside)
	vec3 c = mix(vec3(0.16, 0.008, 0.001), vec3(0.95, 0.13, 0.012), smoothstep(0.02, 0.38, x));
	c = mix(c, vec3(1.25, 0.42, 0.07), smoothstep(0.32, 0.68, x));
	return mix(c, vec3(1.6, 1.0, 0.48), smoothstep(0.66, 1.0, x));
}
vec3 wobble(float s, float t) {   // cheap pseudo turbulence path
	return vec3(sin(t * 1.9 + s * 41.0) + 0.55 * sin(t * 4.3 + s * 87.0), 0.6 * sin(t * 1.4 + s * 63.0) + 0.4 * sin(t * 3.7 + s * 12.0), cos(t * 1.7 + s * 29.0) + 0.55 * cos(t * 4.7 + s * 51.0));
}
// distance (metres) between this fragment and the opaque scene behind it
#define SCENE_Q (INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0))
#define SOFT(d) clamp((VERTEX.z - _q.z / _q.w) / (d), 0.0, 1.0)
#define NEARFADE clamp((-VERTEX.z - 0.25) / 0.7, 0.0, 1.0)
