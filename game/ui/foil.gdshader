shader_type canvas_item;
// Worn gilding for big lettering: one calm vertical metal gradient between y0 and y1 (canvas units), grain, optional ember edge while appearing, a slow passing light.
render_mode unshaded;
uniform float y0 = 0.0; uniform float y1 = 100.0; uniform vec3 top : source_color = vec3(0.98, 0.91, 0.74); uniform vec3 mid : source_color = vec3(0.76, 0.60, 0.34); uniform vec3 bot : source_color = vec3(0.34, 0.24, 0.12);
uniform float burn = 0.0; uniform float wear = 0.35; uniform float sweep = -9999.0; uniform vec3 light : source_color = vec3(1.0, 0.86, 0.62); uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
varying vec2 lp;
float bell(float x) { return exp(-x * x); }
void vertex() { lp = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy; } // after the draw transform: scaled and unscaled text must land in the same space
void fragment() {
	float v = clamp((lp.y - y0) / (y1 - y0), 0.0, 1.0); vec3 n = texture(noise, lp / vec2(620.0, 460.0)).rgb; vec3 n2 = texture(noise, lp / 210.0 + 0.37).rgb;
	vec3 g = mix(top, mid, smoothstep(0.0, 0.62, v)); g = mix(g, bot, smoothstep(0.42, 1.05, v));
	g *= 1.0 - wear * (smoothstep(0.45, 0.85, n.r) * 0.65 + n2.g * 0.5) + (n2.b - 0.5) * 0.12;
	float gl = bell((lp.x + (lp.y - y0) * 0.35 - sweep) / 70.0); g = 1.0 - (1.0 - g) * (1.0 - light * gl * 0.62); // screen, not add: gold turns white-hot instead of clipping to green
	float a = COLOR.a;
	if (burn > 0.0) { float m = n.r * 0.7 + n2.r * 0.3; float e = smoothstep(burn - 0.05, burn + 0.08, m * 1.05); g = mix(g, vec3(1.0, 0.42, 0.10) * 1.3, bell((m * 1.05 - burn) / 0.07)); a *= e; }
	COLOR = vec4(COLOR.rgb * g, a);
}
