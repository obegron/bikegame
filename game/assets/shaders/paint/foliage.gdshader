shader_type spatial;
render_mode cull_disabled, alpha_to_coverage, specular_disabled;
uniform sampler2D leaf_tex : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 lit : source_color = vec3(0.56, 0.68, 0.26);
uniform vec3 shade : source_color = vec3(0.13, 0.27, 0.16);
uniform float vary = 0.12;      // hue drift between individual trees
uniform vec3 drift : source_color = vec3(0.8, 0.6, 0.2);
uniform float sway = 1.0;
uniform bool tinted = false;    // vertex colour carries the real colour
global uniform float p_night;
varying float k;
varying vec3 vc;

void vertex() {
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float amount = COLOR.a * sway;
	float gust = textureLod(noise_tex, w.xz / 70.0 + TIME * vec2(0.03, 0.02), 0.0).g - 0.4;
	vec3 push = vec3(0.8, 0.0, 0.45) * gust * 0.55 + vec3(sin(TIME * 1.9 + w.x * 1.3 + w.y), sin(TIME * 2.3 + w.z * 1.7), cos(TIME * 1.7 + w.z * 1.1 + w.y)) * 0.035;
	VERTEX += (inverse(mat3(MODEL_MATRIX)) * push) * amount;
	k = fract(sin(dot(MODEL_MATRIX[3].xz, vec2(12.9898, 78.233))) * 43758.5453);
	vc = COLOR.rgb;
}

void fragment() {
	vec4 t = texture(leaf_tex, UV);
	float mip = textureQueryLod(leaf_tex, UV).x;
	ALPHA = clamp(t.a * (1.0 + mip * 0.22), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.30;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(leaf_tex, 0));
	float tone = clamp(vc.r * (0.42 + t.r * 1.15), 0.0, 1.25);
	vec3 c = tinted ? vc * (0.45 + t.r * 1.15) : mix(shade, lit, smoothstep(0.18, 1.05, tone));
	ALBEDO = mix(c, c * drift * 1.9, vary * (k * 2.0 - 0.6));
	ROUGHNESS = 0.95;
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
}

void light() {
	float wrap = clamp(dot(NORMAL, LIGHT) * 0.62 + 0.38, 0.0, 1.0);
	wrap *= wrap * 0.35 + 0.65;
	float through = pow(clamp(dot(-VIEW, LIGHT), 0.0, 1.0), 3.0) * 0.55;
	DIFFUSE_LIGHT += (wrap + through) * mix(0.10, 1.0, ATTENUATION) * step(0.0001, ATTENUATION + 1.0) * LIGHT_COLOR / PI * (LIGHT_IS_DIRECTIONAL ? 1.0 : ATTENUATION);
}
