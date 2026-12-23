shader_type spatial;
global uniform vec2 precipitation;
render_mode cull_back, diffuse_lambert_wrap, specular_disabled;

void vertex() {
	// Convert before MSAA interpolation. At a subpixel leaf edge the pixel
	// centre can fall outside the triangle, giving pow() a negative input.
	if (!OUTPUT_IS_SRGB) {
		COLOR.rgb = pow(COLOR.rgb, vec3(2.2));
	}
	float reach = length(VERTEX.xz);
	float phase = dot(MODEL_MATRIX[3].xz, vec2(0.14, 0.07)) + dot(VERTEX.xz, vec2(0.6, 0.4));
	VERTEX.y += reach * reach * 0.004 * sin(TIME * 1.1 + phase);
}

void fragment() {
	ALBEDO = clamp(COLOR.rgb, vec3(0.0), vec3(1.0));
	float top = smoothstep(0.2, 0.9, (mat3(INV_VIEW_MATRIX) * NORMAL).y);
	ALBEDO = mix(ALBEDO, vec3(0.79, 0.88, 0.98), precipitation.y * top * 0.84);
	ROUGHNESS = 0.94;
}
