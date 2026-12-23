shader_type spatial;
global uniform vec2 precipitation;
uniform vec4 base_color : source_color;
uniform float roughness = 0.55;
varying vec3 local;

void vertex() {
	local = VERTEX;
}

void fragment() {
	// Offset courses, with joints fading before they alias at distance.
	vec2 cell = local.xz / vec2(0.385, 0.285);
	float width = max(fwidth(cell.x), fwidth(cell.y));
	float visible = 1.0 - smoothstep(0.18, 0.75, width);
	cell.x += 0.5 * mod(floor(cell.y), 2.0);
	vec2 tile = fract(cell);
	float tint = fract(dot(floor(cell), vec2(0.723, 0.423)));
	float joint = smoothstep(0.0, 0.075 + width, min(tile.x, tile.y));
	float glaze = 0.64 + 0.27 * joint + 0.14 * tint + 0.09 * tile.y;
	ALBEDO = base_color.rgb * mix(0.95, glaze, visible);
	float top = smoothstep(0.12, 0.85, (mat3(INV_VIEW_MATRIX) * NORMAL).y);
	ALBEDO = mix(ALBEDO, vec3(0.79, 0.87, 0.97), precipitation.y * top * 0.94);
	ROUGHNESS = mix(roughness, 0.29, precipitation.x * top);
}
