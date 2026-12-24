// Stateless particles living in one MultiMesh ring buffer. Per instance:
//   origin = spawn point | basis.x = velocity | basis.y = (birth, life, seed) | basis.z = (size, growth, spin or stretch) | COLOR | CUSTOM = (gravity, drag, extra, variant)
#include "res://vfx/shaders/fx.gdshaderinc"
uniform vec3 wind = vec3(0.35, 0.0, 0.2);
uniform float wind_k = 0.0;
#define P0 MODEL_MATRIX[3].xyz
#define V0 MODEL_MATRIX[0].xyz
#define BIRTH MODEL_MATRIX[1].x
#define LIFE MODEL_MATRIX[1].y
#define SEED MODEL_MATRIX[1].z
#define SIZE MODEL_MATRIX[2].x
#define GROW MODEL_MATRIX[2].y
#define SPIN MODEL_MATRIX[2].z
vec3 glide(vec3 p, vec3 v, float t, float g, float k) {   // drag towards terminal velocity (gravity + wind)
	k = max(k, 0.05); vec3 vt = vec3(0.0, -g, 0.0) / k + wind * wind_k; return p + (v - vt) * (1.0 - exp(-k * t)) / k + vt * t;
}
vec3 bounce(vec3 p, vec3 v, float t, float g, float k, float fl, float rest) {   // ballistic with up to three ground bounces
	vec3 o = p; g = max(g, 0.01); float e = (1.0 - exp(-k * t)) / max(k, 0.01); o.xz += v.xz * e; float h = max(p.y - fl, 0.0); float t1 = (v.y + sqrt(max(v.y * v.y + 2.0 * g * h, 0.0))) / g;
	if (t <= t1 || fl < -9000.0) { o.y = p.y + v.y * t - 0.5 * g * t * t; return o; }
	float u = g * t1 - v.y; float r = t - t1;
	for (int i = 0; i < 3; i++) { u *= rest; float T = 2.0 * u / g; if (r < T) { o.y = fl + u * r - 0.5 * g * r * r; return o; } r -= T; }
	o.y = fl; return o;
}
