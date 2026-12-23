shader_type spatial;
render_mode cull_disabled, shadows_disabled, specular_disabled;
#include "ground.gdshaderinc"
global uniform vec3 p_focus;
uniform float extent = 48.0;
uniform bool petals = false;
uniform float in_fields = 1.0;
uniform float in_wild = 1.0;
uniform vec3 wild_a : source_color = vec3(0.95, 0.90, 0.75);
uniform vec3 wild_b : source_color = vec3(0.90, 0.35, 0.40);
varying vec3 tone;

void vertex() {
	vec2 cell = MODEL_MATRIX[3].xz;
	vec2 w = cell + floor((p_focus.xz - cell) / extent + 0.5) * extent;
	vec4 zone = textureLod(zone_tex, map_uv(w), 0.0);
	float s = textureLod(sdf_tex, map_uv(w), 0.0).r;
	float r = hash12(w * 5.13 + 1.7);
	float r2 = hash12(w * 9.77 + 40.0);
	float field = step(0.5, zone.a);
	vec2 row = vec2((floor(w.x / 0.45) + 0.5) * 0.45, w.y);
	w = mix(w, row + vec2((r - 0.5) * 0.10, 0.0), field);
	float wild = step(0.90, r) * step(0.52, textureLod(noise_tex, w / 41.0 + 0.6, 0.0).r) * step(0.6, zone.g) * step(1.0, s - zone.r * 4.0);
	float keep = max(field * step(0.1, r) * in_fields, wild * (1.0 - field) * in_wild);
	float dist = length(w - p_focus.xz);
	float size = keep * (1.0 - smoothstep(extent * 0.42, extent * 0.495, dist)) * mix(0.85, 1.25, r2) * mix(1.0, 1.15, field);
	vec3 v = VERTEX * size;
	float a = r2 * 6.283;
	v.xz = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * v.xz;
	float gust = textureLod(noise_tex, w / 60.0 + TIME * vec2(0.035, 0.021), 0.0).g;
	v.xz += vec2(0.85, 0.5) * v.y * v.y * ((gust - 0.4) * 1.3 + 0.12 * sin(TIME * 2.2 + r * 12.0));
	VERTEX = vec3(w.x + v.x, ground_height(w) + v.y, w.y + v.z) - vec3(cell.x, 0.0, cell.y);
	vec3 bloom = mix(mix(wild_a, wild_b, step(0.95, r)), field_color(w), field);
	tone = petals ? bloom * COLOR.rgb * mix(0.85, 1.12, r2) : mix(vec3(0.20, 0.36, 0.14), vec3(0.34, 0.52, 0.22), r2) * COLOR.rgb;
	NORMAL = normalize(NORMAL + vec3(0.0, 1.2, 0.0));
}

void fragment() {
	ALBEDO = tone;
	ROUGHNESS = 0.9;
	if (!FRONT_FACING) { NORMAL = -NORMAL; }
}

void light() {
	float wrap = clamp(dot(NORMAL, LIGHT) * 0.7 + 0.3, 0.0, 1.0);
	float through = pow(clamp(dot(-VIEW, LIGHT), 0.0, 1.0), 3.0) * 0.9;
	DIFFUSE_LIGHT += (wrap + through) * ATTENUATION * LIGHT_COLOR / PI;
}
