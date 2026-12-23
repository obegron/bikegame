shader_type spatial;
render_mode cull_disabled;
// Vertex-coloured paint, cloth, metal and lights.
global uniform float p_night;
global uniform float p_wet;
uniform sampler2D noise_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float roughness = 0.6;
uniform float metallic = 0.0;
uniform float cloth = 0.0;
uniform float glow_day = 0.0;
uniform float glow_night = 0.0;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (cloth > 0.0) {
		VERTEX += NORMAL * sin(TIME * 2.0 + wp.x * 1.7 + wp.y * 2.3) * 0.02 * cloth;
	}
}

void fragment() {
	float brush = texture(noise_tex, vec2(wp.x + wp.z, wp.y) / 3.1).g;
	ALBEDO = COLOR.rgb * mix(0.86, 1.1, brush) * mix(1.0, 0.75, p_wet);
	ROUGHNESS = mix(roughness, 0.25, p_wet * 0.7);
	METALLIC = metallic;
	EMISSION = COLOR.rgb * mix(glow_day, glow_night, p_night);
	if (cloth > 0.0) { BACKLIGHT = COLOR.rgb * 0.45; }
}
