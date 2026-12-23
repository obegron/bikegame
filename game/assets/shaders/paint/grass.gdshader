shader_type spatial;
render_mode cull_disabled, shadows_disabled, specular_disabled;
#include "ground.gdshaderinc"
global uniform vec3 p_focus;
global uniform float p_snow;
uniform float extent = 84.0;
uniform float inner = 0.0;
uniform float blade = 0.42;
uniform float tip_light = 1.45;
uniform float wind = 1.0;
varying vec3 tone;
varying vec3 up_n;

void vertex() {
	vec2 cell = MODEL_MATRIX[3].xz;
	vec2 w = cell + floor((p_focus.xz - cell) / extent + 0.5) * extent;
	float r = hash12(w * 7.31 + 3.7);
	float r2 = hash12(w * 3.17 + 91.0);
	float dist = length(w - p_focus.xz);
	vec4 zone = textureLod(zone_tex, map_uv(w), 0.0);
	float s = textureLod(sdf_tex, map_uv(w), 0.0).r;
	float lush = zone.g;
	float keep = step(r, lush) * smoothstep(0.15, 0.9, s - zone.r * 4.0 + r2 * 0.5) * step(max(abs(w.x), abs(w.y)), 254.0) * (1.0 - smoothstep(0.35, 0.6, zone.a));
	float fade = (1.0 - smoothstep(extent * 0.40, extent * 0.495, dist)) * (inner > 0.0 ? smoothstep(inner * 0.8, inner, dist) : 1.0);
	float patchy = textureLod(noise_tex, w / 23.0, 0.0).r;
	float tall = blade * mix(0.55, 1.5, patchy) * mix(0.7, 1.25, r2);
	float h = VERTEX.y;
	vec3 v = VERTEX * vec3(mix(blade, 1.0, 0.45), tall, mix(blade, 1.0, 0.45)) * keep * fade;
	float a = r * 6.283;
	v.xz = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * v.xz;
	float gust = textureLod(noise_tex, w / 60.0 + TIME * vec2(0.035, 0.021) * wind, 0.0).g;
	float bend = h * h * tall * ((gust - 0.35) * 1.1 + 0.07 * sin(TIME * 2.6 + r * 20.0)) * wind;
	v.xz += vec2(0.85, 0.5) * bend;
	float gy = ground_height(w);
	vec3 world = vec3(w.x + v.x, gy + v.y - 0.02, w.y + v.z);
	// The instance transform carries only the cell position.
	VERTEX = world - vec3(cell.x, 0.0, cell.y);
	vec3 base = meadow(w);
	tone = base * mix(0.72, tip_light, h * h) * mix(0.86, 1.12, r2);
	tone = mix(tone, vec3(0.86, 0.80, 0.52) * mix(0.6, 1.1, h), smoothstep(0.80, 0.98, r2) * 0.45);
	tone = mix(tone, vec3(0.88, 0.93, 1.0), p_snow * smoothstep(0.25, 0.8, h));
	float e = 1.2;
	up_n = normalize(vec3(ground_height(w - vec2(e, 0.0)) - ground_height(w + vec2(e, 0.0)), 2.0 * e, ground_height(w - vec2(0.0, e)) - ground_height(w + vec2(0.0, e))));
	NORMAL = up_n;
}

void fragment() {
	ALBEDO = tone;
	ROUGHNESS = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(up_n), 0.0)).xyz);
}

void light() {
	float wrap = clamp(dot(NORMAL, LIGHT) * 0.75 + 0.25, 0.0, 1.0);
	float through = pow(clamp(dot(-VIEW, LIGHT), 0.0, 1.0), 4.0) * 0.8;
	DIFFUSE_LIGHT += (wrap + through) * ATTENUATION * LIGHT_COLOR / PI;
}
