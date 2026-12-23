shader_type spatial;
global uniform vec2 precipitation;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 base_color : source_color = vec4(0.38, 0.57, 0.28, 1.0);
uniform vec4 secondary_color : source_color = vec4(0.48, 0.67, 0.34, 1.0);
uniform float detail_mix : hint_range(0.0, 1.0) = 0.18;
uniform float wind_strength : hint_range(0.0, 0.2) = 0.06;
uniform float wind_height : hint_range(0.1, 3.0) = 0.8;
uniform float wind_speed : hint_range(0.0, 4.0) = 1.15;

varying float instance_variation;
varying float leaf_light;


void vertex() {
	float phase = INSTANCE_CUSTOM.r * 6.283185;
	float gust_scale = mix(0.72, 1.0, INSTANCE_CUSTOM.b);
	float height_weight = smoothstep(0.02, wind_height, max(VERTEX.y, 0.0));
	float world_phase = MODEL_MATRIX[3].x * 0.075 + MODEL_MATRIX[3].z * 0.051;
	float broad_gust = sin(TIME * wind_speed + phase + world_phase);
	float fine_gust = sin(TIME * wind_speed * 1.73 + phase * 1.9 + VERTEX.y * 2.2);
	float sway = (broad_gust * 0.72 + fine_gust * 0.28) * wind_strength * gust_scale;
	VERTEX.x += sway * height_weight;
	VERTEX.z += sway * 0.38 * height_weight;
	instance_variation = INSTANCE_CUSTOM.g;
	// Bake soft self-shading into the moving canopy in local space.
	leaf_light = clamp(0.39 + 0.32 * NORMAL.y + 0.41 * height_weight, 0.0, 1.0);
}


void fragment() {
	vec3 cool_tint = vec3(0.84, 0.94, 0.87);
	vec3 warm_tint = vec3(1.06, 1.01, 0.82);
	vec3 tint = mix(cool_tint, warm_tint, instance_variation);
	float blend = detail_mix * (0.53 * instance_variation + 0.47 * leaf_light);
	vec3 detailed_color = mix(base_color.rgb, secondary_color.rgb, blend);
	vec3 light = mix(vec3(0.55, 0.68, 0.73), vec3(1.14, 1.09, 0.98), leaf_light);
	ALBEDO = detailed_color * tint * light;
	float dusting = smoothstep(0.52, 0.82, leaf_light) * precipitation.y;
	ALBEDO = mix(ALBEDO, vec3(0.79, 0.89, 0.99), dusting * 0.93);
	ROUGHNESS = 0.79 - 0.27 * precipitation.x;
}
