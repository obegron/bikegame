// Shared by terrain and grass, so blades always grow out of their own colour.
uniform sampler2D height_tex : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D sdf_tex : filter_linear, repeat_disable, hint_default_white;
uniform sampler2D splat_tex : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D zone_tex : filter_linear, repeat_disable, hint_default_black;
uniform sampler2D noise_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 grass_a : source_color = vec3(0.42, 0.60, 0.22);
uniform vec3 grass_b : source_color = vec3(0.60, 0.70, 0.27);
uniform vec3 grass_c : source_color = vec3(0.24, 0.46, 0.22);
uniform vec3 field_a : source_color = vec3(0.85, 0.2, 0.25);
uniform vec3 field_b : source_color = vec3(0.98, 0.8, 0.25);
uniform vec3 field_c : source_color = vec3(0.95, 0.55, 0.7);
uniform vec3 field_d : source_color = vec3(0.98, 0.96, 0.9);
uniform float field_band = 7.0;
uniform float paddy = 0.0; // fields stand in water
const float HALF = 256.0;

float ground_height(vec2 p) {
	return textureLod(height_tex, (p + HALF + 0.5) / 513.0, 0.0).r;
}
vec2 map_uv(vec2 p) { return (p + HALF) / 512.0; }

vec3 meadow(vec2 p) {
	float broad = textureLod(noise_tex, p / 170.0, 0.0).r;
	float mid = textureLod(noise_tex, p / 47.0 + 0.37, 0.0).r;
	vec3 c = mix(grass_a, grass_b, smoothstep(0.35, 0.75, broad));
	return mix(c, grass_c, smoothstep(0.52, 0.82, mid) * 0.75);
}

vec3 field_color(vec2 p) {
	float k = mod(floor(p.x / field_band), 4.0);
	return k < 0.5 ? field_a : (k < 1.5 ? field_b : (k < 2.5 ? field_c : field_d));
}
float hash12(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}
