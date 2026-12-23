shader_type spatial;
#include "ground.gdshaderinc"
global uniform float p_wet;
global uniform float p_snow;
uniform sampler2D road_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D road_n : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
uniform sampler2D walk_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D walk_n : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
uniform sampler2D path_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D path_n : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
uniform sampler2D rock_a : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_n : filter_linear_mipmap_anisotropic, repeat_enable, hint_normal;
uniform vec3 road_tint : source_color = vec3(0.62, 0.56, 0.50);
uniform vec3 walk_tint : source_color = vec3(0.80, 0.73, 0.62);
uniform vec3 path_tint : source_color = vec3(0.76, 0.63, 0.45);
uniform vec3 rock_tint : source_color = vec3(0.64, 0.58, 0.52);
uniform vec3 sand_tint : source_color = vec3(0.90, 0.79, 0.58);
uniform vec3 kerb_tint : source_color = vec3(0.86, 0.82, 0.74);
uniform float road_scale = 0.33;
uniform float walk_scale = 0.30;
uniform float grassy = 1.0; // 0 turns open ground to sand
uniform bool far = false;
uniform float water_level = -100.0;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	if (!far) {
		wp.y = ground_height(wp.xz) - (1.0 - UV2.x) * 6.0;
		VERTEX.y = wp.y - MODEL_MATRIX[3].y;
	}
}

