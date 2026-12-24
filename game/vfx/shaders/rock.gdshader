// Burning boulder: lumpy black crust, molten joints, hottest at the leading side (lead = local flight direction).
shader_type spatial;
render_mode cull_back;
#include "fx.gdshaderinc"
uniform sampler3D vol : repeat_enable, filter_linear; uniform vec3 lead = vec3(0.0, -1.0, 0.0); uniform float power = 1.0; varying vec3 lp;
void vertex() { lp = normalize(VERTEX); float n = textureLod(vol, lp * 0.55, 0.0).r * 0.7 + textureLod(vol, lp * 1.5 + 0.3, 0.0).r * 0.3; VERTEX *= 0.72 + 0.56 * n; }
void fragment() {
	float n = texture(vol, lp * 1.1 + 0.2).r; float m = texture(vol, lp * 2.6).r; float j = smoothstep(0.075, 0.0, abs(n - 0.5)) * 0.8 + smoothstep(0.045, 0.0, abs(m - 0.5)) * 0.35; float hot = smoothstep(-0.7, 0.9, dot(lp, lead)); vec3 dn = normalize(cross(dFdx(VERTEX), dFdy(VERTEX))); NORMAL = normalize(mix(NORMAL, dn.z < 0.0 ? -dn : dn, 0.75));
	ALBEDO = vec3(0.020, 0.017, 0.016) * (0.6 + m); ROUGHNESS = 0.95; float h = clamp(j * (0.35 + 0.75 * hot) + hot * hot * 0.45 * m, 0.0, 0.95); EMISSION = fire_ramp(h) * h * 4.5 * power;
}
