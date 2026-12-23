shader_type spatial;
render_mode cull_disabled;
// Painted windows: sky sheen by day, curtains and warm rooms by night.
// COLOR.r and COLOR.g are random per window, INSTANCE_CUSTOM.a per building.
global uniform float p_night;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform vec3 room_warm : source_color = vec3(1.0, 0.66, 0.30);
uniform vec3 room_cool : source_color = vec3(1.0, 0.86, 0.62);
uniform vec3 day_dark : source_color = vec3(0.10, 0.15, 0.19);
uniform float lit_share = 0.62;
uniform float energy = 2.4;
varying flat vec2 id;

void vertex() { id = vec2(fract(COLOR.r * 7.7 + INSTANCE_CUSTOM.a * 13.1), fract(COLOR.g * 5.3 + INSTANCE_CUSTOM.a * 31.7)); }

void fragment() {
	vec2 q = UV;
	float sway = sin(q.y * 9.0 + id.x * 9.0) * 0.015;
	float open = mix(0.12, 0.30, id.y);
	float curtain = smoothstep(open + 0.02, open - 0.02, min(q.x, 1.0 - q.x) + sway + q.y * -0.05);
	float folds = 0.82 + 0.18 * sin(q.x * 85.0);
	vec3 cloth = mix(vec3(0.86, 0.82, 0.74), vec3(0.74, 0.55, 0.45), step(0.7, id.x)) * folds;
	vec3 room = day_dark * mix(1.5, 0.6, q.y);
	ALBEDO = mix(room, cloth * 0.55, curtain * step(0.25, id.x));
	ROUGHNESS = 0.08;
	SPECULAR = 0.75;
	float lit = step(id.y, lit_share) * smoothstep(0.25 + 0.4 * id.x, 0.45 + 0.4 * id.x, p_night);
	vec3 lamp = mix(room_warm, room_cool, id.x);
	float bulb = exp(-6.0 * length((q - vec2(0.5, 0.32)) * vec2(1.0, 0.9)));
	vec3 inside = lamp * (0.45 + 1.6 * bulb) * mix(1.0, 0.75, q.y);
	EMISSION = mix(inside, inside * cloth * 0.8, curtain * step(0.25, id.x)) * lit * energy;
	NORMAL_MAP = vec3(0.5 + (texture(noise_tex, UV * 0.13 + id).g - 0.5) * 0.10, 0.5 + (texture(noise_tex, UV * 0.11 - id).g - 0.5) * 0.10, 1.0);
}
