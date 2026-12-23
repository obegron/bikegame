shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;

#include "res://assets/shaders/weather.gdshaderinc"
uniform vec4 base_color : source_color;
uniform float roughness = 0.78;
uniform int paving = 0;
varying vec2 ground;

void vertex() {
	// Anchor the pattern to the island so neighboring meshes share joints.
	ground = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

// One expanding ring per cell. Fade before the ring becomes subpixel.
float splash(vec2 pos, float footprint) {
	vec2 grid = pos * 1.45;
	vec2 id = floor(grid);
	vec3 h = fract(id.xyx * vec3(0.1031, 0.1030, 0.0973));
	h += dot(h, h.yxz + 33.33);
	h = fract((h.xxy + h.yzz) * h.zyx);
	float age = fract(TIME * 1.42 + h.z);
	float radius = length(fract(grid) - mix(vec2(0.22), vec2(0.78), h.xy));
	float band = abs(radius - (0.025 + age * 0.28));
	float ring = 1.0 - smoothstep(0.0, 0.013 + footprint, band);
	return ring * (1.0 - age) * (1.0 - smoothstep(0.02, 0.11, footprint));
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
	if (precipitation.x + precipitation.y > 0.0) {
		float exposed = exposure_at(ground);
		float wet = precipitation.x * exposed;
		float snow = precipitation.y * exposed;
		float pools = sin(dot(ground, vec2(0.87, 0.41))) + sin(dot(ground, vec2(-0.49, 1.67)))
			+ 0.34 * sin(ground.x * 3.13 + sin(ground.y * 3.7));
		float puddle = smoothstep(0.13, 1.0, pools);
		float film = wet * (0.48 + 0.52 * puddle);
		float grazing = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
		ALBEDO *= 1.0 - 0.44 * wet;
		ROUGHNESS = mix(roughness, 0.16, film);
		SPECULAR = mix(0.16, 0.68, film);
		if (wet > 0.0) {
			float pixel = length(fwidth(ground));
			float rings = splash(ground, pixel);
			ALBEDO += vec3(0.59, 0.77, 0.94) * film * (0.24 * grazing + 0.35 * rings);
		}
		// Ploughed lanes retain their markings. Snow gathers on the footpaths.
		float cover = (paving == 0 ? 0.085 : 0.62) + 0.11 * puddle;
		ALBEDO = mix(ALBEDO, vec3(0.76, 0.85, 0.96), cover * snow);
		ROUGHNESS = mix(ROUGHNESS, 0.92, snow * cover);
	}
}
