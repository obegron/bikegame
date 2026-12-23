shader_type spatial;
render_mode cull_disabled;
// One painted-surface shader for every opaque kit material.
global uniform float p_wet;
global uniform float p_snow;
uniform sampler2D tone_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D normal_tex : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
uniform sampler2D noise_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec2 scale = vec2(0.3);
uniform float strength = 1.0;
uniform float normal_depth = 0.8;
uniform float roughness = 0.85;
uniform float metallic = 0.0;
uniform int mode = 0; // 0 uniform tint, 1 per-instance wall colour, 2 accent picked by instance seed
uniform vec3 accent_a : source_color = vec3(0.2, 0.42, 0.38);
uniform vec3 accent_b : source_color = vec3(0.25, 0.36, 0.52);
uniform vec3 accent_c : source_color = vec3(0.55, 0.26, 0.18);
uniform float grime = 0.0;
uniform float emission_night = 0.0;
global uniform float p_night;
uniform vec3 street_glow = vec3(0.0); // lamplight thrown back by the street after dark
varying vec3 base;
varying vec3 wp;
varying float local_y;
varying vec3 wn;

void vertex() {
	base = tint;
	if (mode == 1 && dot(INSTANCE_CUSTOM.rgb, vec3(1.0)) > 0.01) {
		base = pow(INSTANCE_CUSTOM.rgb, vec3(2.2));
	} else if (mode == 2) {
		float k = fract(INSTANCE_CUSTOM.a * 7.13);
		base = k < 0.34 ? accent_a : (k < 0.67 ? accent_b : accent_c);
	}
	base *= COLOR.rgb;
	local_y = VERTEX.y;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec4 t = texture(tone_tex, UV * scale);
	vec3 col = base * mix(vec3(1.0), t.rgb * 2.0, strength);
	vec4 broad = texture(noise_tex, vec2(wp.x + wp.z, wp.y) / 11.0);
	col *= mix(vec3(0.90, 0.91, 0.95), vec3(1.07, 1.05, 1.0), broad.g);
	if (grime > 0.0) {
		float foot = smoothstep(1.6, 0.0, local_y + (broad.g - 0.5) * 1.6);
		float streak = smoothstep(0.55, 0.9, texture(noise_tex, vec2((wp.x + wp.z) / 2.6, wp.y / 19.0)).g);
		col = mix(col, col * vec3(0.66, 0.64, 0.62), (foot * 0.75 + streak * 0.28) * grime);
	}
	float up = smoothstep(0.35, 0.75, wn.y);
	col *= mix(1.0, 0.62, p_wet * mix(0.45, 1.0, up));
	ROUGHNESS = mix(roughness, 0.22, p_wet * mix(0.25, 0.8, up));
	ALBEDO = col;
	METALLIC = metallic;
	SPECULAR = 0.4;
	NORMAL_MAP = texture(normal_tex, UV * scale).rgb;
	NORMAL_MAP_DEPTH = normal_depth;
	EMISSION = col * emission_night + col * street_glow * p_night * mix(0.30, 1.0, exp(-max(local_y, 0.0) * 0.16));
}
