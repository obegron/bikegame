// Shared by people, animals and vehicles: painted colour that sticks to the model.
global uniform float p_night;
global uniform float p_wet;
global uniform float p_snow;
uniform sampler2D noise_tex : filter_linear_mipmap_anisotropic, repeat_enable;
varying vec3 rest;
varying flat float region;

mat2 turn(float a) {
	return mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
}

float brush_at(vec3 p, float size) {
	vec3 n = texture(noise_tex, vec2(p.x + p.z * 0.7, p.y) * size).rgb;
	return n.g * 0.65 + texture(noise_tex, vec2(p.z - p.x * 0.4, p.y) * size * 2.7).g * 0.35;
}
