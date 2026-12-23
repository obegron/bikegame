shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, skip_vertex_transform;
#include "res://assets/shaders/weather.gdshaderinc"

uniform bool snow;
varying float opacity;

void vertex() {
	vec3 world = MODEL_MATRIX[3].xyz;
	vec3 center = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	float range_m = length(center);
	float fade = smoothstep(0.85, 2.8, range_m) * (1.0 - smoothstep(12.0, 18.0, range_m));
	float size = mix(0.65, 1.32, INSTANCE_CUSTOM.w);
	vec3 offset;
	if (snow) {
		offset = VERTEX * size * 0.094;
		opacity = mix(0.62, 1.0, INSTANCE_CUSTOM.z) * precipitation.y;
	} else {
		vec3 fall = normalize(vec3(2.5, -mix(14.0, 21.0, INSTANCE_CUSTOM.w), 0.85));
		vec3 axis = mat3(VIEW_MATRIX) * fall;
		vec3 across = normalize(cross(axis, normalize(center + vec3(0.0, 0.0, 0.001))));
		offset = (across * VERTEX.x * 0.036 - axis * VERTEX.y * 0.51) * size;
		opacity = mix(0.32, 0.69, INSTANCE_CUSTOM.z) * precipitation.x;
	}
	opacity *= fade * exposure_at(world.xz);
	VERTEX = center + offset;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	if (snow) {
		ALBEDO = vec3(0.93, 0.97, 1.0);
		ALPHA = opacity * (1.0 - smoothstep(0.25, 1.0, dot(p, p)));
	} else {
		float taper = smoothstep(-1.0, 0.75, p.y);
		float edge = 1.0 - smoothstep(0.0, 1.0, abs(p.x));
		ALBEDO = vec3(0.75, 0.89, 1.0);
		ALPHA = opacity * edge * (0.18 + 0.82 * taper) * (1.0 - smoothstep(0.77, 1.0, p.y));
	}
}
