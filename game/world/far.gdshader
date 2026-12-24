shader_type spatial;
render_mode unshaded, shadows_disabled;
float apow(float x, float y) { return pow(abs(x), y); } vec2 apow(vec2 x, vec2 y) { return pow(abs(x), y); } vec3 apow(vec3 x, vec3 y) { return pow(abs(x), y); }   // see pipeline/shader_lint.py
#include "res://world/haze.gdshaderinc"
// Hills, castles and spires on the horizon: silhouettes one step darker than the sky behind them, sinking into the haze at their feet.
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec3 v = wp - CAMERA_POSITION_WORLD; float L = length(v); vec3 d = v / L; float ang = acos(clamp(dot(d, normalize(sun_dir)), -1.0, 1.0));
	float low = 1.0 - smoothstep(-0.10, 0.17, d.y); float dist = smoothstep(80.0, 460.0, L);
	vec3 h = haze(vec3(d.x, 0.0, d.z), ang); vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float edge = apow(1.0 - clamp(dot(n, -d), 0.0, 1.0), 4.0) * clamp(dot(n, normalize(sun_dir)) * 0.7 + 0.3, 0.0, 1.0);
	vec3 c = h * mix(0.12, 0.60, low * dist) * mix(0.75, 1.0, dist) + mix(cold_c, corona_c, exp(-ang * 4.0)) * edge * 0.05 * corona * (1.0 - burn);
	ALBEDO = c * sky_e;
}
