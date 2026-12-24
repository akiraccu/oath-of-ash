// (no apow in here: every shader brings its own, see pipeline/shader_lint.py)
// Shared by the sky, the silhouettes on the horizon and the light shafts, so that air has one colour everywhere. Driven by mood.gd.
uniform vec3 sun_dir = vec3(0.0, 0.3173, -0.9483);
uniform vec3 zenith : source_color = vec3(0.03, 0.045, 0.075);
uniform vec3 horizon : source_color = vec3(0.20, 0.24, 0.30);
uniform vec3 corona_c : source_color = vec3(1.0, 0.78, 0.52);   // light close to the disc
uniform vec3 cold_c : source_color = vec3(0.55, 0.68, 0.90);    // the same light further out, on cloud edges
uniform float corona = 1.0;
uniform float burn : hint_range(0.0, 1.0) = 0.0;
uniform float sky_e = 1.0;
vec3 haze(vec3 d, float ang) { // ash haze standing on the horizon: cold, gilded below the disc
	vec2 a = normalize(d.xz + vec2(1e-5)); vec2 b = normalize(sun_dir.xz); float az = max(dot(a, b), 0.0); az *= az; az *= az;
	vec3 warm = corona_c * (0.018 * az * az * az + 0.10 * exp(-ang * 5.0)) * corona;
	return mix(horizon * (0.72 + 0.28 * az) + warm, vec3(0.034, 0.012, 0.011) * (0.45 + 0.9 * az) + vec3(1.0, 0.20, 0.04) * exp(-ang * 4.2) * 0.075, burn);
}
