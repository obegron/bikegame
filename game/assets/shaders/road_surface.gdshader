shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

uniform vec4 base_color : source_color;
uniform float roughness = 0.78;
uniform int paving = 0;
varying vec2 ground;

void vertex() {
	// Anchor the pattern to the island so neighboring meshes share joints.
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	vec3 paint = base_color.rgb;
	if (paving != 0) {
		vec2 cell = ground / (paving == 1 ? vec2(1.0) : vec2(0.52, 0.32));
		float footprint = max(fwidth(cell.x), fwidth(cell.y));
		if (paving == 2) {
			cell.x += 0.5 * mod(floor(cell.y), 2.0);
		}
		vec2 edge = abs(fract(cell + 0.5) - 0.5);
		float joint = 1.0 - smoothstep(0.004, 0.024 + footprint, min(edge.x, edge.y));
		float shade = fract(dot(floor(cell), vec2(0.719, 0.417)));
		float detail = 1.0 - smoothstep(0.06, 0.42, footprint);
		paint *= 0.88 + detail * (0.075 * shade - 0.26 * joint);
	}
	ALBEDO = paint;
	ROUGHNESS = roughness;
	SPECULAR = 0.16;
}
