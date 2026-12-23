shader_type spatial;
render_mode cull_disabled;
// Opaque on purpose: screen-space reflections then mirror the town in it.
uniform sampler2D height_tex : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D noise_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 shallow : source_color = vec3(0.30, 0.68, 0.66);
uniform vec3 deep : source_color = vec3(0.06, 0.27, 0.40);
uniform vec3 foam : source_color = vec3(0.95, 0.97, 0.95);
uniform float depth_range = 7.0;
uniform float chop = 1.0;
uniform float level = 0.0;
uniform float shore_foam = 1.0;
varying vec3 wp;

void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }

void fragment() {
	vec2 p = wp.xz;
	bool inside = max(abs(p.x), abs(p.y)) < 255.0;
	float depth = inside ? level - textureLod(height_tex, (p + 256.5) / 513.0, 0.0).r : 30.0;
	float dist = length(CAMERA_POSITION_WORLD - wp);
	vec4 a = texture(noise_tex, p / 13.0 + TIME * vec2(0.012, 0.007));
	vec4 b = texture(noise_tex, p.yx / 7.3 - TIME * vec2(0.010, 0.014));
	vec4 c = texture(noise_tex, p / 71.0 + TIME * 0.003);
	float e = 0.35;
	float hx = texture(noise_tex, (p + vec2(e, 0.0)) / 13.0 + TIME * vec2(0.012, 0.007)).r - a.r + texture(noise_tex, (p + vec2(e, 0.0)).yx / 7.3 - TIME * vec2(0.010, 0.014)).r - b.r;
	float hz = texture(noise_tex, (p + vec2(0.0, e)) / 13.0 + TIME * vec2(0.012, 0.007)).r - a.r + texture(noise_tex, (p + vec2(0.0, e)).yx / 7.3 - TIME * vec2(0.010, 0.014)).r - b.r;
	vec3 n = normalize(vec3(-hx * chop, 0.22, -hz * chop));
	n = normalize(mix(n, vec3(0.0, 1.0, 0.0), clamp(dist / 420.0, 0.0, 0.82)));
	float d = clamp(depth / depth_range, 0.0, 1.0);
	vec3 col = mix(shallow, deep, smoothstep(0.0, 1.0, sqrt(d)) * mix(0.85, 1.0, c.g));
	col *= mix(0.88, 1.12, smoothstep(0.3, 0.7, a.g * 0.5 + b.g * 0.5));
	float lap = sin(depth * 5.0 - TIME * 1.1 + a.r * 5.0) * 0.5 + 0.5;
	float edge = smoothstep(0.55, 0.0, depth + (b.g - 0.5) * 0.5) + smoothstep(1.5, 0.3, depth) * smoothstep(0.80, 0.95, lap) * step(0.45, b.g);
	float crest = smoothstep(0.76, 0.84, a.g * 0.55 + b.g * 0.45) * 0.35 * chop;
	float f = clamp(edge * shore_foam + crest * smoothstep(0.3, 0.8, chop), 0.0, 1.0);
	ALBEDO = mix(col, foam, f);
	ROUGHNESS = mix(0.07, 0.7, f);
	SPECULAR = 0.6;
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