void fragment() {
	vec2 p = wp.xz;
	vec3 n = NORMAL;
	vec4 splat = vec4(0.0);
	vec4 zone = vec4(0.0);
	float s = 40.0;
	if (!far) {
		float e = 0.9;
		float hx = ground_height(p + vec2(e, 0.0)) - ground_height(p - vec2(e, 0.0));
		float hz = ground_height(p + vec2(0.0, e)) - ground_height(p - vec2(0.0, e));
		n = normalize(vec3(-hx, 2.0 * e, -hz));
		splat = texture(splat_tex, map_uv(p));
		zone = texture(zone_tex, map_uv(p));
		s = texture(sdf_tex, map_uv(p)).r;
	} else {
		n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	}
	vec4 paint = texture(noise_tex, p / 9.0);
	vec4 fine = texture(noise_tex, p / 2.3 + 0.21);
	float slope = 1.0 - n.y;

	// Open ground
	vec3 col = meadow(p) * mix(0.80, 1.16, paint.g) * mix(0.92, 1.08, fine.g);
	vec3 sand = sand_tint * mix(0.86, 1.10, paint.g) * mix(0.95, 1.05, fine.a);
	col = mix(sand, col, grassy);
	float rough = 0.92;
	vec3 tn = vec3(0.5, 0.5, 1.0);
	float bump = 0.0;
	// Flower fields: soil between rows, banded bloom seen from afar
	float field = smoothstep(0.35, 0.65, zone.a);
	float dist = length(CAMERA_POSITION_WORLD - wp);
	vec3 soil = path_tint * 0.55 * mix(0.8, 1.15, fine.g);
	vec3 bloom = mix(field_color(p) * mix(0.75, 1.1, paint.g), meadow(p) * 0.7, 0.28 + 0.2 * fine.b);
	float row = smoothstep(0.35, 0.65, abs(fract(p.x / 0.9) - 0.5) * 2.0);
	col = mix(col, mix(mix(soil, meadow(p) * 0.6, row * 0.6), bloom, smoothstep(14.0, 38.0, dist)), field);
	float flooded = field * paddy;
	if (flooded > 0.01) {
		vec3 mirror = mix(vec3(0.42, 0.62, 0.74), vec3(0.80, 0.88, 0.90), smoothstep(0.35, 0.65, texture(noise_tex, p / 70.0 + TIME * 0.002).g));
		float open_water = mix(0.75, 0.42, smoothstep(14.0, 60.0, dist)) * (1.0 - row * 0.55);
		col = mix(col, mirror, flooded * open_water);
		rough = mix(rough, 0.16, flooded * open_water);
		col = mix(col, mix(soil, meadow(p), 0.6) * 0.7, smoothstep(0.02, 0.35, field) * (1.0 - smoothstep(0.35, 0.95, field)) * paddy);
	}
	// Beach, tidal sand
	float shore = max(splat.b, smoothstep(1.4, 0.4, wp.y - water_level + (paint.r - 0.5) * 1.2));
	col = mix(col, sand * mix(0.72, 1.0, smoothstep(0.0, 0.5, wp.y - water_level)), shore);
	// Rock on steep ground
	float rocky = clamp(smoothstep(0.24, 0.40, slope + (paint.g - 0.5) * 0.22) + splat.a, 0.0, 1.0);
	if (rocky > 0.01) {
		vec3 b = pow(abs(n), vec3(4.0)); b /= b.x + b.y + b.z;
		float rs = far ? 0.018 : 0.11;
		vec4 rx = texture(rock_a, wp.zy * vec2(1.0, -1.0) * rs); vec4 ry = texture(rock_a, p * rs); vec4 rz = texture(rock_a, wp.xy * vec2(1.0, -1.0) * rs);
		vec4 r = rx * b.x + ry * b.y + rz * b.z;
		float strata = 0.9 + 0.2 * texture(noise_tex, vec2(p.x * 0.01, wp.y * 0.09)).g;
		col = mix(col, rock_tint * r.rgb * 2.0 * strata, rocky);
		if (splat.a > 0.01) { // sea cliffs: tilted beds, dark cracks, lichen near the top
			float bed = wp.y * 0.55 + dot(p, vec2(0.13, 0.09)) + (paint.r - 0.5) * 1.6;
			vec4 face_n = texture(noise_tex, vec2(dot(p, vec2(0.11, 0.08)), bed * 0.16));
			float crack = smoothstep(0.10, 0.0, abs(fract(bed) - 0.5) * face_n.g) + smoothstep(0.045, 0.0, abs(face_n.r - 0.5)) * 0.8;
			vec3 tone = mix(vec3(0.72, 0.70, 0.72), vec3(1.22, 1.14, 1.02), smoothstep(0.35, 0.65, face_n.b));
			col = mix(col, col * tone * (1.0 - 0.62 * clamp(crack, 0.0, 1.0)), splat.a);
			col = mix(col, vec3(0.20, 0.20, 0.19), splat.a * smoothstep(1.5, 0.3, wp.y - water_level) * 0.7);
		}
	}
	float snowfall = p_snow * smoothstep(0.42, 0.22, slope + (paint.g - 0.5) * 0.1) * smoothstep(0.1, 0.7, wp.y - water_level);
	vec3 snow_col = vec3(0.90, 0.94, 1.0) * mix(0.90, 1.03, paint.g);
	col = mix(col, snow_col, snowfall);
	rough = mix(rough, 0.75, snowfall);

	if (!far && s < 7.0) {
		float px = max(fwidth(s), 0.004);
		float town = 1.0 - splat.g;          // paved street versus country path
		float walk_w = zone.r * 4.0;
		float ragged = (paint.g - 0.5) * 1.1 + (fine.g - 0.5) * 0.5;
		// Verge and pavement
		vec4 wa = texture(walk_a, p * walk_scale);
		float edge = walk_w + (fine.g - 0.5) * 0.25;
		float walk = (1.0 - smoothstep(edge - 0.06, edge + 0.06, s)) * step(0.05, walk_w);
		vec3 walk_c = walk_tint * wa.rgb * 2.0;
		walk_c = mix(walk_c, snow_col, p_snow * smoothstep(0.35, 0.75, paint.r + s * 0.12));
		col = mix(col, walk_c, walk);
		tn = mix(tn, texture(walk_n, p * walk_scale).rgb, walk);
		rough = mix(rough, 0.82, walk);
		bump = walk;
		// Roadway
		float s2 = mix(s + ragged, s, town);
		float soft = mix(0.35, px, town);
		float road = 1.0 - smoothstep(-soft, soft, s2);
		vec4 ra = texture(road_a, p * road_scale);
		vec4 pa = texture(path_a, p * 0.42);
		float wear = texture(noise_tex, p / 31.0 + 0.11).g;
		vec3 town_c = road_tint * ra.rgb * 2.0 * mix(0.84, 1.12, wear);
		vec3 path_c = path_tint * pa.rgb * 2.0 * mix(0.82, 1.12, wear);
		float mid = smoothstep(-0.7, -1.5, s) * smoothstep(-2.7, -1.9, s);
		path_c = mix(path_c, meadow(p) * mix(0.8, 1.1, fine.g), smoothstep(0.5, 0.62, fine.g * 0.6 + 0.4 * smoothstep(-1.2, -2.2, s)) * 0.5 * grassy);
		vec3 rc = mix(path_c, town_c, town);
		float packed = p_snow * mix(0.82, 0.62, mid) * smoothstep(0.30, 0.55, paint.g + 0.12);
		rc = mix(rc, snow_col * 0.93, packed);
		col = mix(col, rc, road);
		tn = mix(tn, mix(texture(path_n, p * 0.42).rgb, texture(road_n, p * road_scale).rgb, town), road);
		rough = mix(rough, mix(0.9, 0.74, town), road);
		bump = max(bump, road);
		// Kerb stones and the shaded gutter
		float kerb = smoothstep(-0.02 - px, -0.02, s) * (1.0 - smoothstep(0.26, 0.26 + px, s)) * town * step(0.05, walk_w);
		col = mix(col, kerb_tint * mix(0.85, 1.1, fine.g), kerb);
		float gutter = smoothstep(-0.5, -0.03, s) * (1.0 - step(0.0, s)) * town * step(0.05, walk_w);
		col *= 1.0 - gutter * 0.38;
		col *= 1.0 - 0.25 * smoothstep(0.0, 0.03, s - 0.26) * (1.0 - smoothstep(0.03, 0.10, s - 0.26)) * town * step(0.05, walk_w);
		// Rain: dark stone, standing water in the hollows
		float hard = max(road * town, walk);
		float low = smoothstep(0.52, 0.66, texture(noise_tex, p / 13.0).r * 0.7 + (1.0 - ra.a) * 0.25 + gutter * 0.25);
		float puddle = low * hard * p_wet * smoothstep(0.93, 0.99, n.y);
		col *= mix(1.0, 0.50, p_wet * hard);
		rough = mix(rough, 0.30, p_wet * hard);
		rough = mix(rough, 0.03, puddle);
		bump *= 1.0 - puddle * 0.96;
	}
	col *= mix(1.0, 0.72, zone.b);  // baked contact shade under buildings and trees

	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.35;
	vec3 t2 = (tn * 2.0 - 1.0) * vec3(1.0, 1.0, 1.0);
	vec3 wn = normalize(n + (vec3(1.0, 0.0, 0.0) * t2.x - vec3(0.0, 0.0, 1.0) * t2.y) * bump * 0.9);
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
}
